"""The Worker's vocabulary is made from vocab/ and hasn't drifted from it (stale 24 Nov to 23 Dec 2026: six concepts missing)."""
import json
import re
from pathlib import Path

import pandas as pd

from atlas import worker_vocab

ROOT = Path(__file__).resolve().parent.parent


def test_the_workers_copies_are_up_to_date():
    for p, text in worker_vocab.files().items():
        assert json.loads(p.read_text()) == json.loads(text), f"{p.name} is out of date: run python -m atlas.worker_vocab"


def test_every_concept_has_a_known_theme_and_a_definition():
    v = worker_vocab.vocab()
    assert len(v["concepts"]) >= 74 and "landfill" in v["concepts"]
    for k, c in v["concepts"].items():
        assert c["theme"] in v["themes"] and c["definition"], k


def test_every_capability_and_role_in_use_is_listed():
    v = worker_vocab.vocab()
    used = {c for p in (ROOT / "tests/fixtures/publish/waves").glob("*.parquet")
            for eps in pd.read_parquet(p, columns=["endpoints"])["endpoints"] for e in json.loads(eps or "[]") for c in e.get("capabilities") or []}
    used |= {c for p in (ROOT / "vocab/seeds").glob("*.yaml") for m in re.findall(r"capabilities: *\[([^\]]*)\]", p.read_text()) for c in re.split(r"[,\s]+", m) if c}
    assert used and not used - set(v["capabilities"])


def test_a_push_that_touches_vocab_runs_the_tests_and_the_worker_file_redeploys():
    tests, deploy = ((ROOT / ".github/workflows" / f).read_text() for f in ("tests.yml", "deploy-mcp.yml"))
    assert "vocab/**" in tests and "worker/**" in deploy
