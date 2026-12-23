"""What the search database needs to rank by standing (step 5, 23 Dec 2026; design claude/atlas-standing-design-2026-12-16.md
in the claude.ai project). The ranking itself is in the Worker (worker/src/index.js, STANDING and standingScore).

NOT loaded yet: atlas/api_data.py writes these columns only with --standing, which deploy-mcp doesn't pass. Passing it is
step 6 (one full reload of D1, Rob's go first). Until then the Worker answers rank: "standing" in the usual order and says so.

Columns, one row per dataset:
  authority      the publisher's level (atlas/authority.py)
  auth_for       of the dataset's own concepts, those its publisher is the authority for (vocab/body_concepts.yaml): a listed
                 body's subjects, a state body's where the subject is the states', a council's where it is councils'. ",flood-risk," style, like `concepts`
  trust, edition, lclass, health, failing_since   as published (combine.py add_standing)
  views          ArcGIS Online views, where an item was found (atlas/views.py); NULL is not known, never zero
  views_pct      its place among the counted datasets of its country, 0 to 1 in steps of 0.1: a finer figure would rewrite
                 most counted rows every night for a nudge of half a per cent
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
SUBJECTS = ROOT / "vocab" / "body_concepts.yaml"
COLUMNS = {"authority": "TEXT", "auth_for": "TEXT", "trust": "TEXT", "edition": "TEXT", "lclass": "TEXT", "health": "TEXT",
           "failing_since": "TEXT", "views": "INTEGER", "views_pct": "REAL"}
TOP = {"national-authority", "international-authority"}


def subjects(path: Path = SUBJECTS) -> dict:
    d = yaml.safe_load(path.read_text())
    return {"bodies": {k: set(v) for k, v in d["bodies"].items()}, "uncredited": set(d["uncredited"]),
            "states": {k: set(v) for k, v in d["states"].items()}, "local": {k: set(v) for k, v in d["local"].items()}}


def auth_for(level, body, country, concepts, subj: dict) -> list[str]:
    """The dataset's concepts its publisher is the authority for, in the dataset's order."""
    if level in TOP:
        mine = subj["bodies"].get(body, set()) if isinstance(body, str) else subj["uncredited"]
    elif level == "regional":
        mine = subj["states"].get(country, set())
    elif level == "local":
        mine = subj["local"]["any"] | subj["local"].get(country, set())
    else:
        return []
    return [c for c in dict.fromkeys(concepts) if c in mine]


def views_pct(country: pd.Series, views: pd.Series) -> pd.Series:
    return (views.groupby(country.fillna("")).rank(pct=True) * 10).round() / 10


def columns(ds: pd.DataFrame, concepts: dict, views: pd.DataFrame | None = None) -> dict:
    """{dataset_id: values in COLUMNS' order}. ds: datasets.parquet with the published standing fields; concepts:
    {dataset_id: [concept ids]}."""
    import contextlib
    import io

    from . import authority

    with contextlib.redirect_stdout(io.StringIO()):
        judged = authority.correct_publishers(ds[["dataset_id", "publisher", "publisher_type", "country", "endpoints"]])
    body = authority.assess(judged)["authority_body"].tolist()
    subj = subjects()
    got = dict(zip(views["dataset_id"], views["views"])) if views is not None else {}
    v = ds["dataset_id"].map(got).astype("float")
    pct = views_pct(ds["country"], v)
    txt = lambda x: x if isinstance(x, str) and x else None
    out = {}
    for i, lvl, b, c, tr, ed, lc, he, fs, n, p in zip(ds["dataset_id"], ds["authority"], body, ds["country"], ds["trust"], ds["edition"],
                                                      ds["licence_class"], ds["health"], ds["failing_since"], v, pct):
        af = auth_for(lvl, b, c, concepts.get(i, []), subj)
        out[i] = [txt(lvl), "," + ",".join(af) + "," if af else "", txt(tr), txt(ed), txt(lc), txt(he), txt(fs),
                  None if n != n else int(n), None if p != p else float(p)]
    return out
