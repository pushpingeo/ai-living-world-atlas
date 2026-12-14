"""The manifest for one market's build: which extracts were built, when their data is from, where each file is, and
the outline the copy covers. Tobler's reader (js/osmsnapshot.js in pushpingeo/tobler) reads it first. The format is
part of the contract in docs/mcp-tools.md ("Hosted OpenStreetMap copy"): change it only with a note there first.

The outline is the union of the extracts that built, simplified and then shrunk by the same tolerance (about 1 km; Geofabrik's
outlines run well out to sea, so the coast is still covered), so it never
claims ground the copy doesn't hold: a site near its edge goes to Overpass instead (honest about gaps). Where two
extracts' outlines don't meet, the gap is a hole in the outline; outline_check() counts those and the run fails on any.

    python3 osm/publish.py --regions regions.json --stats-dir stats --release 2026-11-25 --out manifest.json --report report.json \
        [--previous live-manifest.json]

--previous (25 Nov): the manifest that's live now. An extract this run didn't build (Geofabrik refused the download, or the
upload failed) keeps its entry from there, files and data date included, if that release is under 100 days old, so one bad
download doesn't drop a county from the copy. Its files stay where they are (paths carry their release folder). Each
region keeps its own data_as_of, and the manifest lists what was carried.
"""
import argparse, glob, json, os, sys
from datetime import datetime, timezone, date
import shapely
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import load_spec
from shapely.geometry import shape, mapping

# Built every three months since 28 Nov 2026. A carried extract points into the previous release, about 92 days old
# at most, and must then last until the next run, another 92: the bucket's lifecycle rule (prefix osm/20) is 200 days.
CARRY_DAYS = 100
TOL = 0.01  # degrees, about 1 km: simplify, then shrink by as much (0.002 made a 580 kB UK manifest)
NARROW_KM = 5  # a hole nowhere wider than this is a gap between extracts, not sea (see outline_check)


def holes(geom):
    polys = [geom] if geom.geom_type == "Polygon" else [g for g in getattr(geom, "geoms", []) if g.geom_type == "Polygon"]
    return [shapely.Polygon(r) for p in polys for r in p.interiors]


def narrow_holes(geom, max_km=NARROW_KM):
    """The holes of geom that are nowhere wider than max_km, each as {width_m, area_km2, at: [lon, lat]}, largest
    first. A hole counts as narrow when pulling its edge in by half of max_km leaves nothing, measured in an equal-area
    projection centred on the hole (degrees aren't metres). width_m is twice area over perimeter, both geodesic:
    right for a long strip, a little low for a round hole. The Irish Sea and the Severn are wider and pass."""
    import numpy as np
    from pyproj import Geod, Transformer
    geod = Geod(ellps="WGS84")
    out = []
    for h in holes(geom):
        c = h.representative_point()
        t = Transformer.from_crs("EPSG:4326", f"+proj=laea +lat_0={c.y} +lon_0={c.x} +datum=WGS84 +units=m", always_xy=True)
        local = shapely.transform(h, lambda xy: np.column_stack(t.transform(xy[:, 0], xy[:, 1])))
        if not local.buffer(-max_km * 500).is_empty: continue
        area, per = geod.geometry_area_perimeter(h)
        out.append({"width_m": round(2 * abs(area) / per) if per else 0, "area_km2": round(abs(area) / 1e6, 3), "at": [round(c.x, 4), round(c.y, 4)],
                    "_shape": h})
    return sorted(out, key=lambda x: -x["area_km2"])


ACCEPT_NEAR = 0.02  # degrees, about 2 km: how far an accepted sliver's recorded point may lie from the gap it names


def accepted_by(row, accepted):
    """The accepted sliver (osm/spec.json, the market's accepted_slivers) that covers this gap, or None. A gap is covered
    when the recorded point lies within about 2 km of it and it is no bigger than the recorded max_area_km2, so a gap
    that grows, moves or is new still fails the run."""
    for a in accepted:
        if row["_shape"].distance(shapely.Point(a["at"])) <= ACCEPT_NEAR and row["area_km2"] <= a["max_area_km2"]:
            return a
    return None


def outline_check(joined, outline, max_km=NARROW_KM, accepted=()):
    """What the build must not let through unnoticed (9 Dec 2026). Geofabrik's English county outlines left 412 slivers
    between neighbours, median 32 m wide; each county's file held only what its outline cut, so a feature wholly inside
    a sliver was in no file, and after the 1 km shrink the UK outline had 210 strips along county borders, sending
    Tobler's searches there to Overpass for a month before anyone saw why.
    slivers: narrow holes in the joined extracts, before any shrinking: ground no extract covers (a real gap in the data).
    narrow_holes: the same in the finished outline. ok is False if there is either, unless every one is covered by the
    market's accepted_slivers (14 Dec 2026: gaps probed with osm/sliver_probe.py and recorded with what they lose); those
    are still listed, under accepted, and the outline still leaves them out. osm.yml fails the run at its end if not ok."""
    sl, nh = narrow_holes(joined, max_km), narrow_holes(outline, max_km)
    acc, used = [], set()
    def keep(rows, kind):
        out = []
        for r in rows:
            a = accepted_by(r, accepted)
            if a:
                used.add(tuple(a["at"]))
                acc.append({"kind": kind, "width_m": r["width_m"], "area_km2": r["area_km2"], "at": r["at"], "accepted_at": a["at"], "loses": a["loses"]})
            else:
                out.append(r)
        return out
    sl, nh = keep(sl, "sliver"), keep(nh, "narrow_hole")
    clean = lambda rows: [{k: v for k, v in r.items() if k != "_shape"} for r in rows]
    brief = lambda rows: {"count": len(rows), "area_km2": round(sum(r["area_km2"] for r in rows), 2),
                          "widest_m": max((r["width_m"] for r in rows), default=0), "largest": clean(rows[:10])}
    out = {"ok": not sl and not nh, "narrower_than_km": max_km, "holes": len(holes(outline)), "slivers": brief(sl), "narrow_holes": brief(nh)}
    if accepted:
        out["accepted"] = acc
        out["accepted_not_seen"] = [a["at"] for a in accepted if tuple(a["at"]) not in used]
    return out


def rounded(geom, nd=5):
    def r(c):
        return [r(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], nd), round(c[1], nd)]
    g = mapping(geom)
    return {"type": g["type"], "coordinates": r(g["coordinates"])}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--regions", required=True)
    ap.add_argument("--stats-dir", required=True, action="append", help="repeatable; an extract's stats from the first dir that has them win")
    ap.add_argument("--release", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--base", default="", help="URL prefix of the files, if not beside the manifest")
    ap.add_argument("--previous", default=None, help="the live manifest, to carry extracts this run didn't build")
    a = ap.parse_args(argv)
    plan = json.load(open(a.regions))
    stats = {}
    for d in a.stats_dir:
        for p in sorted(glob.glob(os.path.join(d, "**", "stats.json"), recursive=True)):
            s = json.load(open(p))
            stats.setdefault(s["region"], s)
    prev = {}
    if a.previous and os.path.exists(a.previous):
        try:
            pm = json.load(open(a.previous))
            prev = {x["id"]: x for x in pm.get("regions", []) if pm.get("market") == plan["market"]}
        except (ValueError, KeyError):
            prev = {}
    today = date.fromisoformat(a.release)
    def carried_ok(x):
        try:
            rel = date.fromisoformat(next(iter(x["files"].values()))["path"].split("/")[0])
        except (StopIteration, ValueError, KeyError):
            return False
        return (today - rel).days <= CARRY_DAYS
    built, missing, carried, shapes = [], [], [], []
    for r in plan["regions"]:
        s = stats.get(r["id"])
        if not s:
            old = prev.get(r["id"])
            if old and carried_ok(old):
                shapes.append(shape(r["geometry"]))
                built.append(old)
                carried.append(r["id"])
            else:
                missing.append(r["id"])
            continue
        g = shape(r["geometry"])
        shapes.append(g)
        built.append({"id": r["id"], "name": r["name"], "data_as_of": s["data_as_of"], "bbox": [round(x, 5) for x in g.bounds],
                      "files": {k: {"path": f"{a.release}/{r['id']}/{k}.fgb", "features": v["features"], "bytes": v["fgb_bytes"],
                                    # additive (25 Nov, atlas): the GeoParquet copy beside it, when one was built
                                    **({"parquet": f"{a.release}/{r['id']}/{k}.parquet"} if v.get("parquet_bytes") else {})}
                                for k, v in s["groups"].items()}})
    outline, check = None, None
    if shapes:
        joined = shapely.union_all(shapes)
        u = joined.simplify(TOL, preserve_topology=True).buffer(-TOL).buffer(0)
        outline = rounded(u)
        # the outline as published, after rounding; gaps already probed and recorded for this market pass (14 Dec 2026)
        check = outline_check(joined, shape(outline), accepted=load_spec()["markets"].get(plan["market"], {}).get("accepted_slivers", []))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    dates = sorted(x["data_as_of"] for x in built if x["data_as_of"])
    manifest = {"about": "A copy of OpenStreetMap (ODbL 1.0, © OpenStreetMap contributors) for site checks, hosted by the AI Living World Atlas and rebuilt every three months from Geofabrik extracts by osm/ in github.com/pushpingeo/ai-living-world-atlas. Files are FlatGeobuf with a spatial index; GeoParquet copies sit beside them where built (files.<group>.parquet).",
                "version": 1, "spec_version": load_spec()["version"], "market": plan["market"],
                "kind_groups": {k: v["group"] for k, v in load_spec()["kinds"].items()}, "release": a.release, "built_at": now, "base": a.base,
                "data_as_of": {"oldest": dates[0] if dates else None, "newest": dates[-1] if dates else None},
                "outline": outline, "regions": built, "missing": missing, "carried": carried}
    json.dump(manifest, open(a.out, "w"), separators=(",", ":"))
    # The report (committed to the repo): sizes and timings, no outlines.
    tot = lambda key: sum(v.get(key, 0) for s in stats.values() for v in s["groups"].values())
    report = {"market": plan["market"], "release": a.release, "built_at": now, "extracts": len(plan["regions"]), "built": len(built) - len(carried), "carried": carried, "missing": missing,
              "source_bytes": sum(s["source_bytes"] for s in stats.values()), "filtered_bytes": sum(s["filtered_bytes"] for s in stats.values()), "fgb_bytes": tot("fgb_bytes"), "parquet_bytes": tot("parquet_bytes"),
              "features": tot("features"), "manifest_bytes": os.path.getsize(a.out), "outline_check": check,
              "by_group": {g: {"features": sum(s["groups"].get(g, {}).get("features", 0) for s in stats.values()),
                               "fgb_bytes": sum(s["groups"].get(g, {}).get("fgb_bytes", 0) for s in stats.values()),
                               "parquet_bytes": sum(s["groups"].get(g, {}).get("parquet_bytes", 0) for s in stats.values())}
                           for g in sorted({g for s in stats.values() for g in s["groups"]})},
              "regions": [{k: s[k] for k in ("region", "data_as_of", "source_bytes", "filtered_bytes", "read_s", "total_s", "max_rss_mb", "skipped") if k in s} for s in stats.values()]}
    json.dump(report, open(a.report, "w"), indent=1)
    print(f"{plan['market']}: {len(built)}/{len(plan['regions'])} extracts ({len(carried)} carried from the live release), {report['fgb_bytes'] / 1e9:.2f} GB fgb, {report['parquet_bytes'] / 1e9:.2f} GB parquet, manifest {report['manifest_bytes'] / 1e3:.0f} kB")
    if check and not check["ok"]:
        print(f"outline: {check['slivers']['count']} sliver(s) between extracts ({check['slivers']['area_km2']} km2, widest {check['slivers']['widest_m']} m) and "
              f"{check['narrow_holes']['count']} hole(s) in the outline nowhere wider than {NARROW_KM} km. The outline is still honest (it leaves them out); the report lists the largest.")
    return 0 if not missing else 2


if __name__ == "__main__":
    sys.exit(main())
