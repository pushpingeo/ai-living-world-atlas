"""Per-night service checks from the nightly backups: one row per (night, service, protocol)."""
import glob, re, sys
import pandas as pd
sys.path.insert(0, '/home/claude/ai-living-world-atlas')
from atlas.sweep import host_key
rows=[]
for f in sorted(glob.glob('/tmp/lb/liveness-state-*.parquet')):
    night=re.search(r'state-(\d{4}-\d\d-\d\d)',f).group(1)
    b=pd.read_parquet(f,columns=['uid','service_url','protocol','status','detail','last_checked','fails_in_row','first_fail','retired','retired_at','last_ok'])
    b=b[b.last_checked==night]
    b['night']=night
    rows.append(b)
ep=pd.concat(rows,ignore_index=True)
def kind(s,d):
    d=str(d)
    if s in ('ok','unmatched'): return 'ok'
    if s in ('robots','unchecked'): return s
    if s=='missing': return 'missing'
    if d.startswith('host unreachable'): return 'not_asked'
    if d.startswith('HTTP'): return 'http_'+d[5:8]
    if d.startswith('Timeout'): return 'timeout'
    if 'DNS' in d: return 'dns'
    if d.startswith('Client') or d.startswith('Server'): return 'conn'
    if d.startswith('not json') or d.startswith('parse') or d.startswith("{'code'"): return 'bad_answer'
    return 'other'
ep['kind']=[kind(s,d) for s,d in zip(ep.status,ep.detail)]
ep['host']=ep.service_url.map(host_key)
ep.to_parquet('/tmp/work/ep_nights.parquet')
# service level: an endpoint 'missing' on an ok service -> service ok
def svc_kind(ks):
    ks=set(ks)
    for k in ks:
        if k not in ('ok','missing'): return k
    return 'ok'
sv=ep.groupby(['night','service_url','protocol','host']).kind.agg(svc_kind).reset_index()
sv['n_ep']=ep.groupby(['night','service_url','protocol','host']).size().values
sv.to_parquet('/tmp/work/svc_nights.parquet')
print(len(ep),len(sv))
t=sv.groupby('night').kind.value_counts().unstack(fill_value=0)
pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
cols=['ok','timeout','not_asked','conn','dns','bad_answer','robots']
t['http']=t[[c for c in t.columns if c.startswith('http_')]].sum(axis=1)
print(t[cols+['http']].to_string())
