"""POST /reach on the atlas Worker: the liveness sweep's second look (worker/src/index.js, atlas/elsewhere.py).

Run: python -m pytest tests
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
ARC = "https://gis.example.gov/arcgis/rest/services/Planning/Zones/MapServer"
WMS = "https://maps.example.de/geoserver/ows"
DEAD = "https://dead.example.org/arcgis/rest/services/A/FeatureServer"
CF = "https://behind-cloudflare.example/arcgis/rest/services/A/MapServer"


def reach(services, answers, known=(ARC, WMS, DEAD, CF)):
    r = subprocess.run(["node", str(HERE / "reach_driver.mjs")], capture_output=True, text=True, check=True,
                       input=json.dumps({"known": list(known), "services": services, "answers": answers}))
    return json.loads(r.stdout)


def test_any_http_answer_is_reached_and_no_answer_is_not():
    got = reach([{"url": ARC, "protocol": "arcgis-mapserver"}, {"url": WMS, "protocol": "wms"},
                 {"url": DEAD, "protocol": "arcgis-featureserver"}, {"url": CF, "protocol": "arcgis-mapserver"}],
                {"gis.example.gov": 200, "maps.example.de": 403, "dead.example.org": "throw", "behind-cloudflare.example": 522})
    by = {r["url"]: r for r in got["out"]["results"]}
    assert by[ARC]["reached"] is True and by[ARC]["answers"] is True and by[ARC]["status"] == 200
    assert by[WMS]["reached"] is True and by[WMS]["answers"] is False and by[WMS]["status"] == 403   # there, and refusing us too
    assert by[DEAD]["reached"] is False and by[DEAD]["answers"] is False and by[DEAD]["error"] == "TimeoutError"
    assert by[CF]["reached"] is False and by[CF]["status"] == 522       # Cloudflare's word for an origin it can't reach
    assert got["fetched"] == [ARC + "?f=json", WMS + "?service=WMS&request=GetCapabilities", DEAD + "?f=json", CF + "?f=json"]


def test_an_address_the_atlas_doesnt_hold_is_never_fetched():
    got = reach([{"url": "https://elsewhere.example/secret", "protocol": "landing"}, {"url": "ftp://gis.example.gov/x"},
                 {"url": ARC + "/3", "protocol": "arcgis-mapserver"}], {"gis.example.gov": 200, "elsewhere.example": 200})
    res = got["out"]["results"]
    assert res[0]["reached"] is None and res[0]["note"] == "not in the atlas"
    assert res[1]["reached"] is None and res[1]["note"] == "not an http address"
    assert res[2]["reached"] is True                                    # a layer of a known service is that service
    assert all("elsewhere.example" not in u for u in got["fetched"])


def test_at_most_twenty_a_call():
    got = reach([{"url": ARC, "protocol": "arcgis-mapserver"}] * 25, {"gis.example.gov": 200})
    assert got["out"]["asked"] == 20 and len(got["out"]["results"]) == 20
