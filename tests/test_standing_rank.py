"""rank: "standing" (step 5): the Worker's own find_datasets on a small database, the subjects file, and the flag that keeps
the new columns out of the D1 load until step 6."""
import json
import re
import sqlite3
import subprocess
from pathlib import Path

import pandas as pd
import pytest
import yaml

from atlas import api_data, standing

ROOT = Path(__file__).resolve().parent.parent
BASE = ["id", "title", "publisher", "ptype", "score", "xmin", "ymin", "xmax", "ymax", "concepts", "home"]
YORK = {"lon": -1.08, "lat": 53.96, "radius_km": 5, "concept": "flood-risk"}
LOCAL, NATION = (-1.2, 53.88, -0.95, 54.03), (-6.0, 50.0, 1.8, 55.8)


def ds(i, title, pub, ptype, box, concepts=("flood-risk",), **st):
    return {"id": i, "title": title, "publisher": pub, "ptype": ptype, "score": 90, "box": box, "concepts": concepts,
            "home": "GB", **{"authority": "local", "auth_for": "", "trust": "auto", "edition": None, "lclass": "open", "health": "ok",
                             "failing_since": None, "views": None, "views_pct": None, **st}}


ROWS = [
    ds("city", "SFRA Flood Zones", "City of York Council", "local-gov", LOCAL),
    ds("ea", "Flood Map for Planning", "Environment Agency", "public-body", NATION, authority="national-authority", auth_for=",flood-risk,"),
    ds("ea-copy", "Flood Zones (copy)", "Environment Agency", "curated-collection", NATION, authority="national-authority", auth_for=",flood-risk,", trust="copy"),
    ds("ea-down", "Flood Map, old server", "Environment Agency", "public-body", NATION, authority="national-authority", auth_for=",flood-risk,", health="failing"),
    ds("ea-old", "Flood Map 2014", "Environment Agency", "public-body", NATION, authority="national-authority", auth_for=",flood-risk,", edition="superseded"),
    ds("ons", "Flooded output areas", "Office for National Statistics", "public-body", NATION, authority="national-authority"),
]


def make_db(path, with_standing):
    schema = api_data.SCHEMA_TEMPLATE.replace("{s}", "t")
    if with_standing:
        schema = schema.replace("fs_basis TEXT\n", "fs_basis TEXT,\n" + ", ".join(f"{c} {t}" for c, t in standing.COLUMNS.items()) + "\n")
    c = sqlite3.connect(path)
    c.executescript(schema + api_data.SWAP)
    for r in ROWS:
        b = r["box"]
        vals = {**{k: r[k] for k in ("id", "title", "publisher", "ptype", "score", "home")}, "xmin": b[0], "ymin": b[1], "xmax": b[2], "ymax": b[3],
                "area": (b[2] - b[0]) * (b[3] - b[1]), "pass": 1, "xsus": 0, "concepts": api_data.wrap(r["concepts"])}
        if with_standing:
            vals.update({k: r[k] for k in standing.COLUMNS})
        c.execute(f"INSERT INTO datasets ({','.join(vals)}) VALUES ({','.join('?' * len(vals))})", list(vals.values()))
        c.executemany("INSERT INTO ds_cell VALUES (?,?,?,?,?,?)", [(k, r["id"], *b) for k in api_data.cell_keys(*b, r["home"], r["concepts"])])
        c.execute("INSERT INTO ds_fts (rowid,id,title,publisher,body) VALUES (?,?,?,?,?)", (api_data.fts_rowid(r["id"]), r["id"], r["title"], r["publisher"], "flood risk"))
    if with_standing:
        c.execute("INSERT INTO meta VALUES ('standing','2026-12-23')")
    c.commit(); c.close()
    return str(path)


def ask(db, **calls):
    r = subprocess.run(["node", str(ROOT / "tests/find_driver.mjs")], input=json.dumps({"db": db, "calls": calls}), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module")
def answers(tmp_path_factory):
    d = tmp_path_factory.mktemp("d1")
    calls = dict(plain=YORK, fit={**YORK, "rank": "fit"}, standing={**YORK, "rank": "standing"}, bad={**YORK, "rank": "best"},
                 text={**YORK, "text": "flood", "rank": "standing"}, no_concept={k: v for k, v in YORK.items() if k != "concept"} | {"rank": "standing"})
    return ask(make_db(d / "old.sqlite", False), **calls), ask(make_db(d / "new.sqlite", True), **calls)


ids = lambda a: [r["id"] for r in a["results"]]


def test_the_default_order_is_untouched_by_the_new_columns(answers):
    old, new = answers
    assert old["plain"] == new["plain"]
    assert ids(new["plain"])[0] == "city"
    assert "rank_applied" not in new["plain"] and "standing" not in new["plain"]["results"][0]
    assert {**new["fit"]}.pop("rank_applied") == "fit" and ids(new["fit"]) == ids(new["plain"])


def test_before_the_load_it_answers_in_the_usual_order_and_says_so(answers):
    a = answers[0]["standing"]
    assert "error" not in a and ids(a) == ids(answers[0]["plain"])
    assert a["rank_applied"] == "fit" and "isn't loaded" in a["rank_note"]


def test_standing_order(answers):
    a = answers[1]["standing"]
    got = ids(a)
    assert a["rank_applied"] == "standing" and "rank_note" not in a
    assert got[0] == "ea"
    assert got.index("ea") < got.index("ea-copy")            # its own service before a copy
    assert got.index("ea") < got.index("ons")                # an authority, but not for this
    assert {got.index("ea-down"), got.index("ea-old")} == {4, 5}  # down and superseded sink, but stay in the list
    assert sorted(got) == sorted(ids(answers[1]["plain"])) and a["matches"] == answers[1]["plain"]["matches"]
    assert a["results"][0]["standing"]["authority_for_it"] is True
    assert a["results"][got.index("ea-old")]["standing"]["edition"] == "superseded"


def test_text_and_searches_without_a_concept_rank_too(answers):
    for k in ("text", "no_concept"):
        assert answers[1][k]["rank_applied"] == "standing" and answers[1][k]["results"], k


def test_an_unknown_rank_is_an_error(answers):
    assert "rank must be" in answers[1]["bad"]["error"]


def test_every_top_level_body_has_subjects_and_every_concept_exists():
    subj = standing.subjects()
    bodies = yaml.safe_load((ROOT / "vocab/national_bodies.yaml").read_text())
    top = {b["id"] for g, items in bodies.items() if g != "platforms" for b in items if b["level"] in standing.TOP}
    assert set(subj["bodies"]) == top
    known = set(re.findall(r"^\s*(?:- id: |- \{id: )?([a-z][a-z0-9-]+):?\s*", (ROOT / "vocab/concepts.yaml").read_text(), re.M)) | \
        set(re.findall(r"id: ([a-z][a-z0-9-]+)", (ROOT / "vocab/concepts.yaml").read_text()))
    used = set().union(*subj["bodies"].values(), subj["uncredited"], *subj["states"].values(), *subj["local"].values())
    assert not used - known


def test_auth_for():
    s = standing.subjects()
    f = lambda *a: standing.auth_for(*a, s)
    assert f("national-authority", "us-census", "US", ["admin-boundary", "road"]) == ["admin-boundary"]
    assert f("national-authority", "us-epa", "US", ["admin-boundary"]) == []
    assert f("national-authority", None, "GB", ["flood-risk", "road"]) == ["flood-risk"]  # Defra's uncredited layers
    assert f("regional", None, "AU", ["heritage-site"]) == ["heritage-site"]
    assert f("regional", None, "US", ["heritage-site"]) == [] and f("local", None, "AU", ["heritage-site"]) == []
    assert f("local", None, "GB", ["parking", "flood-risk", "contaminated-land"]) == ["parking", "contaminated-land"]
    assert f("local", None, "DE", ["parking", "contaminated-land"]) == ["parking"]  # everywhere, and Great Britain only


def test_views_are_compared_within_a_country_and_missing_is_not_low():
    p = standing.views_pct(pd.Series(["NL", "NL", "US", "US"]), pd.Series([10.0, 20.0, 1e6, None]))
    assert p[1] == 1.0 and p[0] == 0.5 and p[2] == 1.0 and p[3] != p[3]


def test_the_deploy_loads_standing():
    """Dropping --standing would reload D1 without the columns (step 6, 23 Dec 2026)."""
    assert "atlas.api_data --standing --views" in (ROOT / ".github/workflows/deploy-mcp.yml").read_text()
