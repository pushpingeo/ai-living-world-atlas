"""Rolling liveness sweep: recheck published services on a schedule, cheaply.

python -m atlas.sweep --datasets pub/datasets.parquet --layers pub/layers.parquet --state prev/state.parquet --out out

One unit of work is a service (an ArcGIS service, or an OGC server for one protocol). Each check costs what a crawl
of that service costs: one or two metadata requests (service JSON + /layers, or GetCapabilities), plus one small
data request for one of its layers, rotating week by week. From that one visit we learn, for every published
endpoint on the service:
  - does the service still resolve, and is the layer still listed in it;
  - has the publisher changed the layer's title or description (so its dataset can be re-tagged);
  - for the one sampled layer, does it still return data.

Schedule (all in days): a resolving service is due every 7, a failing one every 3, a retired one every 28.
An endpoint is retired after failing on 3 checks spanning at least 14 days (30 when its whole host was down,
which can also be a block on our runner rather than a dead server). A retired endpoint that resolves again
comes back. Robots.txt refusals don't count as failures.

Two guards on retiring (28 Nov). If more endpoints come due to retire in one run than --retire-cap, none are
retired: they stay failing, REPORT.md says so, RETIRE_HELD is written and the workflow fails after publishing the
state. And a curated record's endpoint is never retired by the sweep; it is listed in REPORT.md for a person to look at.

Outputs: state.parquet (one row per endpoint), changes.parquet (current title/description overrides),
retag.parquet (datasets whose text changed this run, ready for tag_batch), REPORT.md and history.csv.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import html
import json
import os
import random
import re
import time
from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import zip_longest
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

from . import crawl_arcgis, crawl_ogc
from .datasets import CURATED_LAYER
from .health import add_check
from .net import Client
from .record import norm_url

DUE_OK, DUE_FAIL, DUE_RETIRED = 7, 3, 28
# Curated records (a few hundred endpoints Tobler names directly) are checked every night, ahead of everything else.
# On a 7-day cycle a moved layer went unseen: Natural England moved its SAC layer from 0 to 1 on 27 Nov, hours after
# that night's visit, and Tobler's England SAC check read "not checked" with nothing in REPORT.md.
DUE_CURATED = 1
RETIRE_CHECKS, RETIRE_DAYS, RETIRE_DAYS_HOST = 3, 14, 30
# Most endpoints one run may retire. Both sweep bugs so far (curated endpoints never matching, 26 Nov; one organisation's
# blip marking a shared host down, 27 Nov) would have shown up as a burst of retirements on a green run. The state on
# 28 Nov projects about 2,100 on the busiest night (11-12 Dec, the backlog from the first full pass), so 3,000 lets
# the expected ones through. Over the cap nothing is retired and the run fails: raise RETIRE_CAP in runs/sweep.env for
# one run once someone has looked.
RETIRE_CAP = 3000
HOST_DOWN_MIN, HOST_DOWN_SHARE = 20, 0.8   # a host is "down" when 80%+ of 20+ services checked on it failed
HOST_OUTAGE_SHARE = 0.5                     # standing picture (hosts_wholly_down): 50%+ of 20+ endpoints failing. Lower
                                            # than today's 80% because a host's endpoints are rechecked over several
                                            # nights; at 80% an outage only left the measure halfway through (18 Dec)
# second look at the end of a run: up to 3,000 failed services (40 per host), one at a time per host, 90 s timeout,
# with the last 20 minutes of the run kept for it
SECOND_LOOK_MAX, SECOND_LOOK_PER_HOST, SECOND_LOOK_TIMEOUT, SECOND_LOOK_RESERVE = 3000, 40, 90, 20
FIRST_PASS_SLOTS = 256                     # services in progress at once in the first pass (see run_checks)
FIRST_PASS_GRACE = 120                     # seconds a service already started may run past the first pass's end before it is cut
HOST_GIVE_UP = 10                          # stop knocking on a host (host_key) after this many network failures in a row
OGC = {"wms": "WMS", "wfs": "WFS", "wmts": "WMTS", "wcs": "WCS"}
PLAIN = {"download", "cloud", "api", "landing", "geojson", "opendap", "ogc-api-features"}  # geojson: atlas-hosted tiles, checked via index.json; opendap: GET of its .dds; ogc-api-features: GET of the collection
RESOLVING = {"ok", "unmatched"}
FAILING = {"fail", "missing", "host-down"}

STATE_COLS = ["uid", "dataset_id", "service_url", "protocol", "status", "detail", "last_checked", "last_ok",
              "fails_in_row", "first_fail", "retired", "retired_at", "data_check", "data_checked",
              "data_detail", "cur_title", "cur_abstract", "text_changed", "text_seen", "title_from_service",
              "abstract_from_service", "seen_title", "moved_hint_url", "moved_hint_since", "recent"]  # recent: 30 days of checks (atlas/health.py)


# ArcGIS Online's shared hosts (services2.arcgis.com, tiles.arcgis.com, ...) serve thousands of organisations, each under
# its own first path segment. On 27 Nov one organisation's slow services tripped the host cut-off and 859 services from
# other organisations on services2 were marked "host down" without being tried. On these hosts the organisation, not the
# host, is the unit that goes down together.
SHARED_HOST = re.compile(r"^(services|tiles|features)\d*\.arcgis\.com$", re.I)


def host_key(url: str) -> str:
    """The unit the sweep treats as one host: the host name, or host/organisation on ArcGIS Online's shared hosts."""
    u = urlsplit(url)
    if SHARED_HOST.match(u.netloc):
        org = u.path.strip("/").split("/", 1)[0]
        if org:
            return f"{u.netloc}/{org}"
    return u.netloc


def _norm(s) -> str:
    return " ".join(str(s or "").split())


def layer_key(u: str) -> str:
    """A layer's address for matching: norm_url keeps neither query nor fragment, but OGC layers are told apart only by
    their fragment (".../ows#inspire-wg:Cadw_SAM"), so without it every curated WFS layer on a server matched any other
    and a removed one still read "ok"."""
    frag = urlsplit(u.strip()).fragment
    return "url:" + norm_url(u) + (f"#{frag}" if frag else "")


def match_key(e: dict) -> str:
    """How an endpoint is found among the layers a visit returns. A crawled endpoint by its uid. A curated record's
    endpoint has layer name "<record id>:<n>" (atlas/datasets.py), so its uid never matches a crawled layer's: before
    26 Nov every curated ArcGIS/OGC endpoint came back "missing" or "unmatched" on its first visit and would have been
    retired. It is found by its layer address instead."""
    if CURATED_LAYER.match(str(e.get("layer_name") or "")):
        if e.get("protocol") in OGC and not urlsplit(e["url"].strip()).fragment:
            # A curated OGC endpoint given as the bare service (the values wave's WCS terrain models): its address has
            # no "#layer", so it never matched a returned layer and read "missing" every night from 29 Nov. Match by
            # the layer it names instead (info.type_name, or the coverage/layer in its sample_url), case-insensitive;
            # with no name at all, the service answering with any layer is the check.
            name = ogc_layer_name(e)
            base = norm_url(e.get("service_url") or e["url"])
            return f"name:{base}#{name.lower()}" if name else f"svc:{base}"
        return layer_key(e["url"])
    return e["uid"]


_LAYER_PARAM = re.compile(r"(?i)[?&](?:coverageid|coverage|identifier|typenames?|layers?)=([^&{]+)")


def ogc_layer_name(e: dict) -> str:
    info = e.get("info") or {}
    if isinstance(info, str):
        try:
            info = json.loads(info)
        except ValueError:
            info = {}
    if info.get("type_name"):
        return str(info["type_name"])
    m = _LAYER_PARAM.search(str((info.get("sample") or {}).get("sample_url") or ""))
    return m.group(1) if m else ""


def name_keys(svc: str, ident: str) -> list[str]:
    """Keys a returned OGC layer answers to for name matching: its id, and the id without a namespace prefix
    ("ns:dtm", "ns__dtm"), since WCS versions differ on whether they show it."""
    base, i = norm_url(svc), str(ident).lower()
    keys = {i, i.rsplit(":", 1)[-1], i.rsplit("__", 1)[-1]}
    return [f"name:{base}#{k}" for k in keys if k]


def _tkey(t) -> str:
    return " ".join(str(t or "").split()).casefold()


def same_title(title, layers, gone_key: str = "") -> str | None:
    """Robustness plan phase 1 (16 Dec): when a layer is no longer listed, the one other layer in the same service with
    exactly its title (case and spacing aside), as that layer's address; None when there is none or more than one.
    The sweep already has the service's layers in hand, so this costs no request. It is evidence for "moved", which
    the publish writes into the endpoint register (atlas/identity.py); England's SAC went from layer 0 to 1 this way."""
    t = _tkey(title)
    if not t:
        return None
    hits = [L for L in layers if _tkey(L.title) == t and layer_key(L.layer_url) != gone_key]
    return hits[0].layer_url if len(hits) == 1 else None


def population(datasets: str, layers: str) -> pd.DataFrame:
    """Every published endpoint with the title/description it was published with."""
    ds = pd.read_parquet(datasets, columns=["dataset_id", "endpoints"])
    rows = []
    for did, eps in zip(ds["dataset_id"], ds["endpoints"]):
        for e in json.loads(eps):
            if "manual_check" in (e.get("info") or ""):
                continue  # a curated record whose host refuses GitHub's runners; checked by hand (atlas/records.py)
            rows.append((e["uid"], did, e.get("service_url") or e["url"], e["protocol"], match_key(e)))
    pop = pd.DataFrame(rows, columns=["uid", "dataset_id", "service_url", "protocol", "match_key"]).drop_duplicates("uid")
    cols = ["uid", "title", "abstract"]
    ly = pd.read_parquet(layers, columns=cols).drop_duplicates("uid")
    pop = pop.merge(ly.rename(columns={"title": "orig_title", "abstract": "orig_abstract"}), on="uid", how="left")
    return pop


def load_state(path: str | None) -> pd.DataFrame:
    if path and Path(path).exists() and Path(path).stat().st_size:
        st = pd.read_parquet(path)
        if "text_seen" not in st.columns:  # first-version state compared against crawl text: drop those changes
            st["cur_title"], st["cur_abstract"] = None, None
        for c in STATE_COLS:
            if c not in st.columns:
                st[c] = None
        return st[STATE_COLS]
    return pd.DataFrame(columns=STATE_COLS)


def due_services(pop: pd.DataFrame, st: pd.DataFrame, today: date, cap: int, seed: int) -> list[tuple[str, str]]:
    """Which services to check today, most urgent first, at most `cap`."""
    pop = pop if "match_key" in pop.columns else pop.assign(match_key=pop["uid"])
    m = pop[["uid", "service_url", "protocol", "match_key"]].merge(
        st[["uid", "last_checked", "fails_in_row", "retired"]], on="uid", how="left")
    m["retired"] = m["retired"].fillna(False).astype(bool)
    m["fails_in_row"] = m["fails_in_row"].fillna(0).astype(int)
    m["curated"] = m["match_key"] != m["uid"]
    g = m.groupby(["service_url", "protocol"]).agg(
        last=("last_checked", lambda s: min((x for x in s if isinstance(x, str) and x), default="")),
        failing=("fails_in_row", "max"), retired=("retired", "all"), curated=("curated", "any")).reset_index()
    t = today.isoformat()

    def age(d):
        return 10_000 if not d else (today - date.fromisoformat(d)).days

    g["age"] = g["last"].map(age)
    g["urgency"] = 3  # 0 = failing, 1 = never checked, 2 = routine, 3 = not due
    g.loc[(g["failing"] > 0) & ~g["retired"] & (g["age"] >= DUE_FAIL), "urgency"] = 0
    g.loc[g["curated"] & ~g["retired"] & (g["age"] >= DUE_CURATED), "urgency"] = 0
    g.loc[g["last"] == "", "urgency"] = 1
    g.loc[(g["urgency"] == 3) & ~g["retired"] & (g["failing"] == 0) & (g["age"] >= DUE_OK), "urgency"] = 2
    g.loc[(g["urgency"] == 3) & g["retired"] & (g["age"] >= DUE_RETIRED), "urgency"] = 2
    g = g[g["urgency"] < 3]
    # never-checked services in random order, so the first runs sample every host rather than draining one
    g["r"] = [random.Random(f"{seed}{t}{u}").random() for u in g["service_url"]]
    g = g.sort_values(["urgency", "age", "r"], ascending=[True, False, True]).head(cap)
    return list(zip(g["service_url"], g["protocol"]))


async def check_service(c: Client, svc: str, proto: str):
    """Returns (status, detail, layers, network_failure). status: ok | fail | robots."""
    if proto.startswith("arcgis-"):
        layers, s = await crawl_arcgis.crawl_service(c, svc, {})
    elif proto in OGC:
        layers, s = await crawl_ogc.crawl_ogc(c, svc, OGC[proto], {})
    elif proto in PLAIN:
        u = urlsplit(svc)
        if u.netloc.endswith(".amazonaws.com") and u.path.endswith("/") and "s3" in u.netloc and not u.query:
            # an S3 "folder" (e.g. Overture's /release/) has no object behind it and answers 404: list it instead
            prefix = u.path.lstrip("/")
            r = await c.get(f"{u.scheme}://{u.netloc}/?list-type=2&max-keys=1&delimiter=/&prefix={prefix}", retries=1)
            if r.ok and b"<Contents>" not in r.body and b"<CommonPrefixes>" not in r.body:
                r = type(r)(r.url, 404, r.ms, error="S3 prefix is empty")
        else:
            r = await c.get(svc, retries=1)
        s = {"ok": r.ok, "error": r.error or ("" if r.ok else f"HTTP {r.status}")}
        layers = []
    else:
        return "unchecked", f"protocol {proto} not checked", [], False
    err = s.get("error") or ""
    if s.get("ok"):
        return "ok", f"{len(layers)} layers", layers, False
    if "robots.txt" in err:
        return "robots", err, [], False
    net = not err.startswith("HTTP") and not err.startswith("parse") and err not in ("not json",)
    return "fail", err[:160], [], net


async def run_checks(services, deadline: float, week: int, data_checks: bool = True):
    results = {}
    host_net_fails: Counter = Counter()
    stats = Counter()

    # A service waits for a slot before it looks at the clock. gather() starts every task at once, so a clock check at
    # the top of a task passes for all of them at minute zero and the deadline never bites (24 Nov ran 307 minutes on a
    # 240-minute budget). Slots are wider than the client's 64 connections so a few slow hosts can't starve the rest.
    # A service still waiting on a slow host when time runs out is cancelled at `hard` and records nothing, so it
    # stays due and is first in line tomorrow.
    async def one(c, gate, svc, proto, until, hard, second=False):
        async with gate:
            if time.monotonic() > until:
                return
            try:
                async with asyncio.timeout(max(1.0, hard - time.monotonic())):
                    await _one(c, svc, proto, until, second)
            except TimeoutError:
                stats["cut_at_deadline"] += 1

    async def _one(c, svc, proto, until, second=False):
            host = host_key(svc)
            if time.monotonic() > until:
                return
            if not second and host_net_fails[host] >= HOST_GIVE_UP:
                results[(svc, proto)] = ("fail", "host unreachable (stopped after repeated network failures)", [], True, None)
                return
            try:
                status, detail, layers, net = await check_service(c, svc, proto)
            except Exception as e:  # one odd service must not stop the sweep
                status, detail, layers, net = "fail", f"{type(e).__name__}: {e}"[:160], [], False
            host_net_fails[host] = host_net_fails[host] + 1 if net else 0
            data = None
            if status == "ok" and layers and data_checks and time.monotonic() < until:
                L = layers[week % len(layers)]
                fn = crawl_ogc.check_layer if L.service_type in OGC else crawl_arcgis.check_layer
                try:
                    data = (L.uid, *(await fn(c, L)))
                except Exception as e:
                    data = (L.uid, "fail", type(e).__name__)
            if second and status != "ok":
                return  # keep the first pass's result and detail
            results[(svc, proto)] = (status, detail, layers, net, data)

    async with Client(total=64, per_host=2, timeout=30) as c:
        # spread hosts out so a slow host with thousands of services doesn't hold the queue
        # leave the last few minutes for the second look; services not reached are first in line tomorrow
        first_until = deadline - min(SECOND_LOOK_RESERVE * 60, (deadline - time.monotonic()) / 6)
        gate = asyncio.Semaphore(FIRST_PASS_SLOTS)
        await asyncio.gather(*[one(c, gate, s, p, first_until, first_until + FIRST_PASS_GRACE) for s, p in services])
        stats.update(c.stats)
    # Second look at failures, one at a time per host and with a long timeout. Some live services are just slow
    # (a 3.7 MB WFS GetCapabilities taking 47 s; dados.gov.pt redirects taking 40-60 s) and would otherwise fail
    # every visit and be retired; others refuse or time out only when we arrive alongside other requests.
    per_host: Counter = Counter()
    again = []
    for k, v in results.items():
        h = host_key(k[0])
        if v[0] == "fail" and per_host[h] < SECOND_LOOK_PER_HOST and len(again) < SECOND_LOOK_MAX:
            per_host[h] += 1
            again.append(k)
    if again and time.monotonic() < deadline:
        async with Client(total=16, per_host=1, timeout=SECOND_LOOK_TIMEOUT) as c:
            before = sum(results[k][0] == "ok" for k in again)
            # stop starting retries 3 minutes early: one in flight can take 2 x 90 s (18 Nov ran 4.5 min over)
            # one slot per connection, hosts interleaved, so the 3-minute stop isn't overrun by retries queued on one host
            by_host = defaultdict(list)
            for k in again:
                by_host[host_key(k[0])].append(k)
            order = [k for grp in zip_longest(*by_host.values()) for k in grp if k is not None]
            gate = asyncio.Semaphore(16)
            await asyncio.gather(*[one(c, gate, s, p, deadline - 180, deadline, second=True) for s, p in order])
            stats.update(c.stats)
            stats["second_look"] = len(again)
            stats["second_look_ok"] = sum(results[k][0] == "ok" for k in again) - before
        print(f"second look: {stats['second_look_ok']:,} of {len(again):,} failed services answered", flush=True)
    if stats["cut_at_deadline"]:
        print(f"{stats['cut_at_deadline']:,} services cut off at the deadline (left due for tomorrow)", flush=True)
    return results, dict(stats)


def apply(pop: pd.DataFrame, st: pd.DataFrame, results: dict, today: date, retire_cap: int | None = RETIRE_CAP):
    """Fold today's results into the per-endpoint state.
    Returns (state, today's per-endpoint outcomes, retag ids, hosts down, retiring summary).
    The summary: {"due": endpoints that met the retirement rule today, "cap", "held": True when due > cap and so
    none were retired, "curated": [(uid, dataset_id, service_url, first_fail)] curated endpoints that met the rule}."""
    t = today.isoformat()
    if "match_key" not in pop.columns:
        pop = pop.assign(match_key=pop["uid"])
    st = pop[["uid", "dataset_id", "service_url", "protocol", "match_key", "orig_title", "orig_abstract"]].merge(
        st.drop(columns=["dataset_id", "service_url", "protocol"]), on="uid", how="left")
    for col in ("status", "detail", "last_checked", "last_ok", "first_fail", "retired_at", "data_check", "data_detail",
                "data_checked", "cur_title", "cur_abstract", "text_changed", "orig_title", "orig_abstract", "text_seen",
                "title_from_service", "abstract_from_service", "seen_title", "moved_hint_url", "moved_hint_since", "recent"):
        st[col] = st[col].astype(object).where(st[col].notna(), None)  # NaN from the merge -> None
    st["retired"] = st["retired"].fillna(False).astype(bool)
    st["fails_in_row"] = st["fails_in_row"].fillna(0).astype(int)

    # host-level outage: most of a host's checked services failed today
    by_host = defaultdict(lambda: [0, 0])
    for (svc, _), (status, *_r) in results.items():
        if status in ("ok", "fail"):
            h = by_host[host_key(svc)]
            h[0] += 1
            h[1] += status == "fail"
    down = {h for h, (n, f) in by_host.items() if n >= HOST_DOWN_MIN and f / n >= HOST_DOWN_SHARE}

    found: dict[str, object] = {}
    svc_matched: Counter = Counter()
    svc_returned: Counter = Counter()
    data_by_uid = {}
    for (svc, proto), (status, detail, layers, net, data) in results.items():
        svc_returned[(svc, proto)] = len(layers)
        if layers and proto in OGC:
            found[f"svc:{norm_url(svc)}"] = layers[0]
        for L in layers:
            found[L.uid] = L
            found[layer_key(L.layer_url)] = L
            if proto in OGC:
                frag = urlsplit(L.layer_url).fragment
                for k in name_keys(svc, frag):
                    found[k] = L
        if data:
            data_by_uid[data[0]] = (data[1], data[2])
    known = st.groupby(["service_url", "protocol"])["match_key"].apply(list).to_dict()
    for k, uids in known.items():
        svc_matched[k] = sum(u in found for u in uids)

    retag, outcomes = set(), []
    to_retire, curated_due = [], []
    rec = st.to_dict("records")
    for r in rec:
        k = (r["service_url"], r["protocol"])
        if k not in results:
            continue
        status, detail = results[k][0], results[k][1]
        if status in ("robots", "unchecked"):
            r.update(status=status, detail=detail, last_checked=t)
            outcomes.append((r["uid"], status))
            continue
        if status == "ok":
            if r["protocol"] in PLAIN:
                s = "ok"
            elif r["match_key"] in found:
                s = "ok"
            elif r["match_key"] != r["uid"]:
                # curated: found by its exact address, so a miss is real (England's SAC moved from layer 0 to 1 on
                # 27 Nov; as "unmatched" it would have counted as answering and never been reported)
                s, detail = "missing", "curated layer no longer in the service"
            elif svc_matched[k] > 0 or svc_returned[k] == 0:
                s, detail = "missing", "layer no longer listed in the service"
            else:
                # the service answers but none of its known layers match: most likely a parsing difference or a
                # restructure we can't attribute, so don't count it against the endpoint
                s, detail = "unmatched", "service resolves; layer ids no longer match"
        else:
            s = "host-down" if host_key(r["service_url"]) in down else "fail"
        r["status"], r["detail"], r["last_checked"] = s, detail, t
        if s == "missing":
            # the title it was last listed under: the service's own for a curated record (seen_title), else the
            # publisher's current or crawled text
            title = r.get("seen_title") or r.get("cur_title") or r.get("orig_title")
            gone = r["match_key"] if str(r["match_key"]).startswith("url:") else ""
            to = same_title(title, results[k][2], gone)
            if to and to != r.get("moved_hint_url"):
                r["moved_hint_url"], r["moved_hint_since"] = to, t
            elif not to:
                r["moved_hint_url"], r["moved_hint_since"] = None, None
        elif s in RESOLVING:
            r["moved_hint_url"], r["moved_hint_since"] = None, None
        if s in RESOLVING:
            if r["retired"]:
                r["detail"] = "revived: " + str(r["detail"])
            r.update(fails_in_row=0, first_fail=None, last_ok=t, retired=False, retired_at=None)
        else:
            r["fails_in_row"] = int(r["fails_in_row"]) + 1
            r["first_fail"] = r["first_fail"] or t
            span = (today - date.fromisoformat(r["first_fail"])).days
            need = RETIRE_DAYS_HOST if s == "host-down" else RETIRE_DAYS
            if not r["retired"] and r["fails_in_row"] >= RETIRE_CHECKS and span >= need:
                if r["match_key"] != r["uid"]:  # curated: a person wrote the record, a person retires it
                    curated_due.append((r["uid"], r["dataset_id"], r["service_url"], r["first_fail"]))
                else:
                    to_retire.append(r)
        L = found.get(r["match_key"])
        du = L.uid if L is not None else r["uid"]
        if du in data_by_uid:
            r["data_check"], r["data_detail"], r["data_checked"] = data_by_uid[du][0], str(data_by_uid[du][1])[:120], t
        if r["match_key"] != r["uid"]:
            if L is not None and _norm(L.title):
                r["seen_title"] = _norm(L.title)  # for the same-title match if the layer goes (see same_title)
            outcomes.append((r["uid"], r["status"]))
            continue  # a curated record's text is ours, not the service's: no publisher-edit tracking
        # publisher edits to the title or description. The first visit records a baseline of what the service
        # says (the crawl's stored text can differ for reasons that aren't edits: a catalogue title used in its
        # place, accents stripped by a server, parser changes). Later visits compare against that baseline.
        # A change is carried only for the parts whose stored text came from the service, because those are the
        # only ones it makes sense to replace.
        if L is not None:
            nt, na = _norm(L.title), _norm(L.abstract)
            h = hashlib.sha1(f"{nt}\x1f{na}".encode()).hexdigest()[:16]
            if r.get("text_seen") is None:
                r["text_seen"] = h
                r["title_from_service"] = nt == _norm(r.get("orig_title"))
                r["abstract_from_service"] = na == _norm(r.get("orig_abstract"))
                r.update(cur_title=None, cur_abstract=None)
            elif h != r["text_seen"]:
                r["text_seen"], r["text_changed"] = h, t
                ct = L.title if r.get("title_from_service") and nt != _norm(r.get("orig_title")) else None
                ca = L.abstract if r.get("abstract_from_service") and na != _norm(r.get("orig_abstract")) else None
                r.update(cur_title=ct, cur_abstract=ca)
                retag.add(r["dataset_id"])
        outcomes.append((r["uid"], r["status"]))
    held = retire_cap is not None and len(to_retire) > retire_cap
    if not held:
        for r in to_retire:
            r["retired"], r["retired_at"] = True, t
    said = dict(outcomes)
    for r in rec:
        if r["uid"] in said:
            r["recent"] = add_check(r.get("recent"), t, said[r["uid"]])
    st = pd.DataFrame(rec)
    retiring = {"due": len(to_retire), "cap": retire_cap, "held": held, "curated": curated_due}
    return st, outcomes, retag, down, retiring


def patched_datasets(datasets: str, changes: pd.DataFrame, ids: set | None = None) -> pd.DataFrame:
    """Datasets with publisher text edits applied. A dataset's title/description is replaced only where it is the
    layer's original text (a catalogue record's wording, used in preference, is left alone)."""
    import geopandas as gpd

    if not len(changes):
        return gpd.GeoDataFrame()
    want = set(changes["dataset_id"]) if ids is None else ids
    ds = gpd.read_parquet(datasets, filters=[("dataset_id", "in", list(want))])
    ch = changes[changes["dataset_id"].isin(want)]
    by = {}
    for r in ch.to_dict("records"):
        by.setdefault(r["dataset_id"], []).append(r)
    titles, abstracts, hit = [], [], []
    for did, t0, a0 in zip(ds["dataset_id"], ds["title"], ds["abstract"]):
        t1, a1, h = t0, a0, False
        for c in by.get(did, []):
            if c.get("cur_title") and _norm(t0) == _norm(c["orig_title"]):
                t1 = c["cur_title"]
            if c.get("cur_abstract") is not None and _norm(a0) == _norm(c["orig_abstract"]):
                a1 = c["cur_abstract"]
        h = _norm(t1) != _norm(t0) or _norm(a1) != _norm(a0)
        titles.append(t1), abstracts.append(a1), hit.append(h)
    ds = ds.assign(title=titles, abstract=abstracts)
    return ds[hit]


def _day(v) -> str:
    return v if isinstance(v, str) else ""


# 12 Dec 2026: what a failing host said, so REPORT.md can tell "refusing us" or "down for maintenance" from "down for
# everyone". One small fetch per host that was down and per curated service not answering, after the checks.
LOOK_MAX = 40
_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
_STRIP = re.compile(r"<(script|style)\b.*?</\1>|<[^>]+>", re.I | re.S)


def body_snippet(status: int, body: bytes, error: str = "", width: int = 160) -> str:
    """One line: the status and the start of the page (title first, HTML stripped), or why nothing came back."""
    if status == 0:
        return f"no answer ({(error or 'network error').split(':')[0]})"
    text = body[:50_000].decode("utf-8", "replace")
    m = _TITLE.search(text)
    title = " ".join(html.unescape(m.group(1)).split()) if m else ""
    rest = " ".join(html.unescape(_STRIP.sub(" ", text)).split())
    if title and rest.startswith(title):
        rest = rest[len(title):].strip()
    said = " - ".join(x for x in (title, rest) if x)
    if len(said) > width:
        said = said[:width].rsplit(" ", 1)[0] + "..."
    return f"HTTP {status}" + (f': "{said}"' if said else ", empty body")


async def look_at(urls: list[str]) -> dict[str, str]:
    """Fetch each URL once (no retries, 20 s, first 50 KB) and return {url: body_snippet}."""
    async with Client(total=8, per_host=1, timeout=20) as c:
        rs = await asyncio.gather(*[c.get(u, retries=0, max_bytes=50_000) for u in urls])
    return {u: body_snippet(r.status, r.body, r.error) for u, r in zip(urls, rs)}


def hosts_wholly_down(live: pd.DataFrame) -> set[str]:
    """Hosts whose published endpoints are mostly failing at their last check (HOST_OUTAGE_SHARE of HOST_DOWN_MIN+
    checked, unretired endpoints). Unlike `down` in check() (today's services only), this is the standing picture, so
    a host checked on different nights still counts. Robots refusals and unmatched layers are not failures.
    Used to split the resolving rate into "their outage" and "the rest" (18 Dec, Rob's call 12)."""
    if not len(live):
        return set()
    hosts = live["service_url"].map(host_key)
    g = live["status"].isin(FAILING).groupby(hosts).agg(["size", "mean"])
    return set(g[(g["size"] >= HOST_DOWN_MIN) & (g["mean"] >= HOST_OUTAGE_SHARE)].index)


def outage_split(live: pd.DataFrame, curated: pd.Series | None = None) -> dict:
    """The resolving rate without wholly-down hosts, and what those hosts hold. `curated`: a boolean Series on live's
    index (True for a curated endpoint), or None."""
    down = hosts_wholly_down(live)
    on_down = live["service_url"].map(host_key).isin(down) if len(live) else pd.Series(dtype=bool)
    rest = live[~on_down]
    cur_hosts = set(live.loc[on_down & curated, "service_url"].map(host_key)) if curated is not None and len(live) else set()
    return {
        "resolving_rate_up": round(rest["status"].isin(RESOLVING).mean(), 4) if len(rest) else None,
        "hosts_down": len(down), "hosts_down_endpoints": int(on_down.sum()), "hosts_down_curated": len(cur_hosts),
        "_down": down, "_down_curated": cur_hosts,
    }


def look_targets(results: dict, down: set, cur_urls: list[str], cap: int = LOOK_MAX) -> tuple[dict, list[str]]:
    """Which URLs to look at: one failing service per down host, then each curated service not answering.
    Returns ({host: url}, [urls in order])."""
    by_host = {}
    for (svc, _), v in sorted(results.items()):
        h = host_key(svc)
        if h in down and v[0] == "fail" and h not in by_host:
            by_host[h] = svc
    urls = list(dict.fromkeys([*cur_urls, *[by_host[h] for h in sorted(by_host)]]))[:cap]
    return {h: u for h, u in by_host.items() if u in urls}, urls


def report(st: pd.DataFrame, outcomes, results, down, retag_n, retag_note, today, secs, stats, n_due,
           retiring: dict | None = None, looks: dict | None = None) -> tuple[str, dict]:
    """looks: {service url or host: what it said today} (look_at); shown under curated and down-host lines."""
    looks = looks or {}
    retiring = retiring or {"due": 0, "cap": None, "held": False, "curated": []}
    oc = Counter(s for _, s in outcomes)
    checked = st[st["last_checked"].notna() & (st["last_checked"] != "")]
    live = checked[~checked["retired"]]
    res_rate = lambda d: round(d["status"].isin(RESOLVING).mean(), 4) if len(d) else None  # noqa: E731
    svc_today = Counter(v[0] for v in results.values())
    newly = int((st["retired_at"] == today.isoformat()).sum())
    revived = int(st["detail"].astype(str).str.startswith("revived").sum() if len(st) else 0)
    by_proto = live.groupby("protocol")["status"].apply(lambda s: round(s.isin(RESOLVING).mean(), 3)).to_dict()
    dc = st["data_check"].value_counts().to_dict()
    h = {
        "date": today.isoformat(), "services_due": n_due, "services_checked": sum(svc_today.values()),
        "endpoints_checked_today": len(outcomes), "endpoints_total": len(st),
        "endpoints_ever_checked": len(checked), "resolving_rate": res_rate(live),
        "retired_total": int(st["retired"].sum()), "retired_today": newly, "revived_today": revived,
        "text_changes_today": retag_n, "requests": stats.get("requests", 0), "minutes": round(secs / 60, 1),
        "second_look": stats.get("second_look", 0), "second_look_ok": stats.get("second_look_ok", 0),
    }
    fails = live[live["status"].isin(FAILING)]
    cur = st[(st["match_key"] != st["uid"]) & st["status"].isin(FAILING | {"unmatched"})] if "match_key" in st.columns \
        else st.iloc[0:0]
    h["curated_not_ok"] = len(cur)
    osp = outage_split(live, (live["match_key"] != live["uid"]) if "match_key" in live.columns else None)
    h.update({k: v for k, v in osp.items() if not k.startswith("_")})
    down_by_ep = live["service_url"].map(host_key).loc[lambda x: x.isin(osp["_down"])].value_counts()
    top = fails["service_url"].map(lambda u: urlsplit(u).netloc).value_counts().head(15)
    lines = [
        f"# Liveness sweep {today.isoformat()}", "",
        f"- Services checked today: {h['services_checked']:,} of {n_due:,} due ({h['minutes']} min, {h['requests']:,} requests)",
        *([f"- Stopped at the time limit: {stats['cut_at_deadline']:,} services were cut off mid-check and stay due"]
          if stats.get("cut_at_deadline") else []),
        f"- Service results today: " + ", ".join(f"{k} {v:,}" for k, v in svc_today.most_common()),
        f"- Endpoints checked today: {len(outcomes):,}: " + ", ".join(f"{k} {v:,}" for k, v in oc.most_common()),
        f"- Second look (slow retry of failed services): {h['second_look_ok']:,} of {h['second_look']:,} answered",
        "",
        *([f"- **Curated endpoints not answering: {len(cur)}.** Tobler names these directly, so each needs a look today "
           f"(a moved layer means repointing the record and pinning its id in vocab/record_ids.yaml):"]
          + [f"  - {r.dataset_id} {r.status} ({r.detail}; since {_day(r.first_fail) or _day(r.last_checked)}): {r.service_url}"
             + (f" (said today: {looks[r.service_url]})" if r.service_url in looks else "")
             + (f" (a layer with the same title is now at {r.moved_hint_url})" if isinstance(getattr(r, "moved_hint_url", None), str) else "")
             for r in cur.sort_values(["status", "dataset_id"]).head(40).itertuples()]
          + ([f"  - and {len(cur) - 40} more"] if len(cur) > 40 else []) + [""]
          if len(cur) else ["- Curated endpoints: all answering", ""]),
        f"- Published endpoints: {len(st):,}; checked at least once: {len(checked):,} ({len(checked) / max(len(st), 1):.0%})",
        f"- **Resolving at last check: {h['resolving_rate']:.1%}** of checked endpoints that aren't retired (target 98%)" if h["resolving_rate"] is not None else "- Resolving: nothing checked yet",
        *([f"- **Resolving without wholly-down hosts: {h['resolving_rate_up']:.1%}** (floor 97%; atlas/watch.py). "
           f"Wholly down (50%+ of 20+ endpoints failing at last check): {h['hosts_down']:,} hosts holding "
           f"{h['hosts_down_endpoints']:,} endpoints, {h['hosts_down_curated']} of them with curated records"
           + (f" ({', '.join(sorted(osp['_down_curated']))})" if osp["_down_curated"] else "") + ". Largest: "
           + ", ".join(f"{k} {v:,}" for k, v in down_by_ep.head(8).items())]
          if h.get("resolving_rate_up") is not None else []),
        f"- By protocol: " + ", ".join(f"{k} {v:.1%}" for k, v in sorted(by_proto.items())),
        f"- Data checks on record (one sampled layer per service per visit): " + ", ".join(f"{k} {v:,}" for k, v in dc.items()),
        f"- Retired: {h['retired_total']:,} endpoints ({newly:,} today); revived today: {revived:,}",
        *([f"- **Retirements held: {retiring['due']:,} endpoints came due to retire today, over the cap of "
           f"{retiring['cap']:,}. None were retired and this run fails on purpose.** Look at the failing hosts below; "
           f"if they are really gone, set RETIRE_CAP above {retiring['due']:,} in runs/sweep.env for one run."]
          if retiring["held"] else []),
        *([f"- **Curated endpoints failing long enough to retire: {len(retiring['curated'])}.** The sweep never "
           f"retires a curated record; each needs a look: "
           + "; ".join(f"{d} {u} (failing since {ff})" for _, d, u, ff in retiring["curated"][:20])
           + (f"; and {len(retiring['curated']) - 20} more" if len(retiring["curated"]) > 20 else "")]
          if retiring["curated"] else []),
        f"- Failing but not yet retired: {len(fails):,}",
        f"- Hosts down today (80%+ of 20+ services failed): {', '.join(sorted(down)) or 'none'}",
        *([f"  - {d} said: {looks[d]}" for d in sorted(down) if d in looks]),
        f"- Publisher text changes today: {retag_n:,} datasets. {retag_note}",
        "", "## Hosts with most failing endpoints", "",
        *[f"- {k}: {v:,}" for k, v in top.items()],
        "", "Rules: curated endpoints rechecked every night; others every 7 days if resolving, every 3 if failing, every 28",
        "if retired. Retired after 3 failed",
        "checks over 14+ days (30 when the whole host was down). Robots.txt refusals are not failures.",
    ]
    return "\n".join(lines) + "\n", h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", required=True, help="published datasets (passing, before liveness is applied)")
    ap.add_argument("--layers", required=True, help="combined layers with uid, title, abstract")
    ap.add_argument("--state", default="")
    ap.add_argument("--history", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--minutes", type=float, default=240)
    ap.add_argument("--max-services", type=int, default=45_000)
    ap.add_argument("--retag-cap", type=int, default=50_000, help="above this many changed datasets, don't re-tag (ask first)")
    ap.add_argument("--retire-cap", type=int, default=RETIRE_CAP, help="above this many retirements in one run, retire none and say so")
    ap.add_argument("--today", default="")
    ap.add_argument("--started", default="", help="run start time for history.csv (default: when this script started)")
    ap.add_argument("--only-host", default="", help="testing: only services on hosts containing this text")
    a = ap.parse_args()
    t0 = time.monotonic()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    today = date.fromisoformat(a.today) if a.today else date.today()

    pop = population(a.datasets, a.layers)
    st = load_state(a.state)
    # --only-host narrows what is checked, never the state: everything else is carried over untouched
    sel = pop[pop["service_url"].str.contains(a.only_host, regex=False)] if a.only_host else pop
    services = due_services(sel, st, today, a.max_services, seed=7)
    print(f"{len(pop):,} endpoints; {len(services):,} services due today", flush=True)
    week = (today - date(2026, 1, 5)).days // 7
    results, stats = asyncio.run(run_checks(services, t0 + a.minutes * 60, week))
    print(f"checked {len(results):,} services", flush=True)
    st, outcomes, retag, down, retiring = apply(pop, st, results, today, a.retire_cap)

    changes = st[st["cur_title"].notna() | st["cur_abstract"].notna()][
        ["uid", "dataset_id", "orig_title", "orig_abstract", "cur_title", "cur_abstract", "text_changed"]]
    changes.to_parquet(out / "changes.parquet")
    note = ""
    rt = patched_datasets(a.datasets, changes, retag) if retag else None
    if rt is not None and len(rt):
        if len(rt) <= a.retag_cap:
            rt.to_parquet(out / "retag.parquet")
            note = f"{len(rt):,} sent for re-tagging (~${len(rt) * 0.09 / 1000:.2f})."
        else:
            note = f"{len(rt):,} is over the re-tag cap of {a.retag_cap:,}: not re-tagged, needs a look."
    st[STATE_COLS].to_parquet(out / "state.parquet", compression="zstd")
    looks = {}
    try:  # a look that goes wrong must never cost the night's state or report
        cur_urls = sorted(set(st.loc[(st["match_key"] != st["uid"]) & st["status"].isin(FAILING), "service_url"]))
        hosts, urls = look_targets(results, down, cur_urls)
        if urls:
            said = asyncio.run(look_at(urls))
            looks = {**said, **{h: said[u] for h, u in hosts.items()}}
            print(f"looked at {len(urls)} failing services: what each said is in REPORT.md", flush=True)
    except Exception as e:
        print(f"looking at failing hosts went wrong ({type(e).__name__}: {e}); report without it", flush=True)
    md, h = report(st, outcomes, results, down, len(rt) if rt is not None else 0, note, today,
                   time.monotonic() - t0, stats, len(services), retiring, looks)
    (out / "REPORT.md").write_text(md)
    if retiring["held"]:  # the workflow publishes the state first, then fails on this file
        (out / "RETIRE_HELD").write_text(f"{retiring['due']} due to retire, cap {retiring['cap']}\n")
    h = {**h, "retire_due": retiring["due"], "retire_held": int(retiring["held"]), "curated_due": len(retiring["curated"])}
    # one line per run, not per date: a delayed scheduled run can land on the same UTC day as a manual one, and both
    # are worth keeping. "started" (UTC) tells them apart; it also shows how late GitHub started a scheduled run.
    h = {**h, "trigger": os.environ.get("GITHUB_EVENT_NAME", ""), "started": a.started or time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(time.time() - (time.monotonic() - t0)))}
    hist = pd.read_csv(a.history) if a.history and Path(a.history).exists() else pd.DataFrame()
    hist = pd.concat([hist, pd.DataFrame([h])])
    hist.to_csv(out / "history.csv", index=False)
    print(md)


if __name__ == "__main__":
    main()
