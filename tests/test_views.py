"""atlas/views.py: which ArcGIS Online item each dataset gets, and how the search behaves (22 Dec 2026)."""
import asyncio
import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

import pandas as pd

from atlas import views as v

NOW = datetime(2026, 12, 22, 20, tzinfo=timezone.utc)
CAPAD = "https://gis.env.gov.au/pub/rest/services/ogc/CAPAD/FeatureServer"
A, B, C, D = "a" * 32, "b" * 32, "c" * 32, "d" * 32


def ds(did, urls=(), landing=""):
    return {"dataset_id": did, "landing_page": landing, "endpoints": json.dumps(
        [{"protocol": "arcgis-featureserver", "url": u, "service_url": re.sub(r"/\d+$", "", u)} for u in urls])}


class R:
    def __init__(self, j): self.ok, self._j = j is not None, j
    def json(self): return self._j


class FakeAgol:
    """Matches as ArcGIS Online does: a whole address, exactly, case and layer number included."""
    def __init__(self, items, fail=lambda q: False): self.items, self.fail, self.asked = items, fail, []
    async def get(self, url, retries=0):
        q = parse_qs(urlsplit(url).query)["q"][0]
        self.asked.append(q)
        if self.fail(q): return R(None)
        want = set(re.findall(r'url:"([^"]+)"', q)); ids = set(re.findall(r"[0-9a-f]{32}", q)) if q.startswith("id:") else set()
        hits = [i for i in self.items if i["url"] in want or i["id"] in ids]
        return R({"total": len(hits), "results": hits, "nextStart": -1})


def item(i, url, views, owner="o"): return {"id": i, "url": url, "numViews": views, "owner": owner, "type": "Feature Service", "title": "t"}


def go(rows, agol, items=None, searched=None, cap=100, now=NOW):
    e = lambda c: pd.DataFrame(columns=c)
    return asyncio.run(v.run(pd.DataFrame(rows), e(v.ITEM_COLS) if items is None else items,
                             e(v.SEARCHED_COLS) if searched is None else searched, cap, now, agol, pause=0))


def test_a_layer_item_beats_a_service_item_even_with_fewer_views():
    agol = FakeAgol([item(A, CAPAD, 9000, "someone"), item(B, CAPAD + "/0", 500, "publisher")])
    _, _, vw, _ = go([ds("x", [CAPAD + "/0"]), ds("y", [CAPAD + "/1"])], agol)
    got = {r.dataset_id: (r.item_id, r.views, r.found_by) for r in vw.itertuples()}
    assert got == {"x": (B, 500, "layer"), "y": (A, 9000, "service")}


def test_most_viewed_item_on_one_address_and_http_matches_https():
    agol = FakeAgol([item(A, CAPAD + "/0", 10), item(B, CAPAD.replace("https", "http") + "/0", 70)])
    _, _, vw, _ = go([ds("x", [CAPAD + "/0"])], agol)
    assert vw.iloc[0].item_id == B


def test_landing_page_id_is_used_and_its_address_not_searched():
    agol = FakeAgol([item(A, CAPAD, 5), item(B, CAPAD + "/0", 99)])
    _, s, vw, _ = go([ds("x", [CAPAD + "/0"], f"https://h.gov.au/datasets/{A}")], agol)
    assert (vw.iloc[0].item_id, vw.iloc[0].found_by) == (A, "landing") and len(s) == 0


def test_not_found_is_left_out_not_zero():
    _, s, vw, _ = go([ds("x", [CAPAD + "/0"])], FakeAgol([]))
    assert len(vw) == 0 and len(s) == 2


def test_searched_addresses_are_not_searched_again_until_180_days():
    rows, agol = [ds("x", [CAPAD + "/0"])], FakeAgol([])
    i, s, _, _ = go(rows, agol)
    n = len(agol.asked)
    go(rows, agol, i, s, now=NOW + timedelta(days=100)); assert len(agol.asked) == n
    go(rows, agol, i, s, now=NOW + timedelta(days=181)); assert len(agol.asked) > n


def test_views_refresh_after_28_days_and_a_deleted_item_goes():
    rows = [ds("x", [CAPAD + "/0"])]
    i, s, _, _ = go(rows, FakeAgol([item(A, CAPAD + "/0", 10)]))
    i2, s2, vw, _ = go(rows, FakeAgol([item(A, CAPAD + "/0", 25)]), i, s, now=NOW + timedelta(days=29))
    assert vw.iloc[0].views == 25
    _, _, vw, st = go(rows, FakeAgol([]), i2, s2, now=NOW + timedelta(days=60))
    assert len(vw) == 0 and st["ids_gone"] == 1


def test_cap_holds_and_the_next_run_carries_on():
    rows = [ds(f"d{n}", [f"https://h{n}.gov/arcgis/rest/services/S/MapServer/0"]) for n in range(60)]
    agol = FakeAgol([])
    i, s, _, st = go(rows, agol, cap=2)
    assert st["requests"] == 2 and len(s) == 2 * v.PER_SEARCH and st["addresses_left"] == 80
    _, s, _, st = go(rows, agol, i, s)
    assert st["addresses_left"] == 0 and len(s) == 120


def test_a_bad_address_is_isolated_and_the_rest_still_count():
    bad = "https://bad.gov/arcgis/rest/services/S/MapServer"
    rows = [ds(f"d{n}", [f"https://h{n}.gov/arcgis/rest/services/S/MapServer"]) for n in range(9)] + [ds("b", [bad])]
    _, s, _, _ = go(rows, FakeAgol([], fail=lambda q: "bad.gov" in q))
    assert len(s) == 9 and not any("bad.gov" in a for a in s["address"])


def test_an_outage_stops_the_run_and_marks_nothing_searched():
    rows = [ds(f"d{n}", [f"https://h{n}.gov/arcgis/rest/services/S/MapServer/0"]) for n in range(500)]
    _, s, _, st = go(rows, FakeAgol([], fail=lambda q: True), cap=3000)
    assert len(s) == 0 and st["requests"] == v.STOP_AFTER == st["errors"]


def test_batches_fit_the_address_limit():
    long = [f"https://services.arcgis.com/{'x' * 120}{n}/arcgis/rest/services/S/FeatureServer" for n in range(50)]
    bs = v.batches([v.plain(u) for u in long])
    assert sum(map(len, bs)) == 50 and all(len(v.quote(v.query(b))) <= v.MAX_QUERY for b in bs)


def test_an_unreadable_state_file_stops_the_run(tmp_path):
    import pytest
    (tmp_path / "items.parquet").write_bytes(b"")
    with pytest.raises(Exception):
        v.load(tmp_path, "items", v.ITEM_COLS)
    assert len(v.load(tmp_path, "searched", v.SEARCHED_COLS)) == 0
