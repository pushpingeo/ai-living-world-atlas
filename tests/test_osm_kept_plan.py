"""Planning the OpenStreetMap copy from a kept plan when Geofabrik refuses the runner."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "osm"))
import kept_plan  # noqa: E402

SPEC = {"markets": {"uk": {"roots": ["great-britain", "ireland-and-northern-ireland"], "skip": ["x"]}, "nl": {"roots": ["netherlands"]}}}
PLAN = {"market": "uk", "regions": [{"id": f"r{i}", "pbf": f"https://example/r{i}.osm.pbf", "shard": i % 6, "geometry": None} for i in range(7)]}


def test_a_kept_plan_gives_the_same_extracts_dealt_into_this_runs_shards():
    kept = kept_plan.keep(PLAN, "uk", SPEC, today="2026-11-26")
    out = kept_plan.reuse(kept, "uk", 3, SPEC)
    assert [r["id"] for r in out["regions"]] == [r["id"] for r in PLAN["regions"]]
    assert [r["shard"] for r in out["regions"]] == [0, 1, 2, 0, 1, 2, 0]
    assert out["planned_from"] == "plan kept on 2026-11-26"


def test_it_refuses_another_markets_plan():
    kept = kept_plan.keep(PLAN, "uk", SPEC, today="2026-11-26")
    with pytest.raises(ValueError):
        kept_plan.reuse(kept, "nl", 6, SPEC)


def test_it_refuses_when_the_markets_roots_have_changed():
    kept = kept_plan.keep(PLAN, "uk", SPEC, today="2026-11-26")
    changed = {"markets": {"uk": {"roots": ["great-britain"], "skip": ["x"]}}}
    with pytest.raises(ValueError, match="have changed"):
        kept_plan.reuse(kept, "uk", 6, changed)


def test_the_real_spec_has_every_weekly_market():
    for m in ("uk", "nl", "au", "us"):
        assert kept_plan.market_def(m)["roots"]
