"""Who a dataset can be trusted to come from, and whether it is a best-in-class source (30 Nov 2026).

Computed at publish time from what we already hold (no recrawl; combine.py add_standing). In D1 since 23 Dec 2026: the
ranking (rank: "standing") and trusted_only read it, so a change to a rule here moves both.

`trust` per dataset, first rule that applies:
  curated   a hand-picked record (layer named "<record id>:<n>"), on the body's own service or hosted by the atlas
  registry  vocab/publishers.yaml matched it by host, ArcGIS Online organisation or a registered hosting arrangement;
            only where the entry is marked trusted: one marked `trusted: false` (a platform, or a server we've decided
            against) gives `none`, so the published value alone says whether a dataset is trusted
  copy      an Esri Living Atlas item on Esri's servers (publisher_type curated-collection on an ArcGIS Online
            organisation). A Living Atlas item that points at the publisher's own server is not a copy
  auto      a government, public-body or international publisher on a host (or ArcGIS Online organisation) that serves
            only such publishers: 95%+ of the datasets on it whose publisher type we know, and no Esri copies. Shared
            government domains (hessen.de, bc.ca) count; mixed hosts (contractors, generic arcgis.com, cloud buckets)
            don't
  listed    `none` by the rules above, but on the own server of a body in vocab/national_bodies.yaml (combine.py add_standing,
            atlas/authority.py own_server; 23 Dec 2026). Their servers miss `auto` where the crawl read some publisher types
            wrong: Natural England's layers in Defra group's organisation, the Met Office's. The ranking gives it `none`'s
            weight, so it moves no order: raising that is a ranking change, which needs new test searches
  none      anything else: businesses, universities, NGOs, unknown publishers, mixed hosts

`trusted` is true for curated, registry, auto and listed (the Worker's TRUSTED, behind find_datasets' trusted_only). It says whose
server the data is on, not that the data is right or current. `best_in_class` is the body's name from
vocab/best_in_class.yaml when any endpoint is on one of its hosts, organisations or paths; it never comes from the
credit line.

python -m atlas.trust DATASETS.parquet   prints a summary (counts by rule, type and country).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

from .datasets import CURATED_LAYER
from .publishers import GOV_DOMAIN, Matcher, load, regdomain, source_of

ROOT = Path(__file__).resolve().parent.parent
BEST = ROOT / "vocab" / "best_in_class.yaml"
AUTH_TYPES = {"central-gov", "public-body", "international", "regional-gov", "local-gov"}
UNJUDGED_TYPES = {"curated-collection", "unknown"}  # left out of a host's share: they say nothing about who runs it
AUTH_SHARE = 0.95
TRUSTED = ("curated", "registry", "auto", "listed")


def _endpoints(raw) -> list[dict]:
    try:
        eps = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return [e for e in eps if isinstance(e, dict)]


def host_key(url: str) -> str:
    """The unit a host is judged by: an ArcGIS Online organisation; a government host as it is; else its registered
    domain (so services.ga.gov.au and warehouse.ausseabed.gov.au are judged on their own, opendata.foo.com as foo.com)."""
    kind, key = source_of(url)
    if kind == "agol":
        return "agol:" + key
    if not key:
        return "none:"
    return "host:" + (key if GOV_DOMAIN.search(key) else regdomain(key))


def primary(eps: list[dict]) -> dict:
    data = [e for e in eps if e.get("protocol") != "landing"]
    return (data or eps or [{}])[0]


class BestInClass:
    def __init__(self, path: Path = BEST):
        doc = yaml.safe_load(path.read_text()) if path.exists() else {}
        self.hosts, self.orgs, self.paths = {}, {}, []
        for group in (doc or {}).values():
            for b in group or []:
                for h in b.get("hosts") or []:
                    self.hosts[h.lower()] = b["name"]
                for o in b.get("agol_orgs") or []:
                    self.orgs[o] = b["name"]
                for p in b.get("paths") or []:
                    self.paths.append((p, b["name"]))

    def match(self, urls: list[str]) -> str | None:
        for u in urls:
            for p, name in self.paths:
                if u.startswith(p):
                    return name
            kind, key = source_of(u)
            if kind == "agol":
                if key in self.orgs:
                    return self.orgs[key]
                continue
            parts = key.split(".")
            for i in range(len(parts) - 1):
                name = self.hosts.get(".".join(parts[i:]))
                if name:
                    return name
        return None


def assess(ds: pd.DataFrame, registry: list[dict] | None = None, best: BestInClass | None = None) -> pd.DataFrame:
    """One row per dataset: dataset_id, trust, trusted, publisher_id, publisher_name, hosted_by, best_in_class."""
    m = Matcher(load() if registry is None else registry)
    best = best or BestInClass()
    rows = []
    for r in ds[["dataset_id", "publisher", "publisher_type", "endpoints"]].itertuples(index=False):
        eps = _endpoints(r.endpoints)
        urls = [e.get("url", "") for e in eps]
        rows.append({
            "dataset_id": r.dataset_id, "publisher_type": r.publisher_type,
            "key": host_key(primary(eps).get("url", "")),
            "curated": bool(eps) and all(CURATED_LAYER.match(str(e.get("layer_name", ""))) for e in eps),
            "reg": m.match(urls, r.publisher or ""), "best_in_class": best.match(urls),
        })
    t = pd.DataFrame(rows)
    if t.empty:
        return pd.DataFrame(columns=["dataset_id", "trust", "trusted", "publisher_id", "publisher_name", "hosted_by",
                                     "best_in_class"])
    t["auth"] = t["publisher_type"].isin(AUTH_TYPES)
    cc = t["publisher_type"].eq("curated-collection")
    t["is_copy"] = cc & t["key"].str.startswith("agol:")
    judged = t["auth"].where(~t["publisher_type"].isin(UNJUDGED_TYPES))
    t["auth_j"] = judged.astype("float")
    g = t.groupby("key")
    share = g["auth_j"].mean()
    copies = g["is_copy"].any()
    gov_host = t["key"].map(share).ge(AUTH_SHARE) & ~t["key"].map(copies) & ~t["key"].eq("none:")

    reg = t["reg"]
    reg_hit = reg.map(lambda x: bool(x) and x.get("how") != "name")
    trust = pd.Series("none", index=t.index)
    trust[(t["auth"] | (cc & ~t["is_copy"])) & gov_host] = "auto"
    trust[t["is_copy"]] = "copy"
    reg_ok = reg_hit & reg.map(lambda x: bool(x and x.get("trusted")))
    trust[reg_ok] = "registry"
    trust[reg_hit & ~reg_ok] = "none"
    trust[t["curated"]] = "curated"
    trusted = trust.isin(TRUSTED)
    return pd.DataFrame({
        "dataset_id": t["dataset_id"], "trust": trust, "trusted": trusted,
        "publisher_id": reg.map(lambda x: x["id"] if x else None),
        "publisher_name": reg.map(lambda x: x["name"] if x else None),
        "hosted_by": reg.map(lambda x: x.get("hosted_by") if x else None),
        "best_in_class": t["best_in_class"],
    })


def main():
    ds = pd.read_parquet(sys.argv[1], columns=["dataset_id", "publisher", "publisher_type", "country", "endpoints"])
    a = assess(ds).merge(ds[["dataset_id", "publisher_type", "country"]], on="dataset_id")
    n = len(a)
    print(f"{n:,} datasets; trusted {a.trusted.sum():,} ({a.trusted.mean():.0%}); best in class {a.best_in_class.notna().sum():,}")
    print("\nby rule:", a.trust.value_counts().to_dict())
    print("\ntrusted share by publisher type:", a.groupby("publisher_type").trusted.mean().round(2).to_dict())
    top = a.groupby("country").agg(n=("trusted", "size"), trusted=("trusted", "mean")).sort_values("n", ascending=False)
    print("\nby country (largest 12):\n" + top.head(12).round(2).to_string())
    print("\nbest in class:\n" + a.best_in_class.value_counts().to_string())


if __name__ == "__main__":
    main()
