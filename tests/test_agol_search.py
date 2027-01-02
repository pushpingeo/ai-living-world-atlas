"""ArcGIS Online refuses with HTTP 200 and an "error" in the body (2 Jan 2027: 188 organisations read as empty)."""
import asyncio

from atlas.crawl_portals import AGOL_WAITS, harvest_arcgis_online

ITEM = {"id": "i", "type": "Feature Service", "title": "T", "url": "https://services.arcgis.com/A/arcgis/rest/services/S/FeatureServer"}


class Fake:
    def __init__(self, *bodies):
        self.bodies, self.asked = list(bodies), 0

    async def get(self, url, **k):
        self.asked += 1
        b = self.bodies.pop(0) if len(self.bodies) > 1 else self.bodies[0]
        return type("R", (), {"ok": True, "status": 200, "error": "", "json": lambda s: b})()


def run(c):
    waits = []

    async def sleep(s):
        waits.append(s)
    recs, st = asyncio.run(harvest_arcgis_online(c, "orgid:A", "agol:orgid:A", sleep=sleep))
    return recs, st, waits


NO = {"error": {"code": 429, "message": "Unable to process request"}}
PAGE = {"total": 1, "results": [ITEM], "nextStart": -1}
NONE = {"total": 0, "results": [], "nextStart": -1}


def test_a_refusal_is_waited_out():
    recs, st, waits = run(Fake(NO, NO, PAGE, NONE))
    assert len(recs) == 1 and st["error"] == "" and waits == list(AGOL_WAITS[:2])


def test_a_refusal_that_lasts_is_an_error_not_an_empty_list():
    recs, st, waits = run(Fake(NO))
    assert recs == [] and st["error"].startswith("refused: 429") and not st["ok"]
    assert waits == list(AGOL_WAITS)  # and then it stops, rather than asking for the other types


def test_nothing_there_is_not_an_error():
    recs, st, waits = run(Fake(NONE))
    assert recs == [] and st["error"] == "" and waits == []
