# AI Living World Atlas: handover (5 Dec 2026)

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
3. **Hosted data**: the OpenStreetMap copy (R2) and downloaded files (GEM, JNCC, NSIP, EA, NPI, 18 Spatial Hub layers) the atlas serves itself.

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

## Current state (5 Dec, 10:00)

- **The live MCP is stale since 4 Dec 18:16, and deploy-mcp fails** (since 22:44): Cloudflare refuses the token on D1
  (`code 10000`) while R2 still works. Rob's fix (call 1). Until then nothing new reaches Tobler: last night's 193
  retirements, curated run 5 below, and any publish. After the fix, any push or the next sweep deploys; then run
  `mcp-check` and `fetch_features` on the NOAA record.
- **Curated run 5 done, staged** (5 Dec): NOAA critical habitat repointed to NOAA Fisheries' own layer (same id; fields
  change, contract note 5 Dec), GBRMPA and TCEQ landing pages repointed. 274 of 277 passing (the three EEA).
- **Published: ~265k datasets.** 277 curated, 274 passing. Tagging spend to date **$30.35**.
- **Liveness (5 Dec):** 578k endpoints; resolving 98.0% (target 98%); 533 retired so far (80, 213, 193 a night on 3-5 Dec,
  well under the 3,000 cap). Dead man's switch pinging (ok) on 4 and 5 Dec.
- **Curated not answering: 16 endpoints on 10 records.** TCEQ's six (host down for everyone since 2 Dec; wait), NOAA
  (fixed in run 5, clears after deploy), GBRMPA hub and TCEQ landing pages (fixed in run 5), LandMark landing page (fixed
  in global.yaml, waits for a spike-global run), Derby's layer (gone 4 Dec; wait a week).
- **EEA still down** (all discomap and sdi hosts). The three EEA curated records serve their spike-global copies.
- **OSM copy:** NL `2026-12-03` on spec v2 (Noord-Brabant carried from 27 Nov); UK `2026-11-29` and AU `2026-11-30` on
  spec v1 (no masts, ports, police, fire or minor roads). US on hold.
- **Monthly files refresh ran 4 Dec:** 22 files, all counts unchanged except Scotland's TPO areas (4,936 to 4,794).
- **Hosted:** Tobler's voice model at `data.asktobler.com/voice/kokoro-82m-v1.0/`.

## Due

| When | Check |
|---|---|
| After Rob's token fix | deploy-mcp green; `mcp-check`; `fetch_features` on `06ab03dddac3cdd2` near Puget Sound (47 features on 5 Dec) |
| Daily | REPORT.md top on results/liveness: curated not answering (16 on 5 Dec). Anything new needs a look the same day |
| ~8 Dec | TCEQ: if `gisweb.tceq.texas.gov` still doesn't answer, look for a new home (TCEQ's SWAP viewer item on ArcGIS Online, `159a573b…`, shows where its layers point) |
| ~11 Dec | Derby (`5ef41092de2010de`): if the layer isn't back in the WFS, drop the record (note in mcp-tools.md first) |
| ~10 Dec | gis12.cookcountyil.gov (130 endpoints) retires if it stays down |
| 9-13 Dec | Retirements: 1,000-2,100 a night were projected; 3-5 Dec ran far lower. Look at the first big night |
| Each probe round | EEA (rerun spike-curated when it answers; Rob's call 2 needs sizes) and NGA (World Port Index terms) |
| 4 Dec+ | Nottingham's planning layers moved (82 is now 91): the sweep should mark them missing; recrawl or repoint |
| On Rob's go | OSM spec v2: UK, AU, and NL again for Noord-Brabant, one a day |
| 3 Jan | Monthly files refresh: 22 files converted, counts near today's, no new personal fields in the "source fields" lines |
| 1-4 Feb 2027 | Quarterly OSM builds (uk, nl, au) |

## The queue

In order. Pick from the top unless Rob says otherwise. Since 30 Nov Tobler's requests (CAP, LLA, MMO) have overtaken
item 3 (ranking), Rob's pick for the next build; say so when that happens again.

1. **Checks that fail a run.** Left: record a snippet of the response body on a host-down in the sweep, so REPORT.md can
   tell "refusing us" from "down for everyone" (the EEA's notice page); `osm.yml`'s two `|| true` (record.py line 261,
   saving the kept plan line 268) at the next osm change, and make the publish report say if either failed; probe.yml
   writes the previous URL's body under a failed fetch. Then **a week or two unattended**, watching; that blocks new
   waves, not the items below.
2. **Rob's yeses of 2 Dec night (data for Tobler's CAP skill)**, in this order; reply `docs/cap-data-reply-2026-12-02.md`:
   - (i) OSM kinds spec v2: NL published 3 Dec. **Left:** UK and AU, and NL again for Noord-Brabant, separate days,
     each Rob's `PUBLISH=yes` go; note each in mcp-tools.md.
   - (ii) Four small files: NNN, BRO soil, provincial landscape policy, SA heritage (files route, monthly).
   - (iii) Mobile coverage, world, 2024, 2G/3G/4G `combined` (Zenodo 21594337, 4.27 GB): copy the
     `combined/{2G,3G,4G}/{ISO3}_*_2024_v1.tif` members out of the zips by range (stored uncompressed; `atlas/peek.py` has
     the reader) to `atlas-data/coverage/2024/`; one values record, `sample.method: cog`. Ask the authors for the GSMA
     attribution wording. Notes: uncertainty bands are the mean shifted by a constant per technology; UK has no 4G label.
   - (iv) Travel time (figshare 7638134): ports 1-5 and cities 11-12 to COGs (set nodata 65535), seven values records.
     Layer 10 has a nodata cell on land at Linlithgow: leave it out.
   - (v) OurAirports, scheduled only (4,337 rows). Then the World Port Index (3,809) once NGA's terms are read.
3. **Ranking** (Rob's pick, 30 Nov). Built offline: `atlas/trust.py`, `vocab/best_in_class.yaml`, tests. Left: licence
   classes (`docs/trusted-services-design.md` (d)); wire trust and licence class into combine.py and api_data (new D1
   columns: full reload); the Worker's ranking (curated first for their concepts, then best in class, then the trusted
   boost), `trusted_only`, `exclude_licence_class`; **lookup by service address** (Tobler, 26 Nov: `find_datasets({url})`
   or `get_dataset` by address, with or without the layer number; an address table in D1); one contract note and one
   full reload. GIBS descriptions via CMR first. Test cases: Natura 2000 NL 18th near Nijkerk, NFHL not in Houston's
   top 20, the OSM copy 9th for roads, MMO cases 5th-6th at the Tyne mouth. Then retire publisher issues #2-#13.
4. **The gate's gaps, to curate** (`docs/gate-gaps-reply-2026-11-29.md`): landscape character (3 nations), Local Nature
   Reserves (3), conservation areas England (HE) and Wales, Peatlands of Wales (NRW, OGL), national trails. A 15th seed
   file in `runs/spike-curated.env`, bump `RUN`, tag run.
5. **Curated tier upkeep:** the three EEA records once the EEA answers (rerun spike-curated); repoint CDDA to EEA's
   current release (version 23, Aug 2025), probed first; `curated-refresh` for the EEA's six endpoints. AU gaps: SA
   heritage (in 2(ii)), NT/ACT heritage, QLD/SA bushfire, national TECs, flood.
6. **Planning and marine licences, low priority** (decisions.md 3 Dec): NRW marine licences (find the real type name),
   London Datahub (licence unknown), Kingfisher (ask Seafish), the MMO's `VARIATION_REQUESTED` polyline (token).
   Scotland's Spatial Hub planning applications parked (Rob's call 3).
7. **Detail files to R2**: ends the Worker's reliance on the viewer's layout on Pages and Pages' 1 GB cap (site ~203 MB).
   Contract change. Fits Tobler's own move off Pages.
8. **STAC and registries** (`docs/stac-and-registries-scope.md`): CORS probe on ~20 AWS buckets, then a STAC wave at
   collection level, the AWS registry core set, Source Cooperative, a static STAC catalogue of our hosted data.
9. **OSM copy:** US when Rob lifts the hold. In osm.yml, swap the in-job 15/30-minute waits for a retry job on a fresh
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

**Housekeeping, any time:** bump Node 20 actions (checkout@v4 and friends; the runners warn on every job).

## Rob's calls (open)

1. **Cloudflare token (urgent, 5 Dec).** The atlas repo's `CLOUDFLARE_API_TOKEN` is refused on D1 since 4 Dec 22:44,
   though R2 still works. Probably replaced by, or edited to match, Tobler's new `tobler-deploy` token (Workers template:
   no D1). Add **D1 Edit** to the token in the atlas repo's secret, or put the atlas's own token back.
2. **Host the EEA's Natura 2000 and CDDA downloads** (CC BY 4.0) as the European default. Sizes first; waits on the EEA.
3. **Scotland's planning applications:** ask the Improvement Service whether the premium fields can be used, or drop it.
4. **Eskdalemuir circles** (mostly the Tobler chat's): does Tobler draw them, and show 15 km as proposed.
5. **Split `docs/mcp-tools.md`** into the current contract (~100 lines) and a change log, so the Tobler chat reads less to
   find a field. Needs the Tobler chat to agree, since it's their contract too (5 Dec plan review).

## Ideas (not in the queue yet)

- **Per-country topic sources (Rob, 29 Nov).** Every country gets a default set of atlas services for each of Tobler's
  topics and checks, proposed by the model and checked by rules; users swap services in and out. Needs a joint design
  with the Tobler chat; depends on ranking (item 3). Thinking so far in decisions.md, 29 Nov.
