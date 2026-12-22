"""atlas/health.py: the sweep's kept checks and each dataset's health from them (standing step 4, 22 Dec 2026)."""
import json

import pandas as pd

from atlas import health as H

TODAY = "2026-12-22"


def ds(*eps):
    return pd.DataFrame({"endpoints": [json.dumps([{"uid": u, "protocol": p} for u, p in e]) for e in eps]})


def st(*rows):
    return pd.DataFrame(rows, columns=["uid", "status", "first_fail", "data_check", "recent"])


def one(eps, *rows):
    return H.assess(ds(eps), st(*rows), TODAY).iloc[0]


def test_kept_checks_stay_in_the_window_and_one_a_day():
    r = H.add_check("261122+ 261123+ 261220-", TODAY, "ok")
    assert r == "261123+ 261220- 261222+"  # 30 days ending today: the 22nd of November is out
    assert H.add_check(r, TODAY, "fail") == "261123+ 261220- 261222-"  # a second check on a day replaces the first
    assert H.add_check(None, TODAY, "host-down") == "261222-"
    assert H.add_check("261220+", TODAY, "robots") == "261220+"  # says nothing either way
    assert H.add_check("261215+", "2027-01-02", "ok") == "261215+ 270102+"  # across a year


def test_failing_needs_every_data_endpoint_and_dates_from_the_last_to_go():
    a, b = ("a", "fail", "2026-12-01", None, "261201- 261222-"), ("b", "missing", "2026-12-10", None, "261203+ 261210-")
    r = one([("a", "wms"), ("b", "wfs"), ("p", "landing")], a, b, ("p", "ok", None, None, "261222+"))
    assert r.health == "failing" and r.failing_since == "2026-12-10"  # the landing page answering doesn't count
    assert r.health_checks == 4 and r.health_ok_share == 0.25
    r = one([("a", "wms"), ("b", "wfs")], a, ("b", "ok", None, None, "261222+"))
    assert r.health == "ok" and r.failing_since is None and r.health_ok_share == 0.5  # one miss, on the 1st


def test_flaky_empty_unknown():
    assert one([("a", "wms")], ("a", "ok", None, "ok", "261201- 261208- 261222+")).health == "flaky"
    assert one([("a", "wms")], ("a", "ok", None, "ok", "261208- 261222+")).health == "ok"
    nightly = "261201- 261202- " + " ".join(f"2612{d:02}+" for d in range(3, 23))  # two missed of 22: a curated record
    assert one([("a", "wms")], ("a", "ok", None, "ok", nightly)).health == "ok"
    r = one([("a", "wfs")], ("a", "ok", None, "empty", "261222+"))
    assert r.health == "empty" and r.empty_data
    assert not one([("a", "wfs"), ("b", "wms")], ("a", "ok", None, "empty", ""), ("b", "ok", None, "ok", "")).empty_data
    assert one([("a", "wfs")], ("a", "robots", None, None, "")).health == "unknown"
    r = one([("zz", "wfs")])
    assert r.health == "unknown" and r.health_checks == 0 and pd.isna(r.health_ok_share)


def test_a_state_from_before_the_column_still_gives_a_label():
    s = st(("a", "fail", "2026-12-01", None, "")).drop(columns="recent")
    r = H.assess(ds([("a", "wms")]), s, TODAY).iloc[0]
    assert r.health == "failing" and r.failing_since == "2026-12-01" and r.health_checks == 0


def test_backfill_reads_each_check_once(tmp_path):
    for day, rows in {"2026-12-20": [("a", "ok", "2026-12-14"), ("b", "fail", "2026-12-20")],
                      "2026-12-21": [("a", "ok", "2026-12-21"), ("b", "fail", "2026-12-20")],
                      "2026-11-01": [("a", "fail", "2026-11-01"), ("b", None, None)]}.items():
        pd.DataFrame(rows, columns=["uid", "status", "last_checked"]).to_parquet(tmp_path / f"liveness-state-{day}-x.parquet")
    state = pd.DataFrame({"uid": ["a", "b", "c"], "last_checked": ["2026-12-21", "2026-12-20", None]})
    assert list(H.backfill(state, list(tmp_path.glob("*.parquet"))).recent) == ["261214+ 261221+", "261220-", ""]
