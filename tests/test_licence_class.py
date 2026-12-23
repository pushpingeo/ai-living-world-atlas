"""licence_class (atlas/licences.py, standing step 4): one class per dataset by rule; unknown stays unknown."""
import pandas as pd
import pytest

from atlas import licences as L


@pytest.mark.parametrize("text, is_open, note, want", [
    ("Open Government Licence v3.0", True, "", "open"),
    ("https://creativecommons.org/licenses/by/4.0/", True, "", "open"),
    ("© State of Queensland 2023", True, "", "open"),  # the layer's own text said CC BY; the flag carries it
    ("https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/", False, "", "open"),
    ("http://dcat-ap.ch/vocabulary/licenses/terms_open", False, "", "open"),
    ("https://www.ons.gov.uk/methodology/geography/licences", False, "", "open"),
    ("http://dcat-ap.ch/vocabulary/licenses/terms_by_ask", False, "", "restricted"),
    ("unknown", True, L.US_FEDERAL + ". Credits: USGS", "open-inferred"),
    ("There are no usage constraints", True, "Read as public domain (US federal work).", "open-inferred"),
    ("This work is licensed under the Esri Master License Agreement.\nView Summary", False, "", "esri-mla"),
    ("Esri Master License Agreement. Data subject to: Open Government Licence - Canada", True, "", "esri-mla"),
    ("https://creativecommons.org/licenses/by-nc/4.0", False, "", "restricted"),
    ("Acceso libre. Prohibido el uso comercial y la descarga masiva", False, "", "restricted"),
    ("Die Nutzung ist nur für nicht kommerzielle Zwecke erlaubt.", False, "", "restricted"),
    ("Copyright 2021 St. Louis County. All rights reserved.", False, "", "restricted"),
    ("http://www.ordnancesurvey.co.uk/business-and-government/public-sector/mapping-agreements/inspire-licence.html", False, "", "restricted"),
    ("WDPA terms of use: commercial use needs UNEP-WCMC's written permission", False, "", "restricted"),
    ("no conditions apply | non", False, "", "stated"),
    ("NSTA Open User Licence", False, "", "stated"),
    ("The City makes no warranty as to accuracy.", False, "", "stated"),
    ("Custom (Active Acceptance)", False, "", "stated"),
    ("this data is freely distributable without permission from Eastern Division", False, "", "stated"),
    ("Re-use of content for commercial or non-commercial purposes is permitted free of charge", False, "", "stated"),
    # nothing about terms: unknown stays unknown
    ("", False, "", "unknown"), (None, False, None, "unknown"), (float("nan"), False, float("nan"), "unknown"),
    ("unknown", False, "", "unknown"), ("[]", False, "", "unknown"), ("License Not Specified", False, "", "unknown"),
    ("conditions unknown | otherRestrictions", False, "", "unknown"),
    ("http://standaarden.overheid.nl/owms/terms/licentieonbekend", False, "", "unknown"),
    ("King County", False, "", "unknown"), ("Department of Public Works", False, "", "unknown"),
    ("© State of Queensland (Department of Resources) 2023", False, "", "unknown"),
    ("Guilford County GIS, Greensboro, NC 27401", False, "", "unknown"),  # an address, not a non-commercial term
])
def test_class(text, is_open, note, want):
    assert L.licence_class(text, is_open, note)[0] == want


def test_classify_adds_and_never_changes():
    ds = pd.DataFrame({"licence": ["CC BY 4.0", None], "open_licence": [True, None], "licence_note": ["", None]}, index=[7, 9])
    before = ds.copy()
    out = L.classify(ds)
    assert list(out.index) == [7, 9] and list(out.licence_class) == ["open", "unknown"]
    assert set(out.licence_class) <= set(L.CLASSES)
    pd.testing.assert_frame_equal(ds, before)


def test_open_licence_follows_the_wider_rule():
    """recognise() (23 Dec 2026): the flag is set wherever the class is `open` by a named licence, and nowhere else."""
    ogl = "Open Government Licence v 3.0 You are free to: exploit the Information commercially and non-commercially"
    ds = pd.DataFrame({"licence": ["https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/", ogl, ogl, "CC BY-NC 4.0", "King County",
                                   "http://dcat-ap.ch/vocabulary/licenses/terms_by_ask", "© State of Queensland"],
                       "open_licence": [False, True, False, True, False, False, True]})
    out = L.recognise(ds)
    assert out.open_licence.tolist() == [True, True, True, False, False, False, True]


def test_partly_open_is_not_open():
    assert L.licence_class("https://www.ons.gov.uk/methodology/geography/licences", False, "Partly open: OGL v3, except ...")[0] == "stated"
