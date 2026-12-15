"""atlas/shards_r2.py: staging the detail shards for R2 and checking R2 has them all before current.json is written."""
import gzip
import json

import pytest

from atlas import shards_r2 as s


def shard(d, name, payload):
    (d / "dz").mkdir(parents=True, exist_ok=True)
    (d / "dz" / name).write_bytes(gzip.compress(json.dumps(payload).encode(), mtime=0))


def test_stage_names_objects_by_content_and_writes_manifest(tmp_path):
    shard(tmp_path / "data", "abc.json.gz", {"abc1": 1})
    shard(tmp_path / "data", "abd.json.gz", {"abd1": 2})
    m = s.stage(tmp_path / "data", tmp_path / "out", commit="c0ffee", run="7")
    assert m["count"] == 2 and m["commit"] == "c0ffee" and set(m["dz"]) == {"abc", "abd"}
    for k, h in m["dz"].items():
        assert (tmp_path / "out" / "dz" / f"{k}.{h}.json.gz").read_bytes() == (tmp_path / "data" / "dz" / f"{k}.json.gz").read_bytes()
    assert json.loads((tmp_path / "out" / "manifest.json").read_text()) == m


def test_unchanged_shard_keeps_its_name_changed_one_gets_a_new_one(tmp_path):
    shard(tmp_path / "a", "abc.json.gz", {"abc1": 1})
    shard(tmp_path / "a", "abd.json.gz", {"abd1": 1})
    m1 = s.stage(tmp_path / "a", tmp_path / "o1")
    shard(tmp_path / "a", "abd.json.gz", {"abd1": 2})
    m2 = s.stage(tmp_path / "a", tmp_path / "o2")
    assert m1["dz"]["abc"] == m2["dz"]["abc"] and m1["dz"]["abd"] != m2["dz"]["abd"]


def test_empty_shard_refused(tmp_path):
    shard(tmp_path / "d", "abc.json.gz", {"a": 1})
    (tmp_path / "d" / "dz" / "abd.json.gz").write_bytes(b"")
    with pytest.raises(SystemExit, match="empty detail shard abd.json.gz"):
        s.stage(tmp_path / "d", tmp_path / "o")


def test_no_shards_refused(tmp_path):
    (tmp_path / "d" / "dz").mkdir(parents=True)
    with pytest.raises(SystemExit, match="no detail shards"):
        s.stage(tmp_path / "d", tmp_path / "o")


def test_verify_needs_every_object_listed_and_non_empty():
    m = {"count": 3, "dz": {"abc": "1" * 16, "abd": "2" * 16, "abe": "3" * 16}}
    listing = (f"2026-12-15 20:00:00      120 {s.object_key('abc', '1' * 16)}\n"
               f"2026-12-15 20:00:00        0 {s.object_key('abd', '2' * 16)}\n"
               f"2026-12-15 20:00:00      99 {s.object_key('abe', '9' * 16)}\n")
    bad = s.verify(m, s.parse_listing(listing))
    assert bad == [f"empty on R2: {s.object_key('abd', '2' * 16)}", f"missing on R2: {s.object_key('abe', '3' * 16)}"]


def test_object_key_matches_the_worker():
    src = open("worker/src/index.js", encoding="utf-8").read()
    assert "const detailsKey = (shard, h) => `details/dz/${shard}.${h}.json.gz`;" in src
    assert s.object_key("abc", "h") == "details/dz/abc.h.json.gz"
    assert 'MANIFEST_KEY = "details/current.json"' in src
