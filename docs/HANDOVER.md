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
  decided; put run-by-run detail in decisions.md, not here. Keep this file under about 20 KB.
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
2. **Curated records**: ~250 hand-picked records on each body's own service (UK packs, US/NL/AU pollution, screening
   zones, values). Fixed ids; what Tobler's checks point at.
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
| `spike` | `runs/spike-<wave>.env` | Crawls a wave in shards, then merges. `PREHARVEST=1` harvests big catalogues once; `CONCAT=1` merges without regrouping. `SEEDS` takes several files. Starts `collections` when its source wave merges |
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
| `peek` | `runs/peek.txt` | Looks inside remote zips and GeoTIFFs by range request (`atlas/peek.py`): listings, one member, layout, nodata, values at a few points. Text only, on `results/peek` (a folder per run) |

**Workspace notes**
- The workspace reaches GitHub, package registries and `*.arcgis.com` only. Everything else (Geofabrik, data.asktobler.com,
  government hosts) goes through `probe`. Hosts that refuse GitHub's runners too are listed in decisions.md (23 Nov).
- `gh api` REST works; GraphQL is blocked (use `gh api repos/.../issues` and `.../actions/workflows/<file>/dispatches`).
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
- Also: `test_sweep_retire.py`, `test_cells.py` (Python cell keys against the Worker's code, in node), `test_osm_kept_plan.py`.
- Not covered: crawlers, tagging, viewer_data, api_data's SQL, the Worker's tools (live `mcp-check` only), 68 licence
  override rules with no fixture dataset.
- `constraints.txt` pins every Python package (3.12; `PIP_CONSTRAINT` in every workflow). wrangler `4.169.0`. A new
  package installs unpinned until added there.

## Current state (30 Nov; see the two notes below for 1 and 2 Dec)

- **1 Dec: the curated tier is live** (decisions.md, 2026-12-01): `spike-curated` replaced the ten curated waves in
  `published.txt`, 264,984 datasets, live checks green. The table, the 1 Dec rows under "Due" and queue items 3, 3b and
  3c below were written before that run and still describe it as to do: read them with decisions.md.
- **2 Dec: Tobler's CAP request is scoped** (queue item 3d, Rob's calls 4 to 7). Nothing built or hosted.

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
| Curated (11 waves) | ~250 | ~250 | `ukprotected` 24, `ukpack` 45, `ukground` 17, `ukpollution` 6, `ukwaterpeat` 13, `uscontamination` 21, `nlpollution` 7, `aupollution` 9, `zones` 11, `values` 40, `osm` 2; `nl-pack` 25 and `au-pack` 29 seeded 30 Nov, live with the merged run |
| `spike-files` | | | Hosted downloads: GEM (18), JNCC offshore MPAs, NSIP, EA permits and incidents, AU NPI, and 18 Scotland-wide Spatial Hub layers (Local Landscape Areas, conservation areas, green belt, core paths, LNCS, AQMAs, contaminated land, smoke control, TPOs, Article 4, vacant and derelict, housing and employment land, town centres, country parks, renewable energy sites; ids in mcp-tools.md) |

- Tagging spend to date **$30.28** (30 Nov's file tags under a cent); about $0.09 per 1,000 datasets at batch rates.
- OSM copy: UK release `2026-11-29` (with B roads), NL `2026-11-27` (no B roads until 2 Feb; Rob's call), **AU `2026-11-30`**
  (published 30 Nov 10:05, run 46394741159, Rob's go: 14 of 14, 5.71M features, 3.5 GB, data as of 29 Nov; record
  `osm-copy-au` `3c927c4124dbf7f1`, tagged under a cent; manifest, range reads and `get_dataset` checked live). All three
  are in `runs/osm-quarterly.env`. US on hold (Rob). The AU dry build needed a third runner (shard 0 refused twice).
  Resetting `runs/osm.env` to `PUBLISH=no` after a publish starts a dry build: cancel it, or reset it in the next push
  that changes the market (30 Nov: cancelled, results/osm's AU report restored from the publish run).
- Liveness: 578k endpoints; resolving 98.4% on 30 Nov (97.9% on 28 Nov). Nothing has retired yet. Curated not
  answering: 4, all landing pages the merged curated run repoints.
- Record ids, keywords and fields for every curated record: `docs/mcp-tools.md`.

## Due

| When | Check |
|---|---|
| 1 Dec | Sweep log: the ping step says "pinged (ok)" (Rob re-saving `HEALTHCHECKS_PING_URL`, 30 Nov; on 30 Nov it arrived empty). healthchecks.io shows `atlas sweep` green. REPORT.md "## Checks": no re-tag failure (fixed 30 Nov) |
| 1 Dec | Victoria EPA priority sites WFS answered on 30 Nov; confirm it stays off the curated list |
| 1 Dec morning | **Run spike-curated** if the 1 Dec sweep is clean (Rob, 30 Nov: after that sweep). Preflight passed 30 Nov; queue item 3 has the run file and five steps |
| 1 Dec | UK `2026-11-29`: a B-road count (range reads done in probe round 61) |
| ~2 Dec | First retirements (~47). Expected real ones: oceandata.rad.rutgers.edu, gis1.mgipu.hr, gis12.cookcountyil.gov. No curated endpoint listed as due |
| 3 Dec | First monthly files refresh: EA files, NSIP and the 18 Spatial Hub layers through `SCOT_DATA_HUB`. Check all 23 converted, counts near 30 Nov's, and the "source fields" lines show no new personal fields. watch.py fails the sweep if any file passes 38 days |
| 9-13 Dec | 1,000-2,100 retirements a night projected: under the 3,000 cap, but look at the first big night |
| 1-4 Feb 2027 | Quarterly OSM builds (uk, nl, au; us once added) |

## The queue

In order. Pick from the top unless Rob says otherwise.

1. **Checks that fail a run.** Built 29 Nov: `atlas/watch.py`, run by the sweep (see "Components"). First run 30 Nov
   caught a real bug (the re-tag crash, fixed). Left to do:
   - **Dead man's switch** (Rob chose healthchecks.io, 29 Nov): the sweep's ping step is in place and does nothing
     until the `HEALTHCHECKS_PING_URL` secret is set. On 30 Nov it reached the step empty ("not pinging"), so it
     isn't saved under that name; Rob is re-saving it (30 Nov). Check the 1 Dec log.
   - `osm.yml` still hides two failures with `|| true` (record.py, line 261; saving the kept plan, line 268). Quarterly,
     so low risk; fix at the next osm change and make the publish report say if either failed.
   - Then **a week or two unattended**, watching; that blocks new waves, not the items below.
2. ~~**Small jobs from Rob's calls**~~ done 29 Nov (decisions.md): terms read, BGS artificial ground record (not open,
   point checks only), Scotland's Local Landscape Areas hosted from the Spatial Hub, FEMA/TCEQ noted. Live-checked.
3. **Curated records as one tier** (Rob's yes to both calls, 29 Nov). Built 29 Nov: register
   (`atlas/curated_register.py`), carry-forward (`atlas.spike.carry_curated`), the 22 Tobler sources
   (`vocab/seeds/tobler-sources.yaml`, ids pinned), four landing pages repointed, spike.yml ready (`PREVIOUS`, register
   step). Left, in order:
   - **The merged run, 1 Dec morning if that night's sweep is clean (Rob, 30 Nov).** Preflight done 30 Nov evening
     (offline, `atlas/curated_check.py`): the 13 seeds give 269 records (with the AU pack, added 30 Nov evening), every one with an id, no duplicates; all 193
     records of the ten old waves keep their ids (`docs/curated-register-2026-11-29.csv`; its 17 global/fill rows stay in
     spike-global and spike-fill); pins hold; the 25 nl-pack ids match the reply; the AU pack's 28 pinned crawled ids hold; the ten `PREVIOUS` branches exist;
     tests pass (`tests/test_curated_check.py` now guards the ids). Steps:
     1. Create `runs/spike-curated.env` and push (starts the run):
        ```
        # Curated records as one tier (queue item 3): the ten curated waves, Tobler's 22 sources, the NL and AU packs. 1 Dec 2026.
        NAME=curated
        COUNTRIES=
        SEEDS="vocab/seeds/uk-protected.yaml vocab/seeds/uk-pack.yaml vocab/seeds/uk-ground.yaml vocab/seeds/uk-pollution.yaml vocab/seeds/uk-water-peat.yaml vocab/seeds/us-contamination.yaml vocab/seeds/nl-pollution.yaml vocab/seeds/au-pollution.yaml vocab/seeds/screening-zones.yaml vocab/seeds/values.yaml vocab/seeds/tobler-sources.yaml vocab/seeds/nl-pack.yaml vocab/seeds/au-pack.yaml"
        MINUTES=40
        SHARDS=1
        PREVIOUS="spike-ukprotected spike-ukpack spike-ukground spike-ukpollution spike-ukwaterpeat spike-uscontamination spike-nlpollution spike-aupollution spike-zones spike-values"
        RUN=1
        ```
     2. On results/spike-curated: `python -m atlas.parts get FETCH_HEAD datasets /tmp/c.parquet`, then
        `python -m atlas.curated_check --datasets /tmp/c.parquet <the 13 seeds>`: no MISSING or FAILING (a FAILING new
        record whose host was down: rerun, bumping `RUN`). Also run.log's "carried" and "stored CRS read" lines, and
        curated-register.csv.
     3. **Tag the new records** (missing from the plan before 30 Nov): `runs/tag-curated.env` with `SOURCE=curated`,
        `ONLY_PASSING=1`, `RUN=1`. Old records keep their tags (tags join on the fixed ids, from every tags-* branch);
        only the untagged are sent (the NL pack and GBRMP zoning; the 22 Tobler sources and 28 AU records were crawled and tagged already): under a cent.
     4. In `runs/published.txt` replace the ten lines (`spike-values` to `spike-zones`) with one `spike-curated`, after
        `spike-osm`; that publishes (pages, then deploy-mcp).
     5. `mcp-check`, and `mcp-ask` `get_dataset` on two of the 22 (e.g. `4d4f3f1290943689`, `2764f9d94e700980`). Keep the
        old run files and branches (never delete branches).
   - ~~Licence reads for the 22; nation and completeness~~ done 29 Nov 14:00 (decisions.md). Two notes for Tobler in
     mcp-tools.md (Round 5 PDAs are view only; UNEP-WCMC's three are non-commercial).
   - In the merged run's log, look for "curated layers' stored CRS read: N" (N should be about the number of curated
     ArcGIS and WFS endpoints), then `mcp-ask` `get_dataset` on `a9cad137cd6e2466`: `details.native_crs` "EPSG:27700".
   - Repoint the CDDA record to EEA's current public release (23; today 18 and 21, small-scale viewing layer), after
     the merged run. Check the new service from the runners first (probe).
   - ~~A refresh rule~~ built 29 Nov: `curated-refresh` (see "Components"). Baseline on results/curated-refresh.
     Left: the EEA's six endpoints time out for it (even at 120 s); compare with what the sweep gets from them.
   - This is also the atlas's half of Rob's per-country topic idea (see "Ideas").
3b. **Netherlands data pack** (Tobler, 30 Nov; reply `docs/nl-data-pack-reply-2026-11-30.md`): 25 records in
   `vocab/seeds/nl-pack.yaml` (keyword `nl-pack`), ids fixed, live with the merged curated run. After it: `mcp-ask`
   `fetch_features` on two of them near 51.75 N, 4.33 E (e.g. `edb54a87113dd2bb`, `b52247b4ddfd1745`): the Worker's
   WFS 1.1.0 / CRS84 request wasn't tested. Then Rob's two hosting calls below.
3c. **Australia data pack** (Tobler's 23 Nov request, item 4; Rob, 30 Nov: populate it to share in Australia). 29 records
   in `vocab/seeds/au-pack.yaml` (keyword `au-pack`; reply `docs/au-data-pack-2026-11-30.md`): CAPAD, IPAs, Ramsar, World,
   National and Commonwealth Heritage, marine parks, GBRMP zoning, SNES, EPBC referrals, six NNTT layers, state heritage
   (NSW, VIC, QLD, WA, TAS), VIC Aboriginal sensitivity and RAPs, WA Aboriginal register, bushfire (NSW, VIC, WA). 28 keep
   their crawled ids (pinned). Live with the merged curated run. After it: `mcp-ask` `fetch_features` on
   `8fa7060f008aa060` (NNTT determinations) and `b4f5f4ab73f3734f` (VHR) near 146.5 E, 38.2 S, and `get_dataset` on
   `541ead1d03884da2` (GBRMP). Gaps: SA heritage (Rob's call 3), NT/ACT heritage, QLD/SA bushfire, national TECs, flood.
3a. **The gate's gaps, to curate** (`docs/gate-gaps-reply-2026-11-29.md`): landscape character (3 nations), Local
   Nature Reserves (3), conservation areas England (HE) and Wales, Peatlands of Wales (NRW, OGL, not in the atlas yet),
   national trails. Seeds can join the merged curated run (~2 Dec) if ready; otherwise the run after. Then Rob's calls.
3d. **Data for Tobler's CAP skill** (Tobler, 1 Dec night; reply `docs/cap-data-reply-2026-12-02.md`, contract note
   2 Dec). Scoped and reported, nothing built or hosted. Left, each waiting on a call below:
   - OSM kinds: copy Tobler's spec once it adds mast, port, ferry terminal, police, fire station, `iata` and minor road
     in a new `minor-roads` group; `build.py` and the manifest need the seventh group; mark the contract note live;
     dry build one market first and compare sizes with the reply's estimates.
   - Coverage slice (Zenodo 21594337): copy `combined/{2G,3G,4G}/{ISO3}_*_2024_v1.tif` out of the zips by range (members
     are stored uncompressed; `atlas/peek.py` has the reader) to `atlas-data/coverage/2024/`, one values record,
     `sample.method: cog`. Ask the authors what the GSMA attribution wording is.
   - Travel time (figshare 7638134): convert ports 1 to 5 and cities 11 and 12 to COGs (nodata 65535 isn't set in the
     source), two values records. Layer 10 has a nodata cell on land at Linlithgow: leave it out.
   - World lists: OurAirports (scheduled only, 4,337 rows) and the World Port Index (3,809) through the `files` route or
     as files Tobler ships. **Read NGA's terms when msi.nga.mil is back** (503, maintenance, on 1 Dec) before the port
     list goes anywhere.
4. **Ranking** (Rob's pick for the next build, 30 Nov). Built 30 Nov, offline: `atlas/trust.py` (automatic trusted
   rule and best-in-class matching; `tests/test_trust.py`; `python -m atlas.trust /tmp/pub/datasets.parquet` prints the
   counts) and `vocab/best_in_class.yaml` with each body's hosts and organisations. Planned contract note in
   `docs/mcp-tools.md` (30 Nov). Left: licence classes (`docs/trusted-services-design.md` (d)); wire trust and licence
   class into combine.py and api_data (new D1 columns: full reload, after the curated run); the Worker's ranking
   (curated first for their concepts, then best in class, then the trusted boost), `trusted_only`,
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

**Housekeeping, any time:** bump Node 20 actions (checkout@v4 and friends).

**Settled 29 Nov, for reference:** NRW incidents skipped; national-authority rule stays Africa-only; Source Cooperative
republishing after launch; name index parked; requester-pays AWS datasets listed and flagged.

## Rob's calls (open)

1. **Host three Dutch national downloads** that have no live service (30 Nov): NNN (PDOK, CC0; BIJ12's national WFS
   doesn't answer GitHub), BRO soil map (CC0), Provinciaal Landschapsbeleid (CC BY 4.0). Small files, `files` route.
2. **Host the EEA's Natura 2000 and CDDA downloads** (CC BY 4.0) as the European default (30 Nov): every EEA discomap
   service times out from GitHub and from Tobler's Worker, even the service list. EMODnet's Natura 2000 is the fallback
   meanwhile; CDDA has none.

3. **Host South Australia's heritage places** (30 Nov): the LocationSA service refuses GitHub's runners (403);
   data.sa.gov.au has them as a CC BY 4.0 GeoJSON download, updated daily. Small file, `files` route, monthly refresh.

4. **CAP, OSM minor roads** (2 Dec): build all five classes as a new `minor-roads` group (recommended), tertiary and
   unclassified only, or not at all. And whether the new kinds wait for the February builds or get an earlier one.
5. **CAP, host the coverage slice** (2 Dec): UK + NL + AU as shipped (224 MB), the world (4.27 GB, about 6 cents a
   month), or wait for the authors' cloud copy.
6. **CAP, host the travel-time layers** (2 Dec): ports 1 to 5 and cities 11 and 12 as COGs (about 3 GB, about 5 cents a
   month).
7. **CAP, the world lists** (2 Dec): OurAirports and the World Port Index, hosted by the atlas or shipped in Tobler; the
   port list only once NGA's terms are read.

Answered 30 Nov: re-save the healthchecks secret (Rob); curated run after the 1 Dec sweep; all four
groups of extra Spatial Hub layers (done); ranking next. Put new ones to Rob as a batch of select-one questions.

## Ideas (not in the queue yet)

- **Per-country topic sources (Rob, 29 Nov).** Every country gets a default set of atlas services for each of Tobler's
  topics and checks (biodiversity, heritage, material assets...), proposed by the model and checked by rules, and Tobler
  users can swap services in and out. Needs a joint design with the Tobler chat; depends on ranking (item 4) and the
  curated register (item 3). Thinking so far in decisions.md, 29 Nov.

## Watch out

- **The MCP Worker reads dataset details from the viewer's files on Pages** (`data/dz/xxx.json.gz`). A change to the
  viewer's data layout is a contract change. Run `mcp-check` after any publishing change.
- **A vocab or publish-rule change can stop the publish** (pages runs the tests first). See "Tests and pins".
- **The OSM copy's files are read by Tobler's page directly**: layout and manifest are as binding as the tool fields.
  The manifest goes up last; never overwrite a release's files.
- **Geofabrik refuses some runner addresses.** A refused plan job plans from the kept plan on results/osm; a refused whole
  job: rerun it (`POST .../actions/runs/<id>/rerun-failed-jobs`, or `POST .../actions/jobs/<job id>/rerun` for a job that
  "succeeded" with extracts left out), don't wait. Refusal is all-or-nothing per runner (26 Nov NL build 1, 30 Nov AU shard 0
  twice): the in-job 15/30-minute waits have never rescued an extract. Don't run builds back to back.
- **GitHub starts scheduled runs late** (hours, on 28 Nov) and **once stopped serving the repo** (28 Nov 18:37: jobs
  failed at checkout, no overnight runs).
- **ArcGIS Online search seeds** must be bracketed (`(query) type:... access:public`), or `OR` matches most of AGOL.
- **ArcGIS Online shared hosts** (services2.arcgis.com...) are judged per organisation in the sweep (`host_key`).
- **A curated host down on a spike run** no longer drops the record if it passed on the wave's last run (`carried`,
  29 Nov). A new record whose host is down still drops out: rerun before the publish settles.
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
the seed, pin its old id in `vocab/record_ids.yaml`, bump the wave's run file. Text edits are re-tagged in the same run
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
healthchecks.io emails Rob if no ping arrives in period + grace. Setup (Rob): free account, new check named
`atlas sweep`, period 1 day, grace 12 hours (GitHub has started scheduled runs 9 hours late), email on; copy the ping
URL into the repo's Actions secret `HEALTHCHECKS_PING_URL`. Only the sweep job pings: a slot skipped because today's
sweep already ran doesn't.

**Spatial index.** `find_datasets` reads `ds_cell` (quadtree keys: home+cell, concept+home+cell). Area and concept
searches rank and fold slim rows in the Worker, then read full rows for the kept 100. Large areas without a concept fall
back to the 60k best-scored datasets (`matches_capped`). Text (FTS) and `include_other_countries` use the old paths; a
text search needs an area. National publishers outside the area's country are left out (`home`,
`vocab/country_areas.geojson`). `debug: true` shows `rows_read`. Full reload: ~338 MB SQL, ~8 min.

**Curated records.** Seeds in `vocab/seeds/*.yaml`; ids fixed (`record_id` in atlas/datasets.py); licences and
attribution in `vocab/licence_overrides.yaml`; hand fixes in `vocab/concept_overrides.yaml` and
`vocab/publisher_type_overrides.yaml`. Endpoint info carries `nation`, `completeness`, `completeness_note`; WFS records
carry `info.type_name`; `info.access: "restricted"` marks data that exists but isn't published. Licences:
`licences.recognise` counts licences given as URLs; NC/ND never open; "unknown" stays unknown.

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

**Values at a point** (capability `sample`; `atlas/sampling.py`, `vocab/sample_rules.yaml`, wave `spike-values`). Add
false-positive image services to `never` in sample_rules.yaml. GEBCO's OPeNDAP at CEDA is slow, sometimes 403.

**Search for Tobler.** `find_datasets` returns `geometry` (point/line/polygon where known) and filters by it (unknowns
kept). A new D1 column forces a full reload (`__schema__` in rows.json). `parts get` streams part by part with a column
list.
