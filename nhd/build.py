"""USGS's National Hydrography Dataset flowlines, one state GeoPackage into one FlatGeobuf, 24 Dec 2026.

NHD's flow code says whether a stream is perennial, intermittent or ephemeral; 3DHP, which replaced it, dropped the code
(docs/spikes/rivers-probe-2026-12-23.md). Laid out like the OpenStreetMap copy (osm/build.py): one file per extract with a
packed Hilbert R-tree, read by range request.

- Coordinates are the publisher's own, NAD 83 (EPSG:4269), not transformed or rounded; only the Z and M values go
  (Z is 0, or at most 1.2 m in New York's; M is a linear reference). The file's header says EPSG:4269.
- Every flowline is kept, whatever its code: a reader leaves out pipelines or coastline by fcode.
- wbarea_fcode is the fcode of the polygon a line runs through (NHDArea, else NHDWaterbody), by the publisher's own key
  (wbarea_permanent_identifier). A wide river's centre line is an "Artificial Path" (55800), which has no flow class;
  the river polygon has one.

    python3 nhd/build.py --gpkg NHD_H_Maine_State_GPKG.gpkg --state us/maine --out out/us/maine
"""
import argparse
import json
import os
import resource
import time
import warnings
from datetime import datetime, timezone

CRS = "EPSG:4269"
COLS = ["permanent_identifier", "gnis_name", "fcode", "wbarea_permanent_identifier"]
BATCH = 100_000


def horizontal(crs):
    """The horizontal part of a CRS as "EPSG:<code>". New York's file, reissued in September 2026, is NAD 83 with NAVD 88
    heights (a compound CRS); the others are plain NAD 83. The longitudes and latitudes are on the same system."""
    import pyproj
    c = pyproj.CRS.from_user_input(crs)
    c = c.sub_crs_list[0] if c.sub_crs_list else c
    return f"EPSG:{c.to_epsg()}"


def area_codes(gpkg):
    """{permanent_identifier: fcode} for the polygons a line can run through."""
    import pyogrio
    out = {}
    for layer in ("NHDWaterbody", "NHDArea"):  # NHDArea last: it wins if an id were ever in both
        a = pyogrio.read_dataframe(gpkg, layer=layer, read_geometry=False, columns=["permanent_identifier", "fcode"])
        out.update(zip(a.permanent_identifier, a.fcode.astype(int)))
    return out


def coverage(gpkg):
    """The ground the file holds: its HUC8 subbasins, in stored coordinates. State files are cut by subbasin, not by the
    state line, so they reach past it."""
    import pyogrio
    import shapely
    h = pyogrio.read_dataframe(gpkg, layer="WBDHU8", columns=[])
    return no_slivers(shapely.union_all(shapely.make_valid(shapely.force_2d(h.geometry.values))))


def no_slivers(geom, under=1e-5):
    """The same ground without the rounding gaps between neighbouring subbasins (Maine's union had 3,565, all of a few square
    metres). Shrinking the outline by 1.4 km would turn each into a hole of 4 km2 or more, one into 1,167 km2 of false
    "not covered". `under` is in square degrees, about 0.1 km2; a real gap is bigger and stays."""
    import shapely
    parts = [shapely.Polygon(p.exterior, [r for r in p.interiors if shapely.Polygon(r).area >= under]) for p in getattr(geom, "geoms", [geom])]
    return shapely.union_all([p for p in parts if p.area >= under])


def build(gpkg, state, out_dir, log=print):
    import numpy as np
    import pyarrow as pa
    import pyogrio
    import shapely
    warnings.filterwarnings("ignore", message="Measured")
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    codes = area_codes(gpkg)
    schema = pa.schema([("permanent_identifier", pa.string()), ("gnis_name", pa.string()), ("fcode", pa.int32()),
                        ("wbarea_fcode", pa.int32()), ("geometry", pa.binary())])
    st = {"state": state, "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "crs": CRS,
          "features": 0, "named": 0, "vertices": 0, "dropped_no_geometry": 0, "area_key_not_found": 0, "fcodes": {}, "wbarea_fcodes": {}, "path_codes": {}}
    want = pyogrio.read_info(gpkg, layer="NHDFlowline")
    assert horizontal(want["crs"]) == CRS, want["crs"]
    st["source_crs"] = want["crs"] if want["crs"] == CRS else "EPSG:4269 with NAVD 88 heights (heights dropped)"

    def batches():
        with pyogrio.open_arrow(gpkg, layer="NHDFlowline", columns=COLS, batch_size=BATCH, use_pyarrow=True) as (meta, reader):
            g = meta["geometry_name"] or "wkb_geometry"
            for b in reader:
                geom = shapely.force_2d(shapely.from_wkb(b.column(g).to_numpy(zero_copy_only=False)))
                one = shapely.get_num_geometries(geom) == 1
                geom[one] = shapely.get_geometry(geom[one], 0)
                ok = ~(shapely.is_missing(geom) | shapely.is_empty(geom))
                st["dropped_no_geometry"] += int((~ok).sum())
                names = [n.strip() if n and n.strip() else None for n in b.column("gnis_name").to_pylist()]
                fc = b.column("fcode").to_pylist()
                keys = b.column("wbarea_permanent_identifier").to_pylist()
                wb = [codes.get(k) if k else None for k in keys]
                st["area_key_not_found"] += sum(1 for k, w in zip(keys, wb) if k and w is None)
                keep = pa.array(ok)
                t = pa.record_batch([b.column("permanent_identifier").cast(pa.string()), pa.array(names, pa.string()), pa.array(fc, pa.int32()),
                                     pa.array(wb, pa.int32()), pa.array(shapely.to_wkb(geom), pa.binary())], schema=schema).filter(keep)
                st["features"] += t.num_rows
                st["named"] += t.num_rows - t.column("gnis_name").null_count
                st["vertices"] += int(shapely.get_num_coordinates(geom).sum())
                own, area = t.column("fcode").to_pylist(), t.column("wbarea_fcode").to_pylist()
                on_path = [w for f, w in zip(own, area) if f == 55800]  # path_codes: what artificial paths run through
                for vals, into in ((own, "fcodes"), (area, "wbarea_fcodes"), (on_path, "path_codes")):
                    v, n = np.unique(np.array([x for x in vals if x is not None], dtype=int), return_counts=True)
                    for a, c in zip(v, n):
                        st[into][str(a)] = st[into].get(str(a), 0) + int(c)
                yield t

    fgb = os.path.join(out_dir, "flowlines.fgb")
    if os.path.exists(fgb):
        os.remove(fgb)
    pyogrio.write_arrow(pa.RecordBatchReader.from_batches(schema, batches()), fgb, driver="FlatGeobuf", geometry_name="geometry",
                        geometry_type="Unknown", crs=CRS, layer_options={"SPATIAL_INDEX": "YES", "TITLE": f"USGS NHD flowlines, {state}"})
    assert st["features"] + st["dropped_no_geometry"] == want["features"], (st["features"], want["features"])
    st["fgb_bytes"] = os.path.getsize(fgb)
    st["fgb_s"] = round(time.time() - t0, 1)
    cov = coverage(gpkg)
    st["bbox"] = [round(float(x), 5) for x in shapely.bounds(cov)]
    with open(os.path.join(out_dir, "coverage.geojson"), "w") as f:
        f.write(shapely.to_geojson(cov))
    st["checked"] = check(gpkg, fgb, st["bbox"])
    st["total_s"] = round(time.time() - t0, 1)
    st["max_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    with open(os.path.join(out_dir, "stats.json"), "w") as f:
        json.dump(st, f, indent=1)
    log(f"{state}: {st['features']:,} lines, {st['fgb_bytes'] / 1e6:.0f} MB, {st['checked']:,} compared with the source, "
        f"{st['total_s']} s, {st['max_rss_mb']} MB peak")
    return st


def check(gpkg, fgb, bbox, boxes=6, size=0.15, seed=1):
    """Reads the same boxes from USGS's file and from ours: every line in both, with the same code, name and coordinates to the
    last bit. Returns how many lines were compared; raises on any difference."""
    import random
    import pyogrio
    import shapely
    rnd, n, tries = random.Random(seed), 0, 0
    cols = ["permanent_identifier", "gnis_name", "fcode"]
    while boxes and tries < 200:
        tries += 1
        x, y = rnd.uniform(bbox[0], bbox[2] - size), rnd.uniform(bbox[1], bbox[3] - size)
        b = (x, y, x + size, y + size)
        a = pyogrio.read_dataframe(gpkg, layer="NHDFlowline", columns=cols, bbox=b)
        if not len(a):
            continue
        c = pyogrio.read_dataframe(fgb, columns=cols, bbox=b)

        def rows(d):
            g = shapely.force_2d(d.geometry.values)
            return {i: (int(f), m.strip() if isinstance(m, str) else "", shapely.get_coordinates(h).tobytes())
                    for i, f, m, h in zip(d.permanent_identifier, d.fcode, d.gnis_name, g)}
        ra, rc = rows(a), rows(c)
        if ra != rc:
            raise AssertionError(f"box {b}: {len(ra)} lines in USGS's file, {len(rc)} in ours, "
                                 f"{sum(ra.get(k) != rc.get(k) for k in set(ra) | set(rc))} differ")
        n += len(a)
        boxes -= 1
    if boxes:
        raise AssertionError("too few boxes with lines in them to check")
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gpkg", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    build(a.gpkg, a.state, a.out)
