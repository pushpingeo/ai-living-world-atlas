"""fetch_features native: true (Tobler's request, 12 Dec): the Worker's pure helpers, run from its own source by
tests/native_driver.mjs. Live reads of the test layers are checked by hand and recorded in docs/decisions.md."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

DRIVER = Path(__file__).with_name("native_driver.mjs")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def run(*cases):
    out = subprocess.run(["node", str(DRIVER)], input=json.dumps([{"fn": f, "args": a} for f, a in cases]),
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


@pytest.mark.parametrize("code,want", [
    (27700, "EPSG:27700"), (28992, "EPSG:28992"), (4283, "EPSG:4283"), (7844, "EPSG:7844"),
    (102100, "EPSG:3857"), (102113, "EPSG:3857"), (900913, "EPSG:3857"),
    (102003, None), (54009, None), (42101, None), (None, None), ("x", None),
])
def test_epsg_of(code, want):
    assert run(("epsgOf", [code])) == [want]


@pytest.mark.parametrize("name,want", [
    ("urn:ogc:def:crs:EPSG::28992", "EPSG:28992"), ("http://www.opengis.net/def/crs/EPSG/0/28992", "EPSG:28992"),
    ("EPSG:27700", "EPSG:27700"), ("urn:ogc:def:crs:OGC:1.3:CRS84", "EPSG:4326"),
    ("http://www.opengis.net/def/crs/OGC/1.3/CRS84", "EPSG:4326"), ("urn:ogc:def:crs:EPSG::54009", None),
    ("", None), (None, None),
])
def test_crs_code(name, want):
    assert run(("crsCode", [name])) == [want]


def area(r):
    """Shoelace, y up: > 0 anticlockwise."""
    return sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1)) / 2


CW = [[0, 0], [0, 10], [10, 10], [10, 0], [0, 0]]                    # Esri outer: clockwise
HOLE = [[2, 2], [4, 2], [4, 4], [2, 4], [2, 2]]                      # Esri hole: anticlockwise
CW2 = [[20, 0], [20, 5], [25, 5], [25, 0], [20, 0]]
STRAY = [[30, 30], [32, 30], [32, 32], [30, 32], [30, 30]]           # anticlockwise, inside no outer


def test_polygon_with_hole_keeps_coordinates_and_rfc7946_winding():
    [g] = run(("esriToGeoJSON", [{"rings": [CW, HOLE]}]))
    assert g["type"] == "Polygon" and len(g["coordinates"]) == 2
    outer, hole = g["coordinates"]
    assert area(outer) > 0 and area(hole) < 0                         # outer anticlockwise, hole clockwise
    assert sorted(map(tuple, outer)) == sorted(map(tuple, CW))        # same vertices: nothing moved
    assert sorted(map(tuple, hole)) == sorted(map(tuple, HOLE))


def test_two_outers_make_a_multipolygon_and_the_hole_goes_in_the_right_one():
    [g] = run(("esriToGeoJSON", [{"rings": [CW2, CW, HOLE]}]))
    assert g["type"] == "MultiPolygon"
    with_hole = [p for p in g["coordinates"] if len(p) == 2]
    assert len(with_hole) == 1 and [0, 0] in with_hole[0][0]


def test_a_hole_inside_no_outer_is_kept_as_a_polygon():
    [g] = run(("esriToGeoJSON", [{"rings": [CW, STRAY]}]))
    assert g["type"] == "MultiPolygon" and len(g["coordinates"]) == 2
    assert all(area(p[0]) > 0 for p in g["coordinates"])


def test_lines_points_and_extra_ordinates():
    line, multi, pt, mpt, empty = run(
        ("esriToGeoJSON", [{"paths": [[[1, 2, 99], [3, 4, 99]]]}]),
        ("esriToGeoJSON", [{"paths": [[[1, 2], [3, 4]], [[5, 6], [7, 8]]]}]),
        ("esriToGeoJSON", [{"x": 325802.9928, "y": 92314.0641}]),
        ("esriToGeoJSON", [{"points": [[1, 2], [3, 4]]}]),
        ("esriToGeoJSON", [None]))
    assert line == {"type": "LineString", "coordinates": [[1, 2], [3, 4]]}
    assert multi["type"] == "MultiLineString"
    assert pt == {"type": "Point", "coordinates": [325802.9928, 92314.0641]}
    assert mpt == {"type": "MultiPoint", "coordinates": [[1, 2], [3, 4]]}
    assert empty is None


BOX_AU = [149.04, -35.34, 149.16, -35.25]   # Canberra: lon/lat ranges far apart
BOX_NL = [4.25, 51.70, 4.40, 51.79]


def feat(*xy):
    return {"geometry": {"type": "Point", "coordinates": list(xy)}}


def test_north_east_answers_are_spotted_and_swapped_back():
    ne, en, projected = run(
        ("looksNorthEast", [[feat(-35.3, 149.1), feat(-35.28, 149.12)], BOX_AU]),
        ("looksNorthEast", [[feat(149.1, -35.3)], BOX_AU]),
        ("looksNorthEast", [[feat(60493.5, 427518.9)], BOX_NL]))
    assert (ne, en, projected) == (True, False, False)
    [g] = run(("swapAxes", [{"type": "Polygon", "coordinates": [[[51.7, 4.3], [51.71, 4.3], [51.71, 4.31], [51.7, 4.3]]]}]))
    assert g["coordinates"][0][0] == [4.3, 51.7]


def test_the_worker_offers_native_and_never_simplifies_it():
    src = Path(__file__).resolve().parent.parent.joinpath("worker/src/index.js").read_text()
    assert 'native: { type: "boolean"' in src
    # the native ArcGIS request: the shared part plus outSR and Esri JSON, nothing that thins or rounds geometry
    assert "url = `${common}&outSR=${out}&f=json` + (nat.tol ? `&maxAllowableOffset=${nat.tol}` : \"\");" in src
    common = next(line for line in src.splitlines() if "const common = `" in line)
    assert not any(k in common for k in ("maxAllowableOffset", "geometryPrecision", "quantizationParameters", "outSR"))


def test_a_hole_whose_first_vertex_touches_the_outer_stays_a_hole():
    """Purbeck Coast MCZ, 12 Dec: one outer ring and 176 holes, one starting on the outer's edge."""
    hole = [[0, 5], [3, 6], [3, 4], [0, 5]]   # anticlockwise in Esri's sense, first vertex on the outer's west edge
    hole = hole if area(hole) > 0 else hole[::-1]
    [g] = run(("esriToGeoJSON", [{"rings": [CW, hole]}]))
    assert g["type"] == "Polygon" and len(g["coordinates"]) == 2


def test_accept_crs_reads_codes_in_any_form_and_refuses_what_it_cant_read():
    ok, none, bad, notlist = run(("acceptSet", [[27700, "28992", "EPSG:7844", "urn:ogc:def:crs:EPSG::4283", 102100]]),
                                 ("acceptSet", [None]), ("acceptSet", [[27700, "BNG"]]), ("acceptSet", ["27700"]))
    assert ok == ["EPSG:27700", "EPSG:28992", "EPSG:3857", "EPSG:4283", "EPSG:7844"]
    assert none is None
    assert "BNG" in bad["error"] and "list" in notlist["error"]


def test_not_accepted_names_the_stored_crs():
    inside, outside, esri, wkt, no_list = run(
        ("notAccepted", ["EPSG:27700", ["EPSG:27700"]]), ("notAccepted", ["EPSG:3857", ["EPSG:27700"]]),
        ("notAccepted", [None, ["EPSG:27700"], 102003]), ("notAccepted", [None, ["EPSG:27700"]]),
        ("notAccepted", ["EPSG:3857", None]))
    assert inside is None and no_list is None
    assert outside == "stored in EPSG:3857, not in accept_crs"
    assert "Esri 102003" in esri and "WKT only" in wkt


def test_the_worker_offers_accept_crs_and_native_tolerance():
    src = Path(__file__).resolve().parent.parent.joinpath("worker/src/index.js").read_text()
    assert "accept_crs: { type: \"array\"" in src and "native_tolerance: { type: \"number\"" in src
    # the tolerance only reaches ArcGIS, in outSR's units; nothing else in the atlas simplifies native geometry
    assert src.count("maxAllowableOffset=${nat.tol}") == 1
