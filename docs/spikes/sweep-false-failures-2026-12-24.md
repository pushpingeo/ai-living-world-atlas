# Why the sweep's margin is shrinking (24 Dec 2026)

Measured about 22:05 UTC from a chat's workspace, on the state left by the 03:27 sweep. Nothing changed yet.

- **What was asked:** up to 3 failing services on each of 334 hosts (715 services), hosts wholly down and layers marked missing left out. One plain request each, 30 s timeout.
- **What answered:** scaled up by each host's failing endpoints, about 7,900 of 11,843 are on services that answer now. This is an estimate: 3 services speak for a whole host, and a service answering doesn't prove each layer does.
  Some connection resets may be this workspace's proxy, which would make the true figure higher.
- **Biggest:** inspire.govconnect.de (3,001 endpoints), geospatial.alberta.ca, apps.fs.usda.gov, mgelmaps.env.duke.edu, services1.arcgis.com, cgsarcimage.mines.edu and gis.ecan.govt.nz all answered 3 of 3, in under 2 s.
  Not answering: geodienste.hamburg.de (reset), geodienste.ch (403), maps.planogis.org (503).
- **One cause in the code:** `HOST_GIVE_UP = 10` in `atlas/sweep.py`. After ten network failures in a row, every other service on that host is recorded `fail`, "host unreachable (stopped after repeated network failures)", without being
  asked. That is about 6,450 endpoints, half of all failures. The second look retries at most 40 services a host.
- **Not explained:** the second look answered only 103 of 2,110 that night, so those hosts were still refusing us hours later. They may be blocking the runner or our request rate. Timeouts on first failure (144 of 217 answered now) point the same way.
- **Timing:** 10,522 of about 12,800 failures are first failures, and the falls came on 22-24 Dec, when 45,000 services were checked a night, against 4,000 to 7,000 on 20-21 Dec.
- **Why it matters beyond the alert:** a false failure counts towards retirement (3 failures over 14 days, 30 if the host is down). Whether any of the 6,895 retired endpoints were retired this way hasn't been checked.
