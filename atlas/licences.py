"""Licences we infer rather than read. Applied at publish time (combine.py); the wave files keep what was crawled.

US federal works: work made by US federal employees has no US copyright (17 U.S.C. §105). A US dataset from a
federal publisher (publisher_type central-gov, country US) that states no open licence is marked open, with the
inference spelled out in the licence text. It is skipped when the credit line names a non-federal party, because
§105 doesn't cover contractors', universities' or states' work. Approved by Rob, 17 Nov 2026.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

US_FEDERAL = ("US federal government work: public domain in the US "
              "(inferred, 17 U.S.C. §105; not stated by the publisher)")
PARTLY_OPEN = "Partly open:"  # how a hand-written licence_note starts when the named open licence leaves part of the data out
UNKNOWN = "unknown"  # `licence` is the publisher's statement or this; the atlas's own readings go in `licence_note`
NON_FEDERAL = re.compile(
    r"universit|college|institut(?:e|o)\b|\binc\b|\bllc\b|\bltd\b|corporation|\bcorp\b|associates|consult|"
    r"\bstate of\b|state university|county|\bcity of\b|commonwealth|\btribe|nation\b|foundation|conservancy|"
    r"\bwwf\b|\btnc\b|lab\b|laborator", re.I)
# labs named here are federal ones; "lab" alone above is a non-federal hint unless it's one of these
FEDERAL_LABS = re.compile(r"national (?:renewable energy|energy technology) lab|\bnrel\b|\bnetl\b|\bornl\b|\bpnnl\b|"
                          r"\blanl\b|\bsandia\b|argonne|\bnoaa\b.*lab", re.I)


def recognise(ds: pd.DataFrame) -> pd.DataFrame:
    """Re-read the dataset's licence text with the current rule, so a rule fix reaches every wave without a recrawl.
    Before 25 Nov 2026 the crawl missed licences given as URLs (creativecommons.org/licenses/by/4.0/,
    .../publicdomain/zero/1.0/, dcat-ap.de dl-by-de) and counted CC BY-NC and BY-ND as open.
    Upgrade-only, except where the text names an NC or ND term: a crawled `open_licence` can come from a layer's own
    licence text, which the dataset row doesn't carry, so a dataset text that names nothing open doesn't undo it."""
    from .quality import is_open_licence, names_nc_or_nd
    if not {"licence", "open_licence"} <= set(ds.columns):
        return ds
    lic = ds["licence"].fillna("").astype(str)
    old = ds["open_licence"].fillna(False).astype(bool)
    # Open licences is_open_licence misses (OPEN_MORE, by licence_class's rules, so the flag and the class can't disagree).
    # Put right 23 Dec 2026. is_open_licence itself stays as it is: the crawl scores quality with it, and a changed score
    # would move the usual search order.
    # The full text of the OGL ("commercially and non-commercially") used to read as non-commercial and lose its flag here.
    memo = {t: licence_class(t) == ("open", "named-more") for t in lic.unique()}
    wide = lic.map(memo).astype(bool)
    more = ~old & wide
    up = lic.map(is_open_licence) & ~old
    down = old & lic.map(names_nc_or_nd) & ~wide
    print(f"licences: rule re-read: {int(up.sum()):,} now open; {int((more & ~up).sum()):,} more by the wider rule; "
          f"{int(down.sum()):,} no longer open (NC or ND named)", flush=True)
    up = up | more
    return ds.assign(open_licence=(old | up) & ~down)


def infer(ds: pd.DataFrame) -> pd.DataFrame:
    if not {"publisher_type", "country", "licence", "open_licence"} <= set(ds.columns):
        return ds
    lic = ds["licence"].fillna("").astype(str)
    fed = (ds["publisher_type"] == "central-gov") & (ds["country"] == "US") & ~ds["open_licence"].fillna(False).astype(bool)
    other = lic.str.contains(NON_FEDERAL) & ~lic.str.contains(FEDERAL_LABS)
    m = fed & ~other
    credit = lic[m].str.strip().str.slice(0, 300)
    ds = ds.copy()
    if "licence_note" not in ds.columns:
        ds["licence_note"] = ""
    # The publisher stated a credit, not a licence: `licence` stays "unknown" and the inference goes in the note.
    ds.loc[m, "licence_note"] = US_FEDERAL + credit.map(lambda c: f". Credits: {c}" if c else "")
    ds.loc[m, "licence"] = UNKNOWN
    ds.loc[m, "open_licence"] = True
    print(f"licences: {int(m.sum()):,} US federal datasets marked open (inferred); "
          f"{int((fed & other).sum()):,} skipped because the credit names a non-federal party", flush=True)
    return ds


OVERRIDES = Path(__file__).resolve().parent.parent / "vocab" / "licence_overrides.yaml"


def overrides(ds: pd.DataFrame) -> pd.DataFrame:
    """Licences, attribution lines and terms recorded by hand (vocab/licence_overrides.yaml). Adds `attribution` and
    `terms` columns (blank where nothing is recorded). A rule's `licence` is the licence as the publisher states it (or
    "unknown"); where, when and by whom it was read, conflicts and caveats go in `licence_note` (12 Dec 2026)."""
    import json
    from urllib.parse import urlsplit

    import yaml

    rules = (yaml.safe_load(OVERRIDES.read_text()) or {}).get("rules") or [] if OVERRIDES.exists() else []
    for r in rules:
        r["_layers"] = re.compile(r["layers"]) if r.get("layers") else None
        r["_url"] = re.compile(r["url"]) if r.get("url") else None
    hosts = {r["host"] for r in rules}
    ds = ds.copy()
    for col in ("attribution", "terms", "licence_note"):
        if col not in ds.columns:
            ds[col] = ""
    lic, opn, att, trm = list(ds["licence"]), list(ds["open_licence"]), list(ds["attribution"]), list(ds["terms"])
    note = list(ds["licence_note"])
    n = 0
    for i, eps_json in enumerate(ds["endpoints"]):
        if not eps_json or not any(h in eps_json for h in hosts):
            continue
        eps = json.loads(eps_json)
        for r in rules:
            hit = any(urlsplit(e.get("service_url") or e.get("url") or "").netloc.lower() == r["host"]
                      and (r["_layers"] is None or r["_layers"].search(e.get("layer_name") or ""))
                      and (r["_url"] is None or r["_url"].search(e.get("url") or "")) for e in eps)
            if not hit:
                continue
            if r.get("licence") and not (r.get("only_if_not_open") and bool(opn[i])):
                lic[i], opn[i] = r["licence"], bool(r.get("open", opn[i]))
                note[i] = r.get("licence_note", "") or ""  # a new licence replaces the old note too
            att[i] = r.get("attribution", att[i]) or ""
            trm[i] = r.get("terms", trm[i]) or ""
            n += 1
            break
    print(f"licences: {n:,} datasets given a recorded licence, attribution or terms (vocab/licence_overrides.yaml)", flush=True)
    return ds.assign(licence=lic, open_licence=opn, attribution=att, terms=trm, licence_note=[n if isinstance(n, str) else "" for n in note])


# ---- Licence class (standing step 4, 22 Dec 2026; docs/trusted-services-design.md (d)) ----------------------------
# One of CLASSES per dataset, from the published `licence`, `open_licence` and `licence_note`. It adds a field; it never
# changes those three. `licence_basis` says which rule decided, for the report and tests; it isn't published.
#
#   open           an open licence is named (is_open_licence, or OPEN_MORE below), or `open_licence` is set from a layer's
#                  own text or by hand
#   open-inferred  open by the atlas's rule, not the publisher's word (US federal works)
#   esri-mla       Esri's Master License Agreement or terms of use
#   restricted     the publisher limits use: non-commercial, no derivatives, personal use, no copying on, permission
#                  first, all rights reserved, access limited under INSPIRE article 13
#   stated         terms of some kind that none of the above can place
#   unknown        nothing about terms: blank, a placeholder, a credit line, or a bare copyright line. A credit says who
#                  made the data and a copyright line who owns it; neither says what anyone may do with it
CLASSES = ("open", "open-inferred", "esri-mla", "restricted", "stated", "unknown")

ESRI_TERMS = re.compile(r"esri (?:\w+ )?(?:master (?:licen[cs]e agreement|terms of use)|terms of (?:use|service))|"
                        r"goto\.arcgisonline\.com/legal|esri\.com/(?:\S*/)?legal|\besri mla\b", re.I)
# Open licences is_open_licence misses. recognise() sets `open_licence` by them since 23 Dec 2026.
OPEN_MORE = re.compile(
    r"open[- ]government[- ]licen[cs]e|\bOGL ?v?\d|licence-du-gouvernement-ouvert|licence du gouvernement ouvert|"
    r"dcat-ap\.ch/vocabulary/licenses/terms_(?:open|by)\b(?!_ask)|"  # opendata.swiss: free use, with or without the source named
    r"\bgeonutzv\b|nutzungsbestimmungen für die bereitstellung von geodaten des bundes|"  # GeoNutzV: any use, source named
    r"ons\.gov\.uk/methodology/geography/licences|"  # ONS's page: boundaries under OGL v3 (read 22 Dec 2026; Rob's yes the same night)
    r"CC-?BY-?4\.?0(?![\w-])|\bby-sa\b", re.I)
# Not licence words: the state in a North Carolina address or a chart number (", NC 27603" is not CC BY-NC 2...), and
# "freely distributable without permission", which grants
NOISE = re.compile(r"(?<!BY)(?<!BY[- ])\bNC[ -](?=\d{4}|\d-\d)|\bfree(?:ly)? \w+ without (?:\w+ ){0,2}permission", re.I)
NOT_COMMERCIAL = re.compile(
    r"nicht[- ]?(?:kommerziell|gewerblich)|nichtkommerziell|usages? commercia\w+ (?:est |sont )?interdit|non commercia(?:le|les|aux)\b|"
    r"\bno comercial|niet[- ]?commerci|prohibi\w+ (?:el |su )?uso comercial|"
    r"not (?:to be used |be used |intended )?for (?:any )?commercial|commercial (?:use|profit|purposes?) (?:is |are )?(?:not|prohibited|forbidden)|"
    r"licencia-\w+-NC\b", re.I)
BOTH_USES_MORE = re.compile(r"comercial\w* (?:y|o|e) (?:para )?(?:fines )?no comercial\w*|commercia\w+ (?:et|ou) non commercia\w+|"
                            r"commerci\w+ (?:en|of) niet[- ]?commerci\w+|commercially (?:and|or) non-?commercially", re.I)
RESTRICTED = re.compile(
    r"personal[- ]use|personal,? private|private use only|internal (?:business )?use only|for internal use|"
    r"\bno part of\b.{0,80}\bmay be\b|"
    r"(?:may|must|shall|can|should) ?not be (?:re-?)?(?:distributed|sold|reproduced|copied|published|used|shared|disseminated) (?!for (?:navigation|legal|engineering|survey|detail|property))"
    r"(?=.{0,80}\b(?:without|unless|except)\b)|"
    r"(?:may|must|shall) not be (?:re-?)?(?:distributed|sold)\b|"
    r"not (?:permitted|allowed|authori[sz]ed) to (?:export|copy|re-?distribute|download|re-?sell|share|reproduce)|"
    r"(?:re-?distribution|re-?sale|reproduction|copying|re-?use) (?:of [^.]{0,60} )?(?:is |are )?(?:strictly )?(?:prohibited|forbidden|not (?:permitted|allowed))|"
    r"without (?:the )?(?:\w+[, ]+){0,4}(?:permission|consent|authori[sz]ation)\b|"
    r"\bohne (?:\w+ ){0,5}(?:genehmigung|zustimmung|erlaubnis|einwilligung)\b|"
    r"all rights reserved|alle rechte vorbehalten|tous droits réservés|tutti i diritti riservati|todos los derechos reservados|"
    r"alle rechten voorbehouden|"
    r"inspire[- ](?:end[- ]user[- ])?licen[cs]e|end[- ]user licen[cs]e|"  # Ordnance Survey's INSPIRE end user licence
    r"INSPIRE_Directive_Article13|dcat-ap\.ch/vocabulary/licenses/terms_(?:by_)?ask|"
    r"reutilización comercial [^.]{0,60}contrato|"
    r"\bWDPA\b.{0,20}terms|UNEP-WCMC general data licen|crown estate public data licen|"  # commercial use by permission; view only
    r"\bnot grant permission|\bmay not (?:permit|allow) (?:the )?(?:re-?use|third)|may be restricted under relevant legislation", re.I)
PLACEHOLDER = re.compile(r"^[\s\[\]\"'.|,;:-]*(?:(?:n/?a|none|null|unknown|not (?:specified|stated|provided|applicable)|licen[cs]e not (?:specified|stated|provided)|"
                         r"otherrestrictions|otherconstraints|copyright|licen[cs]e|see description|zie beschrijving|"
                         r"conditions? (?:to access and use )?unknown|conditionsunknown|https?://\S*(?:conditionsunknown|licentieonbekend)|keine|geen|aucune?|ninguna?|non)"
                         r"[\s\[\]\"'.|,;:-]*)*$", re.I)
TERMS_WORDS = re.compile(
    r"licen[cs]|lizenz|licenc?ia|licenza|licença|\bterms\b|conditions?\b|constraint|limitation|restrict|permi(?:t|ssion)|prohibit|"
    r"disclaim|warrant|liab|responsib|\bas is\b|free of charge|freely|\bopen data\b|open access|\bpublic access\b|no ?limitations|"
    r"\b(?:to be|be|is|are|not|may be|intended|data) used?\b(?! in\b)|\buse of (?:this|these|the) (?:data|information|service|map|layer)|acknowledge?ment of|must (?:acknowledge|cite|credit)|"
    r"nutzung|bedingung|\bAGB\b|gebühr|kostenlos|kostenfrei|entgelt|frei zugänglich|verbindlich|"
    r"\butilis|\blibre|gratuit|abonnement|\buso\b|condicion|gratuito|acceso|acceso libre|condizion|libero|utilizz|"
    r"gebruik|voorwaarden|openbaar|\bodm[ií]nky|\bvyužit|užití|podmínk|warunki|vilkår|villkor|re-?use|^free\b|^public$|/terms|terms[-_]of|sin restricciones|sem restrições|"
    r"conditionsapply|zugriffsbeschränk|ogranicze|warunk|user agreement|^custom \(|want to use|unrelated use|open_data", re.I)
CREDIT_COPYRIGHT = re.compile(r"©|\(c\)|copyright|\bcopr\b|urheberrecht", re.I)


def licence_class(text, open_licence: bool = False, note="") -> tuple[str, str]:
    """(class, basis) for one dataset. First rule that applies."""
    from .quality import BOTH_USES, is_open_licence, names_nc_or_nd

    t = re.sub(r"\s+", " ", text if isinstance(text, str) else "").strip()
    n = note if isinstance(note, str) else ""
    if ESRI_TERMS.search(t):
        return "esri-mla", "esri"
    if n.startswith(PARTLY_OPEN):  # set by hand: an open licence that doesn't cover all of it
        return "stated", "partly-open"
    if open_licence:
        if is_open_licence(t) or OPEN_MORE.search(t):
            return "open", "named"
        if n.startswith(US_FEDERAL[:20]) or re.search(r"\binferred\b|US federal work", n):
            return "open-inferred", "us-federal"
        return "open", "layer-or-hand"
    c = NOISE.sub(" ", BOTH_USES_MORE.sub(" ", BOTH_USES.sub(" ", t)))
    if names_nc_or_nd(c) or NOT_COMMERCIAL.search(c):
        return "restricted", "non-commercial or no derivatives"
    if OPEN_MORE.search(t):
        return "open", "named-more"
    if RESTRICTED.search(c):
        return "restricted", "limits"
    if not t or PLACEHOLDER.match(t):
        return "unknown", "blank" if not t or t.lower() == UNKNOWN else "placeholder"
    if TERMS_WORDS.search(t):
        return "stated", "terms"
    if CREDIT_COPYRIGHT.search(t):
        return "unknown", "copyright-line"
    return "unknown", "credit"


def classify(ds: pd.DataFrame) -> pd.DataFrame:
    """One row per dataset: licence_class, licence_basis (same index as ds)."""
    note = ds["licence_note"] if "licence_note" in ds.columns else pd.Series("", index=ds.index)
    memo, out = {}, []
    for k in zip(ds["licence"].fillna(""), ds["open_licence"].fillna(False).astype(bool), note.fillna("")):
        if k not in memo:
            memo[k] = licence_class(*k)
        out.append(memo[k])
    return pd.DataFrame(out, columns=["licence_class", "licence_basis"], index=ds.index)


def main():
    """python -m atlas.licences DATASETS.parquet: counts per class and market, and the wording left in `stated`."""
    import sys

    ds = pd.read_parquet(sys.argv[1], columns=["dataset_id", "country", "licence", "licence_note", "open_licence"])
    ds = ds.join(classify(ds))
    c = ds["country"].fillna("")
    mk = c.where(c.isin(["GB", "US", "AU", "NL"]), "other")
    print(pd.crosstab(ds["licence_class"], mk, margins=True).to_string())
    print("\n" + pd.crosstab([ds["licence_class"], ds["licence_basis"]], mk).to_string())
    for m in ("GB", "US", "AU", "NL", "other"):
        s = ds[(mk == m) & ds["licence_class"].eq("stated")]["licence"].str.replace(r"\s+", " ", regex=True)
        print(f"\n## stated, {m}: {len(s):,} datasets, {s.nunique():,} wordings")
        print("\n".join(f"{n:6} {t[:200]}" for t, n in s.value_counts().head(25).items()))


if __name__ == "__main__":
    main()
