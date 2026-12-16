"""fetch_features' ArcGIS paging (Tobler's ask, 16 Dec ~09:30): a page that fails must leave "there may be more" set,
never clear it. Runs the Worker's mergePages from its own source through tests/paging_driver.mjs."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

DRIVER = Path(__file__).with_name("paging_driver.mjs")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def feats(n, start=0):
    return [{"attributes": {"i": start + i}} for i in range(n)]


def run(gj, got):
    out = subprocess.run(["node", str(DRIVER)], input=json.dumps([{"gj": gj, "got": got}]),
                         capture_output=True, text=True, check=True)
    r = json.loads(out.stdout)[0]
    return r["result"], r["gj"]


def first():
    return {"features": feats(3), "exceededTransferLimit": True}


def test_all_pages_with_more():
    res, gj = run(first(), [{"features": feats(3, 3), "exceededTransferLimit": True}] * 2)
    assert res == {"added": 2, "stop": False, "failed": False, "dropped": 0}
    assert len(gj["features"]) == 9 and gj["exceededTransferLimit"] is True


def test_last_page_clears_more():
    res, gj = run(first(), [{"features": feats(3, 3), "exceededTransferLimit": True}, {"features": feats(1, 6)},
                            {"features": feats(3, 7), "exceededTransferLimit": True}])
    assert res == {"added": 2, "stop": True, "failed": False, "dropped": 0}
    assert len(gj["features"]) == 7 and gj["exceededTransferLimit"] is False


@pytest.mark.parametrize("bad", [None, {"error": {"code": 500, "message": "x"}}, {}])
def test_failed_page_keeps_more(bad):
    res, gj = run(first(), [{"features": feats(3, 3), "exceededTransferLimit": True}, bad,
                            {"features": feats(1, 9)}])
    assert res == {"added": 1, "stop": True, "failed": True, "dropped": 0}
    # the page after the gap is not added: features stay contiguous in the server's order
    assert [f["attributes"]["i"] for f in gj["features"]] == list(range(6))
    assert gj["exceededTransferLimit"] is True


def test_failed_first_extra_page():
    res, gj = run(first(), [None])
    assert res == {"added": 0, "stop": True, "failed": True, "dropped": 0}
    assert gj["exceededTransferLimit"] is True


def test_geojson_properties_flag():
    gj0 = {"features": feats(3), "properties": {"exceededTransferLimit": True}}
    res, gj = run(gj0, [None])
    assert res["failed"] and gj["properties"]["exceededTransferLimit"] is True
    res, gj = run({"features": feats(3), "properties": {"exceededTransferLimit": True}},
                  [{"features": feats(2, 3), "properties": {}}])
    assert res == {"added": 1, "stop": True, "failed": False, "dropped": 0}
    assert gj["properties"]["exceededTransferLimit"] is False


def test_repeated_features_are_left_out_and_counted():
    # DCCEEW's SNES layer, 16 Dec: pages overlap (offset 7 repeats three of the first page's records)
    gj0 = {"features": [{"id": i} for i in (113, 212, 213, 220, 316, 340, 415)], "exceededTransferLimit": True}
    res, gj = run(gj0, [{"features": [{"id": i} for i in (316, 340, 415, 439)], "exceededTransferLimit": True},
                        {"features": [{"id": i} for i in (415, 439, 450)], "exceededTransferLimit": True}])
    assert res == {"added": 2, "stop": False, "failed": False, "dropped": 5}
    assert [f["id"] for f in gj["features"]] == [113, 212, 213, 220, 316, 340, 415, 439, 450]


def test_object_id_in_attributes_or_properties():
    gj0 = {"features": [{"attributes": {"OBJECTID": 1}}, {"properties": {"fid": 2}}], "exceededTransferLimit": True}
    res, gj = run(gj0, [{"features": [{"attributes": {"OBJECTID": 1}}, {"properties": {"FID": 2}}, {"attributes": {"x": 1}}]}])
    assert res["dropped"] == 2 and len(gj["features"]) == 3


def test_features_without_an_id_are_all_kept():
    res, gj = run(first(), [{"features": feats(3)}])  # same attributes, no object id: can't tell, so kept
    assert res["dropped"] == 0 and len(gj["features"]) == 6
