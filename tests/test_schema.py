"""Fields and codes kept by the sweep (atlas/schema.py, 2 Jan 2027)."""
import asyncio
import json
from datetime import date

import pandas as pd

from atlas import crawl_arcgis, schema, sweep
from atlas.record import Layer

SVC = "https://h.example/arcgis/rest/services/S/FeatureServer"
COLS = ["uid", "dataset_id", "service_url", "protocol", "match_key", "orig_title", "orig_abstract"]
DOMAIN = {"type": "codedValue", "codedValues": [{"code": 1, "name": "Grade I"}, {"code": 2, "name": "Grade II"}]}


def test_codes_from_a_domain_types_and_a_legend():
    L = {"fields": [{"name": "GRADE", "alias": "Grade", "domain": DOMAIN}, {"name": "KIND"}, {"name": "ZONE"}, {"name": "X"}],
         "typeIdField": "kind", "types": [{"id": 3, "name": "Bridge"}],
         "drawingInfo": {"renderer": {"type": "uniqueValue", "field1": "ZONE", "uniqueValueInfos": [
             {"value": "AE", "label": "1% annual chance"}, {"value": "X", "label": "X"}, {"value": "AE", "label": "again"}]}}}
    assert json.loads(schema.layer_codes(L)) == {
        "GRADE": {"from": "domain", "values": [["1", "Grade I"], ["2", "Grade II"]]},
        "KIND": {"from": "types", "values": [["3", "Bridge"]]},
        "ZONE": {"from": "legend", "values": [["AE", "1% annual chance"], ["X"]]}}


def test_a_staff_list_is_not_kept_but_a_kind_of_owner_is():
    f = lambda n, a="": {"name": n, "alias": a, "domain": DOMAIN}
    got = json.loads(schema.layer_codes({"fields": [f("Inspector"), f("INSP_BY", "Inspected By"), f("caseOfficer"), f("created_user"), f("OwnerType"), f("LocalAuthority")]}))
    assert set(got) == {"OwnerType", "LocalAuthority"}


def test_long_lists_are_cut_and_say_so():
    d = {"type": "codedValue", "codedValues": [{"code": i, "name": f"n{i}"} for i in range(80)]}
    c = json.loads(schema.layer_codes({"fields": [{"name": "A", "domain": d}]}))["A"]
    assert len(c["values"]) == 50 and c["of"] == 80


def test_two_field_legends_and_odd_shapes_give_nothing():
    two = {"type": "uniqueValue", "field1": "A", "field2": "B", "uniqueValueInfos": [{"value": "1,2"}]}
    assert schema.layer_codes({"fields": [{"name": "A"}, {"name": "B"}], "drawingInfo": {"renderer": two}}) == ""
    for odd in ({"fields": "none"}, {"fields": [{"name": "A", "domain": "x"}]}, {"fields": [{"name": "A"}], "drawingInfo": []}):
        assert schema.layer_codes(odd) == ""


def layer(fields, codes=""):
    return Layer(layer_url=f"{SVC}/0", service_url=SVC, service_type="arcgis-featureserver", layer_name="0", title="t", fields=fields, codes=codes)


def night(L, st=None, day=date(2027, 1, 3), status="ok"):
    u = layer([]).uid
    pop = pd.DataFrame([(u, "d", SVC, "arcgis-featureserver", u, "t", "")], columns=COLS)
    st = pd.DataFrame(columns=sweep.STATE_COLS) if st is None else st[sweep.STATE_COLS]
    out = sweep.apply(pop, st, {(SVC, "arcgis-featureserver"): (status, "", [L] if L else [], False, None)}, day)
    return out[0], out[4]["schemas"]


def test_written_once_then_only_on_a_change():
    st, rows = night(layer(["A|A|String"]))
    assert len(rows) == 1 and rows[0]["was"] is None and rows[0]["fields"] == ["A|A|String"] and rows[0]["read"] == "2027-01-03"
    st, rows2 = night(layer(["A|A|String"]), st, date(2027, 1, 10))
    assert rows2 == []
    st, rows3 = night(layer(["A|A|String"], '{"A":1}'), st, date(2027, 1, 17))
    assert rows3[0]["was"] == rows[0]["schema"] != rows3[0]["schema"]


def test_no_fields_back_is_not_read_rather_than_removed():
    st, _ = night(layer(["A|A|String"]))
    st2, rows = night(layer([]), st, date(2027, 1, 10))
    assert rows == [] and st2.iloc[0]["schema_seen"] == st.iloc[0]["schema_seen"]
    st3, rows = night(None, st2, date(2027, 1, 17), status="fail")
    assert rows == [] and st3.iloc[0]["schema_seen"] == st.iloc[0]["schema_seen"]


def test_undo_puts_the_old_fingerprint_back(tmp_path):
    st, rows = night(layer(["A|A|String"]))
    st2, rows2 = night(layer(["B|B|String"]), st, date(2027, 1, 10))
    st2[sweep.STATE_COLS].to_parquet(tmp_path / "state.parquet")
    pd.DataFrame(rows2).to_parquet(tmp_path / "s.parquet")
    assert schema.undo(str(tmp_path / "state.parquet"), str(tmp_path / "s.parquet")) == 1
    back = sweep.load_state(str(tmp_path / "state.parquet"))
    assert back.iloc[0]["schema_seen"] == rows[0]["schema"]
    assert len(night(layer(["B|B|String"]), back, date(2027, 1, 17))[1]) == 1


def test_crawl_files_stay_as_they_were():
    assert "codes" not in layer(["A|A|String"], "{}").to_row()


class Fake:
    """`/layers` refused: the crawler falls back to the service's summary."""
    async def get(self, url, **k):
        body = {"layers": [{"id": 0, "name": "L"}]} if url.endswith("/FeatureServer?f=json") else {"error": {"code": 400}}
        return type("R", (), {"ok": True, "ms": 1, "error": "", "status": 200, "cors": True, "json": lambda self: body})()


def test_the_crawlers_fallback_has_no_fields():
    ls, st = asyncio.run(crawl_arcgis.crawl_service(Fake(), SVC, {}))
    assert st["ok"] and len(ls) == 1 and ls[0].fields == [] and ls[0].codes == ""
