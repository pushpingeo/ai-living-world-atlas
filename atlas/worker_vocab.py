"""The Worker's copies of our controlled lists: worker/src/vocab.json (what the `vocabulary` tool answers and the enums in
find_datasets' inputs) and worker/src/country_areas.json. A Worker can't read YAML from the repo, so it carries copies.

vocab.json was written by hand on 15 Nov 2026 with nothing to say so, and went stale on 24 Nov when concepts.yaml gained six
concepts and reworded four: the `vocabulary` tool didn't list them until 23 Dec. Now it is made here, never edited:

    python -m atlas.worker_vocab            writes both files
    python -m atlas.worker_vocab --check    fails if either is out of date (tests/test_worker_vocab.py does the same)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import yaml

from .datasets import ROLE_PREF
from .resolution import DETAIL_BANDS

ROOT = Path(__file__).resolve().parent.parent
VOCAB, SRC = ROOT / "vocab", ROOT / "worker" / "src"
# What an endpoint can do. Set in several places (atlas/endpoints.py, sampling.py, the seeds), so the list lives here.
CAPABILITIES = ["query", "download", "render", "tiles", "feature-info", "pixels", "catalog", "raster-functions", "time",
                "multidimensional", "sample", "cloud"]


def vocab() -> dict:
    concepts = yaml.safe_load((VOCAB / "concepts.yaml").read_text())
    return {
        "themes": yaml.safe_load((VOCAB / "themes.yaml").read_text())["iso_topic_categories"],
        "concepts": {k: {"theme": c["theme"], "definition": c["def"]} for k, c in concepts.items()},
        "detail_levels": {label: m for m, label, _ in DETAIL_BANDS if math.isfinite(m)},
        "roles": sorted(ROLE_PREF, key=lambda r: r != "data"),
        "capabilities": CAPABILITIES,
    }


def files() -> dict[Path, str]:
    return {SRC / "vocab.json": json.dumps(vocab(), indent=1, ensure_ascii=False) + "\n",
            SRC / "country_areas.json": (VOCAB / "country_areas.geojson").read_text()}


def main():
    check = "--check" in sys.argv[1:]
    stale = [p for p, text in files().items() if not p.exists() or json.loads(p.read_text()) != json.loads(text)]
    for p in stale:
        if not check:
            p.write_text(files()[p])
        print(f"{p.relative_to(ROOT)}: {'out of date: run python -m atlas.worker_vocab' if check else 'written'}")
    if check and stale:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
