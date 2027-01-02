# AI Living World Atlas: operations

Reference for working on the atlas: how it runs, what to watch, how each part works. Changes rarely. What's happening
now, what's due and what's next are in `docs/HANDOVER.md`; why things are as they are, in `docs/decisions.md`.

## How it runs

Everything runs on GitHub Actions. To start a workflow, edit its run file under `runs/` and push to `main`. Results come
back on `results/*` branches. **Schedules come from Cloudflare** since 15 Dec: the Worker `atlas-cron` (`cron/`) fires
at :23 every hour and dispatches what `cron/src/schedule.js` says is due, with a `scheduled` input; GitHub keeps only
the sweep's 21:23 backup slot. To change a schedule, edit schedule.js (deploy-cron deploys it on push).

| Workflow | Run file | What it does |
|---|---|---|
| `spike` | `runs/spike-<wave>.env` | Crawls a wave in shards, then merges. `PREHARVEST=1` harvests big catalogues once; `CONCAT=1` merges without regrouping. `SEEDS` takes several files. `PREVIOUS` names earlier waves whose passing curated records carry forward. Starts `collections` when its source wave merges |
| `remerge` | `runs/remerge.env` | Redoes the merge from an earlier run's shard artifacts (kept 7 days) |
| `collections` | `runs/collections.env` | One dataset per council for local plans; `spike-inspire` becomes `spike-europe` |
| `tag` | `runs/tag-<wave>.env` | Haiku 5.5 via the Batch API; skips tagged datasets; writes `COST.md`; refuses over `MAX_DATASETS` (200k, ~$18). `RETAG_CONCEPTS`, `RETAG_TITLE`. Resume with `BATCH_ID=...`; **clear `BATCH_ID` before reusing a file**. Always by hand |
| `sweep` | `runs/sweep.env`; Cloudflare slots 03:23, 09:23, 15:23 and GitHub's 21:23 backup (UTC); the first that finds today undone runs, the others cancel themselves | Liveness sweep (below). `RETIRE_CAP` overrides the cap for one run. Pushing it on a day that already had its sweep writes a day of zeros to REPORT.md |
| `backup` | automatic | After every tag run and sweep |
| `tests` | automatic | On a push touching `atlas/`, `osm/`, `worker/`, `vocab/`, `tests/` or the pins. Seconds, no network |
| `pages` | automatic | **Runs the tests first; a failing test stops the publish.** Rebuilds the viewer from `runs/published.txt` with the sweep applied. After spike, tag, sweep, and a push of `published.txt` |
| `deploy-mcp` | automatic | Incremental D1 load by row hash (`results/mcp-deploy`), ~4 MB pieces, then a smoke test. Builds the endpoint register (`IDENTITY=1`) and keeps it on `results/identity` and R2 after a load that worked |
| `osm` | `runs/osm.env`; quarterly per `runs/osm-quarterly.env` | The hosted OSM copy (below). Also REST dispatch with `market` and `publish` |
| `files` | `runs/files.env`; monthly on the 3rd via `runs/files-monthly.env` | Hosted downloads (`vocab/files/*.yaml`); publishes its own refreshes |
| `curated-refresh` | `runs/curated-refresh.env`; quarterly, 15 Feb/May/Aug/Nov | Re-reads every curated endpoint's count, fields, geometry and licence text; results on `results/curated-refresh`. `ONLY=` for a trial (not published) |
| `mcp-check` / `mcp-ask` | `runs/mcp-check.env` / `runs/mcp-ask.jsonl` | Live test of the three tools Tobler uses / quick live MCP calls (results on `results/mcp-ask`) |
| `probe`, `eval-tags`, `check-key`, `osm-health` | own run files | Fetch URLs the workspace can't reach; tag quality; secret check; OSM rule and manifest ages |
| `peek` | `runs/peek.txt` | Looks inside remote zips and GeoTIFFs by range request (`atlas/peek.py`): a zip's listing, single members, a raster's layout, nodata and values at a few points. Text only, on `results/peek` (a folder per run). Added 2 Dec |
| `discover` | Saturdays 17:23 UTC by atlas-cron, or dispatch | **Dry run, publishes nothing** (`atlas/discover.py`): what known ArcGIS Online organisations host that the atlas hasn't got, a sample put through the ordinary crawler and quality bar, and 100 to read by hand. On `results/discover`; `seen.parquet` remembers what was looked at. About 20 minutes. Added 2 Jan |
| `views` | dispatched daily at 13:23 UTC by atlas-cron; input `searches` (3000) | ArcGIS Online view counts per dataset (`atlas/views.py`), a capped number of searches a run; state and results on `results/views`, copied to R2. Added 22 Dec |
| `authority` | dispatch by hand only (it spends money, about $0.30); input `batch_id` to resume | The model pass for publisher levels (`atlas/authority_batch.py`): reads `runs/authority-names.jsonl` (made by `python -m atlas.authority names`), answers, score and cost on `results/authority`. Look at the answers, then write them to `vocab/authority_model.csv` by hand. Added 22 Dec |
| `deploy-cron` | automatic, on a push to `cron/` | Deploys `atlas-cron`, the Cloudflare Worker that runs the schedules, with the `ATLAS_DISPATCH_TOKEN` secret (a fine-grained GitHub token: this repo, Actions read and write). Fails on purpose without it. Logs: Workers Logs for atlas-cron |
| `grids` | `runs/grids.env` | World grids for reading a value at a point (`atlas/grids.py`): mobile coverage and travel time as cloud GeoTIFFs at `atlas-data/grids/<name>/`, manifest last. A folder that has a manifest is never rebuilt: a new edition gets a new name. Checks each against its source and reads it back publicly; report on `results/grids`. The coverage build copies 4.3 GB from Zenodo by range and takes over an hour. Added 22 Dec |
| `nhd` | `runs/nhd.env` | USGS's NHD stream lines, one FlatGeobuf per state, at `atlas-data/nhd/` (`nhd/build.py`, `nhd/publish.py`; contract in mcp-tools.md, 24 Dec). Builds every state and compares it with USGS's file before uploading any; stops over `MAX_GB`; a published `RELEASE` is never written over, and a new one must name every state it should hold. Nine minutes for six states. Report on `results/nhd`. Added 24 Dec |
| `voice` | `runs/voice.env` | Copies Tobler's voice model (Kokoro-82M ONNX, two voices) from Hugging Face to `atlas-data/voice/<version>/` with a manifest; never overwrites a version's files; reads back with both Tobler origins. Report on `results/voice`. Added 2 Dec |
| `voice-retire` | `runs/voice-retire.env` | Deletes one voice version folder from `atlas-data` (lists first; stops over 20 objects; `DELETE=yes` to delete). Used once, 16 Dec, for `voice/kokoro-82m-v1.0/` |

**Workspace notes**
- **Push-triggered workflows can start late** (2 Dec evening: mcp-ask and probe started 17 minutes after the push).
  To get a result sooner, dispatch by hand: `gh api -X POST repos/pushpingeo/ai-living-world-atlas/actions/workflows/<file>/dispatches -f ref=main`.
  Then both runs happen; harmless for mcp-ask, probe and voice.
- `mcp-ask` calls sometimes die in the TLS handshake after 120 s (2 of 4 on 2 Dec evening); rerun those lines.
- The workspace reached GitHub, registries and `*.arcgis.com` only until 4 Dec; on 5 Dec it also reached coast.noaa.gov,
  maps.derby.gov.uk and tceq.texas.gov directly. Try `curl` first; what fails goes through `probe`. Hosts that refuse GitHub's runners too are listed in decisions.md (23 Nov).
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

## Watch out

- **The MCP Worker reads dataset details from R2 first** (`atlas-data`, `details/current.json` naming
  `details/dz/<xxx>.<hash>.json.gz`; written by pages, `atlas/shards_r2.py`) and from the viewer's files on Pages
  (`data/dz/xxx.json.gz`) as the fallback (15 Dec). The `x-atlas-details` response header says which answered. Keep the
  shard keying (3 characters of the id) in step on both. Run `mcp-check` after any publishing change. To roll R2 back
  a build, copy a file from `details/manifests/` over `details/current.json`.
- **A vocab or publish-rule change can stop the publish** (pages runs the tests first). See "Tests and pins".
- **A curated record that fails its check is left out of the publish, silently.** Publishing reads only passing records
  from each wave, and the first wave holding a dataset wins; a failing curated copy falls back to a crawled copy with
  the same id if there is one, and otherwise the record is gone. After any spike-curated run, run
  `python -m atlas.curated_check --datasets <its datasets.parquet> <the seeds>` and read every FAILING line before
  touching `published.txt`.
- **Curated titles skip the junk-title rule** (5 Dec). A record that is "unchecked" with a high score and still failing:
  look at `q_flags` in layers.parquet.
- **A 503 from a host isn't proof it refuses GitHub.** Read the body (probe keeps the first 200 KB): the EEA's was a
  public outage notice, and NGA's (2 Dec) a maintenance page with a working download link on it.
- **The OSM copy's files are read by Tobler's page directly**: layout and manifest are as binding as the tool fields.
  The manifest goes up last; never overwrite a release's files.
- **Tobler's reader takes every feature of a group inside its box, up to 20,000** (`MAX_PER_GROUP`). A dense new kind
  in an existing group breaks the kinds already there: size a kind by features in a 40 km box, not by file size (2 Dec).
- **`[skip ci]` counts only on the newest commit of a push.** Push the `runs/osm.env` reset to PUBLISH=no on its own,
  or a dry build starts (3 Dec).
- **A refused extract takes about 50 minutes to give up on** (the 15- and 30-minute back-off), so a build job running
  an hour is normal when Geofabrik refuses its runner. Downloads stalled under 10 kB/s for 2 minutes now count as a
  failed try (12 Dec). `report_step_failed` in a report means record.py or saving the kept plan failed: the run is red.
- **Geofabrik refuses some runner addresses.** A refused plan job plans from the kept plan on results/osm. Refusal is
  all-or-nothing per runner, so since 14 Dec a build job makes one pass (`osm/build_shard.sh`, no in-job waits) and what
  was refused goes to two retry rounds (`retry1`, `retry2` in osm.yml), each dealt over three fresh runners. Only what
  all three runners refused is left out (a warning per extract in the publish job). Don't run builds back to back.
- **GitHub starts scheduled runs late** (2.5 hours on 1 Dec, 9 on 28 Nov) and **once stopped serving the repo** (28 Nov
  18:37: jobs failed at checkout, no overnight runs). A slot that finds today's sweep done cancels itself (5 Dec), and
  pages, backup and deploy-mcp ignore cancelled runs.
- **ArcGIS Online search seeds** must be bracketed (`(query) type:... access:public`), or `OR` matches most of AGOL.
- **ArcGIS Online shared hosts** (services2.arcgis.com...) are judged per organisation in the sweep (`host_key`).
- **A curated host down on a spike run** doesn't drop the record if it passed on the wave's last run or in a `PREVIOUS`
  wave (`carried`, 29 Nov). A new record whose host is down still fails: rerun before the publish settles.
- **Cell keys are written twice** (`atlas/api_data.py` `cell_keys`, Worker `cellSelect`); `test_cells.py` checks they
  match. Bump `CELLS_VERSION` if keys change (forces a full reload). Keep the Worker's "spatial index" and "tools"
  heading comments; the test finds the block by them.
- **Every SQL statement on one line**: the deploy cuts load files at lines ending in ";".
- **One Cloudflare token for D1, Workers and R2.** If R2 works and D1 doesn't, the token has lost D1 (5 Dec: the Workers
  template has none). deploy-mcp says so plainly.
- **Actions run 20 jobs at once** on the free plan; a 20-shard wave queues the sweep behind it.

## Components

**Liveness sweep** (`atlas/sweep.py`). Up to 45k services a night, curated first and every night; others resolving every
7 days, failing every 3, retired every 28. One visit per service: metadata plus one small data request on a rotating
layer. Retires after 3 failed checks over 14+ days (30 if the host was down); retired endpoints come back if they answer.
Over `RETIRE_CAP` (3,000) in one run: none retire, REPORT.md says "Retirements held", the run fails. **Curated records
are never retired**; REPORT.md's top lists curated endpoints not answering, so read that line first. A curated layer gone
from its service is "missing" at once; OGC layers match by `#name`; a curated OGC endpoint given as the bare service matches by `info.type_name` or the layer in its `sample_url`. To repoint a moved curated layer: change its URLs in
the seed, pin its old id in `vocab/record_ids.yaml`, bump `runs/spike-curated.env`. Text edits are re-tagged in the same run
(over 50k in a night is treated as a bug). combine.py applies the state at publish: retired out, failing marked.
`manual_check` endpoints (FEMA, TCEQ) are left out. After the checks, one small fetch per down host and per curated service not answering (`look_at`,
up to 40) records what each said: REPORT.md shows it as "said today: HTTP 500: "Site Maintenance..."", so a maintenance
page, a dead server and a host that doesn't answer read differently (12 Dec).

**The sweep records only what it saw** (24 Dec; `tests/test_sweep_seen.py`; why: `docs/spikes/sweep-false-failures-2026-12-24.md`).
- *Not asked.* After ten silences or refusals (403, 429, 503) in a row the sweep stops asking that host for the night.
  The rest of its services record nothing: last result kept, `last_tried` and `tried_note` set, due the next night.
  Curated services are always asked. REPORT.md: "Not asked tonight".
- *Silence heard twice.* No answer at all (timeout, connection, name lookup) from an endpoint that answered last time is
  held (`silent_since`), not counted, and asked again the next night. Silent again, it has been failing since the first
  night. An error the service sends counts at once. Curated endpoints are never held. REPORT.md: "held to confirm".
- *Hosts.* Where nothing on a host answered, every endpoint on it carries `host_silent_since` and `host_silent_nights`.
  From the second such night, services we didn't ask read `host-down` on the host's evidence (their `last_checked`
  stays the last real check). After 3 nights spanning 30 days with nothing answering in between, the host retires whole.
- *Pace.* After a host's first silence or refusal it is asked one service at a time with a second's pause (three
  seconds after three in a row); `atlas/net.py` waits as long as a `Retry-After` says, up to 20 s. A host that answers
  the second look has everything else of its that failed or wasn't asked tried again.
- *The second look.* Nothing retires on silence or a refusal alone. `atlas/elsewhere.py` asks the atlas Worker
  (`POST /reach`, key-protected, only addresses in the `svc` table, 20 a call) whether Cloudflare gets an answer from one
  failing service on the host. No answer or an error there too: it retires. An answer: not retired, and REPORT.md lists
  the host under "Answer from another network but not from the sweep's" for a person. Worker not asked (no key, an
  error): the retirements wait, and REPORT.md counts them under "Waiting for a second look".
- **`sweep-probe`** (`atlas/sweep_probe.py`, `runs/sweep-probe.csv`, dispatch by hand): asks listed services once each
  from a runner, as the sweep and then as a browser, and keeps how far each request got. Results on `results/sweep-probe`.

**Fields and codes** (`atlas/schema.py`, `tests/test_schema.py`; 2 Jan). ArcGIS only. The sweep already downloads each layer's description; it
now keeps the field list and the codes the publisher states (coded domains, subtypes, single-field legends; 50 a field; never a field that looks like it
names a person). New or changed layers go in `schema-<date>.parquet`, saved to R2 `atlas-backup/schema/<name>-<run id>.parquet` before the state is published. A layer's newest row is
what it holds; `was` links to the one before. If the save fails, `schema undo` takes the fingerprints back and those layers are written again. A layer that comes back with no fields
is "not read", never "removed". Read by nothing yet.

**Discovery** (`atlas/discover.py`, `tests/test_discover.py`; 2 Jan). Who an organisation is comes from its own account; about a quarter keep their name private, and then the atlas's guess
stands, which can be wrong (names.csv lists where the two differ). It hands the sample to `atlas.spike` as `--portal-cache` with `--no-expand-roots`, so one item never pulls in a whole server.

**Capacity** (`atlas/capacity.py`, 15 Dec). The sweep times its index rebuild and itself; `capacity.csv` and a
"Capacity" section at the end of REPORT.md give tonight, the most in 14 nights and the share of each limit (runner
memory; the job's 350 minutes, `JOB_LIMIT_MIN`, kept in step with sweep.yml). Over 75% is a note. Also says what
started the sweep; a night from GitHub's backup slot is a note to check atlas-cron.

**Checks on the results** (`atlas/watch.py`, `tests/test_watch.py`; 29 Nov). Runs in the sweep after `osm/health.py
--json`, before results/liveness is published. Writes "## Checks" at the top of REPORT.md and, if a rule fails,
`ALERTS`; the workflow's last step fails on it (and on `RETIRE_HELD`), so GitHub emails Rob. pages and backup still run.
Fail rules: a UTC day with no sweep line in history.csv; resolving under 95% (97% until 15 Dec) or down 0.5 points since the last run that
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
smallest Geofabrik extracts, except an id in a market's `whole` list (Great Britain, 9 Dec: its parts' outlines don't meet,
so what lay between was in no file), which is built as one; `kept_plan.py` reuses the last good plan; `build.py` streams to FlatGeobuf and GeoParquet
per group (peak ~1.3 GB for a 418 MB extract); `publish.py` writes manifest and report, and its `outline_check` (slivers between extracts, outline holes nowhere wider
than 5 km) fails the run at its last step, after the manifest is out; `record.py` the record;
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

**Endpoint register** (`atlas/identity.py`, robustness plan phase 1, 16 Dec). Every endpoint ever published, keyed by
service address + layer, never deleted: `dataset_key` (equal to `id` at first, then sticky), `first_seen`, and for one
that left, `gone_since`/`gone_reason` and any `moved_*`. Built by combine.py `--identity` in deploy-mcp only (pages and
the sweep don't), from the last register on `results/identity`; kept there and in R2 `atlas-backup/identity/` after a
load that worked. A register that exists but can't be read stops the deploy (starting from nothing would hand out new
keys). Over 5% of endpoints leaving in one publish is a warning (look at SOURCES.txt for a skipped wave). D1 tables
`svc` and `ep` (WITHOUT ROWID; own row hashes under `__identity__` in rows.json, so they never force a datasets reload),
read by `lookup_layer`. Address parsing is written twice (`parse_address`, the Worker's `parseAddress`):
`tests/test_identity.py` runs both on `tests/fixtures/addresses.json`; `tests/test_lookup.py` runs the Worker's lookup
against SQLite (node). "Moved" evidence: a new layer in the same dataset and service, a hand-repointed curated record,
or the sweep's same-title match (`moved_hint_url` in the liveness state, shown on REPORT.md's curated lines).

**Authority levels** (`atlas/authority.py`, `tests/test_authority.py`; 22 Dec; ranked on since 23 Dec by `rank: "standing"`). `python -m atlas.authority report
/tmp/pub/datasets.parquet` prints the counts. Bodies in `vocab/national_bodies.yaml` (every one needs an evidence link; an
`ask:` is an open edge case), wrong names by server in `vocab/publisher_corrections.yaml`, the model's answers in
`vocab/authority_model.csv`, keyed by country and lower-case name.

**Search for Tobler.** `find_datasets` returns `geometry` (point/line/polygon where known) and filters by it (unknowns
kept). A new D1 column forces a full reload (`__schema__` in rows.json). `parts get` streams part by part with a column
list.

**Trusted** (23 Dec). `trust` is `curated`, `registry`, `auto`, `listed`, `copy` or `none`; `trusted_only` keeps the first four (`TRUSTED` in
atlas/trust.py and the Worker; a test checks they match). `listed` is set in combine.py from `authority.own_server`. The ranking reads
`trust` too: a change to a trust rule moves `rank: "standing"`, so check it with `tests/ranking/local.py`.

**The Worker's lists** (`worker/src/vocab.json`, `country_areas.json`). Made by `python -m atlas.worker_vocab`; never edit them. After a change to
`vocab/concepts.yaml`, `themes.yaml` or `country_areas.geojson`, run it and commit both, or the tests fail and the publish stops. A new capability goes in
`CAPABILITIES` there.

**Licence class** (`atlas/licences.py` `licence_class`, `tests/test_licence_class.py`; 22 Dec). First rule wins: Esri's
terms, then open (named, or `open_licence` set), then restricted, then open licences the older rule misses, then blank and
placeholders, then any wording about terms (`stated`); credits and bare copyright lines are `unknown`.
`python -m atlas.licences DATASETS.parquet` prints counts by market and rule, and the commonest wording left in `stated`:
read that after a big crawl.

**Dataset health** (`atlas/health.py`, `tests/test_health.py`; 22 Dec). Labels from the sweep's state: failing, empty,
flaky, ok, unknown, with the share of check days answered in 30 days. The checks are kept in the state's `recent` column
since 23 Dec; `python -m atlas.health backfill` rebuilds it from the liveness backups.
`python -m atlas.health report DATASETS.parquet --state state.parquet` prints the counts.

**Standing fields in the publish** (`add_standing` in combine.py, `tests/test_standing_publish.py`; 22 Dec). Trust,
best_in_class, authority, edition, licence_class and the health fields, as new columns and as `standing` in each detail
record. A fault leaves them blank and prints `::error::standing fields left blank` in the pages and deploy-mcp logs, without
failing the publish: make it fail once something reads them (step 6).
