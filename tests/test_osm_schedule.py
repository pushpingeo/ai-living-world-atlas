"""The osm workflow picks its market by matching the cron line that fired (atlas-cron's slot string since 15 Dec). A cron edited in one place and not the
other would start runs that do nothing, with a green tick."""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "osm"))
WF = (ROOT / ".github/workflows/osm.yml").read_text()


def test_every_cron_picks_a_market_and_every_market_has_one():
    # since 15 Dec atlas-cron (cron/src/schedule.js) sends the slot strings as the `scheduled` input
    sched = (ROOT / "cron/src/schedule.js").read_text()
    crons = re.findall(r'workflow: "osm.yml", inputs: \{ scheduled: "([^"]+)" \}', sched)
    picks = dict(re.findall(r"'([^']+)'\) MARKET=(\w+);;", WF))
    assert sorted(crons) == sorted(picks), "the schedule and the case statement list different crons"
    assert sorted(picks.values()) == ["au", "nl", "uk", "us"]


def test_scheduled_markets_are_known_and_the_run_file_exists():
    env = (ROOT / "runs/osm-quarterly.env").read_text()
    markets = re.search(r"^MARKETS=(.*)$", env, re.M).group(1).split()
    assert markets and set(markets) <= {"uk", "nl", "au", "us"}
    assert "runs/osm-quarterly.env" in WF and "osm-weekly" not in WF


def test_a_carried_extract_outlives_the_wait_for_the_next_run():
    import health
    import publish
    longest_gap = 92  # days between runs on the 1st of Feb, May, Aug, Nov
    assert publish.CARRY_DAYS >= longest_gap
    assert health.RULE_MIN_DAYS >= publish.CARRY_DAYS + longest_gap
    assert health.MANIFEST_WARN_DAYS > longest_gap and health.RELEASE_WARN_DAYS < health.RULE_MIN_DAYS
