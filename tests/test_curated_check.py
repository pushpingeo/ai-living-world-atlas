"""Curated record ids worked from the seeds alone (atlas/curated_check.py). Tobler names these ids directly, so a seed
edit that changes one (a moved layer, a reordered endpoint) should fail here, not after a publish."""
import re
from pathlib import Path

import yaml

from atlas.curated_check import expected_ids

ROOT = Path(__file__).resolve().parents[1]
# the seeds of the merged curated wave (runs/spike-curated.env)
CURATED = ["uk-protected", "uk-pack", "uk-ground", "uk-pollution", "uk-water-peat", "us-contamination", "nl-pollution",
           "au-pollution", "screening-zones", "values", "tobler-sources", "nl-pack", "au-pack"]


def _exp():
    return expected_ids([str(ROOT / "vocab/seeds" / f"{s}.yaml") for s in CURATED])


def test_every_record_has_one_unique_id():
    exp = _exp()
    assert len(exp) >= 269
    assert not [k for k, v in exp.items() if v is None]
    ids = list(exp.values())
    assert len(ids) == len(set(ids))


def test_pins_hold():
    exp = _exp()
    pins = yaml.safe_load((ROOT / "vocab/record_ids.yaml").read_text())
    for slug, rid in pins.items():
        if slug in exp:
            assert exp[slug] == rid, slug


def test_nl_pack_ids_match_the_reply_to_tobler():
    exp = _exp()
    reply = set(re.findall(r"\b[0-9a-f]{16}\b", (ROOT / "docs/nl-data-pack-reply-2026-11-30.md").read_text()))
    slugs = re.findall(r"^- kind: record\n  id: (\S+)", (ROOT / "vocab/seeds/nl-pack.yaml").read_text(), re.M)
    assert len(slugs) == 25
    assert [s for s in slugs if exp[s] not in reply] == []


def test_au_pack_keeps_the_crawled_ids():
    exp = _exp()
    pins = yaml.safe_load((ROOT / "vocab/record_ids.yaml").read_text())
    au = [k for k in exp if k.startswith("au-") and k in pins and k not in ("au-gbrmp-zoning",)]
    # the pack's 28 and, since 23 Dec 2026, Geofabric's streams (vocab/seeds/rivers.yaml)
    assert len([k for k in pins if k.startswith("au-")]) == 29
    assert exp["au-gbrmp-zoning"] == "541ead1d03884da2"
    assert all(exp[k] == pins[k] for k in au)
