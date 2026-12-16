"""fetch_features on ArcGIS, end to end through the Worker's own readEndpoints (tests/fetch_driver.mjs, fake publisher).

- Size budget (16 Dec night, Tobler's SNES 503s): further pages only while the publisher's bytes stay under 8 MB,
  and an answer over 9 MB isn't parsed; both say so.
- layer_count (Tobler's F101, 14 Dec): an empty ArcGIS answer carries the whole layer's count, asked without
  geometry and without Tobler's `where`, or layer_count_error.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

DRIVER = Path(__file__).with_name("fetch_driver.mjs")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
LAYER = "https://pub.example/arcgis/rest/services/S/FeatureServer/0"
EP = {"protocol": "arcgis-featureserver", "url": LAYER, "capabilities": ["query"]}
D = {"licence": "CC BY 4.0"}
MB = 1_000_000


def run(*cases):
    out = subprocess.run(["node", str(DRIVER)], input=json.dumps(list(cases)), capture_output=True, text=True,
                         check=True)
    return json.loads(out.stdout)


def case(routes, limit=20, eps=(EP,), **a):
    return {"d": D, "a": {"id": "abc", **a}, "limit": limit, "eps": list(eps), "routes": routes}


def one(routes, **kw):
    return run(case(routes, **kw))[0]


COUNT = "returnCountOnly=true"


# ---- size budget ----

def test_big_pages_stop_after_the_first_and_say_so():
    # SNES: 7 species a page, ~8 MB a page with geometry
    r = one([{"match": "/query?", "page": {"features": 7, "pad": 8 * MB // 7, "more": True}}])
    res = r["result"]
    assert res["returned"] == 7 and res["may_be_more"] is True
    assert res["pages_note"].startswith("stopped after 1 page (8.0 MB from the publisher, with geometry)")
    assert "include_geometry: false" in res["pages_note"]
    assert len(r["seen"]) == 1  # no further page asked


def test_small_pages_read_to_the_limit_as_before():
    r = one([{"match": "/query?", "page": {"features": 7, "pad": 10, "more": True}}], include_geometry=False)
    res = r["result"]
    assert res["returned"] == 20 and res["pages_read"] == 3 and "pages_note" not in res
    assert res["features"] == list(range(20))


def test_pages_stop_when_the_budget_runs_out():
    # 3 MB pages: the first, then one more fits (6 MB), then none
    r = one([{"match": "/query?", "page": {"features": 7, "pad": 3 * MB // 7, "more": True}}], limit=100)
    res = r["result"]
    assert res["pages_read"] == 2 and res["returned"] == 14 and res["may_be_more"] is True
    assert res["pages_note"].startswith("stopped after 2 pages (6.0 MB")
    assert res["features"] == list(range(14))
    assert len(r["seen"]) == 2


def test_an_answer_too_big_to_parse_is_an_error_that_says_what_to_ask():
    r = one([{"match": "/query?", "page": {"features": 1, "pad": 17 * MB}}])
    assert "the publisher's answer was 17 MB, more than the atlas can pass on (with geometry)" in r["error"]
    assert "include_geometry: false" in r["error"]
    assert len(r["seen"]) == 1  # neither the no-paging alternative nor a count is asked
    r = one([{"match": "/query?", "page": {"features": 1, "pad": 17 * MB}}], include_geometry=False)
    assert "ask for a smaller area" in r["error"] and "include_geometry" not in r["error"]


def test_a_failed_page_still_wins_over_the_budget_note():
    r = one([{"match": "resultOffset=7", "status": 500, "body": "x"},
             {"match": "/query?", "page": {"features": 7, "pad": 10, "more": True}}])
    assert r["result"]["pages_note"] == "a page of the answer didn't come back, so there may be more"


# ---- layer_count ----

def test_empty_answer_carries_the_whole_layer_count_asked_without_where_or_geometry():
    r = one([{"match": COUNT, "body": {"count": 1834}},
             {"match": "/query?", "page": {"features": 0}}], where="STATUS='Granted'")
    res = r["result"]
    assert res["returned"] == 0 and res["layer_count"] == 1834 and "layer_count_error" not in res
    count_url = r["seen"][-1]
    assert count_url == f"{LAYER}/query?where=1%3D1&returnCountOnly=true&f=json"
    assert "Granted" in r["seen"][0]  # the box query kept Tobler's where


def test_an_empty_layer_counts_zero():
    r = one([{"match": COUNT, "body": {"count": 0}}, {"match": "/query?", "page": {"features": 0}}])
    assert r["result"]["layer_count"] == 0


@pytest.mark.parametrize("route, words", [
    ({"match": COUNT, "status": 503, "body": "busy"}, "the count request answered HTTP 503"),
    ({"match": COUNT, "body": {"error": {"code": 400, "message": "Unable to complete operation."}}},
     "the count request failed: Unable to complete operation."),
    ({"match": COUNT, "body": "<html>"}, "the count request didn't answer JSON"),
    ({"match": COUNT, "throws": "TimeoutError"}, "the count request timed out after 15 s"),
])
def test_a_count_that_fails_says_why(route, words):
    r = one([route, {"match": "/query?", "page": {"features": 0}}])
    res = r["result"]
    assert res["returned"] == 0 and "layer_count" not in res and res["layer_count_error"] == words


def test_no_count_when_features_came_back():
    r = one([{"match": COUNT, "body": {"count": 9}}, {"match": "/query?", "page": {"features": 3}}])
    assert "layer_count" not in r["result"] and not any(COUNT in u for u in r["seen"])


def test_no_count_when_the_text_filter_after_fetching_emptied_it():
    # the server sent features; only the atlas's own text filter left none, so the layer isn't "sending nothing"
    eps = [{**EP, "protocol": "arcgis-mapserver"}]
    r = one([{"match": COUNT, "body": {"count": 9}}, {"match": "/query?", "page": {"features": 3}},
             {"match": "?f=json", "body": {"fields": []}}], eps=eps, text="zzz")
    assert r["result"]["returned"] == 0 and "layer_count" not in r["result"]


def test_no_count_on_wfs():
    wfs = {"protocol": "wfs", "url": "https://w.example/wfs", "service_url": "https://w.example/wfs",
           "capabilities": ["query"], "info": json.dumps({"output_formats": ["application/json"], "type_name": "a:b"})}
    r = one([{"match": "GetFeature", "page": {"features": 0}}], eps=[wfs])
    assert r["result"]["returned"] == 0 and "layer_count" not in r["result"]


def test_overlapping_pages_are_deduplicated_and_say_so():
    # SNES's real offsets on 16 Dec (Latrobe box, no geometry): 0 -> 7 records, 7 -> 4 (three repeated), 14 -> 3
    ids = {0: [113, 212, 213, 220, 316, 340, 415], 7: [316, 340, 415, 439], 14: [415, 439, 450]}
    routes = [{"match": f"resultOffset={o}", "body": {"type": "FeatureCollection", "exceededTransferLimit": True,
                                                       "features": [{"type": "Feature", "id": i, "geometry": None,
                                                                     "properties": {"i": i}} for i in v]}}
              for o, v in ids.items() if o]
    routes.append({"match": "/query?", "body": {"type": "FeatureCollection", "exceededTransferLimit": True,
                                                "features": [{"type": "Feature", "id": i, "geometry": None,
                                                              "properties": {"i": i}} for i in ids[0]]}})
    res = one(routes, include_geometry=False)["result"]
    assert res["features"] == [113, 212, 213, 220, 316, 340, 415, 439, 450]
    assert res["returned"] == 9 and res["may_be_more"] is True and res["pages_repeated"] == 5
    assert res["pages_note"].startswith("the publisher's pages overlapped (5 repeated features left out)")
