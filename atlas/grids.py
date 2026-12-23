"""World grids the atlas hosts so that one value can be read at a point: mobile coverage and travel time (Tobler's CAP
skill; Rob's yes, 2 Dec 2026). Each becomes a cloud-optimised GeoTIFF on R2, read a tile at a time by range request.
Workflow `grids`, run file runs/grids.env. Records: vocab/seeds/values.yaml.

  coverage   Koebe and others, Zenodo 21594337. The publisher ships one file per country and technology inside large
             zips; their members are stored uncompressed, so one year's files are copied out by range. All countries but
             Kosovo sit on one 30 arc-second grid, so they're placed on it whole-cell (nothing is resampled) and written as
             one world file per technology: whole percent in a byte, 255 where there's no value. The uncertainty bands are
             band 1 moved by a constant per country and technology, so they go in margins.json, not in the grid.
  travel     Nelson, figshare 7638134. Values untouched; the nodata value the README gives (65535) is set, and the file
             is retiled with overviews.

    python -m atlas.grids coverage OUT_DIR [--year 2024] [--only GBR,NLD]
    python -m atlas.grids travel OUT_DIR ports-1 cities-11 ...
Each writes its .tif files and a manifest.json (bytes, SHA-256, source, checks). A check that fails stops the build.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

CELL = 1 / 120  # 30 arc-seconds
WIDTH, HEIGHT = 43200, 21600
ZENODO = "https://zenodo.org/api/records/21594337/files/{}/content"
FIGSHARE = "https://api.figshare.com/v2/articles/7638134"
TECHS = ("2G", "3G", "4G")
# The one country whose file isn't on the shared grid (all 214 headers read, 23 Dec 2026): Kosovo's is 0.15 of a cell east
# and 0.05 south of it. It goes on the nearest whole cells, a shift of about 100 m and 45 m, and the manifest says so.
OFF_GRID = {"XKX": 0.2}
NODATA = 255
TRAVEL = {**{f"ports-{i}": f"travel_time_to_ports_{i}.tif" for i in range(1, 6)},
          **{f"cities-{i}": f"travel_time_to_cities_{i}.tif" for i in range(1, 13)}}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def world_origin(left: float, top: float) -> tuple[float, float]:
    """The world grid a country file's corner sits on: the same part-cell offset, starting at the first cell edge at or
    west of 180 W and at or north of 90 N."""
    fx, fy = ((left + 180) / CELL) % 1, ((90 - top) / CELL) % 1
    return -180 - (0 if fx < 1e-3 or fx > 1 - 1e-3 else 1 - fx) * CELL, 90 + (0 if fy < 1e-3 or fy > 1 - 1e-3 else 1 - fy) * CELL


def cell_offset(left: float, top: float, origin: tuple[float, float], tol: float = 0.02) -> tuple[int, int]:
    """(row, col) of a country file in the world grid. Raises if it isn't on whole cells (0.02 of a cell allowed)."""
    c, r = (left - origin[0]) / CELL, (origin[1] - top) / CELL
    if abs(c - round(c)) > tol or abs(r - round(r)) > tol:
        raise ValueError(f"not on the shared grid: col {c:.3f}, row {r:.3f}")
    return round(r), round(c)


def place(world, conflict: list, a, nodata: float, row: int, col: int) -> int:
    """Put one country's probabilities into the world grid as whole percent. A cell two countries both claim keeps the
    higher value and is counted in conflict[0]. Returns how many cells had a value."""
    import numpy as np

    v = (a != nodata) & np.isfinite(a)
    if v.any() and (a[v].min() < 0 or a[v].max() > 1.0001):
        raise ValueError(f"values outside 0 to 1: {a[v].min()} to {a[v].max()}")
    pct = np.where(v, np.rint(np.clip(np.where(v, a, 0), 0, 1) * 100), NODATA).astype("uint8")
    if row < 0 or col < 0 or row + a.shape[0] > world.shape[0] or col + a.shape[1] > world.shape[1]:
        # a file reaching past the world grid's edge may only do so with empty cells
        r0, c0 = max(0, -row), max(0, -col)
        r1, c1 = min(a.shape[0], world.shape[0] - row), min(a.shape[1], world.shape[1] - col)
        kept = np.zeros_like(v)
        kept[r0:r1, c0:c1] = True
        if (v & ~kept).any():
            raise ValueError("cells with values fall outside the world grid")
        pct, v, row, col = pct[r0:r1, c0:c1], v[r0:r1, c0:c1], row + r0, col + c0
    w = world[row:row + pct.shape[0], col:col + pct.shape[1]]
    both = v & (w != NODATA)
    conflict[0] += int(both.sum())
    w[...] = np.where(v & ~both, pct, np.where(both, np.maximum(w, pct), w))
    return int(v.sum())


def margins(a, lo, hi, nodata: float) -> dict:
    """How far the publisher's 5% and 95% bounds sit from the best estimate, where they aren't cut off at 0 or 1, and
    whether that distance is the same everywhere in the file."""
    import numpy as np

    v = a != nodata
    out = {}
    for name, d, ok in (("below", a - lo, v & (lo > 0)), ("above", hi - a, v & (hi < 1))):
        if ok.any():
            x = d[ok]
            out[name] = round(float(np.median(x)), 3)
            out["constant"] = out.get("constant", True) and float(x.max() - x.min()) < 0.001
        else:
            out[name] = None  # every bound in the file is cut off
    return out


def write_cog(src_path: Path, out: Path, **opts) -> None:
    import rasterio.shutil

    rasterio.shutil.copy(str(src_path), str(out), driver="COG", COMPRESS="DEFLATE", LEVEL="9", BLOCKSIZE="512",
                         PREDICTOR="YES", NUM_THREADS="ALL_CPUS", BIGTIFF="IF_SAFER", **opts)


def manifest(out: Path, head: dict, files: list) -> None:
    for f in files:
        p = out / f["path"]
        f.update(bytes=p.stat().st_size, sha256=sha256(p))
    m = {**head, "hosted_by": "AI Living World Atlas", "made": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
         "files": files}
    (out / "manifest.json").write_text(json.dumps(m, indent=1))
    print(json.dumps(m, indent=1))


def coverage(out: Path, year: int, only: set[str]) -> None:
    import csv
    from concurrent.futures import ThreadPoolExecutor
    from threading import Lock

    import numpy as np
    import rasterio
    import requests
    from rasterio.io import MemoryFile
    from rasterio.transform import from_origin
    from .peek import RangeFile

    rows = list(csv.DictReader(io.StringIO(requests.get(ZENODO.format("regions.csv"), timeout=120).text)))
    want = {r["iso3"]: r["archive"] for r in rows if not only or r["iso3"] in only}
    world = {t: np.full((HEIGHT, WIDTH), NODATA, dtype="uint8") for t in TECHS}
    conflict = {t: [0] for t in TECHS}
    # the shared grid's corner, from a UK file read 22 Dec 2026 (0.8501 of a cell in x, 0.05 in y)
    origin = world_origin(-180 + 20561.8501 * CELL, 90 - 3496.05 * CELL)
    countries, checks, lock = {}, [], Lock()

    def one(archive: str) -> None:
        zf = zipfile.ZipFile(RangeFile(ZENODO.format(archive), block=8 << 20))
        names = {}
        for n in zf.namelist():
            m = re.search(rf"(?:^|/)combined/(2G|3G|4G)/([A-Z]{{3}})_\1_{year}_v1\.tif$", n)
            if m:
                names[m.group(2), m.group(1)] = n
        for iso in sorted(i for i, a in want.items() if a == archive):
            for t in TECHS:
                if (iso, t) not in names:
                    raise SystemExit(f"{iso} {t} {year} isn't in {archive}")
                with MemoryFile(zf.read(names[iso, t])) as m, m.open() as d:  # the zip's CRC is checked on read
                    if d.crs.to_epsg() != 4326 or abs(d.transform.a - CELL) > 1e-9 or d.count != 3:
                        raise SystemExit(f"{iso} {t}: unexpected layout {d.crs} {d.transform} {d.count} bands")
                    a, lo, hi = d.read(1), d.read(2), d.read(3)
                    b, nd = d.bounds, d.nodatavals[0]
                row, col = cell_offset(b.left, b.top, origin, OFF_GRID.get(iso, 0.02))
                mar = margins(a, lo, hi, nd)
                with lock:
                    n = place(world[t], conflict[t], a, nd, row, col)
                    countries.setdefault(iso, {"cells": n})[t] = mar
                    if t == "4G" and n:  # one cell per country, read back from the finished file below
                        r, k = np.argwhere(a != nd)[n // 2]
                        checks.append((iso, origin[0] + (col + k + 0.5) * CELL, origin[1] - (row + r + 0.5) * CELL, float(a[r, k])))
        print(f"{archive}: done, {len(countries)} countries so far", flush=True)

    with ThreadPoolExecutor(3) as ex:  # three archives at once: Zenodo gives each connection 1 to 4 MB/s
        for f in [ex.submit(one, a) for a in sorted(set(want.values()))]:
            f.result()
    tr = from_origin(origin[0], origin[1], CELL, CELL)
    files = []
    for t in TECHS:
        tmp = out / f"_{t}.tif"
        with rasterio.open(tmp, "w", driver="GTiff", width=WIDTH, height=HEIGHT, count=1, dtype="uint8", crs="EPSG:4326",
                           transform=tr, nodata=NODATA, tiled=True, blockxsize=512, blockysize=512, compress="deflate") as d:
            d.write(world[t], 1)
            d.set_band_description(1, f"Probability of {t} coverage in {year}, percent (modelled)")
            d.update_tags(source="doi:10.5281/zenodo.21594337 v1, combined, band 1 (BMA mean probability)", licence="CC BY 4.0",
                          changes="countries placed on one world grid; probability rounded to whole percent")
        name = f"mobile-{t.lower()}-{year}.tif"
        write_cog(tmp, out / name, OVERVIEW_RESAMPLING="AVERAGE")
        tmp.unlink()
        files.append({"path": name, "technology": t, "cells_with_a_value": int((world[t] != NODATA).sum()),
                      "cells_two_countries_claim": conflict[t][0]})
        world[t] = None
    bad = []
    with rasterio.open(out / f"mobile-4g-{year}.tif") as d:
        for (iso, x, y, p), v in zip(checks, d.sample([(c[1], c[2]) for c in checks])):
            if abs(int(v[0]) - p * 100) > 0.51:
                bad.append(f"{iso} at {x:.4f},{y:.4f}: source {p:.4f}, grid {v[0]}")
    # a cell two countries claim keeps the higher value, so a few differences are possible only where there are any
    if bad and len(bad) > conflict["4G"][0]:
        raise SystemExit("read-back differs:\n" + "\n".join(bad))
    (out / "margins.json").write_text(json.dumps({
        "what": "How far the publisher's calibrated 5% and 95% bounds sit below and above the best estimate, as a probability "
                "(0 to 1), by country (ISO 3166-1 alpha-3) and technology. Bounds are cut off at 0 and 1; null where every "
                "bound in the country is cut off.",
        "source": "doi:10.5281/zenodo.21594337 v1, combined, bands 2 and 3", "year": year, "countries": dict(sorted(countries.items()))}, separators=(",", ":")))
    files.append({"path": "margins.json"})
    manifest(out, {
        "name": f"Mobile network coverage, {year}: probability of 2G, 3G and 4G coverage at about 1 km (modelled)",
        "source": {"doi": "10.5281/zenodo.21594337", "version": "v1 (29 Aug 2026)", "layer": "combined"},
        "licence": "CC BY 4.0",
        "attribution": "Koebe, T., Aidoo, T., El Chami, A., Kanso, A., Maurya, A., Sharma, P., Weber, I. and Kashyap, R. (2026), "
                       "A global mobile network coverage raster product at 1km resolution, 1999-2030, Zenodo, CC BY 4.0.",
        "changes": "Countries placed on one world grid without resampling (Kosovo, whose file is 0.15 of a cell off the shared "
                   "grid, on the nearest whole cells); probability rounded to whole percent (255 = no value).",
        "countries": len(countries), "read_back": f"{len(checks) - len(bad)} of {len(checks)} country cells equal the source",
    }, files)


def travel(out: Path, layers: list[str]) -> None:
    import rasterio
    import requests

    from .peek import POINTS

    art = requests.get(FIGSHARE, timeout=120).json()
    src = {f["name"]: f for f in art["files"]}
    files = []
    for key in layers:
        f = src[TRAVEL[key]]
        tmp = out / f"_{key}.tif"
        h = hashlib.md5()
        with requests.get(f["download_url"], stream=True, timeout=600) as r, open(tmp, "wb") as fh:
            r.raise_for_status()
            for b in r.iter_content(1 << 22):
                h.update(b)
                fh.write(b)
        if h.hexdigest() != f["computed_md5"]:
            raise SystemExit(f"{f['name']}: MD5 {h.hexdigest()}, figshare says {f['computed_md5']}")
        with rasterio.open(tmp, "r+") as d:
            if d.dtypes[0] != "uint16" or (d.width, d.height) != (43200, 17400):
                raise SystemExit(f"{f['name']}: unexpected layout {d.dtypes} {d.width} x {d.height}")
            d.nodata = 65535
            pts = [(x, y) for _, x, y in POINTS] + [(x + 0.5, y + 0.5) for x in range(-175, 180, 25) for y in range(-55, 80, 15)]
            before = [int(v[0]) for v in d.sample(pts)]
        name = f"travel-time-{key}-2015.tif"
        write_cog(tmp, out / name, OVERVIEW_RESAMPLING="AVERAGE")
        tmp.unlink()
        with rasterio.open(out / name) as d:
            after = [int(v[0]) for v in d.sample(pts)]
            if after != before or d.nodata != 65535:
                raise SystemExit(f"{name}: values differ from the source after conversion")
        at = {n: (None if v == 65535 else v) for (n, _, _), v in zip(POINTS, after)}
        print(name, at, flush=True)
        files.append({"path": name, "source_file": f["name"], "source_md5": f["computed_md5"], "minutes_at": at,
                      "points_compared_with_source": len(pts)})
    manifest(out, {
        "name": "Travel time to the nearest port and city in 2015, in minutes, at about 1 km (modelled)",
        "source": {"doi": "10.6084/m9.figshare.7638134", "version": f"v{art.get('version')}"},
        "licence": "CC BY 4.0",
        "attribution": "Nelson, A. (2019), Travel time to cities and ports in the year 2015, figshare, "
                       "doi:10.6084/m9.figshare.7638134.v4, CC BY 4.0.",
        "changes": "Values unchanged. Nodata (65535, from the publisher's README) set in the file; retiled as a "
                   "cloud-optimised GeoTIFF with overviews.",
    }, files)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["coverage", "travel"])
    ap.add_argument("out")
    ap.add_argument("layers", nargs="*")
    ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.what == "coverage":
        coverage(out, a.year, {x for x in a.only.split(",") if x})
    else:
        travel(out, a.layers or [*(f"ports-{i}" for i in range(1, 6)), "cities-11", "cities-12"])


if __name__ == "__main__":
    main()
