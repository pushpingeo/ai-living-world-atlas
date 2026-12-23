"""Look inside remote archives and rasters without downloading them whole (workflow `peek`, run file runs/peek.txt).

The probe workflow fetches the first bytes of a URL. That can't answer "what is in this 20 GB zip on Zenodo" or "is this
GeoTIFF tiled, and what is its nodata". This reads a zip's central directory and single members by HTTP range, and
describes rasters with rasterio. Nothing is kept except text: listings and descriptions go to results/peek.

Lines in runs/peek.txt (comments and blanks skipped):
  ZENODO <record id> <regex> [max]   record JSON, small text files, every zip's listing; open up to max members matching regex
  FIGSHARE <article id> [regex]      article JSON; describe each .tif whose name matches regex (default: all)
  TIF <url>                          describe one remote GeoTIFF

    python -m atlas.peek runs/peek.txt OUT_DIR
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import tempfile
import time
import traceback
import zipfile
from pathlib import Path

import requests

UA = {"User-Agent": "ai-living-world-atlas peek (+https://github.com/pushpingeo/ai-living-world-atlas)"}
# Points read from every raster that covers them: (name, lon, lat)
POINTS = [("Linlithgow", -3.600, 55.977), ("London", -0.128, 51.507), ("Glen Affric", -4.900, 57.300),
          ("North Sea", 2.000, 57.000), ("Amsterdam", 4.900, 52.370), ("Veluwe", 5.800, 52.100),
          ("Sydney", 151.210, -33.870), ("Simpson Desert", 137.000, -25.000)]
TEXT_EXT = (".md", ".txt", ".csv", ".json", ".yaml", ".yml", ".xml", ".html", ".rst")


class RangeFile(io.RawIOBase):
    """A seekable, read-only file over HTTP range requests, with a block cache."""

    def __init__(self, url: str, block: int = 1 << 20):
        self.url, self.block, self.pos, self.cache, self.requests_made, self.bytes_read = url, block, 0, {}, 0, 0
        self.s = requests.Session()
        r = self.s.get(url, headers={**UA, "Range": "bytes=0-0"}, timeout=120, allow_redirects=True)
        r.raise_for_status()
        if r.status_code != 206:
            raise OSError(f"no range support (HTTP {r.status_code})")
        self.url = r.url  # after redirects
        self.size = int(r.headers["Content-Range"].split("/")[1])

    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos

    def _get(self, a: int, b: int, tries: int = 6) -> bytes:
        """One range, waiting and trying again when the server says slow down (Zenodo answers 429), fails or cuts off."""
        for n in range(tries):
            wait = 5 * 2 ** n
            try:
                r = self.s.get(self.url, headers={**UA, "Range": f"bytes={a}-{b}"}, timeout=300)
                if r.status_code == 206 and len(r.content) == b - a + 1:
                    return r.content
                why = f"HTTP {r.status_code}, {len(r.content)} bytes"
                if r.status_code not in (206, 429, 500, 502, 503, 504):
                    break
                wait = max(wait, min(int(r.headers.get("Retry-After") or 0) if (r.headers.get("Retry-After") or "").isdigit() else 0, 300))
            except requests.RequestException as e:
                why = type(e).__name__
            if n < tries - 1:
                time.sleep(wait)
        raise OSError(f"range {a}-{b} of {self.url}: {why} after {n + 1} tries")

    def _block(self, i: int) -> bytes:
        if i not in self.cache:
            a, b = i * self.block, min((i + 1) * self.block, self.size) - 1
            self.cache[i] = self._get(a, b)
            self.requests_made += 1
            self.bytes_read += len(self.cache[i])
            if len(self.cache) > 64:  # keep memory flat
                self.cache.pop(next(iter(self.cache)))
        return self.cache[i]

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = max(0, min(n, self.size - self.pos))
        out = bytearray()
        while len(out) < n:
            i, o = divmod(self.pos + len(out), self.block)
            out += self._block(i)[o:o + n - len(out)]
        self.pos += len(out)
        return bytes(out)

    def readinto(self, b):
        d = self.read(len(b))
        b[:len(d)] = d
        return len(d)


def describe(path: str, label: str) -> str:
    """Everything a reader needs to know before sampling a raster, as text."""
    import numpy as np
    import rasterio
    from rasterio.warp import transform as warp
    from rasterio.windows import Window

    L = [f"## {label}"]
    with rasterio.open(path) as ds:
        L.append(f"driver {ds.driver}; {ds.width} x {ds.height} px; bands {ds.count}; dtypes {sorted(set(ds.dtypes))}")
        L.append(f"crs {ds.crs}; pixel {ds.res}; bounds {tuple(round(v, 6) for v in ds.bounds)}")
        L.append(f"nodata {ds.nodatavals}; blocks {ds.block_shapes[:3]}; tiled {ds.profile.get('tiled')}; "
                 f"compress {ds.profile.get('compress')}; overviews band 1 {ds.overviews(1)}")
        L.append(f"layout {ds.tags(ns='IMAGE_STRUCTURE')}")
        L.append(f"dataset tags {ds.tags()}")
        for b in range(1, ds.count + 1):
            L.append(f"band {b}: description {ds.descriptions[b - 1]!r}; tags {ds.tags(b)}; "
                     f"scale {ds.scales[b - 1]} offset {ds.offsets[b - 1]} units {ds.units[b - 1]!r}")
        small = ds.width * ds.height <= 40_000_000
        for b in range(1, ds.count + 1):
            if small:
                a, where = ds.read(b), "whole band"
            else:  # a 2,000 px window on Great Britain, so a world grid isn't read whole
                r0, c0 = ds.index(-6.0, 59.0)
                a, where = ds.read(b, window=Window(max(c0, 0), max(r0, 0), 2000, 2000)), "window 2000 px from 6W 59N"
            nd = ds.nodatavals[b - 1]
            ok = a[np.isfinite(a)] if a.dtype.kind == "f" else a.ravel()
            if nd is not None and not (isinstance(nd, float) and np.isnan(nd)):
                ok = ok[ok != nd]
            if ok.size:
                u = np.unique(ok)
                q = np.percentile(ok, [1, 25, 50, 75, 99])
                L.append(f"band {b} ({where}): valid {ok.size} of {a.size}; min {ok.min()} max {ok.max()} mean {ok.mean():.4f}; "
                         f"p1/25/50/75/99 {[round(float(v), 4) for v in q]}; distinct {u.size}"
                         + (f" {u.tolist()}" if u.size <= 40 else f"; lowest {u[:6].tolist()} highest {u[-6:].tolist()}"))
            else:
                L.append(f"band {b} ({where}): no valid cells of {a.size}")
            L.append(f"band {b}: cells equal to nodata or not finite: {a.size - ok.size}")
        for name, lon, lat in POINTS:
            xs, ys = warp("EPSG:4326", ds.crs, [lon], [lat]) if ds.crs else ([lon], [lat])
            if ds.bounds.left <= xs[0] <= ds.bounds.right and ds.bounds.bottom <= ys[0] <= ds.bounds.top:
                L.append(f"at {name} ({lon}, {lat}): {[v.tolist() for v in ds.sample([(xs[0], ys[0])])][0]}")
    return "\n".join(L)


def repack(path: str) -> str:
    """How big band 1 alone would be as a cloud-optimised GeoTIFF: as float32, and as whole percent in a byte."""
    import os
    import numpy as np
    import rasterio
    with rasterio.open(path) as ds:
        a, prof, nd = ds.read(1), ds.profile, ds.nodatavals[0]
    out = []
    for name, arr, extra in (("float32", a, {"dtype": "float32", "nodata": nd, "predictor": 3}),
                             ("percent in a byte (nodata 255)", np.where(a == nd, 255, np.clip(np.rint(a * 100), 0, 100)).astype("uint8"),
                              {"dtype": "uint8", "nodata": 255, "predictor": 2})):
        with tempfile.NamedTemporaryFile(suffix=".tif") as t:
            with rasterio.open(t.name, "w", driver="COG", width=prof["width"], height=prof["height"], count=1, crs=prof["crs"],
                               transform=prof["transform"], compress="deflate", **extra) as o:
                o.write(arr, 1)
            out.append(f"{name}: {os.path.getsize(t.name)} bytes")
    return "band 1 alone, repacked as a COG (measured, nothing kept): " + "; ".join(out)


def zenodo(rec: str, pattern: str, limit: int, out: Path) -> None:
    j = requests.get(f"https://zenodo.org/api/records/{rec}", headers=UA, timeout=120).json()
    (out / f"zenodo-{rec}.json").write_text(json.dumps(j, indent=1))
    md = j.get("metadata", {})
    L = [f"# Zenodo {rec}", f"title: {md.get('title')}", f"version: {md.get('version')}; published {md.get('publication_date')}",
         f"licence (as the record gives it): {json.dumps(md.get('license'))}", f"doi: {j.get('doi')}; concept doi {j.get('conceptdoi')}", ""]
    files = j.get("files", [])
    L.append(f"{len(files)} files, {sum(f.get('size', 0) for f in files)} bytes")
    for f in files:
        L.append(f"- {f['key']}  {f['size']}")
    opened, rx = 0, re.compile(pattern)
    for f in files:
        key, url = f["key"], f["links"]["self"]
        try:
            if key.lower().endswith(TEXT_EXT) and f["size"] < 3_000_000:
                (out / f"zenodo-{rec}-{key.replace('/', '_')}").write_bytes(requests.get(url, headers=UA, timeout=300).content)
            elif key.lower().endswith(".pdf") and f["size"] < 15_000_000:
                (out / f"zenodo-{rec}-{key.replace('/', '_')}").write_bytes(requests.get(url, headers=UA, timeout=300).content)
            elif key.lower().endswith(".zip"):
                rf = RangeFile(url)
                with zipfile.ZipFile(rf) as z:
                    infos = z.infolist()
                    with open(out / f"zenodo-{rec}-{key.replace('/', '_')}.listing.csv", "w", newline="") as fh:
                        w = csv.writer(fh)
                        w.writerow(["name", "compressed", "size", "method"])
                        for i in infos:
                            w.writerow([i.filename, i.compress_size, i.file_size, i.compress_type])
                    L.append(f"\n{key}: {len(infos)} members, {sum(i.file_size for i in infos)} bytes unpacked; "
                             f"listing read with {rf.requests_made} range requests ({rf.bytes_read} bytes)")
                    for i in infos:
                        if opened >= limit or i.is_dir() or not rx.search(i.filename):
                            continue
                        if i.file_size > 300_000_000:
                            L.append(f"skipped {i.filename}: {i.file_size} bytes")
                            continue
                        opened += 1
                        if i.filename.lower().endswith((".tif", ".tiff")):
                            with tempfile.NamedTemporaryFile(suffix=".tif") as t:
                                t.write(z.read(i))
                                t.flush()
                                L.append("\n" + describe(t.name, f"{key} :: {i.filename} ({i.compress_size} bytes in the zip, {i.file_size} unpacked, method {i.compress_type})"))
                                try:
                                    L.append(repack(t.name))
                                except Exception as e:
                                    L.append(f"repack failed: {type(e).__name__}: {e}")
                        else:
                            (out / f"zenodo-{rec}-member-{Path(i.filename).name}").write_bytes(z.read(i)[:2_000_000])
                            L.append(f"\nkept member {i.filename} ({i.file_size} bytes)")
            elif key.lower().endswith((".tif", ".tiff")) and rx.search(key) and opened < limit:
                opened += 1
                L.append("\n" + describe("/vsicurl/" + url, key))
        except Exception as e:  # one bad file mustn't lose the rest
            L.append(f"\n{key}: FAILED {type(e).__name__}: {e}\n{traceback.format_exc(limit=3)}")
    (out / f"zenodo-{rec}.md").write_text("\n".join(L) + "\n")


def figshare(art: str, pattern: str, out: Path) -> None:
    j = requests.get(f"https://api.figshare.com/v2/articles/{art}", headers=UA, timeout=120).json()
    (out / f"figshare-{art}.json").write_text(json.dumps(j, indent=1))
    L = [f"# figshare {art}", f"title: {j.get('title')}", f"doi: {j.get('doi')}; version {j.get('version')}; "
         f"published {j.get('published_date')}; modified {j.get('modified_date')}",
         f"licence (as the record gives it): {json.dumps(j.get('license'))}", "", "description:", str(j.get("description")), ""]
    files = j.get("files", [])
    L.append(f"{len(files)} files, {sum(f.get('size', 0) for f in files)} bytes")
    for f in files:
        L.append(f"- {f['name']}  {f['size']}  {f.get('download_url')}")
    rx = re.compile(pattern)
    for f in files:
        if f["name"].lower().endswith((".tif", ".tiff")) and rx.search(f["name"]):
            try:
                L.append("\n" + describe("/vsicurl/" + f["download_url"], f"{f['name']} ({f['size']} bytes)"))
            except Exception as e:
                L.append(f"\n{f['name']}: FAILED {type(e).__name__}: {e}")
    (out / f"figshare-{art}.md").write_text("\n".join(L) + "\n")


def main(run_file: str, out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for line in Path(run_file).read_text().splitlines():
        p = line.split()
        if not p or p[0].startswith("#"):
            continue
        n += 1
        try:
            if p[0] == "ZENODO":
                zenodo(p[1], p[2] if len(p) > 2 else "$^", int(p[3]) if len(p) > 3 else 6, out)
            elif p[0] == "FIGSHARE":
                figshare(p[1], p[2] if len(p) > 2 else ".", out)
            elif p[0] == "TIF":
                (out / f"tif-{n}.md").write_text(describe("/vsicurl/" + p[1], p[1]) + "\n")
            else:
                (out / f"line-{n}.md").write_text(f"not understood: {line}\n")
        except Exception as e:
            (out / f"line-{n}-FAILED.md").write_text(f"{line}\n{type(e).__name__}: {e}\n{traceback.format_exc()}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
