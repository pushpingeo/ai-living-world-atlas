"""Scores find_datasets answers against the ranking reference set (tests/ranking/searches.yaml).

    python tests/ranking/score.py --answers answers.json [--failing failing.txt] [--out score.json]

answers.json: {search id: find_datasets result (its `results` list, or the whole answer)}, as ranking-eval.yml
writes it. failing.txt: dataset ids whose data endpoints all fail today (from the liveness state), one per line.

Per search: `rank` of the first result whose publisher matches `expect` and whose title matches `title` where the search
has one (1-based; a match folded under a better result, in `also_available_from`, counts at that result's rank and is
marked `folded`), or None if not in the top 20. `wrong_layer`: the right body came up above that (or came up alone)
with a layer that isn't the one asked for.
Measured, per split and market:
  top3      the expected body in the top 3
  missed    not in the top 20 (the costly failure for Tobler: it never sees the source)
  copy_above  an Esri copy (publisher_type curated-collection) ranked above the expected body
  failing_top5  a dataset failing today in the top 5
  mrr       mean reciprocal rank (0 when missed)
Held-back searches are reported as aggregates only; their per-search lines are printed only with --show-held.
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
TOP = 20


def load_searches(path=HERE / "searches.yaml"):
    return [s for s in yaml.safe_load(open(path))["searches"] if not s.get("retired")]


def results_of(answer):
    if answer is None:
        return None
    if isinstance(answer, dict):
        return answer.get("results")
    return answer


def score_one(search, answer, failing=frozenset()):
    res = results_of(answer)
    if res is None:
        return {"id": search["id"], "error": (answer or {}).get("error", "no answer") if isinstance(answer, dict) else "no answer"}
    rx = re.compile(search["expect"], re.I)
    tx = re.compile(search["title"], re.I) if search.get("title") else None
    body = lambda r: bool(rx.search(r.get("publisher") or ""))
    layer = lambda t: tx is None or bool(tx.search((t or "").replace("_", " ")))
    rank, folded, copy_above, wrong = None, False, False, False
    for i, r in enumerate(res[:TOP], 1):
        if body(r) and layer(r.get("title")):
            rank = i; break
        # a folded entry has its parent's title unless it carries its own
        if any(body(a) and layer(a.get("title") or r.get("title")) for a in r.get("also_available_from") or []):
            rank, folded = i, True; break
        wrong = wrong or body(r)
        if r.get("publisher_type") == "curated-collection":
            copy_above = True
    return {"id": search["id"], "market": search["market"], "split": search["split"], "rank": rank, "folded": folded,
            "top3": rank is not None and rank <= 3, "missed": rank is None,
            "copy_above": bool(copy_above and rank is not None), "wrong_layer": wrong,
            "failing_top5": any(r.get("id") in failing for r in res[:5]),
            "first": [f"{r.get('publisher', '')[:40]} | {r.get('title', '')[:50]}" for r in res[:3]]}


def aggregate(rows):
    ok = [r for r in rows if "error" not in r]
    n = len(ok)
    if not n:
        return {"n": 0, "errors": len(rows)}
    return {"n": n, "errors": len(rows) - n,
            "top3": sum(r["top3"] for r in ok), "missed": sum(r["missed"] for r in ok),
            "copy_above": sum(r["copy_above"] for r in ok), "failing_top5": sum(r["failing_top5"] for r in ok),
            "wrong_layer": sum(r["wrong_layer"] for r in ok),
            "mrr": round(sum(1 / r["rank"] for r in ok if r["rank"]) / n, 3)}


def score(searches, answers, failing=frozenset()):
    rows = [score_one(s, answers.get(s["id"]), failing) for s in searches]
    groups = defaultdict(list)
    for r, s in zip(rows, searches):
        groups[(s["split"], "all")].append(r)
        groups[(s["split"], s["market"])].append(r)
    return rows, {f"{k[0]}/{k[1]}": aggregate(v) for k, v in sorted(groups.items())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", required=True)
    ap.add_argument("--failing", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--show-held", action="store_true")
    a = ap.parse_args(argv)
    answers = json.load(open(a.answers))
    failing = frozenset(open(a.failing).read().split()) if a.failing else frozenset()
    rows, agg = score(load_searches(), answers, failing)
    print("| group | n | top 3 | missed (not in top 20) | Esri copy above | failing in top 5 | wrong layer first | MRR |")
    print("|---|---|---|---|---|---|---|---|")
    for k, v in agg.items():
        if v["n"]:
            print(f"| {k} | {v['n']} | {v['top3']} | {v['missed']} | {v['copy_above']} | {v['failing_top5']} | {v['wrong_layer']} | {v['mrr']} |"
                  + (f" ({v['errors']} errors)" if v["errors"] else ""))
    print()
    for r in rows:
        if str(r.get("split")).startswith("held") and not a.show_held:
            continue
        if "error" in r:
            print(f"- {r['id']}: ERROR {r['error']}"); continue
        where = "missed" if r["missed"] else f"#{r['rank']}" + (" (folded)" if r["folded"] else "")
        print(f"- {r['id']}: {where}" + ("; Esri copy above" if r["copy_above"] else "") + ("; failing in top 5" if r["failing_top5"] else "")
              + ("; right body, wrong layer above" if r["wrong_layer"] else "")
              + f"  [top: {' / '.join(r['first'])}]")
    if a.out:
        Path(a.out).write_text(json.dumps({"aggregate": agg, "searches": rows}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
