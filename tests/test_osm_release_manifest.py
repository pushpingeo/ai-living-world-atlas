"""Release manifests that never change (osm/release_manifest.py; Tobler's ask, 16 Dec 2026): hashes are added to
every file, nothing else in the manifest changes, and a file missing from the bucket or of the wrong size fails."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "osm"))
import release_manifest as rm  # noqa: E402


def manifest():
    return {"market": "nl", "release": "2026-12-12", "base": "", "outline": {"type": "Polygon", "coordinates": []},
            "regions": [
                {"id": "utrecht", "files": {"buildings": {"path": "2026-12-12/utrecht/buildings.fgb", "bytes": 10,
                                                          "parquet": "2026-12-12/utrecht/buildings.parquet"},
                                            "transport": {"path": "2026-12-12/utrecht/transport.fgb", "bytes": 5}}},
                {"id": "limburg", "files": {"buildings": {"path": "2026-12-03/limburg/buildings.fgb", "bytes": 7}}}],
            "carried": ["limburg"], "missing": []}


def h(sha, size, etag=None):
    return {"sha256": sha * 64, "etag": etag or sha * 32, "size": size}


HASHES = {"2026-12-12/utrecht/buildings.fgb": h("a", 10), "2026-12-12/utrecht/buildings.parquet": h("b", 4),
          "2026-12-12/utrecht/transport.fgb": h("c", 5), "2026-12-03/limburg/buildings.fgb": h("d", 7)}


def test_file_paths_lists_fgb_and_parquet():
    got = [(p, k) for _, _, k, p, _ in rm.file_paths(manifest())]
    assert got == [("2026-12-12/utrecht/buildings.fgb", "fgb"), ("2026-12-12/utrecht/buildings.parquet", "parquet"),
                   ("2026-12-12/utrecht/transport.fgb", "fgb"), ("2026-12-03/limburg/buildings.fgb", "fgb")]


def test_pin_adds_hashes_and_changes_nothing_else():
    m = manifest()
    p = rm.pin(m, HASHES)
    b = p["regions"][0]["files"]["buildings"]
    assert b["sha256"] == "a" * 64 and b["etag"] == "a" * 32 and b["size"] == 10
    assert b["parquet_sha256"] == "b" * 64 and b["parquet_size"] == 4
    assert "parquet_sha256" not in p["regions"][0]["files"]["transport"]
    # strip what pin adds: the rest is the manifest as published
    for r in p["regions"]:
        for f in r["files"].values():
            for k in ("sha256", "etag", "size", "parquet_sha256", "parquet_etag", "parquet_size"):
                f.pop(k, None)
    assert p.pop("pinned")["hash"] == "sha256"
    assert p == m


def test_pin_does_not_touch_its_input():
    m = manifest()
    before = json.dumps(m)
    rm.pin(m, HASHES)
    assert json.dumps(m) == before


def test_missing_file_fails():
    hs = dict(HASHES); del hs["2026-12-03/limburg/buildings.fgb"]
    with pytest.raises(ValueError, match="limburg.*not in the bucket"):
        rm.pin(manifest(), hs)


def test_missing_parquet_fails():
    hs = dict(HASHES); del hs["2026-12-12/utrecht/buildings.parquet"]
    with pytest.raises(ValueError, match="parquet not in the bucket"):
        rm.pin(manifest(), hs)


def test_size_disagreeing_with_manifest_fails():
    hs = dict(HASHES); hs["2026-12-12/utrecht/transport.fgb"] = h("c", 6)
    with pytest.raises(ValueError, match="6 bytes in the bucket, the manifest says 5"):
        rm.pin(manifest(), hs)


def test_known_hashes_round_trip(tmp_path):
    p = rm.pin(manifest(), HASHES)
    f = tmp_path / "old.json"; f.write_text(json.dumps(p))
    k = rm.known_hashes([str(f)])
    assert k == {path: {"sha256": v["sha256"], "etag": v["etag"], "size": v["size"]} for path, v in HASHES.items()}


class FakeBody:
    def __init__(self, data): self.data, self.pos = data, 0
    def read(self, n):
        out = self.data[self.pos:self.pos + n]; self.pos += n; return out


class FakeS3:
    def __init__(self, data, etag='"e1"'): self.data, self.etag, self.gets = data, etag, 0
    def head_object(self, Bucket, Key): return {"ETag": self.etag, "ContentLength": len(self.data)}
    def get_object(self, Bucket, Key, IfMatch):
        assert IfMatch == self.etag
        self.gets += 1
        return {"Body": FakeBody(self.data)}


def test_hash_object_reads_and_reuses():
    import hashlib
    s3 = FakeS3(b"x" * 20_000_000)
    got = rm.hash_object(s3, "b", "k")
    assert got == {"sha256": hashlib.sha256(b"x" * 20_000_000).hexdigest(), "etag": "e1", "size": 20_000_000, "reused": False}
    again = rm.hash_object(s3, "b", "k", {"sha256": got["sha256"], "etag": "e1", "size": 20_000_000})
    assert again["reused"] and s3.gets == 1
    # a different ETag means the object changed: read it again
    rm.hash_object(s3, "b", "k", {"sha256": "0" * 64, "etag": "old", "size": 20_000_000})
    assert s3.gets == 2


@pytest.mark.parametrize("base, want", [("", "../"), (None, "../"), ("sub/", "../sub/"),
                                        ("https://data.asktobler.com/osm/", "https://data.asktobler.com/osm/"),
                                        ("/osm/", "/osm/")])
def test_release_base_moves_up_a_folder(base, want):
    assert rm.release_base(base) == want


def test_release_manifest_paths_resolve_to_the_same_files():
    # Tobler's ask, 16 Dec ~20:45: a release manifest sits at osm/<market>/<release>.json, a folder below the market
    # manifest, so with base "../" its paths reach the same objects as the market manifest's do with base ""
    from posixpath import join, normpath
    pinned = rm.pin(manifest(), HASHES)
    rel = rm.as_release(pinned)
    assert rel["base"] == "../" and pinned["base"] == ""
    market_dir, release_dir = "osm", "osm/nl"
    for a, b in zip(rm.file_paths(pinned), rm.file_paths(rel)):
        assert normpath(join(market_dir, a[3])) == normpath(join(release_dir, b[3]))
    rel.pop("base"); pinned.pop("base")
    assert rel == pinned  # nothing else differs


def test_main_writes_both(tmp_path, monkeypatch):
    m = tmp_path / "m.json"
    m.write_text(json.dumps(manifest()))
    monkeypatch.setenv("BUCKET", "b")
    monkeypatch.setattr(rm, "s3_client", lambda: None)
    monkeypatch.setattr(rm, "hash_object", lambda s3, bucket, key, known=None: {**HASHES[key[len("osm/"):]], "reused": False})
    rm.main(["--manifest", str(m), "--out", str(tmp_path / "r.json"), "--market-out", str(tmp_path / "k.json")])
    r, k = json.loads((tmp_path / "r.json").read_text()), json.loads((tmp_path / "k.json").read_text())
    assert r["base"] == "../" and k["base"] == ""
    assert r["regions"] == k["regions"] and r["regions"][0]["files"]["buildings"]["sha256"] == "a" * 64
