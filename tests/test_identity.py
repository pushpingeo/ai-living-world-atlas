"""The endpoint register (atlas/identity.py): dataset keys that survive id changes, first_seen, tombstones, "moved",
and the address normalisation lookup_layer relies on (the same table runs through the Worker's JavaScript when node
is installed). Hand-made publishes; no network."""
import json
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from atlas import identity as I

HERE = Path(__file__).resolve().parent
T0, T1, T2 = "2026-12-16", "2026-12-17", "2026-12-18"
ARC = "https://maps.example.gov/arcgis/rest/services/Sites/MapServer"


def ep(uid, layer, title="", proto="arcgis-mapserver", base=ARC, layer_name=None):
    url = f"{base}/{layer}" if proto.startswith("arcgis") else f"{base}#{layer}"
    return {"uid": uid, "protocol": proto, "url": url, "service_url": base, "layer_name": layer_name or str(layer)}


def pub(groups: dict) -> pd.DataFrame:
    """{dataset_id: [endpoint, ...]} -> what combine publishes."""
    return pd.DataFrame({"dataset_id": list(groups), "endpoints": [json.dumps(v) for v in groups.values()]})


def run(prev, groups, today, state=None, pre_groups=None, titles=None, crawled=None, seed=None):
    cur = I.endpoint_rows(pub(groups), titles)
    pre = I.endpoint_rows(pub(pre_groups), titles) if pre_groups is not None else cur
    return I.build(prev, cur, pre, state, today, crawled, seed)


def key_of(fields, did):
    return fields.set_index("dataset_id").at[did, "dataset_key"]


def row(reg, ekey):
    return reg.set_index("ekey").loc[ekey]


# ---------------------------------------------------------------- keys
def test_first_register_keys_equal_ids():
    reg, f, al, c = run(I.empty_register(), {"A": [ep("a1", 0), ep("a2", 1)], "B": [ep("b1", 2)]}, T0)
    assert dict(zip(f["dataset_id"], f["dataset_key"])) == {"A": "A", "B": "B"}
    assert c["new"] == 3 and not len(al)


def test_best_endpoint_flips_key_kept():
    reg, *_ = run(I.empty_register(), {"a1": [ep("a1", 0), ep("a2", 1)]}, T0)
    reg2, f2, *_ = run(reg, {"a2": [ep("a1", 0), ep("a2", 1)]}, T1)  # recrawl: a2 now scores best, id becomes a2
    assert key_of(f2, "a2") == "a1"
    assert set(reg2["dataset_key"]) == {"a1"}


def test_split_oldest_endpoint_keeps_key():
    reg, *_ = run(I.empty_register(), {"A": [ep("a1", 0), ep("a2", 1), ep("a3", 2)]}, T0,
                  crawled={"a1": "2026-12-01", "a2": "2026-11-20", "a3": "2026-12-05"})
    reg2, f2, *_ = run(reg, {"A": [ep("a1", 0), ep("a3", 2)], "X": [ep("a2", 1)]}, T1)
    assert key_of(f2, "X") == "A"  # a2 is the oldest endpoint: its part keeps the key
    assert key_of(f2, "A") not in ("A",) and key_of(f2, "A") != key_of(f2, "X")


def test_split_new_key_is_its_id_when_free():
    reg, *_ = run(I.empty_register(), {"A": [ep("a1", 0), ep("a2", 1)]}, T0, crawled={"a1": "2026-11-01", "a2": "2026-12-01"})
    _, f2, *_ = run(reg, {"A": [ep("a1", 0)], "a2": [ep("a2", 1)]}, T1)
    assert key_of(f2, "A") == "A" and key_of(f2, "a2") == "a2"


def test_merge_oldest_key_survives_other_aliased():
    reg, *_ = run(I.empty_register(), {"A": [ep("a1", 0)], "B": [ep("b1", 1)]}, T0, crawled={"a1": "2026-12-01", "b1": "2026-11-01"})
    reg2, f2, al, c = run(reg, {"A": [ep("a1", 0), ep("b1", 1)]}, T1)
    assert key_of(f2, "A") == "B"
    assert al.to_dict("records") == [{"old_key": "A", "new_key": "B", "since": T1, "why": "merged"}]


def test_regroup_keeps_keys_and_new_dataset_gets_its_id():
    reg, *_ = run(I.empty_register(), {"A": [ep("a1", 0)], "B": [ep("b1", 1)]}, T0)
    _, f2, *_ = run(reg, {"b1": [ep("b1", 1)], "a1": [ep("a1", 0)], "N": [ep("n1", 5)]}, T1)
    assert (key_of(f2, "a1"), key_of(f2, "b1"), key_of(f2, "N")) == ("A", "B", "N")


def test_a_key_is_never_given_twice():
    reg, *_ = run(I.empty_register(), {"A": [ep("a1", 0), ep("x1", 1)]}, T0, crawled={"a1": "2026-11-01", "x1": "2026-12-01"})
    # split, and the newer part's id is the old dataset's id: the key goes with the oldest endpoint, not the id
    _, f2, *_ = run(reg, {"a1": [ep("a1", 0)], "A": [ep("x1", 1)]}, T1)
    assert key_of(f2, "a1") == "A" and key_of(f2, "A") not in ("A", "a1")


def test_same_id_new_endpoints_keeps_key():
    reg, *_ = run(I.empty_register(), {"A": [ep("a1", 0)]}, T0)
    _, f2, *_ = run(reg, {"A": [ep("q1", 9)]}, T1)  # a curated record repointed by hand keeps its (pinned) id
    assert key_of(f2, "A") == "A"


def test_keys_survive_a_tombstone_and_return():
    reg, *_ = run(I.empty_register(), {"A": [ep("a1", 0)]}, T0)
    reg2, *_ = run(reg, {}, T1)
    assert row(reg2, "a1")["gone_reason"] == I.REASON_DROPPED
    reg3, f3, _, c = run(reg2, {"a1": [ep("a1", 0)]}, T2)
    assert key_of(f3, "a1") == "A" and c["revived"] == 1 and pd.isna(row(reg3, "a1")["gone_since"])


# ---------------------------------------------------------------- first_seen
def test_first_seen_is_the_earliest_and_sticky():
    reg, f, *_ = run(I.empty_register(), {"A": [ep("a1", 0), ep("a2", 1)]}, T0,
                     crawled={"a1": "2026-12-15T06:00:34+00:00", "a2": "2026-11-16T01:15:42+00:00"}, seed={"a1": "2026-11-28"})
    assert row(reg, "a1")["first_seen"] == "2026-11-28" and row(reg, "a1")["first_seen_basis"] == "publish"
    assert row(reg, "a2")["first_seen"] == "2026-11-16" and row(reg, "a2")["first_seen_basis"] == "crawl"
    assert f.set_index("dataset_id").loc["A", ["first_seen", "first_seen_basis"]].tolist() == ["2026-11-16", "crawl"]
    reg2, *_ = run(reg, {"A": [ep("a1", 0), ep("a2", 1)]}, T1, crawled={"a2": "2026-12-17"})  # a recrawl
    assert row(reg2, "a2")["first_seen"] == "2026-11-16"


def test_first_seen_defaults_to_the_publish():
    reg, f, *_ = run(I.empty_register(), {"A": [ep("a1", 0)]}, T0)
    assert row(reg, "a1")[["first_seen", "first_seen_basis"]].tolist() == [T0, "publish"]


# ---------------------------------------------------------------- tombstones
def state(rows):
    cols = ["uid", "status", "retired", "retired_at", "detail", "last_ok", "first_fail", "moved_hint_url", "moved_hint_since"]
    return pd.DataFrame([{c: r.get(c) for c in cols} for r in rows])


def test_tombstones_from_liveness_retired_at():
    g = {"A": [ep("a1", 0), ep("a2", 1)]}
    st = state([{"uid": "a2", "status": "fail", "retired": True, "retired_at": "2026-12-10", "detail": "HTTP 500",
                 "last_ok": "2026-11-20", "first_fail": "2026-11-25"},
                {"uid": "a1", "status": "ok", "retired": False, "last_ok": T0}])
    reg, f, *_ = run(I.empty_register(), {"A": [ep("a1", 0)]}, T0, state=st, pre_groups=g)
    r = row(reg, "a2")
    assert (r["gone_since"], r["gone_reason"], r["last_ok"], r["dataset_key"]) == ("2026-12-10", I.REASON_RETIRED, "2026-11-20", "A")
    assert pd.isna(r["moved_skey"])  # same service, but a2's layer 1 isn't anywhere else: gone, not moved


def test_unlisted_reason():
    st = state([{"uid": "a2", "status": "missing", "retired": True, "retired_at": "2026-12-10",
                 "detail": "layer no longer listed in the service"}])
    reg, *_ = run(I.empty_register(), {"B": [ep("b1", 4, base="https://other.example.org/arcgis/rest/services/X/MapServer")]},
                  T0, state=st, pre_groups={"A": [ep("a2", 1)]})
    assert row(reg, "a2")["gone_reason"] == I.REASON_UNLISTED


def test_failing_since_on_published_endpoints():
    st = state([{"uid": "a1", "status": "host-down", "retired": False, "first_fail": "2026-12-12", "last_ok": "2026-12-01"}])
    reg, *_ = run(I.empty_register(), {"A": [ep("a1", 0)]}, T0, state=st)
    assert row(reg, "a1")[["failing_since", "last_ok"]].tolist() == ["2026-12-12", "2026-12-01"]


# ---------------------------------------------------------------- moved
def test_moved_same_dataset_new_layer():
    reg, *_ = run(I.empty_register(), {"A": [ep("a0", 0, layer_name="uk-x:0")]}, T0)
    # the record is recrawled on its new layer: same dataset (key carried by the record's pinned id), layer 1
    reg2, *_ = run(reg, {"A": [ep("a1", 1, layer_name="uk-x:0")]}, T1)
    r = row(reg2, "a0")
    assert (r["moved_basis"], r["moved_layer"], r["moved_since"]) == (I.BASIS_NEW_LAYER, "1", T1)
    assert r["moved_skey"] == I.skey_of(I.parse_address(ARC)[0])


def test_moved_curated_repointed_to_another_host():
    other = "https://new.example.org/arcgis/rest/services/Sites/FeatureServer"
    reg, *_ = run(I.empty_register(), {"A": [ep("a0", 0, layer_name="uk-x:0")]}, T0)
    reg2, *_ = run(reg, {"A": [ep("n0", 3, proto="arcgis-featureserver", base=other, layer_name="uk-x:0")]}, T1)
    r = row(reg2, "a0")
    assert (r["moved_basis"], r["moved_layer"], r["moved_url"]) == (I.BASIS_REPOINTED, "3", other)


def test_lookalike_on_another_host_is_not_moved():
    other = "https://mirror.example.net/arcgis/rest/services/Sites/MapServer"
    titles = {"a0": "Special Areas", "m0": "Special Areas"}
    reg, *_ = run(I.empty_register(), {"A": [ep("a0", 0)]}, T0, titles=titles)
    reg2, *_ = run(reg, {"M": [ep("m0", 0, base=other)]}, T1, titles=titles)  # crawled, not curated: no hand repoint
    r = row(reg2, "a0")
    assert r["gone_reason"] == I.REASON_DROPPED and pd.isna(r["moved_skey"])


def test_moved_from_the_sweeps_same_title_evidence():
    st = state([{"uid": "a0", "status": "missing", "retired": False, "first_fail": "2026-11-28",
                 "detail": "curated layer no longer in the service", "moved_hint_url": f"{ARC}/1", "moved_hint_since": "2026-11-28"}])
    reg, *_ = run(I.empty_register(), {"A": [ep("a0", 0, layer_name="uk-x:0")]}, T0, state=st)
    r = row(reg, "a0")
    assert pd.isna(r["gone_since"])  # still in the index (curated records are never retired), but known to have moved
    assert (r["moved_basis"], r["moved_layer"], r["moved_since"], r["failing_since"]) == (I.BASIS_TITLE, "1", "2026-11-28", "2026-11-28")


def test_hint_ignored_when_the_layer_answers():
    st = state([{"uid": "a0", "status": "ok", "retired": False, "moved_hint_url": f"{ARC}/1", "moved_hint_since": T0}])
    reg, *_ = run(I.empty_register(), {"A": [ep("a0", 0)]}, T0, state=st)
    assert pd.isna(row(reg, "a0")["moved_skey"])


def test_ogc_endpoint_given_as_bare_service_takes_its_type_name():
    e = {"uid": "w0", "protocol": "wfs", "url": "https://x.example/geoserver/wfs", "service_url": "https://x.example/geoserver/wfs",
         "layer_name": "rec:0", "info": json.dumps({"type_name": "ns:sites"})}
    rows = I.endpoint_rows(pub({"W": [e]}))
    assert rows.iloc[0][["layer", "curated", "service_url"]].tolist() == ["ns:sites", True, "https://x.example/geoserver/wfs"]


def test_warns_when_much_leaves_at_once():
    reg, *_ = run(I.empty_register(), {f"D{i}": [ep(f"e{i}", i)] for i in range(40)}, T0)
    *_, c = run(reg, {f"D{i}": [ep(f"e{i}", i)] for i in range(30)}, T1)
    assert c["warn"] and c["newly_gone"] == 10


# ---------------------------------------------------------------- replay
def test_replay_counts_id_and_key_changes(tmp_path):
    a = pd.DataFrame({"uid": ["a1", "a2", "b1"], "dataset_id": ["A", "A", "B"]})
    b = pd.DataFrame({"uid": ["a1", "a2", "b1"], "dataset_id": ["a2", "a2", "B"]})  # A's best endpoint flipped
    a.to_parquet(tmp_path / "s-2026-12-14.parquet"), b.to_parquet(tmp_path / "s-2026-12-15.parquet")
    out = I.replay([str(tmp_path / "s-2026-12-14.parquet"), str(tmp_path / "s-2026-12-15.parquet")])
    assert out[0]["ids_changed"] == 1 and out[0]["keys_changed"] == 0


# ---------------------------------------------------------------- addresses (Python and the Worker)
CASES = json.loads((HERE / "fixtures/addresses.json").read_text())["cases"]


@pytest.mark.parametrize("url,want", CASES)
def test_parse_address(url, want):
    assert list(I.parse_address(url)) == want


@pytest.mark.skipif(shutil.which("node") is None, reason="node isn't installed")
def test_worker_parses_addresses_the_same():
    src = (HERE.parent / "worker/src/index.js").read_text()
    if "/* ---------------- lookup by address" not in src:
        pytest.skip("the Worker has no lookup_layer yet")
    r = subprocess.run(["node", str(HERE / "lookup_driver.mjs"), "parse"], input=json.dumps([u for u, _ in CASES]),
                       capture_output=True, text=True, check=True)
    got = json.loads(r.stdout)
    py = [list(I.parse_address(u)) for u, _ in CASES]
    js = [list(x[:2]) for x in got]
    assert js == py
    assert [x[2] for x in got] == [I.skey_of(s) for s, _ in py]  # the key the Worker reads svc by


def test_register_read_back_from_parquet_changes_nothing(tmp_path):
    # NaN from a parquet round trip is truthy; the second publish must not read every endpoint as "back" (16 Dec)
    g = {"A": [ep("a1", 0), ep("a2", 1)], "B": [ep("b1", 2)]}
    reg, *_ = run(I.empty_register(), g, T0)
    reg.to_parquet(tmp_path / "identity.parquet")
    reg2, f2, al, c = run(I.read_register(tmp_path / "identity.parquet"), g, T1)
    assert (c["new"], c["revived"], c["current"], c["moved"], c["newly_gone"]) == (0, 0, 3, 0, 0)
    assert reg2.drop(columns="last_published").equals(reg.drop(columns="last_published"))
