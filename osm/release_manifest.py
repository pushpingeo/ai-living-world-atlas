"""A manifest for one release that never changes (Tobler's ask, 16 Dec 2026, so it can pin a release).

Takes a market manifest (osm/<market>.json, as publish.py writes it) and adds to every file of every region (the
FlatGeobuf and the GeoParquet beside it) the bytes' SHA-256 and the object's R2 ETag and size, read from the bucket
itself, so the hashes are of what is served. Everything else is copied as it is. The result is uploaded once to
osm/<market>/<release>.json, before the market manifest moves on, and never overwritten (osm.yml; osm-pin.yml back-fills
releases published before this).

    python3 osm/release_manifest.py --manifest m.json --out pinned.json [--known older-pinned.json ...] [--workers 8]

--known: release manifests already made; a file whose path and ETag match one there isn't downloaded again (a carried
extract points into an older release). A file whose size in the bucket differs from the manifest's `bytes`, or that
isn't there, fails the run: a pin must never name bytes nobody checked.

Env: BUCKET, R2_ENDPOINT and the S3 credentials from osm/r2-s3-env.sh.
"""
import argparse
import hashlib
import json
import os
import posixpath
import sys
from concurrent.futures import ThreadPoolExecutor

CHUNK = 8 * 1024 * 1024


def file_paths(manifest):
    """(region id, group, kind, path, manifest bytes or None) for every file the manifest names."""
    base = manifest.get("base") or ""
    for r in manifest.get("regions", []):
        for g, f in r.get("files", {}).items():
            yield r["id"], g, "fgb", posixpath.join(base, f["path"]) if base else f["path"], f.get("bytes")
            if f.get("parquet"):
                yield r["id"], g, "parquet", posixpath.join(base, f["parquet"]) if base else f["parquet"], None


def known_hashes(paths):
    """{path: {sha256, etag, size}} from release manifests already made."""
    out = {}
    for p in paths:
        m = json.load(open(p))
        for r in m.get("regions", []):
            for f in r.get("files", {}).values():
                if f.get("sha256"):
                    out[f["path"]] = {"sha256": f["sha256"], "etag": f["etag"], "size": f["size"]}
                if f.get("parquet") and f.get("parquet_sha256"):
                    out[f["parquet"]] = {"sha256": f["parquet_sha256"], "etag": f["parquet_etag"], "size": f["parquet_size"]}
    return out


def s3_client():
    import boto3
    from botocore.config import Config
    return boto3.client("s3", endpoint_url=os.environ["R2_ENDPOINT"],
                        config=Config(retries={"max_attempts": 8, "mode": "adaptive"}, max_pool_connections=32))


def hash_object(s3, bucket, key, known=None):
    """{sha256, etag, size} for one object; reuses `known` when the ETag still matches."""
    head = s3.head_object(Bucket=bucket, Key=key)
    etag, size = head["ETag"].strip('"'), head["ContentLength"]
    if known and known["etag"] == etag and known["size"] == size:
        return {"sha256": known["sha256"], "etag": etag, "size": size, "reused": True}
    body = s3.get_object(Bucket=bucket, Key=key, IfMatch=head["ETag"])["Body"]
    h, n = hashlib.sha256(), 0
    for chunk in iter(lambda: body.read(CHUNK), b""):
        h.update(chunk); n += len(chunk)
    if n != size:
        raise RuntimeError(f"{key}: read {n} bytes, the bucket says {size}")
    return {"sha256": h.hexdigest(), "etag": etag, "size": size, "reused": False}


def pin(manifest, hashes):
    """The manifest with each file's hashes added (pure: tests call this). `hashes` is {path: {sha256, etag, size}},
    paths relative to the manifest as in `files`. Raises if a file is missing or its size disagrees."""
    out = json.loads(json.dumps(manifest))
    problems = []
    for r in out.get("regions", []):
        for g, f in r.get("files", {}).items():
            h = hashes.get(f["path"])
            if not h:
                problems.append(f"{r['id']}/{g}: {f['path']} not in the bucket"); continue
            if f.get("bytes") is not None and f["bytes"] != h["size"]:
                problems.append(f"{r['id']}/{g}: {f['path']} is {h['size']} bytes in the bucket, the manifest says {f['bytes']}")
            f.update({"sha256": h["sha256"], "etag": h["etag"], "size": h["size"]})
            if f.get("parquet"):
                q = hashes.get(f["parquet"])
                if not q:
                    problems.append(f"{r['id']}/{g}: {f['parquet']} not in the bucket"); continue
                f.update({"parquet_sha256": q["sha256"], "parquet_etag": q["etag"], "parquet_size": q["size"]})
    if problems:
        raise ValueError("; ".join(problems[:20]) + (f" (and {len(problems) - 20} more)" if len(problems) > 20 else ""))
    out["pinned"] = {"about": "This release's manifest as published, with each file's SHA-256, R2 ETag and size read from "
                              "the bucket. It is never overwritten; the files it names are deleted 200 days after upload.",
                     "hash": "sha256"}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--known", action="append", default=[])
    ap.add_argument("--prefix", default="osm/", help="key prefix of the manifest's folder in the bucket")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    m = json.load(open(a.manifest))
    files = list(file_paths(m))
    known = known_hashes(a.known)
    bucket, s3 = os.environ["BUCKET"], s3_client()

    def one(item):
        _, _, _, path, _ = item
        key = a.prefix + path
        try:
            return path, hash_object(s3, bucket, key, known.get(path))
        except Exception as e:  # noqa: BLE001 - reported, and the run fails below
            if getattr(e, "response", {}).get("Error", {}).get("Code") in ("404", "NoSuchKey"):
                return path, None
            raise
    with ThreadPoolExecutor(a.workers) as ex:
        got = dict(ex.map(one, files))
    hashes = {p: h for p, h in got.items() if h}
    pinned = pin(m, hashes)
    json.dump(pinned, open(a.out, "w"), separators=(",", ":"))
    read = sum(1 for h in hashes.values() if not h["reused"])
    gb = sum(h["size"] for h in hashes.values() if not h["reused"]) / 1e9
    print(f"{m['market']} {m['release']}: {len(hashes)} files pinned ({read} read, {gb:.1f} GB; {len(hashes) - read} from earlier pins)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
