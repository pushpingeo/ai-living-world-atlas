"""The manifest for a release of the hosted NHD stream lines, and the checks round it (.github/workflows/nhd.yml; contract:
docs/mcp-tools.md, 24 Dec 2026). Same shape as the OpenStreetMap copy's manifest, whose code this uses.

    python3 nhd/publish.py manifest --stats out --release 2026-12-24 --out m.json --max-gb 7     (before anything is uploaded)
    python3 nhd/publish.py pin --manifest m.json --out release.json --market-out us.json          (hashes, read from the bucket)
    python3 nhd/publish.py readback --base https://data.asktobler.com/nhd/ --market us            (as a page would)
"""
import argparse
import glob
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "osm"))

TOL = 0.01  # degrees, about 1 km
STREAM = {"46006": "perennial", "46003": "intermittent", "46007": "ephemeral", "46000": "not stated"}
UA = {"User-Agent": "ai-living-world-atlas (+https://github.com/pushpingeo/ai-living-world-atlas)", "Origin": "https://asktobler.com"}


def osm_publish():
    """osm/publish.py by path: this file has the same name."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("osm_publish", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "osm", "publish.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def inside(geom):
    """A plain outline that never claims ground the files don't hold. Simplifying can move it out by TOL, so it is shrunk by more than
    that; basin edges are so crinkled that the shrunk line is simplified again, by what is left over. Checked, not assumed."""
    import shapely
    o = geom.simplify(TOL).buffer(-1.4 * TOL, quad_segs=2).simplify(0.4 * TOL).buffer(0)
    o = shapely.MultiPolygon([p for p in getattr(o, "geoms", [o]) if p.area > 1e-3])  # crumbs under about 10 km2 go
    if not shapely.covers(geom, o):
        raise AssertionError("the outline reaches past the ground the files hold")
    return o


def make_manifest(stats, shapes, release, now=None):
    """stats: one build's stats.json per state, with `name` and `source` (nhd.yml adds them). shapes: {state: coverage}."""
    import shapely
    rounded = osm_publish().rounded
    joined = shapely.union_all(list(shapes.values()))
    outline = rounded(inside(joined))
    regions = [{"id": s["state"], "name": s["name"], "data_as_of": s["source"]["date"], "bbox": s["bbox"], "source": s["source"],
                "files": {"flowlines": {"path": f"{release}/{s['state']}/flowlines.fgb", "features": s["features"], "bytes": s["fgb_bytes"]}}}
               for s in sorted(stats, key=lambda s: s["state"])]
    dates = sorted(r["data_as_of"] for r in regions)
    return {"about": "Stream lines from the U.S. Geological Survey's National Hydrography Dataset (NHD, high resolution), by state, hosted by the AI Living World Atlas "
                     "because NHD says whether a stream is perennial, intermittent or ephemeral and its successor, 3DHP, doesn't. USGS puts no constraints on use and asks to be "
                     "acknowledged. Files are FlatGeobuf with a spatial index, in the publisher's own coordinates (see crs).",
            "version": 1, "market": "us", "release": release, "built_at": now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "base": "",
            "crs": "EPSG:4269", "axis_order": "east-north", "credit": "U.S. Geological Survey, National Hydrography Dataset",
            "fields": {"permanent_identifier": "NHD's own id for the line", "gnis_name": "name, null where unnamed", "fcode": "NHD's feature code",
                       "wbarea_fcode": "the feature code of the polygon the line runs through, by wbarea_permanent_identifier; null where none"},
            "flow_permanence": {"field": "fcode", "values": STREAM, "where_fcode": [55800], "then_field": "wbarea_fcode",
                                "note": "Any code not listed is not a stream (55800 is a line drawn through a wide river, lake or other polygon: read then_field). "
                                        "'not stated' means NHD gives no class, never perennial."},
            "data_as_of": {"oldest": dates[0], "newest": dates[-1]}, "outline": outline, "regions": regions}


def pin(manifest, hashes):
    """(release manifest, market manifest), both with each file's hashes; the release one's paths go up a folder."""
    import release_manifest as rm
    m = rm.pin(manifest, hashes)
    m["pinned"] = {"about": "Each file's SHA-256, R2 ETag and size, read from the bucket. A release's manifest and files are never overwritten or deleted.", "hash": "sha256"}
    return rm.as_release(m), m


def get(url, rng=None):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **({"Range": rng} if rng else {})}), timeout=120)
    return r, r.read()


def readback(base, market):
    """Every file answers a range read from asktobler.com's origin, at the size the manifest gives, and GDAL opens it there."""
    import pyogrio
    man = json.loads(get(f"{base}{market}.json")[1])
    rel = json.loads(get(f"{base}{market}/{man['release']}.json")[1])
    assert rel["base"] == "../" and [r["files"] for r in rel["regions"]] == [r["files"] for r in man["regions"]], "the two manifests disagree"
    for r in man["regions"]:
        f = r["files"]["flowlines"]
        h, b = get(base + f["path"], "bytes=0-1023")
        size, cors = int(h.headers["Content-Range"].split("/")[1]), h.headers.get("Access-Control-Allow-Origin")
        i = pyogrio.read_info("/vsicurl/" + base + f["path"])
        ok = h.status == 206 and size == f["bytes"] and cors and i["features"] == f["features"] and i["crs"] == man["crs"] and b[:3] == b"fgb"
        print("ok " if ok else "BAD", f["path"], f"{size:,} bytes, {i['features']:,} lines, {i['crs']}, CORS {cors}")
        if not ok:
            return 1
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("do", choices=["manifest", "pin", "readback"])
    ap.add_argument("--stats"); ap.add_argument("--release"); ap.add_argument("--out"); ap.add_argument("--max-gb", type=float, default=7)
    ap.add_argument("--manifest"); ap.add_argument("--market-out"); ap.add_argument("--base"); ap.add_argument("--market", default="us")
    ap.add_argument("--expect", type=int, help="how many states there must be")
    a = ap.parse_args()
    if a.do == "readback":
        return readback(a.base, a.market)
    if a.do == "manifest":
        import shapely
        files = sorted(glob.glob(os.path.join(a.stats, "**", "stats.json"), recursive=True))
        stats = [json.load(open(p)) for p in files]
        if a.expect and len(stats) != a.expect:
            raise SystemExit(f"::error::{len(stats)} states built, {a.expect} asked for")
        shapes = {s["state"]: shapely.from_geojson(open(os.path.join(os.path.dirname(p), "coverage.geojson")).read()) for s, p in zip(stats, files)}
        m = make_manifest(stats, shapes, a.release)
        json.dump(m, open(a.out, "w"), separators=(",", ":"))
        gb = sum(s["fgb_bytes"] for s in stats) / 1e9
        print(f"| State | USGS date | Lines | Named | Perennial | Intermittent | Ephemeral | Not stated | GB | Build s |\n|---|---|---|---|---|---|---|---|---|---|")
        for s in stats:
            c = by_class(s)
            print(f"| {s['name']} | {s['source']['date'][:10]} | {s['features']:,} | {s['named']:,} | " + " | ".join(f"{c[k]:,}" for k in ("perennial", "intermittent", "ephemeral", "not stated")) +
                  f" | {s['fgb_bytes'] / 1e9:.2f} | {s['total_s']} |")
        print(f"\nTotal: {sum(s['features'] for s in stats):,} lines, {gb:.2f} GB; manifest {os.path.getsize(a.out) / 1000:.0f} kB; "
              f"{sum(s['checked'] for s in stats):,} lines compared with USGS's files, none different")
        for i, x in enumerate(stats):
            for y in stats[i + 1:]:
                o = shapes[x["state"]].intersection(shapes[y["state"]]).area
                if o > 1e-6:
                    print(f"{x['name']} and {y['name']} both hold {o:.2f} square degrees: lines there are in both files")
        o = shapely.from_geojson(json.dumps(m["outline"]))
        holes = [[round(v, 2) for v in shapely.Polygon(r).centroid.coords[0]] for g in getattr(o, "geoms", [o]) for r in g.interiors]
        print(f"Outline: {shapely.get_num_coordinates(o):,} points, {len(getattr(o, 'geoms', [o]))} parts, {len(holes)} holes {holes[:10]}, "
              f"{100 * o.area / shapely.union_all(list(shapes.values())).area:.1f}% of the ground the files hold")
        if gb > a.max_gb:
            raise SystemExit(f"::error::{gb:.2f} GB is over the {a.max_gb} GB agreed with Rob: nothing uploaded")
        return 0
    from concurrent.futures import ThreadPoolExecutor
    import release_manifest as rm
    m = json.load(open(a.manifest))
    s3, bucket = rm.s3_client(), os.environ["BUCKET"]
    paths = [f["path"] for r in m["regions"] for f in r["files"].values()]
    with ThreadPoolExecutor(3) as ex:
        hashes = dict(zip(paths, ex.map(lambda p: rm.hash_object(s3, bucket, "nhd/" + p), paths)))
    release, market = pin(m, hashes)
    json.dump(release, open(a.out, "w"), separators=(",", ":"))
    json.dump(market, open(a.market_out, "w"), separators=(",", ":"))
    print(f"{len(hashes)} files hashed from the bucket")
    return 0


def by_class(s):
    """Lines per flow class, by the rule in the manifest: the line's own code, or on an artificial path the polygon's."""
    return {k: s["fcodes"].get(c, 0) + s["path_codes"].get(c, 0) for c, k in STREAM.items()}


if __name__ == "__main__":
    sys.exit(main())
