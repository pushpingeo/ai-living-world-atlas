"""The harvest keeps the ArcGIS Online item and its numViews (16 Dec, standing step 1)."""
import asyncio
import json

import pytest

from atlas import crawl_portals as cp

ID = "7be865b1681d4abfa305fba67d5b27d1"


@pytest.mark.parametrize("s,want", [
    (f"https://www.arcgis.com/home/item.html?id={ID}", ID),
    (f"https://x.hub.arcgis.com/datasets/{ID}_0", ID),
    (f"https://opendata.arcgis.com/api/v3/datasets/{ID.upper()}_3/downloads", ID),
    (f"https://www.arcgis.com/sharing/rest/content/items/{ID}?f=json", ID),
    ("https://digital.atlas.gov.au/datasets/digitalatlas::waste-management-facilities-1", ""),
    ("https://example.org/datasets/not-an-id", ""),
    ("", ""),
])
def test_hub_item_id(s, want):
    assert cp.hub_item_id(s) == want


class R:
    def __init__(self, j): self.ok, self.status, self.error, self._j = True, 200, "", j
    def json(self): return self._j


class FakeClient:
    def __init__(self, items): self.items = items
    async def get(self, url, retries=0):
        typ = next(t for t in cp.AGOL_TYPES if f'type%3A%22{t.replace(" ", "%20")}%22' in url)
        return R({"results": [i for i in self.items if i["type"] == typ], "nextStart": -1})


def test_agol_harvest_keeps_item_and_views():
    items = [{"id": ID, "type": cp.AGOL_TYPES[0], "title": "Ramsar", "url": "https://gis.example.gov/arcgis/rest/services/R/FeatureServer",
              "numViews": 15033, "owner": "o"},
             {"id": "a" * 32, "type": cp.AGOL_TYPES[0], "title": "No views", "url": "https://gis.example.gov/arcgis/rest/services/S/MapServer"}]
    recs, st = asyncio.run(cp.harvest_arcgis_online(FakeClient(items), "q", "agol"))
    got = {r.title: (r.item_id, r.views) for r in recs}
    assert got == {"Ramsar": (ID, 15033), "No views": ("a" * 32, None)}


def test_hub_harvest_keeps_item_id():
    feed = {"dataset": [{"title": "T", "identifier": f"https://x.hub.arcgis.com/datasets/{ID}_0",
                         "distribution": [{"accessURL": "https://gis.example.gov/arcgis/rest/services/R/FeatureServer/0", "format": "ArcGIS GeoServices REST API"}]}]}

    class C:
        async def get(self, url, retries=0): return R(feed)
    recs, _ = asyncio.run(cp.harvest_hub(C(), "feed", "hub"))
    assert recs[0].item_id == ID and recs[0].views is None
