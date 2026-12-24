"""A gentle look at services from wherever this runs: is it them, our address, or how we ask?

python -m atlas.sweep_probe runs/sweep-probe.csv out/

Why (24 Dec 2026, docs/spikes/sweep-false-failures-2026-12-24.md): hosts that answer by day fail in the nightly sweep.
The sweep's state says only "TimeoutError". This asks each listed service once, one request at a time per host with a
pause between, and keeps how far each request got: name lookup, connection, TLS, first byte. A refusal that goes away
when the request looks like a browser's is about our User-Agent; a connection that never opens from a runner but opens
from elsewhere is about the runner's address.

Input: a CSV with at least `host` and `url` (other columns are carried through). Each URL is asked with the sweep's own
headers; one that doesn't answer is asked once more, a few seconds later, as a browser would. At most two requests a
service, never two at once to one host. Standard library and curl only.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# The sweep's own headers, written out so this runs with no packages installed (atlas/net.py needs aiohttp);
# tests/test_sweep_probe.py fails if they drift.
USER_AGENT = ("AI-Living-World-Atlas/0.1 (+https://github.com/pushpingeo/ai-living-world-atlas; "
              "open index of public map services)")
VIEWER_ORIGIN = "https://pushpingeo.github.io"

BROWSER_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
WORKERS, PAUSE, TIMEOUT = 12, 1.5, 30
FMT = ("%{http_code}\t%{time_namelookup}\t%{time_connect}\t%{time_appconnect}\t%{time_starttransfer}\t%{time_total}"
       "\t%{size_download}\t%{remote_ip}")


def ask(url: str, browser: bool) -> dict:
    """One GET. Returns the status, curl's exit code, how far it got (seconds) and the start of the body."""
    body = Path(f"/tmp/sweep-probe-body-{abs(hash((url, browser, time.time())))}")
    cmd = ["curl", "-sS", "-L", "--compressed", "-m", str(TIMEOUT), "-o", str(body), "-w", FMT,
           "-A", BROWSER_UA if browser else USER_AGENT]
    if not browser:
        cmd += ["-H", f"Origin: {VIEWER_ORIGIN}"]
    try:
        p = subprocess.run(cmd + [url.replace(" ", "%20")], capture_output=True, text=True, timeout=TIMEOUT + 15)
        f = (p.stdout.strip().split("\t") + [""] * 8)[:8]
        err, rc = p.stderr.strip()[:120], p.returncode
    except subprocess.TimeoutExpired:
        f, err, rc = ["000"] + [""] * 7, "curl did not return", -1
    try:
        start = body.read_bytes()[:300].decode("utf-8", "replace")
    except OSError:
        start = ""
    body.unlink(missing_ok=True)
    return {"code": f[0], "rc": rc, "dns_s": f[1], "connect_s": f[2], "tls_s": f[3], "first_byte_s": f[4],
            "total_s": f[5], "bytes": f[6], "ip": f[7], "error": err, "start": " ".join(start.split())[:100]}


def answered(r: dict, protocol: str = "") -> bool:
    """Did the service itself answer: a 200 whose body is the kind of document the sweep reads there."""
    if r["code"] != "200":
        return False
    s = r["start"].lstrip().lower()
    if protocol.startswith("arcgis"):
        return s.startswith("{") and '"error"' not in s[:80]
    if protocol in ("wms", "wfs", "wmts", "wcs"):
        return s.startswith("<") and "exception" not in s[:200] and "<html" not in s[:200]
    return True


def one_host(rows: list[dict]) -> list[dict]:
    out = []
    for i, row in enumerate(rows):
        if i:
            time.sleep(PAUSE)
        a = ask(row["url"], browser=False)
        rec = {**row, "at": time.strftime("%H:%M:%S", time.gmtime()), **{f"atlas_{k}": v for k, v in a.items()},
               "atlas_answered": answered(a, row.get("protocol", ""))}
        if not rec["atlas_answered"]:
            time.sleep(PAUSE * 2)
            b = ask(row["url"], browser=True)
            rec.update({f"browser_{k}": v for k, v in b.items()})
            rec["browser_answered"] = answered(b, row.get("protocol", ""))
        out.append(rec)
    return out


def main(argv=None) -> int:
    src, out = (argv or sys.argv[1:])[:2]
    Path(out).mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(src, newline="")))
    by_host: dict[str, list[dict]] = {}
    for r in rows:
        by_host.setdefault(r["host"], []).append(r)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with ThreadPoolExecutor(WORKERS) as ex:
        done = [r for rs in ex.map(one_host, by_host.values()) for r in rs]
    cols = list(dict.fromkeys(k for r in done for k in r))
    with open(Path(out) / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(done)
    n = len(done)
    a = sum(r["atlas_answered"] for r in done)
    b = sum(bool(r.get("browser_answered")) for r in done)
    summary = {"started": started, "finished": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "services": n, "hosts": len(by_host), "answered_as_atlas": a, "answered_only_as_browser": b}
    (Path(out) / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
