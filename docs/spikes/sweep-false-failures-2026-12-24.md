# Why the sweep's margin is shrinking (24 Dec 2026)

Two passes on the state left by the 03:27 sweep of 24 Dec: a first look about 22:05 UTC, then a longer one the same
night with the 27 nightly backups (28 Nov to 24 Dec). Nothing in the sweep has been changed. The design that follows from
this is `claude/sweep-not-checked-design-2026-12-24.md` in the claude.ai project.

## What was found

1. **A third of today's failures were never asked.** 11,081 of the 35,808 failing endpoints read "host unreachable
   (stopped after repeated network failures)": `HOST_GIVE_UP = 10` in `atlas/sweep.py` records every remaining service
   on a host as failed after ten network failures in a row. Another 15,247 rest on no answer at all (timeout, connection,
   name lookup), 8,283 on an error the service sent back, 1,197 on a layer gone from a service that answers.

2. **Some nights a set of healthy hosts doesn't answer that night's runner at all.** 22 Dec is the clear case:
   inspire.govconnect.de (0 of 1,632 services), geospatial.alberta.ca, apps.fs.usda.gov, gis.ecan.govt.nz,
   owsproxy.lgl-bw.de, map.bgs.ac.uk and others, all at 100% the night before and the night after. Each timed out on its
   first ten services and was given up on. They were spread through the queue (rebuilt from the 21 Dec state), 40,000
   other services answered around them, and the second look four hours later got 45 of 2,245. So it wasn't a network
   blip of ours, the hour, or our request rate (the same hosts take the same load on other nights). What's left is that
   night's runner: its address, or its route. Counting hosts with 5+ services that were silent for one night and fine on
   both sides: 29 on 10 Dec, 11 on 11 Dec, 16 on 12 Dec, 13 on 22 Dec (4,327 endpoints), and 0 to 4 on other nights.
   The runner is gone by morning, so this can't be re-run; it is the reading that fits, not a measurement.

3. **81 hosts last answered between 8 and 12 Dec and haven't answered any runner since**, 15,681 endpoints
   (www.ogd.stadt-zuerich.ch, ingtgeo.gov.cv, oceandata.rad.rutgers.edu, ide.cime.es, maps.horizons.govt.nz,
   gis.metrovancouver.org, www.mapping.glasgow.gov.uk and more). Asked once each tonight from the chat's workspace and
   from the cloud browser, they don't connect there either. Both of those are data-centre addresses, as the runners are.
   **Not known:** whether these hosts are down or have started dropping data-centre addresses. A look from a home or
   office connection would settle it. North Rhine-Westphalia's two hosts (from 24 Dec) are in the same position.

4. **Refusals that look like rate limits are a smaller part:** 1,232 endpoints on HTTP 403, 869 on Aargau's 473
   ("Kein Zugriff"), 1,189 on 503, and one ArcGIS Online organisation that answered 26 services and then stopped. The
   sweep asks each host two requests at a time with no pause.

5. **No sign of our own network or the hour.** Service failures by position in the queue are flat after the first
   2,500 (which are the known-failing services, asked first).

## The retired endpoints (6,895)

- From the backups, by what their counted checks rested on: 2,027 a layer gone from a service that answered every time;
  3,777 the service answered with an error at least once (860 of those are also layers gone, on inspire.govconnect.de);
  552 no answer on every check; 539 had at least one check that was never asked, and 32 of those had fewer than three
  real asks (26 on gisweb.cityoflivermore.net, 3 dados.gov.pt, 2 gis.dublin.ca.gov, 1 gh.space.gov.rw).
- Asked tonight from the chat, 362 services on 229 hosts (up to two a host, layers-gone left out): 21 answer, 213 send a
  200 with an error inside (mostly "Token Required" and "Service not found"), 66 another HTTP error, 62 don't connect.
  The 21 are on 15 hosts. The large one is inspire.govconnect.de: 355 WFS endpoints retired on HTTP 500 between 9 and 16
  Dec, and 14 of 14 of those services sampled answer now. gis12.cookcountyil.gov (130) is back too.
- So the retirements to date mostly stand. The risk is ahead: under today's rules 9,736 endpoints come due to retire
  between 25 and 31 Dec and 8,573 in the first week of January, and 5,977 and 5,778 of those rest on no answer or on
  not being asked.

## How this was measured

- `Per-night checks`: each backup's endpoints whose `last_checked` is that night. The present rules replayed over them
  reproduce `history.csv` exactly (rate and retirements, all 26 nights), which is the check on the replay.
- The chat's workspace reaches hosts through a proxy that resets a connection it can't make, so "doesn't connect" from
  here doesn't prove a host is down.

## The same look from a GitHub runner (24 Dec, 23:32 to 23:55 UTC)

`sweep-probe`, run 2 (`results/sweep-probe`, `run-2-evening/`): 825 services on 517 hosts, one request at a time per
host, as the sweep asks and then, where that got no answer, as a browser would.

- **The control group answers:** 79 of 80 services that were fine on 24 Dec.
- **180 of the 745 failing services answer the sweep's own request.** They sit on 95 hosts where every sampled service
  answered and 9 where some did: 9,286 of the failing endpoints. These are the false failures: the hosts of 22 Dec
  (inspire.govconnect.de, Alberta, USDA Forest Service, ECan, Duke, Mines) and the ArcGIS Online organisation that
  stopped mid-run.
- **It isn't our User-Agent.** Of 565 services that didn't answer the sweep's request, 2 answered a browser's.
- **332 hosts (25,250 endpoints) answer neither.** For 193 of those services the name resolves and the connection never
  opens; 33 send 403, 13 Cloudflare's 522, 15 a 503, and 206 a 200 with an error inside (mostly gone services). The
  runner and the chat's workspace agree on 727 of the 745. So the long-silent hosts are unreachable from three
  data-centre networks (a fresh runner, the chat, the cloud browser). Down, or refusing data-centre addresses: still
  not known, and the same answer either way for anything that asks from a data centre, Tobler's Worker included. The
  sweep's second look from Cloudflare is what decides each one, when it comes up to retire.
- Run 1 failed before asking anything (the script imported a package the job hadn't installed).
