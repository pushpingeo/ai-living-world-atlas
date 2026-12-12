# AI Living World Atlas: handover (9 Dec 2026, evening)

Start here in a new atlas chat. Read this file, then `docs/OPERATIONS.md` before running or changing anything, and
`docs/mcp-tools.md` if the work touches what Tobler reads. History and reasons: `docs/decisions.md`.

## How we work

- **One queue.** "The queue" below is the only work list. Each component section has facts and watch-outs, not to-dos.
  New work goes into the queue in its place, not into a section.
- **Dated checks** ("Due" below) are things to look at on a given day. When a check can be made automatic, it moves to
  queue item 1 and comes off the list.
- **Rob's calls** are kept in one list below, so he can answer them in one sitting. Don't scatter them through sections.
- **Reference lives in `docs/OPERATIONS.md`** (workflows, workspace notes, tests, watch-outs, components). This file is
  for what changes: state, due checks, the queue, Rob's calls.
- **End of a session:** update "Current state", "Due" and the queue here; add a dated entry to decisions.md for anything
  decided; put run-by-run detail in decisions.md, not here. Keep this file under about 20 KB. **Write it to both places:**
  `docs/HANDOVER.md` in the repo and `HANDOVER.md` in the claude.ai project (on 1 Dec only the project copy was updated).
- **The atlas has its own chat**; Tobler has another. Neither edits the other's repo. Tobler's repo is public, so a plain
  clone works for reading. An atlas chat may attach this repo with push access and push to main once the relevant checks
  pass, saying what was tested.
- **`docs/mcp-tools.md` is the contract** with Tobler: tools, fields, concept ids, record ids, and the OSM copy's file
  layout and manifest. Note a change there before making it. Tobler's requests are logged there too. A Tobler change never
  waits on an atlas deploy; an atlas deploy never breaks Tobler without a note there.

## Rules Rob set

- Keep the MCP server key-protected.
- Report API costs as they happen; ask before a tagging run over about $20 and before any `PUBLISH=yes` run.
- Ask before big or hard-to-undo choices; otherwise make a sensible call and say so.
- Test properly, including in the browser, and say plainly what was and wasn't tested.
- Anything public must read as if a person wrote it.
- Keep Rob's involvement minimal. Never force-push, rewrite history or delete branches.

## What it is

An open, AI-first index of the world's public map services at layer level (ArcGIS REST, WMS/WFS/WMTS/WCS, OGC API,
downloads), with metadata, standard tags, an honest quality score and rolling liveness checks. It is Tobler's catalogue,
through a key-protected MCP server, and a product in its own right. It now has three tiers with different upkeep:

1. **Crawled index**: ~267k passing datasets from the waves below. Filtering does the curation.
2. **Curated records**: 277 hand-picked records on each body's own service, in one wave, `spike-curated` (UK packs,
   US/NL/AU pollution, screening zones, values, Tobler's 22 sources, the NL and AU packs). Fixed ids; what Tobler's
   checks point at.
3. **Hosted data**: the OpenStreetMap copy (R2) and downloaded files (GEM, JNCC, NSIP, EA, NPI, 18 Spatial Hub layers, NL's national NNN, BRO soil map and landscape
   policy, SA heritage places, Peatlands of Wales, Welsh battle sites) the atlas serves itself.

## Where things live

| Thing | Where |
|---|---|
| Code | github.com/pushpingeo/ai-living-world-atlas (`main`) |
| Viewer | pushpingeo.github.io/ai-living-world-atlas (Pages; MapLibre + OpenFreeMap positron) |
| MCP server | https://atlas-mcp.robdunfey.workers.dev/mcp (Worker `atlas-mcp` + D1 `atlas`). Keep the name: Tobler's service binding points at it |
| Crawl results | orphan branches `results/spike-<wave>` (big parquet split into `-000`, `-001`) |
| Tags | `results/tags-<wave>`; sweep re-tags in `results/tags-sweep` |
| Liveness | `results/liveness`: state.parquet, REPORT.md, history.csv |
| Backups | releases `tags-backup` and `liveness-backup` (newest 30); R2 `atlas-backup/` (private, all kept) |
| Hosted data | R2 `atlas-data`, public read at `https://data.asktobler.com/` (CORS for range reads); `osm/` holds the OSM copy |
| OSM reports | `results/osm`: last report, manifest, record and kept plan per market; `RUNS.txt` |
| Tests | `tests/` (`python -m pytest tests`) |
| Decisions | `docs/decisions.md` (newest at the bottom) |
| How it runs, watch-outs, components | `docs/OPERATIONS.md` |
| Designs | `docs/publisher-registry-design.md`, `docs/trusted-services-design.md`, `docs/viewer-data-size.md`, `docs/stac-and-registries-scope.md`, `docs/us-licences.md`, `docs/sssi-irz-codes.md` |

Secrets (Rob set them; never print or handle the values): `ANTHROPIC_API_KEY`, `HEALTHCHECKS_PING_URL`, `SCOT_DATA_HUB`, `ATLAS_MCP_KEY`, `CLOUDFLARE_API_TOKEN`
(**must have D1 Edit**, Workers, R2 on both buckets; `osm/r2-s3-env.sh` derives S3 credentials from it), `CLOUDFLARE_ACCOUNT_ID`.

Cloudflare is on Workers Paid ($5/month). D1 is ~660 MB, over the free plan's 500 MB: switching Paid off needs a trim first.

## Current state (12 Dec)

- **12 Dec: `licence` / `licence_note` split pushed** (Tobler's request; mcp-tools.md 12 Dec, decisions.md 12 Dec). `licence` is the
  publisher's statement or `"unknown"`; the curation is in `licence_note` (returned by `get_dataset` and `fetch_features`, not
  `find_datasets`). 164 override rules split; US federal inference now `licence: unknown` plus a note. Worker deployed;
  the data side is live at the next publish and D1 reload. **Parked (Rob, 12 Dec):** a `use_tier` field (`stated-open`,
  `inferred-open`, `restricted`, `unknown`) so Tobler can offer strict and broad modes; derived automatically, hand-set
  only for decided exceptions; build it only when Tobler wants the modes. Open: the Commonwealth Heritage List's CC BY 3.0
  against the service's "All rights reserved" is Rob's call to confirm.

## Earlier state (9 Dec, evening)

- **9 Dec, evening: Tobler's Green Belt and conservation areas message answered** (`docs/green-belt-reply-2026-12-09.md`;
  decisions.md 9 Dec). England's Green Belt read live from MHCLG's WFS (`3564abcf6e20b945`, curated run 7);
  HE's conservation areas curated (`80e7b5e449003b93`, 36 councils marked "no data"); Planning Data's areas hosted for
  20 of those 36 (`3eaf87babe29452a`, monthly); 13 layers of the old surface water map out of concept
  search. Wales and NI: no Green Belt layer to bind (reply says why). Late: Scotland's 12 missing councils checked, now
  `council_status` on `f7e8eea9a381b07e`: 11 none, South Ayrshire has one but non-commercial only. Tobler's wide-concept examples go into queue
  item 3. Checked live on the MCP (15:20, 15:41). Ranking gaps seen: the current surface water map 26th for
  `flood-risk` near Hull; HE's conservation areas not in the top 20 for `heritage-site` in Leeds (queue item 3).

- **9 Dec, midday: Tobler's UK gaps message answered** (`docs/uk-gaps-reply-2026-12-09.md`; decisions.md 9 Dec).
  Live: the four EMODnet records answer again (a Worker fault since 29 Nov: the WFS type name), and Wales has a peat
  record, `02cc6d750c3c890b` (hosted, `explode` in files.py). **Rob's three yeses (13:13) are built and live:**
  England's surface water flood risk `41de546bf15fc7fa` (curated run 6; read live from the EA's WMS by GetFeatureInfo,
  `featureInfoFeatures` in the Worker, `info.feature_info` on an `api` endpoint; the EA answers 429 after a burst of
  large answers); Welsh battle sites `b3d0003fdf8875a2` (hosted, monthly); and the EA permit copies leave out
  person-only site names (`withhold_personal_names`, `looks_personal` in files.py; 3 and 251 names). EA consented
  discharges can't be hosted (licence). 278 curated, 275 passing (the three EEA). Tagging today: under a cent.

- **9 Dec: the UK OSM copy is live as one Great Britain extract** (release `2026-12-09`, spec v2, Rob's go 08:16). Tobler
  asked why the `uk.json` outline had 212 holes. Geofabrik's outlines don't meet: 412 slivers between England's
  counties (102 km²) and 8 more on the Scottish border, and a feature wholly inside one was in no file. The old
  outline left them out, so in England a 10 km search reached a strip about 45% of the time and went to Overpass. Now `osm/spec.json` builds `great-britain` whole (`whole` list), and `publish.py`'s
  `outline_check` fails a run on any sliver or narrow hole. Published by osm run 14: 2 of 2, 13.4 GB,
  outline one hole (Irish Sea). `runs/osm.env` is back at `PUBLISH=no`. Open: lookup speed against the 5.3 GB
  buildings file hasn't been timed in a browser (asked of the Tobler chat in the reply). NL, AU and US have no slivers. Reply
  for Tobler: `docs/osm-outline-reply-2026-12-09.md`; decisions.md 9 Dec. (Everything below is as of 7 Dec.)
- **7 Dec: four download-only sources hosted and live** (Tobler's request, Rob's yes): NNN `fc9f45c1e7d37e4e`, BRO soil
  map `1974a617115df3b0`, Provinciaal Landschapsbeleid `69aaa1a9a875ff64`, SA heritage places `d2a9190e12581225`.
  Reply: `docs/hosted-copies-reply-2026-12-07.md`. Monthly; a file that fails now skips only itself (files.yml).
- **The OSM one-a-day publishes slipped:** UK went out 9 Dec; NL's Noord-Brabant, AU's three and the US six states
  follow, one a day. Rob's go of 5 Dec still stands.

- **The live MCP is current again.** Rob replaced the Cloudflare token; deploy-mcp green at 15:13 (curated run 5 and the
  193 retirements live). mcp-check green 18:39. NOAA critical habitat answers from its new layer (38 features near
  Seattle).
- **OSM spec v2 publishes:** Rob's go (5 Dec) for AU, UK and NL Noord-Brabant, one a day. **AU published** 19:49,
  release `2026-12-05`: 11 of 14 on v2; ACT, NSW and Victoria carried from 30 Nov (v1) after Geofabrik refused the runner.
  Run file back to `PUBLISH=no`.
- **WA heritage registers open on Rob's decision** (5 Dec 20:27): State Register on its service's CC BY 3.0 AU;
  Aboriginal register with no open licence stated (DataWA: non-commercial). Both records say it was Rob's call.
- **Published: ~265k datasets.** 277 curated, 274 passing (the three EEA). Tagging spend to date **$30.35**.
- **Liveness (5 Dec):** 578k endpoints; resolving 98.0%; 533 retired so far. Dead man's switch pinging (ok).
- **Curated not answering: 16 endpoints on 10 records** (TCEQ host down for everyone; Derby's layer gone 4 Dec; the
  rest fixed in run 5 and now live).
- **EEA still down** (probe round 79: sdi.eea.europa.eu 503, outage notice). Download sizes unknown.
- **OSM copy:** NL `2026-12-03` and AU `2026-12-05` on spec v2 (carried on v1: Noord-Brabant; ACT, NSW, Victoria). UK
  `2026-12-09` on v2 (9 Dec).
- **US (Rob's go, 22:11):** OSM copy for six states (TX, CA, NY, WA, CO, ME), dry build clean (osm run 11: 7/7
  extracts, peak 2.35 GB, 19.7 GB a release); publish after AU's rerun; a US federal pack and six state packs queued (item 5b).
- **AU and NL check sources** handed to the Tobler chat (`docs/au-nl-check-sources-2026-12-05.md`): Tobler had no AU
  or NL sources in `checks.json` and no `"au"` in its OSM markets. Joint design chat on per-country defaults to come.
- **Scoped, not built:** Australian flood (`docs/au-flood-scope-2026-12-05.md`), UK planning applications
  (`docs/uk-planning-applications-plan-2026-12-05.md`).

## Due

| When | Check |
|---|---|
| Next chat | UK OSM published 9 Dec (one Great Britain extract, spec v2). Next: NL again (Noord-Brabant), then AU again (ACT, NSW, Victoria), then US six states (dry build 5 Dec clean; then `"us"` in Tobler's `osmSnapshotMarkets` via the Tobler chat). One a day, Rob's go 5 Dec; reset the run file after each |
| Daily | REPORT.md top on results/liveness: curated not answering (16 on 5 Dec). Anything new needs a look the same day |
| 12 Dec | TCEQ: `gisweb.tceq.texas.gov` still timing out (since 2 Dec, six capture-zone records). The old viewer item `159a573b…` no longer exists. TCEQ's open data hub is `gis-tceq.opendata.arcgis.com`; no replacement layer found yet. Look there or email SWPDATA@tceq.texas.gov |
| 12 Dec | Derby (`5ef41092de2010de`): **back**, the WFS answers again (checked 12 Dec); keep the record. Cook County's host isn't in the down list; not checked further |
| 12 Dec | New today in the liveness report: resolving rate 95.4% (floor 97%; EEA discomap hosts and others down, 807 retired); curated: DAERA NI hosted layers timing out (since 12 Dec), BGS Detailed Geology HTTP 500 (12 Dec), UNH GEBCO timing out (11 Dec), LandMark `landmarkmap.org/data` 404 since 19 Nov (never auto-retired: repoint or drop). Recheck the first three tomorrow |
| 12 Dec | EEA Natura 2000 end 2024: product page and catalogue found; every EEA host (sdi, discomap) returns 503. 2024 files at `sdi.eea.europa.eu/webdav/datastore/public/eea_v_3035_100_k_natura2000_p_2024_v01_r00` (2022's GPKG was 1.2 GB). Licence for 2024 unconfirmed (2019 says CC BY 4.0). No third-party mirror found. Stopgap: the EMODnet copy (edition unchecked) |
| ~10 Dec | gis12.cookcountyil.gov (130 endpoints) retires if it stays down |
| 9-13 Dec | Retirements: 1,000-2,100 a night were projected; 3-5 Dec ran far lower. Look at the first big night |
| Each probe round | EEA (rerun spike-curated when it answers; Rob's call 2 needs sizes) and NGA (World Port Index terms) |
| 4 Dec+ | Nottingham's planning layers moved (82 is now 91): the sweep should mark them missing; recrawl or repoint |
| Each monthly files run (3rd) | `eng-conservation-areas-gaps`: if HE's layer has filled a council's gap (its "No data available" placeholder gone), take that council out of the spec's `exclude` and `lookup` |
| Late Oct 2027 | MHCLG's Green Belt layer for 2026-27: repoint `uk-mhclg-green-belt-england` (type name, data_date, figures), pin its id in `vocab/record_ids.yaml` first |
| 3 Jan | Monthly files refresh: 27 files converted (Welsh battle sites added 9 Dec; check the EA copies' "names withheld" counts are near 3 and 251) (or the skipped ones named in the run's last step), counts near today's, no new personal fields in the "source fields" lines |
| 1-4 Feb 2027 | Quarterly OSM builds (uk, nl, au) |

## The queue

In order. Pick from the top unless Rob says otherwise. Since 30 Nov Tobler's requests (CAP, LLA, MMO) have overtaken
item 3 (ranking), Rob's pick for the next build; say so when that happens again.

1. **Checks that fail a run.** `mcp-check` now fails (exit 1, after every line has printed) if any `need()` line fails:
   the four curated EMODnet WFS records and the surface water record (12 Dec; the first run caught my own wrong box for
   UK telecom cables, which is the UK OGA layer, so North Sea only). Left: record a snippet of the response body on a
   host-down in the sweep, so REPORT.md can tell "refusing us" from "down for everyone" (the EEA's notice page);
   `osm.yml`'s two `|| true` (record.py line 261, saving the kept plan line 268) at the next osm change, and make the
   publish report say if either failed; probe.yml writes the previous URL's body under a failed fetch. The EA answers
   429 after bursts: if the surface water line flakes, add one retry. mcp-check now takes about 20 minutes (it was 4-9 on 5 Dec; not yet looked into why).
   Then **a week or two unattended**, watching; that blocks new waves, not the items below.
2. **Rob's yeses of 2 Dec night (data for Tobler's CAP skill)**, in this order; reply `docs/cap-data-reply-2026-12-02.md`:
   - (i) OSM kinds spec v2: NL published 3 Dec; AU 5 Dec; UK 9 Dec. **Left:** NL again for Noord-Brabant, then AU again
     for ACT, NSW and Victoria, one a day (Rob's go 5 Dec); note each in mcp-tools.md.
   - (ii) ~~Four small files~~ **done 7 Dec** (`docs/hosted-copies-reply-2026-12-07.md`).
   - (iii) Mobile coverage, world, 2024, 2G/3G/4G `combined` (Zenodo 21594337, 4.27 GB): copy the
     `combined/{2G,3G,4G}/{ISO3}_*_2024_v1.tif` members out of the zips by range (stored uncompressed; `atlas/peek.py` has
     the reader) to `atlas-data/coverage/2024/`; one values record, `sample.method: cog`. Ask the authors for the GSMA
     attribution wording. Notes: uncertainty bands are the mean shifted by a constant per technology; UK has no 4G label.
   - (iv) Travel time (figshare 7638134): ports 1-5 and cities 11-12 to COGs (set nodata 65535), seven values records.
     Layer 10 has a nodata cell on land at Linlithgow: leave it out.
   - (v) OurAirports, scheduled only (4,337 rows). Then the World Port Index (3,809) once NGA's terms are read.
3. **Ranking** (Rob's pick, 30 Nov). Also Tobler's concept examples of 9 Dec (`docs/green-belt-reply-2026-12-09.md` §3):
   a designation / inventory / scheme / grid tag for `protected-area` and `heritage-site`, superseded editions
   (Built Up Areas, LSOAs under `settlement`), one dataset under two publishers (Chalk Rivers). Built offline: `atlas/trust.py`, `vocab/best_in_class.yaml`, tests. Left: licence
   classes (`docs/trusted-services-design.md` (d)); wire trust and licence class into combine.py and api_data (new D1
   columns: full reload); the Worker's ranking (curated first for their concepts, then best in class, then the trusted
   boost), `trusted_only`, `exclude_licence_class`; **lookup by service address** (Tobler, 26 Nov: `find_datasets({url})`
   or `get_dataset` by address, with or without the layer number; an address table in D1); one contract note and one
   full reload. GIBS descriptions via CMR first. Test cases: Natura 2000 NL 18th near Nijkerk, NFHL not in Houston's
   top 20, the OSM copy 9th for roads, MMO cases 5th-6th at the Tyne mouth. Then retire publisher issues #2-#13.
4. **The gate's gaps, to curate** (`docs/gate-gaps-reply-2026-11-29.md`): landscape character (3 nations), Local Nature
   Reserves (3), conservation areas Wales (England done 9 Dec), national trails (Peatlands of Wales done 9 Dec). A 15th seed
   file in `runs/spike-curated.env`, bump `RUN`, tag run.
5. **Australian flood pack** (Rob's yes 5 Dec; `docs/au-flood-scope-2026-12-05.md`): Worker change first (WFS
   `info.cql`: box inside the CQL filter, for Victoria's GeoServer), then `au-flood.yaml` (NSW, QLD, VIC x2, TAS
   values, ACT), curated run, tag, publish, fetch_features in each capital. **Curated tier upkeep:** the three EEA
   records once the EEA answers; repoint CDDA to the current release (v23 Aug 2025, or July 2026 if out), probed first.
   AU gaps left after flood: NT/ACT heritage, QLD/SA bushfire, national TECs.
5b. **US packs** (Rob's go 5 Dec 22:11): a federal pack, about 15 records: PAD-US, NWI wetlands, USFWS critical habitat
   (onshore), National Register of Historic Places, Census AIANNH tribal areas, NPS boundaries, USFS wildfire hazard
   potential, NLCD land cover, 3DEP elevation, power lines (HIFLD archive on Source Cooperative, CC BY 4.0, or OSM). Then
   state packs for TX, CA, NY, WA, CO, ME (heritage, groundwater, permits, state protected areas). Then a US version of
   `docs/au-nl-check-sources-2026-12-05.md` for Tobler, including FEMA NFHL `043582eb571bb87f` for `water.flood-zones`
   (curated already, not wired) and `"us"` in Tobler's `osmSnapshotMarkets` once published.
6. **UK planning applications** (`docs/uk-planning-applications-plan-2026-12-05.md`; waits on Rob's calls 3-5):
   step 1 is atlas work (REPD hosted quarterly, council layers curated as `uk-planning-apps`, an LPA coverage file);
   step 3 a `find_applications` tool. Also low priority: NRW marine licences (find the real type name), Kingfisher
   (ask Seafish), the MMO's `VARIATION_REQUESTED` polyline (token).
7. **Detail files to R2**: ends the Worker's reliance on the viewer's layout on Pages and Pages' 1 GB cap (site ~203 MB).
   Contract change. Fits Tobler's own move off Pages.
8. **STAC and registries** (`docs/stac-and-registries-scope.md`): CORS probe on ~20 AWS buckets, then a STAC wave at
   collection level, the AWS registry core set, Source Cooperative, a static STAC catalogue of our hosted data.
9. **OSM copy:** US is six states (Rob, 5 Dec); more states by adding roots in `osm/spec.json`. In osm.yml, swap the in-job 15/30-minute waits for a retry job on a fresh
   runner (refusals are per runner).
10. **Later, roughly in order:** spike-global rerun (picks up LandMark's repoint); US data.gov and Hub joins (real
   licences and descriptions); pollution follow-ups (EU industrial emissions register, BRO soil decisions); other US
   states' wellhead layers; Africa (judge the authority rule, domain discovery for Nigeria and Tanzania); `data_date`
   for crawled ArcGIS layers from `editingInfo`; footprints for offshore ranking; WMTS/WCS data checks; trim credit
   strings used as publisher names; new concepts (landscape-character-area, habitat-network, great-crested-newt-risk-
   zones, wildfire/earthquake/volcano); values follow-ups (World Bank shipping density COG, Rob's yes 29 Nov; LINZ 1 m,
   German states, Flanders); UK pack records in mcp-check; Safari and Firefox viewer check.

**Waiting on Rob via the Tobler chat** (in Tobler's `claude/cloudflare-costs-2026-12-04.md`, not yet in
`docs/atlas-requests.md`): a contact address in the atlas Worker's User-Agent; caching `fetch_features` answers in the
Worker; why EMODnet gets 36 calls a screen. Also the two LLA `mcp-ask` lines (`claude/eskdalemuir-lla-handback-2026-12-02.md`).
Take them into the queue when Rob passes them on.

**Housekeeping, any time:** bump Node 20 actions (checkout@v4 and friends; the runners warn on every job). GEM
bioenergy has 9 "NaT" dates; they go at its next manual refresh. deploy-mcp's `cancel-in-progress` can cancel a
deploy that has already finished (7 Dec 13:51; decisions.md): check its steps before rerunning.

## Rob's calls (open)

1. **Host the EEA's Natura 2000 and CDDA downloads** (CC BY 4.0) as the European default. Sizes first; waits on the EEA
   (still 503 on 5 Dec).
2. **UK planning applications, step 1:** host REPD, curate the council layers, publish an LPA coverage file?
3. **UK planning applications, step 2:** send licence emails to PlanIt, the GLA (London Datahub) and the Improvement
   Service (Scotland's premium fields; was call 3)? Drafts on request.
4. **MHCLG consultation** on a mandatory planning application data standard closes 30 Dec 2026: respond, asking for
   site boundaries in the open subset?
5. **Split `docs/mcp-tools.md`** into the current contract (~100 lines) and a change log. Needs the Tobler chat to
   agree (5 Dec plan review).
6. **South Ayrshire's green belt**: ask the council to release it under OGL (it's non-commercial only, so the atlas
   doesn't serve it)? Draft on request.

## Ideas (not in the queue yet)

- **Per-country topic sources (Rob, 29 Nov; again 5 Dec).** First hand-written set: `docs/au-nl-check-sources-2026-12-05.md`. Every country gets a default set of atlas services for each of Tobler's
  topics and checks, proposed by the model and checked by rules; users swap services in and out. Needs a joint design
  with the Tobler chat; depends on ranking (item 3). Thinking so far in decisions.md, 29 Nov.
