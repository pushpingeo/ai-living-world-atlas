"""Curated record ids: a record keeps its id when a publisher moves its layer (vocab/record_ids.yaml).

Run: python -m pytest tests
"""
from pathlib import Path

import pandas as pd
import pytest
import yaml

from atlas import datasets
from atlas.record import norm_url, uid

ROOT = Path(__file__).resolve().parent.parent
SAC = "https://services.arcgis.com/JJzESW51TqeY9uat/arcgis/rest/services/Special_Areas_of_Conservation_England/FeatureServer"


def group(slug, urls, protocol="arcgis-featureserver"):
    names = [f"{slug}:{i}" for i in range(len(urls))]
    return pd.DataFrame({"layer_name": names, "uid": [uid(norm_url(u), n) for u, n in zip(urls, names)],
                         "service_type": [protocol] * len(urls), "discovered_via": ["curated"] * len(urls)})


def test_pinned_record_keeps_its_id_after_the_layer_moved():
    g = group("uk-ne-sac", [SAC + "/1", "https://naturalengland-defra.opendata.arcgis.com/datasets/x"])
    assert g["uid"].iloc[0] != "a9cad137cd6e2466"  # the new address alone would give a new id
    assert datasets.record_id(g) == "a9cad137cd6e2466"


def test_the_pin_is_the_id_the_old_address_gave():
    """The pinned id must be the one published before the move, or Tobler's checks would break anyway."""
    assert uid(norm_url(SAC + "/0"), "uk-ne-sac:0") == datasets.PINNED_IDS["uk-ne-sac"]


def test_unpinned_record_takes_its_first_endpoint():
    g = group("uk-ne-spa", ["https://example.org/FeatureServer/0", "https://example.org/landing"])
    assert datasets.record_id(g) == g["uid"].iloc[0]


def test_every_pin_names_a_curated_record():
    slugs = set()
    for f in (ROOT / "vocab" / "seeds").glob("*.yaml"):
        for s in (yaml.safe_load(f.read_text()) or {}).get("sources") or []:
            if s.get("kind") == "record":
                slugs.add(s["id"])
    assert set(datasets.PINNED_IDS) <= slugs


def test_pin_file_is_checked(tmp_path):
    p = tmp_path / "ids.yaml"
    p.write_text("a: nothex\n")
    with pytest.raises(ValueError):
        datasets.pinned_ids(p)
    p.write_text("a: a9cad137cd6e2466\nb: a9cad137cd6e2466\n")
    with pytest.raises(ValueError):
        datasets.pinned_ids(p)
    assert datasets.pinned_ids(tmp_path / "none.yaml") == {}
