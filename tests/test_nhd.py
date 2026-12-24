"""The hosted NHD stream lines (nhd/, 24 Dec 2026): the builder on a small GeoPackage made here, and the manifest."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

shapely = pytest.importorskip("shapely")
ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(f"nhd_{name}", ROOT / "nhd" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    path = list(sys.path)
    spec.loader.exec_module(mod)
    yield mod
    sys.path[:] = path


@pytest.fixture
def publish():
    yield from load("publish")


@pytest.fixture
def build():
    yield from load("build")


def stats(state="us/x", **k):
    return {"state": state, "name": "X", "bbox": [0, 0, 1, 1], "features": 5, "fgb_bytes": 10, "source": {"date": "2023-12-27T00:00:00Z"},
            "fcodes": {"46006": 2, "46007": 1, "55800": 2}, "path_codes": {"46006": 1, "39004": 1}, **k}


def test_manifest_has_what_a_reader_needs(publish):
    m = publish.make_manifest([stats()], {"us/x": shapely.box(0, 0, 1, 1)}, "2026-12-24", now="n")
    assert m["crs"] == "EPSG:4269" and m["base"] == "" and m["release"] == "2026-12-24"
    assert m["regions"][0]["files"]["flowlines"] == {"path": "2026-12-24/us/x/flowlines.fgb", "features": 5, "bytes": 10}
    o = shapely.from_geojson(json.dumps(m["outline"]))
    assert shapely.box(0, 0, 1, 1).covers(o) and o.area > 0.9
    assert m["flow_permanence"]["values"]["46000"] == "not stated"


def test_a_wide_river_takes_its_polygons_class_and_a_lake_doesnt(publish):
    c = publish.by_class(stats())
    assert c == {"perennial": 3, "intermittent": 0, "ephemeral": 1, "not stated": 0}


def test_release_manifest_paths_go_up_a_folder(publish):
    m = publish.make_manifest([stats()], {"us/x": shapely.box(0, 0, 1, 1)}, "2026-12-24")
    path = "2026-12-24/us/x/flowlines.fgb"
    release, market = publish.pin(m, {path: {"sha256": "a", "etag": "b", "size": 10}})
    assert release["base"] == "../" and market["base"] == ""
    assert release["regions"][0]["files"]["flowlines"]["sha256"] == "a" and "200 days" not in release["pinned"]["about"]
    with pytest.raises(ValueError):  # the bucket holds another size than was built
        publish.pin(m, {path: {"sha256": "a", "etag": "b", "size": 11}})


def test_rounding_gaps_go_and_real_gaps_stay(build):
    ground = shapely.box(0, 0, 1, 1).difference(shapely.box(0.5, 0.5, 0.500001, 0.500001)).difference(shapely.box(0.2, 0.2, 0.3, 0.3))
    got = build.no_slivers(ground)
    assert len(got.interiors) == 1 and got.area == pytest.approx(0.99)


def test_the_outline_never_claims_more_than_the_ground(publish):
    # a saw-toothed edge: simplifying alone would step outside it
    edge = [(i / 200, 1 + (0.008 if i % 2 else 0)) for i in range(200, -1, -1)]
    ground = shapely.Polygon([(0, 0), (1, 0), *edge])
    assert ground.covers(publish.inside(ground))


def test_build_keeps_codes_names_and_coordinates(build, tmp_path):
    pytest.importorskip("pyogrio"); gpd = pytest.importorskip("geopandas")
    import numpy as np
    src, rnd = str(tmp_path / "s.gpkg"), np.random.default_rng(1)
    n = 400
    xy = rnd.uniform(0, 1, (n, 2))
    codes = np.where(np.arange(n) % 4 == 0, 55800, 46007)
    lines = [shapely.MultiLineString([[(x, y, 0), (x + 0.0123456789, y + 1 / 3000, 0)]]) for x, y in xy]
    gpd.GeoDataFrame({"permanent_identifier": [f"id{i}" for i in range(n)], "gnis_name": ["Avon" if i % 3 == 0 else (" " if i % 3 == 1 else None) for i in range(n)],
                      "fcode": codes.astype("int32"), "wbarea_permanent_identifier": ["river" if c == 55800 else None for c in codes]},
                     geometry=lines, crs="EPSG:4269").to_file(src, layer="NHDFlowline", driver="GPKG", engine="pyogrio")
    box = shapely.MultiPolygon([shapely.box(0, 0, 1.1, 1.1)])
    for layer, idd, fc in (("NHDArea", "river", 46006), ("NHDWaterbody", "lake", 39004), ("WBDHU8", "h", 0)):
        gpd.GeoDataFrame({"permanent_identifier": [idd], "fcode": [fc]}, geometry=[box], crs="EPSG:4269").to_file(src, layer=layer, driver="GPKG", engine="pyogrio")
    s = build.build(src, "us/x", str(tmp_path / "out"), log=lambda *a: None)
    assert s["features"] == n and s["checked"] > 0 and s["path_codes"] == {"46006": 100} and s["named"] == 134
    d = gpd.read_file(tmp_path / "out" / "flowlines.fgb", engine="pyogrio").set_index("permanent_identifier")
    assert d.crs.to_epsg() == 4269 and set(d.geom_type) == {"LineString"} and not d.has_z.any()
    assert d.loc["id0", "wbarea_fcode"] == 46006 and d.loc["id0", "gnis_name"] == "Avon"
    assert shapely.get_coordinates(d.loc["id7"].geometry)[0].tolist() == xy[7].tolist()


def test_a_compound_crs_is_read_by_its_horizontal_part(build):
    pytest.importorskip("pyproj")
    assert build.horizontal("EPSG:4269") == "EPSG:4269" and build.horizontal("EPSG:4269+5703") == "EPSG:4269"
    assert build.horizontal("EPSG:4326+5703") == "EPSG:4326"
