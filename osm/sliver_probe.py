"""What lies in the slivers between a market's extracts (14 Dec 2026, the whole-US dry build).

Where two Geofabrik outlines don't meet, a feature wholly inside the gap is in no extract's file, so the copy can't
answer for it. publish.py's outline_check finds the gaps; this asks OpenStreetMap (Overpass) what is in them, by kind
(osm/spec.json, same tags as the build), so a person can judge whether a gap loses anything real. It reads only the
plan (the extracts' outlines); nothing is downloaded from Geofabrik.

    python3 osm/sliver_probe.py --plan plan-us.json --out sliver-probe-us.json

A feature counts as "inside" when its whole geometry (or, for a relation, its bounding box) lies inside the sliver:
those are the ones no extract holds. "crossing" ones are in a neighbour's file already and are counted for context.
"""
import argparse, json, sys, time, urllib.parse, urllib.request
import shapely
from shapely.geometry import shape, Point, LineString, box
from build import load_spec, matches
from publish import holes, narrow_holes, NARROW_KM

SERVERS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
UA = "AI Living World Atlas sliver probe (github.com/pushpingeo/ai-living-world-atlas)"


def slivers(regions, max_km=NARROW_KM):
    joined = shapely.union_all([shape(r["geometry"]) for r in regions])
    narrow = {tuple(x["at"]) for x in narrow_holes(joined, max_km)}
    out = []
    for h in holes(joined):
        c = h.representative_point()
        if (round(c.x, 4), round(c.y, 4)) in narrow:
            near = sorted(r["id"] for r in regions if shape(r["geometry"]).distance(h) < 1e-6)
            out.append((h, near))
    return out


def selectors(spec):
    """Overpass statements for every kind, one per match alternative (types widened to nwr; build.matches sorts them)."""
    out = set()
    for k in spec["kinds"].values():
        for alt in k["match"]:
            parts = []
            for key, want in alt.items():
                if want is True: parts.append(f'["{key}"]')
                elif isinstance(want, list): parts.append(f'["{key}"~"^({"|".join(want)})$"]')
                else: parts.append(f'["{key}"="{want}"]')
            out.add("".join(parts))
    return sorted(out)


def ask(query, rounds=3, pause=60):
    """Every server in turn, for a few rounds with long pauses: the public servers are shared and often busy. A reply that
    isn't JSON (a rate-limit or timeout page) is a failed try; what it said goes into the error."""
    last = None
    for _ in range(rounds):
        for url in SERVERS:
            try:
                req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": query}).encode(), headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=200) as r:
                    body = r.read()
                try:
                    data = json.loads(body)
                except ValueError:
                    last = f"{url}: not JSON: {body[:150]!r}"; continue
                if data.get("remark", "").startswith("runtime error"):
                    last = f"{url}: {data['remark'][:150]}"; continue
                return data, url
            except Exception as e:
                last = f"{url}: {e}"
        time.sleep(pause)
    raise RuntimeError(f"no Overpass server answered: {last}")


def geom_of(el):
    if el["type"] == "node": return Point(el["lon"], el["lat"])
    if el["type"] == "way" and el.get("geometry"):
        pts = [(p["lon"], p["lat"]) for p in el["geometry"]]
        return LineString(pts) if len(pts) > 1 else Point(pts[0])
    b = el.get("bounds")
    return box(b["minlon"], b["minlat"], b["maxlon"], b["maxlat"]) if b else None


def kind_type(el):
    if el["type"] == "node": return "n"
    if el["type"] == "relation": return "a"
    g = el.get("geometry") or []
    return "a" if len(g) > 3 and g[0] == g[-1] else "w"


def probe(h, spec):
    poly = h.buffer(0.001).simplify(0.0005)
    ring = " ".join(f"{y:.5f} {x:.5f}" for x, y in list(poly.exterior.coords)[:-1])
    q = "[out:json][timeout:180];(" + "".join(f'nwr{s}(poly:"{ring}");' for s in selectors(spec)) + ");out tags geom;"
    data, server = ask(q)
    inside, crossing = {}, {}
    examples = []
    for el in data.get("elements", []):
        g = geom_of(el)
        if g is None: continue
        ks = [n for n, _ in matches(spec, el.get("tags", {}), kind_type(el))] or ["(other kind type)"]
        where = inside if h.contains(g) else crossing if h.intersects(g) else None
        if where is None: continue
        for k in ks: where[k] = where.get(k, 0) + 1
        if where is inside and len(examples) < 10:
            examples.append({"osm": f"{el['type']}/{el['id']}", "kinds": ks, "name": el.get("tags", {}).get("name")})
    return {"server": server, "inside": inside, "crossing": crossing, "inside_examples": examples}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from pyproj import Geod
    geod = Geod(ellps="WGS84")
    spec = load_spec()
    rows = []
    for h, near in slivers(json.load(open(a.plan))["regions"]):
        c = h.representative_point()
        row = {"at": [round(c.x, 4), round(c.y, 4)], "area_km2": round(abs(geod.geometry_area_perimeter(h)[0]) / 1e6, 3),
               "between": near}
        try: row.update(probe(h, spec))
        except Exception as e: row["error"] = str(e)
        rows.append(row)
        print(json.dumps(row)[:400], flush=True)
        time.sleep(20)
    json.dump({"plan": a.plan, "slivers": rows}, open(a.out, "w"), indent=1)
    return 1 if any("error" in r for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
