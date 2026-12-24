"""The sweep's retiring rules: 3 failed checks over 14+ days, a cap per run, and curated endpoints never retired.

Run: python -m pytest tests
"""
import json
from datetime import date
from types import SimpleNamespace

import pandas as pd

from atlas import sweep

TODAY = date(2026, 12, 1)
POP_COLS = ["uid", "dataset_id", "service_url", "protocol", "match_key", "orig_title", "orig_abstract"]


def world(n, first_fail="2026-11-17", fails=2, curated=()):
    """n endpoints, one per service, each on its own host, each already failing `fails` times since `first_fail`."""
    pop, st = [], []
    for i in range(n):
        uid, svc = f"u{i}", f"https://host{i}.example/arcgis/rest/services/S{i}/MapServer"
        mk = f"url:{svc}/0" if i in curated else uid
        pop.append((uid, f"d{i}", svc, "arcgis-mapserver", mk, "t", "a"))
        row = dict.fromkeys(sweep.STATE_COLS)
        row.update(uid=uid, dataset_id=f"d{i}", service_url=svc, protocol="arcgis-mapserver", status="fail",
                   last_checked="2026-11-28", fails_in_row=fails, first_fail=first_fail, retired=False)
        st.append(row)
    return pd.DataFrame(pop, columns=POP_COLS), pd.DataFrame(st, columns=sweep.STATE_COLS)


def all_fail(pop):
    return {(s, p): ("fail", "timeout", [], None, None) for s, p in zip(pop["service_url"], pop["protocol"])}


def test_retires_after_three_fails_over_fourteen_days():
    pop, st = world(5)
    out, _, _, _, r = sweep.apply(pop, st, all_fail(pop), TODAY)
    assert out["retired"].all() and (out["retired_at"] == "2026-12-01").all()
    assert {k: r[k] for k in ("due", "cap", "held", "curated")} == {"due": 5, "cap": sweep.RETIRE_CAP, "held": False, "curated": []}


def test_not_retired_before_fourteen_days_or_three_checks():
    pop, st = world(3, first_fail="2026-11-20")          # 11 days
    assert not sweep.apply(pop, st, all_fail(pop), TODAY)[0]["retired"].any()
    pop, st = world(3, fails=1)                          # second failed check only
    assert not sweep.apply(pop, st, all_fail(pop), TODAY)[0]["retired"].any()


def test_over_the_cap_nothing_is_retired_but_the_failures_are_still_counted():
    pop, st = world(6)
    out, _, _, _, r = sweep.apply(pop, st, all_fail(pop), TODAY, retire_cap=5)
    assert not out["retired"].any() and out["retired_at"].isna().all()
    assert (out["fails_in_row"] == 3).all() and (out["status"] == "fail").all()
    assert r["held"] and r["due"] == 6


def test_at_the_cap_they_are_retired():
    pop, st = world(5)
    out, _, _, _, r = sweep.apply(pop, st, all_fail(pop), TODAY, retire_cap=5)
    assert out["retired"].all() and not r["held"]


def test_a_curated_endpoint_is_listed_not_retired_and_doesnt_count_towards_the_cap():
    pop, st = world(4, curated={0})
    out, _, _, _, r = sweep.apply(pop, st, all_fail(pop), TODAY, retire_cap=3)
    by = out.set_index("uid")["retired"]
    assert not by["u0"] and by[["u1", "u2", "u3"]].all()
    assert not r["held"] and r["due"] == 3
    assert [c[0] for c in r["curated"]] == ["u0"]


def test_a_retired_endpoint_that_answers_comes_back():
    pop, st = world(1)
    st.loc[0, ["retired", "retired_at"]] = [True, "2026-11-30"]
    layer = SimpleNamespace(uid="u0", layer_url=pop.loc[0, "service_url"] + "/0", title="t", abstract="a")
    res = {(pop.loc[0, "service_url"], "arcgis-mapserver"): ("ok", "", [layer], None, None)}
    out = sweep.apply(pop, st, res, TODAY)[0]
    assert not out.loc[0, "retired"] and out.loc[0, "fails_in_row"] == 0 and out.loc[0, "detail"].startswith("revived")


def test_the_report_says_when_retirements_were_held_and_names_curated_ones():
    pop, st = world(6, curated={0})
    res = all_fail(pop)
    out, outcomes, _, down, r = sweep.apply(pop, st, res, TODAY, retire_cap=2)
    md, h = sweep.report(out, outcomes, res, down, 0, "", TODAY, 60, {}, len(res), r)
    assert "Retirements held: 5 endpoints" in md and "cap of 2" in md
    assert "Curated endpoints failing long enough to retire: 1" in md and "d0" in md
    assert h["retired_today"] == 0


def test_curated_services_are_due_every_night_others_weekly():
    pop, st = world(3, curated={0})
    st["status"], st["fails_in_row"], st["first_fail"], st["last_checked"] = "ok", 0, None, "2026-11-30"  # yesterday
    due = sweep.due_services(pop, st, TODAY, cap=10, seed=1)
    assert due == [(pop.loc[0, "service_url"], "arcgis-mapserver")]
    st["last_checked"] = TODAY.isoformat()  # already checked today: nothing due
    assert sweep.due_services(pop, st, TODAY, cap=10, seed=1) == []


def test_curated_services_come_first_under_the_cap():
    pop, st = world(5, curated={4})
    st["status"], st["fails_in_row"], st["first_fail"], st["last_checked"] = "ok", 0, None, "2026-11-20"
    assert sweep.due_services(pop, st, TODAY, cap=1, seed=1) == [(pop.loc[4, "service_url"], "arcgis-mapserver")]


def test_the_report_lists_a_curated_endpoint_whose_layer_is_gone_on_its_first_miss():
    """England's SAC case (27 Nov): the service answers, but the curated layer id is no longer in it."""
    pop, st = world(2, curated={0}, fails=0, first_fail=None)
    st["status"] = "ok"
    other = SimpleNamespace(uid="x", layer_url=pop.loc[0, "service_url"] + "/1", title="t", abstract="a")
    res = {(pop.loc[0, "service_url"], "arcgis-mapserver"): ("ok", "", [other], None, None),
           (pop.loc[1, "service_url"], "arcgis-mapserver"): ("fail", "timeout", [], None, None)}
    out, outcomes, _, down, r = sweep.apply(pop, st, res, TODAY)
    md, h = sweep.report(out, outcomes, res, down, 0, "", TODAY, 60, {}, len(res), r)
    assert "Curated endpoints not answering: 1." in md and "d0 missing" in md and "d1" not in md.split("## Hosts")[0]
    assert h["curated_not_ok"] == 1


def test_the_report_says_when_every_curated_endpoint_answers():
    pop, st = world(1, curated={0}, fails=0, first_fail=None)
    layer = SimpleNamespace(uid="u0", layer_url=pop.loc[0, "service_url"] + "/0", title="t", abstract="a")
    res = {(pop.loc[0, "service_url"], "arcgis-mapserver"): ("ok", "", [layer], None, None)}
    out, outcomes, _, down, r = sweep.apply(pop, st, res, TODAY)
    md, h = sweep.report(out, outcomes, res, down, 0, "", TODAY, 60, {}, len(res), r)
    assert "Curated endpoints: all answering" in md and h["curated_not_ok"] == 0


def test_a_curated_wfs_layer_is_matched_by_its_own_name():
    base = "https://datamap.example/geoserver/ows"
    e = {"uid": "u0", "url": base + "#ns:Kept", "layer_name": "uk-x:0"}
    assert sweep.match_key(e) == "url:" + base + "#ns:Kept"
    pop = pd.DataFrame([("u0", "d0", base, "wfs", sweep.match_key(e), "t", "a")], columns=POP_COLS)
    row = dict.fromkeys(sweep.STATE_COLS)
    row.update(uid="u0", dataset_id="d0", service_url=base, protocol="wfs", status="ok", last_checked="2026-11-30",
               fails_in_row=0, retired=False)
    st = pd.DataFrame([row], columns=sweep.STATE_COLS)
    for name, want in (("ns:Other", "missing"), ("ns:Kept", "ok")):
        L = SimpleNamespace(uid="crawl", layer_url=f"{base}#{name}", title="t", abstract="a")
        out = sweep.apply(pop, st, {(base, "wfs"): ("ok", "", [L], None, None)}, TODAY)[0]
        assert out.loc[0, "status"] == want


def _one_curated(e, base, proto):
    pop = pd.DataFrame([("u0", "d0", base, proto, sweep.match_key(e), "t", "a")], columns=POP_COLS)
    row = dict.fromkeys(sweep.STATE_COLS)
    row.update(uid="u0", dataset_id="d0", service_url=base, protocol=proto, status="ok", last_checked="2026-11-30",
               fails_in_row=0, retired=False)
    return pop, pd.DataFrame([row], columns=sweep.STATE_COLS)


def test_a_curated_wcs_given_as_the_bare_service_is_matched_by_the_coverage_its_sample_url_names():
    """The values wave's terrain WCSs (29 Nov): no "#layer" in the address, so they read "missing" every night."""
    base = "https://wcs.example/geobasis/wcs_nw_dgm"
    info = json.dumps({"sample": {"sample_url": "{url}?SERVICE=WCS&COVERAGEID=nw_dgm&SUBSET=x({xmin},{xmax})"}})
    e = {"uid": "u0", "protocol": "wcs", "url": base, "service_url": base, "layer_name": "de-x:0", "info": info}
    pop, st = _one_curated(e, base, "wcs")
    for names, want in ((["other"], "missing"), (["NW_DGM"], "ok"), (["ns__nw_dgm", "x"], "ok"), ([], "missing")):
        layers = [SimpleNamespace(uid="crawl" + n, layer_url=f"{base}#{n}", title="t", abstract="a") for n in names]
        out = sweep.apply(pop, st, {(base, "wcs"): ("ok", "", layers, None, None)}, TODAY)[0]
        assert out.loc[0, "status"] == want, names


def test_a_bare_curated_ogc_service_with_no_layer_name_is_ok_when_it_lists_any_layer():
    base = "https://wcs.example/ows/elevation"
    e = {"uid": "u0", "protocol": "wcs", "url": base, "layer_name": "ca-x:0", "info": ""}
    assert sweep.match_key(e) == "svc:" + base
    pop, st = _one_curated(e, base, "wcs")
    L = SimpleNamespace(uid="c", layer_url=f"{base}#dtm", title="t", abstract="a")
    assert sweep.apply(pop, st, {(base, "wcs"): ("ok", "", [L], None, None)}, TODAY)[0].loc[0, "status"] == "ok"
    assert sweep.apply(pop, st, {(base, "wcs"): ("ok", "", [], None, None)}, TODAY)[0].loc[0, "status"] == "missing"


# 12 Dec 2026: what a failing host said, so the report tells a maintenance page from a host that is gone
def test_body_snippet_reads_a_maintenance_page():
    page = (b'<!doctype html><title>Site Maintenance</title><style>body { padding: 150px; }</style>'
            b'<img src="data:image/png;base64,AAAA"><h1>We&rsquo;ll be back soon!</h1>'
            b'<p>Sorry for the inconvenience but we&rsquo;re performing some maintenance at the moment.</p>')
    s = sweep.body_snippet(500, page)
    assert s.startswith('HTTP 500: "Site Maintenance - We’ll be back soon!')
    assert "padding" not in s and "base64" not in s


def test_body_snippet_without_an_answer_or_a_body():
    assert sweep.body_snippet(0, b"", "TimeoutError: ") == "no answer (TimeoutError)"
    assert sweep.body_snippet(503, b"") == "HTTP 503, empty body"
    assert sweep.body_snippet(404, b"x " * 500, width=20).endswith('..."')


def test_look_targets_takes_one_failing_service_per_down_host_after_the_curated_ones():
    res = {("https://a.org/s1", "wms"): ("fail",), ("https://a.org/s2", "wms"): ("fail",),
           ("https://b.org/s", "wms"): ("ok",), ("https://c.org/s", "wms"): ("fail",)}
    hosts, urls = sweep.look_targets(res, {"a.org", "b.org"}, ["https://cur.org/x"])
    assert urls == ["https://cur.org/x", "https://a.org/s1"] and hosts == {"a.org": "https://a.org/s1"}
    hosts, urls = sweep.look_targets(res, {"a.org"}, ["https://cur.org/x"], cap=1)
    assert urls == ["https://cur.org/x"] and hosts == {}


def test_the_report_shows_what_a_curated_service_and_a_down_host_said():
    pop, st = world(2, curated={0}, fails=0, first_fail=None)
    st["status"] = "ok"
    res = {(pop.loc[0, "service_url"], "arcgis-mapserver"): ("fail", "HTTP 500", [], None, None),
           (pop.loc[1, "service_url"], "arcgis-mapserver"): ("ok", "", [], None, None)}
    out, outcomes, _, down, r = sweep.apply(pop, st, res, TODAY)
    url = pop.loc[0, "service_url"]
    md, _ = sweep.report(out, outcomes, res, {"down.org"}, 0, "", TODAY, 60, {}, len(res), r,
                         {url: 'HTTP 500: "Site Maintenance"', "down.org": "no answer (TimeoutError)"})
    assert '(said today: HTTP 500: "Site Maintenance")' in md
    assert "  - down.org said: no answer (TimeoutError)" in md


# Robustness plan phase 1 (16 Dec): when a layer is no longer listed, one other layer in the service with the same title
# is recorded as evidence that it moved (atlas/identity.py turns it into "moved" at publish).
def _svc(pop, i=0):
    return pop.loc[i, "service_url"]


def test_missing_layer_with_one_same_title_layer_is_recorded_as_moved():
    pop, st = world(1, fails=0, curated=(0,))
    st.loc[0, "seen_title"] = "Special Areas of Conservation"
    moved = SimpleNamespace(uid="x1", layer_url=_svc(pop) + "/1", title="special areas  of conservation", abstract="")
    other = SimpleNamespace(uid="x2", layer_url=_svc(pop) + "/2", title="Ramsar", abstract="")
    out = sweep.apply(pop, st, {(_svc(pop), "arcgis-mapserver"): ("ok", "", [moved, other], None, None)}, TODAY)[0]
    assert out.loc[0, "status"] == "missing"
    assert (out.loc[0, "moved_hint_url"], out.loc[0, "moved_hint_since"]) == (_svc(pop) + "/1", TODAY.isoformat())
    md, _ = sweep.report(out, [("u0", "missing")], {}, set(), 0, "", TODAY, 60, {}, 1)
    assert f"a layer with the same title is now at {_svc(pop)}/1" in md


def test_two_same_title_layers_are_not_evidence():
    pop, st = world(1, fails=0, curated=(0,))
    st.loc[0, "seen_title"] = "Sites"
    a = SimpleNamespace(uid="x1", layer_url=_svc(pop) + "/1", title="Sites", abstract="")
    b = SimpleNamespace(uid="x2", layer_url=_svc(pop) + "/2", title="Sites", abstract="")
    out = sweep.apply(pop, st, {(_svc(pop), "arcgis-mapserver"): ("ok", "", [a, b], None, None)}, TODAY)[0]
    assert out.loc[0, "status"] == "missing" and out.loc[0, "moved_hint_url"] is None


def test_crawled_layer_uses_its_published_title_and_the_hint_clears_when_it_answers():
    pop, st = world(2, fails=0)
    pop.loc[0, "orig_title"] = "Flood zones"
    sib = SimpleNamespace(uid="u1x", layer_url=_svc(pop) + "/7", title="Flood Zones", abstract="")
    keep = SimpleNamespace(uid="kept", layer_url=_svc(pop) + "/8", title="Other", abstract="")
    res = {(_svc(pop), "arcgis-mapserver"): ("ok", "", [sib, keep], None, None)}
    pop.loc[1, "service_url"] = _svc(pop)  # a second published layer on the service is still listed, so u0 is "missing"
    pop.loc[1, ["uid", "match_key"]] = ["kept", "kept"]
    st.loc[1, "uid"] = "kept"
    out = sweep.apply(pop, st, res, TODAY)[0].set_index("uid")
    assert out.loc["u0", "moved_hint_url"] == _svc(pop) + "/7"
    back = SimpleNamespace(uid="u0", layer_url=_svc(pop) + "/0", title="Flood zones", abstract="")
    out2 = sweep.apply(pop, out.reset_index()[sweep.STATE_COLS], {(_svc(pop), "arcgis-mapserver"): ("ok", "", [back, keep], None, None)},
                       date(2026, 12, 2))[0].set_index("uid")
    assert out2.loc["u0", "status"] == "ok" and out2.loc["u0", "moved_hint_url"] is None
