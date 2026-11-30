"""atlas/trust.py: the automatic trusted rule and best-in-class matching (30 Nov 2026)."""
import json

import pandas as pd

from atlas.trust import BestInClass, assess

AGOL = "https://services3.arcgis.com/{org}/arcgis/rest/services/x/FeatureServer/0"


def ds(rows):
    out = []
    for i, (pub, typ, urls, *layer) in enumerate(rows):
        eps = [{"protocol": "arcgis-featureserver", "url": u, "layer_name": (layer[0] if layer else "")} for u in urls]
        out.append({"dataset_id": f"d{i}", "publisher": pub, "publisher_type": typ, "endpoints": json.dumps(eps)})
    return pd.DataFrame(out)


def by_id(a):
    return a.set_index("dataset_id")


def test_shared_government_host_is_trusted_but_mixed_host_is_not():
    d = ds([
        ("Ministry A", "public-body", ["https://geo.hessen.de/a/MapServer/0"]),
        ("Kreis B", "local-gov", ["https://maps.hessen.de/b/MapServer/0"]),
        ("Agency C", "public-body", ["https://gis.contractor.com/c/MapServer/0"]),
        ("Some Ltd", "business", ["https://gis.contractor.com/d/MapServer/0"]),
    ])
    a = by_id(assess(d, registry=[]))
    assert a.loc["d0", "trust"] == "auto" and a.loc["d1", "trusted"]
    assert a.loc["d2", "trust"] == "none" and not a.loc["d2", "trusted"]
    assert a.loc["d3", "trust"] == "none"


def test_esri_copy_never_trusted_but_living_atlas_item_on_own_server_is():
    d = ds([
        ("NOAA", "curated-collection", [AGOL.format(org="P3ePLMYs2RVChkJx")]),
        ("FAO", "curated-collection", ["https://data.apps.fao.org/x/MapServer/0"]),
        ("FAO", "international", ["https://data.apps.fao.org/y/MapServer/0"]),
    ])
    a = by_id(assess(d, registry=[]))
    assert a.loc["d0", "trust"] == "copy" and not a.loc["d0", "trusted"]
    assert a.loc["d1", "trust"] == "auto" and a.loc["d2", "trust"] == "auto"


def test_unknown_publishers_dont_spoil_a_government_host():
    d = ds([("Gov of S", "regional-gov", [f"https://gis.saskatchewan.ca/{i}/MapServer/0"]) for i in range(3)]
           + [("Ministry of Environment", "unknown", ["https://gis.saskatchewan.ca/z/MapServer/0"])])
    a = by_id(assess(d, registry=[]))
    assert a.loc["d0", "trusted"] and a.loc["d3", "trust"] == "none"


def test_curated_and_registry():
    reg = [{"id": "esri-uk", "name": "Esri UK", "hosting_only": True, "trusted": False,
            "match": {"agol_orgs": ["qHLhLQrcvEnxjtPr"]}},
           {"id": "ordnance-survey", "name": "Ordnance Survey", "trusted": True,
            "match": {"hosted": [{"agol_org": "qHLhLQrcvEnxjtPr", "via": "esri-uk", "credits": ["Contains OS data"]}]}}]
    d = ds([
        ("Natural England", "public-body", ["https://x.example.org/a/FeatureServer/0"], "uk-sac-england:0"),
        ("Contains OS data © Crown copyright", "business", [AGOL.format(org="qHLhLQrcvEnxjtPr")]),
        ("Esri UK", "business", [AGOL.format(org="qHLhLQrcvEnxjtPr")]),
    ])
    a = by_id(assess(d, registry=reg))
    assert a.loc["d0", "trust"] == "curated" and a.loc["d0", "trusted"]
    assert a.loc["d1", "trust"] == "registry" and a.loc["d1", "trusted"] and a.loc["d1", "hosted_by"] == "Esri UK"
    assert a.loc["d1", "publisher_id"] == "ordnance-survey"
    assert not a.loc["d2", "trusted"]


def test_best_in_class_by_host_org_and_path_never_by_name():
    b = BestInClass()
    assert b.match(["https://gis.ngdc.noaa.gov/arcgis/rest/services/x/MapServer"]) == "NOAA"
    assert b.match([AGOL.format(org="OZMfUznmLTnWccBc")]) == "NSTA"
    assert b.match(["https://pushpingeo.github.io/ai-living-world-atlas/data/f/gem-coal-plants/index.json"]) == \
        "Global Energy Monitor"
    assert b.match(["https://geoservices.epa.illinois.gov/arcgis/rest/services/x/MapServer"]) is None
    d = ds([("British Geological Survey", "public-body", ["https://elsewhere.example.com/x/MapServer/0"])])
    assert assess(d, registry=[])["best_in_class"].isna().all()
