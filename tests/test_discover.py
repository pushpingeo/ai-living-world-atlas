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


def test_machine_made_layers_are_turned_away_only_from_an_organisations_own_account():
    from atlas.quality import machine_made, score
    row = {"discovered_via": "agol:orgid:A", "title": "Amenities joined", "portal_abstract": "Output generated from running the Join Features analysis tool.",
           "service_url": svc("A", "x"), "publisher_type": "central-gov", "country": "US", "check_status": "ok", "bbox": [0, 0, 1, 1], "licence_text": "CC BY 4.0"}
    assert machine_made(row) == "analysis-output" and not score(row)["q_pass"] and "analysis-output" in score(row)["q_flags"]
    assert machine_made({**row, "discovered_via": "hub:x"}) is None
    assert machine_made({**row, "portal_title": "SR 02 Vehicle Fuel_form", "portal_abstract": ""}) == "survey-form"
    ok = {**row, "portal_abstract": "Flood extents generated by the hydrology team for the 2026 study of the lower river and its floodplain."}
    assert machine_made(ok) is None and score(ok)["q_pass"]
    assert machine_made({**row, "title": "Election results", "portal_abstract": "Turnout by ward"}) is None


def test_a_batch_names_its_organisations():
    import glob
    for p in glob.glob("vocab/batches/*.yaml"):
        o = d.batch_orgs(p)
        assert o and all(v["publisher"] and v["publisher_type"] in d.TYPE_OF.values() and len(k) == 16 for k, v in o.items())


def test_comparing_before_and_after():
    c = ["dataset_id", "dataset_key", "endpoints", "publisher", "title"]
    b = pd.DataFrame([("1", "1", "e", "P", "T"), ("2", "2", "e", "P", "T")], columns=c)
    a = pd.concat([b, pd.DataFrame([("3", "3", "e", "Q", "U")], columns=c)])
    r = d.compare(b, a)
    assert r["added"] == 1 and not any(v for v in r.values() if isinstance(v, list))
    a2 = pd.DataFrame([("1", "9", "f", "P", "T")], columns=c)
    r = d.compare(b, a2)
    assert r["ids gone"] == ["2"] and r["keys changed"] == ["1"] and r["endpoints changed"] == ["1"]


def test_one_of_each_numbered_series():
    def item(name, title, about):
        r = rec(svc("A", name), title=title)
        r.abstract = about
        return norm_url(svc("A", name)), ("A", r)
    flood = dict(item(f"m{i}", f"Marianna{i}ft", f"Flood extent map for the Chipola River at a stage of {i} ft") for i in range(9, 20))
    atlas = dict(item(f"e{i}", t, "This is an EnviroAtlas web service") for i, t in enumerate("abcdefghij"))
    few = dict(item(f"c{i}", f"Counties {2010 + i}", "County boundaries") for i in range(5))
    left, kept = d.one_of_each_series({**flood, **atlas, **few})
    assert kept == {norm_url(svc("A", "m9")): 11}
    assert len(left) == 1 + 10 + 5


def test_a_title_that_is_only_a_number():
    from atlas.quality import machine_made
    row = {"discovered_via": "agol:orgid:A", "portal_abstract": "These flood extent maps are produced using a model of the river."}
    assert machine_made({**row, "title": "29ft"}) == "only-a-number" and machine_made({**row, "title": "x", "portal_title": "54 ft"}) == "only-a-number"
    for ok in ("80 meter isobath", "2020 Census Tracts", "HUC 8", "Marianna20ft"):
        assert machine_made({**row, "title": ok}) is None


def test_layers_about_private_people_are_turned_away():
    from atlas.quality import about_people
    own = {"discovered_via": "agol:orgid:A", "title": "Layer"}
    f = lambda *names: {**own, "fields": [f"{n}|{n}|String" for n in names]}
    for bad in (("FIRSTNAME", "LASTNAME", "HOMEPHONE"), ("tenant_address",), ("LAST_NAME", "FIRST_NAME"), ("Fullname", "Email"), ("submitter_email",)):
        assert about_people(f(*bad)), bad
    for ok in (("FULLNAME", "MTFCC"), ("FNAME", "TYPE"), ("LNAME", "SIGN1"), ("Applicant", "County"), ("NAME", "TELEPHONE", "EMAIL"), ("TenantZipCode",)):
        assert not about_people(f(*ok)), ok
    assert about_people({**own, "abstract": "Count of Foster Youth Ages 14-17"})
    assert not about_people({**f("FIRSTNAME", "LASTNAME"), "discovered_via": "ckan:x"})  # layers already published aren't touched here


def test_two_blanks_are_not_a_change():
    x = pd.DataFrame({"dataset_id": ["a", "b"], "dataset_key": ["k", None], "endpoints": "", "publisher": "p", "title": "t"})
    assert d.compare(x, x)["keys changed"] == []
