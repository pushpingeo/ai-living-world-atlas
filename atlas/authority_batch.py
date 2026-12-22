"""The one-off model pass for publisher levels (standing step 3c): Haiku through the Message Batches API, one request
a name, for the names atlas/authority.py's rules can't place. Rob's yes, 22 Dec 2026.

python -m atlas.authority_batch --names runs/authority-names.jsonl --out out [--batch-id ID]

Control names (an `expected` level) are mixed in without being marked, so the pass is scored on names whose level is
already known. A name that fails is sent once more. Writes answers.jsonl, SCORE.md and COST.md. Nothing reads the
answers until they've been looked at and written to vocab/authority_model.csv; no answer gives a top level.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import pandas as pd

from .tag_batch import API, BATCH_PRICE, MODEL, _req

LEVELS = ["national-authority", "national", "regional", "local", "academic", "other", "unknown"]
MAX_NAMES = 8000  # about $0.40; Rob approved under $1

SYSTEM = """You sort the publishers of public map services by what kind of body each one is. You are given a publisher's name as it appears in a catalogue, the country code of its data (blank if unknown), the servers it is on, and a few layer titles. Names are in many languages, may be a department inside a larger body, a server address, a credit line naming several bodies, or a person.

Levels:
- national-authority: the body that holds the official job for its subject for a whole country, or between countries: the national mapping agency, geological survey, met office, hydrographic office, statistics office, or national environment, nature or heritage agency.
- national: any other central government ministry, agency or national public body, including its local field offices (a French DDT or DREAL, a federal research institute's data service), and intergovernmental bodies.
- regional: states, provinces, Länder, cantons, autonomous communities, devolved governments, and their departments and agencies; river basin authorities; a French région.
- local: municipalities, cities, counties, districts, départements councils, metropolitan areas, islands' councils, and their departments.
- academic: universities, research institutes, museums.
- other: companies, charities, NGOs, associations, partnerships, private people.
- unknown: the name and servers don't tell you.

Rules:
- Judge the body named, not the software or the hosting company. If the name is a server address, work out whose server it is.
- A department belongs to the level of the government it is part of. A cantonal or Land office is regional, a federal one national.
- If a credit line names several bodies, use the one that made the data.
- The country code can be wrong. The name and server count for more.
- Don't guess: choose unknown when you can't tell, and set sure to false when you are choosing between two levels."""

TOOL = {"name": "record_level", "description": "Record the level of the publisher.", "input_schema": {
    "type": "object", "required": ["body", "level", "sure"],
    "properties": {
        "body": {"type": "string", "description": "What the body is, in English, in under 12 words"},
        "level": {"type": "string", "enum": LEVELS},
        "sure": {"type": "boolean", "description": "false when choosing between two levels"}}}}


def request(i: int, r: dict) -> dict:
    lines = [f"Publisher: {str(r['publisher'])[:300]}", f"Country: {r.get('country') or '(blank)'}", f"Servers: {', '.join(r.get('hosts') or [])}",
             "Layer titles: " + "; ".join(r.get("titles") or [])]
    return {"custom_id": f"n{i}", "params": {
        "model": MODEL, "max_tokens": 200, "system": SYSTEM, "tools": [TOOL], "tool_choice": {"type": "tool", "name": "record_level"},
        "messages": [{"role": "user", "content": "\n".join(lines)}]}}


def parse(j: dict) -> tuple[dict | None, dict]:
    res = j["result"]
    if res["type"] != "succeeded":
        return None, {}
    msg = res["message"]
    b = next((b for b in msg["content"] if b.get("type") == "tool_use"), None)
    inp = (b or {}).get("input") or {}
    ok = inp.get("level") in LEVELS
    return ({"level": inp["level"], "sure": bool(inp.get("sure")), "body": str(inp.get("body") or "")[:120]} if ok else None), msg.get("usage") or {}


def run(reqs: list[dict], out: Path, bid: str = "", wait_min: float = 300) -> tuple[dict, dict]:
    if not bid:
        bid = json.loads(_req("POST", API, {"requests": reqs}))["id"]
        with open(out / "BATCH_ID", "a") as f:
            f.write(bid + "\n")
        print(f"submitted {bid} with {len(reqs)} requests", flush=True)
    t0 = time.time()
    while True:
        st = json.loads(_req("GET", f"{API}/{bid}"))
        print(f"[{int(time.time() - t0)}s] {st['processing_status']} {st.get('request_counts')}", flush=True)
        if st["processing_status"] == "ended":
            break
        if time.time() - t0 > wait_min * 60:
            raise SystemExit(f"{bid} still running; resume with --batch-id {bid}")
        time.sleep(30)
    got, use = {}, {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    for line in _req("GET", st["results_url"]).decode().splitlines():
        if line.strip():
            j = json.loads(line)
            ans, u = parse(j)
            got[j["custom_id"]] = ans
            for k in use:
                use[k] += u.get(k) or 0
    return got, use


def cost(use: dict) -> float:
    return (use["input_tokens"] * BATCH_PRICE["in"] + use["output_tokens"] * BATCH_PRICE["out"]
            + use["cache_read_input_tokens"] * BATCH_PRICE["cache_read"] + use["cache_creation_input_tokens"] * BATCH_PRICE["cache_write"]) / 1e6


def score(df: pd.DataFrame) -> str:
    c = df[df["expected"].notna()]
    top = {"national-authority": "national"}  # the pass can't give a top level, so the two count as one
    ok = c["level"].replace(top) == c["expected"].replace(top)
    lines = [f"# Model pass against {len(c)} control names", "",
             f"- Agree: {int(ok.sum())} of {len(c)} ({ok.mean():.0%}); where the model was sure: {int((ok & c['sure'].eq(True)).sum())} of {int(c['sure'].eq(True).sum())}", "",
             "| Known level | names | agree | answered instead |", "|---|---|---|---|"]
    for lvl, g in c.groupby("expected"):
        k = ok[g.index]
        wrong = g.loc[~k, "level"].fillna("no answer").value_counts().to_dict()
        lines.append(f"| {lvl} | {len(g)} | {int(k.sum())} | {', '.join(f'{a} {b}' for a, b in wrong.items())} |")
    lines += ["", "Disagreements:", ""] + [f"- {r.publisher} ({r.country}): known {r.expected}, model {r.level} ({r.body})" for r in c[~ok].itertuples()]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", required=True)
    ap.add_argument("--out", default="out")
    ap.add_argument("--batch-id", default="")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(x) for x in Path(a.names).read_text().splitlines() if x.strip()]
    if len(rows) > MAX_NAMES:
        raise SystemExit(f"{len(rows)} names is over the cap of {MAX_NAMES}: ask Rob first")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY is not set")
    reqs = {f"n{i}": request(i, r) for i, r in enumerate(rows)}
    got, use = run(list(reqs.values()), out, a.batch_id)
    again = [q for k, q in reqs.items() if not got.get(k)]
    if again:
        print(f"{len(again)} without a usable answer; sent once more", flush=True)
        g2, u2 = run(again, out)
        got.update({k: v for k, v in g2.items() if v})
        use = {k: use[k] + u2[k] for k in use}
    df = pd.DataFrame([{**r, **(got.get(f"n{i}") or {"level": None, "sure": None, "body": ""})} for i, r in enumerate(rows)])
    df.to_json(out / "answers.jsonl", orient="records", lines=True, force_ascii=False)
    (out / "SCORE.md").write_text(score(df))
    (out / "COST.md").write_text(f"# Publisher levels, model pass\n\n- Names: {len(rows)} ({int(df['expected'].notna().sum())} of them controls); without an answer: "
                                 f"{int(df['level'].isna().sum())}\n- Model: {MODEL} (batch rates)\n- Tokens: {json.dumps(use)}\n"
                                 f"- **Cost: ${cost(use):.2f}** (from token counts and the batch prices in atlas/tag_batch.py; ${cost(use):.4f})\n")
    print((out / "COST.md").read_text(), (out / "SCORE.md").read_text())


if __name__ == "__main__":
    main()
