"""A second look at a host from a network that isn't the sweep's.

The sweep runs on GitHub's runners, and some hosts drop or refuse those addresses while serving everyone else (24 Dec
2026, docs/spikes/sweep-false-failures-2026-12-24.md). Silence heard from a runner three times is still one kind of
vantage point. So before an endpoint retires on silence, its host is asked once from the atlas Worker on Cloudflare,
which is also where Tobler's own requests come from: "can Tobler reach it" is the question that matters.

`look(hosts, state)` returns {host_key: True if the Worker got an answer that wasn't an error (a status under 400), False
if it got an error, a refusal or nothing}. So a host that refuses the runner and refuses Cloudflare too can retire. A host
it couldn't ask about (no key, the Worker down, an error) is left out, and the sweep leaves that host's retirements
waiting. Needs ATLAS_MCP_URL and ATLAS_MCP_KEY in the environment; without them it returns {} and says so.
"""
from __future__ import annotations

import json
import os
import urllib.request

from .sweep import FAILING, host_key

MAX_HOSTS = 200          # a night's worth; more than this waits for tomorrow
PER_CALL = 20            # services per request to the Worker


def targets(hosts: list[str], state) -> dict[str, tuple[str, str]]:
    """One failing service per host, as (address, protocol): the same one each night while it stands (sorted)."""
    want = set(hosts)
    out: dict[str, tuple[str, str]] = {}
    live = state[~state["retired"].astype(bool) & state["status"].isin(FAILING)]
    for svc, proto in sorted(set(zip(live["service_url"], live["protocol"]))):
        h = host_key(svc)
        if h in want and h not in out:
            out[h] = (svc, proto)
    return out


def look(hosts: list[str], state, url: str | None = None, key: str | None = None, post=None) -> dict[str, bool]:
    url = url or os.environ.get("ATLAS_MCP_URL", "")
    key = key or os.environ.get("ATLAS_MCP_KEY", "")
    if not post and not (url and key):
        print("second look from another network: no ATLAS_MCP_URL / ATLAS_MCP_KEY, so not asked", flush=True)
        return {}
    by_host = targets(hosts[:MAX_HOSTS], state)
    svcs = [{"url": u, "protocol": p} for u, p in sorted(by_host.values())]
    seen: dict[str, bool] = {}
    for i in range(0, len(svcs), PER_CALL):
        batch = svcs[i:i + PER_CALL]
        try:
            got = (post or _post)(url, key, batch)
        except Exception as e:  # noqa: BLE001  leave these hosts unknown: their retirements wait
            print(f"second look: the Worker didn't answer for {len(batch)} services ({type(e).__name__}: {e})", flush=True)
            continue
        asked = {b["url"] for b in batch}
        for r in got.get("results", []):
            if r.get("url") in asked and isinstance(r.get("answers"), bool):  # absent: the Worker doesn't know the address
                seen[host_key(r["url"])] = r["answers"]
    return seen


def _post(url: str, key: str, services: list[dict]) -> dict:
    req = urllib.request.Request(url.rstrip("/").removesuffix("/mcp") + "/reach", method="POST",
                                 data=json.dumps({"services": services}).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "ai-living-world-atlas sweep"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())
