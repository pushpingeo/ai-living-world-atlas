"""Curated titles are hand-written: the junk-title patterns must not fail them (5 Dec 2026)."""
from atlas.quality import score

BASE = {"title": "Copy of the register of sites", "abstract": "x" * 250, "licence_text": "Open Government Licence v3.0",
        "keywords": ["a"], "bbox": [0, 0, 1, 1], "check_status": "ok", "publisher_type": "central-gov",
        "service_url": "https://example.gov.uk/arcgis/rest/services/x/MapServer"}


def test_crawled_title_with_copy_of_is_flagged():
    r = score(dict(BASE, discovered_via="arcgis"))
    assert "test-or-draft" in r["q_flags"] and not r["q_pass"]


def test_curated_title_with_copy_of_is_not_flagged():
    r = score(dict(BASE, discovered_via="curated"))
    assert r["q_flags"] == [] and r["q_pass"]
