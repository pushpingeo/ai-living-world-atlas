"""What have the publishers we already know put out that the atlas hasn't got? (2 Jan 2027; design
claude/atlas-open-pilot-design-2027-01-02.md, step 3.)

A DRY RUN: it counts and samples, and publishes nothing. ArcGIS Online only. Two steps, with the ordinary crawler between:

  list    Every ArcGIS Online organisation with a dataset in the published index is asked for its public service items
          (crawl_portals.harvest_arcgis_online). Each item's service is published, crawled before and turned away (or
          retired since), or never seen. A random sample of the never-seen goes to atlas.spike as ready-made catalogue
          records, so it meets the same checks and the same quality bar as any other crawl.
  report  Reads what the crawler made of the sample: how many would be published, why the rest wouldn't, and a list of
          100 that would be for a person to look through.

seen.parquet remembers every item and what became of it, so nothing is offered twice. It is the memory of refusals the
atlas didn't have: the endpoint register only holds what was once published.

Only services the organisation hosts itself count. An item can point at anyone's server, and the organisation that
listed it isn't then the publisher.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import pickle
import random
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import pyarrow.parquet as pq
import yaml

from .crawl_portals import harvest_arcgis_online, service_targets
from .net import Client
from .quality import codelike
from .record import norm_url
from .sweep import SHARED_HOST

CRAWLED_FROM = "2026-11-18"  # the last of November's region crawls: what was created after it, they couldn't have seen
SEEN = ["service", "service_url", "org", "item_id", "title", "created", "found", "status", "looked", "layers", "passing", "reason"]


def org_of(url: str) -> str:
    u = urlsplit(url)
    if not SHARED_HOST.match(u.netloc):
        return ""
    parts = u.path.strip("/").split("/")
    return parts[1] if parts[0] == "tiles" and len(parts) > 1 else parts[0]  # tiles.arcgis.com/tiles/<org>/...


def organisations(datasets: str) -> dict[str, dict]:
    """org id -> who the published index says it is (its commonest publisher, type and country) and how many datasets."""
    ds = pd.read_parquet(datasets, columns=["publisher", "publisher_type", "country", "endpoints"])
    who = defaultdict(Counter)
    for p, t, c, eps in zip(ds["publisher"], ds["publisher_type"], ds["country"], ds["endpoints"]):
        for org in {org_of(e.get("service_url") or e["url"]) for e in json.loads(eps)} - {""}:
            who[org][(p or "", t or "unknown", c or "")] += 1
    return {o: dict(zip(("publisher", "publisher_type", "country"), n.most_common(1)[0][0]), datasets=sum(n.values()))
            for o, n in who.items()}


# Organisations that hand out other bodies' data: Esri, its distributors, and its Living Atlas and demonstration accounts
COPIES = re.compile(r"\besri|esri\b|living atlas|arcgis (maps|storymaps)|arcdata|eagle technology|envirotech|aeroterra|imagem|"
                    r"systematics|maps\.com|openstreetmap|mapmaker|^arcgis online$", re.I)
TYPE_OF = {"national-authority": "central-gov", "national": "central-gov", "international-authority": "international",
           "regional": "regional-gov", "local": "local-gov", "academic": "academic"}


def introduce(orgs: dict, portals: dict[str, dict]) -> tuple[dict, list, list]:
    """Who each organisation is, by its own account (portals: org -> ArcGIS Online's record of it) where it is public, else
    as the index has it. The index's name can be a credit line: on 2 Jan an account of cycling and
    walking surveys from all over England read as Cornwall Wildlife Trust, and still does, because it keeps its name private. An organisation known only through Esri's collections has the type "curated-collection"
    there, which says how it was found and not what it is, so its type comes from the atlas's authority rules instead.
    Returns (organisations to ask, those left out as copies, [(org, index's name, its own name)] where the two differ)."""
    from .authority import Bodies, assess

    keep, copies, differ = {}, [], []
    for o, v in orgs.items():
        p = portals.get(o) or {}
        own = " ".join(str(p.get("name") or "").split())
        region = str(p.get("region") or "")
        name = own or v["publisher"]
        if COPIES.search(name) or (not own and v["publisher_type"] == "curated-collection"):
            copies.append((o, name))
            continue
        if own and own.casefold() != v["publisher"].casefold():
            differ.append((o, v["publisher"], own))
        keep[o] = {**v, "publisher": name, "named_by": "itself" if own else "the atlas", "country": v["country"] or (region if len(region) == 2 and region != "WO" else "")}
    ask_type = [o for o, v in keep.items() if v["publisher_type"] == "curated-collection"]
    if ask_type:
        ds = pd.DataFrame([{"dataset_id": o, "title": "", "publisher": keep[o]["publisher"], "publisher_type": "unknown", "country": keep[o]["country"],
                            "endpoints": json.dumps([{"url": f"https://services.arcgis.com/{o}/arcgis/rest/services/x/FeatureServer"}])} for o in ask_type])
        lvl = assess(ds).set_index("dataset_id")["authority"].to_dict()
        bodies = Bodies()
        for o in ask_type:
            # a listed body's name on the account itself; on a layer's credit line alone it wouldn't count (authority.py)
            b = bodies.by_name(keep[o]["publisher"], keep[o]["country"]) if keep[o]["named_by"] == "itself" else None
            keep[o]["publisher_type"] = TYPE_OF.get(b["level"] if b else lvl.get(o), "unknown")
    return keep, copies, differ


def published_services(datasets: str) -> set[str]:
    ds = pd.read_parquet(datasets, columns=["endpoints"])
    return {norm_url(e.get("service_url") or e["url"]) for eps in ds["endpoints"] for e in json.loads(eps)}


def sort_items(records: dict[str, list], published: set, crawled: set, seen: pd.DataFrame, today: str) -> tuple[pd.DataFrame, dict, Counter]:
    """records: org -> its catalogue records. Returns (the seen list brought up to date, service -> (org, record) for the
    never-crawled, counts of what was left out)."""
    old = {r["service"]: r for r in seen.to_dict("records")} if len(seen) else {}
    rows, todo, left = {}, {}, Counter()
    for org, recs in records.items():
        for rec in recs:
            for kind, u in service_targets(rec):
                if org_of(u) != org:
                    left["on another server"] += 1
                    continue
                k = norm_url(u)
                if k in rows:
                    left["same service listed twice"] += 1
                    continue
                was = old.get(k)
                created = datetime.fromtimestamp(rec.created / 1000, timezone.utc).date().isoformat() if rec.created else ""
                row = {**dict.fromkeys(SEEN), **(was or {}), "service": k, "service_url": u, "org": org, "item_id": rec.item_id,
                       "title": (rec.title or "")[:200], "created": created, "found": (was or {}).get("found") or today}
                looked = isinstance(row["looked"], str) and bool(row["looked"])
                row["status"] = ("published" if k in published else "looked at" if looked
                                 else "crawled, not published" if k in crawled else "never seen")
                rows[k] = row
                if row["status"] == "never seen":
                    todo[k] = (org, rec)
    for k, r in old.items():  # unshared or deleted since: kept, so it isn't new if it comes back
        rows.setdefault(k, {**r, "status": "no longer listed"})
    return pd.DataFrame(list(rows.values()), columns=SEEN), todo, left


SERIES = 8  # this many services that differ only by a number are frames of one thing


def one_of_each_series(todo: dict) -> tuple[dict, dict[str, int]]:
    """Agencies publish a river's flood map as one service for every foot of water ("Marianna14ft" ... "Marianna51ft"), all with
    one description. Keep the first of a set of eight or more that share an organisation, a description and a title once its
    numbers are taken out. Titles that differ in words are left alone: EPA's EnviroAtlas and USGS's protected areas share a
    description across dozens of layers that are each worth finding. Returns (what's left, {kept service: size of its set})."""
    words = lambda s: " ".join(re.sub(r"[\W_]+", " ", str(s or "")).casefold().split())
    sets = defaultdict(list)
    for k, (org, rec) in todo.items():
        about = words(rec.abstract)
        # a description may name its own frame ("for a stage of 10 ft"), so its numbers go too
        sets[(org, re.sub(r"\d+", "#", about)[:400], re.sub(r"\d+", "#", words(rec.title)))].append(k)
    drop, kept = set(), {}
    for (_, about, title), ks in sets.items():
        if len(ks) >= SERIES and "#" in title and about:
            first = min(ks, key=lambda k: [int(n) for n in re.findall(r"\d+", todo[k][1].title)])
            kept[first] = len(ks)
            drop |= set(ks) - {first}
    return {k: v for k, v in todo.items() if k not in drop}, kept


def sample(todo: dict, rows: pd.DataFrame, n_new: int, n_old: int, seed: str) -> list[str]:
    created = dict(zip(rows["service"], rows["created"]))
    new = sorted(k for k in todo if (created.get(k) or "") >= CRAWLED_FROM)
    old = sorted(k for k in todo if (created.get(k) or "") < CRAWLED_FROM)
    r = random.Random(seed)
    return r.sample(new, min(n_new, len(new))) + r.sample(old, min(n_old, len(old)))


async def who_are(orgs: dict) -> dict[str, dict]:
    async with Client(total=8, per_host=2, timeout=40) as c:
        async def one(o):
            r = await c.get(f"https://www.arcgis.com/sharing/rest/portals/{o}?f=json", retries=2)
            try:
                return o, r.json() if r.ok else {}
            except ValueError:
                return o, {}
        return dict(await asyncio.gather(*[one(o) for o in orgs]))


async def ask(orgs: dict, minutes: float) -> tuple[dict, list, dict]:
    out, failed = {}, []
    loop = asyncio.get_running_loop()
    until = loop.time() + minutes * 60
    gate = asyncio.Semaphore(2)  # four at once had ArcGIS Online refusing us after about 4,300 requests (2 Jan)

    async with Client(total=8, per_host=2, timeout=40) as c:
        async def one(org):
            async with gate:
                if loop.time() > until:
                    failed.append((org, "out of time"))
                    return
                recs, st = await harvest_arcgis_online(c, f"orgid:{org}", f"agol:orgid:{org}")
                # an error part-way means some of its items are missing: say so, don't count it as complete
                if st["error"]:
                    failed.append((org, st["error"][:80]))
                elif not st["scanned"]:
                    failed.append((org, "answered, with nothing at all"))  # the atlas holds something of its, so that's odd
                elif st["scanned"] < min(st["total"], 10_000) * 0.98:
                    failed.append((org, f"{st['scanned']} of {st['total']} items read"))
                await asyncio.sleep(0.5)
                out[org] = recs
        await asyncio.gather(*[one(o) for o in sorted(orgs)])
        return out, failed, dict(c.stats)


def batch_orgs(path: str) -> dict[str, dict]:
    """A batch's organisations, chosen by hand (vocab/batches/*.yaml), in the shape introduce() gives."""
    doc = yaml.safe_load(Path(path).read_text())
    return {o: {"publisher": v["name"], "publisher_type": v["type"], "country": v.get("country", doc["country"]), "named_by": "itself", "datasets": 0}
            for o, v in doc["organisations"].items()}


def cmd_list(a):
    today, out = a.today or date.today().isoformat(), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.batch:
        orgs, left_out, differ = batch_orgs(a.batch), [], []
    else:
        orgs = organisations(a.datasets)
        if a.only:
            orgs = {o: orgs[o] for o in sorted(orgs)[: a.only]}
        orgs, left_out, differ = introduce(orgs, asyncio.run(who_are(orgs)))
    crawled = set()
    for p in a.crawled:
        w = pd.read_parquet(p)  # a wave of files or records has crawled no services, and no such column
        got = {norm_url(u) for u in w["service_url"]} if "service_url" in w.columns else set()
        print(f"{Path(p).stem}: {len(got):,} services crawled")
        crawled |= got
    seen = pd.read_parquet(a.seen) if a.seen and Path(a.seen).exists() and Path(a.seen).stat().st_size else pd.DataFrame(columns=SEEN)
    records, failed, http = asyncio.run(ask(orgs, a.minutes))
    rows, todo, left = sort_items(records, published_services(a.datasets), crawled, seen, today)
    series = {}
    if a.batch:
        n = len(todo)
        todo, series = one_of_each_series(todo)
        print(f"{n - len(todo):,} services left out as frames of {len(series):,} numbered series; the first of each is kept")
    if a.batch and failed:  # a batch is frozen once made: one with a body half read would stay that way
        raise SystemExit(f"::error::{len(failed)} organisations not read in full: {failed[:5]}")
    pick = sorted(todo) if a.batch else sample(todo, rows, a.sample_new, a.sample_old, today)
    recs, ctx = [], {}
    for k in pick:
        org, rec = todo[k]
        rec.publisher = ""  # the organisation's own name, as the index has it, rather than an account name or a credit line
        recs.append(rec)
        ctx[rec.portal] = {**{x: orgs[org][x] for x in ("publisher", "publisher_type", "country")}, "seed_catalog": "discover",
                           "discovered_via": rec.portal, "portal": rec.portal}
    if a.parts:  # shuffled, so one big organisation doesn't make one slow part
        order = random.Random(1).sample(recs, len(recs))
        for i in range(a.parts):
            (out / f"part-{i}.pkl").write_bytes(pickle.dumps({"records": order[i::a.parts], "status": [], "ctx": ctx}))
    (out / "sample.pkl").write_bytes(pickle.dumps({"records": recs, "status": [], "ctx": ctx}))
    rows.to_parquet(out / "seen.parquet", compression="zstd")
    (out / "list.json").write_text(json.dumps({
        "names_differ": differ, "copies": left_out, "who": orgs, "today": today, "organisations": len(orgs), "answered": len(records), "left_out_collections": len(left_out),
        "incomplete": failed, "series": series, "left": dict(left), "sampled": pick, "http": http}, indent=1, default=str))
    print(f"{len(orgs)} organisations, {len(failed)} incomplete; {len(rows):,} services; never seen {len(todo):,}; sampled {len(pick):,}; {dict(left)}")


def why_not(r) -> str:
    """The first thing that kept a layer under the bar (atlas/quality.py score)."""
    flags = list(r["q_flags"]) if r["q_flags"] is not None else []
    if flags:
        return {"about-people": "looks like records about private people", "analysis-output": "an analysis result nobody described", "survey-form": "a survey form or its answers",
                "only-a-number": "title is only a number"}.get(str(flags[0]), "junk title: " + str(flags[0]))
    if r["check_status"] == "fail":
        return "no data came back"
    if (r["q_abstract_len"] or 0) < 50:
        return "no real description"
    if codelike(r["display_title"] or ""):
        return "title is a code"
    return "score under 60"


def rate(k: int, n: int) -> str:
    """A share with its 95% Wilson interval."""
    if not n:
        return "none sampled"
    p, z = k / n, 1.96
    d = 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{p:.0%} ({max(0, m - h):.0%} to {min(1, m + h):.0%})"


def outcome(seen: pd.DataFrame, pick: list[str], layers: pd.DataFrame, services: pd.DataFrame, today: str) -> pd.DataFrame:
    """Write what the crawler made of each sampled service into the seen list."""
    by = {k: g for k, g in layers.assign(_k=layers["service_url"].map(norm_url)).groupby("_k")} if len(layers) else {}
    err = dict(zip(services["service_url"].map(norm_url), services["error"])) if len(services) else {}
    rows = seen.set_index("service", drop=False).astype({"looked": object, "reason": object, "layers": object, "passing": object})
    for k in pick:
        g = by.get(k)
        if g is None:
            e = str(err.get(k) or "") if k in err else "not reached"
            if k not in err or e.startswith("skipped"):
                continue  # not looked at: still never seen, and can be drawn again
            n, ok, reason = 0, 0, ("didn't answer: " + e[:60]) if e else "no layers"
        else:
            n, ok = len(g), int(g["q_pass"].sum())
            reason = "" if ok else Counter(why_not(r) for r in g.to_dict("records")).most_common(1)[0][0]
        rows.loc[k, ["looked", "layers", "passing", "reason", "status"]] = [today, n, ok, reason, "looked at"]
    return rows.reset_index(drop=True)


def cmd_report(a):
    out = Path(a.out)
    L = json.loads((out / "list.json").read_text())
    seen = pd.read_parquet(out / "seen.parquet")
    crawl = Path(a.crawl)
    layers = pd.read_parquet(crawl / "layers.parquet") if (crawl / "layers.parquet").exists() else pd.DataFrame()
    services = pd.read_parquet(crawl / "services.parquet")
    before = Counter(seen["status"])
    is_new = seen["created"].fillna("") >= CRAWLED_FROM
    unseen = {True: int(((seen["status"] == "never seen") & is_new).sum()), False: int(((seen["status"] == "never seen") & ~is_new).sum())}
    status0 = {True: Counter(seen.loc[is_new, "status"]), False: Counter(seen.loc[~is_new, "status"])}
    seen = outcome(seen, L["sampled"], layers, services, L["today"])
    seen.to_parquet(out / "seen.parquet", compression="zstd")
    s = seen[seen["service"].isin(L["sampled"]) & (seen["looked"] == L["today"])]
    short = len(L["incomplete"]) / max(1, L["organisations"])
    if short > 0.02:  # published all the same, with this at the top; the workflow then fails on the file
        (out / "ALERTS").write_text(f"{len(L['incomplete'])} of {L['organisations']} organisations weren't read in full: these counts are too low\n")
    o = ["# What the atlas hasn't got: dry run " + L["today"], "",
         *([f"**INCOMPLETE: {len(L['incomplete'])} of {L['organisations']} organisations weren't read in full, so every count below is too low.**", ""] if short > 0.02 else []),
         "Nothing here is published. ArcGIS Online organisations already in the atlas only; self-hosted and OGC servers aren't looked at.", "",
         f"- Organisations asked: {L['answered']} of {L['organisations']}; incomplete answers: {len(L['incomplete'])}"
         + (" (" + "; ".join(f"{x}: {e}" for x, e in L["incomplete"][:5]) + ")" if L["incomplete"] else ""),
         f"- Left out: {L['left'].get('on another server', 0):,} items pointing at someone else's server, {L['left'].get('same service listed twice', 0):,} repeats, "
         f"{L['left_out_collections']} organisations that hand out other bodies' data (Esri, its distributors, or nobody we can name)",
         f"- {len(L['names_differ'])} organisations call themselves something other than what the atlas credits them as (names.csv); "
         f"{sum(v.get('named_by') == 'the atlas' for v in L['who'].values())} keep their name private, so the atlas's guess stands", "",
         "| Services they host | Created since 18 Nov | Created before |", "|---|---|---|"]
    for k, label in (("published", "In the atlas"), ("crawled, not published", "Crawled before, not in the atlas (under the bar, or retired)"),
                     ("looked at", "Looked at in an earlier dry run"), ("never seen", "**Never seen**"), ("no longer listed", "No longer listed")):
        o.append(f"| {label} | {status0[True][k]:,} | {status0[False][k]:,} |")
    # where the gaps are: what each organisation hosts, and how much of it has never been seen
    who = L["who"]
    g = seen[seen["status"] != "no longer listed"].groupby("org")["status"].agg(services="size", in_atlas=lambda s: int((s == "published").sum()),
                                                                               never_seen=lambda s: int((s == "never seen").sum())).reset_index()
    for c in ("publisher", "publisher_type", "country"):
        g[c] = [who.get(x, {}).get(c, "") for x in g["org"]]
    g = g.sort_values("never_seen", ascending=False)
    g.to_csv(out / "organisations.csv", index=False)
    pd.DataFrame(L["names_differ"], columns=["org", "atlas_says", "it_says"]).to_csv(out / "names.csv", index=False)
    o += ["", "## Where they are", "", "| Country | Organisations | Services | In the atlas | Never seen |", "|---|---|---|---|---|"]
    for cc, x in sorted(g.groupby(g["country"].replace("", "not known")), key=lambda t: -t[1]["never_seen"].sum())[:10]:
        o.append(f"| {cc} | {len(x)} | {x['services'].sum():,} | {x['in_atlas'].sum():,} | {x['never_seen'].sum():,} |")
    o += ["", "The twenty with the most never seen:", "", "| Organisation | Type | Services | In the atlas | Never seen |", "|---|---|---|---|---|"]
    o += [f"| {str(r.publisher)[:60].replace('|', '/')} | {r.publisher_type} | {r.services:,} | {r.in_atlas:,} | {r.never_seen:,} |" for r in g.head(20).itertuples()]
    o += ["", "## The sample, against the atlas's own quality bar", "",
          "| | Since 18 Nov | Before |", "|---|---|---|"]
    got = {}
    for new in (True, False):
        g = s[(s["created"].fillna("") >= CRAWLED_FROM) == new]
        got[new] = (len(g), int((g["passing"].fillna(0).astype(int) > 0).sum()), int(g["passing"].fillna(0).astype(int).sum()))
    o.append(f"| Services looked at | {got[True][0]:,} | {got[False][0]:,} |")
    o.append(f"| With a layer good enough to publish | {rate(got[True][1], got[True][0])} | {rate(got[False][1], got[False][0])} |")
    est = lambda new: f"about {unseen[new] * got[new][1] / got[new][0]:,.0f}" if got[new][0] else "not known"
    o.append(f"| So, services worth adding | {est(True)} | {est(False)} |")
    o += ["", "Why the rest wouldn't be published:", ""]
    bad = s[s["passing"].fillna(0).astype(int) == 0]
    o += [f"- {k}: {v}" for k, v in Counter(bad["reason"].fillna("")).most_common(10)]
    good = s[s["passing"].fillna(0).astype(int) > 0]
    hand = good.sample(min(100, len(good)), random_state=1).copy()
    if len(hand) and len(layers):
        lp = layers[layers["q_pass"]].assign(_k=lambda d: d["service_url"].map(norm_url)).drop_duplicates("_k").set_index("_k")
        for c, col in (("publisher", "publisher"), ("publisher_type", "publisher_type_resolved"), ("country", "country"), ("shown_title", "display_title"), ("score", "q_total"), ("abstract", "abstract")):
            hand[c] = [str(lp[col].get(k) or "")[:300] for k in hand["service"]]
        hand["abstract"] = [a_ or str(lp["portal_abstract"].get(k) or "")[:300] for a_, k in zip(hand["abstract"], hand["service"])]
    hand.to_csv(out / "to-read.csv", index=False)
    o += ["", f"{len(hand)} that would be published are in to-read.csv, drawn at random, to be read by hand for junk.", "",
          f"Requests to ArcGIS Online for the lists: {L['http'].get('requests', 'not counted')}. Seen list: {len(seen):,} services."]
    (out / "REPORT.md").write_text("\n".join(o) + "\n")
    new = s["created"].fillna("") >= CRAWLED_FROM
    row = {"date": L["today"], "organisations": L["answered"], "incomplete": len(L["incomplete"]), "services": len(seen),
           "published": before["published"], "never_seen_new": unseen[True], "never_seen_old": unseen[False],
           "looked_new": int(new.sum()), "good_new": got[True][1], "looked_old": int((~new).sum()), "good_old": got[False][1]}
    h = pd.read_csv(a.history) if a.history and Path(a.history).exists() and Path(a.history).stat().st_size else pd.DataFrame()
    pd.concat([h, pd.DataFrame([row])]).to_csv(out / "history.csv", index=False)
    print((out / "REPORT.md").read_text())


def compare(before: pd.DataFrame, after: pd.DataFrame) -> dict:
    """What publishing a batch would do to the datasets already published. Every list should be empty."""
    b, a_ = before.set_index("dataset_id"), after.set_index("dataset_id")
    both = b.index.intersection(a_.index)
    same = lambda c: [i for i, x, y in zip(both, b.loc[both, c].fillna("").astype(str), a_.loc[both, c].fillna("").astype(str)) if x != y] if c in b and c in a_ else []
    return {"before": len(b), "after": len(a_), "added": len(a_.index.difference(b.index)), "ids gone": sorted(b.index.difference(a_.index)),
            "keys changed": same("dataset_key"), "endpoints changed": same("endpoints"), "publisher changed": same("publisher"), "title changed": same("title")}


def cmd_compare(a):
    out = Path(a.out)
    c = ["dataset_id", "endpoints", "publisher", "title"]
    read = lambda p: pd.read_parquet(p, columns=c + (["dataset_key"] if "dataset_key" in pq.read_schema(p).names else []))
    b, n = read(a.before), read(a.after)
    r = compare(b, n)
    layers = pd.concat([pd.read_parquet(p) for p in sorted(Path(a.crawl).glob("layers*.parquet"))], ignore_index=True)
    services = pd.read_parquet(Path(a.crawl) / "services.parquet")
    new = n[~n["dataset_id"].isin(set(b["dataset_id"]))]
    o = [f"# Batch {a.name}: what it would do", "", "Not published until its name is in runs/published.txt.", "",
         f"- Services asked for {len(services):,}; answered {int(services['ok'].sum()):,}; layers {len(layers):,}, good enough {int(layers['q_pass'].sum()):,}",
         f"- Datasets: {r['before']:,} now, {r['after']:,} with the batch ({r['added']:,} added)", "",
         "| Datasets already published | |", "|---|---|"]
    o += [f"| {k} | {len(v):,}{' (' + ', '.join(v[:5]) + ')' if v else ''} |" for k, v in r.items() if isinstance(v, list)]
    t = lambda s: " ".join(re.sub(r"[_\W]+", " ", str(s or "")).split()).casefold()
    old = set(zip(b["publisher"].map(t), b["title"].map(t))) | {("", x) for x in b["title"].map(t)}
    o += ["", f"- Added datasets with the same title as one already published: {sum(('', t(x)) in old for x in new['title']):,}",
          f"- Added datasets sharing a title with another added one: {int(new['title'].map(t).duplicated(keep=False).sum()):,}", "",
          "| Publisher | Added |", "|---|---|"]
    o += [f"| {k} | {v:,} |" for k, v in new["publisher"].value_counts().head(30).items()]
    bad = layers[~layers["q_pass"].astype(bool)]
    o += ["", "Why layers were turned away:", ""] + [f"- {k}: {v:,}" for k, v in Counter(why_not(x) for x in bad.to_dict("records")).most_common(12)]
    (out / "BATCH.md").write_text("\n".join(o) + "\n")
    hand = new.sample(min(100, len(new)), random_state=a.seed)
    lp = layers[layers["q_pass"].astype(bool)].drop_duplicates("dataset_id").set_index("dataset_id")
    for c_ in ("layer_url", "abstract", "portal_abstract", "licence_text", "portal_licence", "geometry_type", "q_total"):
        hand[c_] = [str(lp[c_].get(i) or "")[:400] for i in hand["dataset_id"]]
    hand.drop(columns=["endpoints"]).to_csv(out / "to-read.csv", index=False)
    print((out / "BATCH.md").read_text())
    if any(isinstance(v, list) and v for v in r.values()):
        (out / "MOVED").write_text(json.dumps({k: v[:200] for k, v in r.items() if isinstance(v, list) and v}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("list")
    l.add_argument("--datasets", required=True)
    l.add_argument("--crawled", nargs="*", default=[], help="services.parquet of every wave crawled so far")
    l.add_argument("--seen", default="")
    l.add_argument("--out", required=True)
    l.add_argument("--minutes", type=float, default=90)
    l.add_argument("--sample-new", type=int, default=1500)
    l.add_argument("--sample-old", type=int, default=600)
    l.add_argument("--today", default="")
    l.add_argument("--only", type=int, default=0, help="testing: this many organisations")
    l.add_argument("--batch", default="", help="vocab/batches/<name>.yaml: everything never seen in these organisations, not a sample")
    l.add_argument("--parts", type=int, default=0, help="also write the records in this many part-<i>.pkl, for separate jobs")
    m = sub.add_parser("compare")
    m.add_argument("--name", required=True)
    m.add_argument("--before", required=True)
    m.add_argument("--after", required=True)
    m.add_argument("--crawl", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--seed", type=int, default=2)
    r = sub.add_parser("report")
    r.add_argument("--crawl", required=True, help="atlas.spike's output for the sample")
    r.add_argument("--history", default="")
    r.add_argument("--out", required=True)
    a = ap.parse_args()
    {"list": cmd_list, "report": cmd_report, "compare": cmd_compare}[a.cmd](a)


if __name__ == "__main__":
    main()
