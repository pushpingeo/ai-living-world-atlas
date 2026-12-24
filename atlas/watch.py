"""Checks that fail the nightly sweep when a result looks wrong, not only when a step crashes.

Run by the sweep workflow after the sweep and the OSM health check, before results/liveness is published:

    python -m atlas.watch --history out/history.csv --osm-health out/osm-health.json --out out

Why (handover queue item 1, 29 Nov 2026): GitHub emails Rob when a run fails, but most of what has gone wrong so far
came out of green runs and was only caught by a person reading REPORT.md on the right day: a night with no sweep at all
(28-29 Nov), a curated layer that moved (England SAC, 27 Nov), the resolving rate falling (27 Nov). Each rule below turns
one of those "check this on <date>" notes into a check. It also fails the run when the nightly re-tag batch
errors, which the workflow used to swallow.

Two levels:
- **fail**: written to out/ALERTS; the workflow publishes everything first, then fails on that file, so Rob gets the
  email. Rules fire on a change (a new problem), not on a standing one, so a known issue doesn't turn every night red.
- **note**: a line in REPORT.md only.

Every alert also goes at the top of REPORT.md, so the report and the email say the same thing.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import yaml

# The resolving rules read `resolving_rate_up`: the rate without hosts that are wholly down (atlas/sweep.py
# hosts_wholly_down), so a publisher's outage doesn't fail the night but a fault of ours does (Rob's call 12, 18 Dec).
# Back-tested on the 21 nightly states 28 Nov-18 Dec: lowest 97.8%, largest one-night fall 0.64 points (10 Dec, as
# new outages began). The overall rate stays in REPORT.md; it fell to 95.0% with 91 hosts down.
RESOLVING_FLOOR = 0.97      # on resolving_rate_up. Before 18 Dec: 95% on the overall rate (97% until 15 Dec)
RESOLVING_DROP = 0.01       # one point in a night on resolving_rate_up: a bug or a broad network fault
OLD_FLOOR = 0.95            # rows from before 18 Dec have no resolving_rate_up: the old rule on the overall rate
OLD_DROP = 0.005
BIG_RETIRE_NIGHT = 1000     # under the 3,000 cap but worth a look (9-13 Dec projected at 1,000-2,100)
FILES_MAX_AGE_DAYS = 38     # monthly refresh on the 3rd: a copy older than this means a refresh was missed
REFRESH_MAX_AGE_DAYS = 100  # curated refresh on the 15th of every third month (92 days), plus GitHub's late starts


def _num(v):
    try:
        return None if pd.isna(v) else float(v)
    except (TypeError, ValueError):
        return None


def sweep_rules(hist: pd.DataFrame, today: date) -> tuple[list[str], list[str]]:
    """Rules on history.csv. The last row is this run; earlier rows with services checked are the baseline."""
    fails, notes = [], []
    if hist.empty:
        return ["history.csv is empty: the sweep wrote no line for this run"], notes
    hist = hist.copy()
    hist["date"] = hist["date"].astype(str)
    cur = hist.iloc[-1]
    prev_rows = hist.iloc[:-1]
    real_prev = prev_rows[prev_rows["services_checked"].fillna(0) > 0]
    prev = real_prev.iloc[-1] if len(real_prev) else None

    # 1. missed nights: every UTC day between the last run and this one should have a line
    days = sorted(set(prev_rows["date"]))
    if days:
        last = date.fromisoformat(days[-1])
        gap = [(last + timedelta(d)).isoformat() for d in range(1, (today - last).days)]
        if gap:
            fails.append(f"No sweep ran on {', '.join(gap)} (last before this one: {last}). GitHub may have dropped "
                         "the scheduled runs; check the Actions tab")

    # 2. resolving rate without wholly-down hosts: under the floor, or a sharp drop since the last real run
    up = _num(cur.get("resolving_rate_up"))
    col, floor, drop = ("resolving_rate_up", RESOLVING_FLOOR, RESOLVING_DROP) if up is not None else \
        ("resolving_rate", OLD_FLOOR, OLD_DROP)
    what = "Resolving rate without wholly-down hosts" if up is not None else "Resolving rate"
    rate = _num(cur.get(col))
    if rate is not None:
        if rate < floor:
            fails.append(f"{what} {rate:.1%}, under the {floor:.0%} floor")
        pr = _num(prev.get(col)) if prev is not None else None
        if pr is not None and pr - rate >= drop:
            fails.append(f"{what} fell from {pr:.1%} to {rate:.1%} since {prev['date']}: look at 'Hosts with "
                         "most failing endpoints' for a new host")
    if up is not None:
        hd, pe = _num(cur.get("hosts_down_endpoints")), _num(prev.get("hosts_down_endpoints")) if prev is not None else None
        notes.append(f"Hosts wholly down: {int(_num(cur.get('hosts_down')) or 0)} holding {int(hd or 0):,} endpoints"
                     + (f" ({int(hd - pe):+,} since {prev['date']})" if hd is not None and pe is not None else "")
                     + f"; overall resolving {(_num(cur.get('resolving_rate')) or 0):.1%}")

    # 3. curated endpoints: a new one not answering, or a new one due to retire (the sweep never retires them)
    for col, what in (("curated_not_ok", "Curated endpoints not answering"),
                      ("curated_due", "Curated endpoints failing long enough to retire")):
        n = _num(cur.get(col))
        if n is None:
            continue
        p = None
        if col in prev_rows.columns:
            known = prev_rows[col].dropna()
            p = float(known.iloc[-1]) if len(known) else None
        if n > (p or 0):
            fails.append(f"{what}: {int(n)} (was {int(p) if p is not None else 'not counted'}). Tobler names these "
                         "directly; see the list in this report")
        elif n:
            notes.append(f"{what}: {int(n)}, no change since the last run")

    # 4. notes only: cut at the time limit, and a big retirement night
    due, checked = _num(cur.get("services_due")) or 0, _num(cur.get("services_checked")) or 0
    if due and checked < due:
        notes.append(f"{int(due - checked):,} of {int(due):,} due services weren't checked (time limit); they stay due")
    na = _num(cur.get("services_not_asked")) or 0
    if na:
        notes.append(f"{int(na):,} services weren't asked (their hosts had stopped answering): last results kept, due tomorrow")
    wt = _num(cur.get("retire_waiting")) or 0
    if wt:
        notes.append(f"{int(wt):,} endpoints met the retirement rule on silence or a refusal and wait for a second look "
                     "from another network")
    rt = _num(cur.get("retired_today")) or 0
    if rt >= BIG_RETIRE_NIGHT:
        notes.append(f"{int(rt):,} endpoints retired today: look at which hosts before the next big night")
    return fails, notes


def files_rules(seeds: Path, monthly_env: Path, today: date) -> list[str]:
    """The monthly files refresh: each spec in files-monthly.env should have a data_date under FILES_MAX_AGE_DAYS."""
    if not seeds.exists() or not monthly_env.exists():
        return []
    specs = []
    for line in monthly_env.read_text().splitlines():
        if line.startswith("SPECS="):
            specs = [Path(s).stem for s in line.split("=", 1)[1].strip().strip('"').split()]
    recs = yaml.safe_load(seeds.read_text()) or []
    recs = recs.get("sources", []) if isinstance(recs, dict) else recs
    dates = {}
    for r in recs:
        for e in r.get("endpoints") or []:
            d = (e.get("info") or {}).get("data_date")
            if d:
                dates[r.get("id")] = max(str(d), dates.get(r.get("id"), ""))
    out = []
    for s in specs:
        d = dates.get(s)
        if not d:
            out.append(f"Hosted file {s}: no data_date in vocab/seeds/files.yaml")
        elif (today - date.fromisoformat(d[:10])).days > FILES_MAX_AGE_DAYS:
            out.append(f"Hosted file {s}: data from {d}, over {FILES_MAX_AGE_DAYS} days old. The monthly files "
                       "refresh (3rd of the month) didn't update it; see the files workflow's runs")
    return out


def refresh_rules(history: Path, today: date) -> tuple[list[str], list[str]]:
    """The quarterly curated refresh (atlas/curated_refresh.py): its last run should be under REFRESH_MAX_AGE_DAYS old.
    No history yet is a note, not a failure (before the first run)."""
    if not history.exists() or not history.stat().st_size:
        return [], ["Curated refresh: no run on results/curated-refresh yet"]
    h = pd.read_csv(history)
    if h.empty:
        return [], ["Curated refresh: history.csv is empty"]
    last = str(h["date"].iloc[-1])[:10]
    if (today - date.fromisoformat(last)).days > REFRESH_MAX_AGE_DAYS:
        return [f"Curated refresh: last run {last}, over {REFRESH_MAX_AGE_DAYS} days ago. The quarterly run (15th of "
                "Feb, May, Aug, Nov) was missed; push runs/curated-refresh.env"], []
    return [], []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--history", required=True)
    ap.add_argument("--osm-health", default="", help="JSON written by osm/health.py --json")
    ap.add_argument("--files-seeds", default="vocab/seeds/files.yaml")
    ap.add_argument("--files-monthly", default="runs/files-monthly.env")
    ap.add_argument("--refresh-history", default="", help="history.csv from results/curated-refresh")
    ap.add_argument("--out", required=True)
    ap.add_argument("--today", default="")
    a = ap.parse_args(argv)
    today = date.fromisoformat(a.today) if a.today else date.today()
    out = Path(a.out)

    hist = pd.read_csv(a.history) if Path(a.history).exists() else pd.DataFrame()
    fails, notes = sweep_rules(hist, today)
    if a.osm_health and Path(a.osm_health).exists():
        h = json.loads(Path(a.osm_health).read_text())
        fails += [f"OSM copy: {w}" for w in h.get("fail", [])]
        notes += [f"OSM copy: {w}" for w in h.get("note", [])]
    fails += files_rules(Path(a.files_seeds), Path(a.files_monthly), today)
    if a.refresh_history:
        f, n = refresh_rules(Path(a.refresh_history), today)
        fails, notes = fails + f, notes + n
    rf = out / "RETAG_FAILED"  # the sweep workflow writes it when tag_batch exits with an error
    if rf.exists():
        fails.append(f"Re-tagging: {rf.read_text().strip()}. The changed datasets keep their old tags until a "
                     "re-tag runs; see the sweep log")

    lines = ["## Checks", ""]
    lines += [f"- **FAIL: {f}**" for f in fails] + [f"- Note: {n}" for n in notes]
    if not fails and not notes:
        lines.append("- All checks passed")
    section = "\n".join(lines) + "\n\n"
    rep = out / "REPORT.md"
    if rep.exists():  # after the title line, so it's the first thing read
        head, _, rest = rep.read_text().partition("\n")
        rep.write_text(f"{head}\n\n{section}{rest.lstrip()}")
    if fails:
        (out / "ALERTS").write_text("\n".join(fails) + "\n")
    print(section)
    return 0


if __name__ == "__main__":
    sys.exit(main())
