"""How much authority a dataset's publisher has: the main signal of the atlas's standing (step 3, 22 Dec 2026; design:
claude/atlas-standing-design-2026-12-16.md in the claude.ai project).

NOT wired into the publish yet: like atlas/trust.py it arrives with the ranking change, behind that change's opt-in.

Levels, highest first (`RANK`):
  national-authority, international-authority   the body that holds the job for its subject (vocab/national_bodies.yaml)
  national      other central government, national public bodies and other intergovernmental bodies
  regional      states, provinces, Länder, devolved bodies, river basins
  local         councils, counties, cities, municipalities
  academic      universities and research institutes
  other         NGOs, charities, companies, partnerships
  unknown       can't tell

Per dataset, the first of these that applies (`authority_basis` says which):
  list        its server, ArcGIS Online organisation or address path belongs to a listed body (in an organisation, a
              credit that plainly names a council, university or charity goes by `name` instead)
  list-name   the credit names a listed body, on a server we can tie to a government, on a shared platform, on one of
              our hosted or curated records, or on an Esri copy (atlas/trust.py's `copy` signal lowers copies, not this)
  platform    a shared platform whose credit names nobody on the list: the platform's default
  name        words in the publisher's name (council, Gemeinde, State of, University)
  type        the crawl's publisher type, where it says one clear thing. `public-body` doesn't: councils, states and
              ministries all carry it. Nor do `unknown` and `curated-collection`
  model       the one-off model pass (vocab/authority_model.csv), for what is left. It can't give a top level: a name
              it calls the national authority gets `national`
  model-unsure  the same, where the model said it was choosing between two levels
  none        nothing says: unknown

A credit naming a listed body on some other server (a reuser's organisation) is not the body: it goes on to the later
rules, and `authority_claim` keeps the name so it can be looked at.

python -m atlas.authority report DATASETS.parquet              counts, and what the rules can't place
python -m atlas.authority names DATASETS.parquet --out n.jsonl  the names for the model pass (atlas/authority_batch.py)
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd
import yaml

from .datasets import CURATED_LAYER
from .publishers import GOV_DOMAIN, source_of
from .trust import _endpoints, host_key, primary

ROOT = Path(__file__).resolve().parent.parent
BODIES = ROOT / "vocab" / "national_bodies.yaml"
CORRECTIONS = ROOT / "vocab" / "publisher_corrections.yaml"
MODEL = ROOT / "vocab" / "authority_model.csv"

RANK = {"national-authority": 0, "international-authority": 0, "national": 1, "regional": 2, "local": 3, "academic": 4,
        "other": 5, "unknown": 6}
TOP = {"national-authority", "international-authority"}
MARKETS = {"uk": "GB", "us": "US", "au": "AU", "nl": "NL"}
TYPE_LEVEL = {"central-gov": "national", "international": "national", "regional-gov": "regional", "local-gov": "local",
              "academic": "academic", "research": "academic", "business": "other", "civil-society": "other"}

# Words in a publisher's name, in order: the first that matches wins. Kept to words that mean one thing; anything
# subtler is the model's job. Accents are matched as written.
_US_STATES = ("Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|"
              "Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|"
              "Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York State|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|"
              "Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington State|"
              "West Virginia|Wisconsin|Wyoming")
NAME_RULES = [
    ("academic", r"\buniversi|\buniversität|\bhochschule\b|\bcollege\b|\binstitute of technology\b"),
    ("local", r"\b(county|city|borough|district|town|shire|parish|municipal|metropolitan borough|regional) council\b|\bcouncil of the city\b|"
              r"\b(city|town|township|village|borough|county|municipality) of\b|\b(city|county) (gis|government)\b|\bcounty\b(?! durham)|"
              r"\bgemeente\b|\bgemeinde\b|\bstadt\b|\blandkreis\b|\bkreis\b|\blandeshauptstadt\b|\bcommune de\b|\bville de\b|"
              r"\bcomune di\b|\bayuntamiento\b|\bajuntament\b|\bconcello\b|\bmunicipio\b|\bmunicipalidad\b|\bmunicípio\b|"
              r"\bcâmara municipal\b|\bkommune\b|\bkommun\b|\bmunicipality\b|\bδήμος\b|\bborough of\b|\bshire of\b|\btownship\b|"
              r"\bim auftrag (von|der)\b|"  # a German state office serving a municipality's plans: the plan is the municipality's
              r"\b(city|district|borough) council\b|\bcommunauté d['’]agglomération\b|\bmétropole\b"),
    ("regional", r"\bstate of (" + _US_STATES + r")\b|\b(" + _US_STATES + r") (state )?(department|division|bureau|office|geological survey)\b|"
                 r"\bprovincie\b|\bprovince (of|de)\b|\bwaterschap\b|\bhoogheemraadschap\b|\bregione\b|\bcomunidad autónoma\b|\bjunta de\b|"
                 r"\bgeneralitat\b|\bxunta\b|\blandesamt\b|\blandesbetrieb\b|\bland (hessen|brandenburg|tirol|salzburg|kärnten|steiermark)\b|"
                 r"\bbayerisches (landesamt|staatsministerium)\b|\bconseil départemental\b|\bconseil régional\b|"
                 r"\bgovernment of (alberta|british columbia|ontario|manitoba|saskatchewan|nova scotia|yukon|western australia|south australia|"
                 r"new brunswick|newfoundland|prince edward|nunavut|the northwest territories)|\b(queensland|victorian|tasmanian|nsw|act) government\b|"
                 r"\bnsw (department|rural|environment)|^new south wales\b"),
    # no company endings here: a GmbH can be a public body (Umweltbundesamt GmbH is Austria's environment agency)
    ("other", r"\besri\b|\bwildlife trust\b|\brivers trust\b|\bnational trust\b|\bopenstreetmap\b"),
]
NAME_RULES = [(lvl, re.compile(rx, re.I)) for lvl, rx in NAME_RULES]
# Government domains that belong to one tier. A host here says who runs it better than a name such as "Primary
# Industries"; councils on them are caught first by name.
HOST_RULES = [
    ("regional", re.compile(r"\.(nsw|vic|qld|sa|wa|tas|nt|act)\.gov\.au$", re.I)),
    ("regional", re.compile(r"(^|\.)(noord-holland|zuid-holland|zeeland|flevoland|provinciegroningen|fryslan|drenthe|overijssel|gelderland|"
                            r"provincie-utrecht|brabant|limburg)\.nl$", re.I)),
    ("local", re.compile(r"(^|\.)(utrecht|zwolle|arnhem|amsterdam|rotterdam|haarlem|oss|gooisemeren|denhaag|eindhoven)\.nl$", re.I)),
]


def level_from_name(name: str, country: str = "") -> str | None:
    n = re.sub(r"\s+", " ", name or "").strip()
    if country == "NZ" and re.search(r"\bregional council\b", n, re.I):
        return "regional"  # New Zealand's sit above the districts; Queensland's are councils
    if country == "US" and re.search(r"\btribes?\b", n, re.I):
        return "regional"  # sovereign governments; the scale has no level of its own for them (Rob, 22 Dec)
    if country in ("GB", "AU") and re.search(r"\b(council|national park authority)\b", n, re.I):
        return "local"  # county, district, borough, unitary, shire, city: in these two a council is always local
    for lvl, rx in NAME_RULES:
        if rx.search(n):
            return lvl
    return None


def level_from_host(host: str) -> str | None:
    for lvl, rx in HOST_RULES:
        if rx.search(host or ""):
            return lvl
    return None


def name_key(publisher: str, country: str) -> str:
    """What the model pass and its answers are keyed by."""
    return (country or "").upper() + "|" + re.sub(r"\s+", " ", (publisher or "").strip()).casefold()


class Bodies:
    def __init__(self, path: Path = BODIES):
        doc = yaml.safe_load(path.read_text()) if path.exists() else {}
        self.byid, self.hosts, self.orgs, self.paths, self.names, self.platforms = {}, {}, {}, [], [], {}
        for group, items in (doc or {}).items():
            for b in items or []:
                if group == "platforms":
                    self.platforms[b["key"]] = b
                    continue
                b = {**b, "country": MARKETS.get(group, "")}
                if b["level"] not in RANK:
                    raise ValueError(f"{b['id']}: unknown level {b['level']}")
                if b["id"] in self.byid:
                    raise ValueError(f"{b['id']}: listed twice")
                self.byid[b["id"]] = b
                m = b.get("match") or {}
                for h in m.get("hosts") or []:
                    self.hosts[h.lower()] = b
                for o in m.get("agol_orgs") or []:
                    self.orgs[o] = b
                self.paths += [(p, b) for p in m.get("paths") or []]
                if m.get("names"):
                    self.names.append((re.compile(m["names"], re.I), b))

    def by_place(self, url: str) -> dict | None:
        for p, b in self.paths:
            if (url or "").startswith(p):
                return b
        kind, key = source_of(url)
        if kind == "agol":
            return self.orgs.get(key)
        parts = key.split(".")
        for i in range(len(parts) - 1):  # the longest listed name wins: fwspublicservices.wim.usgs.gov before usgs.gov
            b = self.hosts.get(".".join(parts[i:]))
            if b:
                return b
        return None

    def by_name(self, credit: str, country: str) -> dict | None:
        """The listed body a credit names. The dataset's country, when it has one, must be the body's; an
        international body can be credited anywhere."""
        c = re.sub(r"\s+", " ", credit or "").strip()
        for rx, b in self.names:
            if (not b["country"] or not country or b["country"] == country) and rx.search(c):
                return b
        return None


def load_corrections(path: Path = CORRECTIONS) -> dict:
    doc = yaml.safe_load(path.read_text()) if path.exists() else {}
    return {(s["host"].lower(), s["was"]): s for s in (doc or {}).get("servers") or []}


def correct_publishers(ds: pd.DataFrame, rules: dict | None = None) -> pd.DataFrame:
    """Names and types put right by server (vocab/publisher_corrections.yaml), only where the wrong name is still there."""
    rules = load_corrections() if rules is None else rules
    pub, typ = ds["publisher"].copy(), ds["publisher_type"].copy()
    wrong = {w for _, w in rules}
    n = 0
    for i in ds.index[ds["publisher"].isin(wrong)]:
        host = source_of(primary(_endpoints(ds.at[i, "endpoints"])).get("url", ""))[1]
        s = rules.get((host, ds.at[i, "publisher"]))
        if s:
            pub.at[i], typ.at[i] = s["publisher"], s["type"]
            n += 1
    print(f"publishers: {n} datasets given the right publisher by server (vocab/publisher_corrections.yaml)", flush=True)
    return ds.assign(publisher=pub, publisher_type=typ)


def load_editions(path: Path = CORRECTIONS) -> dict:
    doc = yaml.safe_load(path.read_text()) if path.exists() else {}
    return {s["host"].lower(): [(w, re.compile(s[w])) for w in ("draft", "superseded") if s.get(w)] for s in (doc or {}).get("editions") or []}


def load_model(path: Path = MODEL) -> dict:
    """key -> level, or (level, False) where the model said it was choosing between two."""
    if not path.exists():
        return {}
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {k: (lvl if s == "yes" else (lvl, False)) for k, lvl, s in zip(df["key"], df["level"], df["sure"])}


def assess(ds: pd.DataFrame, bodies: Bodies | None = None, model: dict | None = None) -> pd.DataFrame:
    """One row per dataset: dataset_id, authority, authority_basis, authority_body, authority_claim,
    and edition (superseded or draft, on the few servers that keep old versions)."""
    bodies = bodies or Bodies()
    model = load_model() if model is None else model
    editions = load_editions()
    rows = []
    for r in ds[["dataset_id", "publisher", "publisher_type", "country", "endpoints"]].itertuples(index=False):
        eps = _endpoints(r.endpoints)
        e = primary(eps)
        url = e.get("url", "")
        kind, key = source_of(url)
        host = key if kind == "host" else ""
        country = (r.country or "") if isinstance(r.country, str) else ""
        name = r.publisher if isinstance(r.publisher, str) else ""
        typ = r.publisher_type if isinstance(r.publisher_type, str) else ""
        curated = bool(eps) and all(CURATED_LAYER.match(str(x.get("layer_name", ""))) for x in eps)
        plat = bodies.platforms.get(host_key(url)) or bodies.platforms.get("host:" + host)
        lvl = basis = body = claim = None
        b = bodies.by_place(url)
        guest = level_from_name(name, country) if b and kind == "agol" else None
        if guest and RANK[guest] > RANK[b["level"]] and not bodies.by_name(name, country):
            lvl, basis = guest, "name"  # a council's or a charity's layer in a listed body's ArcGIS Online organisation
        elif b:
            lvl, basis, body = b["level"], "list", b["id"]
            if lvl == "unknown":  # an edge case still waiting for Rob: found, not placed
                basis = "list-undecided"
        else:
            b = bodies.by_name(name, country)
            copy = typ == "curated-collection" and (kind == "agol" or key.endswith("arcgis.com"))
            if b and (curated or plat or copy or (host and GOV_DOMAIN.search(host))):
                lvl, basis, body = b["level"], "list-name", b["id"]
            else:
                claim = b["id"] if b else None
                if plat and plat.get("default"):
                    lvl, basis = level_from_name(name, country) or plat["default"], "platform"
        if not lvl:
            lvl = level_from_name(name, country) or level_from_host(host)
            basis = "name" if lvl else None
        if not lvl and typ in TYPE_LEVEL:
            lvl, basis = TYPE_LEVEL[typ], "type"
        if not lvl:
            m = model.get(name_key(name, country))
            if m:
                m, basis = (m[0], "model-unsure") if isinstance(m, tuple) else (m, "model")
                lvl = "national" if m in TOP else m
        rows.append((r.dataset_id, lvl or "unknown", basis or "none", body, claim,
                     next((w for w, rx in editions.get(host, []) if rx.search(url)), None)))
    out = pd.DataFrame(rows, columns=["dataset_id", "authority", "authority_basis", "authority_body", "authority_claim", "edition"])
    for c in ("authority_body", "authority_claim", "edition"):  # None, not NaN, where there is none
        out[c] = pd.Series([v if isinstance(v, str) else None for v in out[c]], index=out.index, dtype=object)
    return out


def own_server(ds: pd.DataFrame, a: pd.DataFrame) -> pd.Series:
    """True where a dataset sits on a listed body's own server, ArcGIS Online organisation or address path, or on a platform
    whose bodies are all national authorities (`default: national-authority`: Defra group's two organisations). A guest there
    (a council, a charity) doesn't count, nor does a body only credited on somebody else's server."""
    b = Bodies()
    group = {k for k, p in b.platforms.items() if p.get("default") in TOP}
    key = [host_key(primary(_endpoints(e)).get("url", "")) for e in ds["endpoints"]]
    basis, lvl = a["authority_basis"].to_numpy(), a["authority"].to_numpy()
    return pd.Series([bs == "list" or (k in group and lv in TOP) for k, bs, lv in zip(key, basis, lvl)], index=ds.index)


def names_for_model(ds: pd.DataFrame, a: pd.DataFrame) -> pd.DataFrame:
    """The distinct publisher names the rules can't place, with what the model may use: country, servers, a few titles."""
    j = ds.merge(a, on="dataset_id")
    j = j[j["authority_basis"].isin(["none", "model", "model-unsure"]) & j["publisher"].fillna("").str.strip().ne("")]
    if j.empty:
        return pd.DataFrame(columns=["key", "publisher", "country", "type", "n", "hosts", "titles", "claim"])
    j = j.assign(key=[name_key(p, c if isinstance(c, str) else "") for p, c in zip(j["publisher"], j["country"])],
                 host=[source_of(primary(_endpoints(e)).get("url", "")) for e in j["endpoints"]])
    out = []
    for k, g in j.groupby("key", sort=True):
        hosts = list(dict.fromkeys(("ArcGIS Online" if kd == "agol" else h) for kd, h in g["host"]))[:3]
        out.append({"key": k, "publisher": g["publisher"].iat[0], "country": k.split("|", 1)[0], "type": g["publisher_type"].mode().iat[0],
                    "n": len(g), "hosts": hosts, "titles": [str(t)[:80] for t in dict.fromkeys(g["title"].fillna("")) if t][:3],
                    "claim": next((c for c in g["authority_claim"] if c), None)})
    return pd.DataFrame(out).sort_values("n", ascending=False, kind="stable").reset_index(drop=True)


def controls(ds: pd.DataFrame, a: pd.DataFrame, per_level: int = 35) -> pd.DataFrame:
    """Names whose level is already known from the list or the name rules, mixed into the model pass to measure it.
    Deterministic: the same names every time (ordered by a hash of the key)."""
    import hashlib

    j = ds.merge(a, on="dataset_id")
    j = j[j["authority_basis"].isin(["list", "name"]) & j["publisher"].fillna("").str.strip().ne("") & (j["publisher_type"] != "curated-collection")]
    undecided = {i for i, b in Bodies().byid.items() if b.get("ask")}
    j = j[~j["authority_body"].isin(undecided)]
    j = j.assign(level=j["authority"].replace("international-authority", "national-authority"),
                 authority_basis="none")
    out = []
    for lvl, g in j.groupby("level"):
        n = names_for_model(ds[ds["dataset_id"].isin(g["dataset_id"])], g[a.columns])
        n = n.assign(expected=lvl, h=[hashlib.sha1(k.encode()).hexdigest() for k in n["key"]]).sort_values("h").head(per_level)
        out.append(n.drop(columns="h"))
    c = pd.concat(out, ignore_index=True)
    return c[~c["key"].duplicated(keep=False)]  # one name at two levels is no control


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["report", "names"])
    ap.add_argument("datasets")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    ds = pd.read_parquet(args.datasets, columns=["dataset_id", "title", "publisher", "publisher_type", "country", "endpoints"])
    ds = correct_publishers(ds)
    a = assess(ds)
    if args.cmd == "names":
        n = names_for_model(ds, a)
        both = pd.concat([n.assign(expected=None), controls(ds, a)], ignore_index=True)
        both.to_json(args.out, orient="records", lines=True, force_ascii=False)
        print(f"{len(both) - len(n)} control names added")
        print(f"{len(n):,} names covering {int(n['n'].sum()) if len(n) else 0:,} datasets the rules can't place")
        return
    j = ds[["dataset_id", "country"]].merge(a, on="dataset_id")
    print(f"{len(j):,} datasets\n\nby level:\n{j.authority.value_counts().to_string()}\n\nby basis:\n{j.authority_basis.value_counts().to_string()}")
    m = j[j.country.isin(MARKETS.values())]
    print("\nmarkets:\n" + pd.crosstab(m.authority, m.country).to_string())


if __name__ == "__main__":
    main()
