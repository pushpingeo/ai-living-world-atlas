"""trusted_only and exclude_licence_class on find_datasets, and the standing fields on get_dataset (standing step 6,
23 Dec 2026): the Worker's own code on the small database of test_standing_rank.py. lookup_layer's are in test_lookup.py."""
import json
import re
import sqlite3
import subprocess
from pathlib import Path

import pandas as pd
import pytest
from test_standing_rank import YORK, ask, ids, make_db

from atlas import licences, trust

ROOT = Path(__file__).resolve().parent.parent
WORKER = (ROOT / "worker/src/index.js").read_text()
CITY = {k: v for k, v in YORK.items() if k != "concept"}


@pytest.fixture(scope="module")
def dbs(tmp_path_factory):
    d = tmp_path_factory.mktemp("d1")
    old, new = make_db(d / "old.sqlite", False), make_db(d / "new.sqlite", True)
    c = sqlite3.connect(new)
    for i, tr, lc in (("city", "none", "unknown"), ("ea-old", "registry", "restricted"), ("ons", "curated", None), ("ea-down", "auto", "stated")):
        c.execute("UPDATE datasets SET trust = ?, lclass = ? WHERE id = ?", (tr, lc, i))
    c.execute("UPDATE datasets SET views = 0 WHERE id = 'ea'"); c.execute("UPDATE datasets SET failing_since = '2026-12-01' WHERE id = 'ea-down'")
    c.commit(); c.close()
    return old, new


def test_trusted_only(dbs):
    a = ask(dbs[1], all=YORK, off={**YORK, "trusted_only": False}, on={**YORK, "trusted_only": True}, text={**YORK, "text": "flood", "trusted_only": True},
            big={"bbox": [-8, 49, 2, 60], "trusted_only": True}, area={**CITY, "trusted_only": True}, ranked={**YORK, "trusted_only": True, "rank": "standing"},
            wide={**YORK, "include_other_countries": True, "trusted_only": True}, bad={**YORK, "trusted_only": "yes"})
    assert a["off"] == a["all"] and "filters_applied" not in a["all"]
    want = {"ea", "ea-down", "ea-old", "ons"}
    for k in ("on", "text", "big", "area", "ranked", "wide"):     # every way find_datasets reads the table
        assert set(ids(a[k])) == want and a[k]["matches"] == 4, k
        assert a[k]["filters_applied"] == {"trusted_only": True}, k
    assert ids(a["on"]) == [i for i in ids(a["all"]) if i in want]   # the usual order, with the others gone
    assert a["ranked"]["rank_applied"] == "standing" and "rank_applied" not in a["on"]
    assert "true or false" in a["bad"]["error"]


def test_exclude_licence_class(dbs):
    f = lambda x, **k: {**YORK, "exclude_licence_class": x, **k}
    a = ask(dbs[1], all=YORK, none=f([]), one=f("restricted"), two=f(["restricted", "stated"]), unknown=f(["unknown"]), both=f(["restricted"], trusted_only=True),
            bad=f(["restricted", "x' OR 1=1 --"]))
    assert a["none"] == a["all"]
    gone = lambda k: set(ids(a["all"])) - set(ids(a[k]))
    assert gone("one") == {"ea-old"} and gone("two") == {"ea-old", "ea-down"}
    assert gone("unknown") == {"city", "ons"}                      # no class counts as unknown
    assert gone("both") == {"ea-old", "city", "ea-copy"}
    assert a["both"]["filters_applied"] == {"trusted_only": True, "exclude_licence_class": ["restricted"]}
    assert "isn't one of" in a["bad"]["error"]


def test_without_the_columns_a_filter_is_an_error_never_an_unfiltered_answer(dbs):
    a = ask(dbs[0], t={**YORK, "trusted_only": True}, l={**YORK, "exclude_licence_class": ["unknown"]}, off={**YORK, "trusted_only": False})
    assert "aren't loaded" in a["t"]["error"] and "aren't loaded" in a["l"]["error"]
    assert a["off"]["results"]


def get(db, details, **calls):
    r = subprocess.run(["node", str(ROOT / "tests/find_driver.mjs")], input=json.dumps({"db": db, "details": details, "calls": calls}), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_get_dataset_standing(dbs):
    det = {"ea": {"endpoints": [], "standing": {"best_in_class": "Environment Agency", "health_ok_share": 1.0}}, "ea-old": {"endpoints": []}, "ea-down": {"endpoints": []},
           "ons": {"endpoints": []}}
    a = get(dbs[1], det, **{k: {"id": k} for k in det})
    assert a["ea"]["standing"] == {"authority": "national-authority", "authority_for": ["flood-risk"], "trust": "auto", "trusted": True, "licence_class": "open",
                                   "health": "ok", "views": 0, "best_in_class": "Environment Agency"}
    assert a["ea-old"]["standing"]["edition"] == "superseded" and a["ea-old"]["standing"]["views"] is None
    assert a["ea-down"]["standing"]["failing_since"] == "2026-12-01"
    assert a["ons"]["standing"]["authority_for"] == [] and a["ons"]["standing"]["licence_class"] == "unknown"
    old = get(dbs[0], det, ea={"id": "ea"})["ea"]
    assert old["standing"] is None and {k: v for k, v in a["ea"].items() if k != "standing"} == {k: v for k, v in old.items() if k != "standing"}


def test_the_workers_lists_match_the_ones_that_make_the_values():
    lst = lambda name: tuple(json.loads(re.search(rf"const {name} = (\[.*?\]);", WORKER).group(1)))
    assert lst("LICENCE_CLASSES") == licences.CLASSES
    assert lst("TRUSTED") == trust.TRUSTED


def test_a_registry_entry_marked_not_trusted_gives_none():
    url = "https://maps.example.gov/a/MapServer/0"
    d = pd.DataFrame([{"dataset_id": "d", "publisher": "Ministry", "publisher_type": "central-gov", "endpoints": json.dumps([{"protocol": "arcgis-mapserver", "url": url}])}])
    for flag, want in ((True, "registry"), (False, "none")):
        a = trust.assess(d, registry=[{"id": "x", "name": "Ministry", "trusted": flag, "match": {"hosts": ["example.gov"]}}])
        assert (a["trust"][0], bool(a["trusted"][0])) == (want, flag)
