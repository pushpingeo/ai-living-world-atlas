"""Scores a ranking on this machine, before anything is deployed or loaded (standing step 5, 23 Dec 2026): the Worker's own
find_datasets against a local copy of the database.

    bash .github/actions-fetch.sh                                   # the published index in /tmp/pub (~3 min)
    git show origin/results/views:views.parquet > /tmp/views.parquet
    python -m atlas.api_data --datasets /tmp/pub/datasets.parquet --tags /tmp/pub/tags.parquet --layers /tmp/pub/layers.parquet \\
        --only-passing --standing --views /tmp/views.parquet --out /tmp/api.sql --built local
    python tests/ranking/local.py load /tmp/api.sql /tmp/d1.sqlite
    python tests/ranking/local.py score /tmp/d1.sqlite                    # development searches: today's order, then standing
    python tests/ranking/local.py score /tmp/d1.sqlite --split held       # the held-back ones: once, when the weights are final

The held-back searches are there to say how a change does on searches it wasn't shaped by. Scoring them while still choosing
weights uses that up, so the split has to be asked for by name and prints totals only.
"""
import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score as scorer  # noqa: E402


def load(sql: str, db: str) -> None:
    Path(db).unlink(missing_ok=True)
    c = sqlite3.connect(db)
    c.execute("pragma journal_mode=off"); c.execute("pragma synchronous=off")
    buf = []
    for line in open(sql, encoding="utf-8"):
        buf.append(line)
        if line.rstrip().endswith(";"):
            st = "".join(buf); buf = []
            if st.startswith(("INSERT", "DELETE")):
                c.execute(st)
            else:
                c.commit(); c.executescript(st)
    c.commit(); c.execute("analyze"); c.commit()


def ask(db: str, calls: dict, worker: str | None = None) -> dict:
    r = subprocess.run(["node", str(HERE.parent / "find_driver.mjs")], input=json.dumps({"db": str(db), "calls": calls, "worker": worker}),
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("load"); l.add_argument("sql"); l.add_argument("db")
    s = sub.add_parser("score"); s.add_argument("db"); s.add_argument("--split", choices=["dev", "held", "dev-local", "held-local", "dev-us2", "held-us2"], default="dev"); s.add_argument("--out", default="")
    a = ap.parse_args()
    if a.cmd == "load":
        return load(a.sql, a.db)
    S = [x for x in scorer.load_searches() if x["split"] == a.split]
    failing = frozenset(i for (i,) in sqlite3.connect(a.db).execute("SELECT id FROM datasets WHERE health = 'failing'"))
    got, keep = {}, {}
    print("| order | group | n | top 3 | missed | Esri copy above | failing in top 5 | wrong layer first | MRR |\n|---|---|---|---|---|---|---|---|---|")
    for rank in ("fit", "standing"):
        rows, agg = scorer.score(S, ask(a.db, {x["id"]: {**x["where"], **x["ask"], "limit": scorer.TOP, "rank": rank} for x in S}), failing)
        got[rank], keep[rank] = {r["id"]: r for r in rows}, agg
        for k, v in agg.items():
            print(f"| {rank} | {k} | {v['n']} | {v['top3']} | {v['missed']} | {v['copy_above']} | {v['failing_top5']} | {v['wrong_layer']} | {v['mrr']} |")
    moved = [(i, got["fit"][i].get("rank"), got["standing"][i].get("rank")) for i in got["fit"]]
    pos = lambda r: r or 99
    print(f"\nbetter {sum(pos(n) < pos(o) for _, o, n in moved)}, worse {sum(pos(n) > pos(o) for _, o, n in moved)}, same {sum(pos(n) == pos(o) for _, o, n in moved)}")
    if a.split.startswith("dev"):
        for i, o, n in moved:
            print(f"- {i}: {o or 'missed'} -> {n or 'missed'}" + ("  WORSE" if pos(n) > pos(o) else ""))
    if a.out:
        Path(a.out).write_text(json.dumps({"split": a.split, "aggregate": keep}, indent=1))


if __name__ == "__main__":
    main()
