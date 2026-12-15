"""Ids Tobler binds are never lost at publish (contract rule, 15 Dec 2026; atlas/tobler_bound.py, atlas/combine.py)."""
import json

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from atlas.combine import add_held, apply_liveness, drop_covered
from atlas.tobler_bound import ids_from_dir, newest_release, read


def _ds(rows):
    return gpd.GeoDataFrame([{
        "dataset_id": i, "q_pass": ok, "n_endpoints": len(uids),
        "endpoints": json.dumps([{"uid": u, "protocol": "arcgis-featureserver", "capabilities": ["query"]} for u in uids]),
        "protocols": ["arcgis-featureserver"], "capabilities": ["query"], "geometry": box(0, 0, 1, 1),
    } for i, ok, uids in rows], geometry="geometry", crs="EPSG:4326")


def test_ids_from_both_catalogue_folders(tmp_path):
    (tmp_path / "catalogue/config").mkdir(parents=True)
    (tmp_path / "catalogue/anchors.json").write_text(json.dumps({"sources": [{"id": "x", "atlas_id": "aaaa000000000001"}]}))
    (tmp_path / "catalogue/config/uk.json").write_text(json.dumps({"a": {"b": [{"atlas_id": "aaaa000000000002"}]},
                                                                     "c": {"atlas_id": "aaaa000000000001"}}))
    ids = ids_from_dir(tmp_path)
    assert set(ids) == {"aaaa000000000001", "aaaa000000000002"}
    assert ids["aaaa000000000001"] == {"catalogue/anchors.json", "catalogue/config/uk.json"}


def test_newest_release_by_number():
    assert newest_release(["v1", "v9", "v10", "v2.3", "preview", "h6-release-candidate"]) == "v10"
    assert newest_release(["v2", "v2.1"]) == "v2.1"
    assert newest_release(["main", "x"]) is None


def test_committed_list_holds_what_tobler_binds_today():
    from pathlib import Path
    ids = read(Path(__file__).resolve().parents[1] / "vocab/tobler_bound.txt")
    assert len(ids) >= 200
    assert "b7511d28c5973e49" in ids  # UKCS blocks, out of the index 16 Nov to 15 Dec


def test_a_failing_bound_dataset_is_brought_back(tmp_path):
    wave = tmp_path / "gb.datasets.parquet"
    _ds([("held", False, ["u1"]), ("other", False, ["u2"])]).to_parquet(wave)
    passing = _ds([("p", True, ["u3"])])
    ds, report = add_held(passing, frozenset({"held", "gone"}), [str(wave)])
    assert set(ds["dataset_id"]) == {"p", "held"}
    assert bool(ds.loc[ds["dataset_id"] == "held", "q_pass"].iloc[0])
    assert dict(report)["held"].startswith("held: failed the quality bar in gb")
    assert dict(report)["gone"].startswith("in no wave")


def test_a_bound_dataset_is_not_dropped_as_covered():
    ds = _ds([("first", True, ["u1", "u2"]), ("held", True, ["u1"]), ("dup", True, ["u2"])])
    assert list(drop_covered(ds, frozenset({"held"}))["dataset_id"]) == ["first", "held"]


def test_a_bound_dataset_keeps_retired_endpoints_as_failing(tmp_path):
    pd.DataFrame({"uid": ["u1", "u2"], "retired": [True, True], "status": ["fail", "fail"],
                  "data_check": [None, None], "data_detail": [None, None]}).to_parquet(tmp_path / "state.parquet")
    ds = apply_liveness(_ds([("held", True, ["u1"]), ("free", True, ["u2"])]), tmp_path, frozenset({"held"}))
    assert list(ds["dataset_id"]) == ["held"]
    eps = json.loads(ds["endpoints"].iloc[0])
    assert [e["status"] for e in eps] == ["failing"]
