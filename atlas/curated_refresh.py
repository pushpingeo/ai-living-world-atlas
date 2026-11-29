"""Quarterly re-read of every curated record (queue item 3, 29 Nov 2026).

The nightly sweep only asks whether a curated layer answers. This reads what it says: the feature count, the field
names and types, the geometry type and the licence text, and compares them with the last run's snapshot. A publisher
that renames a field Tobler reads, empties a layer or changes its licence shows here, not weeks later in a bad result.

    python -m atlas.curated_refresh --seeds vocab/seeds --previous prev/snapshot.json --history prev/history.csv --out out

Endpoints are keyed "<seed id>:<n>", the same names curated layers get in the waves, so no published index is needed.
What is read, by protocol:
- ArcGIS Feature/MapServer layers: the layer's JSON (fields, geometry, copyrightText, last edit date) and a
  returnCountOnly query. Licence: the ArcGIS Online item's licenseInfo when the service is on arcgis.com and names its
  item, else the layer's or service's copyrightText. ImageServers: licence only.
- WFS: GetCapabilities (Fees, AccessConstraints; is the type listed), DescribeFeatureType (fields), GetFeature
  resultType=hits (count).
- WMS, WMTS, WCS: GetCapabilities (licence; is the layer listed).
- OGC API Features: the collection (licence links), its queryables (fields), items?limit=1 (numberMatched).
- Landing pages, downloads, cloud files, APIs, hosted GeoJSON and OPeNDAP: not read (the sweep and the files job
  look after those).

Writes snapshot.json, REPORT.md, history.csv and, when a rule below fails, ALERTS (the workflow fails on it, so GitHub
emails Rob). Alerts: a field gone from a layer, a geometry type changed, a count fallen to zero, a licence text
changed. Everything else is a note.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import html
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit

from .curated_register import seed_records
from .net import Client
from .sweep import ogc_layer_name

SKIP = {"landing", "download", "cloud", "api", "geojson", "opendap"}
OGC_CAPS = {"wfs": "WFS", "wms": "WMS", "wmts": "WMTS", "wcs": "WCS"}
COUNT_NOTE = 0.25          # a count change of this share or more is listed under "Big count changes"
LICENCE_MAX = 4000         # characters of licence text kept in the snapshot
_TAG = re.compile(r"<[^>]+>")


def clean(s) -> str:
    """Licence and credit text as plain words: tags, entities and runs of whitespace gone, so a portal reformatting its
    HTML doesn't read as a licence change."""
    s = html.unescape(_TAG.sub(" ", str(s or "")))
    return " ".join(s.split())[:LICENCE_MAX]


def text_hash(s: str) -> str:
    return hashlib.sha1(clean(s).lower().encode()).hexdigest()[:12] if s else ""


def arcgis_layer_url(u: str) -> str:
    u = u.strip().rstrip("/")
    return u if re.search(r"/(FeatureServer|MapServer)/\d+$", u, re.I) else f"{u}/0"


def endpoints_to_read(seeds_dir: str) -> list[dict]:
    out = []
    for r in seed_records(seeds_dir):
        for i, e in enumerate(r.get("endpoints") or []):
            out.append({"key": f"{r['id']}:{i}", "record": r["id"], "seed_file": r["_file"], "title": r.get("title", ""),
                        "protocol": e.get("protocol", ""), "url": e.get("url", ""),
                        "service_url": e.get("service_url") or "", "info": e.get("info") or {}})
    return out


class Robots(Exception):
    """The host's robots.txt bars us: the endpoint is left unread, as the sweep leaves it, not counted as failed."""


class Reader:
    """One client, with service-level documents (capabilities, ArcGIS service JSON, portal items) fetched once."""

    def __init__(self, c: Client, retries: int = 1):
        self.c = c
        self.retries = retries
        self.cache: dict[str, asyncio.Task] = {}

    async def _get(self, url: str):
        r = await self.c.get(url, retries=self.retries)
        if r.status == 0 and "robots" in r.error.lower():
            raise Robots(r.error)
        if not r.ok:
            return None, f"HTTP {r.status} {r.error}".strip()
        return r, ""

    def once(self, url: str):
        if url not in self.cache:
            self.cache[url] = asyncio.ensure_future(self._get(url))
        return self.cache[url]

    async def json(self, url: str, shared: bool = False):
        r, err = await (self.once(url) if shared else self._get(url))
        if r is None:
            return None, err
        try:
            d = r.json()
        except ValueError:
            return None, "not JSON"
        if isinstance(d, dict) and "error" in d and len(d) <= 2:
            return None, f"ArcGIS error {d['error'].get('code', '')}: {d['error'].get('message', '')}"[:200]
        return d, ""

    async def text(self, url: str, shared: bool = False):
        r, err = await (self.once(url) if shared else self._get(url))
        return (r.body if r is not None else None), err

    # ---- protocols -------------------------------------------------------------------------------------------------

    async def arcgis(self, ep: dict) -> dict:
        imagery = ep["protocol"] == "arcgis-imageserver"
        layer = ep["url"].strip().rstrip("/") if imagery else arcgis_layer_url(ep["url"])
        service = ep["service_url"].rstrip("/") or re.sub(r"/\d+$", "", layer)
        out: dict = {}
        if not imagery:
            lj, err = await self.json(f"{layer}?f=json")
            if lj is None:
                return {"read": "fail", "error": err}
            out["fields"] = {f["name"]: str(f.get("type", "")).replace("esriFieldType", "")
                             for f in lj.get("fields") or [] if f.get("name")}
            out["geometry"] = str(lj.get("geometryType") or "").replace("esriGeometry", "")
            edit = (lj.get("editingInfo") or {}).get("dataLastEditDate") or (lj.get("editingInfo") or {}).get("lastEditDate")
            if edit:
                out["data_date"] = datetime.fromtimestamp(edit / 1000, timezone.utc).date().isoformat()
            if "query" in str(lj.get("capabilities", "")).lower() and lj.get("type") != "Raster Layer":
                cj, cerr = await self.json(f"{layer}/query?where=1%3D1&returnCountOnly=true&f=json")
                out["count"] = cj.get("count") if cj else None
                if cj is None:
                    out["count_error"] = cerr
            lic, src = clean(lj.get("copyrightText")), "layer copyrightText"
        else:
            lic, src = "", ""
        sj, serr = await self.json(f"{service}?f=json", shared=True)
        if sj is None and imagery:
            return {"read": "fail", "error": serr}
        if sj is not None:
            item = sj.get("serviceItemId")
            if item and urlsplit(service).netloc.lower().endswith("arcgis.com"):
                ij, _ = await self.json(f"https://www.arcgis.com/sharing/rest/content/items/{quote(item)}?f=json", shared=True)
                if ij and clean(ij.get("licenseInfo")):
                    lic, src = clean(ij.get("licenseInfo")), f"ArcGIS Online item {item} licenseInfo"
                if ij and not out.get("credits"):
                    out["credits"] = clean(ij.get("accessInformation"))
            if not lic and clean(sj.get("copyrightText")):
                lic, src = clean(sj.get("copyrightText")), "service copyrightText"
        out.update(read="ok", licence=lic, licence_from=src)
        return out

    async def ogc(self, ep: dict) -> dict:
        from defusedxml import ElementTree as ET

        from .crawl_ogc import _service_block, base_url, caps_url

        svc = OGC_CAPS[ep["protocol"]]
        base = base_url(ep["service_url"] or ep["url"].split("#", 1)[0])
        name = urlsplit(ep["url"]).fragment or ogc_layer_name(ep)
        body, err = await self.text(caps_url(base, svc), shared=True)
        if body is None:
            return {"read": "fail", "error": err}
        try:
            root = ET.fromstring(body)
        except Exception as e:  # noqa: BLE001 - any parse failure is a failed read
            return {"read": "fail", "error": f"capabilities not XML ({type(e).__name__})"}
        _, _, lic = _service_block(root)
        out = {"read": "ok", "licence": clean(lic), "licence_from": f"{svc} GetCapabilities (Fees, AccessConstraints)"}
        if name:
            short = name.rsplit(":", 1)[-1].lower()
            names = {(el.text or "").strip().lower() for el in root.iter()
                     if el.tag.rsplit("}", 1)[-1] in ("Name", "Identifier", "CoverageId") and el.text}
            out["listed"] = any(n == name.lower() or n.rsplit(":", 1)[-1] == short for n in names)
        if svc == "WFS" and name:
            sep = "&" if "?" in base else "?"
            xsd, _ = await self.text(f"{base}{sep}service=WFS&version=2.0.0&request=DescribeFeatureType&typeNames={quote(name)}")
            if xsd:
                out["fields"] = wfs_fields(xsd)
            hits, _ = await self.text(f"{base}{sep}service=WFS&version=2.0.0&request=GetFeature&resultType=hits&typeNames={quote(name)}")
            m = re.search(rb'number(?:Matched|OfFeatures)="(\d+)"', hits or b"")
            out["count"] = int(m.group(1)) if m else None
        return out

    async def ogc_api(self, ep: dict) -> dict:
        col = ep["url"].split("#", 1)[0].split("?", 1)[0].rstrip("/")
        cj, err = await self.json(f"{col}?f=json")
        if cj is None:
            return {"read": "fail", "error": err}
        lic_links = [l for l in cj.get("links") or [] if l.get("rel") == "license"]
        lic = " | ".join(clean(l.get("title") or "") + (f" ({l['href']})" if l.get("href") else "") for l in lic_links)
        out = {"read": "ok", "licence": clean(lic or cj.get("license") or ""), "licence_from": "collection licence links"}
        qj, _ = await self.json(f"{col}/queryables?f=json")
        if qj and isinstance(qj.get("properties"), dict):
            out["fields"] = {k: str((v or {}).get("type", "")) for k, v in qj["properties"].items()}
        ij, _ = await self.json(f"{col}/items?limit=1&f=json")
        out["count"] = ij.get("numberMatched") if ij else None
        return out

    async def read(self, ep: dict) -> dict:
        p = ep["protocol"]
        try:
            if p in SKIP:
                return {"read": "not read"}
            if p.startswith("arcgis-"):
                return await self.arcgis(ep)
            if p in OGC_CAPS:
                return await self.ogc(ep)
            if p == "ogc-api-features":
                return await self.ogc_api(ep)
            return {"read": "not read", "error": f"no reader for {p}"}
        except Robots:
            return {"read": "not read", "error": "robots.txt disallows"}
        except Exception as e:  # noqa: BLE001 - one endpoint's failure never stops the run
            return {"read": "fail", "error": f"{type(e).__name__}: {e}"[:200]}


def wfs_fields(xsd: bytes) -> dict:
    """Field names and types from a DescribeFeatureType schema: the elements inside the feature type's sequence."""
    from defusedxml import ElementTree as ET

    try:
        root = ET.fromstring(xsd)
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for ct in root.iter():
        if ct.tag.rsplit("}", 1)[-1] != "complexType":
            continue
        for el in ct.iter():
            if el.tag.rsplit("}", 1)[-1] == "element" and el.get("name"):
                out[el.get("name")] = (el.get("type") or "").rsplit(":", 1)[-1]
    return out


SECOND_LOOK_TIMEOUT = 120  # seconds a request: some hosts (the EEA's bio.discomap) answer slowly but do answer
SECOND_LOOK_BUDGET = 600   # seconds for the whole second look; endpoints not done by then keep their first failure


async def read_all(eps: list[dict]) -> list[dict]:
    async with Client(total=16, per_host=2, timeout=40) as c:
        rd = Reader(c)
        results = list(await asyncio.gather(*(rd.read(e) for e in eps)))
    again = [i for i, r in enumerate(results) if r.get("read") == "fail"]
    if again:  # a second, slower look, one request per host at a time, as the sweep does
        async with Client(total=8, per_host=2, timeout=SECOND_LOOK_TIMEOUT) as c:
            rd = Reader(c, retries=0)
            tasks = {i: asyncio.ensure_future(rd.read(eps[i])) for i in again}
            done, pending = await asyncio.wait(tasks.values(), timeout=SECOND_LOOK_BUDGET)
            for p in pending:
                p.cancel()
            for i, task in tasks.items():
                if task in done and task.result().get("read") != "fail":
                    results[i] = task.result() | {"second_look": True}
                elif task in done:
                    results[i] = task.result()
                else:
                    results[i] = results[i] | {"error": results[i].get("error", "") + " (second look not finished)"}
    return results


def snapshot(eps: list[dict], results: list[dict], previous: dict, today: str) -> list[dict]:
    out = []
    for e, r in zip(eps, results):
        row = {k: e[k] for k in ("key", "record", "seed_file", "protocol", "url")} | r
        prev = previous.get(e["key"], {})
        if r.get("read") == "ok" and r.get("licence"):
            row["licence_read"] = today
            row["licence_hash"] = text_hash(r["licence"])
        elif prev.get("licence"):
            # Keep the last good reading, so a failed read (or a portal that stops giving the text) doesn't count as a
            # licence change next time; a read that worked but found no text is flagged.
            row.update({k: prev[k] for k in ("licence", "licence_from", "licence_read", "licence_hash") if prev.get(k)})
            row["licence_gone"] = r.get("read") == "ok"
        out.append(row)
    return out


def compare(snap: list[dict], previous: dict) -> dict:
    """Differences from the last snapshot. Only endpoints read both times are compared."""
    d = {k: [] for k in ("alerts", "licence", "fields", "counts", "big_counts", "geometry", "unlisted", "newly_failed",
                         "failed", "new", "gone", "licence_gone")}
    keys = {s["key"] for s in snap}
    for s in snap:
        p = previous.get(s["key"])
        if s.get("read") == "fail":
            d["failed"].append(s)
            if p and p.get("read") == "ok":
                d["newly_failed"].append(s)
        if s.get("listed") is False:
            d["unlisted"].append(s)
        if s.get("licence_gone"):
            d["licence_gone"].append(s)
        if not p:
            d["new"].append(s)
            continue
        if s.get("read") != "ok" or p.get("read") != "ok":
            continue
        if s.get("licence_hash") and p.get("licence_hash") and s["licence_hash"] != p["licence_hash"]:
            d["licence"].append((s, p))
            d["alerts"].append(f"{s['key']}: licence text changed")
        if s.get("fields") is not None and p.get("fields"):
            now, was = s["fields"], p["fields"]
            removed, added = sorted(set(was) - set(now)), sorted(set(now) - set(was))
            retyped = sorted(k for k in set(now) & set(was) if now[k] != was[k])
            if removed or added or retyped:
                d["fields"].append((s, removed, added, retyped))
            if removed and now:  # an empty field list is a failed DescribeFeatureType, not a layer that lost them all
                d["alerts"].append(f"{s['key']}: fields gone: {', '.join(removed[:8])}")
        if s.get("geometry") and p.get("geometry") and s["geometry"] != p["geometry"]:
            d["geometry"].append((s, p))
            d["alerts"].append(f"{s['key']}: geometry {p['geometry']} -> {s['geometry']}")
        a, b = p.get("count"), s.get("count")
        if isinstance(a, int) and isinstance(b, int) and a != b:
            d["counts"].append((s, a, b))
            if a and abs(b - a) / a >= COUNT_NOTE:
                d["big_counts"].append((s, a, b))
            if a > 0 and b == 0:
                d["alerts"].append(f"{s['key']}: count {a} -> 0")
    d["gone"] = sorted(k for k in previous if k not in keys)
    return d


def report(snap: list[dict], d: dict, today: str, first: bool) -> str:
    n = len(snap)
    by = {k: sum(1 for s in snap if s.get("read") == k) for k in ("ok", "fail", "not read")}
    lic = sum(1 for s in snap if s.get("licence_read") == today)
    L = [f"# Curated refresh, {today}", "",
         f"{n} curated endpoints: {by['ok']} read, {by['fail']} failed, {by['not read']} not read (landing pages, "
         f"downloads, APIs, hosted files, robots.txt). Licence text read on {lic}; fields on "
         f"{sum(1 for s in snap if s.get('fields'))}; counts on {sum(1 for s in snap if isinstance(s.get('count'), int))}.", ""]
    if first:
        L += ["First run: this is the baseline. Differences are reported from the next run.", ""]
    L += ["## Alerts", ""] + ([f"- {a}" for a in d["alerts"]] or ["None."]) + [""]

    def sec(title, rows):
        nonlocal L
        if rows:
            L += [f"## {title}", ""] + rows + [""]

    sec("Licence text changed", [f"- **{s['key']}** ({s['protocol']}, {s.get('licence_from', '')})\n  - was: "
                                 f"{p.get('licence', '')[:300]}\n  - now: {s.get('licence', '')[:300]}" for s, p in d["licence"]])
    sec("Fields changed", [f"- **{s['key']}**: gone {', '.join(r) or '-'}; new {', '.join(a) or '-'}; type changed "
                           f"{', '.join(t) or '-'}" for s, r, a, t in d["fields"]])
    sec("Geometry changed", [f"- **{s['key']}**: {p['geometry']} -> {s['geometry']}" for s, p in d["geometry"]])
    sec(f"Big count changes ({int(COUNT_NOTE * 100)}% or more)",
        [f"- **{s['key']}** {s['url']}: {a:,} -> {b:,}" for s, a, b in d["big_counts"]])
    sec("Layer not listed by its service", [f"- **{s['key']}** {s['url']}" for s in d["unlisted"]])
    sec("Licence text no longer given (last reading kept)", [f"- **{s['key']}** ({s.get('licence_from', '')})"
                                                            for s in d["licence_gone"]])
    sec("Not read: robots.txt bars us", [f"- {s['key']} {s['url']}" for s in snap if s.get("error") == "robots.txt disallows"])
    sec("Failed reads", [f"- {s['key']} ({s['protocol']}): {s.get('error', '')}"
                         + (" **(read last time)**" if s in d["newly_failed"] else "") for s in d["failed"]])
    sec("Smaller count changes", [f"- {s['key']}: {a:,} -> {b:,}" for s, a, b in d["counts"] if (s, a, b) not in d["big_counts"]])
    if not first:
        sec("New since last run", [f"- {s['key']}" for s in d["new"]])
    sec("Gone from the seeds since last run", [f"- {k}" for k in d["gone"]])
    L += ["The sweep checks every night that curated layers answer; this reads what they say. Licence changes are "
          "for a person to read: update `vocab/licence_overrides.yaml` if the terms really changed.", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="vocab/seeds")
    ap.add_argument("--previous", help="last run's snapshot.json")
    ap.add_argument("--history", help="last run's history.csv")
    ap.add_argument("--only", help="comma-separated seed files, for a trial run")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    today = date.today().isoformat()
    eps = endpoints_to_read(a.seeds)
    if a.only:
        keep = {x.strip() for x in a.only.split(",")}
        eps = [e for e in eps if e["seed_file"] in keep]
    previous = {}
    if a.previous and Path(a.previous).exists():
        previous = {s["key"]: s for s in json.loads(Path(a.previous).read_text())}
    results = asyncio.run(read_all(eps))
    snap = snapshot(eps, results, previous, today)
    d = compare(snap, previous)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "snapshot.json").write_text(json.dumps(snap, indent=1, ensure_ascii=False, default=str))
    (out / "REPORT.md").write_text(report(snap, d, today, first=not previous))
    rows = []
    if a.history and Path(a.history).exists():
        rows = list(csv.reader(Path(a.history).open()))[1:]
    rows.append([today, len(snap), sum(s.get("read") == "ok" for s in snap), len(d["failed"]),
                 sum(s.get("read") == "not read" for s in snap), len(d["alerts"])])
    with (out / "history.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "endpoints", "read", "failed", "not_read", "alerts"])
        w.writerows(rows)
    if d["alerts"]:
        (out / "ALERTS").write_text("\n".join(d["alerts"]) + "\n")
    print(f"curated refresh: {len(snap)} endpoints, {len(d['failed'])} failed, {len(d['alerts'])} alerts, "
          f"{len(d['licence'])} licence changes, {len(d['fields'])} field changes", flush=True)


if __name__ == "__main__":
    main()
