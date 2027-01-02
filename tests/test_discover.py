"""The discovery dry run (atlas/discover.py, 2 Jan 2027): what counts as new, and that nothing is offered twice."""
import json

import pandas as pd

from atlas import discover as d
from atlas.crawl_portals import PortalRecord
from atlas.record import norm_url

NEW, OLD = 1764547200000 + 86400000 * 365, 1577836800000  # December 2026, January 2020


def svc(org, name, host="services1.arcgis.com"):
    return f"https://{host}/{org}/arcgis/rest/services/{name}/FeatureServer"


def rec(url, created=NEW, title="T"):
    return PortalRecord(portal="agol:orgid:A", title=title, abstract="", licence="", keywords=[], themes=[], publisher="someone",
                        landing_page="", links=[("arcgis", url)], item_id="i", created=created)


def test_the_organisation_in_an_address():
    assert d.org_of(svc("A", "x")) == "A"
    assert d.org_of("https://tiles.arcgis.com/tiles/B/arcgis/rest/services/x/MapServer") == "B"
    assert d.org_of("https://gis.example.gov/arcgis/rest/services/x/MapServer") == ""


def sort(urls, published=(), crawled=(), seen=None):
    return d.sort_items({"A": [rec(u) if isinstance(u, str) else u for u in urls]}, {norm_url(u) for u in published},
                        {norm_url(u) for u in crawled}, pd.DataFrame(columns=d.SEEN) if seen is None else seen, "2027-01-02")


def test_published_refused_and_never_seen_are_told_apart():
    rows, todo, left = sort([svc("A", "pub"), svc("A", "low"), svc("A", "new"), svc("A", "new") + "/0", svc("B", "x"), "https://g.example/arcgis/rest/services/y/MapServer"],
                            published=[svc("A", "pub")], crawled=[svc("A", "pub"), svc("A", "low")])
    st = {k.rsplit("/", 2)[-2]: v for k, v in zip(rows["service"], rows["status"])}
    assert st == {"pub": "published", "low": "crawled, not published", "new": "never seen"}
    assert list(todo) == [norm_url(svc("A", "new"))]
    assert left == {"on another server": 2, "same service listed twice": 1}


def test_what_was_looked_at_is_not_offered_again():
    rows, todo, _ = sort([svc("A", "junk"), svc("A", "skipped")])
    pick = list(todo)
    layers = pd.DataFrame([{"service_url": svc("A", "junk"), "q_pass": False, "q_flags": ["test-or-draft"], "check_status": "ok",
                            "q_abstract_len": 0, "display_title": "test"}])
    services = pd.DataFrame([{"service_url": svc("A", "junk"), "error": ""}, {"service_url": svc("A", "skipped"), "error": "skipped: time budget"}])
    seen = d.outcome(rows, pick, layers, services, "2027-01-02")
    by = seen.set_index("service")
    assert by.loc[norm_url(svc("A", "junk")), "reason"] == "junk title: test-or-draft"
    rows2, todo2, _ = sort([svc("A", "junk"), svc("A", "skipped")], seen=seen)
    assert list(todo2) == [norm_url(svc("A", "skipped"))]  # the crawler ran out of time: it hasn't been looked at
    rows3, _, _ = sort([svc("A", "skipped")], seen=rows2)
    assert set(rows3["status"]) == {"never seen", "no longer listed"} and rows3["found"].eq("2027-01-02").all()


def test_the_sample_is_drawn_from_both_sides_of_november():
    rows, todo, _ = sort([rec(svc("A", f"n{i}")) for i in range(10)] + [rec(svc("A", f"o{i}"), OLD) for i in range(10)])
    pick = d.sample(todo, rows, 3, 2, "s")
    assert sum("/n" in p for p in pick) == 3 and sum("/o" in p for p in pick) == 2 and pick == d.sample(todo, rows, 3, 2, "s")


def test_who_an_organisation_is():
    v = lambda p, t, c="US": {"publisher": p, "publisher_type": t, "country": c, "datasets": 1}
    orgs = {"a": v("A credit line", "local-gov"), "b": v("USGS and others", "curated-collection"), "c": v("NOAA, Esri", "curated-collection"),
            "d": v("Kept private", "local-gov"), "e": v("Somebody", "curated-collection"), "f": v("x", "curated-collection", "")}
    keep, copies, differ = d.introduce(orgs, {"a": {"name": "City of Ayr"}, "b": {"name": "U.S. Geological Survey"}, "c": {"name": "Esri"},
                                              "f": {"name": "Ayr City Council", "region": "GB"}})
    assert keep["a"]["publisher"] == "City of Ayr" and keep["a"]["publisher_type"] == "local-gov"
    assert keep["b"]["publisher_type"] == "central-gov"
    assert keep["d"]["publisher"] == "Kept private" and keep["d"]["named_by"] == "the atlas"
    assert keep["f"]["country"] == "GB" and keep["f"]["publisher_type"] == "local-gov"
    assert {o for o, _ in copies} == {"c", "e"}
    assert ("a", "A credit line", "City of Ayr") in differ


def test_organisations_come_from_the_published_index(tmp_path):
    eps = lambda *u: json.dumps([{"url": x + "/0", "service_url": x} for x in u])
    pd.DataFrame([("P", "local-gov", "GB", eps(svc("A", "1"))), ("P", "local-gov", "GB", eps(svc("A", "2"))), ("Q", "x", "", eps(svc("A", "3"))),
                  ("R", "", "", eps("https://own.example/arcgis/rest/services/s/MapServer"))],
                 columns=["publisher", "publisher_type", "country", "endpoints"]).to_parquet(tmp_path / "d.parquet")
    assert d.organisations(str(tmp_path / "d.parquet")) == {"A": {"publisher": "P", "publisher_type": "local-gov", "country": "GB", "datasets": 3}}


def test_a_share_with_its_range():
    assert d.rate(0, 0) == "none sampled" and d.rate(50, 100) == "50% (40% to 60%)"
