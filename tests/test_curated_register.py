"""The curated register joins seeds, the waves' datasets and Tobler's checks by record id."""
import json

import pandas as pd

from atlas import curated_register as cr


def test_register_row_joins_seed_dataset_check_and_state(tmp_path):
    (tmp_path / "seeds").mkdir()
    (tmp_path / "seeds" / "x.yaml").write_text("""
sources:
- kind: record
  id: uk-x-sites
  title: X sites
  publisher: X body
  country: GB
  licence: OGL v3
  concepts_hint: [protected-area]
  endpoints:
  - protocol: arcgis-featureserver
    url: https://h.example/FeatureServer/0
    info: {nation: England, completeness: complete}
  - protocol: landing
    url: https://h.example/
""")
    (tmp_path / "ds").mkdir()
    eps = [{"layer_name": "uk-x-sites:0"}, {"layer_name": "uk-x-sites:1"}]
    pd.DataFrame([{"dataset_id": "abc", "licence": "OGL", "open_licence": True, "endpoints": json.dumps(eps)}]
                 ).to_parquet(tmp_path / "ds" / "w.parquet")
    pd.DataFrame([{"dataset_id": "abc", "protocol": "arcgis-featureserver", "status": "ok", "last_ok": "2026-11-29",
                   "data_detail": "count=12"},
                  {"dataset_id": "abc", "protocol": "landing", "status": "fail", "last_ok": None, "data_detail": None}]
                 ).to_parquet(tmp_path / "state.parquet")
    (tmp_path / "checks.json").write_text(json.dumps({"checks": [{"id": "bio.x", "sources": [{"atlas_id": "abc"}]}]}))
    df = cr.build(tmp_path / "seeds", tmp_path / "ds", tmp_path / "state.parquet", tmp_path / "checks.json")
    r = df.iloc[0]
    assert (r.record_id, r.nation, r.completeness, r.tobler_checks) == ("abc", "England", "complete", "bio.x")
    assert (r.status, r.last_count, r.licence_open) == ("ok", "12", True)   # a failing landing page doesn't count
