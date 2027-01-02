# AI Living World Atlas: handover (2 Jan 2027)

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
2. **Curated records**: 295 hand-picked records (292 passing; not the three EEA) on each body's own service, in one wave,
   `spike-curated` (UK packs, US/NL/AU pollution, screening zones, values, Tobler's 26 sources, the NL and AU packs). Fixed ids; what Tobler's
   checks point at.
3. **Hosted data**: the OpenStreetMap copy (R2), NHD's stream lines for six US states (`nhd/` on R2) and downloaded files (GEM, JNCC, NSIP, EA, NPI, 18 Spatial Hub layers, NL's national NNN, BRO soil map and landscape
   policy, SA heritage places, Peatlands of Wales, Welsh battle sites, OurAirports, emergency departments) and world grids (`grids/` on R2) the atlas serves itself.

## Where things live

| Thing | Where |
|---|---|
| Code | github.com/pushpingeo/ai-living-world-atlas (`main`) |
| Viewer | pushpingeo.github.io/ai-living-world-atlas (Pages; MapLibre + OpenFreeMap positron) |
| MCP server | https://atlas-mcp.robdunfey.workers.dev/mcp (Worker `atlas-mcp` + D1 `atlas`). Keep the name: Tobler's service binding points at it |
| Crawl results | orphan branches `results/spike-<wave>` (big parquet split into `-000`, `-001`) |
| Tags | `results/tags-<wave>`; sweep re-tags in `results/tags-sweep` |
| Liveness | `results/liveness`: state.parquet, REPORT.md, history.csv |
| Endpoint register | `results/identity`: identity.parquet, aliases.parquet, seed.parquet (first_seen backfill); R2 `atlas-backup/identity/` |
| Backups | releases `tags-backup` and `liveness-backup` (newest 30); R2 `atlas-backup/` (private, all kept) |
| Hosted data | R2 `atlas-data`, public read at `https://data.asktobler.com/` (CORS for range reads); `osm/` holds the OSM copy |
| OSM reports | `results/osm`: last report, manifest, record and kept plan per market; `RUNS.txt` |
| Tests | `tests/` (`python -m pytest tests`) |
| Decisions | `docs/decisions.md` (newest at the bottom) |
| How it runs, watch-outs, components | `docs/OPERATIONS.md` |
| Designs | `docs/publisher-registry-design.md`, `docs/trusted-services-design.md`, `docs/viewer-data-size.md`, `docs/stac-and-registries-scope.md`, `docs/us-licences.md`, `docs/sssi-irz-codes.md` |

Secrets (Rob set them; never print or handle the values): `ANTHROPIC_API_KEY`, `HEALTHCHECKS_PING_URL`, `SCOT_DATA_HUB`, `ATLAS_MCP_KEY`, `CLOUDFLARE_API_TOKEN`
(**must have D1 Edit**, Workers, R2 on both buckets; `osm/r2-s3-env.sh` derives S3 credentials from it), `CLOUDFLARE_ACCOUNT_ID`.

Cloudflare is on Workers Paid ($5/month). D1 is 821 MB (16 Dec, after phase 1; deploy-mcp prints it), over the free plan's 500 MB: switching Paid off needs a trim first.

## Current state (2 Jan)

- **2 Jan: the atlas becomes a product in its own right, by invitation** (Rob's four answers, 2 Jan; design
  `claude/atlas-open-pilot-design-2027-01-02.md` in the claude.ai project; decisions.md 2 Jan). Aim: one to three research teams
  (Microsoft's GLIMPSE authors first) using it without anyone watching. Still key-protected. Steps: open it safely, describe
  what's inside, maintain itself. **Built today, step A:**
  - *The sweep keeps fields and codes* (`atlas/schema.py`): new or changed ones in one add-only file a run, R2 `atlas-backup/schema/`;
    a fingerprint (`schema_seen`) in the state. Rehearsed on 920 live services. First real night: 3 Jan.
  - *Discovery dry run* (`atlas/discover.py`, workflow `discover`, Saturdays 17:23 UTC from atlas-cron; results/discover). Publishes nothing.
    **First complete run (2 Jan, 53331485513): 457 ArcGIS Online organisations host 193,759 services; the atlas has 15,044 and had
    never seen about 171,000**, 81,700 of them official bodies'. About 21% of a sample would pass the quality bar, so about 35,000 worth adding,
    universities included. NOAA 5 of 5,942, FEMA 13 of 3,795, US Fish & Wildlife 3 of 1,434. (The morning's run said 112,000 and 100,600: too low.
    ArcGIS Online refused 188 organisations and the refusals were read as empty. A run now stops being "complete" at 2% unread.)
  - **First batch, `usgov-2027-01`, is ready and NOT published: waiting for Rob.** 25 federal and state accounts; 34,290 services answered; 14,896
    datasets to add; replay (53332064996): no id, key, endpoint, publisher or title changes. About 8 junk in a fresh 100. To publish:
    `spike-usgov-2027-01` in runs/published.txt, then tag (about $1.50). Report: BATCH.md on results/spike-usgov-2027-01.
  - **Layers about private people** (`about_people` in `atlas/quality.py`): found while checking the batch. Batches now turn them away by field
    names. The published atlas has some too: hiding them needs Rob's yes. The list isn't kept in this repo, because it's public.
  - *Junk:* of 100 that would pass, 41 were junk by Claude's reading; 27 of those 41 were universities' coursework.
  - *40 new US searches* (`dev-us2`, `held-us2`), written before asking. Baseline, held back, top three: 6 of 20 (fit), 9 of 20
    (standing). Gate for inviting a team: 14 of 20.

- **24 Dec, night: the sweep records only what it saw** (Rob's yes 23:05 UTC; decisions.md 24 Dec night; how it works:
  OPERATIONS.md, "The sweep records only what it saw"; findings `docs/spikes/sweep-false-failures-2026-12-24.md`). A service
  the sweep didn't ask keeps its last result; a first silence is held and asked again the next night; a dead host retires
  whole after 3 nights over 30 days; the sweep slows down on a host that refuses it; nothing retires on silence or a
  refusal until the Worker's `POST /reach` has failed to get an answer too. Replay on the 27 saved nights: 98.8% on
  24 Dec instead of 97.25%, no alert, 301 fewer retirements. New state columns `last_tried`, `tried_note`,
  `silent_since`, `host_silent_since`, `host_silent_nights`; new history.csv columns `services_not_asked`,
  `endpoints_not_asked`, `to_confirm`, `retire_waiting`. No field Tobler reads changes (note in mcp-tools.md).
  **Expect:** the rate climbs over three nights (25-27 Dec) as the old never-asked failures are asked; host memory starts
  from the first night, so no host retires whole before late January. `sweep-probe` (a look from a runner) is new too.
- **24 Dec, evening: NHD's stream lines hosted for six states** (`b247595879fcf1cc`, curated run 13: 295 present, 292 passing; decisions.md 24 Dec evening; contract note in mcp-tools.md; when to read it,
  `docs/rivers-reply-2026-12-23.md`). Release `nhd/2026-12-24/` on R2, 5.47 GB, 8.2 million lines, NAD 83 as stored, FlatGeobuf only. `nhd/build.py`, `nhd/publish.py`, `runs/nhd.env`, workflow `nhd`, report on `results/nhd`. To add a
  state: a new `RELEASE` naming **all** the states wanted (nothing is carried over yet). **`fetch_features` with `text`** now searches the whole area on WFS and OGC API layers. The 24 Dec checks all passed.
- **23 Dec, evening: river layers for each market live** (queue 2 vii done; decisions.md 23 Dec evening; reply `docs/rivers-reply-2026-12-23.md`;
  probe notes `docs/spikes/rivers-probe-2026-12-23.md`). Five curated (`vocab/seeds/rivers.yaml`, curated run 12: 294 present, 291 passing) and OS Open Rivers hosted (19 MB,
  monthly). Wrong countries put right on eleven servers, 181 datasets, WWF Kenya's first (`vocab/country_corrections.yaml`, applied at publish).
- **23 Dec, afternoon: standing finished: the rest of step 6, and step 7** (decisions.md 23 Dec, last two entries; contract notes in
  mcp-tools.md). `trusted_only` and `exclude_licence_class` on find_datasets; `standing` on get_dataset and lookup_layer; a new
  `trust` value, `listed` (1,213 datasets on a listed body's own server; ranks as `none` did). The Worker's vocabulary is now made by
  `python -m atlas.worker_vocab`, and a test fails if it drifts. Default order unchanged after each change (482 calls).
  `open_licence` now true on 6,729 more datasets. Issues #2-#13 closed; `publishers.yml` and its Monday slot are gone; publishers.yaml is hand
  overrides only. Next was Tobler's river layers: done the same evening.
- **23 Dec, 09:10: standing steps 5 and 6 live** (decisions.md 23 Dec, two entries). `rank: "standing"` on find_datasets, opt-in; the
  default order is unchanged. Live scores: national and state subjects, held back, MRR 0.344 to 0.687; council subjects 0.686 to 0.691.
  Both held-back sets are used: a further ranking change needs new searches. The nightly load now carries the standing
  fields and stops if they're blank. Tobler can try it on Rob's word (contract note in mcp-tools.md).
- **23 Dec, morning: Australia's OSM copy on spec v3** (release `2026-12-23`, 14 of 14: helipads, heliports, ambulance stations). UK, NL
  and US take it at their February builds. The 23 Dec sweep passed and `recent` holds.
- **23 Dec, early: data for Tobler's CAP skill is in** (decisions.md 23 Dec; reply `docs/cap-data-reply-2026-12-22.md`; contract
  note in mcp-tools.md). Queue 2 (iii), (iv) and most of (v), plus most of Tobler's 12 Dec ask. World grids on R2 at
  `grids/` (add-only; `atlas/grids.py`, workflow `grids`): mobile coverage 2024 (0.26 GB) and travel time 2015 (1.45 GB).
  Hosted: OurAirports (two files), emergency departments for Scotland, Wales and the Netherlands. Curated run 11: 289
  present, 286 passing. files.py reads CSVs and places addresses, and stops if any row can't be placed. Rob's calls 16
  and 17 came out of it.
- **22 Dec, night: standing step 4 merged** on Rob's go (decisions.md 22 Dec, two late entries). The ranking set is
  corrected (call 11 closed; the "before" for step 5 is development MRR 0.416, held back 0.343). combine.py adds trust,
  authority, edition, licence class and health as new fields, in datasets.parquet and as `standing` in the detail files;
  the sweep keeps 30 days of checks (`recent`). Proved on the full index: nothing Tobler reads changes. Not in D1 or the
  tools until step 6.
- **22 Dec, late evening: standing step 3 built, not live** (decisions.md 22 Dec late evening). Authority levels for every
  dataset (`atlas/authority.py`), 101 national bodies in the four markets with evidence links, wrong
  publisher names put right by server (66 corrections, 5,973 datasets), and the model pass ($0.27). Unknown is down to 2,603
  of 265,083. Rob took every edge-case recommendation at 21:39 and they're applied. Nothing published changes until the
  ranking ships behind its opt-in. Tobler v4 is released.
- **22 Dec, evening: Hub landing pages done, views backfill running** (decisions.md 22 Dec, two entries). 43 curated
  records (the "74" counted mentions) now use item-id Hub addresses; curated run 10: 284 present, 281 passing, no id
  changed; live on R2. `views.yml` (atlas/views.py) searches ArcGIS Online daily at 13:23 UTC, 3,000 requests at most;
  state on results/views. mcp-check retries the EA's surface water line once. The 18 Dec publish fixes held every night
  since. US gaps reviewed for Rob; **he kept the queue order** (5b stays where it is). Found for item 3: about 700
  published datasets of US state agencies are credited to a made-up city ("City of Ny, New York"), see step 3.

- **21 Dec: Tobler cut v3; two standing constraints, no new work** (Tobler's note, passed on by Rob; mcp-tools.md 21
  Dec entry). Docs only, nothing deployed. (1) Tobler's pages call only `find_datasets` and `get_dataset`; its scripts
  still call `lookup_layer` (refreshing kept records) and `fetch_features` (shadow comparisons). Neither is retired
  without a **Retiring:** entry first. `vocabulary` has no Tobler caller. (2) Tobler's runs read pinned, hash-checked
  files on `atlas-data` (its `catalogue/pins.json`): **published releases and snapshots are add-only**. Never delete
  or rewrite anything under `files/<id>/<date>/` or an OSM release folder or manifest; a new build goes beside, not
  over. The one thing that does delete is the 200-day lifecycle rule on `osm/20*` (Rob's call 13; 12 was the sweep floor, closed 18 Dec).

- **18 Dec, morning: no publish on 17 or 18 Dec, fixed; mcp-check now runs by itself** (decisions.md 18 Dec;
  commit 4d59bde). GitHub's 21:23 backup sweep started after midnight (00:50, 01:50) and took the day; the 03:23
  Cloudflare run queued behind it, stood down, and its "cancelled" set off a pages run whose shared concurrency group
  cancelled the real build. Now: a backup that starts after midnight UTC stands down; pages and deploy-mcp runs set off
  by a cancelled or skipped upstream get a group of their own. mcp-check runs after every successful deploy-mcp and at
  11:23 from atlas-cron, adding a line to `history.csv` on results/mcp-check. Checked live: tests 355 passed;
  deploy-cron green; pages (push) green incl. live-check; deploy-mcp smoke `r2`, identity incremental 0 rows (0 new,
  80 marked moved); mcp-check started by the deploy, green twice, history.csv written. Not yet seen: a night with the
  new rules (Due, 19 Dec). **Floor changed (Rob's call 12, option a; commit caaa5c2):** the 97% floor and
  1-point drop rule now read the resolving rate without wholly-down hosts (50%+ of 20+ endpoints failing); outages are
  a note. Back-tested 28 Nov-18 Dec: lowest 97.8%, would never have failed. 18 Dec: 98.7% (overall 95.0%, 91 hosts
  down). decisions.md 18 Dec.

- **16 Dec, late night: Tobler's open asks closed but P3c** (decisions.md 16 Dec late night; mcp-tools.md entry).
  `fetch_features`: `layer_count` / `layer_count_error` on an empty ArcGIS answer; an 8 MB page budget and 9 MB answer
  cap (SNES's 503s were the Worker's 128 MB memory, not DCCEEW); repeated features across overlapping pages left out
  (`pages_repeated`; SNES's server overlaps). OSM release manifests get `base: "../"` from the next osm build (the four
  back-filled stay `""`). Deployed and checked live with mcp-ask. Left of Tobler's list: P3c (source coordinates).

- **16 Dec, night: Tobler's phase 3 asks, paging, AU landing pages, standing steps 1-2** (decisions.md 16 Dec night).
  Worker: a failed ArcGIS page keeps `may_be_more` and says `pages_note` (deployed). OSM: `osm/<market>/<release>.json`
  with SHA-256, ETag and size per file, back-filled for uk/nl/au/us and written by osm.yml from now on. Hosted copies:
  `files/<id>/<converted>/` snapshots in R2 with tile hashes and the conversion record (`files-snapshot.yml` made the
  first; files.yml makes one per conversion). AU Ramsar and GA waste landing pages repointed to Hub item-id addresses
  (curated run 9). Views: ~56k of 263k published datasets have an ArcGIS Online item (34k certain, ~22k estimated);
  `numViews` now kept in the harvest. Reference set of 80 searches with a baseline (development MRR 0.488).

- **16 Dec, evening: Rob's decisions on the robustness plan** (decisions.md 16 Dec evening). Curated tier kept, as
  "the records Tobler binds" (all 208 of Tobler's kept records are curated). The publisher registry stops waiting on
  Rob: replaced by an automatic *standing* (authority level, own service vs copy, health, licence class, ArcGIS Online
  views as a capped small boost, Tobler use), tested against an 80-search reference set. Design:
  `claude/atlas-standing-design-2026-12-16.md` in the claude.ai project; it is queue item 3 now. Phase 4's new repo:
  yes, Rob creates it when phase 4 starts. Tobler has done phase 2 (its atlas-requests.md, 16 Dec ~08:30).

- **16 Dec, morning: robustness phase 1 live** (design `claude/atlas-phase1-design-2026-12-15.md`; decisions.md
  16 Dec). `lookup_layer`, and `dataset_key`, `first_seen`, `first_seen_basis` on find_datasets and get_dataset.
  Contract note in mcp-tools.md now says deployed (07:00 UTC). Endpoint register (`atlas/identity.py`) built by
  deploy-mcp and kept on `results/identity` + R2 after each load: first one 578,129 endpoints (4,293 tombstones from
  liveness retirements), 265,833 datasets keyed (key = id). The sweep records same-title evidence for "moved"
  (`moved_hint_url`; REPORT.md's curated lines name it). **D1 now 821 MB** (was ~660 MB recorded: ~160 MB added; the
  identity tables were 118 MB in a local SQLite). The full reload ran once (Rob's go 16 Dec); deploys since are
  incremental (identity: 0 rows on a quiet run). Checked live: smoke test (`lookup_layer current`), mcp-check green
  with four lookup lines (SAC service `service_only`, Cadw SAM WFS by type name `current`, USGS imagery topo layer 0
  `gone` since 2 Dec, made-up URL `not_in_atlas`), mcp-ask (SAC layer 1 over http with /query: `current`; old SAC
  layer 0: `gone`, a crawled copy retired 13 Dec before the sweep recorded moves). **Measured ID churn** (replay over
  the 18 liveness backups): 14 -> 15 Dec 0 ids and 0 keys changed; all 17 steps 5 ids changed (EMODnet WMS into
  curated, 2 Dec), 0 keys. No crawled recrawl in the window: phase 3's gate gives that figure. Not tested live: a
  "moved" answer (none exists yet; covered by tests/test_lookup.py against SQLite), `aliases.parquet` (no merges yet).

- **15 Dec, night: phase 1 designed and agreed; sweep floor 95%.** Design: `claude/atlas-phase1-design-2026-12-15.md`
  in the claude.ai project (Rob's yes 21:33: design, the name `lookup_layer`). Contract note pushed in
  `docs/mcp-tools.md`, marked "coming, not live yet" (commit 1da79bc). "Moved" is evidence-only: the nightly sweep
  records a same-title layer in the same service when a layer goes; no live look during a lookup. Nothing built yet.
  Sweep resolving floor lowered from 97% to 95% (Rob): the sweep had failed on it every night 11-15 Dec at 95.4-96.2%;
  the half-point-drop rule still catches sudden faults. History.csv shows full-quota sweeps checking for 206-222
  minutes against the 350-minute limit (review said 168). Measured 16 Dec: see Due.

- **15 Dec, evening: robustness plan, phase 0 started** (plan: `claude/atlas-robustness-plan-2026-12-15.md` in the
  claude.ai project; decisions.md 15 Dec evening). The plan's phases (0 platform, 1 expand, 2 Tobler switches, 3
  contract ids, 4 shrink, 5 grow) now head the queue. Built tonight: detail shards on R2 with Pages as fallback
  (`atlas/shards_r2.py`, `x-atlas-details` header); a nightly Capacity section in REPORT.md (`atlas/capacity.py`);
  schedules from Cloudflare (`cron/`, Worker `atlas-cron`; GitHub keeps only the sweep's 21:23 backup); the Pages live
  check no longer fails on 429s alone. **atlas-cron live** 21:25 (deploy-cron 49651115225; token in, trigger
  `23 * * * *`); its first dispatch is the 03:23 sweep on 16 Dec.

- **15 Dec, early: the contract rule for Tobler's releases** (Tobler's request 14 Dec ~23:30; Rob's yes 05:49;
  mcp-tools.md top and 15 Dec entry; decisions.md 15 Dec). Only add; anything else after a dated **Retiring:** note and
  Tobler's next `v*` tag. **Every publish holds the ids Tobler binds** (`atlas/tobler_bound.py`, `combine.py --hold`):
  207 today, from Tobler's main (no release tag yet). UKCS blocks `b7511d28c5973e49` was out of the index since 16 Nov
  (failed the bar; not re-id'd) and is back. Tobler's four crawled ids are curated with their ids (curated run 8; tag
  run 5). **When Tobler binds something new**, the next publish reads it from GitHub; refresh the fallback with
  `python -m atlas.tobler_bound --out /tmp/b.txt --snapshot` now and then. **Before any change Tobler could see**
  (field, meaning, ranking, OSM spec, a pinned id), read the rule at the top of mcp-tools.md.

- **13 Dec, night: empty detail files on Pages fixed** (Tobler's request 13 Dec; decisions.md, mcp-tools.md). GitHub's
  file sync for pages run 49142623814 served 1,478 `dz` files empty though our artifact was whole. Redeployed and checked.
  `pages` now has a `live-check` job (every `dz` file, plain and gzipped); the Worker re-reads an empty shard uncached
  and names the file in its error. If `live-check` fails, rerun `pages`.
- **13 Dec, evening: US OSM copy live** (release `2026-12-13`, six of seven extracts; decisions.md 13 Dec). Colorado
  missing (Geofabrik refused its runner). `us` is in the quarterly builds. Tobler still has to add `"us"` to
  `osmSnapshotMarkets`. Rob wants the rest of the US next ("fill the gap").

- **12 Dec, evening: native mode's extras for Tobler's phase B** (design change 9; mcp-tools.md and decisions.md
  12 Dec evening). `accept_crs` (stored CRS not on the list: WGS 84 with the reason, in the same call),
  `native_tolerance` (ArcGIS `maxAllowableOffset` in the stored CRS's units; WFS and OGC API say they can't), and
  `source_spatial_reference` beside `layer_spatial_reference` on ArcGIS answers. Hosted copies ignore `accept_crs`.
- **12 Dec, afternoon: `fetch_features` `native: true` built** (Tobler's request ~08:00, item 2; mcp-tools.md and
  decisions.md 12 Dec afternoon). Geometry in the layer's stored CRS, unsimplified, with `native_crs`, `crs_basis`,
  `axis_order`; `native: false` plus a reason where it can't (GetFeatureInfo). ArcGIS read as Esri JSON with
  `outSR` = `sourceSpatialReference`. files.py now records each hosted copy's conversion (live from the 3 Jan run).
  Test layers for Tobler: MCZs `2470b667af95db9c` (27700), PDOK Natura 2000 `9727d665d1fefb83` and ZH NNN
  `4c505f40f1311973` (28992), CAPAD `2eebaf74780b369a` (4283), Vic bushfire `57c249ab7014f1eb` (7844). Live and
  checked on the deployed MCP (mcp-ask). Not live-tested: a north-east geographic answer, an Esri-only wkid.
- **12 Dec, morning: queue item 1 finished; NL OSM on spec v2.** (decisions.md 12 Dec.) osm.yml: record.py and saving
  the kept plan now fail the run (`report_step_failed` in the report), and a stalled Geofabrik download is a failed try
  (curl had no time limit; a cut-off transfer used to pass as a 200). The sweep fetches once from each down host and
  each curated service not answering, and REPORT.md says what it answered ("said today: HTTP 500: Site Maintenance...").
  probe.yml no longer shows a stale body. mcp-check's 20 minutes were UNH's GEBCO timing out at 60 s a read: now 30 s
  and the host skipped after one timeout, in both readers. Surface water retry not added (hasn't flaked). **NL published**, release `2026-12-12`:
  all 12 provinces on v2 (Limburg, Zuid-Holland carried from the 3 Dec v2 build). Due checks done: DAERA back; BGS on a
  maintenance page; UNH still down; Cook County's ArcGIS server gone (not curated, retiring by itself).
- **12 Dec: `licence` / `licence_note` split pushed** (Tobler's request; mcp-tools.md 12 Dec, decisions.md 12 Dec). `licence` is the
  publisher's statement or `"unknown"`; the curation is in `licence_note` (returned by `get_dataset` and `fetch_features`, not
  `find_datasets`). 164 override rules split; US federal inference now `licence: unknown` plus a note. Worker deployed;
  the data side is live at the next publish and D1 reload. **Parked (Rob, 12 Dec):** a `use_tier` field (`stated-open`,
  `inferred-open`, `restricted`, `unknown`) so Tobler can offer strict and broad modes; derived automatically, hand-set
  only for decided exceptions; build it only when Tobler wants the modes. Open: the Commonwealth Heritage List's CC BY 3.0
  against the service's "All rights reserved" is Rob's call 9.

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
  for Tobler: `docs/osm-outline-reply-2026-12-09.md`; decisions.md 9 Dec. (Below: as of 5-7 Dec; the 7 Dec NL/SA hosted files and 5 Dec WA heritage call are in decisions.md.)

- **Published: ~265k datasets.** 277 curated, 274 passing (the three EEA). Tagging spend to date **$30.35**.
- **OSM copy:** NL `2026-12-12` and UK `2026-12-09` all on spec v2; AU `2026-12-05` on v2 except ACT, NSW and Victoria
  (carried on v1). **Liveness (12 Dec):** resolving 95.4% (EEA discomap hosts and others down; 807 retired that night,
  4,045 in all); curated not answering 18.
- **US (Rob's go, 22:11):** OSM copy for six states (TX, CA, NY, WA, CO, ME), dry build clean (osm run 11: 7/7
  extracts, peak 2.35 GB, 19.7 GB a release); publish after AU's rerun; a US federal pack and six state packs queued (item 5b).
- **AU and NL check sources** handed to the Tobler chat (`docs/au-nl-check-sources-2026-12-05.md`): Tobler had no AU
  or NL sources in `checks.json` and no `"au"` in its OSM markets. Joint design chat on per-country defaults to come.
- **Scoped, not built:** Australian flood (`docs/au-flood-scope-2026-12-05.md`), UK planning applications
  (`docs/uk-planning-applications-plan-2026-12-05.md`).

## Due

| When | Check |
|---|---|
| 3 Jan | **First sweep that keeps fields and codes:** the "Save new fields and codes" step's line (size; expect about 30 MB over the first week), `fields and codes:` in sweep.log, minutes against the usual 135-190, state.parquet still under about 22 MB. Any warning there means they weren't saved and will be written again |
| 9 Jan | Next weekly discovery run (Saturday 17:23 UTC): nothing looked at on 2 Jan drawn again; new services since; incomplete answers still 0 |
| 3 Jan | **Phase 0 gate:** 18-31 Dec had one failure besides 22 Dec's, on 29 Dec: EMODnet's WFS timed out at 15 s, not the atlas. Treat as 22 Dec's was (Rob to confirm), after checking no empty-shard errors and `r2` in each smoke test, which hasn't been done |
| Next chat | Phase 0, checked 15 Dec evening: pages 49641860107 put 4,096 shards (129 MB) on R2 (first upload ~4 min; later ones only changed shards); deploy-mcp 49644260212 smoke `get_dataset details from: r2`; mcp-check 49645383217 green. 16 Dec checked 07:45: the 03:23 sweep (49709630372) was started by atlas-cron; Capacity: rebuild peak 4,963 of 15,983 MB (31%), sweep job 213 of 350 min (61%), figures in the plan doc; deploy-mcp 49740821233 smoke `r2`; mcp-check green (06:50). That sweep failed on a 0.6-point resolving drop and curated endpoints (9 not answering, 7 long enough to retire: TCEQ Texas 522 since 2 Dec, two AU hub pages 404 since today): needs a look. OSM: whole US live 15 Dec; Tobler still to add `"us"` to `osmSnapshotMarkets`. |
| 18-31 Dec | Phase 0 gate: 14 days of success in results/mcp-check history.csv, `r2` in every deploy-mcp smoke test, no empty-shard errors. 22 Dec 08:01's failure doesn't count against it (the EA's WMS timed out; Rob, 22 Dec): earliest pass stays 31 Dec. Then retire the Pages fallback for details (Worker and pages' live check of dz/) |
| 26-27 Dec | **Sweep, new rules: first night (25 Dec) read.** 98.6% without wholly-down hosts (97.25% on 24 Dec), 147 minutes (241), 1,320 services not asked on 33 hosts, 1,765 endpoints held to confirm, 644 retired after the Worker's second look found 0 of 20 hosts answering. Of the 8,492 endpoints that first failed on 22 Dec, 7,320 resolve again. Check on 26 Dec: how many of the 1,765 held were silent again; vector.sitg.ge.ch (402 services not asked) and www.mozgis.gov.mz (150), both fine on 24 Dec; the rate. Then propose to Rob what to bring back (the 32 retired on fewer than three real asks) |
| 26 Dec | **The 25 Dec run is red for two things that aren't the rate.** (1) Curated not answering 12 (was 8): data.gov.au/data/dataset/npi 503, emodnet.ec.europa.eu 503, utility.arcgis.com INSPIRE MapServer "Error generating token", datacube.services.geo.ca 503: all first night; back on 26 Dec? (2) Re-tagging 93 datasets failed: the Batch API answered HTTP 400 and `atlas/tag_batch.py` doesn't print the body, so the reason isn't known (71 went through on 24 Dec). Print the body, and ask Rob whether the key has credit |
| 26 Dec | `f10189e9a8785772` (North Rhine-Westphalia's terrain WCS, wcs.nrw.de): no answer on 24 and 25 Dec from two runners, nor from the chat or the cloud browser; www.wms.nrw.de the same. Fine until 23 Dec. Curated, so it won't retire by itself; if still silent on 27 Dec it needs a decision |
| Dec 2027 | NHD: has USGS reissued any of the six state files? Compare each zip's ETag with `source.etag` in `nhd/us.json` |
| 23-29 Dec | views.yml each day: REPORT.md on results/views, "still to search" falling to 0 (203,962 after the first run on 22 Dec, about 58,000 a day), failures near 0 |
| Daily | REPORT.md top on results/liveness: curated not answering (18 on 12 Dec). Each line now says what the service answered ("said today"). Anything new needs a look the same day |
| 13 Dec | First sweep with "said today": check it reads well. Recheck BGS Detailed Geology (maintenance page 12 Dec) and UNH GEBCO (timing out since 11 Dec; if still down, mcp-check now skips it after one timeout). DAERA should be off the list |
| Waiting on Rob | TCEQ: `gisweb.tceq.texas.gov` timing out since 2 Dec (six capture-zone records); old viewer item `159a573b…` gone; hub `gis-tceq.opendata.arcgis.com` has no replacement yet. Rob's call 7 (email SWPDATA@tceq.texas.gov?). LandMark `landmarkmap.org/data` 404 since 19 Nov: Rob's call 8 |
| Next look | EEA Natura 2000 end 2024 (Rob's call 1): product page and catalogue found; every EEA host (sdi, discomap) returns 503. 2024 files at `sdi.eea.europa.eu/webdav/datastore/public/eea_v_3035_100_k_natura2000_p_2024_v01_r00` (2022's GPKG was 1.2 GB). Licence for 2024 unconfirmed (2019 says CC BY 4.0). No third-party mirror found. Stopgap: the EMODnet copy (edition unchecked) |
| 9-13 Dec | Retirements: 1,000-2,100 a night were projected; 12 Dec retired 807 (EEA discomap hosts among them). Look at the first night over 1,000 |
| Each probe round | EEA (rerun spike-curated when it answers; Rob's call 1 needs sizes) and NGA (World Port Index terms) |
| 4 Dec+ | Nottingham's planning layers moved (82 is now 91): the sweep should mark them missing; recrawl or repoint |
| Each monthly files run (3rd) | `eng-conservation-areas-gaps`: if HE's layer has filled a council's gap (its "No data available" placeholder gone), take that council out of the spec's `exclude` and `lookup` |
| Late Oct 2027 | MHCLG's Green Belt layer for 2026-27: repoint `uk-mhclg-green-belt-england` (type name, data_date, figures), pin its id in `vocab/record_ids.yaml` first |
| 3 Jan | Monthly files refresh: 27 files converted (Welsh battle sites added 9 Dec; check the EA copies' "names withheld" counts are near 3 and 251) (or the skipped ones named in the run's last step), counts near today's, no new personal fields in the "source fields" lines. New this run: files.yml makes a dated snapshot per converted copy in R2 (`files/<id>/2027-01-03/`; its step's log), and each index.json has `conversion` (BNG copies should say "OSGB36 to WGS 84 (6)") and `fetch_features` `native: true` on a hosted copy shows it instead of "not recorded" |
| 3 Jan | Also in that refresh: three new files (OurAirports twice, Scotland's emergency departments). If a postcode can't be placed the Scottish one is skipped and named, by design |
| 31 Jan | World Port Index: if NGA's site is back, read its terms and host under them; if it's still down, host it anyway (Rob's yes, 23 Dec) with NGA's disclaimer, saying which edition and that the current terms couldn't be read. A copy of the current list has to be found first: NGA's own download is down too |
| Before Tobler charges | Email the mobile coverage authors (Koebe and others) about commercial use and the GSMA credit (Rob, 23 Dec). They release it as CC BY 4.0, but it was trained on GSMA data whose academic licence bars commercial use |
| July 2027 | RIVM's 2027 emergency department survey: new address and maybe new columns (`nl-rivm-emergency-departments`, named by position). Wales's list is of July 2026 |
| 1-4 Feb 2027 | Quarterly OSM builds (uk, nl, au) |

## The queue

**The open pilot first** (Rob, 2 Jan; design in the project). Next, in order:
a. Official bodies' own ArcGIS Online accounts, as a frozen dated batch (Rob's call 22). Before it: a rule for analysis output ("Generated
   from running...", "_results", "_form"), universities left out, and the id replay (publish, then publish with the batch: no id or key moves).
b. US ranking on `dev-us2`: authority only where the body has the job; the right body's best-matching layer first (Tobler's two asks);
   names such as "City of Ca, California" and "Hc, Texas". Score `held-us2` once, at the end.
c. `describe_layer` from the schema files (R2 shards; contract note first). WFS fields with curated_refresh's reader.
d. Pilot keys, limits and search log (Rob: full log for pilot teams; for Tobler the concept, country and count only); terms page; snapshot under CC BY 4.0
   (check Dateno's terms and add a licence column per row first).

**Robustness plan first** (Rob, 15 Dec; `claude/atlas-robustness-plan-2026-12-15.md`). Phase 0 is under way (see
Current state); left in it: the 14-night gate, then retiring the Pages fallback, and the hosted files (`data/f/`) to R2
(their Pages URLs are in records Tobler reads: contract note first). Phase 1 (`lookup_layer`, `first_seen`, `dataset_key`) is **live since 16 Dec**; it took over the "lookup by service
address" part of item 3. Next in the plan: phase 2 is Tobler's (it stores service URL + layer + title and resolves
through `lookup_layer`); Rob passes the go. Rob's decisions 1 and 4 in the plan are needed by phases 3 and 4.

**Tobler's asks passed on by Rob, 16 Dec 19:10** (tobler `docs/atlas-requests.md`). Done 16 Dec night: paging fix,
phase 3 items 1-4 (dated hosted snapshots, per-release OSM manifests), the two AU landing pages (decisions.md 16 Dec
night; contract notes in mcp-tools.md). SNES 503, `layer_count` and the two manifest notes done 16 Dec late night. Left, in this order:
- ~~Curated Hub landing pages by `owner::slug`~~ Done 22 Dec (43 records).
- **P3c, later, its own step:** source coordinates (with CRS) beside WGS 84 for projected hosted copies (item 5).
- ~~Don't delete `voice/kokoro-82m-v1.0/`~~ Deleted 16 Dec ~20:30 on Rob's go (`voice-retire.yml`; decisions.md).

**Standing** (design `claude/atlas-standing-design-2026-12-16.md`; queue item 3 below): steps 1 and 2 done 16 Dec
night (decisions.md). Views backfill built and running 22 Dec (the rest of step 1). **Step 3 (authority levels) built 22 Dec, not live;** Rob's answers to its edge
cases are applied. **Step 4 merged 22 Dec** on Rob's go. For step 5: test ranking an Australian state's own body first, inside its state, for planning, mining,
heritage and land titles; and use the new `edition` field (superseded, draft). **Step 5 built 23 Dec**, opt-in (the ranking judges by the corrected publisher
names; the `publisher` shown stays as it was). **Step 6 live 23 Dec.** The filters and the fields on
`get_dataset` and `lookup_layer` live 23 Dec, afternoon. `open_licence` and step 7 done the same day. **The design's steps are
done, but Tobler won't switch to it yet** (its comparison of 23 Dec, ~14:30: better 12, worse 13; decisions.md 23 Dec 16:00). It asks for (a) authority only in the nation a
body covers, by outline, and (b) the right body's best-matching layer first; Tobler then reruns its 151 searches. (WWF Kenya's wrong country: fixed 23 Dec.) **For the next ranking change** (new
searches first): give `listed` the weight of `auto`.

In order. Pick from the top unless Rob says otherwise. Since 30 Nov Tobler's requests (CAP, LLA, MMO) have overtaken
item 3 (ranking), Rob's pick for the next build; say so when that happens again.

1. **Checks that fail a run: done 12 Dec** (decisions.md 12 Dec). Now **a week or two unattended, from 12 Dec**,
   watching the daily report; that blocks new waves, not the items below. If the surface water line in mcp-check
   flakes on the EA's 429s, add one retry.
2. **Rob's yeses of 2 Dec night (data for Tobler's CAP skill)**, in this order; reply `docs/cap-data-reply-2026-12-02.md`:
   - (i) ~~OSM kinds spec v2~~ done; AU rebuilt whole on spec v3 23 Dec.
   - (ii) ~~Four small files~~ **done 7 Dec** (`docs/hosted-copies-reply-2026-12-07.md`).
   - (iii) ~~Mobile coverage~~, (iv) ~~travel time~~, (v) ~~OurAirports~~ **done 23 Dec** (`docs/cap-data-reply-2026-12-22.md`).
     **Left:** the World Port Index (Due, 31 Jan).
   - (vi) **Tobler's 12 Dec ask, what's left:** US emergency departments (place Medicare's 4,501 addresses with the Census
     geocoder); Northern Ireland's; Australian states'; curate DfT's ten coastguard bases (`b6810671bd4221b3`,
     licence to read) and a hand-made table of air ambulance bases with a source a row (`vocab/tables/`). ~~OSM kinds `helipad`, `heliport` and `ambulance station`~~
     done for AU 23 Dec; UK, NL and US take them at their February builds.
   - (vii) ~~Tobler's 22 Dec ask: the best river layer per market~~ **done 23 Dec.** Left from it, in order:
     - ~~Host NHD's flowlines~~, ~~`fetch_features` with `text` on WFS and OGC API layers~~ **done 24 Dec.**
     - **Esri UK's copies:** their Open Data Terms allow use only with ArcGIS software; `open_licence` and `licence_class` read them as open.
     - **Data hidden from where it belongs:** WorldPop, CSE Senegal and Western Michigan University hold layers far from their own country, and search leaves those out. They need marking as wider
       (`genuinely_wider` in `vocab/extent_overrides.yaml` matches by title and publisher), not a new country.
3. **Standing and ranking** (Rob's pick, 30 Nov; redesigned 16 Dec as standing, design
   `claude/atlas-standing-design-2026-12-16.md`, which supersedes the details below where they differ). **Under the 15 Dec rule** it changes what `find_datasets` returns: note it as a
   behaviour change and ship it only after Tobler's next release (or behind an opt-in input first). Also Tobler's concept examples of 9 Dec (`docs/green-belt-reply-2026-12-09.md` §3):
   a designation / inventory / scheme / grid tag for `protected-area` and `heritage-site`, superseded editions
   (Built Up Areas, LSOAs under `settlement`), one dataset under two publishers (Chalk Rivers). Built offline: `atlas/trust.py`, `vocab/best_in_class.yaml`, tests. Left: licence
   classes (`docs/trusted-services-design.md` (d)); wire trust and licence class into combine.py and api_data (new D1
   columns: full reload); the Worker's ranking (curated first for their concepts, then best in class, then the trusted
   boost), `trusted_only`, `exclude_licence_class` (lookup by service address: done as `lookup_layer`, 16 Dec); one
   contract note and one full reload. GIBS descriptions via CMR first. Test cases: Natura 2000 NL 18th near Nijkerk, NFHL not in Houston's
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
7. **Detail files to R2**: shards done 15 Dec (robustness phase 0); hosted files (`data/f/`) still on Pages.
8. **STAC and registries** (`docs/stac-and-registries-scope.md`): CORS probe on ~20 AWS buckets, then a STAC wave at
   collection level, the AWS registry core set, Source Cooperative, a static STAC catalogue of our hosted data.
9. **OSM copy:** ~~swap the in-job waits for a retry job on a fresh runner~~ built 14 Dec (two retry rounds of three fresh
   runners, `osm/build_shard.sh`); first real test is the next osm run.
10. **Later, roughly in order:** spike-global rerun (the first recrawl since the contract rule: crawled ids can change;
   Tobler binds none now) (picks up LandMark's repoint); US data.gov and Hub joins (real
   licences and descriptions); pollution follow-ups (EU industrial emissions register, BRO soil decisions); other US
   states' wellhead layers; Africa (judge the authority rule, domain discovery for Nigeria and Tanzania); `data_date`
   for crawled ArcGIS layers from `editingInfo`; footprints for offshore ranking; WMTS/WCS data checks; trim credit
   strings used as publisher names; new concepts (landscape-character-area, habitat-network, great-crested-newt-risk-
   zones, wildfire/earthquake/volcano); values follow-ups (World Bank shipping density COG, Rob's yes 29 Nov; LINZ 1 m,
   German states, Flanders); UK pack records in mcp-check; Safari and Firefox viewer check.

**Waiting on Rob via the Tobler chat** (in Tobler's `claude/cloudflare-costs-2026-12-04.md`, not yet in
`docs/atlas-requests.md`): a contact address in the atlas Worker's User-Agent; caching `fetch_features` answers in the
Worker; why EMODnet gets 36 calls a screen. (`layer_count` passed on 16 Dec: in the queue above.) Also the two LLA `mcp-ask` lines (`claude/eskdalemuir-lla-handback-2026-12-02.md`).
Take them into the queue when Rob passes them on.

**Housekeeping, any time:** bump Node 20 actions (checkout@v4 and friends; the runners warn on every job). GEM
bioenergy has 9 "NaT" dates; they go at its next manual refresh. deploy-mcp's `cancel-in-progress` can cancel a
deploy that has already finished (7 Dec 13:51; decisions.md): check its steps before rerunning.

## Rob's calls (open)

22. **Add official bodies' own ArcGIS Online accounts?** Universities left out. The first batch is ready (14,896 datasets from 25 US
   federal and state accounts; ids proved not to move): **publish it?** Recommended: yes, after the layers about private people are dealt with.
23. **Hide published datasets that are clearly about private people?** Recommended: yes, after reading each title and field list.

1. **Host the EEA's Natura 2000 and CDDA downloads** (CC BY 4.0) as the European default. Sizes first, and the 2024
   Natura 2000 licence (2019 said CC BY 4.0); waits on the EEA (every host still 503 on 12 Dec).
2. **UK planning applications, step 1:** host REPD, curate the council layers, publish an LPA coverage file?
3. **UK planning applications, step 2:** send licence emails to PlanIt, the GLA (London Datahub) and the Improvement
   Service (Scotland's premium fields; was call 3)? Drafts on request.
4. ~~MHCLG consultation on planning data~~ Not responding (Rob, 22 Dec).
5. **Split `docs/mcp-tools.md`** into the current contract (~100 lines) and a change log. Needs the Tobler chat to
   agree (5 Dec plan review).
6. **South Ayrshire's green belt**: ask the council to release it under OGL (it's non-commercial only, so the atlas
   doesn't serve it)? Draft on request.
7. **TCEQ capture zones**: email SWPDATA@tceq.texas.gov about the host down since 2 Dec? Draft on request.
8. **LandMark** (`c5bf5efd023d90cc`, `landmarkmap.org/data` 404 since 19 Nov): repoint or drop?
9. **Commonwealth Heritage List**: keep CC BY 3.0 from the catalogue record against the service's "All rights
   reserved" (open status unchanged)? Confirm.
10. **Probably moot (15 Dec):** the live check no longer fails on 429s alone and the Worker reads R2 first. **Pages `live-check` failing:** rerun `pages` automatically once (a `workflow_dispatch` from the job), or leave it
   to the failed-run email as now? Automatic is faster for Tobler but could loop on a GitHub-side fault (13 Dec).

11. ~~Ranking reference set, two flaws~~ Title patterns on all 80 and IPO added, before any new score (Rob, 22 Dec).

13. **OSM release folders: keep for good?** Tobler (21 Dec) asks that published releases stay in place because its
   runs pin them by hash. Hosted-copy snapshots already stay. OSM release folders are deleted after 200 days by the
   `osm-old-releases` lifecycle rule, so the first pins would go "not checked" from about June 2027 (by release dates; not checked against the bucket) unless Tobler
   re-pins each quarter. Options: (a) leave the rule and tell Tobler a pin lasts 200 days; (b) drop the rule and keep
   every release (cost: each quarterly build adds its size to R2 for good; measure the bucket first); (c) keep only
   releases Tobler has pinned. Not urgent before spring.

14. ~~Authority edge cases~~ All recommendations taken (Rob, 22 Dec; `docs/authority-edge-cases-2026-12-22.md`).

15. ~~Licence class edge cases~~ All recommendations taken (Rob, 22 Dec, late; decisions.md). Left for step 6:
   `open_licence` put right on 6,729 datasets that name an open licence, with a contract note first.

16. ~~Mobile coverage in a paid product~~ Not now: usage is low. **Email the authors when Tobler goes commercial** (Rob,
   23 Dec), before anyone pays for it: is commercial use fine, and how should the GSMA data be credited? See Due.
17. ~~World Port Index~~ If NGA's site is still down at the end of January, host it as a US government work with NGA's
   disclaimer (Rob, 23 Dec). See Due.

18. ~~Standing step 6~~ Loaded 23 Dec, after the council fix (Rob, 23 Dec).
19. ~~Councils' own subjects~~ Fixed first, as recommended (Rob, 23 Dec).

20. ~~`open_licence`~~ Yes, all 6,729, ONS's two UK postcode directories included (Rob, 23 Dec); the Northern Ireland limit is in their `licence_note`.
21. ~~Publisher issues #2-#13~~ Closed, workflow removed first (Rob, 23 Dec).

## Ideas (not in the queue yet)

- **Per-country topic sources (Rob, 29 Nov; again 5 Dec).** First hand-written set: `docs/au-nl-check-sources-2026-12-05.md`. Every country gets a default set of atlas services for each of Tobler's
  topics and checks, proposed by the model and checked by rules; users swap services in and out. Needs a joint design
  with the Tobler chat; depends on ranking (item 3). Thinking so far in decisions.md, 29 Nov.
