"""atlas/authority.py: levels from the national list, the name and server rules, and the server corrections (22 Dec 2026)."""
import json
import re

import pandas as pd
import pytest
import yaml

from atlas import authority as au
from atlas import authority_batch as ab

AGOL = "https://services.arcgis.com/{org}/arcgis/rest/services/x/FeatureServer/0"


def ds(rows):
    out = []
    for i, (pub, typ, country, url, *layer) in enumerate(rows):
        eps = [{"protocol": "wms", "url": url, "layer_name": layer[0] if layer else ""}]
        out.append({"dataset_id": f"d{i}", "title": f"t{i}", "publisher": pub, "publisher_type": typ, "country": country, "endpoints": json.dumps(eps)})
    return pd.DataFrame(out)


def levels(rows, model=None):
    a = au.assess(ds(rows), model=model or {})
    return list(zip(a.authority, a.authority_basis, a.authority_body))


def test_list_file_is_sound():
    doc = yaml.safe_load(au.BODIES.read_text())
    au.Bodies()  # raises on an unknown level or an id listed twice
    for group, items in doc.items():
        for b in items:
            assert str(b.get("evidence", "")).startswith("http"), b
            if group == "platforms":
                assert b.get("default", "unknown") in au.RANK
                continue
            assert b.get("subject") and b.get("match"), b["id"]
            if b["match"].get("names"):
                re.compile(b["match"]["names"])
            if b.get("ask"):
                assert b["ask"]["recommend"] in au.RANK and (b["ask"].get("why") or b["ask"].get("group") == "devolved"), b["id"]
    places = [h for g, i in doc.items() if g != "platforms" for b in i for k in ("hosts", "agol_orgs", "paths") for h in b["match"].get(k) or []]
    assert len(places) == len(set(places)), "a server listed for two bodies"


def test_own_server_beats_the_credit_and_pdok_goes_by_path():
    assert levels([
        ("PDOK", "public-body", "NL", "https://service.pdok.nl/cbs/wijken/wms/v1_0#x"),
        ("PDOK", "public-body", "NL", "https://service.pdok.nl/rioned/riool/wms/v1_0#x"),
        ("PDOK", "public-body", "NL", "https://service.pdok.nl/newowner/a/wms/v1_0#x"),
        ("U.S. Fish & Wildlife Service", "central-gov", "US", "https://fwspublicservices.wim.usgs.gov/a/MapServer/0"),
    ]) == [("national-authority", "list", "nl-cbs"), ("other", "list", "nl-rioned"), ("national", "platform", None),
           ("national-authority", "list", "us-usfws")]


def test_a_credit_alone_never_reaches_the_top_on_a_reusers_server():
    a = au.assess(ds([("U.S. Geological Survey", "business", "US", "https://gis.contractor.com/a/MapServer/0"),
                      ("Natural England", "central-gov", "GB", AGOL.format(org="JJzESW51TqeY9uat")),
                      ("U.S. Census Bureau", "curated-collection", "", AGOL.format(org="P3ePLMYs2RVChkJx")),
                      ("Natural England", "public-body", "GB", "https://x.example.org/a/FeatureServer/0", "uk-sac-england:0")]), model={})
    assert list(a.authority) == ["other", "national-authority", "national-authority", "national-authority"]
    assert a.authority_claim[0] == "us-usgs" and a.authority_body[0] is None
    assert list(a.authority_basis[1:]) == ["list-name"] * 3


def test_a_state_agency_is_not_the_national_one():
    assert levels([("Illinois Environmental Protection Agency", "regional-gov", "US", "https://geoservices.epa.illinois.gov/a/MapServer/0"),
                   ("NSW Department of Climate Change, Energy, the Environment and Water", "public-body", "AU",
                    "https://mapprod2.environment.nsw.gov.au/a/MapServer/0")]) == [("regional", "type", None), ("regional", "name", None)]


def test_councils_typed_public_body_are_local():
    got = levels([("Wigan Council", "public-body", "GB", "https://maps.wigan.gov.uk/a/wms"),
                  ("King County", "regional-gov", "US", "https://gis.kingcounty.gov/a/MapServer/0"),
                  ("Horizons Regional Council", "regional-gov", "NZ", "https://maps.horizons.govt.nz/a/MapServer/0"),
                  ("geoservices.noord-holland.nl", "public-body", "NL", "https://geoservices.noord-holland.nl/a/wms"),
                  ("Umweltbundesamt GmbH", "public-body", "AT", "https://gis.umweltbundesamt.at/a/wms"),
                  ("Sunshine Coast Council Public Access Hub", "public-body", "AU", "https://geopublic.scc.qld.gov.au/a/MapServer/0"),
                  ("LVermGeo im Auftrag von Erbach", "public-body", "DE", "https://www.geoportal.rlp.de/a/wms")])
    assert [g[0] for g in got] == ["local", "local", "regional", "regional", "unknown", "local", "local"]


def test_the_model_only_fills_gaps_and_never_gives_the_top():
    rows = [("Bundesamt für Naturschutz", "public-body", "DE", "https://geodienste.bfn.de/a/wms"),
            ("Wigan Council", "public-body", "GB", "https://maps.wigan.gov.uk/a/wms")]
    model = {au.name_key("Bundesamt für Naturschutz", "DE"): "national-authority", au.name_key("Wigan Council", "GB"): "other"}
    assert [g[:2] for g in levels(rows, model)] == [("national", "model"), ("local", "name")]
    model[au.name_key("Bundesamt für Naturschutz", "DE")] = ("regional", False)
    assert levels(rows, model)[0][:2] == ("regional", "model-unsure")
    got = au.load_model()
    assert len(got) > 2000 and {(v[0] if isinstance(v, tuple) else v) for v in got.values()} <= set(au.RANK)


def test_robs_answers_to_the_edge_cases():
    d = au.correct_publishers(ds([
        ("Scottish Environment Protection Agency", "regional-gov", "GB", "https://map.sepa.org.uk/a/MapServer/0"),
        ("Atkins Geospatial", "business", "GB", "https://msmap1.atkinsgeospatial.com/geoserver/nmp/wms#x"),
        ("Defra group ArcGIS Online organisation", "central-gov", "GB", AGOL.format(org="JJzESW51TqeY9uat")),
        ("The Rivers Trust", "civil-society", "GB", AGOL.format(org="KB6uNVj5ZcJr7jUP")),
        ("Squaxin Island Tribe", "local-gov", "US", "https://maps.squaxin.us/a/MapServer/0"),
        ("Illinois State Water Survey", "academic", "US", "https://gismaps.isws.illinois.edu/a/MapServer/0"),
        ("PDOK", "public-body", "NL", "https://service.pdok.nl/rvo/natura2000/wms/v1_0#x"),
        ("PDOK", "public-body", "NL", "https://service.pdok.nl/rvo/gewaspercelen/wms/v1_0#x"),
        ("Rijkswaterstaat", "public-body", "NL", "https://haleconnect.com/ows/a#x"),
        ("Somebody", "local-gov", "DE", "https://haleconnect.com/ows/b#x"),
        ("arcgis.lcc.wspdigital.com", "unknown", "AU", "https://arcgis.lcc.wspdigital.com/server/rest/services/LoganHub/Logan_Planning_Scheme_v8_0_20240822/MapServer/0"),
        ("arcgis.lcc.wspdigital.com", "unknown", "AU", "https://arcgis.lcc.wspdigital.com/server/rest/services/LoganHub/Logan_Planning_Scheme_v9_2_20250527/MapServer/0"),
        ("arcgis.lcc.wspdigital.com", "unknown", "AU", "https://arcgis.lcc.wspdigital.com/server/rest/services/LoganHub/Logan_Base_Data_DRAFT_20250821/MapServer/0")]))
    a = au.assess(d, model={})
    top = "national-authority"
    assert list(a.authority) == [top, top, top, "other", "regional", "regional", top, "national", top, "local", "local", "local", "local"]
    assert d.publisher[1] == "Scottish Government, Marine Directorate" and d.publisher[10] == "Logan City Council"
    assert list(a.edition[10:]) == ["superseded", None, "draft"]


def test_a_guest_in_a_listed_bodys_organisation_keeps_its_own_level():
    org = AGOL.format(org="LM9GyVFsughzHdbO")
    assert [g[:2] for g in levels([("Stirling Council - insights by location", "local-gov", "GB", org), ("NatureScot", "regional-gov", "GB", org)])] == [
        ("local", "name"), ("national-authority", "list")]


def test_corrections_need_the_server_and_the_wrong_name():
    d = au.correct_publishers(ds([
        ("City of Ny, New York", "local-gov", "US", "https://gisservices.dec.ny.gov/arcgis/rest/services/a/MapServer/0"),
        ("City of Ny, New York", "local-gov", "US", "https://gis.elsewhere.ny.gov/arcgis/rest/services/a/MapServer/0"),
        ("For dam info search on: Dams Within Jurisdiction of the State of California", "regional-gov", "US", "https://gis.water.ca.gov/a/MapServer/0"),
        ("City of Ca, California", "local-gov", "US", "https://gis.dublin.ca.gov/a/MapServer/0")]))
    assert list(d.publisher) == ["New York State Department of Environmental Conservation", "City of Ny, New York",
                                 "For dam info search on: Dams Within Jurisdiction of the State of California", "City of Dublin, California"]
    assert list(d.publisher_type) == ["regional-gov", "local-gov", "regional-gov", "local-gov"]
    assert list(au.assess(d, model={}).authority) == ["regional", "local", "regional", "local"]


def test_the_publish_carries_levels_but_not_the_corrected_names():
    """Levels go out as a new column (step 4, 22 Dec); names and types move today's ranking, so they wait for step 5's
    opt-in. tests/test_standing_publish.py checks the published names. Since step 6 (Rob's go, 23 Dec) the D1 load carries
    the level, from atlas/standing.py; the corrected names still go nowhere, so the default order can't move."""
    src = lambda f: (au.ROOT / "atlas" / f).read_text()
    for f in ("api_data.py", "hand_fixes.py", "quality.py"):
        assert not any(w in src(f) for w in ("import authority", "authority import", "correct_publishers")), f
    assert "publisher" not in __import__("atlas.standing", fromlist=["COLUMNS"]).COLUMNS
    assert src("combine.py").count("correct_publishers") == 1  # inside add_standing, on a copy


def _res(cid, level, kind="succeeded"):
    msg = {"content": [{"type": "tool_use", "input": {"body": "b", "level": level, "sure": True}}], "usage": {"input_tokens": 1000, "output_tokens": 50}}
    return json.dumps({"custom_id": cid, "result": {"type": kind, "message": msg} if kind == "succeeded" else {"type": kind}})


def test_model_pass_resends_once_and_adds_up_the_cost(tmp_path, monkeypatch):
    names = tmp_path / "n.jsonl"
    names.write_text("\n".join(json.dumps(x) for x in [
        {"key": "DE|a", "publisher": "A", "country": "DE", "hosts": ["a.de"], "titles": ["t"], "expected": None},
        {"key": "GB|b", "publisher": "B", "country": "GB", "hosts": ["b.uk"], "titles": [], "expected": "local"},
        {"key": "FR|c", "publisher": "C", "country": "FR", "hosts": [], "titles": [], "expected": None}]))
    sent, answers = [], {"b1": [_res("n0", "regional"), _res("n1", "local"), _res("n2", "", "errored")], "b2": [_res("n2", "nonsense")]}

    def fake(method, url, body=None):
        if method == "POST":
            sent.append([q["custom_id"] for q in body["requests"]])
            return json.dumps({"id": f"b{len(sent)}"}).encode()
        if url.startswith("res:"):
            return "\n".join(answers[url[4:]]).encode()
        return json.dumps({"processing_status": "ended", "results_url": "res:" + url.rsplit("/", 1)[1]}).encode()

    monkeypatch.setattr(ab, "_req", fake)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr("sys.argv", ["x", "--names", str(names), "--out", str(tmp_path / "out")])
    ab.main()
    assert sent == [["n0", "n1", "n2"], ["n2"]]
    got = pd.read_json(tmp_path / "out" / "answers.jsonl", lines=True)
    assert list(got.level[:2]) == ["regional", "local"] and pd.isna(got.level[2])
    assert "$0.0002" in (tmp_path / "out" / "COST.md").read_text() and "without an answer: 1" in (tmp_path / "out" / "COST.md").read_text()
    assert "1 of 1 (100%)" in (tmp_path / "out" / "SCORE.md").read_text()


def test_model_pass_refuses_too_many(tmp_path, monkeypatch):
    p = tmp_path / "n.jsonl"
    p.write_text("\n".join(['{"publisher": "x"}'] * (ab.MAX_NAMES + 1)))
    monkeypatch.setattr("sys.argv", ["x", "--names", str(p), "--out", str(tmp_path / "o")])
    with pytest.raises(SystemExit, match="ask Rob"):
        ab.main()
