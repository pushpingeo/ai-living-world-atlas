"""Replay the nightly liveness history (28 Nov - 24 Dec backups) under the present rules and the proposed ones.

Each night's observations are the endpoints whose last_checked is that night in that night's backup. The present-rule
replay must reproduce history.csv (it is the check on the replay itself). The proposed rules:
  R1  a service that wasn't asked (host give-up) records nothing: last result kept
  R2  no answer at all (timeout, connection, name lookup) counts only when heard twice running; the first time the
      endpoint keeps its last result and is held as "to confirm"
  R3  retirement counts real failures only; a host where we gave up, or 80% of 20+ asked failed, is on the 30-day rule;
      a host silent on 3+ nights over 30+ days with nothing answering in between retires whole
"""
import glob, re, sys, json
from collections import defaultdict, Counter
from datetime import date
import pandas as pd
sys.path.insert(0, '/home/claude/ai-living-world-atlas')
from atlas.sweep import host_key, hosts_wholly_down, RESOLVING, FAILING, RETIRE_CHECKS, RETIRE_DAYS, RETIRE_DAYS_HOST, HOST_DOWN_MIN, HOST_DOWN_SHARE, RETIRE_CAP

MODE = sys.argv[1]  # old | new | r1
HOLD = MODE == 'new'
TAG = MODE
if MODE == 'r1':
    MODE = 'new'
files = sorted(glob.glob('/tmp/lb/liveness-state-*.parquet'))
nights = [re.search(r'state-(\d{4}-\d\d-\d\d)', f).group(1) for f in files]
ep = pd.read_parquet('/tmp/work/ep_nights.parquet')
SILENCE = {'timeout', 'conn', 'dns'}

b0 = pd.read_parquet(files[0])
S = {}
for r in b0.itertuples():
    S[r.uid] = dict(status=r.status, last_checked=r.last_checked if isinstance(r.last_checked, str) else None,
                    fails=int(r.fails_in_row or 0), first_fail=r.first_fail if isinstance(r.first_fail, str) else None,
                    retired=bool(r.retired), retired_at=r.retired_at if isinstance(r.retired_at, str) else None,
                    svc=r.service_url, pend=None)
curated = set(json.load(open('/tmp/work/replay_old_curated.json'))) if MODE == 'new' else set()  # can't be told from the backups by uid alone; found below from the real record (never retired)
hist = []
H = defaultdict(lambda: dict(first=None, nights=0))   # host silence under the proposed rules
log_ret = []
for f, night in list(zip(files, nights))[1:]:
    today = date.fromisoformat(night)
    b = pd.read_parquet(f, columns=['uid', 'service_url', 'protocol', 'status', 'last_checked', 'retired', 'fails_in_row', 'first_fail'])
    pop = dict(zip(b.uid, b.service_url))
    obs = ep[ep.night == night]
    # host picture tonight, per service
    svc = obs.drop_duplicates(['service_url', 'protocol'])[['service_url', 'protocol', 'kind', 'host']]
    by = defaultdict(lambda: [0, 0, 0, 0])  # n counted, failed, not asked, ok
    for k, h in zip(svc.kind, svc.host):
        if k in ('robots', 'unchecked'):
            continue
        x = by[h]
        if k == 'not_asked':
            x[2] += 1
            if MODE == 'old':
                x[0] += 1; x[1] += 1
            continue
        x[0] += 1
        if k in ('ok', 'missing'):
            x[3] += 1
        else:
            x[1] += 1
    if MODE == 'old':
        down = {h for h, (n, fl, na, ok) in by.items() if n >= HOST_DOWN_MIN and fl / n >= HOST_DOWN_SHARE}
    else:
        down = {h for h, (n, fl, na, ok) in by.items() if (n >= HOST_DOWN_MIN and fl / n >= HOST_DOWN_SHARE) or na > 0}
        for h, (n, fl, na, ok) in by.items():
            if ok > 0:
                H.pop(h, None)
            elif h in down:
                H[h]['first'] = H[h]['first'] or night
                H[h]['nights'] += 1
    to_retire = []
    counts = Counter()
    for uid, kind, host, su in zip(obs.uid, obs.kind, obs.host, obs.service_url):
        r = S.get(uid)
        if r is None:
            r = S[uid] = dict(status=None, last_checked=None, fails=0, first_fail=None, retired=False, retired_at=None, svc=su, pend=None)
        if kind in ('robots', 'unchecked'):
            r['status'], r['last_checked'] = kind, night
            continue
        if MODE == 'new' and kind == 'not_asked':
            counts['not_checked'] += 1
            continue
        if kind == 'ok':
            r.update(status='ok', last_checked=night, fails=0, first_fail=None, retired=False, retired_at=None, pend=None)
            continue
        if HOLD and kind in SILENCE and r['status'] not in FAILING and r['pend'] is None:
            r['pend'] = night            # first silence: keep the last result, ask again
            counts['held_first_silence'] += 1
            continue
        s = 'missing' if kind == 'missing' else ('host-down' if host in down else 'fail')
        if MODE == 'new' and r['pend'] and r['status'] not in FAILING:
            r['first_fail'] = r['pend']; r['fails'] += 1   # the first silence is confirmed: it counts from when it began
        r['pend'] = None
        r['status'], r['last_checked'] = s, night
        r['fails'] += 1
        r['first_fail'] = r['first_fail'] or night
        span = (today - date.fromisoformat(r['first_fail'])).days
        need = RETIRE_DAYS_HOST if s == 'host-down' else RETIRE_DAYS
        if not r['retired'] and r['fails'] >= RETIRE_CHECKS and span >= need:
            to_retire.append(uid)
    if MODE == 'new':   # a host silent on 3+ nights over 30+ days retires whole, asked or not
        gone = {h for h, v in H.items() if v['nights'] >= 3 and (today - date.fromisoformat(v['first'])).days >= RETIRE_DAYS_HOST}
        if gone:
            for uid, su in pop.items():
                r = S.get(uid)
                if r and not r['retired'] and host_key(su) in gone and uid not in to_retire:
                    r['status'] = 'host-down'; to_retire.append(uid); counts['retired_with_host'] += 1
    real = set(b.uid[b.retired.fillna(False).astype(bool)])
    # curated endpoints are never retired by the sweep: the real record shows which those were (due by the rule, not retired)
    held = len(to_retire) > RETIRE_CAP
    n_ret = 0
    if not held:
        for uid in to_retire:
            if MODE == 'old' and uid not in real and uid in pop:
                rr = b.loc[b.uid == uid]
                curated.add(uid); continue
            if uid in curated:
                continue
            S[uid]['retired'], S[uid]['retired_at'] = True, night; n_ret += 1
            log_ret.append((night, uid))
    rows = [(u, S[u]['svc'], S[u]['status'], S[u]['retired']) for u in pop if u in S and S[u]['last_checked']]
    live = pd.DataFrame([x for x in rows if not x[3]], columns=['uid', 'service_url', 'status', 'retired'])
    dn = hosts_wholly_down(live)
    on = live.service_url.map(host_key).isin(dn)
    hist.append(dict(date=night, resolving_rate=round(live.status.isin(RESOLVING).mean(), 4),
                     resolving_rate_up=round(live[~on].status.isin(RESOLVING).mean(), 4), hosts_down=len(dn),
                     hosts_down_endpoints=int(on.sum()), retired_total=sum(1 for x in rows if x[3]), retired_today=n_ret,
                     failing=int(live.status.isin(FAILING).sum()), to_confirm=sum(1 for u in pop if u in S and S[u]['pend']),
                     **counts))
    print(hist[-1], flush=True)
pd.DataFrame(hist).to_csv(f'/tmp/work/replay_{TAG}.csv', index=False)
pd.DataFrame(log_ret, columns=['night', 'uid']).to_parquet(f'/tmp/work/replay_{TAG}_retired.parquet')
json.dump(sorted(curated), open(f'/tmp/work/replay_{TAG}_curated.json', 'w'))
