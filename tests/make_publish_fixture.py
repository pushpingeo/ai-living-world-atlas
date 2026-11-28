"""Build the small fixture the publish-step test runs on (tests/fixtures/publish), from the real published waves.

Needs the waves fetched first: `bash .github/actions-fetch.sh` (about 3 minutes; fills /tmp/waves and /tmp/liveness).
Then: `python tests/make_publish_fixture.py`, and `UPDATE_GOLDEN=1 python -m pytest tests/test_publish.py` to record
the output. Only needed when the fixture should cover something new; the test itself needs nothing from the network.

It runs each publish step (atlas/combine.py) over the whole index, notes which datasets each step changes, and keeps a
few of each kind plus some that nothing touches. The real liveness state had no retired endpoints when this was
written (28 Nov 2026), so a few endpoints are marked retired by hand here to cover that path.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from atlas import combine, hand_fixes, licences, sampling, titles  # noqa: E402
from atlas.sweep import FAILING  # noqa: E402

WAVES, LIVE, OUT = Path("/tmp/waves"), Path("/tmp/liveness"), ROOT / "tests/fixtures/publish"
PER = 4  # datasets kept per kind of change


def first(ids, n=PER):
    return sorted(set(ids))[:n]


def main():
    order = [b.strip() for b in (ROOT / "runs/published.txt").read_text().splitlines() if b.strip() and not b.startswith("#")]
    # passing rows only (Europe alone has 2.5M that don't pass); a few failing rows are added from a small wave below
    have = [b for b in order if (WAVES / f"{b}.datasets.parquet").exists()]
    # shapes aren't needed to see what each step changes, and they are most of the memory
    allds = pd.concat([pd.DataFrame(gpd.read_parquet(WAVES / f"{b}.datasets.parquet", filters=[("q_pass", "==", True)])
                                    .drop(columns=["geometry", "bbox"], errors="ignore")).assign(_wave=b)
                       for b in have], ignore_index=True)
    fails = gpd.read_parquet(WAVES / "spike-emodnet.datasets.parquet", filters=[("q_pass", "==", False)])
    ds = allds.drop_duplicates("dataset_id")
    pick: dict[str, list] = {}

    # earlier wave already holds every endpoint: keep the dropped one and the one that covers it
    kept = combine.drop_covered(ds)
    dropped = ds[~ds["dataset_id"].isin(kept["dataset_id"])]
    cov = []
    uid_owner = {}
    for did, eps in zip(kept["dataset_id"], kept["endpoints"]):
        for e in json.loads(eps):
            uid_owner.setdefault(e.get("uid"), did)
    for did, eps in zip(dropped["dataset_id"], dropped["endpoints"]):
        owners = {uid_owner.get(e.get("uid")) for e in json.loads(eps)}
        if len(owners) == 1 and None not in owners and len(json.loads(eps)) <= 3:
            cov.append((did, owners.pop()))
    cov = sorted(cov)[:3]
    pick["covered by an earlier wave"] = [x for pair in cov for x in pair]
    ds = kept

    st = pd.read_parquet(LIVE / "state.parquet")
    ch = pd.read_parquet(LIVE / "changes.parquet")
    failing = set(st.loc[st["status"].isin(FAILING), "uid"])
    refused = set(st.loc[st["data_detail"].astype(str).str.contains("query refused", regex=False), "uid"])
    small = ds[ds["n_endpoints"] <= 4]
    eps_of = {d: [e["uid"] for e in json.loads(j)] for d, j in zip(small["dataset_id"], small["endpoints"])}
    pick["failing endpoint"] = first(d for d, u in eps_of.items() if set(u) & failing)
    pick["query refused"] = first(d for d, u in eps_of.items() if set(u) & refused)
    pick["publisher text edit"] = first(set(ch["dataset_id"]) & set(eps_of), 6)
    multi = sorted(d for d, u in eps_of.items() if len(u) >= 2 and not set(u) & failing)[:2]
    single = sorted(d for d, u in eps_of.items() if len(u) == 1 and not set(u) & failing)[:2]
    pick["retired (set by hand in the fixture)"] = multi + single
    retire_uids = {eps_of[d][0] for d in multi} | {eps_of[d][0] for d in single}

    t, splits = titles.fix_titles(ds)
    before = dict(zip(ds["dataset_id"], ds["title"]))
    pick["status word added to title"] = first(d for d, ti in zip(t["dataset_id"], t["title"]) if d in before and before[d] != ti and d not in splits.values())
    pick["split by status word"] = first(set(splits.values()) & set(small["dataset_id"]))
    ds = t

    r = licences.recognise(ds)
    pick["licence now open"] = first(r.loc[r["open_licence"] & ~ds["open_licence"].fillna(False).astype(bool), "dataset_id"], 8)
    pick["licence no longer open (NC or ND)"] = first(r.loc[~r["open_licence"] & ds["open_licence"].fillna(False).astype(bool), "dataset_id"], 6)
    i = licences.infer(r)
    inferred = i["licence"].astype(str).str.startswith("US federal government work") & ~r["licence"].astype(str).str.startswith("US federal government work")
    pick["US federal, inferred open"] = first(i.loc[inferred, "dataset_id"], 6)
    fed = (r["publisher_type"] == "central-gov") & (r["country"] == "US") & ~r["open_licence"]
    pick["US federal, not inferred (credit names someone else)"] = first(r.loc[fed & ~inferred, "dataset_id"], 6)
    o = licences.overrides(i)
    changed = (o["licence"].astype(str) != i["licence"].astype(str)) | (o["attribution"].astype(str) != "") | (o["terms"].astype(str) != "")
    oc = o[changed].sort_values("dataset_id").drop_duplicates(["licence", "attribution", "terms"])
    pick["recorded licence, attribution or terms (one per distinct result)"] = list(oc["dataset_id"])
    s = sampling.add_sample(o)
    pick["returns a value at a point"] = first(s.loc[s["endpoints"] != o["endpoints"], "dataset_id"])
    p = hand_fixes.publisher_types(s)
    pc = p[p["publisher_type"] != s["publisher_type"]].sort_values("dataset_id").drop_duplicates("publisher_type")
    pick["hand-set publisher type"] = list(pc["dataset_id"])

    tags = pd.concat([pd.read_parquet(f).assign(_file=f.name) for f in sorted(WAVES.glob("*.tags.parquet")) if f.stat().st_size], ignore_index=True)
    tags = tags.drop(columns=[c for c in tags.columns if c.startswith("__")])
    latest = tags.sort_values("tagged_at", kind="stable").drop_duplicates("dataset_id", keep="last")
    fx = hand_fixes.apply(latest, p)
    was = dict(zip(latest["dataset_id"], latest["concepts"].map(lambda c: list(c) if c is not None else [])))
    pick["hand-set concepts"] = first((d for d, c in zip(fx["dataset_id"], fx["concepts"]) if list(c) != was[d]), 8)
    pick["tagged more than once (newest wins)"] = first(tags.loc[tags["dataset_id"].duplicated(keep=False) & tags["dataset_id"].isin(set(p["dataset_id"])), "dataset_id"])
    pick["curated records"] = first(p.loc[p["endpoints"].str.contains('"manual_check"|"access": ?"restricted"|osm-copy-', regex=True), "dataset_id"], 6)
    pick["below the quality bar (left out)"] = first(fails.loc[fails["n_endpoints"] <= 2, "dataset_id"], 3)
    taken = {x for v in pick.values() for x in v}
    pick["untouched"] = [d for b in have for d in first(set(ds.loc[(ds["_wave"] == b) & (ds["n_endpoints"] <= 3), "dataset_id"]) - taken, 2)]

    ids = {x for v in pick.values() for x in v}
    # a split dataset's other half is made by the publish step itself; a huge collection would bloat the fixture
    big = set(allds.loc[allds["dataset_id"].isin(ids) & (allds["endpoints"].str.len() > 60_000), "dataset_id"])
    ids -= big
    all_eps = allds.loc[allds["dataset_id"].isin(ids), "endpoints"].tolist() + fails.loc[fails["dataset_id"].isin(ids), "endpoints"].tolist()
    del allds, ds, kept, t, r, i, o, s, p, small, dropped, latest, fx
    import gc
    gc.collect()
    import pyarrow.dataset as pads
    import pyarrow.parquet as pq
    (OUT / "waves").mkdir(parents=True, exist_ok=True)
    for f in (OUT / "waves").glob("*.parquet"):
        f.unlink()
    n = 0
    for k, b in enumerate(order):
        if b not in have:
            continue
        # scanned in batches: reading a big wave whole to pick a few rows runs out of memory
        src = pads.dataset(WAVES / f"{b}.datasets.parquet")
        tb = src.to_table(filter=pads.field("dataset_id").isin(sorted(ids)), batch_size=20_000)
        pq.write_table(tb.replace_schema_metadata(src.schema.metadata), "/tmp/_fx_wave.parquet")
        w = gpd.read_parquet("/tmp/_fx_wave.parquet")
        if len(w):
            # outlines are not what this test is about: keep each dataset's bounding box as its shape
            w = w.assign(geometry=w.geometry.envelope)
            w.to_parquet(OUT / "waves" / f"{k:02d}-{b}.datasets.parquet", compression="zstd")
            n += len(w)
    import duckdb  # the layer files are too big to read whole
    con = duckdb.connect()
    con.execute("set memory_limit='1500MB'; set threads=2")
    con.register("want", pd.DataFrame({"dataset_id": sorted(ids)}))
    ly = pd.concat([con.execute("select uid, dataset_id, fields[1:5] as fields, title, abstract, geometry_type "
                                f"from read_parquet('{f}') where dataset_id in (select dataset_id from want)").df()
                    for f in sorted(WAVES.glob("*.layers.parquet"))], ignore_index=True).drop_duplicates("uid")
    ly.to_parquet(OUT / "layers.parquet", compression="zstd", index=False)
    tags[tags["dataset_id"].isin(ids)].drop(columns="_file").to_parquet(OUT / "tags.parquet", compression="zstd", index=False)
    (OUT / "liveness").mkdir(exist_ok=True)
    uids = {e["uid"] for j in all_eps for e in json.loads(j)}
    fs = st[st["uid"].isin(uids)].copy()
    hit = fs["uid"].isin(retire_uids)
    fs.loc[hit, ["status", "retired", "retired_at", "detail"]] = ["fail", True, "2026-11-28", "fixture: retired by hand"]
    fs.to_parquet(OUT / "liveness" / "state.parquet", compression="zstd", index=False)
    ch[ch["dataset_id"].isin(ids)].to_parquet(OUT / "liveness" / "changes.parquet", compression="zstd", index=False)
    listing = {k: [d for d in v if d in ids] for k, v in pick.items()}
    (OUT / "WHY.json").write_text(json.dumps(listing, indent=1) + "\n")
    print(f"{n} datasets in the fixture ({len(big)} left out as too big)")
    for k, v in listing.items():
        print(f"  {len(v):3d}  {k}")


if __name__ == "__main__":
    main()
