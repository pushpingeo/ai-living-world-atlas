"""Dated snapshots of the hosted copies that never change (Tobler's ask, 16 Dec 2026, so it can pin a version).

Each conversion in files/<id>/ (atlas/files.py) is published to R2 `atlas-data` as files/<id>/<converted>/: the tiles
byte for byte, then an index.json that is the copy's own index plus each tile's SHA-256 and size, and the
`conversion` record (how the copy reached WGS 84) in `atlas_source`. Never overwritten: a snapshot that is already there
with the same index is left alone, and one there with a different index fails the run. `data/f/<id>/` on Pages stays
"the newest" until robustness phase 4 retires it.

    python -m atlas.snapshots plan   [--source-dir DIR] [ids...]   # what would go up, with the conversion records
    python -m atlas.snapshots upload [--source-dir DIR] [ids...]   # put them in R2 (env: BUCKET, R2_ENDPOINT, S3 keys)

Copies converted before files.py recorded `conversion` (12 Dec) have none in their index. For those the record is
worked out the way files.py decides it: from the spec where that settles it (easting/northing columns: the source CRS;
lon/lat columns: no conversion), else from the CRS stated in the publisher's current file (--source-dir, downloaded by
files-snapshot.yml), never by converting again. `conversion_basis` says which.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

import yaml

from atlas.files import ROOT, conversion_record, open_source

ROW_BASED = re.compile(r"\.(accdb|xlsx|xls)$", re.I)
PUBLIC_BASE = "https://data.asktobler.com/"


def spec_for(copy_id: str) -> dict | None:
    p = ROOT / "vocab" / "files" / f"{copy_id}.yaml"
    return yaml.safe_load(p.read_text()) if p.exists() else None


def conversion_from_spec(spec: dict):
    """The conversion files.py records, where the spec alone settles it (row-based sources); else None."""
    member = spec["source"].split("!")[-1]
    if not ROW_BASED.search(member):
        return None
    if spec.get("easting"):
        return conversion_record(int(spec.get("source_crs", 27700)))
    return "none (the source gave lon/lat; its datum isn't stated)"


def conversion_from_file(spec: dict, src_dir: Path):
    """The conversion files.py records for a vector source, from the CRS its file states (read, not converted)."""
    import pyogrio
    from pyproj import CRS
    f, _ = open_source(src_dir, spec["source"])
    info = pyogrio.read_info(f, layer=spec.get("layer")) if spec.get("layer") else pyogrio.read_info(f)
    crs = info.get("crs")
    if crs and CRS.from_user_input(crs).to_epsg() != 4326:
        return conversion_record(crs)
    return "none (the source was in WGS 84)" if crs else "none (the source stated no CRS; read as WGS 84)"


def conversion_for(copy_id: str, index: dict, src_dir: Path | None, today: str):
    """(conversion, basis) for a copy's snapshot."""
    a = index.get("atlas_source", {})
    if a.get("conversion") is not None:
        return a["conversion"], "recorded by atlas/files.py when the copy was converted"
    spec = spec_for(copy_id)
    if spec is None:
        return None, "not recorded: no spec for this copy in vocab/files/"
    c = conversion_from_spec(spec)
    if c is not None:
        return c, (f"worked out on {today} from the spec (vocab/files/{copy_id}.yaml), as files.py decides it; the copy "
                   f"was converted on {a.get('converted')}, before files.py recorded this")
    name = spec["source"].split("!")[0]
    if not src_dir or not (src_dir / name).exists():
        return None, "not recorded: converted before files.py recorded it, and the publisher's file wasn't read for this snapshot"
    c = conversion_from_file(spec, src_dir)
    return c, (f"worked out on {today} from the CRS stated in the publisher's file as downloaded that day, as files.py "
               f"decides it (not converted again); the copy was converted on {a.get('converted')}, before files.py recorded this")


def build(copy_id: str, src_dir: Path | None = None, today: str | None = None) -> tuple[str, dict, list]:
    """(snapshot date, snapshot index, [(tile name, bytes)]) for files/<id>/ as it is now. Tiles are read, never
    rewritten; the index gains each tile's sha256 and bytes, the conversion and a `snapshot` block."""
    today = today or date.today().isoformat()
    d = ROOT / "files" / copy_id
    index = json.loads((d / "index.json").read_text())
    snap_date = index["atlas_source"]["converted"]
    tiles, out = [], json.loads(json.dumps(index))
    for t in out["tiles"]:
        name = f"{t['key']}.json.gz"
        data = (d / name).read_bytes()
        t["sha256"], t["bytes"] = hashlib.sha256(data).hexdigest(), len(data)
        tiles.append((name, data))
    conv, basis = conversion_for(copy_id, index, src_dir, today)
    out["atlas_source"]["conversion"] = conv
    out["atlas_source"]["conversion_basis"] = basis
    out["snapshot"] = {"date": snap_date, "of": f"files/{copy_id}/", "made": today,
                       "about": "A copy that never changes: these tiles are kept as published (each tile's SHA-256 is in "
                                "tiles[]), and this folder is never overwritten. Newer conversions go in newer folders."}
    return snap_date, out, tiles


def index_bytes(index: dict) -> bytes:
    return json.dumps(index, separators=(",", ":"), ensure_ascii=False).encode()


def copy_ids(args_ids: list) -> list:
    return args_ids or sorted(p.parent.name for p in (ROOT / "files").glob("*/index.json"))


def upload(copy_id: str, snap_date: str, index: dict, tiles: list, s3, bucket: str) -> str:
    """'up', 'same' (already there, identical) or raises if a different snapshot is there."""
    prefix = f"files/{copy_id}/{snap_date}/"
    body = index_bytes(index)
    try:
        have = s3.get_object(Bucket=bucket, Key=prefix + "index.json")["Body"].read()
    except s3.exceptions.NoSuchKey:
        have = None
    if have is not None:
        old = json.loads(have)
        for o in (old, json.loads(body)):
            o.get("snapshot", {}).pop("made", None)
        if [t.get("sha256") for t in old["tiles"]] == [t["sha256"] for t in index["tiles"]]:
            return "same"
        raise RuntimeError(f"{prefix} is already in the bucket with different tiles; a snapshot is never overwritten")
    for name, data in tiles:
        s3.put_object(Bucket=bucket, Key=prefix + name, Body=data, ContentType="application/gzip",
                      CacheControl="public, max-age=31536000, immutable")
    # the index last, so a reader never finds an index whose tiles aren't there yet
    s3.put_object(Bucket=bucket, Key=prefix + "index.json", Body=body, ContentType="application/json",
                  CacheControl="public, max-age=31536000, immutable")
    return "up"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["plan", "upload"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--source-dir", type=Path)
    ap.add_argument("--out", type=Path, help="plan: write the summary here as JSON")
    a = ap.parse_args(argv)
    s3 = None
    if a.action == "upload":
        import boto3
        s3 = boto3.client("s3", endpoint_url=os.environ["R2_ENDPOINT"])
    summary, bad = [], 0
    for cid in copy_ids(a.ids):
        snap_date, index, tiles = build(cid, a.source_dir)
        conv = index["atlas_source"]["conversion"]
        line = {"id": cid, "snapshot": snap_date, "tiles": len(tiles), "bytes": sum(len(b) for _, b in tiles),
                "features": index["count"], "conversion": conv, "conversion_basis": index["atlas_source"]["conversion_basis"],
                "url": f"{PUBLIC_BASE}files/{cid}/{snap_date}/index.json"}
        if s3 is not None:
            try:
                line["result"] = upload(cid, snap_date, index, tiles, s3, os.environ["BUCKET"])
            except Exception as e:  # noqa: BLE001 - reported, the run fails at the end
                line["result"] = f"failed: {e}"; bad += 1
        summary.append(line)
        op = conv.get("operation") if isinstance(conv, dict) else conv
        print(f"{cid} {snap_date}: {len(tiles)} tiles; conversion: {op}" + (f"; {line['result']}" if "result" in line else ""))
    if a.out:
        a.out.write_text(json.dumps(summary, indent=1))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
