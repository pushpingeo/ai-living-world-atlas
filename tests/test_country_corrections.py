"""The country put right by server at publish (atlas/hand_fixes.py countries)."""
import json

import pandas as pd
import yaml

from atlas.hand_fixes import COUNTRIES, countries, server_of


def ds(*rows):
    return pd.DataFrame([{"dataset_id": str(i), "country": c, "endpoints": json.dumps([{"url": u} for u in urls])}
                         for i, (c, urls) in enumerate(rows)])


def test_server_of():
    assert server_of("https://WWFKE-giscoe.wwfkenya.org/arcgis/rest/services/A/MapServer/0") == "wwfke-giscoe.wwfkenya.org"
    assert server_of("https://services6.arcgis.com/Abc/arcgis/rest/services/X/FeatureServer/1") == "services6.arcgis.com/Abc"


def test_only_the_wrong_country_on_that_server(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump({"servers": [{"host": "gis.example.org", "was": "GB", "country": "KE"},
                                             {"host": "services1.arcgis.com/Org1", "was": "CA", "country": "US"}]}))
    d = ds(("GB", ["https://gis.example.org/a/1"]),                              # put right
           ("FR", ["https://gis.example.org/a/2"]),                              # not the wrong country it guards
           ("GB", ["https://other.org/?u=gis.example.org"]),                     # another server naming it
           ("GB", ["https://gis.example.org/a/3", "https://other.org/b"]),       # also served elsewhere: left alone
           ("CA", ["https://services1.arcgis.com/Org1/arcgis/x"]),               # an organisation on a shared host
           ("CA", ["https://services1.arcgis.com/Org2/arcgis/x"]),               # another organisation there
           (None, ["https://gis.example.org/a/4"]))
    assert list(countries(d, p)["country"])[:6] == ["KE", "FR", "GB", "GB", "US", "CA"]
    assert pd.isna(countries(d, p)["country"].iloc[6])


def test_the_file():
    s = yaml.safe_load(COUNTRIES.read_text())["servers"]
    assert len({(x["host"], x["was"]) for x in s}) == len(s)
    for x in s:
        assert x["basis"] and x["was"] != x["country"] and len(x["country"]) == 2 and x["host"].split("/")[0].islower()
