"""Dataset detail shards on R2 (phase 0 of the robustness plan, 15 Dec 2026).

The MCP Worker's get_dataset and fetch_features read each dataset's details from a shard (dz/<xxx>.json.gz, written by
atlas/viewer_data.py). Until 15 Dec it read them from GitHub Pages, which on 13 Dec served 1,478 of them empty and on
15 Dec answered the live check with 429s. Now the pages build also puts them in R2 (bucket atlas-data, prefix details/)
and the Worker reads them through its R2 binding, falling back to Pages.

Layout on R2, written so a reader never sees half a build:
  details/dz/<xxx>.<hash>.json.gz   one object per shard version, named by its content hash; never overwritten. An
                                    unchanged shard keeps its object, so a build uploads only what changed.
  details/current.json              the manifest: which object holds each shard. Written last, after every object it
                                    names has been listed back from R2 with a size above zero.
  details/manifests/<stamp>.json    a copy of every manifest, for a look back or a rollback (copy one over current.json).

Nothing here deletes. Old shard objects stay until a prune is agreed (HANDOVER, Rob's calls).

  python -m atlas.shards_r2 stage  --data _site/data --out /tmp/r2 --commit SHA --run ID
  python -m atlas.shards_r2 verify --manifest /tmp/r2/manifest.json --listing listing.txt
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import time
from pathlib import Path

PREFIX = "details/"
MANIFEST_VERSION = 1
SHARD = re.compile(r"^([0-9a-z]{3})\.json\.gz$")


def object_key(shard: str, digest: str) -> str:
    """The R2 key of one shard version. The Worker builds the same string (worker/src/index.js, detailsKey)."""
    return f"{PREFIX}dz/{shard}.{digest}.json.gz"


def stage(data: Path, out: Path, commit: str = "", run: str = "", built: str = "") -> dict:
    """Copies each dz shard to out/dz/<xxx>.<hash>.json.gz and writes out/manifest.json. Refuses an empty shard or a
    build with no shards: a manifest that names nothing would make every get_dataset fall back or miss."""
    src = data / "dz"
    files = sorted(p for p in src.iterdir() if p.is_file()) if src.is_dir() else []
    if not files:
        raise SystemExit(f"no detail shards under {src}")
    dz_out = out / "dz"
    if out.exists():
        shutil.rmtree(out)
    dz_out.mkdir(parents=True)
    shards, total = {}, 0
    for p in files:
        m = SHARD.match(p.name)
        if not m:
            raise SystemExit(f"unexpected file in dz/: {p.name}")
        b = p.read_bytes()
        if not b:
            raise SystemExit(f"empty detail shard {p.name}")
        digest = hashlib.sha256(b).hexdigest()[:16]
        shards[m.group(1)] = {"h": digest, "bytes": len(b)}
        (dz_out / f"{m.group(1)}.{digest}.json.gz").write_bytes(b)
        total += len(b)
    manifest = {
        "version": MANIFEST_VERSION,
        "built": built or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "commit": commit,
        "run": run,
        "count": len(shards),
        "bytes": total,
        "dz": {k: v["h"] for k, v in shards.items()},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, separators=(",", ":")), encoding="utf-8")
    return manifest


def parse_listing(text: str) -> dict:
    """`aws s3 ls --recursive` output -> {key: size}. Lines are 'date time size key'."""
    sizes = {}
    for line in text.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4 and parts[2].isdigit():
            sizes[parts[3]] = int(parts[2])
    return sizes


def verify(manifest: dict, sizes: dict) -> list[str]:
    """Problems that must stop current.json being written: a shard object the manifest names that R2 doesn't have,
    or has empty."""
    bad = []
    for shard, digest in sorted(manifest["dz"].items()):
        key = object_key(shard, digest)
        if key not in sizes:
            bad.append(f"missing on R2: {key}")
        elif sizes[key] <= 0:
            bad.append(f"empty on R2: {key}")
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stage")
    s.add_argument("--data", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--commit", default="")
    s.add_argument("--run", default="")
    v = sub.add_parser("verify")
    v.add_argument("--manifest", type=Path, required=True)
    v.add_argument("--listing", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "stage":
        m = stage(a.data, a.out, a.commit, a.run)
        print(f"{m['count']} detail shards, {m['bytes'] / 1e6:.0f} MB, staged in {a.out}")
        return 0
    m = json.loads(a.manifest.read_text(encoding="utf-8"))
    bad = verify(m, parse_listing(a.listing.read_text(encoding="utf-8")))
    for line in bad[:20]:
        print(line, file=sys.stderr)
    if bad:
        print(f"{len(bad)} of {m['count']} shards not on R2: current.json not written", file=sys.stderr)
        return 1
    print(f"all {m['count']} shards on R2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
