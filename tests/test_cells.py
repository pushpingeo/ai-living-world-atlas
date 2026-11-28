"""The search's cell keys are written twice: atlas/api_data.py makes them for every dataset, and the Worker
(worker/src/index.js, cellSelect) works out which keys to read for a search area. If the two drift, searches silently
miss datasets. This runs both on the same extents and areas and checks:

  1. both sides put an extent at the same level, in the same cells;
  2. a dataset whose extent meets a search area is always found by the SQL the Worker writes for that area.

Needs node (any recent version); nothing is installed.
"""
import json
import math
import random
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from atlas.api_data import cell_keys, cell_level

HERE = Path(__file__).resolve().parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node isn't installed")


def clamp(b):
    x0, y0, x1, y1 = b
    return [max(-180.0, min(180.0, x0)), max(-90.0, min(90.0, y0)), max(-180.0, min(180.0, x1)), max(-90.0, min(90.0, y1))]


def box(rng, size):
    w, h = rng.uniform(0, size), rng.uniform(0, size / 2)
    x, y = rng.uniform(-180, 180 - w), rng.uniform(-90, 90 - h)
    return [x, y, x + w, y + h]


def make_cases():
    rng = random.Random(20261128)
    cases = []
    # extents and areas of every size, each area placed so it meets the extent about half the time
    for i in range(3000):
        ds = box(rng, 10 ** rng.uniform(-4, 2.5))
        if i % 2:
            cx, cy = rng.uniform(ds[0], ds[2]), rng.uniform(ds[1], ds[3])
            s = 10 ** rng.uniform(-4, 2)
            area = clamp([cx - rng.uniform(0, s), cy - rng.uniform(0, s / 2), cx + rng.uniform(0, s), cy + rng.uniform(0, s / 2)])
        else:
            area = box(rng, 10 ** rng.uniform(-4, 2))
        cases.append({"ds": ds, "area": area, "home": rng.choice(["GB", "US", "", "NL", "AU"]), "concept": rng.choice([None, "road", "protected-area"])})
    # the awkward ones: points, the whole world, the poles and the date line, extents on cell edges, areas that only touch
    edges = [[-180, -90, 180, 90], [0, 0, 0, 0], [180, 90, 180, 90], [-180, -90, -180, -90], [179.9, 89.9, 180, 90],
             [-3.6, 55.97, -3.6, 55.97], [0, 0, 45, 22.5], [-0.0001, -0.0001, 0.0001, 0.0001], [-180, 0, -135, 22.5],
             [-200, -100, 200, 100], [-5.625, 50.625, 0, 53.4375]]
    for ds in edges:
        d = clamp(ds)
        for area in ([d[0], d[1], d[2], d[3]], [d[2], d[3], min(d[2] + 1, 180), min(d[3] + 1, 90)],
                     [max(d[0] - 1, -180), max(d[1] - 1, -90), d[0], d[1]], [-180, -90, 180, 90], [d[0], d[1], d[0], d[1]]):
            cases.append({"ds": ds, "area": area, "home": "GB", "concept": None})
    return cases


@pytest.fixture(scope="module")
def both():
    cases = make_cases()
    out = subprocess.run(["node", str(HERE / "cells_driver.mjs")], input=json.dumps(cases), capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return cases, json.loads(out.stdout)


def test_python_and_the_worker_put_an_extent_in_the_same_cells(both):
    cases, js = both
    for c, j in zip(cases, js):
        d = clamp(c["ds"])
        assert cell_level(*d) == j["level"], c
        mine = sorted(k.split(":", 1)[1] for k in cell_keys(*c["ds"], "GB", []))
        assert mine == sorted(j["cells"]), c


def found(keys, stored_box, sql):
    """Would the Worker's SQL return a dataset with these keys and this stored extent? (What SQLite would do, in Python.)"""
    m = re.search(r"key IN \((.*?)\)", sql)
    exact = set(re.findall(r"'((?:[^']|'')*)'", m.group(1)))
    ranges = re.findall(r"\(key >= '([^']*)' AND key < '([^']*)'\)", sql)
    by_key = any(k in exact or any(lo <= k < hi for lo, hi in ranges) for k in keys)
    b = re.search(r"x0 <= (\S+) AND x1 >= (\S+) AND y0 <= (\S+) AND y1 >= (\S+)", sql)
    ax1, ax0, ay1, ay0 = map(float, b.groups())
    x0, y0, x1, y1 = stored_box
    return by_key and x0 <= ax1 and x1 >= ax0 and y0 <= ay1 and y1 >= ay0


def test_a_dataset_that_meets_the_search_area_is_always_found(both):
    cases, js = both
    met = 0
    for c, j in zip(cases, js):
        d, a = clamp(c["ds"]), c["area"]
        if not (d[0] <= a[2] and d[2] >= a[0] and d[1] <= a[3] and d[3] >= a[1]):
            continue
        met += 1
        concepts = [c["concept"]] if c["concept"] else []
        keys = [k for k in cell_keys(*c["ds"], c["home"], concepts) if k.startswith("c:") == bool(c["concept"])]
        # the extent as api_data.py stores it beside each key: rounded outwards to 0.001 degrees
        stored = [math.floor(d[0] * 1000) / 1000, math.floor(d[1] * 1000) / 1000, math.ceil(d[2] * 1000) / 1000, math.ceil(d[3] * 1000) / 1000]
        assert found(keys, stored, j["sql"]), c
    assert met > 1500  # the cases really do exercise the rule


def test_another_countrys_or_concepts_keys_are_not_read(both):
    cases, js = both
    c, j = cases[1], js[1]
    other_home = cell_keys(*c["ds"], "ZZ", [])
    assert not found(other_home, [-180, -90, 180, 90], j["sql"])
