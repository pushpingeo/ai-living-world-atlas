"""What's inside a layer: its fields, and the codes the publisher states for them (2 Jan 2027; design
claude/atlas-open-pilot-design-2027-01-02.md, step 2).

The nightly sweep already downloads every ArcGIS layer's description (crawl_arcgis.crawl_service asks for `/layers`) and
threw this part away. Nothing extra is asked of anyone.

Where it goes: one file a night, schema-<date>.parquet, holding only the layers whose fields or codes are new or changed.
R2 keeps them all (atlas-backup/schema/); a layer's newest row is what it holds now, and the rows before it are its
history. The sweep's state carries one short fingerprint a layer and nothing else: it is copied every night.

Codes come from three places, and each says which: `domain` (a coded-value domain), `types` (a layer's subtypes) and
`legend` (the values a layer is drawn by). Never kept: codes of a field that looks like it names a person.

  python -m atlas.schema undo --state out/state.parquet --schema out/schema-2027-01-03.parquet
      the file couldn't be saved: forget its fingerprints, so those layers are written again on their next visit
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re

MAX_VALUES, MAX_CODED_FIELDS, MAX_LABEL = 50, 60, 120
MAX_FIELDS = 200  # crawl_arcgis keeps the first 200 of a layer's fields

# A domain of inspectors or case officers is a staff list. Matched on the field's name and alias, as whole words with
# underscores and camel case taken as spaces.
PERSONAL = re.compile(
    r"\b(owner|inspector|inspected|surveyor|surveyed|officer|assigned|assignee|assessor|editor|edited|creator|created|author|user|"
    r"username|email|e mail|phone|telephone|mobile|contact|driver|crew|technician|employee|staff|collector|collected|"
    r"observer|recorder|recorded|reporter|reported|engineer|supervisor|applicant|person|first name|last name|surname|forename|"
    r"foreman|entered|reviewer|reviewed|approver|approved|verified|updated|modified|completed|performed|investigator)\b", re.I)

# ...but what kind of owner, or which agency inspected, is a class of thing and worth keeping
KIND = re.compile(r"\b(type|class|category|status|agency|method)\b", re.I)


def _words(s) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", str(s or ""))
    return re.sub(r"[_\W]+", " ", s)


def personal(name, alias="") -> bool:
    a, b = _words(name), _words(alias)
    return bool(PERSONAL.search(a) or PERSONAL.search(b)) and not (KIND.search(a) or KIND.search(b))


def _put(out: dict, field, values, source: str) -> None:
    """values: [(code, label)]. First source wins: a domain says more than a legend."""
    if not field or field in out or not values:
        return
    seen, keep = set(), []
    for v, label in values:
        v, label = str(v if v is not None else "").strip()[:MAX_LABEL], str(label if label is not None else "").strip()[:MAX_LABEL]
        if v and v not in seen:
            seen.add(v)
            keep.append([v, label] if label and label != v else [v])
    if keep:
        out[field] = {"from": source, "values": keep[:MAX_VALUES], **({"of": len(keep)} if len(keep) > MAX_VALUES else {})}


def _codes(L: dict) -> dict:
    fields = [f for f in (L.get("fields") or []) if isinstance(f, dict) and f.get("name")]
    alias = {f["name"]: f.get("alias") or "" for f in fields}
    out: dict = {}
    for f in fields:
        d = f.get("domain") or {}
        if d.get("type") == "codedValue":
            _put(out, f["name"], [(c.get("code"), c.get("name")) for c in d.get("codedValues") or []], "domain")
    if L.get("typeIdField"):
        _put(out, L["typeIdField"], [(t.get("id"), t.get("name")) for t in L.get("types") or []], "types")
    r = (L.get("drawingInfo") or {}).get("renderer") or {}
    # a legend on two or three fields at once joins their values into one string: not a code of any one field
    if r.get("type") == "uniqueValue" and r.get("field1") and not r.get("field2"):
        _put(out, r["field1"], [(u.get("value"), u.get("label")) for u in r.get("uniqueValueInfos") or []], "legend")
    lower = {n.lower(): n for n in alias}
    named = {}
    for k, v in out.items():  # a legend may spell the field in another case, or name one the layer doesn't list
        n = lower.get(str(k).lower())
        if n and n not in named and not personal(n, alias[n]):
            named[n] = v
    return dict(list(named.items())[:MAX_CODED_FIELDS])


def layer_codes(L: dict) -> str:
    """A layer's codes as JSON, "" when it states none. Never raises: an odd shape here must not fail the service's check."""
    try:
        c = _codes(L)
        return json.dumps(c, ensure_ascii=False, separators=(",", ":")) if c else ""
    except Exception:  # noqa: BLE001
        return ""


def fingerprint(fields, codes: str) -> str:
    return hashlib.sha1(("\x1e".join(fields) + "\x1f" + (codes or "")).encode()).hexdigest()[:16]


def note(r: dict, L, t: str) -> dict | None:
    """Tonight's look at one endpoint (r: its state row, L: the layer as returned). Sets r["schema_seen"]; returns the row
    to write when the fields or codes are new or changed. A layer that came back with no fields wasn't read: some servers
    refuse `/layers`, and the crawler then falls back to the service's summary, which has none. That is not "removed"."""
    if L is None or not str(r["protocol"]).startswith("arcgis-") or not getattr(L, "fields", None):
        return None
    h = fingerprint(L.fields, L.codes)
    was = r.get("schema_seen")
    was = was if isinstance(was, str) and was else None
    if h == was:
        return None
    r["schema_seen"] = h
    return {"uid": r["uid"], "dataset_id": r["dataset_id"], "layer_url": L.layer_url, "fields": list(L.fields),
            "fields_cut": len(L.fields) >= MAX_FIELDS, "codes": L.codes, "schema": h, "was": was, "read": t}


def undo(state: str, schema: str) -> int:
    import pandas as pd

    st, sc = pd.read_parquet(state), pd.read_parquet(schema, columns=["uid", "was"])
    m = st["uid"].isin(set(sc["uid"]))
    st.loc[m, "schema_seen"] = st.loc[m, "uid"].map(dict(zip(sc["uid"], sc["was"])))
    st.to_parquet(state, compression="zstd")
    return int(m.sum())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["undo"])
    ap.add_argument("--state", required=True)
    ap.add_argument("--schema", required=True)
    a = ap.parse_args()
    print(f"schema: {undo(a.state, a.schema):,} layers will be written again on their next visit")
