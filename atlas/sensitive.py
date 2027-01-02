"""Published datasets that look like records about private people (Rob's call, 2 Jan 2027: tag them, don't drop them).

The atlas points at other people's services; it doesn't host this data. But it shouldn't help anyone find it, or pass it on:
  - find_datasets and the viewer leave these out. An id still opens with get_dataset, which says `sensitive: true`.
  - fetch_features refuses them, because it relays records through our Worker.
There is no filter for the tag and it isn't in any published file, so nobody can ask for the list.

vocab/sensitive.txt holds the endpoints as hashes, because this repo is public. That stops it being a ready-made list; it isn't
secrecy, since anyone with the whole index could hash every endpoint and compare. Endpoints, not dataset ids: an id can change
when layers are regrouped. The readable list, with what was counted, is in the claude.ai project.

python -m atlas.sensitive add < uids.txt    (one endpoint uid a line)
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

LIST = Path(__file__).resolve().parent.parent / "vocab" / "sensitive.txt"


def mark(uid: str) -> str:
    return hashlib.sha256(f"atlas-sensitive|{uid}".encode()).hexdigest()[:24]


def read(path: Path = LIST) -> frozenset:
    """A missing or empty list stops the publish: carrying on would quietly put these datasets back in search."""
    marks = frozenset(x.strip() for x in Path(path).read_text().splitlines() if x.strip() and not x.startswith("#"))
    if not marks:
        raise SystemExit(f"::error::{path} is empty")
    return marks


def dataset_ids(ds, marks: frozenset | None = None) -> set[str]:
    """ds: dataset_id and endpoints (JSON). The ids holding any endpoint on the list."""
    marks = read() if marks is None else marks
    return {did for did, eps in zip(ds["dataset_id"], ds["endpoints"])
            if any(e.get("uid") and mark(e["uid"]) in marks for e in json.loads(eps or "[]"))}


def add(uids, path: Path = LIST) -> int:
    old = Path(path).read_text().splitlines() if Path(path).exists() else ["# Endpoints about private people, hashed (atlas/sensitive.py)."]
    head, have = [x for x in old if x.startswith("#")], {x for x in old if x and not x.startswith("#")}
    new = have | {mark(u.strip()) for u in uids if u.strip()}
    Path(path).write_text("\n".join(head + sorted(new)) + "\n")
    return len(new) - len(have)


if __name__ == "__main__":
    if sys.argv[1:] != ["add"]:
        sys.exit(__doc__)
    print(f"{add(sys.stdin)} added")
