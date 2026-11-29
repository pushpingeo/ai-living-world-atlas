"""Nightly health check of the hosted OpenStreetMap copy, run by the sweep workflow.

Prints a markdown section for results/liveness/REPORT.md:
- the bucket's lifecycle rules, read from the Cloudflare API (so the report shows what is actually set);
- per market, how old the live manifest is and the oldest release folder it points into.

Why: the R2 rule "osm-old-releases" deletes objects under osm/20 some days after upload. The copy is rebuilt every
three months (28 Nov 2026; weekly before), so a release is live for about 92 days, and an extract a run couldn't build
keeps pointing into the release before it (`carried`, up to 100 days old) for another 92. The rule must therefore be
at least RULE_MIN_DAYS. If publishing stops, the rule would in time delete files a live manifest still points to.
This check warns well before, and warns if the rule is shorter than that.

Never fails the sweep itself: every problem becomes a line in the report. With --json PATH it also writes the
problems as {"fail": [...], "note": [...]}, which atlas/watch.py turns into a failed run (29 Nov 2026).
    python3 osm/health.py --json out/osm-health.json >> out/REPORT.md
"""
import json
import os
import sys
import urllib.request
from pathlib import Path
from datetime import date, datetime, timezone

BASE = "https://data.asktobler.com/osm/"
BUCKET = "atlas-data"
RULE_MIN_DAYS = 200       # shortest safe lifecycle rule for a three-monthly copy (see above)
MANIFEST_WARN_DAYS = 100  # three-monthly runs are at most 92 days apart: older than this means a run was missed
RELEASE_WARN_DAYS = 170   # warn a month before a 200-day rule deletes files a manifest still points to
MARKETS = ("uk", "nl", "au", "us")
FOUND = {"fail": [], "note": []}  # filled as the checks run; written by --json


def get_json(url, headers=None, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "atlas-osm-health", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def lifecycle_lines():
    token, account = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not token or not account:
        return ["- Lifecycle rules: not checked (no Cloudflare credentials in this run)"]
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/r2/buckets/{BUCKET}/lifecycle"
    try:
        d = get_json(url, {"Authorization": f"Bearer {token}"})
    except Exception as e:  # noqa: BLE001
        FOUND["note"].append(f"lifecycle rules could not be read ({type(e).__name__})")
        return [f"- Lifecycle rules: **could not be read** ({type(e).__name__}: {e})"]
    rules = (d.get("result") or {}).get("rules") or []
    out = [f"- Lifecycle rules on {BUCKET}: {len(rules)}"]
    found = False
    for r in rules:
        prefix = (r.get("conditions") or {}).get("prefix", "")
        delete = r.get("deleteObjectsTransition") or {}
        cond = delete.get("condition") or {}
        if cond.get("type") == "Age" and cond.get("maxAge"):
            what = f"delete after {int(cond['maxAge']) // 86400} days"
        elif delete:
            what = f"delete: {json.dumps(cond)}"
        elif r.get("abortMultipartUploadsTransition"):
            what = "abort incomplete multipart uploads"
        else:
            what = "other"
        out.append(f"  - `{r.get('id', '?')}`: prefix `{prefix or '(whole bucket)'}`, {what}, "
                   f"{'enabled' if r.get('enabled') else '**disabled**'}")
        if delete and r.get("enabled"):
            if prefix == "osm/20" and int(cond.get("maxAge") or 0) >= RULE_MIN_DAYS * 86400:
                found = True
            elif prefix == "osm/20":
                found = True
                FOUND["fail"].append(f"lifecycle rule osm-old-releases is under {RULE_MIN_DAYS} days")
                out.append(f"    - **Warning: this rule deletes release files before the next three-monthly run can replace "
                           f"them. It needs to be at least {RULE_MIN_DAYS} days.**")
            elif prefix == "" or "osm/".startswith(prefix) or (prefix.startswith("osm/") and not prefix.startswith("osm/20")):
                FOUND["fail"].append(f"lifecycle rule `{r.get('id', '?')}` can delete manifests or other live files")
                out.append("    - **Warning: this rule can delete manifests or other live files**")
    if not found:
        out.append(f"  - Note: no rule deletes old releases (prefix `osm/20`); nothing is at risk, but old releases pile up")
    return out


def age_days(iso_day, today):
    return (today - date.fromisoformat(iso_day[:10])).days


def manifest_lines(today):
    out = []
    for m in MARKETS:
        try:
            man = get_json(BASE + f"{m}.json")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                FOUND["note"].append(f"{m} manifest could not be read (HTTP {e.code})")
            out.append(f"- {m}: no manifest" if e.code == 404 else f"- {m}: manifest **could not be read** (HTTP {e.code})")
            continue
        except Exception as e:  # noqa: BLE001
            FOUND["note"].append(f"{m} manifest could not be read ({type(e).__name__})")
            out.append(f"- {m}: manifest **could not be read** ({type(e).__name__})")
            continue
        built = man.get("built_at") or man.get("release") or ""
        releases = set()
        for reg in man.get("regions") or man.get("extracts") or []:
            for f in (reg.get("files") or {}).values():
                p = f.get("path", "") if isinstance(f, dict) else ""
                if p[:4].isdigit():
                    releases.add(p.split("/", 1)[0])
        oldest = min(releases) if releases else man.get("release")
        line = f"- {m}: release {man.get('release', '?')}"
        warn = []
        if built:
            a = age_days(built, today)
            line += f", manifest {a} days old"
            if a > MANIFEST_WARN_DAYS:
                warn.append(f"manifest older than {MANIFEST_WARN_DAYS} days: was a three-monthly run missed?")
        if oldest:
            a = age_days(oldest, today)
            line += f", oldest release pointed to {oldest} ({a} days)"
            if a > RELEASE_WARN_DAYS:
                warn.append("files it points to are getting close to the lifecycle rule's age")
        if man.get("carried"):
            line += f", {len(man['carried'])} carried"
        FOUND["fail"] += [f"{m}: {w}" for w in warn]
        out.append(line + "".join(f" **Warning: {w}**" for w in warn))
    return out


def main():
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text("{}")  # written even if the checks below crash
    today = datetime.now(timezone.utc).date()
    lines = ["", "## Hosted OpenStreetMap copy", ""] + lifecycle_lines() + manifest_lines(today)
    print("\n".join(lines))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(FOUND))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        print(f"\n## Hosted OpenStreetMap copy\n\n- Check failed: {type(e).__name__}: {e}")
        if "--json" in sys.argv:
            Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps({"note": [f"health check failed ({type(e).__name__})"]}))
    sys.exit(0)
