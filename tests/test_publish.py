"""The publish step (atlas/combine.py) on a small fixture of real datasets, compared with its recorded output.

The fixture (tests/fixtures/publish, built by tests/make_publish_fixture.py; WHY.json says why each dataset is in it)
holds a few datasets for every change the publish step makes: an earlier wave winning, the liveness sweep folded in,
status words in titles, the licence rule re-read, US federal licences inferred, the hand-recorded licences, sampling,
and the hand fixes to publisher types and concepts.

tests/golden/publish.json is what the step produced when the output was last accepted. Any difference fails. If the
change was meant (a new licence rule, say), record it and read the diff before committing:

    UPDATE_GOLDEN=1 python -m pytest tests/test_publish.py && git diff tests/golden
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd
import pytest

from atlas import combine

HERE = Path(__file__).resolve().parent
FIX, GOLDEN = HERE / "fixtures/publish", HERE / "golden/publish.json"
WHY = json.loads((FIX / "WHY.json").read_text())


def _list(v):
    return [] if v is None else [str(x) for x in v]


def summary(out: Path) -> dict:
    ds = pd.read_parquet(out / "datasets.parquet", columns=[
        "dataset_id", "title", "abstract", "publisher_type", "licence", "licence_note", "open_licence", "attribution", "terms",
        "protocols", "capabilities", "n_endpoints", "endpoints", "dataset_key", "first_seen", "first_seen_basis"])
    tg = pd.read_parquet(out / "tags.parquet").set_index("dataset_id")
    res = {}
    for r in ds.sort_values("dataset_id").to_dict("records"):
        eps = []
        for e in json.loads(r["endpoints"]):
            info = json.loads(e.get("info") or "{}")
            eps.append({k: v for k, v in {
                "uid": e["uid"], "protocol": e["protocol"], "capabilities": e.get("capabilities") or [],
                "check": e.get("check"), "status": e.get("status"), "query_refused": e.get("query_refused"),
                "sample": info.get("sample")}.items() if v is not None})
        res[r["dataset_id"]] = {
            "title": r["title"], "abstract_starts": str(r["abstract"] or "")[:80], "publisher_type": r["publisher_type"],
            "licence": r["licence"], "licence_note": r["licence_note"] or "", "open_licence": bool(r["open_licence"]),
            "attribution": r["attribution"] or "", "terms": r["terms"] or "",
            "protocols": _list(r["protocols"]), "capabilities": _list(r["capabilities"]), "n_endpoints": int(r["n_endpoints"]),
            "endpoints": eps,
            "dataset_key": r["dataset_key"], "first_seen": r["first_seen"], "first_seen_basis": r["first_seen_basis"],
            "concepts": _list(tg.loc[r["dataset_id"], "concepts"]) if r["dataset_id"] in tg.index else None,
        }
    return res


@pytest.fixture(scope="module")
def published(tmp_path_factory):
    out = tmp_path_factory.mktemp("pub")
    waves = sorted(str(p) for p in (FIX / "waves").glob("*.parquet"))  # file names start with the publish order
    argv = sys.argv
    sys.argv = ["combine", *waves, "--layers", str(FIX / "layers.parquet"), "--tags", str(FIX / "tags.parquet"),
                "--out", str(out), "--only-passing", "--liveness", str(FIX / "liveness"),
                "--identity", str(out / "no-register-yet.parquet"), "--today", "2026-12-16"]
    try:
        combine.main()
    finally:
        sys.argv = argv
    return summary(out)


def test_output_matches_what_was_last_accepted(published):
    if os.environ.get("UPDATE_GOLDEN"):
        GOLDEN.parent.mkdir(exist_ok=True)
        GOLDEN.write_text(json.dumps(published, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    want = json.loads(GOLDEN.read_text())
    gone, new = sorted(set(want) - set(published)), sorted(set(published) - set(want))
    changed = {d: {k: (want[d][k], published[d][k]) for k in want[d] if want[d][k] != published[d].get(k)}
               for d in want if d in published and want[d] != published[d]}
    msg = [f"{len(gone)} datasets no longer published: {gone[:5]}"] * bool(gone) + [f"{len(new)} new: {new[:5]}"] * bool(new)
    for d, diff in list(changed.items())[:10]:
        for k, (a, b) in diff.items():
            msg.append(f"{d} {k}:\n    was {a!r}\n    now {b!r}")
    assert not (gone or new or changed), (
        f"the publish step's output changed for {len(changed)} of {len(want)} datasets. If that was meant, rerun with "
        "UPDATE_GOLDEN=1 and read the diff.\n" + "\n".join(msg))


# The checks below say what the fixture is for in words, so a golden file accepted in a hurry can't hide a broken rule.

def test_datasets_below_the_quality_bar_are_left_out(published):
    assert WHY["below the quality bar (left out)"] and not set(WHY["below the quality bar (left out)"]) & set(published)


def test_an_earlier_wave_wins_when_it_holds_all_the_endpoints(published):
    pairs = WHY["covered by an earlier wave"]
    for dropped, keeper in zip(pairs[::2], pairs[1::2]):
        assert dropped not in published and keeper in published


def test_retired_endpoints_come_out_and_a_dataset_with_none_left_is_dropped(published):
    multi = [d for d in WHY["retired (set by hand in the fixture)"] if d in published]
    single = [d for d in WHY["retired (set by hand in the fixture)"] if d not in published]
    assert len(multi) == 2 and len(single) == 2
    st = pd.read_parquet(FIX / "liveness/state.parquet")
    retired = set(st.loc[st["retired"], "uid"])
    for d in multi:
        assert not {e["uid"] for e in published[d]["endpoints"]} & retired


def test_failing_endpoints_are_marked_not_removed(published):
    for d in WHY["failing endpoint"]:
        assert any(e.get("status") == "failing" for e in published[d]["endpoints"])


def test_a_refused_query_loses_the_query_capability(published):
    st = pd.read_parquet(FIX / "liveness/state.parquet")
    refused = set(st.loc[st["data_detail"].astype(str).str.contains("query refused", regex=False), "uid"])
    eps = [e for d in WHY["query refused"] for e in published[d]["endpoints"] if e["uid"] in refused]
    assert eps and all("query" not in e["capabilities"] for e in eps)
    assert any(e.get("query_refused") for e in eps)  # at least one advertised Query and had it taken away


def test_no_title_is_ever_blank(published):
    assert all(isinstance(v["title"], str) and v["title"].strip() for v in published.values())


def test_nc_and_nd_licences_are_not_open(published):
    for d in WHY["licence no longer open (NC or ND)"]:
        assert not published[d]["open_licence"], published[d]["licence"]


def test_us_federal_inference_says_it_is_inferred_and_skips_other_parties(published):
    for d in WHY["US federal, inferred open"]:
        # the publisher stated a credit, not a licence: `licence` is "unknown" and the inference is the note (12 Dec 2026)
        assert published[d]["open_licence"] and published[d]["licence"] == "unknown"
        assert "inferred" in published[d]["licence_note"]
    for d in WHY["US federal, not inferred (credit names someone else)"]:
        assert "inferred" not in published[d]["licence"] + published[d]["licence_note"]


def test_licence_holds_only_the_publishers_statement(published):
    """`licence` never carries curation: no person, no atlas decision, no reading date (12 Dec 2026)."""
    import re
    bad = re.compile(r"\bRob\b|atlas owner|Treated as|Accepted as|\bread \d|inferred", re.I)
    for d, v in published.items():
        assert not bad.search(v["licence"]), (d, v["licence"])


def test_hand_set_concepts_are_marked_as_hand_set(published):
    assert all(published[d]["concepts"] for d in WHY["hand-set concepts"])


def test_override_licences_hold_only_the_publishers_statement():
    """The same rule on the hand-recorded file itself, which the small fixture doesn't cover (12 Dec 2026)."""
    import re
    import yaml
    bad = re.compile(r"\bRob\b|atlas owner|Treated as|Accepted as|\bread \d|inferred", re.I)
    rules = yaml.safe_load((HERE.parent / "vocab/licence_overrides.yaml").read_text())["rules"]
    for r in rules:
        assert not bad.search(str(r.get("licence") or "")), r["licence"]
        assert not re.search(r"\bRob\b", str(r.get("licence_note") or "")), r["licence_note"]


def test_first_register_gives_every_dataset_its_id_as_key_and_a_first_seen(published):
    # robustness plan phase 1: on the first register dataset_key == id, and every dataset has a date (16 Dec 2026)
    assert all(v["dataset_key"] == d for d, v in published.items())
    assert all(v["first_seen"] and v["first_seen_basis"] in ("crawl", "publish") for v in published.values())
