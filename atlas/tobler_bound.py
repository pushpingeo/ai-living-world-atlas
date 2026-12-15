"""The dataset ids Tobler binds, which a publish must not lose (contract rule of 15 Dec 2026, docs/mcp-tools.md).

Two versions of Tobler read the atlas at once: the release on asktobler.com (a v1, v2... tag) and main on
beta.asktobler.com. Every `atlas_id` in either checkout's catalogue/ (catalogue/*.json and catalogue/config/*.json,
the same files Tobler's own nightly check reads, scripts/atlas-contract.mjs) is held: combine.py keeps it answering
even if it fails the quality bar, its endpoints retire or an earlier wave covers it. Once neither main nor the newest
release binds an id, the hold ends by itself.

python -m atlas.tobler_bound --out /tmp/pub/bound.txt [--fallback vocab/tobler_bound.txt]

If GitHub can't be reached, the committed list (vocab/tobler_bound.txt) is used, with a warning. Refresh it with
--snapshot after Tobler binds something new; a stale list only means a new id isn't held yet.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = "https://github.com/pushpingeo/tobler"
DIRS = ["catalogue/config", "catalogue"]


def ids_from_dir(root: Path) -> dict[str, set[str]]:
    """atlas_id -> the files that bind it, from one Tobler checkout."""
    out: dict[str, set[str]] = {}

    def walk(o, f):
        if isinstance(o, list):
            for v in o:
                walk(v, f)
        elif isinstance(o, dict):
            for k, v in o.items():
                if k == "atlas_id" and isinstance(v, str):
                    out.setdefault(v, set()).add(f)
                else:
                    walk(v, f)

    for d in DIRS:
        p = root / d
        if p.is_dir():
            for f in sorted(p.glob("*.json")):
                walk(json.loads(f.read_text()), f"{d}/{f.name}")
    return out


def newest_release(tags: list[str]) -> str | None:
    """'v12' beats 'v9'; tags that aren't v<number> (or v<n>.<m>) are ignored."""
    best, key = None, None
    for t in tags:
        m = re.fullmatch(r"v(\d+)(?:\.(\d+))?", t)
        if m:
            k = (int(m.group(1)), int(m.group(2) or 0))
            if key is None or k > key:
                best, key = t, k
    return best


def _git(*args: str, cwd: str | None = None) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True, timeout=300).stdout


def _checkout(ref: str | None, into: Path) -> Path:
    args = ["clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse"]
    if ref:
        args += ["--branch", ref]
    _git(*args, REPO, str(into))
    _git("sparse-checkout", "set", *DIRS, cwd=str(into))
    return into


def fetch() -> tuple[dict[str, set[str]], list[str]]:
    """Bound ids from main and the newest release tag, and the refs read."""
    tags = [ln.split("refs/tags/")[1].removesuffix("^{}") for ln in _git("ls-remote", "--tags", REPO).splitlines() if "refs/tags/" in ln]
    rel = newest_release(tags)
    ids: dict[str, set[str]] = {}
    refs = []
    with tempfile.TemporaryDirectory() as tmp:
        for ref in ([None, rel] if rel else [None]):
            root = _checkout(ref, Path(tmp) / (ref or "main"))
            name = ref or "main"
            refs.append(f"{name} {_git('rev-parse', '--short', 'HEAD', cwd=str(root)).strip()}")
            for i, files in ids_from_dir(root).items():
                ids.setdefault(i, set()).update(f"{name}:{f}" for f in files)
    return ids, refs


def write(path: Path, ids: dict[str, set[str]], refs: list[str]) -> None:
    lines = [f"# Dataset ids Tobler binds ({', '.join(refs)}); see atlas/tobler_bound.py"]
    lines += [f"{i}  # {', '.join(sorted(f))}" for i, f in sorted(ids.items())]
    path.write_text("\n".join(lines) + "\n")


def read(path: Path) -> set[str]:
    return {ln.split("#")[0].strip() for ln in path.read_text().splitlines() if ln.split("#")[0].strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--fallback", default="vocab/tobler_bound.txt")
    ap.add_argument("--snapshot", action="store_true", help="also rewrite the committed fallback list")
    a = ap.parse_args()
    try:
        ids, refs = fetch()
        if not ids:
            raise RuntimeError("no atlas_id found in Tobler's catalogue/")
        write(Path(a.out), ids, refs)
        if a.snapshot:
            write(Path(a.fallback), ids, refs)
        print(f"tobler_bound: {len(ids)} ids held ({', '.join(refs)})", flush=True)
    except Exception as e:  # noqa: BLE001 — a GitHub outage must not stop the publish; the committed list stands in
        Path(a.out).write_text(Path(a.fallback).read_text())
        print(f"::warning::tobler_bound: couldn't read Tobler's repo ({e}); using {a.fallback} "
              f"({len(read(Path(a.fallback)))} ids)", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
