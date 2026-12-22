"""How often each published dataset's ArcGIS Online item has been viewed (standing step 1, 22 Dec 2026).

Views are one small signal for ranking (docs: the project's claude/atlas-standing-design-2026-12-16.md): capped, compared
within a country, and nothing when not known. This finds the item behind a dataset and keeps its numViews.

Two ways to an item:
  landing  the dataset's landing page holds the item id (an item page, or a Hub page by id): certain
  layer    an item whose address is exactly the dataset's layer
  service  an item whose address is the whole service: weaker, since every layer of the service shares it
ArcGIS Online's url: search matches a whole address exactly, layer number included (CAPAD, 22 Dec: the publisher's own item
is on /FeatureServer/0 with 71,651 views; the only items on /FeatureServer are three people's copies, ~150 views each),
so both the layer and the service address are searched, and a layer match wins. Anyone can register an item on someone
else's service, so of several items on one address the most viewed is kept; that is a popularity signal, not a
statement of who published it.

About 20 addresses go in one search (120 services tried 22 Dec: the same items as one at a time); a night has a cap, and
what was searched is kept, so the first pass takes a few nights. After that each run refreshes items whose views are over
28 days old, by id, and looks again at an address after 180 days.

State (results/views): items.parquet, searched.parquet; views.parquet is worked out from them and the published datasets.

  python -m atlas.views --datasets /tmp/pub/datasets.parquet --state /tmp/views --out out --searches 3000
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, unquote

import pandas as pd

from .crawl_portals import hub_item_id
from .net import Client

SEARCH = "https://www.arcgis.com/sharing/rest/search"
PER_SEARCH = 20          # addresses in one search
MAX_QUERY = 6500         # encoded characters; 40 addresses (~8,700 plain) was refused on 22 Dec
PAGE = 100
MAX_PAGES = 10           # the search API stops at 10,000; a batch with over 1,000 hits is split instead
IDS_PER_SEARCH = 100
REFRESH_DAYS = 28
AGAIN_DAYS = 180
PAUSE = 0.5              # seconds between requests: two a second
MAX_ERROR_SHARE = 0.2
STOP_AFTER = 10          # failures in a row: ArcGIS Online is down or refusing us, so stop for tonight

ITEM_COLS = ["item_id", "address", "type", "owner", "title", "views", "views_at", "gone"]
SEARCHED_COLS = ["address", "searched_at"]
VIEW_COLS = ["dataset_id", "item_id", "views", "views_at", "found_by"]


def address(url: str) -> str:
    """One form for an address, for matching: no scheme, query or trailing slash, unescaped, lower case."""
    return re.sub(r"^https?://", "", unquote((url or "").split("?")[0].split("#")[0]).strip(), flags=re.I).rstrip("/").lower()


def plain(url: str) -> str:
    """The address as searched: as published (the search is exact, case included), without scheme or query."""
    return re.sub(r"^https?://", "", (url or "").split("?")[0].split("#")[0].strip(), flags=re.I).rstrip("/")


def links(datasets: pd.DataFrame) -> list[dict]:
    """dataset_id, the item id its landing page holds (or ""), and its ArcGIS layer and service addresses as published."""
    out = []
    for did, landing, eps in zip(datasets["dataset_id"], datasets["landing_page"].fillna(""), datasets["endpoints"]):
        layers, services = [], []
        for e in json.loads(eps) if isinstance(eps, str) else (eps if eps is not None else []):
            u, s = e.get("url") or "", e.get("service_url") or ""
            if "/rest/services/" not in u.lower():
                continue
            u, s = plain(u), plain(s or re.sub(r"/\d+/?$", "", u))
            if u != s:
                layers.append(u)
            services.append(s)
        out.append({"dataset_id": did, "item_id": hub_item_id(landing), "layers": list(dict.fromkeys(layers)),
                    "services": list(dict.fromkeys(services))})
    return out


def to_search(ls: list[dict], searched: dict[str, str], now: datetime) -> list[str]:
    """Addresses still to search, layers first (the better match), for datasets with no item id of their own."""
    old = (now - timedelta(days=AGAIN_DAYS)).isoformat()
    want: dict[str, None] = {}
    for level in ("layers", "services"):
        for x in ls:
            if not x["item_id"]:
                for a in x[level]:
                    if '"' not in a and searched.get(a, "") < old:
                        want.setdefault(a)
    return list(want)


def query(batch: list[str]) -> str:
    return " OR ".join(f'url:"{p}://{a}"' for a in batch for p in ("https", "http"))


def batches(addresses: list[str]) -> list[list[str]]:
    out, cur = [], []
    for a in addresses:
        if cur and (len(cur) >= PER_SEARCH or len(quote(query(cur + [a]))) > MAX_QUERY):
            out.append(cur)
            cur = []
        cur.append(a)
    return out + ([cur] if cur else [])


def item_row(it: dict, now: str) -> dict:
    v = it.get("numViews")
    return {"item_id": it["id"], "address": address(it.get("url") or ""), "type": it.get("type") or "", "owner": it.get("owner") or "",
            "title": it.get("title") or "", "views": v if isinstance(v, int) else None, "views_at": now, "gone": False}


class Search:
    """Counts requests against the night's cap; every request waits its turn."""

    def __init__(self, client, cap: int, pause: float = PAUSE):
        self.c, self.left, self.pause, self.errors, self.used, self.row = client, cap, pause, 0, 0, 0

    async def page(self, q: str, start: int) -> dict | None:
        self.left -= 1
        self.used += 1
        await asyncio.sleep(self.pause)
        r = await self.c.get(f"{SEARCH}?q={quote(q)}&num={PAGE}&start={start}&f=json", retries=2)
        try:
            j = r.json() if r.ok else None
        except Exception:
            j = None
        if not j or "error" in j or "results" not in j:
            self.errors += 1
            self.row += 1
            if self.row >= STOP_AFTER:
                self.left = 0
            return None
        self.row = 0
        return j

    async def all(self, q: str) -> tuple[list[dict], bool, bool]:
        """(items, answered in full, too many to read)"""
        out, start = [], 1
        for _ in range(MAX_PAGES):
            j = await self.page(q, start)
            if j is None:
                return out, False, False
            if j.get("total", 0) > PAGE * MAX_PAGES:
                return out, False, True
            out += j["results"]
            start = j.get("nextStart", -1)
            if start < 1:
                return out, True, False
        return out, False, True


async def search_addresses(s: Search, todo: list[str], now: str) -> tuple[list[dict], list[str]]:
    """Items found, and the addresses answered in full. A batch that fails or finds too many is halved; an address that
    fails alone is left for another night, one with over 1,000 items on its own counts as searched."""
    items, done = [], []
    queue = batches(todo)[::-1]
    while queue and s.left > 0:
        b = queue.pop()
        got, ok, many = await s.all(query(b))
        if ok or (many and len(b) == 1):
            items += [item_row(it, now) for it in got]
            done += b
        elif len(b) > 1:
            queue += [b[len(b) // 2:], b[:len(b) // 2]]
    return items, done


async def refresh_ids(s: Search, ids: list[str], now: str) -> tuple[list[dict], set[str]]:
    """Views by item id; ids the search no longer returns (deleted, or made private) come back as gone."""
    items, gone = [], set()
    for i in range(0, len(ids), IDS_PER_SEARCH):
        if s.left <= 0:
            break
        b = ids[i:i + IDS_PER_SEARCH]
        got, ok, _ = await s.all("id:(" + " OR ".join(b) + ")")
        if ok:
            items += [item_row(it, now) for it in got]
            gone |= set(b) - {it["id"] for it in got}
    return items, gone


def views_table(ls: list[dict], items: pd.DataFrame) -> pd.DataFrame:
    live = items[~items["gone"].astype(bool) & items["views"].notna()]
    by_id = {r.item_id: r for r in live.itertuples()}
    best: dict[str, object] = {}
    for r in live.itertuples():
        if r.address and (r.address not in best or (r.views, r.item_id) > (best[r.address].views, best[r.address].item_id)):
            best[r.address] = r
    rows = []
    for x in ls:
        hit, how = by_id.get(x["item_id"]) if x["item_id"] else None, "landing"
        if not x["item_id"]:
            for how in ("layer", "service"):
                c = [best[address(a)] for a in x[how + "s"] if address(a) in best]
                if c:
                    hit = max(c, key=lambda r: (r.views, r.item_id))
                    break
        if hit is not None:
            rows.append({"dataset_id": x["dataset_id"], "item_id": hit.item_id, "views": int(hit.views),
                         "views_at": hit.views_at, "found_by": how})
    return pd.DataFrame(rows, columns=VIEW_COLS)


def load(state: Path, name: str, cols: list[str]) -> pd.DataFrame:
    """A state file, or empty if there has never been one. One that exists and can't be read stops the run: starting
    again from nothing would throw away nights of searching."""
    p = state / f"{name}.parquet"
    return pd.read_parquet(p)[cols] if p.exists() else pd.DataFrame(columns=cols)


async def run(datasets: pd.DataFrame, items: pd.DataFrame, searched: pd.DataFrame, cap: int, now: datetime, client,
              pause: float = PAUSE):
    stamp = now.isoformat(timespec="seconds")
    ls = links(datasets)
    have = {r["item_id"]: r for r in items.to_dict("records")}
    seen = dict(zip(searched["address"], searched["searched_at"]))
    old = (now - timedelta(days=REFRESH_DAYS)).isoformat()
    s = Search(client, cap, pause)
    known = list(dict.fromkeys(x["item_id"] for x in ls if x["item_id"]))
    due = [i for i in known if i not in have] + [i for i, r in have.items() if r["views_at"] < old]
    got, gone = await refresh_ids(s, due, stamp)
    for i in gone:
        have[i] = {**{c: None for c in ITEM_COLS}, "address": "", "type": "", "owner": "", "title": "", **have.get(i, {}),
                   "item_id": i, "gone": True, "views_at": stamp}
    todo = to_search(ls, seen, now)
    found, done = await search_addresses(s, todo, stamp)
    for r in got + found:
        have[r["item_id"]] = r
    seen.update({a: stamp for a in done})
    items = pd.DataFrame(list(have.values()), columns=ITEM_COLS)
    items["views"] = items["views"].astype("Int64")
    items["gone"] = items["gone"].astype(bool)
    views = views_table(ls, items)
    stats = {"datasets": len(ls), "known_ids": len(known), "ids_due": len(due), "ids_gone": len(gone), "addresses_left": len(todo) - len(done),
             "searched_now": len(done), "requests": s.used, "errors": s.errors, "items": len(items), "with_views": len(views),
             "found_by": views["found_by"].value_counts().to_dict()}
    return items, pd.DataFrame(sorted(seen.items()), columns=SEARCHED_COLS), views, stats


async def main_async(a) -> int:
    now = datetime.now(timezone.utc)
    ds = pd.read_parquet(a.datasets, columns=["dataset_id", "landing_page", "endpoints"])
    state = Path(a.state)
    items, searched = load(state, "items", ITEM_COLS), load(state, "searched", SEARCHED_COLS)
    t = time.time()
    async with Client(total=1, per_host=1, timeout=60) as c:
        items, searched, views, st = await run(ds, items, searched, a.searches, now, c)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    items.to_parquet(out / "items.parquet", index=False)
    searched.to_parquet(out / "searched.parquet", index=False)
    views.to_parquet(out / "views.parquet", index=False)
    st["minutes"] = round((time.time() - t) / 60, 1)
    share = st["with_views"] / max(st["datasets"], 1)
    lines = [f"# ArcGIS Online views, {now:%Y-%m-%d}", "",
             f"- Datasets with a view count: {st['with_views']:,} of {st['datasets']:,} ({share:.1%}); found by "
             + (", ".join(f"{k} {v:,}" for k, v in st["found_by"].items()) or "nothing yet"),
             f"- Addresses searched tonight: {st['searched_now']:,}; still to search: {st['addresses_left']:,}",
             f"- Item ids looked up: {st['ids_due']:,} due, {st['ids_gone']:,} no longer public",
             f"- Requests: {st['requests']:,}, {st['errors']:,} failed; {st['minutes']} minutes", "",
             "Views measure popularity, not who published the data. An item can cover several layers, so datasets can share a count; "
             "found_by service is the weakest match."]
    (out / "REPORT.md").write_text("\n".join(lines) + "\n")
    (out / "stats.json").write_text(json.dumps(st, indent=1))
    print("\n".join(lines))
    if st["requests"] and st["errors"] / st["requests"] > MAX_ERROR_SHARE:
        (out / "ALERTS").write_text(f"{st['errors']} of {st['requests']} searches failed\n")
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--datasets", required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--searches", type=int, default=3000, help="requests to ArcGIS Online in this run, at most")
    return asyncio.run(main_async(p.parse_args()))


if __name__ == "__main__":
    sys.exit(main())
