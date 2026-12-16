"""Dated snapshots of hosted copies (atlas/snapshots.py; Tobler's ask, 16 Dec 2026): tiles go up byte for byte with
their SHA-256 in the index, the conversion is recorded with how it was worked out, and a snapshot is never overwritten."""
import gzip
import hashlib
import json

import pytest

from atlas import snapshots


def make_copy(root, cid="x-copy", conversion=None, converted="2026-12-04"):
    d = root / "files" / cid
    d.mkdir(parents=True)
    tiles = []
    for key in ("-3_55", "-2_55"):
        data = gzip.compress(json.dumps({"type": "FeatureCollection", "features": [{"k": key}]}).encode(), mtime=0)
        (d / f"{key}.json.gz").write_bytes(data)
        tiles.append({"key": key, "bbox": [0, 0, 1, 1], "n": 1})
    a = {"publisher": "P", "licence": "OGL", "converted": converted}
    if conversion is not None:
        a["conversion"] = conversion
    (d / "index.json").write_text(json.dumps({"atlas_source": a, "count": 2, "bbox": [0, 0, 1, 1], "tile_deg": 1.0,
                                              "format": "gzip GeoJSON per tile", "tiles": tiles}))
    return d


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(snapshots, "ROOT", tmp_path)
    (tmp_path / "vocab" / "files").mkdir(parents=True)
    return tmp_path


def spec(root, cid, **kw):
    (root / "vocab" / "files" / f"{cid}.yaml").write_text(json.dumps({"id": cid, **kw}))


def test_tiles_byte_for_byte_with_hashes(root):
    d = make_copy(root, conversion={"from": "EPSG:27700", "operation": "op"})
    date, idx, tiles = snapshots.build("x-copy", today="2026-12-16")
    assert date == "2026-12-04"
    for (name, data), t in zip(tiles, idx["tiles"]):
        assert data == (d / name).read_bytes()
        assert t["sha256"] == hashlib.sha256(data).hexdigest() and t["bytes"] == len(data)
    assert idx["atlas_source"]["conversion"] == {"from": "EPSG:27700", "operation": "op"}
    assert idx["atlas_source"]["conversion_basis"].startswith("recorded by atlas/files.py")
    assert idx["snapshot"]["date"] == "2026-12-04" and idx["snapshot"]["of"] == "files/x-copy/"
    # nothing on disk changed
    assert "sha256" not in json.loads((d / "index.json").read_text())["tiles"][0]


def test_conversion_from_spec_easting(root):
    make_copy(root)
    spec(root, "x-copy", source="a.zip!a.accdb", easting="E", northing="N", source_crs=27700)
    _, idx, _ = snapshots.build("x-copy", today="2026-12-16")
    c = idx["atlas_source"]["conversion"]
    assert c["from"] == "EPSG:27700" and "OSGB36" in c["operation"]
    assert "from the spec" in idx["atlas_source"]["conversion_basis"] and "2026-12-04" in idx["atlas_source"]["conversion_basis"]


def test_conversion_from_spec_lonlat(root):
    make_copy(root)
    spec(root, "x-copy", source="gem.xlsx", sheet="Data")
    _, idx, _ = snapshots.build("x-copy", today="2026-12-16")
    assert idx["atlas_source"]["conversion"] == "none (the source gave lon/lat; its datum isn't stated)"


def test_vector_without_file_stays_unrecorded(root):
    make_copy(root)
    spec(root, "x-copy", source="layer.geojson")
    _, idx, _ = snapshots.build("x-copy", today="2026-12-16")
    assert idx["atlas_source"]["conversion"] is None
    assert idx["atlas_source"]["conversion_basis"].startswith("not recorded")


def test_vector_from_file(root, tmp_path):
    make_copy(root)
    spec(root, "x-copy", source="layer.geojson")
    src = tmp_path / "src"; src.mkdir()
    (src / "layer.geojson").write_text(json.dumps({"type": "FeatureCollection", "crs": {"type": "name", "properties": {
        "name": "urn:ogc:def:crs:EPSG::27700"}}, "features": [{"type": "Feature", "properties": {"a": 1},
                                                               "geometry": {"type": "Point", "coordinates": [300000, 600000]}}]}))
    _, idx, _ = snapshots.build("x-copy", src, today="2026-12-16")
    assert idx["atlas_source"]["conversion"]["from"] == "EPSG:27700"
    assert "publisher's file" in idx["atlas_source"]["conversion_basis"]
    (src / "layer.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature",
        "properties": {"a": 1}, "geometry": {"type": "Point", "coordinates": [-3, 55]}}]}))
    _, idx, _ = snapshots.build("x-copy", src, today="2026-12-16")
    assert idx["atlas_source"]["conversion"] == "none (the source was in WGS 84)"


class NoSuchKey(Exception):
    pass


class FakeS3:
    class exceptions:
        NoSuchKey = NoSuchKey

    def __init__(self): self.objects, self.order = {}, []
    def get_object(self, Bucket, Key):
        if Key not in self.objects: raise NoSuchKey()
        data = self.objects[Key]
        return {"Body": type("B", (), {"read": lambda self: data})()}
    def put_object(self, Bucket, Key, Body, **kw):
        self.objects[Key] = Body; self.order.append(Key)


def test_upload_index_last_and_never_overwritten(root):
    make_copy(root, conversion="none (the source was in WGS 84)")
    s3 = FakeS3()
    date, idx, tiles = snapshots.build("x-copy", today="2026-12-16")
    assert snapshots.upload("x-copy", date, idx, tiles, s3, "b") == "up"
    assert s3.order[-1] == "files/x-copy/2026-12-04/index.json" and len(s3.order) == 3
    # made again another day, same tiles: left alone
    date, idx2, tiles2 = snapshots.build("x-copy", today="2026-12-17")
    assert snapshots.upload("x-copy", date, idx2, tiles2, s3, "b") == "same"
    assert len(s3.order) == 3
    # different tiles under the same date: refused
    idx2["tiles"][0]["sha256"] = "0" * 64
    with pytest.raises(RuntimeError, match="never overwritten"):
        snapshots.upload("x-copy", date, idx2, tiles2, s3, "b")
