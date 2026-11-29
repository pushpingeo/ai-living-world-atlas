"""A curated record whose host is down on a spike run keeps its place if it passed last time (29 Nov)."""
import pandas as pd

from atlas import merge, spike


def row(uid, name, status="fail", q_pass=False):
    return {"uid": uid, "layer_name": name, "check_status": status, "check_detail": "HTTP 504", "q_pass": q_pass}


def test_a_curated_endpoint_that_passed_last_time_is_carried():
    rows = [row("a", "uk-x:0"), row("b", "uk-new:0"), row("c", "12"), row("d", "uk-y:0", "ok", True)]
    out, carried = spike.carry_curated(rows, previous={"a", "c", "d"})
    assert carried == ["a"]                                   # not the new record, not a crawled layer
    assert out[0]["q_pass"] and out[0]["q_pass_rule"] == "carried" and out[0]["check_status"] == "fail"
    assert not out[1]["q_pass"] and not out[2]["q_pass"]


def test_previous_passing_reads_only_curated_endpoints_that_passed(tmp_path):
    p = tmp_path / "prev.parquet"
    pd.DataFrame([{"uid": "a", "layer_name": "uk-x:0", "q_pass": True}, {"uid": "b", "layer_name": "uk-y:1", "q_pass": False},
                  {"uid": "c", "layer_name": "3", "q_pass": True}]).to_parquet(p)
    assert merge.previous_passing(str(p)) == {"a"}
    assert merge.previous_passing(None) == set() and merge.previous_passing(str(tmp_path / "none")) == set()
