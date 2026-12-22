"""Each dataset's health from the liveness sweep's record (standing step 4, 22 Dec 2026).

What the sweep keeps: `state.parquet` holds one row per endpoint with its latest check only (status, first_fail, the
latest data check). The checks before that lived nowhere but in the nightly backups of the state, so the sweep now
carries `recent`, the last 30 days of checks for each endpoint: "261128+ 261205- 261212+" (day, + answered, - didn't).
A robots.txt refusal says nothing either way and isn't written. `backfill` builds the column once from the backups.

A resolving service is checked every 7 days, a failing one every 3, a curated one every night, so 30 days is about four
checks for most datasets. A share of four checks moves in steps of a quarter: read it as "missed some", not as an uptime.

Per dataset (`assess`), over its data endpoints (not landing pages, unless it has nothing else):
  health            failing   none of its endpoints answered at their last check
                    empty     it answers, but the last data check of every layer that has had one found no features
                    flaky     it answers now, but missed two or more check days in the window, and over a tenth of them
                              (one miss is noise, and so are two in the 25 of a record checked every night)
                    ok        answers
                    unknown   never checked, or robots.txt keeps the sweep out
  health_checks     days in the window on which any of its endpoints was checked
  health_ok_share   share of those days on which at least one answered; None with no checks
  failing_since     when health is failing: the day the last of its endpoints stopped answering
  empty_data        True where the last data checks found no features (kept apart, so a failing layer can say both)

python -m atlas.health backfill --state state.parquet --backups DIR --out state.parquet
python -m atlas.health report DATASETS.parquet --state state.parquet [--today 2026-12-22]
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

WINDOW_DAYS = 30
FLAKY_MISSES, FLAKY_SHARE = 2, 0.1
GOOD, BAD = {"ok", "unmatched"}, {"fail", "missing", "host-down"}  # as atlas/sweep.py's RESOLVING and FAILING
COLUMNS = ["health", "health_checks", "health_ok_share", "failing_since", "empty_data"]


def _s(v) -> str:
    return v if isinstance(v, str) else ""


def stamp(day: str, status: str) -> str | None:
    """One check as it is kept: "261222+". None for a status that says nothing (robots, unchecked)."""
    mark = "+" if status in GOOD else "-" if status in BAD else ""
    return day[2:4] + day[5:7] + day[8:10] + mark if mark else None


def add_check(recent, day: str, status: str) -> str:
    """`recent` with this check added and anything older than the window dropped. A second check on one day replaces
    the first."""
    new = stamp(day, status)
    first = (date.fromisoformat(day) - timedelta(days=WINDOW_DAYS - 1)).strftime("%y%m%d")
    kept = [c for c in _s(recent).split() if c[:6] >= first and not (new and c[:6] == new[:6])]
    return " ".join(kept + ([new] if new else []))


def backfill(state: pd.DataFrame, backups: list[Path]) -> pd.DataFrame:
    """`recent` for a state that has none, from dated backups (liveness-state-YYYY-MM-DD-*.parquet). A backup knows only
    each endpoint's latest check, so a check is read from the first backup whose last_checked is that day."""
    got: dict[str, dict[str, str]] = {}
    for f in sorted(backups):
        b = pd.read_parquet(f, columns=["uid", "status", "last_checked"])
        for u, s, d in zip(b["uid"], b["status"], b["last_checked"]):
            c = stamp(d, s) if isinstance(d, str) and len(d) >= 10 else None
            if c:
                got.setdefault(u, {})[c[:6]] = c
    last = state["last_checked"].dropna()
    first = (date.fromisoformat(max(last)[:10]) - timedelta(days=WINDOW_DAYS - 1)).strftime("%y%m%d")
    return state.assign(recent=[" ".join(c for d, c in sorted(got.get(u, {}).items()) if d >= first) for u in state["uid"]])


def assess(ds: pd.DataFrame, state: pd.DataFrame, today: str) -> pd.DataFrame:
    """One row per dataset (ds's index): COLUMNS. A state without `recent` gives a health from the latest checks alone."""
    first = (date.fromisoformat(today) - timedelta(days=WINDOW_DAYS - 1)).strftime("%y%m%d")
    n = len(state)
    col = lambda c: state[c] if c in state.columns else [None] * n
    st = {u: (s, _s(ff), _s(dc), _s(r)) for u, s, ff, dc, r in
          zip(state["uid"], state["status"], col("first_fail"), col("data_check"), col("recent"))}
    out = []
    for raw in ds["endpoints"]:
        eps = json.loads(raw) if isinstance(raw, str) and raw else []
        rows = [st[e["uid"]] for e in [e for e in eps if e.get("protocol") != "landing"] or eps if e.get("uid") in st]
        days: dict[str, bool] = {}
        for *_x, recent in rows:
            for c in recent.split():
                if c[:6] >= first:
                    days[c[:6]] = days.get(c[:6], False) or c[6:] == "+"
        misses = sum(not ok for ok in days.values())
        said = [r for r in rows if r[0] in GOOD or r[0] in BAD]
        data = {r[2] for r in rows if r[2] in ("ok", "empty")}
        empty = data == {"empty"}
        since = None
        if not said:
            h = "unknown"
        elif all(r[0] in BAD for r in said):
            h, since = "failing", max(r[1] for r in said)[:10] or None
        else:
            h = "empty" if empty else "flaky" if misses >= FLAKY_MISSES and misses > FLAKY_SHARE * len(days) else "ok"
        out.append((h, len(days), round(1 - misses / len(days), 2) if days else None, since, empty))
    a = pd.DataFrame(out, columns=COLUMNS, index=ds.index)
    a["failing_since"] = pd.Series([v if isinstance(v, str) else None for v in a["failing_since"]], index=a.index, dtype=object)
    a["health_ok_share"] = a["health_ok_share"].astype(float)
    return a


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backfill")
    b.add_argument("--state", required=True); b.add_argument("--backups", required=True); b.add_argument("--out", required=True)
    r = sub.add_parser("report")
    r.add_argument("datasets"); r.add_argument("--state", required=True); r.add_argument("--today", default="")
    a = ap.parse_args()
    st = pd.read_parquet(a.state)
    if a.cmd == "backfill":
        if "recent" in st.columns:
            print("the state already has its recent checks; nothing to do")
            return
        files = [f for f in Path(a.backups).glob("*.parquet") if re.search(r"\d{4}-\d\d-\d\d", f.name)]
        st = backfill(st, files)
        st.to_parquet(a.out, compression="zstd")
        n = st["recent"].str.count(r"[+-]")
        print(f"recent checks from {len(files)} backups: {int(n.sum()):,} checks on {int((n > 0).sum()):,} of {len(st):,} endpoints")
        return
    ds = pd.read_parquet(a.datasets, columns=["dataset_id", "country", "endpoints"])
    h = ds.join(assess(ds, st, a.today or date.today().isoformat()))
    c = h["country"].fillna("")
    print(pd.crosstab(h["health"], c.where(c.isin(["GB", "US", "AU", "NL"]), "other"), margins=True).to_string())
    print("\nchecks per dataset:", h["health_checks"].describe().round(1).to_dict())
    print("\nshare answered:\n" + pd.cut(h["health_ok_share"], [-1, 0, .5, .75, .99, 1]).value_counts(dropna=False).sort_index().to_string())
    print("\nempty data:", int(h["empty_data"].sum()))


if __name__ == "__main__":
    main()
