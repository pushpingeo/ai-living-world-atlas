"""Datasets about private people: out of search and the viewer, opened by id with a warning, never fetched from, and never listed."""
import json
import sqlite3
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from atlas import sensitive
from tests.test_standing_rank import YORK, ask, make_db

ROOT = Path(__file__).resolve().parent.parent


def run(db, details, tool=None, **calls):
    r = subprocess.run(["node", str(ROOT / "tests/find_driver.mjs")], input=json.dumps({"db": db, "details": details, "tool": tool, "calls": calls}),
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    p = make_db(tmp_path_factory.mktemp("s") / "a.sqlite", True)
    c = sqlite3.connect(p); c.execute("INSERT INTO sensitive VALUES ('city')"); c.commit(); c.close()
    return p


def test_out_of_every_kind_of_search(db):
    box = {"bbox": [-6, 50, 2, 56]}
    got = ask(db, concept=YORK, plain={k: YORK[k] for k in ("lon", "lat", "radius_km")}, text={**YORK, "text": "flood zones"}, wide=box,
              all={**box, "include_other_countries": True}, low={**YORK, "include_low_quality": True}, standing={**YORK, "rank": "standing"})
    for k, a in got.items():
        ids = [x["id"] for x in a["results"]]
        assert ids and "city" not in ids, k
        assert "sensitive" not in json.dumps(a), k  # a search never hints at what it left out


def test_opens_by_id_and_says_so_but_is_not_fetched(db):
    ep = {"protocol": "arcgis-featureserver", "url": "https://example.com/x/FeatureServer/0", "capabilities": ["query"]}
    det = {"city": {"endpoints": [ep]}, "ea": {"endpoints": []}}
    a = run(db, det, city={"id": "city"}, ea={"id": "ea"})
    assert a["city"]["sensitive"] is True and a["city"]["sensitive_note"] and "sensitive" not in a["ea"]
    f = run(db, det, "fetch", city={"id": "city", "lon": -1, "lat": 54}, ea={"id": "ea", "lon": -1, "lat": 54})
    assert f["city"]["error"].startswith("Not fetched") and "no endpoint" in f["ea"]["error"]


def test_the_list(tmp_path):
    p = tmp_path / "s.txt"
    assert sensitive.add(["u1", "u2"], p) == 2 and sensitive.add(["u2"], p) == 0
    assert "u1" not in p.read_text()
    ds = pd.DataFrame({"dataset_id": ["a", "b"], "endpoints": [json.dumps([{"uid": "x"}, {"uid": "u1"}]), json.dumps([{"uid": "y"}])]})
    assert sensitive.dataset_ids(ds, sensitive.read(p)) == {"a"}
    (tmp_path / "e.txt").write_text("# nothing\n")
    with pytest.raises(SystemExit):
        sensitive.read(tmp_path / "e.txt")
    assert len(sensitive.read()) > 50


def test_viewer_keeps_the_detail_but_not_the_listing(tmp_path, monkeypatch):
    import sys

    import geopandas as gpd

    from atlas import viewer_data
    d = gpd.read_parquet(ROOT / "tests/fixtures/publish/waves/04-spike-ukpack.datasets.parquet")
    d = d[d["q_pass"].astype(bool)]
    one = next(i for i, e in zip(d["dataset_id"], d["endpoints"]) if json.loads(e or "[]"))
    monkeypatch.setattr(sensitive, "dataset_ids", lambda ds, marks=None: {one})
    d.to_parquet(tmp_path / "d.parquet")
    monkeypatch.setattr(sys, "argv", ["v", "--datasets", str(tmp_path / "d.parquet"), "--only-passing", "--out", str(tmp_path / "o")])
    viewer_data.main()
    listed = "".join(p.read_text() for p in [*(tmp_path / "o/t").glob("*.json"), tmp_path / "o/big.json"])
    import gzip
    detail = "".join(gzip.decompress(p.read_bytes()).decode() for p in (tmp_path / "o" / viewer_data.DETAIL_DIR).glob("*"))
    assert one not in listed and one in detail and "sensitive" not in listed + detail
