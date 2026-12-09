"""Keep a market's plan, and plan from the kept one when Geofabrik refuses a runner's request for its index.

Geofabrik refuses some of GitHub's runner addresses outright. The index (which extracts exist, their outlines and
addresses) hardly changes, so the plan made from it can be reused. plan.py's regions.json is kept on results/osm as
plan-<market>.json with the date and the market's roots and skip list from osm/spec.json. A later run that can't
fetch the index plans from it, unless the market's roots, skip list or whole list have changed since.

    python3 osm/kept_plan.py --keep regions.json plan-uk.json --market uk       # after a plan from a fresh index
    python3 osm/kept_plan.py plan-uk.json regions.json --market uk --shards 6   # when the index can't be fetched
"""
import argparse, json, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def market_def(market, spec=None):
    spec = spec or json.load(open(HERE / "spec.json"))
    md = spec["markets"][market]
    d = {"roots": list(md["roots"]), "skip": list(md.get("skip", ()))}
    # "whole" (extracts not split, 9 Dec) only when set, so the plans kept before it existed still match their markets
    if md.get("whole"): d["whole"] = list(md["whole"])
    return d


def keep(plan, market, spec=None, today=None):
    return {**plan, "kept_on": today or time.strftime("%Y-%m-%d", time.gmtime()), "market_def": market_def(market, spec)}


def reuse(kept, market, shards, spec=None):
    """The kept plan as a regions.json for this run, re-dealt into this run's shards. Raises ValueError when the kept
    plan was made for a different market or a different definition of it."""
    if kept.get("market") != market:
        raise ValueError(f"the kept plan is for {kept.get('market')}, not {market}")
    if kept.get("market_def") != market_def(market, spec):
        raise ValueError(f"{market}'s roots, skip list or whole list in osm/spec.json have changed since the plan was kept on {kept.get('kept_on')}")
    if not kept.get("regions"):
        raise ValueError("the kept plan has no extracts")
    regions = [{**r, "shard": i % shards} for i, r in enumerate(kept["regions"])]
    return {"market": market, "regions": regions, "planned_from": f"plan kept on {kept['kept_on']}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--market", required=True)
    ap.add_argument("--shards", type=int, default=6)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    src = json.load(open(a.src))
    try:
        out = keep(src, a.market) if a.keep else reuse(src, a.market, a.shards)
    except ValueError as e:
        print(f"::error::{e}"); return 7
    json.dump(out, open(a.out, "w"))
    print(f"{a.market}: {len(out['regions'])} extracts" + ("" if a.keep else f" in {min(a.shards, len(out['regions']))} shards, from the {out['planned_from']}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
