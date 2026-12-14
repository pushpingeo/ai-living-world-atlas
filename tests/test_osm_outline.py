"""The OSM copy's outline: no slivers between extracts, no narrow holes, and extracts that aren't split.

9 Dec 2026: Geofabrik's English county outlines didn't meet. What lay between them was in no file, and the outline
grew 210 strips along county borders that sent Tobler's searches to Overpass. Nothing failed, so nobody saw it."""
import json
import sys
from pathlib import Path

import shapely
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "osm"))
import kept_plan  # noqa: E402
import plan  # noqa: E402
import publish  # noqa: E402


def outline_of(shapes):
    joined = shapely.union_all(shapes)
    return joined, joined.simplify(publish.TOL, preserve_topology=True).buffer(-publish.TOL).buffer(0)


def counties(gap):
    """Two counties side by side with `gap` degrees between them, closed in by a county above and one below."""
    return [box(-2, 52, -1 - gap / 2, 53), box(-1 + gap / 2, 52, 0, 53), box(-2, 52.9, 0, 53.5), box(-2, 51.5, 0, 52.1)]


def test_a_gap_between_two_extracts_is_a_sliver_and_a_narrow_hole_in_the_outline():
    joined, outline = outline_of(counties(0.0005))  # about 34 m
    c = publish.outline_check(joined, outline)
    assert not c["ok"]
    assert c["slivers"]["count"] == 1 and 20 < c["slivers"]["widest_m"] < 60
    assert c["narrow_holes"]["count"] == 1 and c["narrow_holes"]["widest_m"] > 1000  # the 1 km shrink widened it
    assert c["holes"] == 1


def test_extracts_that_overlap_leave_nothing():
    joined, outline = outline_of(counties(-0.01))
    c = publish.outline_check(joined, outline)
    assert c["ok"] and c["holes"] == 0 and c["slivers"]["count"] == 0


def test_a_sea_between_extracts_is_a_hole_but_not_a_fault():
    joined, outline = outline_of(counties(0.5))  # about 34 km of water, like the Irish Sea
    c = publish.outline_check(joined, outline)
    assert c["ok"] and c["holes"] == 1


def test_an_estuary_narrow_at_one_end_passes_because_it_is_wide_at_the_other():
    land = box(-3, 51, -1, 52).difference(shapely.Polygon([(-2.9, 51.45), (-2.0, 51.5), (-2.9, 51.6)]))  # 17 km down to nothing
    c = publish.outline_check(land, land)
    assert c["ok"] and c["holes"] == 1


INDEX = {"features": [{"properties": {"id": i, **({"parent": p} if p else {})}} for i, p in
                      [("britain", None), ("england", "britain"), ("scotland", "britain"), ("kent", "england"), ("surrey", "england")]]}


def test_an_extract_in_the_whole_list_is_not_split_into_its_counties():
    ids = lambda ls: [f["properties"]["id"] for f in ls]
    assert ids(plan.leaves(INDEX, ["britain"])[0]) == ["kent", "surrey", "scotland"]
    assert ids(plan.leaves(INDEX, ["britain"], whole=["england"])[0]) == ["england", "scotland"]


def test_great_britain_is_whole_in_the_real_spec_and_a_plan_kept_before_that_is_refused():
    spec = json.loads((Path(__file__).resolve().parents[1] / "osm/spec.json").read_text())
    assert spec["markets"]["uk"]["whole"] == ["great-britain"] and "great-britain" in spec["markets"]["uk"]["roots"]
    assert "whole" not in kept_plan.market_def("nl")  # so the plans already kept for the other markets still match
    old = {"market": "uk", "kept_on": "2026-11-29", "regions": [{"id": "kent"}], "market_def": {"roots": spec["markets"]["uk"]["roots"], "skip": []}}
    try:
        kept_plan.reuse(old, "uk", 6)
        assert False, "a county plan must not be reused once Great Britain is whole"
    except ValueError as e:
        assert "have changed" in str(e)


# 14 Dec 2026: gaps that were probed and recorded (a market's accepted_slivers) pass; a new, moved or grown one fails.
def _gap():
    joined, outline = outline_of(counties(0.0005))
    c = publish.outline_check(joined, outline)
    return joined, outline, c["slivers"]["largest"][0]["at"]


def test_an_accepted_sliver_passes_and_is_still_listed():
    joined, outline, at = _gap()
    c = publish.outline_check(joined, outline, accepted=[{"at": at, "max_area_km2": 200, "loses": "nothing"}])
    assert c["ok"] and c["slivers"]["count"] == 0 and c["narrow_holes"]["count"] == 0
    assert {a["kind"] for a in c["accepted"]} == {"sliver", "narrow_hole"} and c["accepted_not_seen"] == []


def test_a_gap_elsewhere_or_bigger_than_recorded_still_fails():
    joined, outline, at = _gap()
    far = publish.outline_check(joined, outline, accepted=[{"at": [at[0] + 0.5, at[1]], "max_area_km2": 50, "loses": "x"}])
    small = publish.outline_check(joined, outline, accepted=[{"at": at, "max_area_km2": 0.0001, "loses": "x"}])
    assert not far["ok"] and far["accepted_not_seen"] == [[at[0] + 0.5, at[1]]]
    assert not small["ok"]


def test_the_us_market_records_what_each_accepted_sliver_loses():
    us = json.loads((Path(__file__).resolve().parents[1] / "osm/spec.json").read_text())["markets"]["us"]
    assert len(us["accepted_slivers"]) == 8
    for a in us["accepted_slivers"]:
        assert len(a["at"]) == 2 and a["max_area_km2"] > 0 and a["loses"] and a["probed"]
