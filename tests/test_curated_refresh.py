"""The curated refresh's comparison rules (atlas/curated_refresh.py). No network."""
from atlas.curated_refresh import arcgis_layer_url, clean, compare, report, snapshot, text_hash, wfs_fields

EP = {"key": "rec:0", "record": "rec", "seed_file": "s.yaml", "protocol": "arcgis-featureserver", "url": "u"}


def snap_one(result, previous=None, today="2027-02-15"):
    prev = {p["key"]: p for p in (previous or [])}
    return snapshot([EP], [result], prev, today), prev


def ok(**kw):
    return {"read": "ok", "licence": "OGL v3", "fields": {"NAME": "String", "CODE": "String"}, "geometry": "Polygon",
            "count": 100} | kw


def test_clean_ignores_markup_and_spacing():
    assert clean("<p><b>Open&nbsp;Government</b>\n Licence</p>") == "Open Government Licence"
    assert text_hash("<p>OGL  v3</p>") == text_hash("ogl v3")


def test_layer_url():
    assert arcgis_layer_url("https://h/arcgis/rest/services/X/FeatureServer/") == "https://h/arcgis/rest/services/X/FeatureServer/0"
    assert arcgis_layer_url("https://h/arcgis/rest/services/X/MapServer/3") == "https://h/arcgis/rest/services/X/MapServer/3"


def test_first_run_is_a_baseline():
    s, prev = snap_one(ok())
    d = compare(s, prev)
    assert d["alerts"] == [] and [x["key"] for x in d["new"]] == ["rec:0"]
    assert s[0]["licence_read"] == "2027-02-15"
    assert "baseline" in report(s, d, "2027-02-15", first=True)


def test_no_change_no_alert():
    first, _ = snap_one(ok(), today="2026-11-29")
    s, prev = snap_one(ok(), first)
    d = compare(s, prev)
    assert d["alerts"] == [] and not d["counts"] and not d["fields"]


def test_field_gone_licence_changed_count_zero_geometry_alert():
    first, _ = snap_one(ok(), today="2026-11-29")
    s, prev = snap_one(ok(licence="Non-commercial only", fields={"NAME": "String", "CODE2": "String"}, count=0,
                          geometry="Point"), first)
    d = compare(s, prev)
    text = " ".join(d["alerts"])
    assert "fields gone: CODE" in text and "licence text changed" in text and "count 100 -> 0" in text
    assert "geometry Polygon -> Point" in text
    assert d["fields"][0][2] == ["CODE2"]


def test_added_field_and_small_count_change_are_notes():
    first, _ = snap_one(ok(), today="2026-11-29")
    s, prev = snap_one(ok(fields={"NAME": "String", "CODE": "String", "NEW": "Integer"}, count=110), first)
    d = compare(s, prev)
    assert d["alerts"] == [] and d["counts"] and not d["big_counts"]
    s, prev = snap_one(ok(count=40), first)
    assert compare(s, prev)["big_counts"]


def test_failed_read_keeps_licence_and_isnt_a_change():
    first, _ = snap_one(ok(), today="2026-11-29")
    s, prev = snap_one({"read": "fail", "error": "HTTP 503"}, first)
    assert s[0]["licence"] == "OGL v3" and s[0]["licence_read"] == "2026-11-29" and not s[0]["licence_gone"]
    d = compare(s, prev)
    assert d["alerts"] == [] and d["newly_failed"]
    # next quarter it reads again with the same text: still no change
    s2, prev2 = snap_one(ok(), s)
    assert compare(s2, prev2)["alerts"] == []


def test_licence_no_longer_given_is_flagged_not_alerted():
    first, _ = snap_one(ok(), today="2026-11-29")
    s, prev = snap_one(ok(licence=""), first)
    d = compare(s, prev)
    assert s[0]["licence_gone"] and s[0]["licence"] == "OGL v3" and d["licence_gone"] and d["alerts"] == []


def test_empty_field_list_is_not_fields_gone():
    first, _ = snap_one(ok(), today="2026-11-29")
    s, prev = snap_one(ok(fields={}), first)
    assert compare(s, prev)["alerts"] == []


def test_wfs_fields():
    xsd = b"""<xsd:schema xmlns:xsd="http://www.w3.org/2001/XMLSchema">
      <xsd:complexType name="sitesType"><xsd:complexContent><xsd:extension base="gml:AbstractFeatureType"><xsd:sequence>
        <xsd:element name="geom" type="gml:MultiSurfacePropertyType"/>
        <xsd:element name="site_name" type="xsd:string"/>
        <xsd:element name="area_ha" type="xsd:double"/>
      </xsd:sequence></xsd:extension></xsd:complexContent></xsd:complexType>
      <xsd:element name="sites" type="ns:sitesType"/></xsd:schema>"""
    assert wfs_fields(xsd) == {"geom": "MultiSurfacePropertyType", "site_name": "string", "area_ha": "double"}


def test_robots_refusal_is_not_read_not_failed():
    import asyncio

    from atlas.curated_refresh import Reader
    from atlas.net import Resp

    class Fake:
        async def get(self, url, retries=1):
            return Resp(url=url, status=0, ms=0, error="robots.txt disallows")

    r = asyncio.run(Reader(Fake()).read({**EP, "url": "https://h/arcgis/rest/services/X/MapServer/0", "service_url": "", "info": {}}))
    assert r == {"read": "not read", "error": "robots.txt disallows"}
