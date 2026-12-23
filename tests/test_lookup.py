"""lookup_layer end to end, without the network: a register made by atlas/identity.py over two hand-made publishes,
loaded by atlas/api_data.py's own SQL into SQLite, and looked up by the Worker's own code (tests/lookup_driver.mjs,
node:sqlite standing in for D1). One case per status, and the ways an address can be written."""
import json
import shutil
import sqlite3
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from atlas import api_data
from atlas import identity as I

HERE = Path(__file__).resolve().parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node isn't installed")
ARC = "https://maps.example.gov/arcgis/rest/services/Sites/MapServer"
WFS = "https://geo.example.nl/geoserver/ows"


TILED = "https://basemap.example.gov/arcgis/rest/services/Imagery/MapServer"


def arc(uid, n, name=None):
    return {"uid": uid, "protocol": "arcgis-mapserver", "url": f"{ARC}/{n}", "service_url": ARC, "layer_name": name or str(n)}


def wfs(uid, name):
    return {"uid": uid, "protocol": "wfs", "url": f"{WFS}#{name}", "service_url": WFS, "layer_name": name}


def pub(groups):
    return pd.DataFrame({"dataset_id": list(groups), "endpoints": [json.dumps(v) for v in groups.values()]})


TITLES = {"a0": "Special Areas", "b1": "Ramsar sites", "c2": "Old sites", "h3": "Heritage", "d4": "Parks", "d6": "Parks", "w1": "Sites"}


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    t0 = {"A": [arc("a0", 0, "uk-x:0")], "B": [arc("b1", 1)], "C": [arc("c2", 2)], "H": [arc("h3", 3)], "D": [arc("d4", 4)],
          "W": [wfs("w1", "ns:sites")],
          "T": [{"uid": "t0", "protocol": "arcgis-mapserver", "url": TILED, "service_url": TILED, "layer_name": "0"}]}
    reg, *_ = I.build(I.empty_register(), I.endpoint_rows(pub(t0), TITLES), I.endpoint_rows(pub(t0), TITLES), None, "2026-12-16")
    # next publish: C retired by the sweep; H's layer gone from the service, with one same-title layer (5) there;
    # D's layer 4 replaced by layer 6 in the same dataset (a recrawl after the publisher renumbered)
    t1 = {"A": [arc("a0", 0, "uk-x:0")], "B": [arc("b1", 1)], "H": [arc("h3", 3)], "D": [arc("d6", 6)], "W": [wfs("w1", "ns:sites")]}
    pre = {**t1, "C": [arc("c2", 2)], "T": t0["T"]}
    state = pd.DataFrame([
        {"uid": "c2", "service_url": ARC, "status": "fail", "retired": True, "retired_at": "2026-12-17", "detail": "HTTP 500",
         "last_ok": "2026-11-30", "first_fail": "2026-12-01", "last_checked": "2026-12-17"},
        {"uid": "h3", "service_url": ARC, "status": "missing", "retired": False, "first_fail": "2026-12-17", "last_ok": "2026-12-16",
         "detail": "layer no longer listed in the service", "moved_hint_url": f"{ARC}/5", "moved_hint_since": "2026-12-17",
         "last_checked": "2026-12-17"},
        {"uid": "t0", "service_url": TILED, "status": "fail", "retired": True, "retired_at": "2026-12-02",
         "detail": "{'code': 404, 'message': 'Service not found'}", "first_fail": "2026-11-18", "last_checked": "2026-12-16"},
        {"uid": "w1", "service_url": WFS, "status": "ok", "retired": False, "last_ok": "2026-12-15", "last_checked": "2026-12-15"},
    ])
    reg, fields, *_ = I.build(reg, I.endpoint_rows(pub(t1), TITLES), I.endpoint_rows(pub(pre), TITLES), state, "2026-12-17")
    svc, ep = api_data.identity_rows(reg, state)
    lines, hashes, _ = api_data.identity_sql(svc, ep, None, "2026-12-17")
    path = tmp_path_factory.mktemp("d1") / "atlas.sqlite"
    con = sqlite3.connect(path)
    con.executescript(api_data.SCHEMA_TEMPLATE.replace("{s}", "t") + api_data.SWAP)
    meta = {"A": ("Special Areas of Conservation", "Natural England", "OGL v3", 1), "B": ("Ramsar", "Natural England", "OGL v3", 1),
            "H": ("Heritage", "Council", "unknown", 0), "D": ("Parks", "Council", "unknown", 0), "W": ("Sites NL", "PDOK", "CC0", 1)}
    f = fields.set_index("dataset_id")
    for d, (t, p, lic, op) in meta.items():
        con.execute("INSERT INTO datasets (id, title, publisher, licence, open_licence, dkey, first_seen, fs_basis) VALUES (?,?,?,?,?,?,?,?)",
                    (d, t, p, lic, op, f.at[d, "dataset_key"], f.at[d, "first_seen"], f.at[d, "first_seen_basis"]))
    con.executescript("\n".join(lines))
    con.commit()
    # incremental: nothing changed, nothing to write
    lines2, _, note = api_data.identity_sql(svc, ep, hashes, "2026-12-18")
    assert list(lines2) == [] and "0 services and 0 endpoints" in note
    return str(path)


def look(db, *calls):
    r = subprocess.run(["node", str(HERE / "lookup_driver.mjs"), "lookup"], input=json.dumps({"db": db, "calls": list(calls)}),
                       capture_output=True, text=True, check=True)
    return [x.get("value") or x for x in json.loads(r.stdout)]


def test_current_curated_layer(db):
    (v,) = look(db, {"url": f"{ARC}/0"})
    assert v["status"] == "current" and len(v["matches"]) == 1
    m = v["matches"][0]
    assert (m["dataset_id"], m["dataset_key"], m["curated"], m["licence"], m["health"], m["layer"]) == ("A", "A", True, "OGL v3", "ok", "0")
    assert m["first_seen"] == "2026-12-16" and m["first_seen_basis"] == "publish"


def test_written_other_ways(db):
    got = look(db, {"url": ARC.replace("https", "http").replace("Sites", "SITES") + "/1/query?where=1%3D1&f=json"},
               {"url": ARC, "layer": 1}, {"url": f"{ARC}/0", "layer": "1"},
               {"url": WFS + "?service=WFS&request=GetFeature&typeNames=sites"}, {"url": WFS + "?typeName=NS:SITES"})
    assert [g["status"] for g in got] == ["current"] * 5
    assert [g["matches"][0]["dataset_id"] for g in got] == ["B", "B", "B", "W", "W"]
    assert got[3]["matches"][0]["last_checked"] == "2026-12-15"


def test_service_only(db):
    (v,) = look(db, {"url": ARC + "?f=pjson"})
    assert v["status"] == "service_only" and v["total"] == 3
    assert [m["dataset_id"] for m in v["matches"]] == ["A", "B", "D"] and v["service"] == ARC


def test_gone_with_date_and_reason(db):
    (v,) = look(db, {"url": f"{ARC}/2"})
    assert v["status"] == "gone"
    assert v["gone"] == {"since": "2026-12-17", "reason": I.REASON_RETIRED, "last_ok": "2026-11-30", "dataset_id": "C", "dataset_key": "C"}


def test_moved_same_dataset_new_layer(db):
    (v,) = look(db, {"url": f"{ARC}/4"})
    assert v["status"] == "moved" and v["moved"]["basis"] == I.BASIS_NEW_LAYER and v["moved"]["to"] == {"url": ARC, "layer": "6"}
    assert [m["dataset_id"] for m in v["matches"]] == ["D"]


def test_moved_from_the_sweep_to_a_layer_not_indexed(db):
    (v,) = look(db, {"url": f"{ARC}/3"})
    assert v["status"] == "moved" and v["moved"] == {"to": {"url": f"{ARC}/5".rsplit("/", 1)[0] + "/5", "layer": "5"},
                                                     "basis": I.BASIS_TITLE, "since": "2026-12-17"}
    assert v["matches"] == [] and "isn't in the atlas's index" in v["note"]


def test_moved_by_the_callers_title(db):
    (v,) = look(db, {"url": f"{ARC}/9", "title": "  ramsar   SITES "})
    assert v["status"] == "moved" and v["moved"]["to"]["layer"] == "1" and v["moved"]["since"] is None


def test_not_in_atlas(db):
    (v,) = look(db, {"url": "https://made-up.example.com/arcgis/rest/services/Nothing/FeatureServer/0"})
    assert v["status"] == "not_in_atlas" and "doesn't mean it doesn't exist" in v["note"]


def test_a_layer_not_on_record_gets_the_service(db):
    got = look(db, {"url": f"{ARC}/9"}, {"url": f"{ARC}/9", "title": "Not a title here"})
    assert [g["status"] for g in got] == ["service_only"] * 2
    assert got[0]["total"] == 3 and "no record of layer 9" in got[0]["note"]


def test_a_service_whose_layers_have_all_left(db):
    (v,) = look(db, {"url": TILED.rsplit("/", 1)[0] + "/MapServer/7"})
    assert v["status"] == "service_only" and v["total"] == 0 and "none of its layers" in v["note"]


def test_bad_input(db):
    got = look(db, {"url": ""}, {})
    assert all("error" in g for g in got)


def test_a_lookup_is_a_few_key_reads(db):
    r = subprocess.run(["node", str(HERE / "lookup_driver.mjs"), "lookup"], input=json.dumps({"db": db, "calls": [{"url": f"{ARC}/0"}]}),
                       capture_output=True, text=True, check=True)
    assert json.loads(r.stdout)[0]["queries"] == 3  # svc, ep (skey, layer), datasets for the match
    con = sqlite3.connect(db)
    plan = " ".join(str(x) for x in con.execute("EXPLAIN QUERY PLAN SELECT * FROM ep WHERE skey = ? AND layer = ?", ("x", "0")))
    assert "PRIMARY KEY" in plan or "USING PRIMARY KEY" in plan or "INDEX" in plan


def test_a_service_indexed_as_itself_answers_for_itself(db):
    (v,) = look(db, {"url": TILED + "?f=json"})
    assert v["status"] == "gone" and v["gone"]["since"] == "2026-12-02" and v["gone"]["reason"] == I.REASON_RETIRED


def test_standing_on_a_match(db, tmp_path):
    """null where the table has no standing columns (the other tests' database), and the object where it has (23 Dec 2026)."""
    from atlas import standing

    (v,) = look(db, {"url": f"{ARC}/0"})
    assert v["matches"][0]["standing"] is None
    new = tmp_path / "standing.sqlite"
    shutil.copy(db, new)
    con = sqlite3.connect(new)
    for c, t in standing.COLUMNS.items():
        con.execute(f"ALTER TABLE datasets ADD COLUMN {c} {t}")
    con.execute("UPDATE datasets SET authority = 'national-authority', auth_for = ',protected-area,', trust = 'curated', lclass = 'open', health = 'flaky', views = 7 WHERE id = 'A'")
    con.execute("UPDATE datasets SET authority = 'local', auth_for = '', trust = 'none', lclass = 'unknown', health = 'failing', failing_since = '2026-12-10' WHERE id = 'D'")
    con.commit(); con.close()
    a, d, moved = look(str(new), {"url": f"{ARC}/0"}, {"url": f"{ARC}/6"}, {"url": f"{ARC}/4"})
    assert a["matches"][0]["standing"] == {"authority": "national-authority", "authority_for": ["protected-area"], "trust": "curated", "trusted": True,
                                           "licence_class": "open", "health": "flaky", "views": 7}
    assert a["matches"][0]["health"] == "ok"  # the layer's own, at its last check: not the dataset's
    assert d["matches"][0]["standing"]["trusted"] is False and d["matches"][0]["standing"]["failing_since"] == "2026-12-10"
    assert moved["matches"][0]["standing"] == d["matches"][0]["standing"]
    strip = lambda m: {k: x for k, x in m.items() if k != "standing"}
    assert strip(a["matches"][0]) == strip(v["matches"][0])
