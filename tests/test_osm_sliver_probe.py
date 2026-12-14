import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "osm"))
from shapely.geometry import box, mapping
import sliver_probe as sp
from build import load_spec


def regions():
    # two 2-degree squares with a 0.001-degree (~100 m) gap between them, closed off top and bottom by a third
    a, b = box(0, 0, 1, 1), box(1.001, 0, 2, 1)
    frame = box(-1, -1, 3, 2).difference(box(0, 0, 2, 1))
    return [{"id": i, "geometry": mapping(g)} for i, g in (("a", a), ("b", b), ("frame", frame))]


def test_finds_the_gap_and_its_neighbours():
    found = sp.slivers(regions())
    assert len(found) == 1
    h, near = found[0]
    assert near == ["a", "b", "frame"] and 0.0009 < h.area < 0.0011


def test_inside_and_crossing_by_kind(monkeypatch):
    h, _ = sp.slivers(regions())[0]
    els = [{"type": "node", "id": 1, "lat": 0.5, "lon": 1.0005, "tags": {"amenity": "police"}},
           {"type": "way", "id": 2, "geometry": [{"lat": 0.5, "lon": 0.5}, {"lat": 0.5, "lon": 1.5}], "tags": {"highway": "primary"}},
           {"type": "node", "id": 3, "lat": 0.5, "lon": 0.5, "tags": {"amenity": "police"}}]
    monkeypatch.setattr(sp, "ask", lambda q: ({"elements": els}, "fake"))
    r = sp.probe(h, load_spec())
    assert r["inside"] == {"police": 1} and r["crossing"] == {"main road": 1}
    assert r["inside_examples"][0]["osm"] == "node/1"


def test_selectors_cover_every_kind():
    sel = sp.selectors(load_spec())
    assert '["power"="line"]' in sel and '["building"]' in sel and any("motorway|trunk|primary" in s for s in sel)
