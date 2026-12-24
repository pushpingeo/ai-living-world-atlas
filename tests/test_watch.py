"""atlas/watch.py: checks that fail the nightly sweep on a wrong-looking result.

The history rows are the real history.csv lines from 26-28 Nov 2026, so the rules are tested on what the sweep
actually writes. Run: python -m pytest tests
"""
import json
from datetime import date

import pandas as pd

from atlas import watch

COLS = ("date,services_due,services_checked,endpoints_checked_today,endpoints_total,endpoints_ever_checked,"
        "resolving_rate,retired_total,retired_today,revived_today,text_changes_today,requests,minutes,second_look,"
        "second_look_ok,trigger,started,retire_due,retire_held,curated_due").split(",")
REAL = [
    "2026-11-26,45000,45000,134838,577960,577916,0.987,0,0,0,78,105342,173.7,679.0,110.0,schedule,2026-11-26T03:43Z,,,",
    "2026-11-27,45000,45000,126650,577982,577963,0.98,0,0,0,88,103278,178.3,865.0,70.0,schedule,2026-11-27T03:44Z,,,",
    "2026-11-28,19651,19651,58562,577982,577966,0.9788,0,0,0,20,46784,161.2,705.0,23.0,schedule,2026-11-28T03:26Z,,,",
    "2026-11-28,0,0,0,577982,577966,0.9788,0,0,0,0,0,0.2,0.0,0.0,push,2026-11-28T17:23Z,0.0,0.0,0.0",
]


def hist(*extra: dict) -> pd.DataFrame:
    h = pd.DataFrame([dict(zip(COLS, r.split(","))) for r in REAL])
    for c in COLS[1:15] + COLS[17:]:
        h[c] = pd.to_numeric(h[c], errors="coerce")
    base = h.iloc[2].to_dict()
    rows = [{**base, "trigger": "schedule", **e} for e in extra]
    return pd.concat([h, pd.DataFrame(rows)], ignore_index=True)


def test_real_history_passes():
    # 28 Nov as it was: no gap, 97.9% over the floor, no drop since 27 Nov big enough (98.0 -> 97.9)
    fails, notes = watch.sweep_rules(hist(), date(2026, 11, 28))
    assert fails == []


def test_missed_night_fails():
    # 28-29 Nov's outage, had it lasted a day longer: the next run is on 30 Nov and nothing ran on 29 Nov
    fails, _ = watch.sweep_rules(hist({"date": "2026-11-30"}), date(2026, 11, 30))
    assert any("No sweep ran on 2026-11-29" in f for f in fails)


def test_late_run_same_day_is_fine():
    fails, _ = watch.sweep_rules(hist({"date": "2026-11-29", "started": "2026-11-29T08:20Z"}), date(2026, 11, 29))
    assert fails == []


def test_resolving_floor_and_drop():
    fails, _ = watch.sweep_rules(hist({"date": "2026-11-29", "resolving_rate": 0.965}), date(2026, 11, 29))
    assert not any("floor" in f for f in fails)  # 96.5% is over the 95% floor (15 Dec)...
    assert any("fell from 97.9% to 96.5%" in f for f in fails)  # ...but a 1.4-point drop in a night still fails
    fails, _ = watch.sweep_rules(hist({"date": "2026-11-29", "resolving_rate": 0.945}), date(2026, 11, 29))
    assert any("under the 95% floor" in f for f in fails)
    # a drop measured against the last run that checked something, not the push run with nothing due
    fails, _ = watch.sweep_rules(hist({"date": "2026-11-29", "resolving_rate": 0.9775}), date(2026, 11, 29))
    assert fails == []


def test_curated_fails_on_a_new_one_only():
    h = hist({"date": "2026-11-29", "curated_not_ok": 2})
    fails, _ = watch.sweep_rules(h, date(2026, 11, 29))
    assert any("Curated endpoints not answering: 2 (was not counted)" in f for f in fails)
    h = hist({"date": "2026-11-29", "curated_not_ok": 2}, {"date": "2026-11-30", "curated_not_ok": 2})
    fails, notes = watch.sweep_rules(h, date(2026, 11, 30))
    assert fails == [] and any("no change" in n for n in notes)
    h = hist({"date": "2026-11-29", "curated_not_ok": 2}, {"date": "2026-11-30", "curated_not_ok": 3})
    fails, _ = watch.sweep_rules(h, date(2026, 11, 30))
    assert any("3 (was 2)" in f for f in fails)


def test_curated_due_counts_against_the_last_known_value():
    # the push run on 28 Nov wrote curated_due 0.0; a curated record coming due after it is new
    fails, _ = watch.sweep_rules(hist({"date": "2026-11-29", "curated_due": 1}), date(2026, 11, 29))
    assert any("failing long enough to retire: 1 (was 0)" in f for f in fails)


def test_notes_for_time_limit_and_big_nights():
    _, notes = watch.sweep_rules(hist({"date": "2026-11-29", "services_due": 45000, "services_checked": 40000,
                                       "retired_today": 1500}), date(2026, 11, 29))
    assert any("5,000 of 45,000" in n for n in notes) and any("1,500 endpoints retired" in n for n in notes)


def test_files_refresh(tmp_path):
    seeds = tmp_path / "files.yaml"
    seeds.write_text("sources:\n"
                     "- id: ea-a\n  endpoints:\n  - info: {data_date: '2026-11-24'}\n"
                     "- id: ea-b\n  endpoints:\n  - info: {data_date: '2026-12-03'}\n")
    env = tmp_path / "m.env"
    env.write_text("# comment\nSPECS=vocab/files/ea-a.yaml vocab/files/ea-b.yaml vocab/files/ea-c.yaml\n")
    out = watch.files_rules(seeds, env, date(2027, 1, 5))
    assert len(out) == 2 and "ea-a" in out[0] and "ea-c: no data_date" in out[1]
    assert watch.files_rules(seeds, env, date(2026, 12, 4))[0].startswith("Hosted file ea-c")


def test_main_writes_alerts_and_report(tmp_path):
    h = hist({"date": "2026-11-30"})
    h.to_csv(tmp_path / "history.csv", index=False)
    (tmp_path / "REPORT.md").write_text("# Liveness sweep 2026-11-30\n\n- Services checked today: 1\n")
    (tmp_path / "osm.json").write_text(json.dumps({"fail": ["uk: manifest older than 100 days"], "note": []}))
    watch.main(["--history", str(tmp_path / "history.csv"), "--osm-health", str(tmp_path / "osm.json"),
                "--files-seeds", str(tmp_path / "none.yaml"), "--out", str(tmp_path), "--today", "2026-11-30"])
    rep = (tmp_path / "REPORT.md").read_text().splitlines()
    assert rep[0] == "# Liveness sweep 2026-11-30" and rep[2] == "## Checks"
    alerts = (tmp_path / "ALERTS").read_text()
    assert "No sweep ran on 2026-11-29" in alerts and "OSM copy: uk: manifest older" in alerts


def test_main_quiet_when_all_well(tmp_path):
    hist({"date": "2026-11-29"}).to_csv(tmp_path / "history.csv", index=False)
    watch.main(["--history", str(tmp_path / "history.csv"), "--files-seeds", str(tmp_path / "x"),
                "--out", str(tmp_path), "--today", "2026-11-29"])
    assert not (tmp_path / "ALERTS").exists()


def test_retag_failure_fails_the_run(tmp_path):
    hist({"date": "2026-11-29"}).to_csv(tmp_path / "history.csv", index=False)
    (tmp_path / "RETAG_FAILED").write_text("re-tagging 78 changed datasets failed\n")
    watch.main(["--history", str(tmp_path / "history.csv"), "--files-seeds", str(tmp_path / "x"),
                "--out", str(tmp_path), "--today", "2026-11-29"])
    assert "Re-tagging: re-tagging 78 changed datasets failed" in (tmp_path / "ALERTS").read_text()


def test_curated_refresh_age(tmp_path):
    h = tmp_path / "history.csv"
    assert watch.refresh_rules(h, date(2026, 12, 1)) == ([], ["Curated refresh: no run on results/curated-refresh yet"])
    h.write_text("date,endpoints,read,failed,not_read,alerts\n2026-11-29,460,350,10,100,0\n")
    assert watch.refresh_rules(h, date(2027, 2, 20)) == ([], [])
    fails, _ = watch.refresh_rules(h, date(2027, 3, 15))
    assert fails and "over 100 days" in fails[0]


def test_floor_reads_the_rate_without_wholly_down_hosts():
    # 18 Dec as it was: 95.0% overall (under the old 95% floor) but 98.7% without the 91 hosts that are wholly down
    h = hist({"date": "2026-12-17", "resolving_rate": 0.9512, "resolving_rate_up": 0.9878, "hosts_down": 90,
              "hosts_down_endpoints": 22087},
             {"date": "2026-12-18", "resolving_rate": 0.9499, "resolving_rate_up": 0.9868, "hosts_down": 91,
              "hosts_down_endpoints": 21872})
    fails, notes = watch.sweep_rules(h, date(2026, 12, 18))
    assert not any("Resolving" in f for f in fails)
    assert any("Hosts wholly down: 91 holding 21,872 endpoints (-215 since 2026-12-17); overall resolving 95.0%" in n
               for n in notes)


def test_floor_and_drop_on_the_rate_without_down_hosts():
    base = {"date": "2026-12-17", "resolving_rate_up": 0.9878}
    fails, _ = watch.sweep_rules(hist(base, {"date": "2026-12-18", "resolving_rate_up": 0.969}), date(2026, 12, 18))
    assert any("without wholly-down hosts 96.9%, under the 97% floor" in f for f in fails)
    # 10 Dec's 0.64-point fall as outages began: under the one-point drop rule
    fails, _ = watch.sweep_rules(hist({"date": "2026-12-09", "resolving_rate_up": 0.9880},
                                      {"date": "2026-12-10", "resolving_rate_up": 0.9816}), date(2026, 12, 10))
    assert fails == []
    fails, _ = watch.sweep_rules(hist(base, {"date": "2026-12-18", "resolving_rate_up": 0.9770}), date(2026, 12, 18))
    assert any("fell from 98.8% to 97.7%" in f for f in fails)


def test_notes_for_services_not_asked_and_retirements_waiting():
    import pandas as pd
    from datetime import date
    from atlas.watch import sweep_rules
    h = pd.DataFrame([dict(date="2026-12-24", services_due=10, services_checked=10, resolving_rate=0.95, resolving_rate_up=0.985),
                      dict(date="2026-12-25", services_due=10, services_checked=10, resolving_rate=0.95, resolving_rate_up=0.985,
                           services_not_asked=724, retire_waiting=60)])
    fails, notes = sweep_rules(h, date(2026, 12, 25))
    assert not fails
    assert any(n.startswith("724 services weren't asked") for n in notes) and any(n.startswith("60 endpoints met the retirement rule") for n in notes)
