"""describe() must cope with blank text that parquet returns as NaN (sweep, 30 Nov: re-tag of 18 datasets failed)."""
import math

import pandas as pd

from atlas.tagging import describe


def test_nan_abstract_and_keywords():
    ds = pd.DataFrame([{"dataset_id": "a", "title": "Flood zones", "abstract": None, "keywords": None,
                        "protocols": ["wms"], "publisher": "EA", "publisher_type": "national", "role": "data"}])
    ds["abstract"] = ds["abstract"].astype(float)  # all-blank column comes back as float NaN
    r = ds.to_dict("records")[0]
    assert isinstance(r["abstract"], float) and math.isnan(r["abstract"])
    out = describe(r, None)
    assert "Description: (none)" in out and "Title: Flood zones" in out


def test_normal_record_unchanged():
    r = {"title": "T", "abstract": "About T", "keywords": ["a"], "protocols": ["wfs"], "publisher": "P",
         "publisher_type": "local", "role": "data"}
    out = describe(r, ["name|string"])
    assert "Description: About T" in out and "Fields: name" in out and "Keywords: a" in out
