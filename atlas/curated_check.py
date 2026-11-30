"""Check a curated wave's results against the ids its seeds should give (30 Nov 2026, for the merged curated run).

Works the expected record id of every curated record from the seed files alone (no network: the same layers and
atlas.datasets.record_id the crawl uses), then, given the wave's datasets.parquet, lists records missing or not passing
and any passing curated dataset the seeds don't account for.

  python -m atlas.curated_check SEED.yaml [SEED.yaml ...]                        # expected ids only
  python -m atlas.curated_check --datasets datasets.parquet SEED.yaml [...]      # compare with a run's results
Exits 1 if a record is missing or not passing.
"""
from __future__ import annotations

import argparse
import sys

import pandas as pd

from . import records
from .datasets import record_id
from .seeds import empty_targets, load_curated, merge_targets


def expected_ids(seeds: list[str]) -> dict[str, str | None]:
    t = empty_targets()
    for s in seeds:
        t = merge_targets(t, load_curated(s))
    df = pd.DataFrame([L.to_row() for L in records.to_layers(t["records"])])
    df["slug"] = df["layer_name"].astype(str).str.split(":").str[0]
    return {slug: record_id(g) for slug, g in df.groupby("slug", sort=True)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("seeds", nargs="+")
    ap.add_argument("--datasets", help="the wave's datasets.parquet")
    a = ap.parse_args(argv)
    exp = expected_ids(a.seeds)
    none = sorted(k for k, v in exp.items() if v is None)
    print(f"{len(exp)} curated records in {len(a.seeds)} seed files; without an id: {len(none)} {none or ''}")
    if not a.datasets:
        for k, v in exp.items():
            print(f"{v}  {k}")
        return 1 if none else 0
    ds = pd.read_parquet(a.datasets, columns=["dataset_id", "title", "q_pass"])
    passing = set(ds.loc[ds["q_pass"].astype(bool), "dataset_id"])
    present = set(ds["dataset_id"])
    missing = sorted(k for k, v in exp.items() if v not in present)
    failing = sorted(k for k, v in exp.items() if v in present and v not in passing)
    extra = sorted(passing - set(exp.values()))
    print(f"present {len(exp) - len(missing)}, passing {len(exp) - len(missing) - len(failing)}")
    for k in missing:
        print(f"MISSING  {exp[k]}  {k}")
    for k in failing:
        print(f"FAILING  {exp[k]}  {k}")
    for d in extra:
        print(f"EXTRA    {d}  {ds.loc[ds['dataset_id'] == d, 'title'].iloc[0]}")
    return 1 if (missing or failing or none) else 0


if __name__ == "__main__":
    sys.exit(main())
