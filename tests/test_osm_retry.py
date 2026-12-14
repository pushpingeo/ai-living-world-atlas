"""Refused downloads go to fresh runners (14 Dec 2026): the shape of osm.yml's retry rounds."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
WF = yaml.safe_load((ROOT / ".github/workflows/osm.yml").read_text())
J = WF["jobs"]


def test_two_retry_rounds_before_publish():
    assert J["retry1"]["needs"] == ["plan", "build"] and J["retry2"]["needs"] == ["plan", "build", "retry1"]
    assert J["publish"]["needs"] == ["plan", "build", "retry1", "retry2"]
    for j in ("retry1", "retry2", "publish"):
        assert J[j]["if"].startswith("always()")


def test_each_round_reads_the_one_before():
    pat = lambda j: next(s["with"]["pattern"] for s in J[j]["steps"] if s.get("uses", "").startswith("actions/download-artifact"))
    assert pat("retry1") == "refused-[0-9]*" and pat("retry2") == "refused-r1-*"


def test_the_build_no_longer_waits_on_a_refused_runner():
    text = (ROOT / "osm/build_shard.sh").read_text()
    assert "${RETRY_WAITS:-}" in text and "900 1800" not in text
    run = " ".join(s.get("run", "") for s in J["build"]["steps"])
    assert "build_shard.sh" in run and "RETRY_WAITS" not in run
