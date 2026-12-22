"""Download-only datasets the atlas hosts itself (e.g. Global Energy Monitor's trackers, which come as files by
request form). Each has a spec in vocab/files/<id>.yaml. This script turns the publisher's file into map tiles in
files/<id>/ (gzipped GeoJSON per grid cell, plus index.json), which the pages build publishes at data/f/<id>/, and
writes the catalogue record into vocab/seeds/files.yaml, which the `spike-files` wave turns into a dataset that
fetch_features can query (the Worker reads only the tiles near the area asked for).

Usage: python -m atlas.files --source-dir DIR vocab/files/gem-goget.yaml [more specs...]
Only publishers whose licence allows redistribution (e.g. CC BY 4.0) belong here: we host a copy.

Spec keys: id, title, publisher, publisher_type, licence, citation, release, landing_page, abstract, concepts_hint,
  source        file name in --source-dir; "archive.zip!member" for a file inside a zip
  sheets        list of sheet names (spreadsheets); rows from all are combined, with a "sheet" property if several
  wkt_column    outline/route column in WKT (used when valid lon/lat near the row's point)
  coords_column one "lat, lon" text column, when there are no separate latitude/longitude columns
  lat_column, lon_column   when those columns aren't called latitude/longitude (or lat/lon)
  header_row    spreadsheets: rows above the column headings (default 0)
  rename        {source column: name}: applied before anything else reads the columns (a column can also be named by
                its position, "#7", when the publisher's heading is a whole question)
  geocode       for lists that give an address and no position: {service: postcodes.io (Great Britain) | pdok (the
                Netherlands), postcode: column, address: column, town: column}. Every row must be placed, or the
                conversion stops: a hospital left out would read as "none near here"
  exclude       {column: regex}: rows to leave out (e.g. third-party rows under a non-commercial licence)
  lookup        list of {from, into, values}: a new column `into` from `from` by a table of values (Planning Data gives
                a council's id, not its name); a value not in the table leaves `into` empty
  simplify_deg  geometry simplification tolerance, default 0.0005 (~50 m)
  source_url    where the `files` workflow downloads the source from (publishers whose download is open, e.g. JNCC);
                saved under the zip's name from `source`
  table         MS Access (.accdb) sources: the table to read (pure-Python access-parser, no ODBC)
  layer         vector sources with several layers (a GeoPackage, a zipped pair of shapefiles): the layer to read
  join          list of joins from other tables in the same database or GeoPackage, applied in order, each
                {table, key, other_key (default: key), column,
                into, where {col: value} (optional), first (one value) or else every distinct value joined with "; "}
  easting, northing, source_crs   projected coordinate columns (e.g. British National Grid, 27700), turned into WGS84
  columns       the fields to keep (personal fields are left out by not listing them)
  withhold_personal_names  columns whose value is left out when it reads as a person's name and nothing else (a title,
                initials and a surname, or a common given name and a surname, with no business or place word): the EA's
                permit files name some sites after their operator (Rob, 9 Dec)
  explode       true splits multi-part features into one feature per part (a layer dissolved by an attribute)
  tile_deg      tile size in degrees (default 10; 1 for dense national point layers, so a fetch reads one small tile)
  data_date     "download" sets endpoint_info.data_date to the day the file was converted (monthly refreshes)
  country, endpoint_info, attribution   passed to the record: home country, details for get_dataset (e.g. name_field),
                and the publisher's attribution statement (also give it in vocab/licence_overrides.yaml)
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import math
import re
import shutil
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
PAGES_BASE = "https://pushpingeo.github.io/ai-living-world-atlas/data/f/"
LAT = re.compile(r"^(lat|latitude)$", re.I)
LON = re.compile(r"^(lon|long|longitude|lng)$", re.I)
TILE_DEG = 10  # grid cell size for tiles; a feature goes in the cell of its first coordinate


# A site name that is only a person's name (looks_personal). Deliberately narrow: a name is withheld only when nothing
# in it says business or place, so "J Smith & Sons Ltd" and "Smith's Yard" stay. It can't catch every person (an
# uncommon first name passes) and will withhold the odd place ("George Green"); the permit number still identifies it.
_TITLE = re.compile(r"\b(mr|mrs|ms|miss|messrs|dr)\b\.?", re.I)
_COMPANY = re.compile(r"\b(ltd|limited|plc|llp|inc|co|company|group|services|holdings|t/a)\b", re.I)
_PLACE = re.compile(
    r"\b(sons?|bros|brothers|farms?|site|works|quarry|landfill|skips?|hire|salvage|recycl\w*|metals?|motors?|autos?|"
    r"haulage|transport|waste|plant|yard|depot|station|scrap|spares|breakers?|dismantlers?|crushers?|aggregates|"
    r"partners(hip)?|garage|estate|centre|center|park|road|lane|street|way|close|unit|house|mill|tip|pit|store|storage|"
    r"treatment|facility|stw|wwtw|sewage|composting|contractors?|engineering|environmental|demolition|construction|"
    r"builders?|uk|international|enterprises|trading|council|nhs|hospital|airport|dock|wharf|quay|industrial|business|"
    r"trust|association|school|college|university|green|hill|wood|bridge|common|heath|moor|cross|field|fields|court|"
    r"hall|lodge|grange|cottage|nursery|nurseries|stables|kennels|cemetery|church|club|hotel|inn|landfill|mobile|"
    r"commercials|motorcycles|insulations?|chemicals|parts|servicing|reclaim|recovery|auto\w+|\w*skips|growers|piggery|"
    r"power|packaging|colliery|poultry|tyres|pallets|timber|fuels|oils?|plastics|paper|foods|dairy|dairies|freight|"
    r"logistics|coaches|cars|vans|trucks|tractors|marine|electrical|electronics|joinery|roofing|scaffolding|paving|"
    r"surfacing|drainage|groundworks|landscapes|landscaping|fencing|turf|compost|biogas|energy|solutions|supplies|"
    r"products|systems|fabrications|castings|forge|foundry|brickworks|sidings|civils|hygiene|tipping)\b", re.I)
_INIT = r"(?:[A-Z](?:\. ?| )){1,3}"  # one to three initials, each followed by a dot or a space (so not "BT" or "EMR")
_SUR = r"[A-Z][a-z'\-]+"
_INITIALS = re.compile(rf"^{_INIT}(?:(?:&|and) {_INIT})?{_SUR}(?: (?:&|and) (?:{_INIT})?{_SUR})*$")
_GIVEN = set("""alan albert alex alexander alfred alice alison amanda andrew andy angela ann anne anthony arthur barbara barry
ben benjamin bernard bill bob brenda brian bruce carl carol caroline catherine charles chris christine christopher claire
clive colin craig daniel darren dave david dean deborah dennis derek diane donald dorothy douglas duncan edward elaine
elizabeth emma eric frank fraser fred frederick gary gavin geoff geoffrey george gerald gillian glen gordon graham grant
greg harold harry helen henry howard hugh ian jack jacqueline james jane janet jason jean jeff jeffrey jennifer jeremy
jill jim joan joanne joe john jonathan joseph judith julie karen keith kelly ken kenneth kevin laura lee leonard leslie
linda lisa louise malcolm margaret maria marie mark martin mary matthew maurice michael michelle mike neil nicholas nick
nigel norman pamela patricia patrick paul pauline peter philip phil rachel ralph ray raymond rebecca richard rob robert
robin roger ron ronald roy russell ruth sally sam samuel sandra sarah scott sean sharon shaun sheila simon stanley stephen
steve steven stuart susan terence terry thomas tim timothy tom tony tracey trevor valerie vincent walter wayne wendy
william""".split())


def looks_personal(v) -> bool:
    if not isinstance(v, str):
        return False
    n = re.sub(r"\s+", " ", v).strip()
    if not n or _COMPANY.search(n):
        return False
    if _TITLE.search(n):
        return True
    if _PLACE.search(n) or re.search(r"\d", n):
        return False
    if _INITIALS.match(n):
        return True
    w = n.replace("&", " ").split()
    return 2 <= len(w) <= 3 and w[0].lower() in _GIVEN and all(re.fullmatch(r"[A-Z][a-z'\-]+|[A-Z]\.?", x) for x in w)


def clean(v):
    if v is None or v is pd.NaT or (isinstance(v, float) and math.isnan(v)):  # NaT: a missing date (7 Dec: was "NaT")
        return None
    if isinstance(v, (pd.Timestamp, date)):
        return v.isoformat()[:10]
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
        return int(v)
    if isinstance(v, str):
        v = v.strip()
        m = re.match(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})(:\d{2})?$", v)  # database date-times as text
        if m:
            return m.group(1) if m.group(2) == "00:00" else f"{m.group(1)}T{m.group(2)}"
    return v


def conversion_record(src) -> dict:
    """How a copy was brought to WGS 84 (12 Dec, Tobler's native-coordinates request): the source CRS and the operation
    pyproj chose here, with its accuracy and whether a better one was missing its grid (GitHub's runners have no
    OSTN15 grid, so British National Grid goes through the Helmert "OSGB36 to WGS 84 (6)", about 2 m). Read from the
    same choice geopandas' to_crs and Transformer.from_crs make: the first available operation."""
    from pyproj import CRS
    from pyproj.transformer import TransformerGroup

    crs = CRS.from_user_input(src)
    code = crs.to_epsg()
    out = {"from": f"EPSG:{code}" if code else crs.to_string()}
    try:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # "best transformation is not available": recorded below instead
            g = TransformerGroup(crs, 4326, always_xy=True)
        t = g.transformers[0]
        out["operation"] = t.description.replace(" (with axis order normalized for visualization)", "")
        out["accuracy_m"] = t.accuracy if t.accuracy is not None and t.accuracy >= 0 else None
        out["best_available"] = bool(g.best_available)
    except Exception as e:  # never stop a conversion for want of a description
        out["operation"] = f"not recorded ({e.__class__.__name__})"
    return out


def _round(g):
    def r(c):
        return [round(c[0], 5), round(c[1], 5)] if isinstance(c[0], (int, float)) else [r(x) for x in c]
    if g["type"] == "GeometryCollection":
        return g
    return {"type": g["type"], "coordinates": r(g["coordinates"])}


def _first(c):
    while not isinstance(c[0], (int, float)):
        c = c[0]
    return c


def _bounds(c, bb):
    if isinstance(c[0], (int, float)):
        bb[0], bb[1], bb[2], bb[3] = min(bb[0], c[0]), min(bb[1], c[1]), max(bb[2], c[0]), max(bb[3], c[1])
    else:
        for x in c:
            _bounds(x, bb)
    return bb


def open_source(src_dir: Path, source: str):
    """A path or a file-like object for 'name' or 'archive.zip!member'. A shapefile inside a zip is read in place
    (zip://), because it needs its .dbf, .shx and .prj beside it."""
    if "!" in source:
        zname, member = source.split("!", 1)
        if re.search(r"\.shp$", member, re.I):
            return f"zip://{(src_dir / zname).resolve()}!{member}", member
        return io.BytesIO(zipfile.ZipFile(src_dir / zname).read(member)), member
    return src_dir / source, source


def read_access(f, name: str, spec: dict) -> pd.DataFrame:
    """One table from an MS Access database, with the spec's joins from other tables in it."""
    import tempfile
    from access_parser import AccessParser

    if not isinstance(f, (str, Path)):  # a zip member in memory: access-parser wants a path
        tmp = tempfile.NamedTemporaryFile(suffix=".accdb", delete=False)
        tmp.write(f.read())
        tmp.close()
        f = tmp.name
    db = AccessParser(str(f))
    df = pd.DataFrame(db.parse_table(spec["table"]))
    return apply_joins(df, spec.get("join") or [], lambda name: pd.DataFrame(db.parse_table(name)))


def apply_joins(df, joins: list, read_table):
    """The spec's joins, in order (a later join may use a column an earlier one added). read_table(name) gives a
    DataFrame for another table in the same source (an Access database or a GeoPackage)."""
    for j in joins:
        o = read_table(j["table"])
        for col, val in (j.get("where") or {}).items():
            o = o[o[col].astype(str) == str(val)]
        key = j.get("other_key", j["key"])
        o = o[[key, j["column"]]].dropna()
        o = o[o[j["column"]].astype(str).str.strip() != ""]
        if j.get("first"):
            m = o.drop_duplicates(key).set_index(key)[j["column"]]
        else:
            m = o.groupby(key)[j["column"]].agg(lambda v: "; ".join(dict.fromkeys(str(x).strip() for x in v)))
        df[j["into"]] = df[j["key"]].map(m)
    return df


def add_lonlat(df: pd.DataFrame, spec: dict, stats: dict) -> pd.DataFrame:
    """Projected easting/northing columns (spec easting, northing, source_crs) to lon/lat columns."""
    from pyproj import Transformer

    e = pd.to_numeric(df[spec["easting"]], errors="coerce")
    n = pd.to_numeric(df[spec["northing"]], errors="coerce")
    bad = e.isna() | n.isna() | (e <= 0) | (n <= 0)  # 0,0 is "no location" in these registers
    stats["no_location"] += int(bad.sum())
    df = df[~bad].copy()
    t = Transformer.from_crs(int(spec.get("source_crs", 27700)), 4326, always_xy=True)
    stats["conversion"] = conversion_record(int(spec.get("source_crs", 27700)))
    lon, lat = t.transform(e[~bad].to_numpy(dtype=float), n[~bad].to_numpy(dtype=float))
    df["lon"], df["lat"] = lon, lat
    return df


def _get_json(url: str, data: dict | None = None):
    import time
    import urllib.error
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": "ai-living-world-atlas (+https://github.com/pushpingeo/ai-living-world-atlas)",
                                               "Content-Type": "application/json"},
                                 data=json.dumps(data).encode() if data is not None else None)
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == 2:
                raise
        except OSError:
            if i == 2:
                raise
        time.sleep(3 * (i + 1))


def geocode(df: pd.DataFrame, g: dict, stats: dict, get=_get_json) -> pd.DataFrame:
    """Adds lon/lat columns from each row's postcode (GB: ONS's postcode list through postcodes.io) or address (NL: the
    national address register through PDOK). Raises, naming the rows, if any row can't be placed."""
    from urllib.parse import quote

    pc = df[g["postcode"]].astype(str).str.strip().str.upper()
    lon, lat, missed = [], [], []
    if g["service"] == "postcodes.io":
        found = {}
        todo = sorted(set(pc))
        for i in range(0, len(todo), 100):
            r = get("https://api.postcodes.io/postcodes", {"postcodes": todo[i:i + 100]})
            found.update({x["query"]: x["result"] for x in r["result"] if x["result"]})
        for c in todo:
            if c not in found:  # a postcode Royal Mail has since withdrawn keeps its last position
                r = get(f"https://api.postcodes.io/terminated_postcodes/{quote(c)}")
                if r and r.get("result"):
                    found[c] = r["result"]
        for c in pc:
            f = found.get(c)
            ok = f and f.get("longitude") is not None
            lon.append(f["longitude"] if ok else None)
            lat.append(f["latitude"] if ok else None)
            if not ok:
                missed.append(c)
        stats["conversion"] = "none (WGS 84 position of the postcode, from ONS's postcode list through postcodes.io)"
    elif g["service"] == "pdok":
        for a, c, t in zip(df[g["address"]], pc, df[g["town"]]):
            c = c.replace(" ", "")
            r = get("https://api.pdok.nl/bzk/locatieserver/search/v3_1/free?rows=1&fq=type:adres&fl=postcode,weergavenaam,centroide_ll&q="
                    + quote(f"{a} {c} {t}"))
            d = ((r or {}).get("response") or {}).get("docs") or [{}]
            m = re.match(r"POINT\(([-\d.]+) ([-\d.]+)\)", d[0].get("centroide_ll") or "")
            # the register must agree on the postcode, or the first hit is some other street of that name
            ok = m and d[0].get("postcode") == c
            lon.append(float(m.group(1)) if ok else None)
            lat.append(float(m.group(2)) if ok else None)
            if not ok:
                missed.append(f"{a}, {c} {t} (got {d[0].get('weergavenaam')})")
        stats["conversion"] = "none (WGS 84 position of the address, from the national address register through PDOK)"
    else:
        raise ValueError(f"unknown geocode service {g['service']}")
    if missed:
        raise ValueError(f"{len(missed)} rows not placed: {'; '.join(missed)}")
    return df.assign(longitude=lon, latitude=lat)


def renamed(df: pd.DataFrame, spec: dict) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    names = {}
    for k, v in (spec.get("rename") or {}).items():
        i = int(k[1:]) if re.fullmatch(r"#\d+", k) else df.columns.get_loc(k)
        names[i] = v
    df.columns = [names.get(i, c) for i, c in enumerate(df.columns)]
    return df


def apply_lookups(df, spec: dict):
    for lk in spec.get("lookup") or []:
        if lk["from"] in df.columns:
            table = {str(k): v for k, v in (lk.get("values") or {}).items()}
            df = df.copy()
            df[lk["into"]] = df[lk["from"]].astype(str).map(table)
    return df


def rows_to_features(df: pd.DataFrame, spec: dict, stats: dict) -> list:
    from shapely import wkt as _wkt
    from shapely.geometry import mapping

    cols = [str(c).strip() for c in df.columns]
    df.columns = cols
    lat = spec.get("lat_column") or next((c for c in cols if LAT.match(c)), None)
    lon = spec.get("lon_column") or next((c for c in cols if LON.match(c)), None)
    cc = spec.get("coords_column")
    wcol = spec.get("wkt_column") or ""
    tol = float(spec.get("simplify_deg", 0.0005))
    if not spec.get("easting") and not spec.get("geocode"):
        stats["conversion"] = "none (the source gave lon/lat; its datum isn't stated)"
    if wcol:
        stats["simplify_deg"] = tol
    stats["coordinate_decimals"] = 5
    for col, rx in (spec.get("exclude") or {}).items():
        if col in df.columns:
            m = df[col].astype(str).str.contains(rx, regex=True, na=False)
            stats["excluded"] += int(m.sum())
            df = df[~m]
    df = apply_lookups(df, spec)
    cols = list(df.columns)
    skip = {c for c in (lat, lon, wcol, cc) if c}
    keep = spec.get("columns") or [c for c in cols if c not in skip and not c.lower().startswith("unnamed")]
    out = []
    for _, r in df.iterrows():
        py = px = None
        try:
            if lat and lon:
                py, px = float(r[lat]), float(r[lon])
            elif cc and isinstance(r.get(cc), str):
                a, b = [float(x) for x in r[cc].replace(";", ",").split(",")[:2]]
                py, px = a, b
        except (TypeError, ValueError):
            pass
        if py is not None and (math.isnan(px) or math.isnan(py) or abs(py) > 90 or abs(px) > 180):
            py = px = None
        geom = None
        w = r.get(wcol) if wcol else None
        if isinstance(w, str) and w.strip():
            try:
                g = _wkt.loads(w)
                b = g.bounds if not g.is_empty else None
                ok = b and -180 <= b[0] <= b[2] <= 180 and -90 <= b[1] <= b[3] <= 90
                if ok and px is not None:  # near the row's own point (catches swapped axes)
                    ok = b[0] - 2 <= px <= b[2] + 2 and b[1] - 2 <= py <= b[3] + 2
                if ok:
                    geom = mapping(g.simplify(tol, preserve_topology=True))
                    stats["outlines"] += 1
                elif b:
                    stats["bad_outlines"] += 1
            except Exception:
                stats["bad_outlines"] += 1
        if geom is None:
            if px is None:
                stats["no_location"] += 1
                continue
            geom = {"type": "Point", "coordinates": [px, py]}
        props = {k: clean(r.get(k)) for k in keep if k in df.columns}
        props = {k: v for k, v in props.items() if v not in (None, "")}
        for col in spec.get("withhold_personal_names") or []:
            if looks_personal(props.get(col)):
                del props[col]
                stats["names_withheld"] += 1
        props["geometry_source"] = "point" if geom["type"] == "Point" else "outline"
        out.append({"type": "Feature", "geometry": _round(geom), "properties": props})
    return out


def vector_to_features(f, spec: dict, stats: dict) -> list:
    import geopandas as gpd
    from shapely.geometry import mapping

    g = gpd.read_file(f, layer=spec["layer"]) if spec.get("layer") else gpd.read_file(f)
    if spec.get("join"):
        import pyogrio
        g = apply_joins(g, spec["join"], lambda name: pyogrio.read_dataframe(f, layer=name, read_geometry=False))
    if g.crs and g.crs.to_epsg() != 4326:
        stats["conversion"] = conversion_record(g.crs)
        g = g.to_crs(4326)
    else:
        stats["conversion"] = "none (the source was in WGS 84)" if g.crs else "none (the source stated no CRS; read as WGS 84)"
    tol = float(spec.get("simplify_deg", 0.0005))
    stats["simplify_deg"] = tol
    stats["coordinate_decimals"] = 5
    for col, rx in (spec.get("exclude") or {}).items():
        if col in g.columns:
            m = g[col].astype(str).str.contains(rx, regex=True, na=False)
            stats["excluded"] += int(m.sum())
            g = g[~m]
    g = apply_lookups(g, spec)
    keep = spec.get("columns") or [c for c in g.columns if c != "geometry"]
    if spec.get("explode"):
        # one feature per polygon: for a publisher's layer dissolved by an attribute (Peatlands of Wales thickness: one
        # multipolygon per depth value, each spread across the country), so a fetch near a site gets the patches near it
        stats["source_features"] = len(g)
        g = g.explode(index_parts=False, ignore_index=True)
    out = []
    for geom, (_, r) in zip(g.geometry, g.iterrows()):
        if geom is None or geom.is_empty:
            stats["no_location"] += 1
            continue
        props = {k: clean(r.get(k)) for k in keep}
        props = {k: v for k, v in props.items() if v not in (None, "")}
        out.append({"type": "Feature", "geometry": _round(mapping(geom.simplify(tol, preserve_topology=True))), "properties": props})
        stats["outlines"] += geom.geom_type != "Point"
    return out


def convert(spec: dict, src_dir: Path) -> tuple[list, dict, str]:
    stats = defaultdict(int)
    f, name = open_source(src_dir, spec["source"])
    about = ""
    if re.search(r"\.accdb$", name, re.I):
        df = read_access(f, name, spec)
        stats["rows"] = len(df)
        if spec.get("easting"):
            df = add_lonlat(df, spec, stats)
        feats = rows_to_features(df, spec, stats)
    elif re.search(r"\.(xlsx|xls)$", name, re.I):
        xl = pd.ExcelFile(f)
        sheets = spec.get("sheets") or [spec["sheet"]]
        feats = []
        for s in sheets:
            df = renamed(xl.parse(s, header=int(spec.get("header_row", 0))), spec)
            stats["rows"] += len(df)
            if spec.get("geocode"):
                df = geocode(df, spec["geocode"], stats)
            fs = rows_to_features(df, spec, stats)
            if len(sheets) > 1:
                for x in fs:
                    x["properties"]["sheet"] = s
            feats += fs
        for s in xl.sheet_names:
            if re.search(r"about|read ?me|licen", s, re.I):
                about = " ".join(str(x) for x in xl.parse(s, header=None).fillna("").values.ravel() if str(x).strip())[:4000]
                break
    elif re.search(r"\.csv$", name, re.I):
        # everything as text, and only an empty cell is missing: "NA" is Namibia
        df = renamed(pd.read_csv(f, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8-sig"), spec)
        stats["rows"] = len(df)
        for col, rx in (spec.get("exclude") or {}).items():  # before placing them; rows_to_features finds none left
            m = df[col].astype(str).str.contains(rx, regex=True, na=False)
            stats["excluded"] += int(m.sum())
            df = df[~m]
        if spec.get("geocode"):
            df = geocode(df, spec["geocode"], stats)
        feats = rows_to_features(df, spec, stats)
    else:
        feats = vector_to_features(f, spec, stats)
        stats["rows"] = len(feats) + stats["no_location"] + stats["excluded"]
    return feats, dict(stats), about


def write_tiles(spec: dict, feats: list, stats: dict) -> dict:
    out = ROOT / "files" / spec["id"]
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    deg = float(spec.get("tile_deg", TILE_DEG))
    cells = defaultdict(list)
    for x in feats:
        lon, lat = _first(x["geometry"]["coordinates"])
        cells[(int(math.floor(lon / deg)), int(math.floor(lat / deg)))].append(x)
    tiles, total = [], 0
    for (cx, cy), fs in sorted(cells.items()):
        bb = [math.inf, math.inf, -math.inf, -math.inf]
        for x in fs:
            _bounds(x["geometry"]["coordinates"], bb)
        key = f"{cx}_{cy}"
        data = gzip.compress(json.dumps({"type": "FeatureCollection", "features": fs}, separators=(",", ":"),
                                        ensure_ascii=False).encode(), compresslevel=9, mtime=0)
        (out / f"{key}.json.gz").write_bytes(data)
        total += len(data)
        tiles.append({"key": key, "bbox": [round(v, 5) for v in bb], "n": len(fs)})
    bb = [min(t["bbox"][0] for t in tiles), min(t["bbox"][1] for t in tiles),
          max(t["bbox"][2] for t in tiles), max(t["bbox"][3] for t in tiles)] if tiles else None
    index = {
        "atlas_source": {"publisher": spec["publisher"], "citation": spec.get("citation", ""), "licence": spec["licence"],
                         "release": spec.get("release", ""), "landing_page": spec.get("landing_page", ""),
                         "converted": date.today().isoformat(), "source_file": spec["source"].split("!")[-1],
                         **{k: v for k, v in stats.items()}},
        "count": len(feats), "bbox": bb, "tile_deg": deg, "format": "gzip GeoJSON per tile", "tiles": tiles,
    }
    (out / "index.json").write_text(json.dumps(index, separators=(",", ":")))
    print(f"files/{spec['id']}/: {len(feats):,} features in {len(tiles)} tiles, {total / 1e6:.1f} MB gzipped; {stats}")
    return index


def record(spec: dict, index: dict, feats: list) -> dict:
    types = {x["geometry"]["type"] for x in feats}
    gtype = "line" if types & {"LineString", "MultiLineString"} else "polygon" if types & {"Polygon", "MultiPolygon"} else "point"
    left = []
    if index["atlas_source"].get("no_location"):
        left.append(f"{index['atlas_source']['no_location']:,} records without a location")
    if index["atlas_source"].get("excluded"):
        left.append(f"{index['atlas_source']['excluded']:,} records excluded ({spec.get('exclude_reason', 'see spec')})")
    if index["atlas_source"].get("names_withheld"):
        left.append(f"the site name on {index['atlas_source']['names_withheld']:,} records, because it reads as a person's name")
    info = dict(spec.get("endpoint_info") or {})
    if spec.get("data_date") == "download":
        info["data_date"] = index["atlas_source"]["converted"]
        info.setdefault("data_date_source", "the day the atlas downloaded the publisher's file")
    return {
        "kind": "record", "id": spec["id"], "title": spec["title"], "publisher": spec["publisher"],
        "publisher_type": spec.get("publisher_type", "civil-society"), **({"country": spec["country"]} if spec.get("country") else {}),
        "abstract": spec["abstract"].strip() + (f" Release: {spec['release']}." if spec.get("release") else "")
                    + f" {index['count']:,} features" + (f"; left out: {'; '.join(left)}" if left else "") + "."
                    + f" Hosted by the atlas as a copy of the publisher's download; cite as: {spec.get('citation', spec['publisher'])}.",
        "licence": spec["licence"], "landing_page": spec.get("landing_page", ""),
        "bbox": [round(x, 4) for x in index["bbox"]], "geometry_type": gtype,
        "concepts_hint": spec.get("concepts_hint", []),
        "endpoints": [{"protocol": "geojson", "url": PAGES_BASE + f"{spec['id']}/index.json", "format": "GeoJSON tiles",
                       **({"info": info} if info else {})},
                      {"protocol": "landing", "url": spec.get("landing_page", "")}],
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--source-dir", required=True)
    ap.add_argument("--failed-file", help="keep going past a spec that fails or converts to nothing: append "
                    "'<spec> (<reason>)' here and leave its old tiles and record as they are (the monthly refresh)")
    args = ap.parse_args(argv)
    seeds = ROOT / "vocab" / "seeds" / "files.yaml"
    doc = yaml.safe_load(seeds.read_text()) if seeds.exists() else {"defaults": {"publisher_type": "civil-society"}, "sources": []}

    def failed(p, why):
        if not args.failed_file:
            return False
        print(f"::error::{p}: {why}; its old copy stays")
        with open(args.failed_file, "a") as fh:
            fh.write(f"{p} ({why})\n")
        return True

    for p in args.specs:
        spec = yaml.safe_load(Path(p).read_text())
        try:
            feats, stats, about = convert(spec, Path(args.source_dir))
        except Exception as e:  # a moved file that now answers with a web page, a changed layout
            if failed(p, f"conversion failed: {type(e).__name__}: {str(e)[:200]}"):
                continue
            raise
        if not feats:
            failed(p, "no features")
            print(f"{spec['id']}: no features, skipped")
            continue
        index = write_tiles(spec, feats, stats)
        old = ROOT / "files" / f"{spec['id']}.geojson"  # single-file layout before tiles (18 Nov)
        if old.exists():
            old.unlink()
        doc["sources"] = [s for s in doc["sources"] if s.get("id") != spec["id"]] + [record(spec, index, feats)]
    doc["sources"].sort(key=lambda s: s["id"])
    seeds.write_text("# Written by atlas/files.py from vocab/files/*.yaml: datasets the atlas hosts as files.\n"
                     + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=120))
    print(f"{len(doc['sources'])} catalogue records in {seeds.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
