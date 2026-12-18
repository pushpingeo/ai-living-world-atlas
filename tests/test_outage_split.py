"""atlas/sweep.py hosts_wholly_down / outage_split: the resolving rate without hosts that are mostly failing (18 Dec)."""
import pandas as pd

from atlas.sweep import outage_split


def frame(host, n, failing, status="fail"):
    return [{"service_url": f"https://{host}/arcgis/rest/services/S{i}/MapServer",
             "status": status if i < failing else "ok", "uid": f"{host}{i}", "match_key": f"{host}{i}"} for i in range(n)]


def test_split():
    rows = (frame("up.example", 100, 2) + frame("down.example", 40, 30, "host-down")  # 75%: down at the 50% share
            + frame("small.example", 10, 10) + frame("robots.example", 30, 30, "robots"))  # too few; robots aren't failures
    live = pd.DataFrame(rows)
    live.loc[live["uid"] == "down.example0", "match_key"] = "curated-record"
    o = outage_split(live, live["match_key"] != live["uid"])
    assert o["_down"] == {"down.example"} and o["hosts_down"] == 1 and o["hosts_down_endpoints"] == 40
    assert o["hosts_down_curated"] == 1 and o["_down_curated"] == {"down.example"}
    assert o["resolving_rate_up"] == round(98 / 140, 4)  # small.example's 10 fails stay in; robots count as not resolving


def test_empty_and_no_curated():
    assert outage_split(pd.DataFrame(columns=["service_url", "status"]))["resolving_rate_up"] is None
    o = outage_split(pd.DataFrame(frame("a.example", 30, 20)))
    assert o["hosts_down_curated"] == 0 and o["resolving_rate_up"] is None
