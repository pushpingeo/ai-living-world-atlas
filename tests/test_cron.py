"""cron/src/schedule.js (atlas-cron, 15 Dec 2026): which workflows each hourly firing dispatches, and how it dispatches."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def run(**c):
    out = subprocess.run(["node", str(ROOT / "tests" / "cron_driver.mjs")], input=json.dumps(c), capture_output=True,
                         text=True, check=True)
    return json.loads(out.stdout)


def due(iso):
    return run(call="due", when=iso)


def test_sweep_three_slots_a_day():
    assert [w for w, _ in due("2026-12-16T03:23:00Z")] == ["sweep.yml"]
    assert [w for w, _ in due("2026-12-16T09:23:00Z")] == ["sweep.yml"]
    assert [w for w, _ in due("2026-12-16T15:23:00Z")] == ["sweep.yml"]
    assert due("2026-12-16T21:23:00Z") == []  # GitHub's backup slot


def test_mcp_check_once_a_day():
    assert due("2026-12-18T11:23:00Z") == [["mcp-check.yml", {"scheduled": "cloudflare 11:23"}]]
    hits = [h for h in range(24) if any(w == "mcp-check.yml" for w, _ in due(f"2026-12-18T{h:02d}:23:00Z"))]
    assert hits == [11]


def test_views_once_a_day():
    assert due("2026-12-23T13:23:00Z") == [["views.yml", {"scheduled": "cloudflare 13:23"}]]
    assert [h for h in range(24) if any(w == "views.yml" for w, _ in due(f"2026-12-23T{h:02d}:23:00Z"))] == [13]


def test_monthly_and_quarterly():
    assert due("2027-01-03T04:23:00Z") == [["files.yml", {"scheduled": "monthly"}]]
    assert due("2027-02-15T06:23:00Z") == [["curated-refresh.yml", {}]]
    assert due("2027-01-15T06:23:00Z") == []
    assert due("2026-12-21T10:23:00Z") == []  # Mondays: publisher candidates, retired 23 Dec 2026
    assert due("2026-12-22T10:23:00Z") == []


def test_osm_slots_send_strings_osm_yml_maps():
    osm = (ROOT / ".github/workflows/osm.yml").read_text()
    for day, market in ((1, "uk"), (2, "nl"), (3, "au"), (4, "us")):
        got = due(f"2027-05-0{day}T05:23:00Z")
        assert got == [["osm.yml", {"scheduled": f"41 5 {day} 2,5,8,11 *"}]]
        assert f"'41 5 {day} 2,5,8,11 *') MARKET={market};;" in osm
    assert due("2027-06-01T05:23:00Z") == []


def test_every_dispatched_workflow_accepts_its_inputs():
    import yaml
    for hour in range(24):
        for iso in (f"2027-02-{d:02d}T{hour:02d}:23:00Z" for d in (1, 2, 3, 4, 15)):
            for wf, inputs in due(iso):
                spec = yaml.safe_load((ROOT / ".github/workflows" / wf).read_text())
                on = spec.get("on", spec.get(True))
                assert "workflow_dispatch" in on, wf
                declared = (on["workflow_dispatch"] or {}).get("inputs", {}) or {}
                assert set(inputs) <= set(declared), (wf, inputs)
                assert "schedule" not in on or wf == "sweep.yml", f"{wf} still has a GitHub schedule: it would run twice"


def test_dispatch_posts_to_main_and_retries_a_5xx_only():
    r = run(call="runDue", when="2026-12-16T03:23:00Z", responses=[{"status": 502, "body": "x"}, {"status": 204}])
    assert r["out"][0]["ok"] is True and len(r["sent"]) == 2
    assert r["sent"][0]["url"] == "https://api.github.com/repos/o/r/actions/workflows/sweep.yml/dispatches"
    assert r["sent"][0]["body"] == {"ref": "main", "inputs": {"scheduled": "cloudflare 03:23"}}
    assert r["sent"][0]["auth"] == "Bearer t"
    r = run(call="runDue", when="2026-12-16T03:23:00Z", responses=[{"status": 401, "body": "Bad credentials"}])
    assert r["out"][0]["ok"] is False and len(r["sent"]) == 1 and "401" in r["out"][0]["error"]


def test_discovery_on_saturdays():
    assert due("2027-01-09T17:23:00Z") == [["discover.yml", {"scheduled": "cloudflare Saturday 17:23"}]]
    assert due("2027-01-10T17:23:00Z") == []
