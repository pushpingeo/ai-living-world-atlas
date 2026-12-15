"""atlas/capacity.py: the nightly capacity line in REPORT.md and capacity.csv."""
import pandas as pd

from atlas import capacity as c

TIME_V = """\tCommand being timed: "bash .github/actions-fetch.sh"
\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:02:30
\tMaximum resident set size (kbytes): 7340032
"""


def test_reads_gnu_time():
    assert c.peak_mb(TIME_V) == 7168.0
    assert c.wall_min(TIME_V) == 62.5
    assert c.wall_min("\tElapsed (wall clock) time (h:mm:ss or m:ss): 3:07.50\n") == 3.1
    assert c.peak_mb("") is None and c.wall_min("") is None


def test_rerun_replaces_the_days_row(tmp_path):
    prev = pd.DataFrame([{"date": "2026-12-15", "rebuild_peak_mb": 1, "runner_mb": 16000, "rebuild_min": 1,
                          "check_min": 1, "job_min": 1, "job_limit_min": 350}])
    h = c.add_row(prev, {**prev.iloc[0].to_dict(), "job_min": 2})
    assert len(h) == 1 and h.iloc[0]["job_min"] == 2


def test_section_notes_a_limit_three_quarters_used():
    rows = [{"date": f"2026-12-{d:02d}", "rebuild_peak_mb": 7000, "runner_mb": 16000, "rebuild_min": 10,
             "check_min": 150, "job_min": 170 + d, "job_limit_min": 350} for d in range(1, 16)]
    rows[5]["rebuild_peak_mb"] = 13000  # 81% of 16 GB, ten nights ago: still in the 14-night window
    s = c.section(pd.DataFrame(rows))
    assert "| Index rebuild, peak memory | 7,000 MB | 13,000 MB | 16,000 MB | 81% |" in s
    assert "Note: index rebuild, peak memory reached 81%" in s
    assert "sweep job" not in s.split("Note:")[-1]


def test_main_without_measurements_still_writes(tmp_path):
    assert c.main(["--out", str(tmp_path), "--date", "2026-12-15"]) == 0
    assert "not measured" in (tmp_path / "REPORT.md").read_text()
    assert len(pd.read_csv(tmp_path / "capacity.csv")) == 1


def test_backup_slot_is_a_note(tmp_path):
    assert c.main(["--out", str(tmp_path), "--date", "2026-12-16", "--trigger", "github-schedule"]) == 0
    text = (tmp_path / "REPORT.md").read_text()
    assert "Started by: GitHub's backup schedule." in text and "Note: tonight's sweep came from GitHub's backup" in text


def test_old_csv_without_trigger_column_still_reads(tmp_path):
    old = tmp_path / "prev.csv"
    old.write_text("date,rebuild_peak_mb,runner_mb,rebuild_min,check_min,job_min,job_limit_min\n2026-12-15,1,2,3,4,5,350\n")
    assert c.main(["--prev", str(old), "--out", str(tmp_path / "o"), "--date", "2026-12-16", "--trigger", "cloudflare"]) == 0
    assert list(pd.read_csv(tmp_path / "o" / "capacity.csv")["trigger"].fillna("")) == ["", "cloudflare"]
