"""How close the nightly jobs are to their limits (robustness plan, phase 0, 15 Dec 2026).

The plan's "ceiling at 3-5x today's size" was an extrapolation: the full index rebuild needed about 7 GB (OPERATIONS),
and the sweep used about 168 of its 350 minutes. This records both every night, so the ceiling is a trend rather than
a guess, and phase 5 (growing the index) can be gated on measured headroom.

Run by the sweep workflow before atlas/watch.py:

    python -m atlas.capacity --prev /tmp/prev/capacity.csv --rebuild-time /tmp/rebuild-time.txt \
        --check-seconds 9876 --job-start 1765850000 --out out

Writes out/capacity.csv (one row per UTC day; a rerun replaces the day's row) and appends a "## Capacity" section to
out/REPORT.md. Over WARN_SHARE of a limit is a note in that section, never a failed run: nothing here is broken yet,
it says how long until it would be.
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

import pandas as pd

JOB_LIMIT_MIN = 350        # sweep.yml timeout-minutes
WARN_SHARE = 0.75          # a note when a night uses three quarters of a limit
COLUMNS = ["date", "rebuild_peak_mb", "runner_mb", "rebuild_min", "check_min", "job_min", "job_limit_min", "trigger"]


def peak_mb(time_v_text: str) -> float | None:
    """GNU `time -v` output -> its 'Maximum resident set size' in MB (the largest single process, children included)."""
    m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", time_v_text)
    return round(int(m.group(1)) / 1024, 1) if m else None


def wall_min(time_v_text: str) -> float | None:
    """GNU `time -v`'s 'Elapsed (wall clock) time' (h:mm:ss or m:ss.ss) in minutes."""
    m = re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\):\s*([\d:.]+)", time_v_text)
    if not m:
        return None
    secs = 0.0
    for part in m.group(1).split(":"):
        secs = secs * 60 + float(part)
    return round(secs / 60, 1)


def runner_mb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return round(int(line.split()[1]) / 1024, 1)
    except OSError:
        pass
    return None


def add_row(prev: pd.DataFrame, row: dict) -> pd.DataFrame:
    rows = prev[prev["date"].astype(str) != row["date"]] if len(prev) else prev
    return pd.concat([rows, pd.DataFrame([row])], ignore_index=True).reindex(columns=COLUMNS)


def section(hist: pd.DataFrame) -> str:
    """The REPORT.md section: tonight, the largest of the last 14 nights, and how much of each limit that is."""
    cur = hist.iloc[-1]
    last14 = hist.tail(14)
    out = ["## Capacity", ""]
    out.append("| | Tonight | Most in 14 nights | Limit | Share of limit |")
    out.append("|---|---|---|---|---|")
    notes = []

    def line(label, col, limit, unit):
        v, top = cur.get(col), last14[col].max(skipna=True)
        if pd.isna(v):
            out.append(f"| {label} | not measured | {_fmt(top, unit)} | {_fmt(limit, unit)} | |")
            return
        share = top / limit if limit and not pd.isna(top) else None
        out.append(f"| {label} | {_fmt(v, unit)} | {_fmt(top, unit)} | {_fmt(limit, unit)} | "
                   f"{'' if share is None else f'{share:.0%}'} |")
        if share is not None and share >= WARN_SHARE:
            notes.append(f"- Note: {label.lower()} reached {share:.0%} of its limit in the last 14 nights.")

    line("Index rebuild, peak memory", "rebuild_peak_mb", cur.get("runner_mb"), "MB")
    line("Sweep job, minutes", "job_min", cur.get("job_limit_min"), "min")
    out.append("")
    out.append(f"Index rebuild took {_fmt(cur.get('rebuild_min'), 'min')}; the service checks "
               f"{_fmt(cur.get('check_min'), 'min')}. History in capacity.csv.")
    trig = cur.get("trigger")
    if isinstance(trig, str) and trig:
        out.append("")
        out.append(f"Started by: {STARTED.get(trig, trig)}.")
        if trig == "github-schedule":
            notes.append("- Note: tonight's sweep came from GitHub's backup slot, not Cloudflare's cron (cron/, "
                         "atlas-cron). Check that Worker's logs and its GitHub token.")
    if notes:
        out += [""] + notes
    return "\n".join(out) + "\n"


STARTED = {"cloudflare": "Cloudflare's cron (atlas-cron)", "github-schedule": "GitHub's backup schedule",
           "push": "a push of runs/sweep.env", "workflow_dispatch": "a dispatch by hand"}


def _fmt(v, unit):
    if v is None or pd.isna(v):
        return "?"
    return f"{v:,.0f} {unit}" if unit == "MB" else f"{v:,.1f} {unit}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prev", type=Path)
    ap.add_argument("--rebuild-time", type=Path, help="GNU time -v output for the index rebuild")
    ap.add_argument("--check-seconds", type=float)
    ap.add_argument("--job-start", type=float, help="epoch seconds when the sweep job started")
    ap.add_argument("--trigger", default="", help="cloudflare, github-schedule, push or workflow_dispatch")
    ap.add_argument("--date", default=time.strftime("%Y-%m-%d", time.gmtime()))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    tv = a.rebuild_time.read_text() if a.rebuild_time and a.rebuild_time.exists() else ""
    row = {
        "date": a.date,
        "rebuild_peak_mb": peak_mb(tv),
        "runner_mb": runner_mb(),
        "rebuild_min": wall_min(tv),
        "check_min": round(a.check_seconds / 60, 1) if a.check_seconds else None,
        "job_min": round((time.time() - a.job_start) / 60, 1) if a.job_start else None,
        "job_limit_min": JOB_LIMIT_MIN,
        "trigger": a.trigger,
    }
    prev = pd.read_csv(a.prev) if a.prev and a.prev.exists() and a.prev.stat().st_size else pd.DataFrame(columns=COLUMNS)
    hist = add_row(prev, row)
    a.out.mkdir(parents=True, exist_ok=True)
    hist.to_csv(a.out / "capacity.csv", index=False)
    text = section(hist)
    with open(a.out / "REPORT.md", "a", encoding="utf-8") as f:
        f.write("\n" + text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
