"""The curated register: one row per curated record (queue item 3, 29 Nov 2026).

Curated records are spread over 11 small waves; this puts them in one table so they can be looked after as one tier:
which record, where, what topic, which Tobler checks point at it, how complete it is, its licence, and what the last
sweep saw (status, last feature count from the rotating data check).

    python -m atlas.curated_register --seeds vocab/seeds --datasets DIR_OF_WAVE_PARQUETS \
        [--state state.parquet] [--checks tobler/catalogue/checks.json] [--refresh snapshot.json] --out register.csv

Inputs are read-only: wave datasets.parquet files (results/spike-<wave>), the liveness state (results/liveness), and
Tobler's public catalogue/checks.json for the check ids (its sources[].atlas_id), and the quarterly curated refresh's
snapshot (results/curated-refresh) for the date each record's licence text was last read. Licence text is the seed's, before
vocab/licence_overrides.yaml is applied at publish, so `licence_open` is the wave's own judgement.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import pandas as pd
import yaml

from .datasets import CURATED_LAYER

COLS = ["record_id", "seed_id", "seed_file", "title", "publisher", "country", "nation", "topics", "tobler_checks",
        "completeness", "completeness_note", "licence_open", "licence", "protocols", "status", "last_ok", "last_count",
        "data_date", "licence_read"]


def seed_records(seeds_dir: str) -> list[dict]:
    out = []
    for f in sorted(Path(seeds_dir).glob("*.yaml")):
        d = yaml.safe_load(f.read_text()) or {}
        recs = d if isinstance(d, list) else [r for v in d.values() if isinstance(v, list) for r in v]
        for r in recs:
            if isinstance(r, dict) and r.get("kind") == "record" and r.get("id"):
                out.append({**r, "_file": f.name})
    return out


def slug_to_dataset(datasets_dir: str) -> tuple[dict, dict]:
    """seed id -> dataset id, and dataset id -> its row, from the waves' datasets.parquet files."""
    ids, rows = {}, {}
    for f in sorted(Path(datasets_dir).glob("*.parquet")):
        d = pd.read_parquet(f, columns=["dataset_id", "licence", "open_licence", "endpoints"])
        for r in d.itertuples():
            for e in json.loads(r.endpoints):
                m = CURATED_LAYER.match(str(e.get("layer_name") or ""))
                if m:
                    ids.setdefault(m.group(1), r.dataset_id)
            rows[r.dataset_id] = r
    return ids, rows


def checks_by_atlas_id(path: str | None) -> dict[str, list[str]]:
    if not path or not Path(path).exists():
        return {}
    c = json.loads(Path(path).read_text())
    out = defaultdict(set)
    for ch in c.get("checks", []):
        for s in ch.get("sources", []) or []:
            if s.get("atlas_id"):
                out[s["atlas_id"]].add(ch["id"])
    return {k: sorted(v) for k, v in out.items()}


def state_summary(path: str | None) -> dict[str, dict]:
    """dataset id -> worst status over its non-landing endpoints, latest last_ok, last count seen."""
    if not path or not Path(path).exists():
        return {}
    s = pd.read_parquet(path, columns=["dataset_id", "protocol", "status", "last_ok", "data_detail"])
    s = s[s["protocol"] != "landing"]
    rank = {"ok": 0, "robots": 1, "unchecked": 1, "unmatched": 2, "fail": 3, "host-down": 3, "missing": 4}
    out = {}
    for did, g in s.groupby("dataset_id"):
        st = max(g["status"].fillna("unchecked"), key=lambda x: rank.get(x, 2))
        counts = [m.group(1) for d in g["data_detail"].dropna() if (m := re.search(r"count=(\d+)", str(d)))]
        out[did] = {"status": st, "last_ok": max((x for x in g["last_ok"].dropna()), default=""),
                    "last_count": counts[0] if counts else ""}
    return out


def licence_reads(path: str | None) -> dict[str, str]:
    """seed id -> the latest date its licence text was read (atlas/curated_refresh.py snapshot). A missing or empty
    file (no refresh run yet) gives no dates."""
    if not path or not Path(path).exists() or not Path(path).stat().st_size:
        return {}
    out = {}
    for s in json.loads(Path(path).read_text()):
        if s.get("licence_read"):
            out[s["record"]] = max(out.get(s["record"], ""), s["licence_read"])
    return out


def build(seeds_dir, datasets_dir, state=None, checks=None, refresh=None) -> pd.DataFrame:
    ids, rows = slug_to_dataset(datasets_dir)
    chk, st, lr = checks_by_atlas_id(checks), state_summary(state), licence_reads(refresh)
    out = []
    for r in seed_records(seeds_dir):
        did = ids.get(r["id"], "")
        info = next((e.get("info") or {} for e in r.get("endpoints") or [] if e.get("protocol") != "landing"), {})
        ds = rows.get(did)
        s = st.get(did, {})
        out.append({
            "record_id": did, "seed_id": r["id"], "seed_file": r["_file"], "title": r.get("title", ""),
            "publisher": r.get("publisher", ""), "country": r.get("country", ""), "nation": info.get("nation", ""),
            "topics": ";".join(r.get("concepts_hint") or []), "tobler_checks": ";".join(chk.get(did, [])),
            "completeness": info.get("completeness", ""), "completeness_note": info.get("completeness_note", ""),
            "licence_open": "" if ds is None else bool(ds.open_licence),
            "licence": " ".join(str(r.get("licence") or "").split())[:200],
            "protocols": ";".join(sorted({e["protocol"] for e in r.get("endpoints") or []})),
            "status": s.get("status", "not in these waves" if not did else ""), "last_ok": s.get("last_ok", ""),
            "last_count": s.get("last_count", ""), "data_date": info.get("data_date", ""),
            "licence_read": lr.get(r["id"], ""),
        })
    return pd.DataFrame(out, columns=COLS).sort_values(["country", "seed_file", "seed_id"]).reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="vocab/seeds")
    ap.add_argument("--datasets", required=True, help="folder of curated waves' datasets.parquet")
    ap.add_argument("--state")
    ap.add_argument("--checks")
    ap.add_argument("--refresh", help="the curated refresh's snapshot.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    df = build(a.seeds, a.datasets, a.state, a.checks, a.refresh)
    df.to_csv(a.out, index=False)
    print(f"{len(df)} curated records; {(df.record_id == '').sum()} not in these waves; "
          f"{(df.tobler_checks != '').sum()} used by a Tobler check; status: {df.status.value_counts().to_dict()}")


if __name__ == "__main__":
    main()
