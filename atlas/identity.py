"""The endpoint register: every endpoint the atlas has ever published, keyed by where it is in the world (service
address + layer), with when it was first seen, which dataset it belongs to now and, once it leaves, when and why.
Rows are never deleted: an endpoint that leaves keeps its row with an end date (a tombstone), like geodatabase
archiving. Robustness plan phase 1 (design: claude/atlas-phase1-design-2026-12-15.md in the claude.ai project).

Two things come out of it for every published dataset:
  dataset_key  assigned once and carried forward. It starts equal to the dataset's id; after that a dataset keeps the
               key it had while any of its endpoints were in it last time, whatever its id does (today's id is the uid
               of whichever endpoint scored best, so a recrawl or regroup can change it). Split: the part holding the
               oldest endpoint keeps the key, the rest get new ones. Merge: the oldest key survives and the other is
               written to aliases.parquet pointing at it.
  first_seen   the earliest date any of its endpoints was seen: from the crawl (crawled_at) or a publish. The crawl
               branches only keep the latest crawl and the liveness backups start on 28 Nov, so dates before phase 1
               mean "on or before".

The register sits on the orphan branch results/identity (identity.parquet, aliases.parquet), written by deploy-mcp
after each database load and copied to R2 (atlas-backup/identity/). The MCP server's lookup_layer reads it from D1
(tables svc and ep, atlas/api_data.py).

Commands:
  python -m atlas.identity seed --snapshots /tmp/lv/*.parquet --out seed.parquet
      earliest liveness backup holding each endpoint (the first_seen backfill for the first register)
  python -m atlas.identity replay A.parquet B.parquet [C.parquet ...]
      key assignment over successive publishes' endpoint lists (uid, dataset_id): how many ids changed against how
      many dataset_keys changed
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

import pandas as pd

CURATED_LAYER = re.compile(r"^([a-z0-9][a-z0-9-]*):(\d+)$")  # as atlas/datasets.py (not imported: keeps this light)
OGC = {"wms", "wfs", "wmts", "wcs"}
FAILING = {"fail", "missing", "host-down"}

REGISTER_COLS = [
    "ekey", "skey", "service_url", "layer", "layer_title", "protocol", "curated", "dataset_id", "dataset_key",
    "first_seen", "first_seen_basis", "last_published", "last_ok", "failing_since",
    "gone_since", "gone_reason", "moved_skey", "moved_layer", "moved_url", "moved_basis", "moved_since",
]
ALIAS_COLS = ["old_key", "new_key", "since", "why"]

REASON_RETIRED, REASON_UNLISTED, REASON_DROPPED = "retired after failed checks", "layer no longer listed", "dropped from the index"
BASIS_NEW_LAYER, BASIS_REPOINTED, BASIS_TITLE = "same dataset, new layer", "repointed", "same title in the same service"

# Above this share of last publish's live endpoints leaving in one go, something upstream is more likely wrong (a wave
# that couldn't be read) than the world: the register is still written (a tombstone clears when the endpoint comes
# back, and keys and first_seen are kept on tombstones), but the run says so loudly.
GONE_WARN_SHARE = 0.05

# ---------------------------------------------------------------- addresses
# Keep in step with the Worker's parseAddress (worker/src/index.js, "lookup by address"): tests/test_identity.py runs
# both on the same table.
_ARC = re.compile(r"^(.*/(?:mapserver|featureserver|imageserver|vectortileserver))(?:/(\d+))?(?:/query)?$")
_ARC_ANY = re.compile(r"/(?:mapserver|featureserver|imageserver|vectortileserver)(?:/|$)", re.I)
_OAPI = re.compile(r"^(.*)/collections/([^/]+)(?:/items(?:/[^/]*)?)?$")
_LAYER_PARAMS = ("typenames", "typename", "layers", "layer", "coverageid", "coverage", "identifier")


def parse_address(url: str) -> tuple[str, str]:
    """A service or layer address -> (service, layer). The service is host + path with no scheme (so http and https
    meet), host lower-cased, trailing slashes, query and a trailing /query dropped; ArcGIS REST paths are lower-cased
    too (ArcGIS servers ignore case). The layer is an ArcGIS layer number, an OGC API collection, or an OGC layer or
    type name from the query (typeName, layers, coverageId...) or the "#name" the atlas writes; "" when none."""
    u = str(url or "").strip()
    if u and "://" not in u:
        u = "https://" + u  # pasted without a scheme
    p = urlsplit(u)
    host = p.netloc.lower()
    path = re.sub(r"/+", "/", unquote(p.path)).rstrip("/")
    if _ARC_ANY.search(path):
        path = path.lower()
        m = _ARC.match(path)
        if m:
            return host + m.group(1), m.group(2) or ""
    m = _OAPI.match(path)
    if m:
        return host + m.group(1), m.group(2)
    layer = ""
    q = {k.lower(): v for k, v in parse_qsl(p.query, keep_blank_values=False)}
    for k in _LAYER_PARAMS:
        if q.get(k):
            layer = q[k].split(",")[0].strip()
            break
    if not layer and p.fragment:
        layer = unquote(p.fragment).strip()
    if path.endswith("/query") and not layer:
        path = path[: -len("/query")]
    return host + path, layer


def skey_of(service: str) -> str:
    return hashlib.sha1(service.encode()).hexdigest()[:16]


def _info(e: dict) -> dict:
    v = e.get("info") or {}
    if isinstance(v, str):
        try:
            v = json.loads(v or "{}") or {}
        except ValueError:
            v = {}
    return v if isinstance(v, dict) else {}


def endpoint_address(e: dict) -> tuple[str, str]:
    """(service, layer) for a published endpoint. Its layer address first; for an OGC endpoint given as the bare
    service, the layer it names (info.type_name, its layer_name when that isn't a curated "<record>:<n>", or the
    layer in its sample_url)."""
    svc, layer = parse_address(e.get("url") or e.get("service_url") or "")
    proto = e.get("protocol") or ""
    if not layer and proto in OGC:
        inf = _info(e)
        name = str(e.get("layer_name") or "")
        if inf.get("type_name"):
            layer = str(inf["type_name"])
        elif name and not CURATED_LAYER.match(name):
            layer = name
        else:
            _, layer = parse_address(str((inf.get("sample") or {}).get("sample_url") or ""))
    return svc, layer


def display_url(e: dict, service: str) -> str:
    """The service's address as people would write it: the endpoint's own service URL when it is the same service."""
    su = str(e.get("service_url") or "")
    if su and parse_address(su)[0] == service:
        return su.split("?")[0].split("#")[0].rstrip("/")
    return "https://" + service


# ---------------------------------------------------------------- endpoints of a publish
def endpoint_rows(ds: pd.DataFrame, titles: dict | None = None) -> pd.DataFrame:
    """One row per endpoint (first dataset wins for a uid in two): ekey, dataset_id, skey, service_url, layer,
    layer_title, protocol, curated."""
    titles = titles or {}
    rows, seen = [], set()
    for did, eps in zip(ds["dataset_id"], ds["endpoints"]):
        for e in json.loads(eps or "[]"):
            u = e.get("uid")
            if not u or u in seen:
                continue
            seen.add(u)
            svc, layer = endpoint_address(e)
            t = titles.get(u)
            rows.append((u, did, skey_of(svc), display_url(e, svc), layer, t if isinstance(t, str) else "",
                         e.get("protocol") or "", bool(CURATED_LAYER.match(str(e.get("layer_name") or "")))))
    return pd.DataFrame(rows, columns=["ekey", "dataset_id", "skey", "service_url", "layer", "layer_title", "protocol", "curated"])


# ---------------------------------------------------------------- dataset keys
def _new_key(did: str, *used: set) -> str:
    if not any(did in u for u in used):
        return did
    n = 0
    while True:
        k = hashlib.sha1(f"{did}|{n}".encode()).hexdigest()[:16]
        if not any(k in u for u in used):
            return k
        n += 1


def assign_keys(cur: pd.DataFrame, prev: pd.DataFrame, today: str) -> tuple[dict, list]:
    """cur: ekey, dataset_id (this publish). prev: the register (ekey, dataset_key, first_seen, gone_since), possibly
    empty. Returns ({dataset_id: dataset_key}, alias rows). See the module notes for the rules."""
    pk = dict(zip(prev["ekey"], prev["dataset_key"])) if len(prev) else {}
    pfs = dict(zip(prev["ekey"], prev["first_seen"].fillna("9999-99-99"))) if len(prev) else {}
    # how old a key is: the earliest first_seen of any endpoint that has carried it
    age: dict = {}
    for e, k in pk.items():
        f = pfs.get(e, "9999-99-99")
        if f < age.get(k, "9999-99-99~"):
            age[k] = f
    by_ds: dict = {}
    for e, d in zip(cur["ekey"], cur["dataset_id"]):
        by_ds.setdefault(d, []).append(e)
    # each dataset's candidate keys, oldest first; its claim on a key is as old as its oldest endpoint carrying it
    want, claim = {}, {}
    for d, es in by_ds.items():
        ks = {}
        for e in es:
            k = pk.get(e)
            if k is not None:
                ks[k] = min(ks.get(k, ("~", "~")), (pfs.get(e, "9999-99-99"), e))
        want[d] = sorted(ks, key=lambda k: (age.get(k, "9999"), k))
        for k, c in ks.items():
            claim.setdefault(k, []).append((c, d))
    winner = {k: min(cs)[1] for k, cs in claim.items()}  # split: the part with the oldest endpoint keeps the key
    used = set(pk.values())
    out, taken = {}, set()
    for d in sorted(by_ds):  # sorted: the same input always gives the same keys
        k = next((k for k in want[d] if winner.get(k) == d and k not in taken), None)
        if k is not None:
            out[d] = k
            taken.add(k)
    # no endpoint carried a key: the dataset's id still can. A curated record keeps its id when it is repointed by
    # hand (vocab/record_ids.yaml), so every endpoint is new but the record is the same one
    for d in sorted(by_ds):
        if d not in out and d in used and d not in taken and d not in winner:
            out[d] = d
            taken.add(d)
    for d in sorted(by_ds):
        if d not in out:
            k = _new_key(d, used, taken)
            out[d] = k
            taken.add(k)
    # a key that was live last time and is carried by no dataset now, but whose endpoints are in one: it was merged
    aliases = []
    live_prev = set(prev.loc[prev["gone_since"].isna(), "dataset_key"]) if len(prev) else set()
    now = set(out.values())
    cur_key = {e: out[d] for e, d in zip(cur["ekey"], cur["dataset_id"])}
    went = live_prev - now
    carried: dict = {}
    for e, kk in pk.items():
        if kk in went and e in cur_key:
            carried.setdefault(kk, set()).add(cur_key[e])
    for k in sorted(went):
        dest = sorted(carried.get(k, ()))
        if len(dest) == 1:
            aliases.append({"old_key": k, "new_key": dest[0], "since": today, "why": "merged"})
    return out, aliases


# ---------------------------------------------------------------- the register
def _d(v) -> str | None:
    """A date as YYYY-MM-DD, or None."""
    if v is None or (isinstance(v, float) and v != v):
        return None
    s = str(v)[:10]
    return s if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) else None


def empty_register() -> pd.DataFrame:
    return pd.DataFrame({c: pd.Series(dtype=bool if c == "curated" else object) for c in REGISTER_COLS})


def read_register(path) -> pd.DataFrame:
    if not path or not Path(path).exists() or not Path(path).stat().st_size:
        return empty_register()
    r = pd.read_parquet(path)
    for c in REGISTER_COLS:
        if c not in r.columns:
            r[c] = None
    return r[REGISTER_COLS]


def build(prev: pd.DataFrame, cur: pd.DataFrame, pre: pd.DataFrame, state: pd.DataFrame | None, today: str,
          crawled: dict | None = None, seed: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """prev: last register (may be empty). cur: endpoint_rows of this publish. pre: endpoint_rows before the liveness
    sweep took retired endpoints out (it supplies the address of endpoints retired this time, for their tombstone).
    state: the liveness state.parquet (uid, status, retired, retired_at, detail, last_ok, first_fail and, when the
    sweep recorded one, moved_hint_url and moved_hint_since). crawled: uid -> crawled_at. seed: uid -> earliest
    publish seen (the backfill). Returns (register, dataset fields [dataset_id, dataset_key, first_seen,
    first_seen_basis], aliases, counts)."""
    crawled, seed = crawled or {}, seed or {}
    prev = prev if len(prev) else empty_register()
    prev = prev.astype(object).where(prev.notna(), None)  # NaN is truthy: every "is it gone?" below reads None
    keys, aliases = assign_keys(cur[["ekey", "dataset_id"]], prev, today)
    st = {}
    if state is not None and len(state):
        cols = [c for c in ("uid", "status", "retired", "retired_at", "detail", "last_ok", "first_fail",
                            "moved_hint_url", "moved_hint_since") if c in state.columns]
        st = {r["uid"]: r for r in state[cols].to_dict("records")}
    old = {r["ekey"]: r for r in prev.to_dict("records")}
    rows, fresh = {}, set()  # fresh: published this time and not last time (never on the first register)
    counts = {"current": 0, "new": 0, "newly_gone": 0, "revived": 0, "moved": 0}

    def first(e, r_old):
        """(first_seen, basis): the earliest of the register's, the crawl's and the backfill's."""
        cands = []
        if r_old is not None and _d(r_old.get("first_seen")):
            cands.append((_d(r_old["first_seen"]), r_old.get("first_seen_basis") or "publish"))
        if _d(crawled.get(e)):
            cands.append((_d(crawled[e]), "crawl"))
        if _d(seed.get(e)):
            cands.append((_d(seed[e]), "publish"))
        return min(cands) if cands else (today, "publish")

    def hint(r, s):
        """The sweep's same-title evidence onto a register row."""
        u = s.get("moved_hint_url") if s else None
        if isinstance(u, str) and u and not r.get("moved_skey"):
            svc, layer = parse_address(u)
            r.update(moved_skey=skey_of(svc), moved_layer=layer, moved_url=u.split("#")[0].split("?")[0],
                     moved_basis=BASIS_TITLE, moved_since=_d(s.get("moved_hint_since")) or today)

    for r in cur.to_dict("records"):
        e = r["ekey"]
        o = old.get(e)
        s = st.get(e)
        fs, basis = first(e, o)
        failing = s is not None and (s.get("status") in FAILING or bool(s.get("retired")))
        row = {**r, "dataset_key": keys[r["dataset_id"]], "first_seen": fs, "first_seen_basis": basis,
               "last_published": today, "last_ok": _d(s.get("last_ok")) if s else (o or {}).get("last_ok"),
               "failing_since": (_d(s.get("first_fail")) or today) if failing else None,
               "gone_since": None, "gone_reason": None, "moved_skey": None, "moved_layer": None, "moved_url": None,
               "moved_basis": None, "moved_since": None}
        if failing and s.get("status") == "missing":
            hint(row, s)
        kind = "new" if o is None else "revived" if o.get("gone_since") else "current"
        counts[kind] += 1
        if kind != "current" and len(prev):
            fresh.add(e)
        rows[e] = row

    pre_rows = {r["ekey"]: r for r in pre.to_dict("records")} if pre is not None and len(pre) else {}
    for e in sorted(set(old) | set(pre_rows)):
        if e in rows:
            continue
        o, p, s = old.get(e), pre_rows.get(e), st.get(e)
        base = dict(o) if o is not None else {
            **p, "dataset_key": None, "first_seen": None, "first_seen_basis": None, "last_published": None,
            "last_ok": None, "failing_since": None, "gone_since": None, "gone_reason": None, "moved_skey": None,
            "moved_layer": None, "moved_url": None, "moved_basis": None, "moved_since": None}
        if o is None:  # first seen on its way out (an endpoint retired before the register existed)
            base["first_seen"], base["first_seen_basis"] = first(e, None)
            base["dataset_key"] = base["dataset_id"]
            base["last_published"] = today if p is not None else None
        if not base.get("gone_since"):
            counts["newly_gone"] += 1
            if s is not None and bool(s.get("retired")):
                base["gone_since"] = _d(s.get("retired_at")) or today
                base["gone_reason"] = REASON_UNLISTED if "no longer" in str(s.get("detail") or "") else REASON_RETIRED
            else:
                base["gone_since"], base["gone_reason"] = today, REASON_DROPPED
            if s is not None:
                base["last_ok"] = _d(s.get("last_ok")) or base.get("last_ok")
            base["failing_since"] = None
        if s is not None:
            hint(base, s)
        rows[e] = base

    # moved: a gone endpoint whose dataset lives on through an endpoint that arrived when or after it left, on the
    # same service (a new layer) or, for a curated record, anywhere (repointed by hand). A sibling that was there all
    # along isn't where it went. The first register has no order of events, so it marks none.
    live = [r for r in rows.values() if not r["gone_since"] and r["ekey"] in fresh]
    by_key: dict = {}
    for r in live:
        by_key.setdefault(r["dataset_key"], []).append(r)
    for r in rows.values():
        if not r["gone_since"] or r.get("moved_skey"):
            continue
        there = by_key.get(r["dataset_key"]) or []
        same = sorted([x for x in there if x["skey"] == r["skey"]], key=lambda x: (x["protocol"] != r["protocol"], x["layer"]))
        to, basis = None, None
        if same:
            to, basis = same[0], BASIS_NEW_LAYER
        elif r.get("curated") and there:
            to = sorted(there, key=lambda x: (x["protocol"] != r["protocol"], x["protocol"] == "landing", x["ekey"]))[0]
            basis = BASIS_REPOINTED
        if to is not None:
            r.update(moved_skey=to["skey"], moved_layer=to["layer"], moved_url=to["service_url"], moved_basis=basis,
                     moved_since=r["gone_since"])
    counts["moved"] = sum(1 for r in rows.values() if r.get("moved_skey"))
    reg = pd.DataFrame(list(rows.values()))
    for c in REGISTER_COLS:
        if c not in reg.columns:
            reg[c] = None
    reg = reg[REGISTER_COLS].sort_values("ekey", kind="stable").reset_index(drop=True)
    reg["curated"] = reg["curated"].fillna(False).astype(bool)

    live_df = reg[reg["gone_since"].isna()]
    f = live_df.groupby("dataset_id").agg(first_seen=("first_seen", "min"))
    basis_of = {}
    for d, fs_, b in zip(live_df["dataset_id"], live_df["first_seen"], live_df["first_seen_basis"]):
        if fs_ == f.at[d, "first_seen"] and basis_of.get(d) != "crawl":
            basis_of[d] = b
    fields = pd.DataFrame({"dataset_id": list(keys), "dataset_key": list(keys.values())})
    fields["first_seen"] = fields["dataset_id"].map(f["first_seen"])
    fields["first_seen_basis"] = fields["dataset_id"].map(basis_of)
    live_prev = int(prev["gone_since"].isna().sum()) if len(prev) else 0
    counts.update(datasets=len(fields), register=len(reg), aliases=len(aliases), gone_total=int(reg["gone_since"].notna().sum()),
                  live_prev=live_prev, warn=bool(live_prev and counts["newly_gone"] > GONE_WARN_SHARE * live_prev))
    return reg, fields, pd.DataFrame(aliases, columns=ALIAS_COLS), counts


def read_aliases(path) -> pd.DataFrame:
    if path and Path(path).exists() and Path(path).stat().st_size:
        return pd.read_parquet(path)
    return pd.DataFrame(columns=ALIAS_COLS)


def summary_line(c: dict) -> str:
    return (f"identity: {c['register']:,} endpoints in the register ({c['current'] + c['new'] + c['revived']:,} published: "
            f"{c['new']:,} new, {c['revived']:,} back; {c['gone_total']:,} gone, {c['newly_gone']:,} of them this time; "
            f"{c['moved']:,} marked moved); {c['datasets']:,} datasets keyed; {c['aliases']} keys merged")


# ---------------------------------------------------------------- one-off tools
def seed(snapshots: list[str]) -> pd.DataFrame:
    """uid -> the earliest liveness backup holding it (the file name's date: the sweep's publish was then or before)."""
    first: dict = {}
    for p in sorted(snapshots):
        m = re.search(r"(\d{4}-\d{2}-\d{2})", Path(p).name)
        if not m:
            continue
        for u in pd.read_parquet(p, columns=["uid"])["uid"]:
            first.setdefault(u, m.group(1))
    return pd.DataFrame({"uid": list(first), "first_published": list(first.values())})


def replay(snapshots: list[str]) -> list[dict]:
    """Key assignment over successive publishes' endpoint lists. For each step: datasets whose id changed (some
    endpoint was last time in a dataset with another id) against datasets whose dataset_key changed the same way."""
    out, reg, prev_ids = [], empty_register(), None
    for p in snapshots:
        day = (re.search(r"(\d{4}-\d{2}-\d{2})", Path(p).name) or [None, Path(p).stem])[1]
        cur = pd.read_parquet(p, columns=["uid", "dataset_id"]).drop_duplicates("uid").rename(columns={"uid": "ekey"})
        keys, aliases = assign_keys(cur, reg, day)
        cur = cur.assign(dataset_key=cur["dataset_id"].map(keys))
        if prev_ids is not None:
            j = cur.merge(prev_ids, on="ekey", how="inner", suffixes=("", "_was"))
            id_changed = j.loc[j["dataset_id"] != j["dataset_id_was"], "dataset_id"].nunique()
            key_changed = j.loc[j["dataset_key"] != j["dataset_key_was"], "dataset_key"].nunique()
            out.append({"from": prev_day, "to": day, "datasets": cur["dataset_id"].nunique(), "endpoints_both": len(j),
                        "ids_changed": int(id_changed), "keys_changed": int(key_changed), "aliases": len(aliases),
                        "datasets_new": int(cur.loc[~cur["ekey"].isin(prev_ids["ekey"]), "dataset_id"].nunique()),
                        "endpoints_gone": int((~prev_ids["ekey"].isin(cur["ekey"])).sum())})
        fs = reg.set_index("ekey")["first_seen"].to_dict() if len(reg) else {}
        reg = pd.DataFrame({"ekey": cur["ekey"], "dataset_key": cur["dataset_key"],
                            "first_seen": [fs.get(e, day) for e in cur["ekey"]], "gone_since": None})
        prev_ids, prev_day = cur[["ekey", "dataset_id", "dataset_key"]], day
    return out


def main():
    import argparse

    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("seed")
    s.add_argument("--snapshots", nargs="+", required=True)
    s.add_argument("--out", required=True)
    r = sub.add_parser("replay")
    r.add_argument("snapshots", nargs="+")
    a = ap.parse_args()
    if a.cmd == "seed":
        df = seed(a.snapshots)
        df.to_parquet(a.out, compression="zstd")
        print(f"seed: {len(df):,} endpoints; earliest {df['first_published'].min()}; "
              + ", ".join(f"{k} {v:,}" for k, v in df["first_published"].value_counts().sort_index().head(5).items()))
    else:
        for x in replay(a.snapshots):
            print(json.dumps(x))


if __name__ == "__main__":
    main()
