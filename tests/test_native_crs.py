"""native_crs: each endpoint's stored CRS, given to Tobler in get_dataset's endpoint details (29 Nov request).

A wrong CRS is worse than none (QGIS puts the layer in the wrong place), so the rules are tested: only protocols whose
recorded CRS is the stored one, only EPSG codes, Esri's own codes left out."""
import asyncio
import json

import pandas as pd
import pytest

from atlas import combine, records
from atlas.endpoints import native_crs
from atlas.record import Layer


@pytest.mark.parametrize("raw,protocol,want", [
    ("27700", "arcgis-featureserver", "EPSG:27700"),
    ("102100", "arcgis-mapserver", "EPSG:3857"),
    ("3857", "arcgis-imageserver", "EPSG:3857"),
    ("urn:ogc:def:crs:EPSG::27700", "wfs", "EPSG:27700"),
    ("http://www.opengis.net/def/crs/EPSG/0/28992", "wfs", "EPSG:28992"),
    ("EPSG:4258", "wfs", "EPSG:4258"),
    ("urn:ogc:def:crs:OGC:1.3:CRS84", "wfs", "EPSG:4326"),
    ("EPSG:27700,CRS:84", "wms", ""),       # WMS lists what it serves, not what it stores
    ("3857", "arcgis-vectortileserver", ""),
    ("54009", "arcgis-mapserver", ""),        # Esri Mollweide: not an EPSG code
    ("102003", "arcgis-mapserver", ""),       # Esri USA Contiguous Albers
    ("42101", "wfs", ""),                     # an old vendor id, seen in the 29 Nov publish
    ("2193", "arcgis-mapserver", "EPSG:2193"),
    ("", "arcgis-featureserver", ""),
    (None, "wfs", ""),
    ("nan", "wfs", ""),
    ('PROJCS["x",GEOGCS["y"]]', "arcgis-mapserver", ""),
])
def test_native_crs_rules(raw, protocol, want):
    assert native_crs(raw, protocol) == want


def test_publish_puts_it_in_endpoint_info(tmp_path):
    ds = pd.DataFrame({"endpoints": [
        json.dumps([{"uid": "a", "protocol": "arcgis-featureserver", "info": ""},
                    {"uid": "b", "protocol": "wms", "info": '{"protocol":"wms"}'}]),
        json.dumps([{"uid": "c", "protocol": "wfs", "info": '{"native_crs":"EPSG:28992"}'}]),  # set by hand: stays
        json.dumps([{"uid": "d", "protocol": "landing", "info": ""}]),
    ]})
    pd.DataFrame({"uid": ["a", "b", "c", "x"], "native_crs": ["27700", "EPSG:27700,CRS:84", "4326", "27700"]}) \
        .to_parquet(tmp_path / "layers.parquet")
    out = combine.add_native_crs(ds, [str(tmp_path / "layers.parquet")])
    e = [json.loads(x) for x in out["endpoints"]]
    assert json.loads(e[0][0]["info"]) == {"native_crs": "EPSG:27700"}
    assert json.loads(e[0][1]["info"]) == {"protocol": "wms"}
    assert json.loads(e[1][0]["info"]) == {"native_crs": "EPSG:28992"}
    assert out["endpoints"].iloc[2] == ds["endpoints"].iloc[2]  # untouched rows keep their exact text


def test_publish_without_the_column_changes_nothing(tmp_path):
    ds = pd.DataFrame({"endpoints": [json.dumps([{"uid": "a", "protocol": "wfs", "info": ""}])]})
    pd.DataFrame({"uid": ["a"]}).to_parquet(tmp_path / "layers.parquet")
    assert combine.add_native_crs(ds, [str(tmp_path / "layers.parquet")]) is ds


class _Resp:
    def __init__(self, body):
        self.body, self.ok = body, True


class _Client:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    async def get(self, url, **kw):
        self.asked.append(url)
        return _Resp(self.pages[next(k for k in self.pages if k in url)])


CAPS = b"""<wfs:WFS_Capabilities><FeatureTypeList>
<FeatureType><Name>ps:ProtectedSite</Name><DefaultCRS>urn:ogc:def:crs:EPSG::27700</DefaultCRS></FeatureType>
<FeatureType><Name>ps:Other</Name><DefaultCRS>urn:ogc:def:crs:EPSG::4326</DefaultCRS></FeatureType>
</FeatureTypeList></wfs:WFS_Capabilities>"""


def _layer(uid_url, stype, info="", service_url=""):
    return Layer(layer_url=uid_url, service_url=service_url or uid_url, service_type=stype, layer_name="r:0", endpoint_info=info)


def test_curated_layers_read_their_stored_crs():
    records._WFS_CAPS.clear()
    arc = _layer("https://services.arcgis.com/x/arcgis/rest/services/S/FeatureServer/1", "arcgis-featureserver")
    wfs = _layer("https://example.org/wfs#ps:ProtectedSite", "wfs", '{"type_name":"ps:ProtectedSite"}', "https://example.org/wfs")
    wfs2 = _layer("https://example.org/wfs#Other", "wfs", "", "https://example.org/wfs")  # name from the address, no prefix
    landing = _layer("https://example.org/page", "landing")
    for L in (arc, wfs, wfs2, landing):
        records.CHECK_URL[L.uid] = L.layer_url
    c = _Client({"FeatureServer/1?f=json": json.dumps({"sourceSpatialReference": {"wkid": 27700, "latestWkid": 27700},
                                                       "extent": {"spatialReference": {"wkid": 102100}}}).encode(),
                 "GetCapabilities": CAPS})
    n = asyncio.run(records.read_stored_crs(c, [arc, wfs, wfs2, landing]))
    assert (arc.native_crs, wfs.native_crs, wfs2.native_crs, landing.native_crs) == ("27700", "urn:ogc:def:crs:EPSG::27700",
                                                                                     "urn:ogc:def:crs:EPSG::4326", "")
    assert n == 3
    assert sum("GetCapabilities" in u for u in c.asked) == 1  # one capabilities read per service


# --- too-big-local at publish (Tobler's request of 26 Nov: Runnymede's layers found at Linlithgow) -----------------
from atlas.extents import wide_local  # noqa: E402

UK = (-8.6, 49.8, 1.8, 60.9)   # a whole-UK box, ~1.2M km2
HIGHLAND = (-7.7, 56.4, -3.0, 58.7)  # Highland Council's real box, ~66,000 km2: big, but a real council area


@pytest.mark.parametrize("publisher,ptype,country,bbox,want", [
    ("Runnymede Borough Council", "public-body", "GB", UK, True),   # typed otherwise by the crawl: still caught
    ("Gemeente Amsterdam", "unknown", "NL", (-5.0, 47.0, 15.0, 56.0), True),  # a Europe-wide box, as seen
    ("Gemeente Amsterdam", "unknown", "NL", (3.3, 50.7, 7.2, 53.6), False),  # all of NL, ~86,000 km2: under the bar
    ("The Highland Council", "local-gov", "GB", HIGHLAND, False),
    ("Bay of Plenty Regional Council", "regional-gov", "NZ", (175.0, -39.5, 178.0, -37.0), False),
    ("Gulf of Mexico Fishery Management Council", "unknown", "US", (-98, 18, -80, 31), False),
    ("North Slope Borough", "local-gov", "US", (-166, 68, -141, 72), False),
    ("Natural England", "central-gov", "GB", UK, False),
])
def test_wide_local(publisher, ptype, country, bbox, want):
    assert wide_local(publisher, ptype, country, bbox) is want
