"""The Worker's readShard and details() (Tobler's request, 13 Dec): an empty or unreadable detail file is re-read past
every cache, then the old layout is tried, and the error names the file. Run from the Worker's own source by
tests/shard_driver.mjs against a fake fetch."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

DRIVER = Path(__file__).with_name("shard_driver.mjs")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
DZ = "https://x/data/dz/abc.json.gz"
D = "https://x/data/d/ab.json"


def run(*cases):
    out = subprocess.run(["node", str(DRIVER)], input=json.dumps(list(cases)), capture_output=True, text=True,
                         check=True)
    return json.loads(out.stdout)


def one(call, arg, responses):
    return run({"call": call, "arg": arg, "responses": responses})[0]


def test_good_gzip_is_read_once_through_the_cache():
    r = one("readShard", DZ, {DZ: [{"status": 200, "gz": '{"abc1": {"t": 1}}'}]})
    assert r["value"] == {"abc1": {"t": 1}}
    assert r["seen"] == [{"url": DZ, "noStore": False}]


def test_plain_json_still_read():
    assert one("readShard", D, {D: [{"status": 200, "body": '{"k": 2}'}]})["value"] == {"k": 2}


def test_404_is_null_not_an_error():
    r = one("readShard", DZ, {DZ: [{"status": 404, "body": ""}]})
    assert r["value"] is None and "error" not in r


def test_empty_200_is_reread_uncached_and_recovers():
    r = one("readShard", DZ, {DZ: [{"status": 200, "body": ""}, {"status": 200, "gz": '{"abc1": 3}'}]})
    assert r["value"] == {"abc1": 3}
    assert r["seen"] == [{"url": DZ, "noStore": False}, {"url": DZ + "?fresh=N", "noStore": True}]


def test_truncated_gzip_is_reread():
    r = one("readShard", DZ, {DZ: [{"status": 200, "body": "\x1f\x8b\x08\x00"}, {"status": 200, "gz": '{"a": 1}'}]})
    assert r["value"] == {"a": 1}


def test_empty_twice_names_the_file():
    r = one("readShard", DZ, {DZ: [{"status": 200, "body": ""}]})
    assert r["error"] == ("atlas data file dz/abc.json.gz came back empty (HTTP 200, 0 bytes), "
                          "and again when re-read uncached")


def test_reread_http_error_names_the_file():
    r = one("readShard", DZ, {DZ: [{"status": 200, "body": "{not json"}, {"status": 503, "body": ""}]})
    assert r["error"].startswith("atlas data file dz/abc.json.gz won't parse (9 bytes")
    assert r["error"].endswith("re-read: HTTP 503")


def test_details_falls_back_to_old_layout():
    r = one("details", "abc1", {DZ: [{"status": 200, "body": ""}], D: [{"status": 200, "body": '{"abc1": {"x": 1}}'}]})
    assert r["value"] == {"x": 1}


def test_details_raises_the_dz_error_when_old_layout_is_gone():
    r = one("details", "abc1", {DZ: [{"status": 200, "body": ""}], D: [{"status": 404, "body": ""}]})
    assert "dz/abc.json.gz came back empty" in r["error"]


def test_details_missing_id_is_null():
    r = one("details", "abc9", {DZ: [{"status": 200, "gz": '{"abc1": 1}'}]})
    assert r["value"] is None and "error" not in r
