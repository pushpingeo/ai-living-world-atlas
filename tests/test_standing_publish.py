"""The standing fields in the publish (step 4, 22 Dec 2026) add columns and change nothing Tobler reads."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

from atlas import api_data, combine, viewer_data

FIX = Path(__file__).resolve().parent / "fixtures/publish"


def run(out, monkeypatch, standing):
    if not standing:
        monkeypatch.setattr(combine, "add_standing", lambda ds, a: ds)
    waves = sorted(str(p) for p in (FIX / "waves").glob("*.parquet"))
    monkeypatch.setattr(sys, "argv", ["combine", *waves, "--layers", str(FIX / "layers.parquet"), "--tags", str(FIX / "tags.parquet"),
                                      "--out", str(out), "--only-passing", "--liveness", str(FIX / "liveness"), "--today", "2026-12-16"])
    combine.main()
    monkeypatch.setattr(sys, "argv", ["viewer_data", "--datasets", str(out / "datasets.parquet"), "--tags", str(out / "tags.parquet"),
                                      "--out", str(out / "site"), "--only-passing"])
    viewer_data.main()
    monkeypatch.setattr(sys, "argv", ["api_data", "--datasets", str(out / "datasets.parquet"), "--tags", str(out / "tags.parquet"),
                                      "--layers", str(out / "layers.parquet"), "--out", str(out / "api.sql"), "--only-passing",
                                      "--built", "2026-12-16", "--hashes-out", str(out / "rows.json")])
    api_data.main()
    return out


@pytest.fixture(scope="module")
def two(tmp_path_factory):
    with pytest.MonkeyPatch.context() as m:
        old = run(tmp_path_factory.mktemp("old"), m, False)
    with pytest.MonkeyPatch.context() as m:
        return old, run(tmp_path_factory.mktemp("new"), m, True)


def test_only_columns_are_added(two):
    a, b = (pd.read_parquet(p / "datasets.parquet") for p in two)
    assert [c for c in b.columns if c not in a.columns] == combine.STANDING
    pd.testing.assert_frame_equal(a, b[a.columns])  # publisher and publisher_type included: corrections aren't published


def test_every_dataset_gets_its_fields(two):
    b = pd.read_parquet(two[1] / "datasets.parquet")
    assert b[["trust", "authority", "licence_class", "health"]].notna().all().all()
    assert b.authority.nunique() > 3 and b.licence_class.nunique() > 3 and set(b.health) >= {"ok", "failing"}


def test_the_database_load_is_byte_for_byte_the_same(two):
    assert (two[0] / "rows.json").read_text() == (two[1] / "rows.json").read_text()


def test_the_viewers_files_gain_one_object_and_nothing_else(two):
    old, new = (viewer_files(p / "site") for p in two)
    assert old.keys() == new.keys()
    for k in old:
        for rec in new[k].values() if k.startswith("dz/") else []:
            assert rec.pop("standing")["trust"]
        assert old[k] == new[k], k


def viewer_files(d):
    import gzip
    read = lambda p: json.loads(gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_text())
    return {str(p.relative_to(d)): read(p) for p in d.rglob("*") if p.is_file()}


def test_a_fault_in_them_leaves_blanks_not_a_failed_publish(tmp_path, monkeypatch, capsys):
    def boom(ds, a):
        raise ValueError("bad vocab")
    monkeypatch.setattr(combine, "add_standing", boom)
    waves = sorted(str(p) for p in (FIX / "waves").glob("*.parquet"))
    monkeypatch.setattr(sys, "argv", ["combine", *waves, "--out", str(tmp_path), "--only-passing"])
    combine.main()
    assert "::error::standing fields left blank: ValueError: bad vocab" in capsys.readouterr().out
    assert pd.read_parquet(tmp_path / "datasets.parquet")["authority"].isna().all()


def test_listed_is_a_bodys_own_server_never_a_credit_or_a_guest():
    from atlas import authority

    fs = lambda org: f"https://services.arcgis.com/{org}/arcgis/rest/services/x/FeatureServer/0"
    defra, met = "JJzESW51TqeY9uat", "Lq3V5RFuTBC9I7kv"
    rows = [("Natural England", fs(defra), True), ("Leeds City Council", fs(defra), False), ("Met Office", fs(met), True),
            ("Met Office", "https://maps.reuser.example.com/a/MapServer/0", False), ("Some Ltd", "https://gis.fema.gov/a/MapServer/0", True)]
    d = pd.DataFrame([{"dataset_id": str(i), "publisher": p, "publisher_type": "unknown", "country": "GB" if "gov" not in u else "US",
                       "endpoints": json.dumps([{"protocol": "arcgis-featureserver", "url": u}])} for i, (p, u, _) in enumerate(rows)])
    assert authority.own_server(d, authority.assess(d)).tolist() == [w for *_, w in rows]


def test_listed_ranks_as_none_does():
    """Renaming none to listed was allowed because it moves no order. Raising it is a ranking change: new searches first."""
    import re
    w = (Path(__file__).resolve().parent.parent / "worker/src/index.js").read_text()
    t = re.search(r"trust: \{(.*?)\}", w, re.S).group(1)
    v = dict(re.findall(r'"(\w+)": ([\d.]+)', t))
    assert v["listed"] == v["none"]
