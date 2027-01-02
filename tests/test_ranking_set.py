"""The ranking reference set (tests/ranking/) is well formed, and its scorer counts what it says."""
import importlib.util
import re
from collections import Counter
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ranking_score", HERE / "ranking" / "score.py")
score = importlib.util.module_from_spec(spec); spec.loader.exec_module(score)


def concepts():
    c = yaml.safe_load(open(HERE.parent / "vocab" / "concepts.yaml"))
    items = c.get("concepts", c) if isinstance(c, dict) else c
    return {x["id"] for x in items} if isinstance(items, list) else set(items)


def test_set_is_well_formed():
    ss = score.load_searches()
    assert len(ss) >= 80
    assert len({s["id"] for s in ss}) == len(ss)
    c = Counter((s["market"], s["split"]) for s in ss)
    for m in ("uk", "us", "au", "nl"):
        assert c[(m, "dev")] == 12 and c[(m, "held")] == 8, m
    assert c[("us", "dev-us2")] == 20 and c[("us", "held-us2")] == 20  # 2 Jan 2027
    known = concepts()
    for s in ss:
        re.compile(s["expect"])
        re.compile(s["title"])  # every search has one since 22 Dec 2026; the scorer still takes a search without
        assert s["ask"].get("concept") in known, s["id"]
        assert -180 <= s["where"]["lon"] <= 180 and -90 <= s["where"]["lat"] <= 90
        assert s["why"].strip()


def r(pub, ptype="central-gov", rid="x", also=None):
    return {"id": rid, "publisher": pub, "publisher_type": ptype, "title": "t", **({"also_available_from": also} if also else {})}


S = {"id": "s", "market": "uk", "split": "dev", "expect": "natural england"}


def test_rank_top3_and_missed():
    assert score.score_one(S, {"results": [r("A"), r("Natural England")]})["rank"] == 2
    o = score.score_one(S, {"results": [r("A")] * 25 + [r("Natural England")]})
    assert o["missed"] and o["rank"] is None and not o["top3"]


def test_folded_match_counts_at_parent_rank():
    o = score.score_one(S, {"results": [r("A"), r("B", also=[{"publisher": "Natural England"}])]})
    assert o["rank"] == 2 and o["folded"]


def test_copy_above_and_failing():
    o = score.score_one(S, {"results": [r("Esri", "curated-collection", "c1"), r("Natural England", rid="ne")]},
                        failing=frozenset({"c1"}))
    assert o["copy_above"] and o["failing_top5"] and o["rank"] == 2
    o = score.score_one(S, {"results": [r("Natural England"), r("Esri", "curated-collection")]})
    assert not o["copy_above"]


def test_error_and_aggregate():
    rows, agg = score.score([S, {**S, "id": "t"}], {"s": {"results": [r("Natural England")]}, "t": {"error": "boom"}})
    assert rows[1]["error"] == "boom"
    assert agg["dev/all"] == {"n": 1, "errors": 1, "top3": 1, "missed": 0, "copy_above": 0, "failing_top5": 0, "wrong_layer": 0, "mrr": 1.0}


def test_title_pattern_leaves_out_the_wrong_layer():
    t = {**S, "title": r"\bsssi\b"}
    ne = lambda title: {**r("Natural England"), "title": title}
    o = score.score_one(t, {"results": [ne("Ramsar"), ne("SSSI_England")]})  # underscores read as spaces
    assert o["rank"] == 2 and o["wrong_layer"]
    o = score.score_one(t, {"results": [ne("Ramsar")]})
    assert o["missed"] and o["wrong_layer"]
    also = [{"publisher": "Natural England"}]
    assert score.score_one(t, {"results": [{**r("B", also=also), "title": "SSSI"}]})["folded"]
    assert score.score_one(t, {"results": [{**r("B", also=also), "title": "Ramsar"}]})["missed"]


def test_the_sets_own_patterns():
    """Titles the bodies use, from the atlas's seeds and the publishers' own pages, not from any search's answer."""
    by = {s["id"]: s for s in score.load_searches()}
    hit = lambda i, title: bool(re.search(by[i]["title"], title.replace("_", " "), re.I))
    assert hit("uk-sssi-hexham", "Sites of Special Scientific Interest (SSSI), England (Natural England)")
    assert not hit("uk-sssi-hexham", "SSSI Impact Risk Zones, England (Natural England)")
    assert hit("uk-councils-leeds", "Local Authority Districts (December 2024) Boundaries UK BFC")
    assert not hit("uk-councils-leeds", "Wards (December 2024) Boundaries UK BFC")
    assert hit("nl-landscape-maastricht", "Provinciaal Landschapsbeleid (formerly Nationale Landschappen), Netherlands")
    assert re.search(by["nl-landscape-maastricht"]["expect"], "Interprovinciaal Overleg (IPO), for the provinces", re.I)
    assert not hit("nl-parcels-zwolle", "Agricultural parcels with their crop (BRP Gewaspercelen), Netherlands (RVO)")
