"""Curated records from a seed file: download-only sources (files, cloud buckets, APIs, landing pages), and services
whose own metadata is too thin to pass but which we have checked by hand (vocab/seeds/values.yaml: rasters that return
a value at a point). The seed entry carries the metadata. An endpoint may give its own `capabilities`, `info`
(merged into the endpoint info, e.g. how to sample it), `service_url` and `check_url`; the check is a plain GET of
`check_url`, else of `url`. `manual_check: "<why>"` marks an endpoint whose host refuses GitHub's runners (Geoscience
Australia's CloudFront): it isn't fetched, the record says how it was checked, and the sweep leaves it alone."""
from __future__ import annotations

import json
import re

from datetime import datetime, timezone

from .endpoints import dumps
from .net import Client
from .record import Layer, to_wgs84

# geojson: a download-only dataset converted and hosted by the atlas (atlas/files.py); fetch_features filters it.
CAPS = {"download": ["download"], "cloud": ["download", "cloud"], "api": ["query"], "landing": [], "geojson": ["query", "download"],
        "opendap": ["download", "sample"]}
CHECK_URL: dict[str, str] = {}  # uid -> URL the check fetches; also marks a layer as a curated record (spike.py)
MANUAL: dict[str, str] = {}     # uid -> how it was checked by hand, for hosts that refuse GitHub's runners


def to_layers(records: list[dict]) -> list[Layer]:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    out = []
    for s in records:
        ctx = s["_ctx"]
        for i, e in enumerate(s.get("endpoints") or []):
            b = s.get("bbox")
            L = Layer(
                layer_url=e["url"], service_url=e.get("service_url") or e["url"], service_type=e["protocol"], layer_name=f"{s['id']}:{i}",
                title=s["title"], abstract=s.get("abstract", ""), keywords=list(s.get("concepts_hint") or []),
                licence_text=s.get("licence", ""), landing_page=s.get("landing_page", ""),
                bbox=to_wgs84(*b) if b else None, geometry_type=s.get("geometry_type") or ("file" if e["protocol"] in ("download", "cloud") else ""),
                capabilities=list(e.get("capabilities") or CAPS.get(e["protocol"], [])), crawled_at=now,
                endpoint_info=dumps({"protocol": e["protocol"], "format": e.get("format", ""), **(e.get("info") or {}),
                                     **({"manual_check": e["manual_check"]} if e.get("manual_check") else {})}),
                pixel_size_m=s.get("detail_m"), extent_source="curated" if b else "declared", **ctx,
            )
            if e.get("native_crs"):  # set by hand in the seed; wins over what the service says
                L.native_crs = str(e["native_crs"])
            CHECK_URL[L.uid] = e.get("check_url") or e["url"]
            if e.get("manual_check"):
                MANUAL[L.uid] = e["manual_check"]
            out.append(L)
    return out


_WFS_CAPS: dict[str, bytes] = {}  # service URL -> its capabilities, read once per run


async def stored_crs(c: Client, layer: Layer) -> str:
    """The CRS a curated layer is stored in, as the service states it (an ArcGIS wkid, a WFS DefaultCRS); "" if not
    stated. The crawl reads this for crawled layers; curated records are built from their seed, so it's read here."""
    if layer.service_type.startswith("arcgis-"):
        r = await c.get(f"{layer.layer_url.split('?')[0]}?f=json", retries=1, max_bytes=2_000_000)
        if not r.ok:
            return ""
        j = json.loads(r.body or b"{}")
        sr = j.get("sourceSpatialReference") or (j.get("extent") or {}).get("spatialReference") or j.get("spatialReference") or {}
        return str(sr.get("latestWkid") or sr.get("wkid") or "")
    if layer.service_type == "wfs":
        info = json.loads(layer.endpoint_info or "{}")
        name = info.get("type_name") or ""
        if not name and "#" in layer.layer_url:
            name = layer.layer_url.split("#", 1)[1]
        if not name:
            return ""
        svc = layer.service_url.split("#")[0]
        if svc not in _WFS_CAPS:
            sep = "&" if "?" in svc else "?"
            r = await c.get(f"{svc}{sep}service=WFS&request=GetCapabilities", retries=1, max_bytes=20_000_000)
            _WFS_CAPS[svc] = r.body if r.ok else b""
        caps = _WFS_CAPS[svc].decode("utf-8", "replace")
        local = name.split(":")[-1]
        for block in re.findall(r"<(?:\w+:)?FeatureType[ >].*?</(?:\w+:)?FeatureType>", caps, re.S):
            n = re.search(r"<(?:\w+:)?Name>\s*([^<]+?)\s*</", block)
            if n and (n.group(1) == name or n.group(1).split(":")[-1] == local):
                m = re.search(r"<(?:\w+:)?(?:DefaultCRS|DefaultSRS|SRS)>\s*([^<]+?)\s*</", block)
                return m.group(1) if m else ""
    return ""


async def read_stored_crs(c: Client, layers: list[Layer]) -> int:
    """stored_crs for every curated ArcGIS and WFS layer that doesn't have one yet (not just the sampled checks).
    A failure leaves it empty. Returns how many were filled."""
    import asyncio

    todo = [L for L in layers if L.uid in CHECK_URL and L.uid not in MANUAL and not L.native_crs
            and (L.service_type.startswith("arcgis-") or L.service_type == "wfs")]

    async def one(L):
        try:
            L.native_crs = await stored_crs(c, L)
        except Exception:
            pass
    await asyncio.gather(*[one(L) for L in todo])
    return sum(1 for L in todo if L.native_crs)


async def check(c: Client, layer: Layer) -> tuple[str, str]:
    if layer.uid in MANUAL:
        return "unchecked", f"not checked from GitHub (the host refuses its runners); {MANUAL[layer.uid]}"[:300]
    r = await c.get(CHECK_URL.get(layer.uid) or layer.layer_url, retries=1)
    if r.ok:
        return "ok", f"HTTP {r.status}"
    if "robots" in (r.error or ""):
        # the host asks crawlers to keep out; we respect that, and a curated record was checked by hand instead
        return "unchecked", "robots.txt disallows automated checks; checked by hand (see the seed file)"
    return "fail", r.error or f"HTTP {r.status}"
