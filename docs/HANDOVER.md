# AI Living World Atlas: handover (2 Dec 2026)

Start here in a new atlas chat. Read this file, then `docs/mcp-tools.md` if the work touches what Tobler reads. History and
reasons are in `docs/decisions.md` (newest at the bottom); the run-by-run notes that used to live here are at its end,
under "Handover history".

## How we work

- **One queue.** "The queue" below is the only work list. Each component section has facts and watch-outs, not to-dos.
  New work goes into the queue in its place, not into a section.
- **Dated checks** ("Due" below) are things to look at on a given day. When a check can be made automatic, it moves to
  queue item 1 and comes off the list.
- **Rob's calls** are kept in one list below, so he can answer them in one sitting. Don't scatter them through sections.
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
2. **Curated records**: 269 hand-picked records on each body's own service, in one wave, `spike-curated` (UK packs,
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
| Decisions | `docs/decisions.md` |
| Designs | `docs/publisher-registry-design.md`, `docs/trusted-services-design.md`, `docs/viewer-data-size.md`, `docs/stac-and-registries-scope.md`, `docs/us-licences.md`, `docs/sssi-irz-codes.md` |

Secrets (Rob set them; never print or handle the values): `ANTHROPIC_API_KEY`, `HEALTHCHECKS_PING_URL`, `SCOT_DATA_HUB`, `ATLAS_MCP_KEY`, `CLOUDFLARE_API_TOKEN`
(D1, Workers, R2 on both buckets; `osm/r2-s3-env.sh` derives S3 credentials from it), `CLOUDFLARE_ACCOUNT_ID`.

Cloudflare is on Workers Paid ($5/month). D1 is ~660 MB, over the free plan's 500 MB: switching Paid off needs a trim first.

## How it runs

Everything runs on GitHub Actions. To start a workflow, edit its run file under `runs/` and push to `main`. Results come
back on `results/*` branches.

| Workflow | Run file | What it does |
|---|---|---|
| `spike` | `runs/spike-<wave>.env` | Crawls a wave in shards, then merges. `PREHARVEST=1` harvests big catalogues once; `CONCAT=1` merges without regrouping. `SEEDS` takes several files. `PREVIOUS` names earlier waves whose passing curated records carry forward. Starts `collections` when its source wave merges |
| `remerge` | `runs/remerge.env` | Redoes the merge from an earlier run's shard artifacts (kept 7 days) |
| `collections` | `runs/collections.env` | One dataset per council for local plans; `spike-inspire` becomes `spike-europe` |
| `tag` | `runs/tag-<wave>.env` | Haiku 5.5 via the Batch API; skips tagged datasets; writes `COST.md`; refuses over `MAX_DATASETS` (200k, ~$18). `RETAG_CONCEPTS`, `RETAG_TITLE`. Resume with `BATCH_ID=...`; **clear `BATCH_ID` before reusing a file**. Always by hand |
| `sweep` | `runs/sweep.env`; nightly 03:23 UTC | Liveness sweep (below). `RETIRE_CAP` overrides the cap for one run. Pushing it on a day that already had its sweep writes a day of zeros to REPORT.md |
| `backup` | automatic | After every tag run and sweep |
| `tests` | automatic | On a push touching `atlas/`, `osm/`, `worker/`, `vocab/`, `tests/` or the pins. Seconds, no network |
| `pages` | automatic | **Runs the tests first; a failing test stops the publish.** Rebuilds the viewer from `runs/published.txt` with the sweep applied. After spike, tag, sweep, and a push of `published.txt` |
| `deploy-mcp` | automatic | Incremental D1 load by row hash (`results/mcp-deploy`), ~4 MB pieces, then a smoke test |
| `osm` | `runs/osm.env`; quarterly per `runs/osm-quarterly.env` | The hosted OSM copy (below). Also REST dispatch with `market` and `publish` |
| `files` | `runs/files.env`; monthly on the 3rd via `runs/files-monthly.env` | Hosted downloads (`vocab/files/*.yaml`); publishes its own refreshes |
| `curated-refresh` | `runs/curated-refresh.env`; quarterly, 15 Feb/May/Aug/Nov | Re-reads every curated endpoint's count, fields, geometry and licence text; results on `results/curated-refresh`. `ONLY=` for a trial (not published) |
| `mcp-check` / `mcp-ask` | `runs/mcp-check.env` / `runs/mcp-ask.jsonl` | Live test of the three tools Tobler uses / quick live MCP calls (results on `results/mcp-ask`) |
| `probe`, `eval-tags`, `check-key`, `osm-health` | own run files | Fetch URLs the workspace can't reach; tag quality; secret check; OSM rule and manifest ages |
| `peek` | `runs/peek.txt` | Looks inside remote zips and GeoTIFFs by range request (`atlas/peek.py`): a zip's listing, single members, a raster's layout, nodata and values at a few points. Text only, on `results/peek` (a folder per run). Added 2 Dec |
| `voice` | `runs/voice.env` | Copies Tobler's voice model (Kokoro-82M ONNX, two voices) from Hugging Face to `atlas-data/voice/<version>/` with a manifest; never overwrites a version's files; reads back with both Tobler origins. Report on `results/voice`. Added 2 Dec |

**Workspace notes**
- **Push-triggered workflows can start late** (2 Dec evening: mcp-ask and probe started 17 minutes after the push).
  To get a result sooner, dispatch by hand: `gh api -X POST repos/pushpingeo/ai-living-world-atlas/actions/workflows/<file>/dispatches -f ref=main`.
  Then both runs happen; harmless for mcp-ask, probe and voice.
- **probe writes the previous URL's body under a failed fetch** (round 76: NGA and TCEQ lines show the EEA page).
  Read the RESULT line, not the body, when it says 000. Fix in probe.yml when next touched.
- `mcp-ask` calls sometimes die in the TLS handshake after 120 s (2 of 4 on 2 Dec evening); rerun those lines.
- The workspace reaches GitHub, package registries and `*.arcgis.com` only. Everything else (Geofabrik, data.asktobler.com,
  government hosts) goes through `probe`. Hosts that refuse GitHub's runners too are listed in decisions.md (23 Nov).
- `gh api` REST works once the repo is attached with push access (read-only git access has no Actions API); GraphQL is
  blocked (use `gh api repos/.../issues` and `.../actions/workflows/<file>/dispatches`). The secrets list isn't readable.
- `bash .github/actions-fetch.sh` rebuilds the published data in /tmp/pub (~3 min). ~7 GB memory: read Europe and US in
  batches or with DuckDB.
- Local testing: Playwright with google-chrome for the viewer; `wrangler dev --local` with a local D1 for the Worker (load
  `python -m atlas.api_data` output into SQLite, copy over the file under `worker/.wrangler/state/v3/d1/`; any UUID as
  `database_id`; `ATLAS_KEY` in `worker/.dev.vars`).

**Tests and pins**
- `tests/test_publish.py` runs combine.py on 221 real datasets against `tests/golden/publish.json`. A meant change to a
  publish rule or vocab file: `UPDATE_GOLDEN=1 python -m pytest tests/test_publish.py`, read `git diff tests/golden`,
  commit both. `tests/fixtures/publish/WHY.json` says why each dataset is there; rebuild with
  `tests/make_publish_fixture.py`.
- Also: `test_sweep_retire.py`, `test_cells.py` (Python cell keys against the Worker's code, in node), `test_osm_kept_plan.py`,
  `test_curated_check.py` (curated ids and pins).
- Not covered: crawlers, tagging, viewer_data, api_data's SQL, the Worker's tools (live `mcp-check` only), 68 licence
  override rules with no fixture dataset, `atlas/peek.py` (tried by hand against a local range server).
- `constraints.txt` pins every Python package (3.12; `PIP_CONSTRAINT` in every workflow). wrangler `4.169.0`. A new
  package installs unpinned until added there.

## Current state (2 Dec)

| Wave | Datasets | Passing | Notes |
|---|---|---|---|
| `spike-europe` | 2.57M | 118.7k | data.europa.eu; 466k local plans in 1,849 council collections |
| `spike-us` | 453k | 70.8k | Descriptions sparse; federal works inferred public domain |
| `spike-canz` | 143k | 52.2k | |
| `spike-global` | 46.5k | 11.4k | Global backbones and public Living Atlas |
| `spike-gb` | ~40k | ~10.9k | First wave, most tuned |
| `spike-africa` | 17.6k | 8.7k | National-authority rule (trial, Africa only) |
| `spike-fill` | 5.1k | 463 | Best-in-class fill (NASA, USGS, Met Office...); last in publish order |
| `spike-emodnet` | 4.2k | 2.5k | First of the crawled waves in publish order |
| `spike-curated` | 269 | 266 | **Live 1 Dec.** One wave from 13 seed files; replaced the ten curated waves in `published.txt` (their run files and branches are kept). Third in publish order, after `spike-files` and `spike-osm`. Failing: the three EEA records (below) |
| `spike-files` | | | Hosted downloads: GEM (18), JNCC offshore MPAs, NSIP, EA permits and incidents, AU NPI, and 18 Scotland-wide Spatial Hub layers (ids in mcp-tools.md) |

- **Published: 264,984 datasets** (deploy-mcp 46754207075, 1 Dec 22:00 UTC). `mcp-check` and `mcp-ask` green after it;
  `fetch_features` checked live on the NL and AU packs. The viewer was not checked in a browser after this publish.
- **3 Dec: NL OSM release `2026-12-03` live on spec version 2** (new kinds, `minor-roads` group), Noord-Brabant
  carried from 27 Nov after an R2 upload error (fills on NL's next build). UK and AU are still spec version 1.
- **2 Dec night: Tobler's voice model is hosted** at `data.asktobler.com/voice/kokoro-82m-v1.0/` (92.9 MB in all, HF
  revision `1939ad2`, Apache 2.0); see mcp-tools.md.
- **2 Dec evening: Tobler's 2 Dec request (Eskdalemuir, Local Landscape Areas) fully answered**, logged in
  mcp-tools.md. Nothing published changed.
- **2 Dec: Tobler's CAP request is scoped, nothing built or hosted** (queue item 3d, Rob's calls 4 to 7; reply
  `docs/cap-data-reply-2026-12-02.md`). No spend. Nothing published changed.
- **The EEA is down for everyone** (probe round 73, 1 Dec): every sdi.eea.europa.eu address returns 503 with a
  "Temporary disruption to European Environment Agency online services" page. Earlier notes that it "times out from
  GitHub" were this outage. So the three EEA curated records (`2764f9d94e700980` habitats, `68cb5df76ffaecad` birds,
  `26326b863be227ce` CDDA) fail in spike-curated and are served from their passing copies in spike-global (same ids),
  without the curated `nation`/`completeness`. EMODnet's Natura 2000 (`2edf9cd303464f05`) is the working fallback.
- Tagging spend to date **$30.32** (1 Dec: sweep re-tags $0.04, curated tags under a cent); about $0.09 per 1,000 datasets at batch rates.
- OSM copy: UK release `2026-11-29` (with B roads), NL `2026-11-27` (no B roads until 2 Feb; Rob's call), AU `2026-11-30`.
  All three are in `runs/osm-quarterly.env`. US on hold (Rob). Resetting `runs/osm.env` to `PUBLISH=no` after a publish
  starts a dry build: cancel it, or reset it in the next push that changes the market.
- Liveness (2 Dec): 578k endpoints, all checked at least once (first full pass done 20 Nov; a sweep line every day
  16 Nov-2 Dec). Resolving 98.0%. **First retirements: 47 on 2 Dec**, all real: 21 dados.gov.pt (timeouts), 7 Tulare
  County (DNS gone), token-required, "service not found" and "not started" services in the US and Canada, one layer
  gone from ARPA Veneto. Nothing curated, hosted or slow-but-alive retired: GEM (42 hosted endpoints), Overture's S3
  folder, the Petroleum Authority of Uganda (18, `fetch_features` 29 s but returns), ANPG and HES all ok. Of the three
  expected: Rutgers and gis1.mgipu.hr answer again (ok); Cook County fails but answered on 20 Nov, so its run restarted
  (first fail 26 Nov; retires ~10 Dec if it stays down). `mcp-check` green after the retirements (2 Dec 12:10).
- **2 Dec sweep run red: curated not answering 14 (was 4).** 12 are TCEQ's two addresses on six records
  (gisweb.tceq.texas.gov and www.tceq.texas.gov: DNS failed, new today), plus GBRMPA's hub page (404, new) and
  LandMark's data page (404 since 19 Nov). The **dead man's switch ping failed** on 2 Dec ("ping failed" after 5
  retries; the secret is present).
- Record ids, keywords and fields for every curated record: `docs/mcp-tools.md`.

## Due

| When | Check |
|---|---|
| 3 Dec | Sweep log: the ping step says "pinged (ok)". **healthchecks.io answers from the runners** (round 76: hc-ping.com 200), so if it fails again the URL in the secret is the likely fault (Rob). 2 Dec: the secret was found but the ping failed after 5 retries. If it fails again, check the URL in the secret (Rob) and whether healthchecks.io answers from the runners (probe) |
| 3 Dec | REPORT.md top: curated not answering. TCEQ in round 76 (2 Dec 18:49): www.tceq.texas.gov failed at once, gisweb timed out at 60 s. If it still fails, if it's gone for good, find where TCEQ moved the capture zones. GBRMPA hub (404, new 2 Dec) and LandMark (404 since 19 Nov): repoint or drop the landing pages |
| 3 Dec+ | **EEA still down** (probe round 76, 2 Dec 18:49: every sdi.eea.europa.eu address 503, same notice). Round 76's first five lines are the EEA ones: rerun probe until they answer, then read the folder listings for sizes (Rob's call 2) and rerun spike-curated (bump `RUN`) |
| 3 Dec+ | **NGA unreachable** from the runners (round 76: msi.nga.mil timed out, no answer). Retry in the next probe round; read the World Port Index terms when it answers (Rob's call 7) |
| 2 Dec | Carried over, not done 1 Dec: Victoria EPA priority sites WFS stays off the curated list; UK `2026-11-29` B-road count |
| 3 Dec | First monthly files refresh: EA files, NSIP and the 18 Spatial Hub layers through `SCOT_DATA_HUB`. Check all 23 converted, counts near 30 Nov's, and the "source fields" lines show no new personal fields. watch.py fails the sweep if any file passes 38 days |
| 4 Dec+ | Nottingham's planning layers moved (polygons layer 82 is now 91; `fetch_features` HTTP 400 on 3 Dec). The sweep should mark them missing; recrawl or repoint. Northumberland's "IDOX Planning Apps" extent reaches Nottingham (bad features): it shows up in Midlands searches |
| ~10 Dec | gis12.cookcountyil.gov (130 endpoints) retires if it stays down |
| 9-13 Dec | 1,000-2,100 retirements a night projected: under the 3,000 cap, but look at the first big night |
| 4 Dec+ | OSM spec v2 publishes: UK, AU, and NL again for Noord-Brabant, one a day, each Rob's go |
| 1-4 Feb 2027 | Quarterly OSM builds (uk, nl, au; us once added) |

## The queue

In order. Pick from the top unless Rob says otherwise.

1. **Checks that fail a run.** Built 29 Nov: `atlas/watch.py`, run by the sweep (see "Components"). Left to do:
   - **Dead man's switch**: the secret is now on the right repo (1 Dec), but the 2 Dec ping failed (see "Due").
   - **Exempt curated records from the junk-title rule** (1 Dec): `JUNK_TITLE` in quality.py failed a curated record
     whose title said "copy of". Curated titles are hand-written; skip the rule for `discovered_via == "curated"`. It
     changes the publish golden file, so update that in the same commit.
   - **Record a snippet of the response body on a host-down** in the sweep, so REPORT.md can tell "refusing us" from
     "down for everyone" (the EEA's notice page, 1 Dec).
   - `osm.yml` still hides two failures with `|| true` (record.py, line 261; saving the kept plan, line 268). Quarterly,
     so low risk; fix at the next osm change and make the publish report say if either failed.
   - Then **a week or two unattended**, watching; that blocks new waves, not the items below.
2. ~~**Small jobs from Rob's calls**~~ done 29 Nov (decisions.md).
3. ~~**Curated records as one tier**~~ **live 1 Dec** (decisions.md, 1 Dec): register, carry-forward, Tobler's 22
   sources, the NL pack (3b) and the AU pack (3c) all published and checked live. Left:
   - The three EEA records pass once the EEA answers: rerun spike-curated then (see "Due").
   - Repoint the CDDA record to EEA's current public release (version 23, Aug 2025; today 18 and 21, small-scale
     viewing layer). Check the new service from the runners first (probe), once the EEA is back.
   - `curated-refresh`: the EEA's six endpoints time out for it; same outage. Look again when it's back.
   - This is also the atlas's half of Rob's per-country topic idea (see "Ideas").
   - AU pack gaps: SA heritage (Rob's call 3), NT/ACT heritage, QLD/SA bushfire, national TECs, flood.
3a. **The gate's gaps, to curate** (`docs/gate-gaps-reply-2026-11-29.md`): landscape character (3 nations), Local
   Nature Reserves (3), conservation areas England (HE) and Wales, Peatlands of Wales (NRW, OGL, not in the atlas yet),
   national trails. Add as a 14th seed file to `runs/spike-curated.env` and bump `RUN`. Then Rob's calls.
3d. **Data for Tobler's CAP skill** (Tobler, 1 Dec night; reply `docs/cap-data-reply-2026-12-02.md`; contract note
   2 Dec). Scoped and reported, nothing built or hosted. Left, each waiting on one of Rob's calls 4 to 7:
   - **OSM kinds**: spec version 2 copied 2 Dec night (see 3e). Left: dry build NL and compare sizes with the
     reply's estimates, then publish uk, nl, au on separate days.
   - **Coverage slice** (Zenodo 21594337): copy `combined/{2G,3G,4G}/{ISO3}_*_2024_v1.tif` out of the zips by range
     (members are stored uncompressed; `atlas/peek.py` has the reader) to `atlas-data/coverage/2024/`, one values
     record, `sample.method: cog`. Ask the authors what the GSMA attribution wording is. Put in the record's notes:
     the uncertainty bands are the mean shifted by a constant per technology, and the UK has no 4G label.
   - **Travel time** (figshare 7638134): convert ports 1 to 5 and cities 11 and 12 to COGs (nodata 65535 isn't set in
     the source), two values records. Layer 10 has a nodata cell on land at Linlithgow: leave it out.
   - **World lists**: OurAirports (scheduled only, 4,337 rows) and the World Port Index (3,809) through the `files`
     route or as files Tobler ships. Read NGA's terms first (see "Due").
3e. **Rob's yeses of 2 Dec night, in this order:** (i) the OSM kinds. **Done 2 Dec night:** Tobler's spec version 2
   (`8e0e91b`) copied into `osm/spec.json`; build.py and the manifest needed no change (they take groups from the
   spec; a test extract built all seven files); record.py's wording updated; contract note live in mcp-tools.md.
   **NL published 3 Dec** (release `2026-12-03`; Noord-Brabant carried; decisions.md 3 Dec). **Next:** publish uk
   and au on separate days, and rebuild NL once more to fill Noord-Brabant (each `PUBLISH=yes` is Rob's go; note
   each in mcp-tools.md). Until a market is rebuilt its live release is spec version 1 (no masts, ports,
   police, fire or minor roads in it). (ii) The four
   small files (NNN, BRO soil, provincial landscape policy, SA heritage). (iii) Coverage, world, 2024, 2G/3G/4G
   `combined`, by range from the Zenodo zips. (iv) Travel time, seven COGs. (v) OurAirports. Then 3d's notes still apply.
3f. **Planning applications and marine licences** (Rob, 3 Dec, from a Tobler user: "is anything going on in the vicinity",
   onshore and offshore). Scan in the project doc `claude/planning-and-permits-scan-2026-12-03.md`; probe round 78 and an
   mcp-ask on 3 Dec. Nothing published changed. Facts: `find_datasets` with `concept: "planning-application"` already
   finds the crawled council layers (Nottingham, Canberra checked live); `fetch_features` works on Spelthorne and the ACT.
   No national England source (planning.data.gov.uk's `planning-application` returns count 0). Left, each on a Rob's call
   (3 and 4 below): **(a) MMO marine licence records**, curated, on the MMO's own ArcGIS Online services
   `MCMS_Data_CaseStatus_{SUBMITTED,COMPLETED,VARIATION_REQUESTED}_{Polygon,Polyline,Multipoint}` (org
   `JJzESW51TqeY9uat`; data edited 19 Feb 2026; OGL with MMO acknowledgement per its data.gov.uk records; `orgname` holds
   organisations in the rows read; native CRS 3035). Write them as `kind: record` for clean titles, concept
   `marine-activity`, licence rule by host and service name. Not `MCMS_Data` (frozen 2019), not `Marine_Licence_Applications`
   (1 feature), not the exemptions feed (`TEST_` layer with `ApplicantName`). **(b) Spatial Hub planning applications,
   Scotland** (OGL, all 34 authorities daily, `sh_plnapp:pub_plnapppnt` / `pub_plnapppol`, 403 without the key) through
   `files` with a weekly refresh. First run with safe fields only; read the "source fields" lines for applicant names.
   Also: NRW marine licences (type name `inspire-nrw:MarineLicences` is wrong; find the real one), London Datahub (licence
   unknown), Kingfisher (ask Seafish for a feed and terms).
4. **Ranking** (Rob's pick for the next build, 30 Nov). Built 30 Nov, offline: `atlas/trust.py` (automatic trusted
   rule and best-in-class matching; `tests/test_trust.py`; `python -m atlas.trust /tmp/pub/datasets.parquet` prints the
   counts) and `vocab/best_in_class.yaml` with each body's hosts and organisations. Planned contract note in
   `docs/mcp-tools.md` (30 Nov). Left: licence classes (`docs/trusted-services-design.md` (d)); wire trust and licence
   class into combine.py and api_data (new D1 columns: full reload; the curated run is done, so this is unblocked); the
   Worker's ranking (curated first for their concepts, then best in class, then the trusted boost), `trusted_only`,
   `exclude_licence_class`; check the three cases below with `debug: true`; mark the contract note live. Original
   item: the automatic trusted rule, `best_in_class` boost and flag (`vocab/best_in_class.yaml`), and publisher
   registry stage 2, and **lookup by service address** (Tobler, 26 Nov: `find_datasets({url})` or `get_dataset` by
   address, service or layer, with or without the layer number; needs an address table in D1) (`publisher_id`, `trusted`, `hosted_by`, `publisher_credit`, `trusted_only`, licence classes) in one
   contract note and one full reload. GIBS descriptions via CMR first. Curated records should lead their concept
   searches (today Natura 2000 NL is 18th near Nijkerk, NFHL not in Houston's top 20, the OSM copy 9th for roads).
   Then retire publisher issues #2-#13.
5. **Detail files to R2**: ends the Worker's reliance on the viewer's layout on Pages, and Pages' 1 GB cap (site ~203 MB).
   Contract change. Fits with Tobler's own move off Pages (its work package H).
6. **STAC and registries** (`docs/stac-and-registries-scope.md`): CORS probe on ~20 AWS buckets first, then a STAC
   wave at collection level, the AWS registry core set, Source Cooperative, and a static STAC catalogue of our hosted data.
7. **OSM copy**: UK, NL and AU live (AU 30 Nov); US when Rob lifts the hold. In osm.yml, swap the
   in-job 15/30-minute waits for a retry job on a fresh runner (refusals are per runner), with the `|| true` fixes in item 1.
8. **Later, roughly in order**: US data.gov and Hub joins (real licences and descriptions); pollution follow-ups (EU
   industrial emissions register via probe, BRO soil decisions); other US states' wellhead layers; Africa (judge the
   authority rule, domain discovery for Nigeria and Tanzania); `data_date` for crawled ArcGIS layers from `editingInfo`;
   footprints for offshore ranking; WMTS/WCS data checks; trim credit strings used as publisher names; new concepts
   (landscape-character-area, habitat-network, great-crested-newt-risk-zones, wildfire/earthquake/volcano); values
   follow-ups (World Bank shipping density as a COG on R2, Rob's yes 29 Nov; LINZ 1 m, German states, Flanders); add UK pack records to mcp-check; Safari and Firefox viewer check.

**Housekeeping, any time:** bump Node 20 actions (checkout@v4 and friends; the runners now warn on every job).

**Settled 29 Nov, for reference:** NRW incidents skipped; national-authority rule stays Africa-only; Source Cooperative
republishing after launch; name index parked; requester-pays AWS datasets listed and flagged.

## Rob's calls (open)

1. **Host the EEA's Natura 2000 and CDDA downloads** (CC BY 4.0) as the European default. Size them first; waits on the
   EEA, whose whole site is down (round 76, 2 Dec 18:49). EMODnet's Natura 2000 is the fallback; CDDA has none.
2. **Eskdalemuir circles** (mostly the Tobler chat's): does Tobler draw them, and show 15 km as proposed.

3. **MMO marine licence records** (queue 3f(a)): add about 9 curated records, rerun spike-curated (publishes) and a tag
   run under a cent.
4. **Scotland's planning applications** (queue 3f(b)): use the Spatial Hub key for them, and how often to refresh (weekly
   suggested; monthly is too stale for "what's going on now").
**Answered 2 Dec night (Rob), now in the queue as item 3e:** host the three Dutch downloads and SA heritage (files
route, monthly); minor roads, all five classes, as their own `minor-roads` group, **built now, not in February**;
mobile coverage for **the whole world** (4.27 GB); travel time (ports 1 to 5, cities 11 and 12); the world lists
(OurAirports now, the World Port Index once NGA's terms are read).

Answered 1 Dec: go on tagging and publishing the curated tier (done). Put new ones to Rob as a batch of select-one questions.

## Ideas (not in the queue yet)

- **Per-country topic sources (Rob, 29 Nov).** Every country gets a default set of atlas services for each of Tobler's
  topics and checks (biodiversity, heritage, material assets...), proposed by the model and checked by rules, and Tobler
  users can swap services in and out. Needs a joint design with the Tobler chat; depends on ranking (item 4) and the
  curated register (item 3, done). Thinking so far in decisions.md, 29 Nov.

## Watch out

- **The MCP Worker reads dataset details from the viewer's files on Pages** (`data/dz/xxx.json.gz`). A change to the
  viewer's data layout is a contract change. Run `mcp-check` after any publishing change.
- **A vocab or publish-rule change can stop the publish** (pages runs the tests first). See "Tests and pins".
- **A curated record that fails its check is left out of the publish, silently.** Publishing reads only passing records
  from each wave, and the first wave holding a dataset wins; a failing curated copy falls back to a crawled copy with
  the same id if there is one, and otherwise the record is gone. After any spike-curated run, run
  `python -m atlas.curated_check --datasets <its datasets.parquet> <the seeds>` and read every FAILING line before
  touching `published.txt`.
- **A curated title can fail the junk-title rule** ("test", "draft", "sample", "copy of", "backup"...) until queue
  item 1's exemption is in. A record that is "unchecked" with a high score and still failing: look at `q_flags` in
  layers.parquet.
- **A 503 from a host isn't proof it refuses GitHub.** Read the body (probe keeps the first 200 KB): the EEA's was a
  public outage notice, and NGA's (2 Dec) a maintenance page with a working download link on it.
- **The OSM copy's files are read by Tobler's page directly**: layout and manifest are as binding as the tool fields.
  The manifest goes up last; never overwrite a release's files.
- **Tobler's reader takes every feature of a group inside its box, up to 20,000** (`MAX_PER_GROUP`). A dense new kind
  in an existing group breaks the kinds already there: size a kind by features in a 40 km box, not by file size (2 Dec).
- **`[skip ci]` counts only on the newest commit of a push.** Push the `runs/osm.env` reset to PUBLISH=no on its own,
  or a dry build starts (3 Dec).
- **Geofabrik refuses some runner addresses.** A refused plan job plans from the kept plan on results/osm; a refused whole
  job: rerun it (`POST .../actions/runs/<id>/rerun-failed-jobs`, or `POST .../actions/jobs/<job id>/rerun` for a job that
  "succeeded" with extracts left out), don't wait. Refusal is all-or-nothing per runner: the in-job 15/30-minute waits
  have never rescued an extract. Don't run builds back to back.
- **GitHub starts scheduled runs late** (2.5 hours on 1 Dec, 9 on 28 Nov) and **once stopped serving the repo** (28 Nov
  18:37: jobs failed at checkout, no overnight runs). A late second slot the same day skips the sweep but still reruns
  pages and deploy-mcp, which then report "0 to write": that is correct.
- **ArcGIS Online search seeds** must be bracketed (`(query) type:... access:public`), or `OR` matches most of AGOL.
- **ArcGIS Online shared hosts** (services2.arcgis.com...) are judged per organisation in the sweep (`host_key`).
- **A curated host down on a spike run** doesn't drop the record if it passed on the wave's last run or in a `PREVIOUS`
  wave (`carried`, 29 Nov). A new record whose host is down still fails: rerun before the publish settles.
- **Cell keys are written twice** (`atlas/api_data.py` `cell_keys`, Worker `cellSelect`); `test_cells.py` checks they
  match. Bump `CELLS_VERSION` if keys change (forces a full reload). Keep the Worker's "spatial index" and "tools"
  heading comments; the test finds the block by them.
- **Every SQL statement on one line**: the deploy cuts load files at lines ending in ";".
- **Actions run 20 jobs at once** on the free plan; a 20-shard wave queues the sweep behind it.

## Components (reference)

**Liveness sweep** (`atlas/sweep.py`). Up to 45k services a night, curated first and every night; others resolving every
7 days, failing every 3, retired every 28. One visit per service: metadata plus one small data request on a rotating
layer. Retires after 3 failed checks over 14+ days (30 if the host was down); retired endpoints come back if they answer.
Over `RETIRE_CAP` (3,000) in one run: none retire, REPORT.md says "Retirements held", the run fails. **Curated records
are never retired**; REPORT.md's top lists curated endpoints not answering, so read that line first. A curated layer gone
from its service is "missing" at once; OGC layers match by `#name`; a curated OGC endpoint given as the bare service matches by `info.type_name` or the layer in its `sample_url`. To repoint a moved curated layer: change its URLs in
the seed, pin its old id in `vocab/record_ids.yaml`, bump `runs/spike-curated.env`. Text edits are re-tagged in the same run
(over 50k in a night is treated as a bug). combine.py applies the state at publish: retired out, failing marked.
`manual_check` endpoints (FEMA, TCEQ) are left out.

**Checks on the results** (`atlas/watch.py`, `tests/test_watch.py`; 29 Nov). Runs in the sweep after `osm/health.py
--json`, before results/liveness is published. Writes "## Checks" at the top of REPORT.md and, if a rule fails,
`ALERTS`; the workflow's last step fails on it (and on `RETIRE_HELD`), so GitHub emails Rob. pages and backup still run.
Fail rules: a UTC day with no sweep line in history.csv; resolving under 97% or down 0.5 points since the last run that
checked something; curated not answering or due to retire, when the count rises (a standing one is a note, so a known
problem doesn't make every night red); OSM lifecycle rule under 200 days, a manifest over 100 days or its files over
170; a monthly-refreshed file over 38 days old; the nightly re-tag batch erroring (`RETAG_FAILED`). Notes only:
services cut at the time limit, a night with 1,000+ retirements, an unreadable manifest or lifecycle rule. Thresholds
are constants at the top of watch.py.

**Curated refresh** (`atlas/curated_refresh.py`, `tests/test_curated_refresh.py`; 29 Nov). Quarterly. Reads each curated
endpoint (ArcGIS layer JSON and a count query, the ArcGIS Online item's licence when on arcgis.com; WFS capabilities,
DescribeFeatureType and resultType=hits; WMS/WMTS/WCS capabilities; OGC API collection, queryables, numberMatched).
Landing pages, downloads, APIs, hosted files and robots.txt-barred hosts (FEMA, TCEQ, World Bank) aren't read. Compares
with the last snapshot; fails the run on a field gone, a count to zero, a geometry change or a licence text change (the
new snapshot is published first, so an alert fires once). A failed read keeps the last licence reading. Read a licence
change by hand and update `vocab/licence_overrides.yaml` if the terms changed. The register's `licence_read` comes from
its snapshot; watch.py fails the sweep if the last refresh is over 100 days old.

**Dead man's switch** (healthchecks.io, 29 Nov). The sweep's "Ping the dead man's switch" step pings the URL in the
`HEALTHCHECKS_PING_URL` secret when it published the state, and `<url>/fail` when it didn't; never the URL in the log.
healthchecks.io emails Rob if no ping arrives in period + grace. Setup (Rob): free account, check named
`atlas sweep`, period 1 day, grace 12 hours, email on; the ping URL in **this repo's** Actions secret
`HEALTHCHECKS_PING_URL`. Only the sweep job pings: a slot skipped because today's sweep already ran doesn't.

**Spatial index.** `find_datasets` reads `ds_cell` (quadtree keys: home+cell, concept+home+cell). Area and concept
searches rank and fold slim rows in the Worker, then read full rows for the kept 100. Large areas without a concept fall
back to the 60k best-scored datasets (`matches_capped`). Text (FTS) and `include_other_countries` use the old paths; a
text search needs an area. National publishers outside the area's country are left out (`home`,
`vocab/country_areas.geojson`). `debug: true` shows `rows_read`. Full reload: ~338 MB SQL, ~8 min.

**Curated records.** Seeds in `vocab/seeds/*.yaml`, crawled together by `runs/spike-curated.env` (to add a seed file:
append it to `SEEDS`, bump `RUN`); ids fixed (`record_id` in atlas/datasets.py; pins in `vocab/record_ids.yaml`);
register on results/spike-curated (`curated-register.csv`); licences and attribution in
`vocab/licence_overrides.yaml`; hand fixes in `vocab/concept_overrides.yaml` and
`vocab/publisher_type_overrides.yaml`. Endpoint info carries `nation`, `completeness`, `completeness_note`; WFS records
carry `info.type_name`; `info.access: "restricted"` marks data that exists but isn't published. Licences:
`licences.recognise` counts licences given as URLs; NC/ND never open; "unknown" stays unknown. New records need a tag
run (`runs/tag-curated.env`, bump `RUN`; only the untagged are sent).

**Hosted files** (`atlas/files.py`, `vocab/files/*.yaml`, wave `spike-files`). A `source_url` may say `${SCOT_DATA_HUB}`: the
workflow fills it from that secret at download time (Rob's Spatial Hub API key, added 29 Nov; personal to his account, so
for downloads only, never for Tobler's live requests, and never write the filled-in URL anywhere). To add another secret,
add it to the step's `env` and to the fill pattern in files.yml. To refresh GEM: put the file in a folder,
update `source`/`release`/`citation`, `python -m atlas.files --source-dir DIR vocab/files/<id>.yaml`, bump
`runs/spike-files.env`. Keep-lists (`columns`) drop personal fields: a new source goes out first with safe fields only,
and the run log's "source fields" lines (names, never values) show what else it has before choosing. `FULL ` probe lines keep a small download whole; never on files
with personal data. NPI updates yearly (by 31 March): refresh each April.

**OSM copy** (`osm/`; design in the project doc `claude/osm-copy-design.md`). The atlas owns the bucket, build, refresh,
licence and records; Tobler owns kinds and tags (`catalogue/osm-snapshot.json`) and its reader. `plan.py` picks the
smallest Geofabrik extracts; `kept_plan.py` reuses the last good plan; `build.py` streams to FlatGeobuf and GeoParquet
per group (peak ~1.3 GB for a 418 MB extract); `publish.py` writes manifest and report; `record.py` the record;
`check_spec.py` stops the build if `osm/spec.json` differs from Tobler's file (to take a Tobler change: copy kinds, groups,
keep_tags and version; keep `markets`). Kinds apply to every market. Publishing uploads to `osm/<release>/<extract>/`,
then the manifest `osm/<market>.json`, commits `vocab/seeds/osm.yaml`, and reruns spike-osm, pages and deploy-mcp. A
failed extract keeps its last entry (`carried`) if under 100 days old (`CARRY_DAYS`). R2 lifecycle rule deletes
`osm/20*` after 200 days (confirmed 29 Nov); `osm/health.py` warns if the rule is under 200 days, a manifest over 100
days old or its files over 170. Records `osm-copy-<market>`, ODbL 1.0. US: expect 54 extracts once the regional bundles
are skipped; 6 shards is fine.

**Values at a point** (capability `sample`; `atlas/sampling.py`, `vocab/sample_rules.yaml`; the records are in
spike-curated, seed `values.yaml`). Add false-positive image services to `never` in sample_rules.yaml. GEBCO's OPeNDAP
at CEDA is slow, sometimes 403.

**Search for Tobler.** `find_datasets` returns `geometry` (point/line/polygon where known) and filters by it (unknowns
kept). A new D1 column forces a full reload (`__schema__` in rows.json). `parts get` streams part by part with a column
list.
