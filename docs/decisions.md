# Decisions

Judgment calls made while building, newest at the bottom. Any of these can be overruled.

## 2026-11-15: Initial build

**Scope: a harvested index, not a hand-curated list.** Quality filtering does the curation. The original 30–50 hand-picked services design is dropped.

**Seeds from the Dateno registry.** About 43.6k catalogues, CC BY 4.0, with software type, owner type and API endpoints. Attribution goes in the README and in the published data.

**The unit is the layer.** One row per ArcGIS layer, WMS layer or WFS feature type. Merging the same data published several ways (FeatureServer + MapServer + WMS + portal record) into one dataset comes later. The spike measures how much duplication there is.

**ArcGIS Online hosted services only come in through a public catalogue.** We never list a whole `services.arcgis.com` organisation, which is where the test layers and personal content live. A self-hosted ArcGIS Server found through a catalogue link gets its whole directory walked, because it belongs to that body.

**Hub feeds use `/api/feed/dcat-us/1.1.json`**, not `/data.json`, which returned broken output on several sites.

**Trust score (0–100).**
- Authority, up to 30: owner type from the registry. Where that's unknown, government or academic domain rules.
- Metadata, up to 40: a real title, an abstract, keywords, licence text, a usable extent.
- Liveness, up to 20: the service responds, and the sample layer returns data.
- Licence clarity, up to 10: a recognised open licence, or at least some stated terms.

A layer **passes** at 60 or more, with no junk flags, a failed check not recorded, and an abstract of 50+ characters. The abstract rule is deliberate: a layer with no description can't be found or trusted, whatever else it has.

**Titles.** If a layer's own name looks like code (`ADP_AVL_Greenbelt_Revised`) and a catalogue record names it properly, the catalogue title is used for display and scoring. The raw name is kept.

**Junk flags look at the title only**, not the service name. Hosted "_view" services are the normal, correct way to publish on ArcGIS Online, so they shouldn't count against a layer.

**Liveness checks.** Feature layers get a `returnCountOnly` query. Map and image layers get a 64×64 image request. Cache-only tile services get one tile at the layer's centre, and a missing tile counts as "unchecked", not failed. WMS gets a small GetMap; WFS gets one feature. The spike samples up to 2 layers per service. The full index will spread checks over a month.

**Themes.** The backbone is the 19 ISO 19115 topic categories. INSPIRE's 34 themes and data.gov.uk's themes are crosswalked to them (see `vocab/themes.yaml`). "Declared" means the source stated it, either as a theme field or as an exact keyword match. AI tagging comes later and is recorded separately.

**Country is the seed catalogue's country for now.** Some UK catalogues publish data for other countries (WorldPop, for example). Deriving coverage from the extent comes later.

**Crawl etiquette.** A named user agent, 2 concurrent requests per host, robots.txt respected, one retry with backoff on 429/5xx.

## 2026-11-15: Coverage and detail (for global-to-local drill-down)

**Two axes, kept separate.** *Coverage* is how much of the world a layer spans. *Detail* is how fine the data is. They vary independently: ESA WorldCover is global at 10 m, and a council layer can be local but crude. Detail levels are named by map scale (`1:5k`, `1:25k`, `1:100k`, `1:500k`, `1:2M`, `coarser`), never by geography, so the two can't be confused.

**Coverage v1** comes from the size of the WGS84 extent: local, regional, national, continental or global. v2 will place each layer in an admin hierarchy (country > region > district, from geoBoundaries), so an agent can ask for "everything covering West Lothian, from global down to local".

**Detail** is an approximate ground resolution in metres, taken from the strongest signal available. The source is recorded in `detail_source`:
1. `pixel-size`: the raster cell size reported by the service.
2. `stated`: a scale or resolution written by the publisher ("1:10,000", "25 m grid", "10K").
3. `tile-cache`: only when the cache stops early (1:20,000 or coarser). Caches routinely go down to about 1:1,000 whatever the data, so a deep cache tells us nothing.
4. `display`: only when the publisher hides the layer until you zoom in past 1:1,000,000 or closer. "Visible at all scales" is a styling default and tells us nothing.

Scale denominators become metres by the usual rule, resolution ≈ denominator / 2000 (0.5 mm on the map).

Early local test: about 14% of layers get an estimate from these signals. Next sources to add, in order:
- ISO/INSPIRE metadata records (spatial resolution is mandatory in INSPIRE metadata, so UK and EU data should do well).
- Feature density from the counts the health checks already return.
- An AI reading of the description, recorded as `detail_source: ai`.

## 2026-11-15: Datasets, endpoints, imagery and tiles

**Record model: DCAT-style.** A *dataset* is listed once, with a list of *endpoints* (DCAT's distributions). This is the most machine-readable common ground: Esri's item fields, CKAN and Hub feeds all map onto it, and imagery will also be exported as STAC. INSPIRE metadata is used where it exists, but only as one signal, because implementations are often poor.

**Each endpoint states what it can do**, in verbs that mean the same across ArcGIS and OGC:
- `query`: filter features.
- `download`: bulk export.
- `render`: draw a map image.
- `tiles`: pre-cut tiles.
- `feature-info`: click to identify on a WMS.
- `pixels`: raster values.
- `catalog`: a mosaic of many images.
- `raster-functions`, `time`, `multidimensional`.

Protocol specifics go in `endpoint_info`: max records, paging, output formats, image formats, bands, pixel type, tiling scheme, zoom range and tile URL template.

**Grouping endpoints into datasets.** Strong rules:
- `arcgis-pair`: MapServer/N + FeatureServer/N of the same service.
- `arcgis-ogc`: an ArcGIS service's own WMS/WFS, matched on title. ArcGIS WMS numbers its layers differently from REST, so matching by id was wrong and produced a 54-layer blob.
- `ogc-name`: the same layer name on one OGC server.
- `catalogue`: one catalogue record, same layer title.

Weak rule: `title-extent`, meaning same title and publisher with extents overlapping by 80% or more. Title-based rules ignore numeric or one-word titles and stop at 8 endpoints, because past that they snowball. The rule that joined each endpoint is recorded.

**Imagery and tiles in scope.** ImageServer captures bands, pixel type, data type, mosaic, raster functions, download rights and multidimensional support. WMTS and WCS are now crawled. Each dataset gets a role (`data`, `imagery`, `elevation` or `basemap`) from the service shape plus words in the title. Basemaps keep what you need to use one: whether the tiles are Web Mercator standard, the zoom range, the format and a tile URL template. WMTS and WCS liveness checks aren't written yet; those layers show as "unchecked".

## 2026-11-15: Publisher attribution and demo data (after UK run 4)

**Hubs list other people's services.** A Rivers Trust Hub linking EEA image services made the Rivers Trust look like the publisher. Now, when a Hub links a service on a non-ArcGIS-Online host, the Hub's owner goes in `listed_by`, not `publisher`. The publisher then comes from the service itself, or failing that the host name. Hubs linking another organisation's ArcGIS Online services are still attributed to the Hub owner; that needs an organisation-ID check later.

**GeoServer sample data is flagged** (`demo-data`): the `topp:`, `sf:`, `tiger:` and `nurc:` namespaces, plus layers such as Spearfish and the North America sample imagery. Several council and university GeoServers still publish the install defaults.

## 2026-11-15: AI tagging test, and a catalogue-join bug it exposed

**Tagging test** (`docs/evals/tagging-gb-2026-11-15.md`): Haiku 5.5 and Opus 5.5 each tagged the same 200 passing UK datasets, constrained to the fixed vocabularies.
- They chose the same first ISO theme 86% of the time and the same first concept 84% of the time.
- Both matched the publisher's own declared theme 85% of the time.
- Most disagreements are ordering (land-cover vs agriculture first) or genuinely ambiguous layers.
- **Decision: Haiku does the tagging at scale.** Batch cost is about $23 per 100k datasets. Opus is used only for evaluation.
- Opus 5.5 refuses a forced tool call, so for Opus the tool is requested in the prompt instead.

**Bug found by the test.** A catalogue record linking one layer of an ArcGIS service (e.g. Bristol's recycling points) was lending its description to every layer in that service. Haiku spotted the contradiction and lowered its confidence; we were the ones in the wrong. Records now attach only if they link that exact layer, or they link the whole service and either the titles match or the service has 3 layers or fewer. This will lower the "usable description" and pass figures somewhat, and make them honest.

**Proposed concepts to review:** the models suggested hydrogeology, historic-map, airborne-geophysics, seismic-survey, nitrate-vulnerable-zone, traffic-count, compulsory-purchase-order and fly-tipping, among others. They go into the vocabulary when they recur across countries, not on one UK run.

## 2026-11-15: False extents

Extents are often much bigger than the data. In the UK run:
- 6% of layers in services with 3+ layers just copy the service extent.
- 8% of council layers claim a national-or-larger extent; 183 of those are exactly the whole-GB grid.
- 1,400 layers claim the whole world.

**Now:** every layer is checked against four rules (`shared-default`, `world`, `grid-default`, `too-big-local`). Suspect ArcGIS feature and map layers are measured with `query?returnExtentOnly=true`: one request each, capped at 15k a run. The declared extent is kept in `declared_bbox`, and `extent_source` says `measured` or `declared`. In a local test, 1 in 5 measured layers turned out less than half the size they claimed. The viewer halves the ranking of suspect extents it couldn't measure, and says so in the details.

**Later:**
- WMS/ImageServer: render one small image over the claimed extent and take the bounds of the non-empty pixels.
- Real footprints: a coarse grid of where features actually are, so a "UK" layer covering three counties shows as three counties.
- Comparing council layers with the council's own boundary, once the admin hierarchy exists.

## 2026-11-16: D1 write limit

Cloudflare's free tier allows 100k row writes a day in D1, and index updates count too. Each full reload of the ~40k-row database cost more than that, and three reloads on 15–16 Nov hit the limit. Reads were unaffected. The deploy now keeps a hash of every row it loaded (`rows.json` on `results/mcp-deploy`) and writes only the difference. An unchanged rebuild writes nothing; a normal recrawl should write a few thousand rows. A crawl that changes every row (a schema change, say) still needs a full day's allowance, so those should be spaced out, or moved to the $5/month Workers plan if they become routine.

## 2026-11-16: Going global in waves

**Global backbones** are hand-picked in `vocab/seeds/global.yaml`: UNEP-WCMC, GEBCO, ESA WorldCover (Terrascope), JRC/GHSL, FAO, SoilGrids, Marine Regions, Global Forest Watch, NASA GIBS, the EEA servers, and public Living Atlas items. Living Atlas items needing a subscription or credits are skipped; each item's credits become its publisher.

**Download-only sources are in.** GHSL, Copernicus DEM, Overture, HydroSHEDS, GEM, geoBoundaries, Natural Earth, the UNESCO list, the USGS earthquake feed and Overpass have no map service to crawl. They are listed as records (`download`, `cloud`, `api` or `landing` endpoints) with their own metadata, checked with a plain GET. Leaving them out would leave holes exactly where national data is thin.

**INSPIRE** comes through the geoportal's GeoNetwork search API, not CSW XML. It is easier to page and returns ISO topic categories, INSPIRE themes and the stated scale. A stated scale becomes `detail_source: metadata`, which should lift detail coverage a lot for EU data. Every shard harvests the catalogue, then crawls only its share of the services.

**Waves** are run files in `runs/` (name, countries, seed files, shards). Shards run in parallel in Actions and merge into one `results/spike-<name>` branch: US 16 shards, INSPIRE 8, global 4, Canada/Australia/NZ 4. `runs/published.txt` lists which waves the viewer and MCP server use. The US and INSPIRE join once the viewer loads its index in tiles, because one file for every dataset won't hold at that size.

**Tagging** runs per wave and skips anything already tagged. Costs are reported per wave.

## 2026-11-16 — Europe via data.europa.eu, not the INSPIRE geoportal
The INSPIRE geoportal stopped resolving (DNS failure from GitHub runners; its record URLs 302 to data.europa.eu).
data.europa.eu harvests the national INSPIRE catalogues and exposes one search API: about 516k datasets with a
WMS distribution and 366k with WFS (Nov 2026; gdi-de alone is ~300k). We scroll it once per wave in a separate
harvest job and hand the records to every shard, rather than each shard re-harvesting. Each record's own country
is kept. EU data themes are crosswalked to ISO only where clear (agri, econ, energy, environment, health,
society, transport). Not yet used: the distribution title often carries the WMS/WFS layer name, which would
make the catalogue-to-layer join exact.

## 2026-11-16 — Viewer and MCP carry passing datasets only; big waves merge without regrouping
With the US wave the viewer data reached 974 MB, against GitHub Pages' 1 GB site limit, and Europe will be bigger
than everything else together. The viewer and the MCP server now carry only datasets that pass the quality bar
(141k across UK, global, CANZ, US); the full index, failures included, stays in the wave files on the results
branches. The "passes quality bar" toggle is hidden and the MCP's include_low_quality option removed.
The Europe merge ran the runner out of memory. Very large waves (CONCAT=1) now merge by streaming each shard's
files together without regrouping datasets across shards; the cost is that the same data published on two hosts
that landed in different shards shows up twice.

## 2026-11-16 — Local development plans grouped into one collection per council (Rob's choice)
Of Europe's ~560k passing datasets, ~490k were individual local plans (mostly German Bebauungspläne via
XPlanung/INSPIRE PLU, also Croatian UPU/PPUO and others), each its own service. atlas/collections.py groups each
council's plans (3+) into one dataset, "Development plans – <council>", listing the first 300 plan services as
endpoints (each labelled with the plan name). Members stay in the files with q_pass false and flag in-collection.
Detection: plan wording in title/abstract/licence, plus any service where at least half the datasets read as plans
(the half rule stops national services with one zoning layer, e.g. swisstopo, being swept in). XPlanung's demo
council "Testhausen" is excluded as demo data. Result: 1,672 collections; Europe passing 71.9k. The derived wave is
results/spike-europe (built by the collections workflow from results/spike-inspire).

## 2026-11-16 (night): Search ranking for small areas, from Tobler's place-finding tests

**Size match on a log scale.** `find_datasets` scored every regional or global layer at 0 for a site-sized search, because the plain ratio of search area to layer extent is tiny. Ranking then fell back to quality score, so local layers with inflated extents (Pennsylvania mines, Spanish power plants) came first for sites in Congo and Argentina. Fit is now coverage × the better of the area ratio and a log-scale size match, so a provincial layer beats a continental one, which beats a global one, and none scores 0. Layers flagged with a possibly overstated extent are now multiplied by 0.2 (was 0.5).

**Tool description says what the atlas actually covers** (it still said "United Kingdom (test index)"), so an agent elsewhere doesn't give up before trying.

**Known, not fixed:** some ArcGIS servers advertise Query but refuse it (e.g. Western Michigan's Global Mines MapServer, including the Maus et al. mining polygons). The crawler can't tell without trying a query; the planned liveness sweep should test one query per layer and drop the capability when it fails. The "Global Power Plants Aug24" layers are a third-party summary of GEM's tracker (operating plants only, about 59k), not GEM's full release; newer plants such as Nachtigal (2024) aren't in it.

## 2026-11-17: Rolling liveness sweep
The published index (passing datasets only: 512k endpoints on 181k services, 2,233 hosts) is rechecked nightly by
the `sweep` workflow (atlas/sweep.py). Until now only 6% of published endpoints had ever had a data check, because
the crawl samples two layers per service.
- **Unit of work is a service.** One visit costs what a crawl of it costs: the service JSON and /layers, or one
  GetCapabilities, plus one small data request for one layer, rotating week by week. From that we learn, for
  every published endpoint on it, whether the service resolves, whether the layer is still listed, and whether its
  title or description changed.
- **Schedule.** Resolving services every 7 days, failing ones every 3, retired ones every 28. Up to 45k services a
  night, so the first full pass takes about four nights and then settles at ~26k a night.
- **Retiring.** An endpoint is retired after failing on 3 checks spanning 14+ days. When 80%+ of 20+ services on one
  host fail on the same night, the host is "down" and the window is 30 days, because that can be a block on the
  GitHub runner rather than a dead server. Robots.txt refusals don't count. A retired endpoint that answers again
  comes back. If a service answers but none of its known layer ids match (a parser difference or a restructure),
  it counts as resolving ("unmatched"), not as missing layers.
- **Applied at publish time, not in the wave files.** The wave files stay as crawl snapshots. combine.py drops
  retired endpoints (and datasets left with none), marks endpoints failing but not yet retired with
  `"status":"failing"`, and puts the latest data check in the endpoint's `check`. Check dates are left out of the
  published rows on purpose, so the MCP database only gets writes when something actually changes.
- **Publisher text edits.** When a layer's title or description changes, the dataset's text is replaced only where
  it was that layer's text (a catalogue record's wording is left alone), and that dataset is re-tagged in the same
  run through the Batch API into `results/tags-sweep`. Over 50k changed datasets in one night is treated as a
  parser problem: not re-tagged, flagged in the report.
- **Outputs** on `results/liveness`: state.parquet (one row per endpoint), changes.parquet, REPORT.md, history.csv
  (one line per night, including the resolving rate against the 98% target).

## 2026-11-17: Europe harvest rerun
data.europa.eu's scroll is a server-side cursor, so a bad page can't be asked for again; run 3 lost over half the
WMS and WFS records that way. The harvester now restarts a broken scroll from the top and skips records it already
has, and also restarts when a scroll "finishes" short of the reported total (asking again for a page can move the
cursor past it silently). Page size cap raised to 300 MB so large pages aren't cut. Run 4 uses 20 shards for about
2.4x the records. When a source wave merges, the spike workflow starts the derived collections build; tagging is
still started by hand, and tag_batch refuses to submit more than MAX_DATASETS (default 200k, about $18).

**Text search inside a layer (`fetch_features` `text`).** Tobler needs "the M9" or "Kipoi" from a layer with thousands of features, where the 100-feature cap returns a random handful. For ArcGIS endpoints the worker reads the layer's name-like string fields (cached a day) and adds `UPPER(field) LIKE '%TEXT%'` across them; if the server refuses that, it fetches up to 2,000 features and filters them itself. WFS is filtered after fetching. No new cost beyond one cached layer-description request.

## 2026-11-17: WFS bounding boxes must state their CRS

`fetch_features` (and the viewer) asked WFS servers for `version=1.0.0&srsName=EPSG:4326&bbox=lon,lat,lon,lat`. `srsName` only sets the output; without a CRS on the bbox the server reads it in the layer's native CRS. For NatureScot's SSSI layer (British National Grid) the box landed near the grid origin and returned nothing, so Tobler missed Linlithgow Loch's neighbouring SSSIs. With the CRS stated, the same request returns 10 SSSIs. Now: WFS 1.1.0 with `srsName` and bbox in `urn:ogc:def:crs:OGC:1.3:CRS84` (lon/lat order), falling back to 1.0.0 with `,EPSG:4326` on the bbox; an XML exception report is named as such. Affects every WFS layer not published in WGS84, which is most national ones in Europe. Worth a spot check across a sample of WFS layers.

## 2026-11-17: geometry types and home countries in search
- **Joining parquet parts streams now.** `parts get` writes part by part and can read only some columns; the fetch reads just the layer columns the combine step uses. On GitHub's runners Europe's layers (ten parts of ~50 MB) fitted in memory, but in a 7 GB workspace the join was killed and `actions-fetch.sh` reported it as "no data yet". A skipped wave is now a warning and a line in SOURCES.txt instead.
- **Geometry type in search.** D1 gains `gtypes` (point, line, polygon across a dataset's layers, from the ArcGIS crawl; WFS layers say only "features", so they stay unknown). `find_datasets` returns `geometry` and takes `geometry` to filter (unknowns are kept). Tobler's road search had been spending its budget on junction-point layers.
- **Home country in search.** D1 gains `home`: the publisher's country, blank for international bodies, publishers with no country and the datasets listed in `vocab/extent_overrides.yaml` (USGS MRDS). `find_datasets` leaves out datasets whose home country doesn't touch the area (countries with 3° of waters, from Natural Earth: `vocab/country_areas.geojson`; any European country in the area admits "EUROPE" datasets). `include_other_countries` widens it. A rule that flagged extents lying mostly outside the publisher's country was tried first and dropped: it flagged 27k datasets, many of them small layers inside their own country.
- The new columns change the table layout, so `api_data` now forces a full reload when the layout changes (stored as `__schema__` in rows.json). A full load is about 256k rows plus index writes, well inside Workers Paid.

## 2026-11-17 (evening): liveness sweep, first-week fixes
Two full runs landed on 17 Nov: the push-triggered one at 00:22 UTC and the scheduled one, which GitHub started at
12:07 instead of 03:23. The midday run failed 1,014 endpoints against 162 at night (different services, so not a
clean comparison, but a hint that busy hours matter). A probe of the failures from a runner (round 3 in
`runs/probe.urls`, now with time and size) sorted them into three kinds:
- **Alive but slow.** datamap.gov.wales's WFS GetCapabilities is 3.7 MB and took 47 s; dados.gov.pt's redirects to
  DGT's WFS took 38-56 s. With a 30 s timeout these fail every visit and would be retired from 1 Dec.
- **Busy at the time.** gisweb.cosb.us, EA newt and habitat WMS, gis.olympiawa.gov, Brecon Beacons and Brock
  University (403s, flagged as host down) all answered the probe within 2 s.
- **Really failing.** Rutgers ocean data (60 s, nothing back), gis1.mgipu.hr (Croatia's plan rasters: 502),
  Cook County (404).

Changes:
- **Second look.** At the end of each run, failed services get one more try: one at a time per host, 90 s timeout, up
  to 3,000 services and 40 per host, with the last 20 minutes of the run kept for it (a sixth of the run when it is
  short). Only a success replaces the first result. REPORT.md and history.csv show how many answered.
- **S3 folders.** A "cloud" endpoint that is an S3 prefix (Overture's `/release/`) has no object behind it and
  answers 404, so it would have been retired. It is now checked by listing the prefix.
- **history.csv keeps every run**, with `trigger` (schedule/push) and `started` (UTC), so late scheduled runs show up.
  The first full night's line was overwritten by the midday run before this; its figures are in the handover
  (45k services, 196.6 min, 107,377 requests, 99.6% resolving, 539 failing).

## 2026-11-17 (evening): US federal works counted as open (Rob's call)
US services rarely state a licence (22% have no text, most of the rest are credits), so better wording rules don't
help. Rob approved inferring public domain for US federal agencies' work (17 U.S.C. §105), labelled as inferred in
the licence text and skipped when the credit names a non-federal party. Applied at publish time (`atlas/licences.py`
from combine.py), so the wave files keep what was crawled. 5,420 marked on the US wave; 3,228 in the published index (347 skipped), because datasets also found by an earlier wave keep that wave's publisher type. Noted in
`docs/mcp-tools.md` first; field names and types are unchanged. Details: `docs/us-licences.md`.

## 2026-11-17 (evening): gzipped detail shards in the viewer (Rob approved)
The viewer's detail shards were 628 MB of GitHub Pages' 1 GB limit. They are now gzipped JSON keyed by the first 3
characters of the dataset id (`data/dz/xxx.json.gz`, 4,096 files) and unzipped in the browser with
DecompressionStream; a file that arrives already unzipped is read as it is. `meta.json` carries `detail_dir`,
`detail_key` and `detail_gz`, so the code follows whatever layout the data was built with. The pages build now
version-stamps `app.js` and `style.css`. Site: 702 MB to 203 MB; a detail click fetches ~30 KB instead of ~2.5 MB.

## 2026-11-17 (night): MCP broke for an hour after the viewer change
The MCP Worker reads dataset details from the viewer's detail shards on GitHub Pages. Moving them to gzipped
`dz/` files at ~20:13 broke `get_dataset` and `fetch_features` ("No dataset with id") while `find_datasets` (D1) kept
working; Tobler noticed first. Fixed ~21:15: the Worker reads the new files, with the old layout as a fallback. The
deploy-mcp smoke test now also opens a dataset, and `mcp-check` (runs/mcp-check.env) tests all three tools Tobler
uses. Lesson: a viewer data change is an MCP change and goes through docs/mcp-tools.md first.

## 2026-11-17 (night): Tobler's requests: EMODnet, NSTA status words, trusted services
- **EMODnet wave** (`spike-emodnet`, `vocab/seeds/emodnet.yaml`): every EMODnet portal's WFS and WMS plus EMODnet's
  GeoNetwork (2,134 records). A layer's WFS and WMS on one server group into one dataset (ogc-name). GeoNetwork
  links now keep the layer name, and records join OGC layers by (server, layer name), so the record's licence and
  description reach a layer on a 200-layer server. Human Activities: 251 passing, 156 fetchable as WFS, 178 with
  CC-BY 4.0. The harvester also had to read GeoNetwork codelists returned as objects (it crashed on EMODnet's).
  EMODnet Geology and Physics servers refuse crawlers in robots.txt; we respect that.
- **Publishing order and duplicates:** the focused wave goes first in `runs/published.txt`, and combine drops a
  dataset whose endpoints all belong to an earlier wave's dataset (`drop_covered`). On the existing waves that removed
  2,159 cross-wave duplicates. EMODnet's old WMS-only ids give way to the grouped records' ids (noted in mcp-tools.md).
- **Status words in service names** (`atlas/titles.py`, at publish): live and removed services grouped under one
  title are split (444 across all waves; the original id keeps the live one); 172 titles gained a status word. Not
  "historic", "former" or "draft": in service names those mostly mean heritage, old boundaries or a work folder.
- **Trusted services, key-gated APIs, Esri copies:** design only, `docs/trusted-services-design.md`.

## 2026-11-18 01:00: Africa wave held back
The 01:00 check found what the 22:00 review did: `results/spike-africa` has 17.6k datasets, 3,258 passing, but the
seeded petroleum bodies don't come through. GNPC, Kenya's State Department for Petroleum and ANPG's ArcGIS Online
services answer "Token Required" (listed publicly, not open). ONHYM and the Petroleum Authority of Uganda are open
but fail the quality bar (no descriptions, code-like titles). Not tagged, not published. Waiting on Rob's call on
letting authoritative national sources pass without a description.

## 2026-11-18: national authorities pass without a description (Rob's call); Africa published
Central-government and national public-body layers that answer and carry no junk flags now pass with a total of
45+ even with no description, and code-like or all-caps titles are tidied (`authority_pass` in quality.py). It runs
at scoring and again at merge, so a remerge rescores an old crawl. Local government is excluded. Africa was
remerged (3,258 to 8,688 passing), tagged ($0.76) and published. **Trial, Africa only** (Rob): where data is scarce,
something beats nothing; for the US and Europe it may add noise. Gated by layer country (`AUTHORITY_PASS_COUNTRIES`),
so other regions are unchanged when recrawled. Review Africa's results before extending it.

## 2026-11-18 (early): full-text search, large-area path, safe full reloads
Tobler's world-wide text searches overloaded D1: `LIKE '%x%'` plus a full `COUNT(*)` read every row, and once D1 is
overloaded every query fails for the rest of its 10-second window (one heavy search takes everyone down).
- `ds_fts` (SQLite FTS5) over title, publisher, tags and the first 300 characters of the description. Its rowid comes
  from the dataset id, so incremental loads delete and reinsert entries directly. Query joined with `CROSS JOIN` so
  SQLite reads the matches first (a plain JOIN read ~265k rows per search; now 24 for "VIIRS", 6k for "fire").
- Areas over 25 square degrees without text read candidates best-score-first through `ix_rank` and stop at 3,000.
  Counts stop at 10,000 (`matches_capped`).
- Ranking: relevance, then publisher authority, then fit; duplicates (same title, extents overlapping by more than
  half of the larger) folded into `also_available_from`.
- Full reloads build `datasets_next` and `ds_fts_next` and swap them in at the end (index names carry a per-load
  suffix), so search keeps working through a reload. First run: 264k datasets, 205 MB of SQL, 8 minutes.
- Still heavy (not new): small-area searches read ~270k rows (the extent index narrows one axis only), and a concept
  over a large area reads the whole rank index. Fix: a spatial cell key and a concept table (next).
- `debug: true` on find_datasets adds `rows_read`, for checking these.

## 2026-11-18: download-only datasets hosted by the atlas (GEM first)
GEM's trackers are only available as an .xlsx by request form, and the map files GEM's own maps use move between
releases (March 2026 addresses already 404), so the atlas hosts a copy: CC BY 4.0, stated in the file's About sheet,
allows it with attribution. `atlas/files.py` converts per a spec in `vocab/files/` (outline from WKT where valid and
near the row's point, else the point), writes `files/<id>.geojson` and the record for the `spike-files` wave. New
endpoint protocol `geojson` (query, download); the Worker filters the file by area and text and returns `matched`
and `source`. Raw downloads stay out of git (size); refreshing is: new file, one command, push.

## 2026-11-18 (morning): all of GEM's mappable trackers, as tiles
Rob's download held 34 GEM files. 18 are maps under CC BY 4.0 and are now hosted and searchable. Large outputs (gas
pipelines 68 MB as GeoJSON) can't be read whole per request, so files.py writes gzipped 10° tiles plus an index of
tile extents; the Worker reads only the tiles that touch the area (up to 40 nearest without text; every tile, 12 at
a time, for text). Solar rows marked with a TransitionZero ID are excluded because that source is CC BY-NC; the
rest of the solar tracker is CC BY. Not published: integrated power (repeats the trackers, carries the same NC
part), methane (plumes NC-SA), coal mine boundaries (no licence stated), and the non-spatial tables.

## 2026-11-18 09:00: GitHub dropped the nightly sweep
No scheduled run of the sweep was created for 18 Nov at all (17 Nov's 03:23 slot started at 12:07). GitHub runs
schedules on a best-effort basis, so one nightly slot can't be relied on. The sweep now has four slots (03:23,
09:23, 15:23, 21:23 UTC) and a small `due` job: a scheduled run stops at once if history.csv already has today's
date; a push or manual run always goes ahead. Side effect: a skipped slot still counts as a completed sweep, so
pages and deploy-mcp rebuild after it (harmless: nothing changes, the MCP load writes 0 rows). 18 Nov's sweep was
started by hand at 09:02. If slots keep going missing, the next step is a Cloudflare cron trigger calling GitHub's
workflow_dispatch (needs a GitHub token stored as a Worker secret, which Rob would set).

## 2026-11-18 (afternoon): first sweep with the second look
Started by hand 09:02 (GitHub dropped the 03:23 slot). 45,000 services, 244.5 min, 106,917 requests. Resolving
99.5% (up from 99.3%); 1,723 failing, none retired; no hosts down. Second look: 24 of 106 failed services answered
on the slow retry. Checked at least once: 367,633 of 577,273 endpoints (64%). The 09:23 slot (started 11:57) waited
for the manual run, then skipped as designed.
Fixed: the sweep didn't check atlas-hosted `geojson` endpoints, so GEM showed 0% resolving and would have retired
from early December; it now fetches their index.json. Slow retries stop starting 3 minutes before the deadline
(the run overran by 4.5 min). GEM endpoints keep "failing" status until their next recheck (every 3 days).
Overture's S3 folder isn't due again until 20 Nov, so the listing fix is still unproven.

## 2026-11-18 (evening): spatial index for find_datasets
Area searches filtered on four extent columns, and an index range on one column can't narrow the other three, so a
5 km search read ~270k rows (plus a count query reading as much again), and a concept over a large area read the whole
rank index. A burst of those could overload D1 for its 10-second window and fail every query.

**Quadtree cell keys** (`ds_cell`, built in `atlas/api_data.py`, read by `cellSelect` in the Worker). Lon/lat cells,
360/2^L by 180/2^L degrees, levels 0-18. A dataset sits at the finest level where its extent spans at most 2 x 2 cells
and gets one key per cell, so London (which straddles Greenwich) lands at level 10, not level 1 as a single
"smallest containing cell" would put it. Keys start with the dataset's home country (`GB:0312...`), so a search reads
only the countries it would keep anyway, and are repeated per concept (`c:oil-gas|GB:0312...`), so a concept search
reads only that concept. 264k datasets give 1.88M keys. A search reads exact keys for the levels coarser than the
area and key ranges (prefixes) at the area's own level. Each key row carries the extent rounded outwards to 0.001°,
which drops datasets whose cell meets the area but whose extent doesn't before any lookup.

**Shape of the query, found by measuring on a local D1** (each step was slower than the next):
- UNION of ranges: D1 caps compound SELECTs. A flat chain of ORs: SQLite caps expression depth at 100 (Europe has
  50 countries x 4 ranges). Now a balanced OR tree; areas over more than 8 countries use coarser ranges to keep the
  SQL short (Europe-wide: ~20 KB, D1 allows 100 KB).
- `DISTINCT` on the keys or a plain `pass = 1` on datasets makes SQLite scan a whole index instead; the cell path
  prefixes filters with `+` and lets `id IN (...)` dedupe.
- A window count and a SQL sort cost 3 reads per match. The cell paths now return every match as a slim row
  (id, title, publisher, type, score, extent), rank and fold them all in the Worker, then read full rows for the 100
  kept. Matches are exact, and every match is ranked by fit (before, only the 3,000 nearest in size were).
- `datasets` is now WITHOUT ROWID: a lookup by id is one read, not two.

**Large areas without a concept** are cheap through the cells where the area holds few datasets (Nigeria: 2k) and
costly where it holds many (the US: 90k). The Worker counts the area's keys up to 20,000 first; below that it uses the
cells, above it reads the 60,000 best-scored datasets world-wide from the rank index (which now also holds extent
and home, so no lookups) and keeps those in the area. Areas over 20,000 square degrees skip the count. Those results
are a best-scored sample, as before; `matches` then counts that sample and `matches_capped` is set.

**Results, same local D1, rows read per search** (old: main query only, as mcp-check reported; the old count query
read about as much again):

| Search | Old | New |
|---|---|---|
| Edinburgh 5 km | 271,148 | 25,393 |
| Edinburgh road, query, line | 264,429 | 348 |
| Berlin 10 km | 278,628 | 54,902 |
| Lagos 20 km | 266,145 | 8,043 |
| Shetland pipeline, query | 264,442 | 381 |
| Gulf of Mexico, oil-gas | 264,415 | 1,039 |
| US protected-area | 264,415 | 10,263 |
| Europe admin-boundary | 105,684 | 30,263 |
| Nigeria, no text | 264,415 | 16,956 |
| UK, no text | 35,874 (195k with count) | 84,227 |
| World, no text | 3,000 (13k with count) | 12,200 |

Same match counts on every complete path. A brute-force check over 400 random areas (city to world, poles,
antimeridian, with and without concepts) found 0 missed or extra datasets. Unchanged: text search (FTS) and
`include_other_countries`, which keeps the old extent path.

**Costs.** The SQL for a full reload grows from 205 MB to 338 MB (about 85 pieces, ~8 minutes), the database from
~377 MB to ~660 MB, and peaks near 1.3 GB while a reload builds the new tables beside the old. Fine on Workers Paid
(10 GB, 50M row writes a month; a full reload is ~5M). **Over D1's free-plan 500 MB limit**: switching Workers Paid
off would need a trim first (the id index on ds_cell, 88 MB, only serves incremental deletes; FTS keeps its own copy
of the text, ~126 MB).

## 2026-11-19: ArcGIS layers that can't page (Historic Environment Scotland)
Rob reported HES layers not working. All 10 HES datasets are on inspire.hes.scot (ArcGIS Server 11.5, British
National Grid), served as MapServer, WMS and WFS. The server was fine and the sweep marked them ok, but every
`fetch_features` call failed: the layers say `supportsPagination: false`, and such a layer refuses any query that
includes `resultRecordCount` ("Pagination is not supported."), which `fetch_features` and the viewer's feature preview
always sent. Their WFS offers GML only, which neither can read, so there was no fallback. The sweep's data check
doesn't send that parameter, which is why it said ok.

Fix (generic, not HES-specific): when an ArcGIS query is refused, `fetch_features` and the viewer ask once more
without `resultRecordCount` and cut the result to the limit themselves. Live check: 9 of the 10 HES datasets now
return features (the tenth is WMS only: a picture, no features). mcp-check now covers all 10.
Not tested in a browser: the cloud browser has no WebGL, so the viewer's map can't start there.

## 2026-11-19 (evening): values at a point (water depth, shipping density)

Tobler asked for a depth in metres at a site, anywhere, not a picture. What the atlas held: GEBCO's own WMS
(GetFeatureInfo returns a service exception), Esri copies of GEBCO with 3.5x-10x vertical exaggeration (tiles only,
exaggerated values), and EMODnet Bathymetry's WMS with no licence recorded. Checked by probe (rounds 10-13) at the
central North Sea (57.9N 1.9E) and off the Niger Delta (4.0N 5.5E):

| Source | Central North Sea | Niger Delta | Notes |
|---|---|---|---|
| GEBCO_2026 by OPeNDAP at CEDA (GEBCO's own distributor) | -86 | -83 | one cell per request, 6-8 s; index = floor((lat+90)*240), floor((lon+180)*240) |
| GEBCO_2026 ImageServer at UNH CCOM | -86 | -87 (cell edge) | under 1 s; the 5x service beside it gave -435 |
| GEBCO_2025 ImageServer at UNH CCOM | -87 | | not added; 2026 is current |
| NOAA NCEI DEM Global Mosaic | -87 | -80 | best NCEI DEM at the point; datums vary |
| EMODnet Bathymetry WMS feature-info (emodnet:mean) | -86.3 | outside | relative to LAT |
| World Bank/IMF ship density (Esri LERC tiles) | 600,958 | 1,487,605 | Dover Strait 33.2M; AIS positions 2015-2021 |

Decisions:
- **New capability `sample`**, added at publish time (`atlas/sampling.py`, `vocab/sample_rules.yaml`) so no recrawl
  is needed: one-band ArcGIS ImageServers that aren't tiles-only or RGB (identify), WCS coverages (GetCoverage), and
  WMS layers whose feature-info we checked returns numbers (EMODnet bathymetry and vessel density only; other WMS
  feature-info is usually HTML or attributes, so it isn't assumed). Anything titled or addressed as exaggerated,
  hillshade or a colour ramp never gets it. About 2,100 endpoints today.
- **The value sources that lacked metadata are curated records** (`vocab/seeds/values.yaml`, wave `spike-values`),
  each saying how to sample itself. Records may now carry their own capabilities, endpoint info and check URL
  (`atlas/records.py`). New protocol `opendap` (checked by a GET of its `.dds`).
- **GEBCO: both routes.** CEDA's OPeNDAP is GEBCO's own grid from its own distributor (provenance); UNH CCOM's image
  service is the same grid and fast (speed). The UNH records are publisher type academic with no country, so they
  aren't filtered by country. GEBCO's TID grid is added too, so a depth can say whether it was measured.
- **NOAA's mosaic** is a US federal record listed as genuinely wider in `vocab/extent_overrides.yaml`, so it shows
  up for Nigeria. NOAA states no licence or credit: the US federal inference applies, and the atlas's suggested
  credit says it is ours.
- **Shipping density from Esri's copy** of the World Bank data (CC BY 4.0 on both). Esri serves it as tiles only, so
  the value comes from decoding a LERC2D tile (`method: lerc-tile`). If that proves awkward for Tobler, the next step
  is hosting the World Bank GeoTIFFs (510 MB for all vessels) as a Cloud Optimized GeoTIFF on R2, read by range
  requests. Not done: a storage choice for Rob.
- **Licences and attribution recorded by hand** (`vocab/licence_overrides.yaml`, applied at publish time):
  EMODnet Bathymetry and EMODnet vessel density coverages get CC BY 4.0 from EMODnet's terms; GEBCO's terms and
  CEDA's citation are quoted verbatim; new detail fields `attribution` and `terms`, returned by `get_dataset`.

Found by the first live check (mcp-check, 19 Nov 23:10 UTC), which reads a value through every sampled endpoint it
finds: EMODnet's DTM 2016 and 2018 layers answer depth as a positive number (87 in the central North Sea) where the
current, 2020 and 2022 layers answer -87, so those two are labelled `value: depth`; and Esri's WorldElevation3D
caches answer identify with 0 everywhere, so they never get `sample`.

## 2026-11-20: land elevation at a point, national and global

Tobler asked for higher-resolution elevation as values, not pictures. Checked live (probe rounds 16-19, now sending
an Origin header so CORS is reported, plus a browser for Geoscience Australia, whose CDN refuses GitHub's runners):

| Country | Source | How | Value read | Browser |
|---|---|---|---|---|
| England | EA lidar composite 1-2 m | WMS feature-info | London 9.55 m | yes |
| Scotland | National lidar 50 cm (2025-27) | COG on S3, 1 km OS squares | (mcp-check) | yes |
| Scotland | 18 public-sector lidar surveys | WMS feature-info | Stornoway 3.14 m | yes |
| France | IGN altimetry API (RGE ALTI) | point API | Paris 34.83 m | yes |
| Japan | GSI elevation API | point API | Tokyo 3.6 m (1 m lidar) | yes |
| Switzerland | swisstopo height service | point API, LV95 | Bern 555.5 m | yes |
| Spain | IGN MDT05 | WCS 2.0 | Madrid 648 m | yes |
| Norway | Kartverket NHM DTM | WCS 1.0, UTM33 | Oslo 4.85 m | yes |
| Germany (NRW) | DGM1 | WCS 2.0, UTM32 | Cologne 46.5 m | yes |
| Canada | NRCan HRDEM mosaic | WCS 1.1.1, EPSG:3979 | GeoTIFF returned | yes |
| Netherlands | AHN 50 cm | WMS feature-info, RD only | Amsterdam 1.31 m | yes |
| Australia | GA 5 m lidar / 1 second | MapServer identify | Sydney 20.9 m / Canberra 568 m | yes |
| US | USGS 3DEP (already in) | ImageServer identify | Washington 18.4 m | yes |
| World | Copernicus GLO-30 on AWS | COG, 1-degree files | (mcp-check) | **no CORS** |
| World | Esri copdemglo30 (already in) | ImageServer identify | Edinburgh 94.7 m | yes, Esri terms |

Decisions:
- **Two new sample methods:** `api` (point-height services, with a JSON pointer to the value) and `cog` (which file
  covers a point, then the pixel). Any `sample` can carry its own templates; the Worker fills `{url}`, the caller the
  coordinates, in WGS84 or the record's `crs`.
- **Hosts that refuse GitHub's runners** (Geoscience Australia) get `manual_check`: the record says how it was
  checked, the crawl marks it unchecked and the sweep skips it, so it isn't retired for a block that isn't an outage.
- **Scotland's WMS layers have no descriptions**, so they don't pass when crawled. Rather than loosen the quality
  rule, each survey is a curated record (18), with the layer's extent so search finds the ones covering a place.
- **Not added:** Denmark, Finland and Sweden need an account or key; Hessen refused GitHub (403); Flanders' WCS
  wants its own axis names (not yet working); Italy's TINITALY asks users to register. New Zealand is covered by the
  LINZ elevation ImageServer already in the atlas; LINZ's own 1 m COGs (STAC, CC BY 4.0) are a later addition.
- **Found on the way:** a bare `NO` in YAML is a boolean. Norway's country code is quoted.

## 2026-11-22: UK protected sites as fixed records, and fixes from Tobler's Dogger Bank screen
Tobler's first users are environmental consultants (Rob, 22 Nov). A screen of a 100 km² offshore wind site by Dogger
Bank found no protected areas, though Dogger Bank is an SAC.
- **Why records, not a crawl.** The UK crawl already held many of these layers, but under other titles, often without a
  licence, and scattered across mirrors (Defra group, MMO, consultants' copies). Tobler wants a short must-check list
  with fixed ids. So `vocab/seeds/uk-protected.yaml` (wave `spike-ukprotected`) has one record per designation and
  nation, each pointing at the designating body's own feature service, written from the live layer metadata by a
  one-off script (counts, dates, extents, name and code fields). Record endpoints have their own uid (`<id>:0`), so the
  crawled copies keep their ids; search folds nothing because the titles differ.
- **JNCC offshore** is the gap that mattered at Dogger Bank. JNCC's OGC server (mpa-ows.jncc.gov.uk) didn't answer
  GitHub's runners in 60 s; its Resource Hub has an open shapefile (OGL). Hosted as tiles (`files/jncc-offshore-mpas`,
  78 sites, 0.3 MB) through a new `files` workflow that downloads a spec's `source_url` in Actions.
- **Licences, checked one by one:** all OGL v3.0. Natural England and NatureScot from their ArcGIS items; NRW's items say
  "Open Data under OSL", so the licence and attribution come from DataMapWales; DAERA's designations from Open Data NI
  (OGL, no attribution given: OGL's own wording plus the service's "© NIEA, 2024"). Verbatim in licence_overrides.yaml.
- **Natura 2000 and the UK:** EMODnet's copy of the EEA polygons has no UK sites; the EEA centroid layer still lists
  924 UK sites from a 2013 release. Tobler's belief was right.
- **fetch_features:** small-page ArcGIS layers (NE MCZs, 3 a page) are read page by page in parallel; a WFS gets one 15 s
  wait (two 25 s waits made EMODnet Seabed Habitats fail at ~52 s); detail shards and hosted tiles are cached only when
  the answer was good (a plain cacheTtl also caches 404s for the hour: the likely cause of GEM's "tile 0_0 unreadable").
- **Hand fixes at publish time** (`atlas/hand_fixes.py`): concepts (`vocab/concept_overrides.yaml`: NSTA seismic layers
  to geology; wreck layers to heritage-site and shipping) and publisher types by publisher name for shared hosts
  (`vocab/publisher_type_overrides.yaml`: The Crown Estate is a statutory body, not a business). The publisher registry
  should absorb the second once Rob approves it.
- **Not changed: ranking.** At an offshore point, England-wide land layers whose bounding boxes reach the North Sea
  still outrank the offshore records. True footprints are the real fix (known gap); Tobler uses the ids.
- **Project outlines (20 Nov):** NatureScot's Onshore Windfarm Proposals already ranks first for power-plant in Kintyre;
  the Cnoc Buidhe miss was the layer's age (Sept 2024). The data's own date is now in `details.data_date` for the new
  records. England's NSIP boundaries (planning.data.gov.uk, OGL, daily) are hosted as tiles. No GIS layer of Scottish
  Section 36 applications was found: the Energy Consents portal lists cases but publishes no boundaries.

## 2026-11-23: the UK pack broadened (landscape, heritage, peat, farmland, flood zones, SSSI IRZs)
Tobler's example sites (wind, solar, battery) were decided mostly by landscape, heritage, peat and farmland quality, not
by nature sites. Request in the Tobler repo's docs/atlas-requests.md (23 Nov); contract note in mcp-tools.md.
- **Same pattern as 22 Nov:** 45 curated records (`vocab/seeds/uk-pack.yaml`, wave `spike-ukpack`), one per designation
  and nation, each on the designating or publishing body's own service, written by a one-off script from live metadata.
  Hosts the workspace can't reach were read through `probe` (rounds 26-31). Tagging: 45 datasets, under a cent.
- **Choices of source:** Cadw's own layers on DataMapWales rather than RCAHMW's ArcGIS copy (2021); DfC's
  "Historic_Environment_Division_GIS_Data" service, which Open Data NI lists as current, rather than its older standalone
  services; DAERA for NI's AONBs and its WHS. Scotland's National Parks and NSAs: the Scottish Government's
  maps.data.gov.scot refuses GitHub's runners (403), but its newer maps.gov.scot/server answers, so these are live records,
  not hosted copies (a hosted-files change for multi-file specs was written and dropped as unneeded).
- **WFS records:** a curated record's layer_name is `<record id>:<n>` (record ids and licence rules depend on it), so a WFS
  record names its feature type in `info.type_name`; the Worker and the viewer use it, else layer_name. Its url carries the
  type after `#`, which norm_url drops: the uid stays unique because the layer_name differs from the crawled copy's.
- **Licences:** checked one by one; two aren't open and are recorded so: Carbon and Peatland 2016 (UK Non-Commercial
  Government Licence) and Hutton's LCA (James Hutton Institute Open Data Licence; terms not read, so not marked open).
- **SSSI IRZ decoding** from Natural England's own checker (step2.html splits the code; templates give each level's text);
  all 208,189 zones decode (3,120 distinct codes). `vocab/sssi_irz_codes.json` and `docs/sssi-irz-codes.md`. Natural England
  changes the zones every two months: if a digit appears with no text, re-read the templates (probe round 28 has the list).
- **Landing pages that answer:** Historic England's site and HES's portal refuse bots (403) and SEPA's data page has moved
  (404), so their records link to the ArcGIS item or the service directory instead.
- **Live check (mcp-ask, 23 Nov 23:48 UTC):** all 45 returned features at a known place, 0.2-1.8 s (IRZ 4.4 s).
- **Gaps:** Dark Sky Parks (no national layer), Scotland's Local Landscape Areas (Spatial Hub, not checked), Cadw
  battlefields, NI flood maps and farmland classification. Not added because not asked: England Peat Map, Wales unified peat.

## 2026-11-24: UK contamination screening, step 1 (old sources and receptors)
Thinking in the project doc `claude/contamination-and-pollution-screening.md`; Tobler's reply in
`claude/contamination-tobler-reply.md`. Rob passed the reply on: all three kinds in two steps, UK then US then the EU
register, new concepts and a re-tag, radon only if OGL, old maps as a link only, a coverage field per record.
- **16 curated records** (`vocab/seeds/uk-ground.yaml`, wave `spike-ukground`): EA and NRW historic and authorised
  landfill, the Mining Remediation Authority's coal high and low risk areas, EA and NRW closed mining waste, EA and NRW
  source protection zones, UKHSA radon (1 km), and every council contaminated-land layer the atlas found that answers
  (Derby, Lambeth x2, Sheffield, Clackmannanshire; Carlisle refuses GitHub; York's register layer was taken out because its only feature is "test data"). Scotland and NI have no national
  landfill or contaminated-land layers; the "Potentially Contaminated Land" thought to be Scottish Government's is
  Clackmannanshire's.
- **Completeness, not "coverage":** Tobler asked for a coverage field. Dataset details already have `coverage` (extent
  size), so the new field is `completeness` (complete | partial) with `completeness_note`, plus `nation`, in every
  curated UK record's endpoint info (85 records; the 69 from 22-23 Nov too, ids unchanged).
- **Licences are the main finding.** Only 4 of 17 are open (coal high risk, both SPZ, NRW mining waste). EA landfill is
  under the EA Conditional Licence (commercial use allowed; one-year term; personal data in licence-holder fields). NRW
  says it doesn't grant re-use of its full landfill data. Radon: UKHSA's current item names no licence, its 2015 copy says
  OGL, BGS's underlying data is under BGS's licence: not open until UKHSA confirms (Rob). Others state none.
- **Concepts** (groundwater-protection narrowed after the first re-tag: aquifer geology and North Sea CO2 storage maps had got it; re-tag of its 2,461 datasets $0.24, so $1.79 in all): contaminated-land, landfill, mining-legacy, groundwater-protection, pollution-source, air-quality-area;
  brownfield, waste, water-quality and air-quality narrowed. New tag-workflow options `RETAG_CONCEPTS` and `RETAG_TITLE`
  tag chosen datasets again (newest tag wins). Re-tag of every wave: 15,773 datasets, **$1.55** (Europe 0.72, US 0.34,
  CANZ 0.20, UK 0.11, EMODnet 0.11, global 0.06, Africa 0.01). The CANZ run file still held November's batch id, so its
  first run re-downloaded that batch (no spend) and re-dated those tags; re-run with the id cleared. Side effect: the
  sweep's re-tags of 2 CANZ datasets (88ad6f9067b6c11f, 3cf30612522516bd) are now older than the re-dated wave tags.
- **Builds broken 07:34-08:30 UTC, fixed.** The sweep records a publisher text edit with a blank title or abstract
  when it didn't read one; combine copied the blank over the original (306 titles, 7 abstracts), and the viewer and MCP
  builds crashed on it. The live site and server kept last night's data throughout. Fixes: edits replace text only with
  real text; both builds treat non-string text as empty; deploy-mcp stops when its data build crashes (pipefail), and
  never saves or reads an empty hashes file (the failed runs had saved one, which broke the next deploys). Result: one
  full D1 reload.

## 2026-11-24 (afternoon): UK contamination screening, step 2 (current pollution), and two licence calls
- **Rob's licence calls.** Radon: accepted as OGL, so `open` true (UKHSA's 2015 copy says OGL; the current item says
  nothing). EA landfill: the Conditional Licence is accepted for screening (site names and dates, personal fields left
  out). It stays `open: false`, because the licence isn't an open one; the acceptance is written into `terms`, so Tobler
  can see both facts. The alternative, marking it open, would have hidden the one-year term and the personal data.
- **6 curated records** (`vocab/seeds/uk-pollution.yaml`, wave `spike-ukpollution`, tags $0.00): SEPA granted
  authorisations (all of Scotland, OGL), NRW installation and waste permits (not open: NRW licence), DAERA confirmed
  pollution incidents per 1 km square (OGL), DAERA trade discharge consents (no licence stated), and NIEA's Historical
  Land Use Database (OGL), which fills step 1's Northern Ireland gap.
- **England left out on purpose.** The EA publishes its permits (industrial, waste), Category 1-2 pollution incidents and
  the Pollution Inventory only as ZIP downloads under the Conditional Licence; no service. Adding them means the atlas
  hosting EA files, which is redistribution: Rob's call. The Pollution Inventory's conditions limit it to internal or
  personal use, so it can't go in a commercial product at all.
- **Not available:** SEPA's SPRI (no longer a map layer; a 2018 shapefile remains), Defra's national AQMA map (token
  required), NRW's incidents (download). AQMAs therefore come from council layers only, tagged `air-quality-area`.
- **No wider re-tag needed:** step 1's vocabulary already covers step 2 (`pollution-source`). The 2 CANZ datasets whose
  sweep re-tags are shadowed (above) were left: fixing them means rewriting a results branch by hand, for two records.

## 2026-11-24 (afternoon): US contamination screening (EPA's national layers)
- **10 curated records** (`vocab/seeds/us-contamination.yaml`, wave `spike-uscontamination`, tags $0.00): Superfund NPL
  boundaries and status points, all SEMS sites (NPL and non-NPL), ACRES brownfields, RCRA corrective action boundaries,
  TRI facilities, ICIS-Air sources, NPDES major and all NPDES permits, RCRA TSD facilities. All from EPA's own ArcGIS
  Online items, all public domain. Publisher type central-gov.
- **Completeness is per programme.** "Complete" means complete for EPA's federal programme; state cleanup lists are
  separate, so Tobler should say "none in EPA's national records". Partial: ACRES (only EPA-funded brownfields), ICIS-Air
  (many minor sources are state-only), RCRA corrective action boundaries (only Regions 1, 3, 4, 7 and 10 have loaded any:
  found when Houston came back empty and the layer had no Texas features).
- **Left out:** RCRA hazardous waste handlers (900k, mostly small generators), Cleanups in My Community (overlaps the
  others, with coded categories), EPA radon zones and sole source aquifers (only third-party copies found).

## 2026-11-24 (evening): hosting the EA's downloads; storm overflows and the England Peat Map
- **Rob's go (1 and 2 of the hosting scope, `claude/hosting-uk-downloads-scope.md` in the project).** Three EA downloads
  hosted as tiles: industrial installation permits (6,333), waste site permits (19,092), serious pollution incidents
  2001-2026 (17,507). The EA Conditional Licence allows publishing and commercial use; its special conditions add a
  one-year term and responsibility for personal data.
- **Personal data is left out, not passed on.** Operator, licence holder and contact names, phone, fax, email and street
  addresses are dropped (spec `columns` is a keep-list, so a new EA column can't leak in). About 8% of installation
  operators are private individuals. The point, permit number, site name, activity, status and dates stay.
- **Superseded, consolidated, regulatory-change and refused permit versions are left out** (administrative duplicates).
  Ended permits (surrendered, revoked, expired) stay: they mark past activity, which matters for contamination.
- **files.py learned**: MS Access tables in a zip (pure-Python access-parser, no ODBC), joins from other tables (activities
  per permit, licence type names, pollutants per incident), projected coordinates (BNG to WGS84 with pyproj, in Actions),
  per-spec tile size (1° here, so a fetch reads one small tile, not all of England), and data_date = download day.
  Database date-times are written as dates. YAML 1.1 reads a key called `on` as true, so joins use `key`.
- **Monthly refresh** on the 3rd (runs/files-monthly.env: the EA files and NSIP). Runs started with the workflow token
  don't fire workflow_run, so the files job starts spike-files, pages and deploy-mcp itself and waits for each
  (`publish` input tests it by hand). A failed download stops the run before anything is written.
- **13 curated records** (wave `spike-ukwaterpeat`): eight English water companies' live storm overflow layers (CC BY 4.0;
  publisher type business), the 2025 annual returns for England and Wales as mapped by The Rivers Trust (OGL, all 11
  companies), Scottish Water's live layer as republished by The Rivers Trust (not open: all rights reserved), and three
  England Peat Map layers from Natural England (OGL): peaty soil extent, depth observations, restoration register.
- **Probe:** a `FULL ` line keeps a small download as `N.bin`. Round 40 put the EA files (with operator names) on the
  public results branch for about ten minutes until round 41 overwrote it; the probe file now warns against it.


## 2026-11-24 (evening): the sweep's time limit now actually stops it

- **The bug.** The 24 Nov night run took 307 minutes on a 240-minute budget, 43 minutes short of the job's 350-minute
  timeout. The time check sat at the top of each service's task, but `asyncio.gather` starts all 45k tasks at once and
  they only queue for a connection after that check, so every service passed it at minute zero. The limit never bit;
  earlier nights just happened to finish in time. The 18 Nov "4.5 minutes over" was the same thing in the second look.
- **The fix** (`run_checks` in atlas/sweep.py): a service waits for one of 256 slots (16 in the second look) before it
  looks at the clock, and anything still running 2 minutes after the first pass's end (or at the deadline, in the second
  look) is cancelled. A cancelled service records nothing, so it stays due and is first in line tomorrow. REPORT.md says
  how many were cut. The second look interleaves hosts so retries queued on one host can't overrun its 3-minute stop.
- **Tested** with a fake check that holds the client's connection limits (2,000 services on 20 hosts): old code 100 s on a
  30 s budget, new 28 s with 216 cut; hung retries cut at the deadline (old code was still running after 10 minutes).
  A real 3-minute sweep of *.arcgis.com services stopped at 2 min 58 s with 2,421 of 5,000 due checked.
- **What to expect:** a slow night now checks fewer than 45k services instead of overrunning; the rest roll to the next
  night. Watch `services_checked` against `services_due` in history.csv.

## 2026-11-24 (night): best-in-class list and the fill wave

- **Why.** The publisher registry's weekly list was sorted by number of services, so it surfaced volume (Brisbane City
  Council) rather than the standout sources Rob had in mind. Split agreed with Rob: "trusted" (authoritative for its own
  data) should become mostly automatic; "best in class" is a short hand list (`vocab/best_in_class.yaml`, not used by
  the pipeline yet) whose own services should lead broad searches. Issues #2-#13 stay open until the automatic rule
  replaces them (closing them would decline everything unticked; open, they also hold back the weekly lists).
- **Fill wave** (`spike-fill`, `vocab/seeds/fill.yaml`, published last so no existing id changes): NASA GIBS (WMS,
  WMTS), NASA Earthdata GIS and Disasters (by ArcGIS Online owner), FIRMS 24-hour CSVs, USGS National Map (5 servers)
  and earthquakes (server and feed), EFFIS, GloFAS, Copernicus Marine, Smithsonian GVP, WRI, the rest of SoilGrids,
  Met Office (its own ArcGIS Online organisation), World Bank boundaries. 5,100 datasets, 463 passing, tagged for $0.03.
- **Bug found on the way:** ArcGIS Online searches now bracket the query. `owner:A OR owner:B type:X access:public`
  let the OR escape the type filter: the first run harvested 119,745 items and was cancelled before publishing.
- **What didn't come through, and why:**
  - Most failures have no description: GIBS (2,884 layers, 1 with a description), Smithsonian GVP (399 feature types),
    SoilGrids depth layers, WRI. The quality bar is doing its job. GIBS can be fixed properly: each layer's
    `layer-metadata/v1.0/<id>.json` names its NASA CMR collections, and CMR holds NASA's own summary for each.
  - Copernicus Marine: 84 MB capabilities, over the client's 30 MB cap.
  - GloFAS answered 502 during the crawl (fine before and after); USGS mineral resources (mrdata) disallows crawlers.
  - Not found or refused before the crawl: Bureau of Meteorology (403 to GitHub), KNMI (data platform needs a key),
    TNO/NLOG (no public service found), SEDAC's geoserver (timed out), NEO, World Bank map services (none).
    volcano.si.edu's website answers bots with a verification page; its GeoServer is open.

## 2026-11-25: The hosted OpenStreetMap copy moves to the atlas

Tobler built a copy of the OpenStreetMap kinds its site checks use, because all three public Overpass servers timed out
on a real site. Rob agreed the split (design: project doc `claude/osm-copy-design.md`; request: Tobler's
`docs/atlas-requests.md`, 25 Nov): hosting and publishing is the atlas's job, asking for it and reading it is Tobler's.

- **The atlas owns** the public R2 bucket `atlas-data` (custom domain `data.asktobler.com`, CORS for range requests),
  the build, the refresh, the licence and the records. `atlas-backup` stays private and separate, so a public bucket
  can never expose a backup.
- **Tobler owns** the kinds and tags (`catalogue/osm-snapshot.json`), the reader and the Overpass fallback.
- **The build is Tobler's, moved unchanged** (`osm/build.py`, `plan.py`, `publish.py`, `r2-s3-env.sh`): same Geofabrik
  extracts (the smallest under each market's roots), `osmium tags-filter`, FlatGeobuf with a packed Hilbert R-tree and
  GeoParquet 1.1 per extract and group, manifest uploaded last. Only additions: `max_rss_mb` in each extract's stats
  (to size the US build) and an optional `files.<group>.parquet` path in the manifest. Checked by rebuilding Tobler's
  test fixtures with the atlas scripts: output identical feature for feature, and Tobler's 17 reader tests pass on it.
- **A copy of the spec, with a check, rather than reading Tobler's file at build time.** `osm/spec.json` is what gets
  built; `osm/check_spec.py` fetches Tobler's file from main and stops the build if kinds, groups, keep_tags or version
  differ. A failed build leaves the last release live, which is better than silently building kinds nobody reviewed.
  Markets live only in the atlas's copy.
- **Run like the rest of the atlas:** `runs/osm.env` (push to run; `PUBLISH=no` builds and reports only), weekly crons per
  market gated by `runs/osm-weekly.env`, reports on `results/osm` (report, manifest and the record as it would be written).
- **One record per market** (`osm-copy-<market>`, `vocab/seeds/osm.yaml`, wave `spike-osm`), written by `osm/record.py`
  after each published build. Its abstract carries no counts or dates, so a weekly refresh doesn't need re-tagging; the
  release, data date, feature counts and a coarse outline go in the endpoint details. Licence via
  `vocab/licence_overrides.yaml` (host `data.asktobler.com`, layers `^osm-copy-`): ODbL 1.0, open, credit
  "© OpenStreetMap contributors", share-alike for derived databases. The record id follows the manifest URL: moving the
  domain changes it (a contract note first).
- **The first publish waits for Rob**, so the two workflows never both write to the bucket (same release folders).

## 2026-11-25 (evening): old OpenStreetMap releases expire by an R2 lifecycle rule

- **Decision (Rob set the rule):** objects under `osm/20` in `atlas-data` are deleted 30 days after upload. Chosen over a
  cleanup step in the workflow: nothing to maintain, and it can't go wrong in code we write.
- **Prefix `osm/20`, not `osm/`:** only the dated release folders match. The manifests sit at `osm/<market>.json`, so even
  if publishing stopped for months the manifests would stay.
- **30 days, not 14:** a manifest can point into a release up to 14 days old (`carried`), and the next weekly run is up
  to 7 days away, so live files can be about 21 days old. 30 leaves a week's margin and keeps the contract's two weeks.
  Cost: about four releases kept per market instead of two, roughly $4-5 a month at four markets.
- **Risk and guard:** if weekly publishing stops for a month, the rule deletes files the live manifest still names
  (Tobler would fall back to Overpass). `osm/health.py`, run nightly in the sweep, warns at a manifest over 10 days old or
  files over 23 days old, and reads the rule back from the Cloudflare API so a changed rule shows up too.


## 2026-11-25 (night): open licences given as URLs
- **Bug:** `OPEN_LICENCES` matched "creative commons" and "public domain" only with spaces, so licences given as URLs
  (`https://creativecommons.org/licenses/by/4.0/`, `.../publicdomain/zero/1.0/deed.nl`, dcat-ap.de `dl-by-de`) weren't
  open. Most of PDOK, Australian state portals and NZ councils give licences this way. It also counted CC BY-NC and
  BY-ND as open.
- **Fix:** `quality.is_open_licence`: open licence named (words or URL; adds ODC, Etalab, Datenlizenz URLs, "publiek
  domein", "Namensnennung") and no NC or ND term ("commercial and non-commercial" doesn't count as NC). Used by the
  crawl's score, and at publish time by `licences.recognise` in combine.py, so every wave gets it without a recrawl.
- **Upgrade-only at publish,** except where the text names NC or ND: a crawled `open_licence` can come from a layer's
  own licence text, which the dataset row doesn't carry (e.g. "© State of Queensland" rows), so a dataset text that names
  nothing open doesn't undo it.
- **Effect on the published set (local build):** 14,432 datasets now open, 296 no longer open (NC or ND named). Mostly
  AU, NZ and NL. Curated records unchanged. Known small miss: 29 Brandenburg datasets credit a colour scheme as
  CC BY-NC-ND while the data is dl-de/by; they read as not open (wrong in the safe direction).
- **Not changed:** `q_pass` in the wave files. The crawl gave these datasets 5 licence points instead of 10, so a few
  near the bar still fail; they'll pass on their next crawl.

## 2026-11-25 (night): pollution screening for the US, Netherlands and Australia; Worker reads OGC API Features
Rob's go after the gap review (project doc `claude/pollution-sources-gap-review-2026-11-25.md`). Contract note in
docs/mcp-tools.md (25 Nov night) lists every record id.
- **Order changed from the handover.** The EU industrial emissions register was next, but for the four focus markets it
  only adds the Netherlands, and EEA's servers (sdi.eea.europa.eu, air.discomap, industry.eea) didn't answer GitHub's
  runners on 25 Nov (probe rounds 45-46; discodata answered 502). The Netherlands, Australia and the US gave more for less.
- **US (11):** EPA UST Finder releases (licence not stated: state-sourced, credits name ASTSWMO, so the federal-work
  inference isn't applied), USACE Formerly Used Defense Sites (points, boundaries, munitions response sites), EPA
  nonattainment areas for the 7 standards still in force with a nonattainment area (revoked 1979/1997 ozone and 1997
  PM2.5, and CO and NO2, which are maintenance only, left out).
- **Netherlands (7, all open):** Kadaster WKPB Wbb decisions (WBA only, through a fixed filter), RIVM E-PRTR releases,
  RIVM groundwater protection areas, waterwingebieden and bore-free zones, Zeeland and Noord-Holland former landfills.
  Not used: BRO SLD/SAD (WMS only, CC0: could be hosted from PDOK's download later), REV production installations
  (PDOK's OGC API copy has lat and lon swapped: [51.77, 4.18]; no names either), Bodemloket (no open service).
- **Australia (9 + NPI hosted):** EPA Victoria Priority Sites Register, NSW EPA notified sites, CLM record of notices and
  licences, Queensland environmental authorities, Tasmania EPA regulated sites, Geoscience Australia waste facilities
  and mine waste. NPI's WFS publishes no feature types, so the facilities GeoJSON (CC BY 4.0) is hosted (files
  workflow) with business names, ABN/ACN, street address and website left out (some facilities are family farms).
  Not used: WA DWER-059 ("Custom (Active Acceptance)", SLIP personal-use licence), Queensland EMR/CLR (not published).
- **`nation` is the jurisdiction a record covers**, so Australian state records carry the state name; a complete state
  record must not read as "none in Australia".
- **Worker: OGC API Features (`ogc-api-features`).** CRS84 by default, so no axis-order or projection question.
  `info.query` adds a fixed filter (PDOK's queryables, e.g. `grondslag_code=WBA`). The sweep checks it with a plain GET
  of the collection; the viewer labels it. Alternative considered: a WFS 2.0 request with lat/lon axis swapping in the
  Worker; OGC API is simpler and PDOK's main API now.
- **Worker: WFS answers in a projected CRS fail.** Found on PDOK's MapServer WFS: it refuses CRS84 and, on the 1.0.0
  fallback with EPSG:4326, answers in RD metres. fetch_features used to return those as features. Now any WFS/ArcGIS
  answer whose first 20 features have a coordinate outside degree range counts as a failed attempt. Lat/lon swaps
  inside the degree range (the REV case) can't be caught this way.
- Probe rounds 45-51. UK past land use (Tobler's 24 Nov request) is not built: BGS 50k artificial ground's licence
  statements conflict (OGL on one BGS record for the WMS, "personal, non-commercial" on data.gov.uk, BGS licence for the
  vector) and no official EA aquifer designation service was found (council and consultant copies only). Rob's call.

## 2026-11-26 (evening): the sweep finds curated endpoints by their layer address

**Bug, found while answering Tobler's flood zones request.** A crawled endpoint's uid is a hash of its layer URL and
real layer name; a curated record's endpoint is named `<record id>:<n>` (so its record id stays fixed), which gives it
a uid no crawled layer can have. The sweep looked endpoints up by uid, so every curated ArcGIS and OGC endpoint came
back "missing" (when the service also had a crawled copy that matched) or "unmatched" (otherwise) on its first visit.
On 26 Nov that was 51 missing and 60 unmatched of 341 curated endpoints, including the England flood zones, the
protected sites, the heritage layers, SEPA flooding and the storm overflows. "Missing" counts as a failure: the first
retirements (NI Ramsar, failing since 23 Nov) would have come about 7 Dec, and Tobler would have lost them from its checks.

**Fix:** `match_key` in atlas/sweep.py. A curated endpoint is found by `norm_url` of its layer URL, a crawled one by
uid as before. Curated endpoints now also get the weekly data check credited, and are left out of publisher-text
tracking, since their title and description are ours. Tested by checking 33 curated ArcGIS Online endpoints live: before,
33 unmatched and no data checks; after, 33 ok, 33 data checks ok, no retags; applied over the 26 Nov state, the failing
ones reset to 0. The next visit (failing ones are due every 3 days) clears them.

## 2026-11-27 (afternoon): first NL publish of the OpenStreetMap copy; sweep counts failures per organisation on shared hosts

**NL published** on Rob's go (16:10), run 46031400709: 12 of 12 extracts, none carried, 12.4M features, 4.19 GB
FlatGeobuf, 1.69 GB GeoParquet, release `osm/2026-11-27/`, data as of 26 Nov 21:21 UTC. Probe round 59: manifest 200
with CORS for asktobler.com; range reads in Noord-Holland and Flevoland (the two extracts refused on 26 Nov) answer 206
with FlatGeobuf and Parquet magic bytes, WGS 84. `nl` joins `runs/osm-weekly.env` straight away, so its Saturday 07:11
cron rebuilds it tomorrow, about 15 hours after this one. Accepted: refusals look tied to runners, not load, and a
refused run publishes nothing (the last release stays live).

**Sweep: the host cut-off counted a whole shared host.** On 27 Nov services2.arcgis.com gave ten network failures in a
row (most of the 896 services checked there belong to one organisation, `dEKgZETqwmDAh1rP`), and the sweep stopped
knocking: 859 services were recorded "host down" without being tried, the second look only retries 40 per host, and
resolving fell to 98.0%. A live recheck that afternoon found 1,326 of 1,334 services2 services fine (8 real publisher
errors). **Fix:** `host_key()` in atlas/sweep.py: on ArcGIS Online's shared hosts (`services*`, `tiles*`,
`features*.arcgis.com`) the unit is host plus organisation (the first path segment), for the cut-off, the second look
and the host-down rule (so the 30-day retirement still applies when one organisation's services go down together).
Everywhere else it is the host name, as before. The report's "hosts with most failing endpoints" still counts by host
name. Alternative considered: recording cut-off services as not checked (left due) instead of failed; rejected because
a dead host's endpoints would then never build up the failed checks that retire them. Tested with a simulated run (one
organisation failing on the network beside three healthy ones on the same host, plus a dead ordinary host): only the
failing organisation and the dead host were cut off.

**FEMA NFHL is checked by hand.** hazards.fema.gov reset or timed out the sweep's connections (service and landing
page) on 27 Nov, as it did on spike run 2 the day before; its robots.txt already disallows automated checks. Both
endpoints of `043582eb571bb87f` now carry `manual_check`, like the Geoscience Australia elevation records, so the sweep
leaves them out and the spike doesn't drop the record when FEMA refuses the runner. Tobler's one small query per site
is unchanged. TCEQ's records answer "robots" and were already safe.

## 2026-11-28 (evening): the first four items of the sustainability review

The 27 Nov review found that nothing catches a wrong result on a green run. Its first four items, done together.
Item 2 went first because the sweep's first retirements are due about 2 Dec.

**A cap on retirements (atlas/sweep.py).** If more than `RETIRE_CAP` endpoints meet the retirement rule in one run,
none are retired: they stay failing, REPORT.md says how many came due, `RETIRE_HELD` is written, and the workflow fails
in its last step, after the state and report are published. The default is 3,000. The state on 28 Nov (11,820 failing,
none retired) projects 47 on 2 Dec rising to about 2,100 on 11 and 12 Dec, the backlog from the first full pass, if
everything failing now stays failing. Both sweep bugs so far would have shown as a burst: 26 Nov's would have retired
51 curated endpoints, 27 Nov's marked 859 services down in a night. A count alone wouldn't have caught the 51, so:
**the sweep never retires a curated record's endpoint.** It lists those in REPORT.md instead. A person wrote the
record and a person should retire it. Alternative considered: a cap per host. Rejected: a whole host dying is the
commonest real retirement (inspire.govconnect.de has 2,220 failing endpoints). To let a large real batch through, set
`RETIRE_CAP` in runs/sweep.env for one run, then empty it again. history.csv gains `retire_due`, `retire_held` and
`curated_due`.

**A dated copy of the liveness state (backup workflow).** results/liveness is one force-pushed copy. After every sweep
the backup workflow saves state.parquet (about 16 MB) to the `liveness-backup` release, named by sweep date and content
hash, keeping the newest 30, and to R2 `atlas-backup/liveness/`, keeping all (about 6 GB a year, pennies). To restore,
push a saved copy back as state.parquet on results/liveness.

**Tests (tests/, `python -m pytest tests`, workflow `tests`).** No network, no secrets, a few seconds.
- `test_publish.py`: atlas/combine.py on a fixture of 221 real datasets (under 1 MB; built by
  `tests/make_publish_fixture.py`, which keeps a few datasets for each change the publish step makes; `WHY.json` says
  why each is there) against its recorded output, `tests/golden/publish.json`. Any difference fails. A meant change is
  accepted with `UPDATE_GOLDEN=1` and shows as a diff of the golden file in the commit. Nine plain-word checks sit
  beside it (NC and ND licences aren't open, retired endpoints come out, no blank titles...) so a golden file accepted
  in a hurry can't hide a broken rule. The fixture covers 98 distinct results of the 166 rules in
  licence_overrides.yaml: the rest match nothing published or give the same result as another rule. The real state had
  no retired endpoints, so four are retired by hand in the fixture.
- `test_sweep_retire.py`: the retiring rule, the cap, the curated guard, revival.
- `test_cells.py`: the cell keys. It runs the Worker's own spatial-index block (read out of worker/src/index.js by
  `tests/cells_driver.mjs`, not copied) and atlas/api_data.py on 3,055 extents and areas, and checks both put an extent
  in the same cells and that a dataset meeting a search area is always found by the SQL the Worker writes for it.
- **The pages workflow runs the tests before it builds the viewer**, so a failing test stops a publish (and the MCP
  deploy that follows it). The cost: a vocab edit that changes a fixture dataset needs the golden file updated in the
  same push.

**Pinned dependencies.** `constraints.txt` holds exact versions of every Python package any workflow installs
(resolved 28 Nov for Python 3.12); each workflow sets `PIP_CONSTRAINT: constraints.txt`, so every `pip install` in it
obeys without changing the install lines. requirements.txt still says what the code needs. wrangler is pinned to
4.169.0 where it was `wrangler@4`. Alternative considered: a full lock file with hashes; more to maintain than this
needs, and the extra packages (osmium, pyogrio, rasterio) are installed ad hoc in single workflows.

**OSM copy: a refused plan job plans from a kept plan.** Both of 28 Nov's first weekly runs (started by GitHub about
nine hours late) failed in the plan job with curl exit 7: Geofabrik refused the runner, as on 27 Nov. The index only
says which extracts exist, so each run that gets it now keeps its plan on results/osm (`plan-<market>.json`, with the
market's roots and skip list), and a refused plan job reuses it (`osm/kept_plan.py`), unless the market's definition
has changed since. The build jobs run on other runners with their own backoff. A market has no kept plan until its
next good run.

## 2026-11-28 (evening): the OpenStreetMap copy is rebuilt every three months

Rob: the site checks need the kinds (B roads were the reason for wanting a new build), not last week's edits; once
every three months is enough. Weekly also meant four markets leaning on Geofabrik, which refuses runners often
enough that both first weekly runs failed.

- **Schedule:** 05:41 UTC on the 1st (uk), 2nd (nl), 3rd (au) and 4th (us) of February, May, August and November;
  markets listed in `runs/osm-quarterly.env` (renamed from osm-weekly.env). Fixed dates, not "first Saturday": cron
  can't say that, and one market a day keeps them apart. A release between runs is a dispatch with `publish=yes`.
- **The lifecycle rule had to change with it, from 30 days to 200** (Rob, in Cloudflare). Releases are now live for up
  to 92 days, and an extract a run can't build is carried from the release before, which must then last another 92.
  `CARRY_DAYS` goes from 14 to 100, so 100 + 92 fits under 200 with a week to spare. At 30 days the rule would have
  deleted the live UK files on 26 Dec. Cost: about two releases kept per market instead of four weekly ones.
- **Health check** (`osm/health.py`): warns if the rule under `osm/20` is shorter than 200 days, if a manifest is over
  100 days old, or if it points to files over 170 days old.
- **Wording:** the manifest's `about`, the record's abstract and `info.refresh` (`quarterly`) change at each market's
  next publish. Contract note in docs/mcp-tools.md.
- `tests/test_osm_schedule.py` checks that each cron picks a market and that the three numbers above fit together.
- `runs/osm.env` still names osm-weekly.env in a comment: editing that file starts a build, so fix it the next time
  the file is used.

## 2026-11-29 (morning): a moved curated layer keeps its record id, and the sweep reports it the same night

**What happened.** Natural England republished its SAC service on 27 Nov at 17:42 UTC with the layer at id 1; layer 0
answers "not found". Tobler's England SAC check read "not checked" (HTTP 400) for every English site from then on, and
nothing on our side said so.

**Why the sweep missed it, three ways.**
- Curated services were on the 7-day cycle like everything else. The last visit was 03:44 on 27 Nov, hours before.
- When a service's only layer changes, the visit found none of its known layers and returned layers, which reads as
  "unmatched", a status that counts as answering. So even the next visit (about 4 Dec) would not have flagged it.
- Curated endpoints are found by address (26 Nov), but `norm_url` drops the fragment, so every WFS layer on a server
  (`.../ows#name`) had the same key: a removed WFS layer would still have read "ok".

**Decisions.**
- **Pinned ids** (`vocab/record_ids.yaml`, read by `record_id` in atlas/datasets.py): record slug to id. An id is a hash
  of the first endpoint's address, so repointing `uk-ne-sac` would have changed `a9cad137cd6e2466` to `7a1667c9da4c181d`
  and broken Tobler's check. Alternative considered: give curated records ids from their slug. Cleaner, but it changes
  every published curated id at once, a contract change for every check Tobler holds. Pins touch only records that move.
  The pin file is validated (16-hex ids, no id twice); a test checks each pin names a curated record and that the SAC pin
  is the id the old address gave.
- **Curated services are due every night** (`DUE_CURATED = 1`), ahead of failing ones, so the 45k cap never pushes them
  out. About 110 services, a few minutes a night.
- **A curated layer not found by its exact address is "missing"**, not "unmatched": we wrote the address, so a miss is
  real. Crawled endpoints keep the "unmatched" rule (a parsing difference or a restructure we can't attribute).
- **OGC layers match with their fragment** (`layer_key` in atlas/sweep.py).
- **REPORT.md lists every curated endpoint that isn't answering, at the top, on the first miss**, with the record id and
  what to do. The 14-day "failing long enough to retire" list stays as it was. history.csv gains `curated_not_ok`.

**Also found.** 21 curated endpoints still carried a false "missing" from the 26 Nov night run (before that evening's fix),
and 48 an "unmatched" from 23 to 26 Nov: the 27-29 Nov visits that would have cleared them didn't all happen (the 28 Nov
run checked 19,651 services and none ran on the night of 28-29 Nov). They aren't real: every one that the workspace
could reach answered on 29 Nov. They clear on the next sweep, run by hand on 29 Nov. The viewer showed those as "not
answering"; Tobler doesn't read endpoint status, so it was not affected. Handover's "curated records read ok on 27 Nov"
was only true of the ones visited that night.

**Checked:** 37 tests (10 new). A dry run of the new sweep on the real state for the Natural England, NatureScot and NRW
hosts: SAC England reported missing, the stale entries on those hosts cleared. spike-ukprotected run 4: 24 of 24 records,
same ids, SAC on layer 1; pages and deploy-mcp passed; `mcp-ask` fetch_features round the Wirral returns the Dee Estuary
SAC, matching a direct query.


## 2026-11-29 (morning): one queue, a shorter handover, curated records as a tier, and Rob's topic idea

**Ways of working (Rob asked for it cleaner and shorter).** The handover had four work lists (the sustainability review,
"Known gaps", a "still open" list per wave, and the STAC note in the project) and had reached 52 KB, most of it run-by-run
history that every new chat had to read first. Now: one queue, a "Due" table of dated checks, one list of Rob's calls, and
component sections with facts only. Run-by-run notes go here, not into the handover, which stays under about 20 KB. The
old sections are kept word for word below, under "Handover history".

**Order changes.**
- Checks that fail a run come first, before 2 Dec's first retirements and 3 Dec's first files refresh, so they are tested
  on real events. They gain a dead man's switch: 28-29 Nov had no sweep and nothing noticed, and a check inside a run
  can't catch a run that never started.
- "A week or two unattended" is a watching period. It holds new waves, not ranking or the curated work.
- Ranking now comes before STAC and the R2 move. It is the biggest gap Tobler feels (curated records rank below local
  layers), and STAC records would otherwise join the same problem.
- Rob's open calls are gathered into one sheet for one sitting.

**Curated records (proposal, not built).** About 250 records over 11 small waves, each with its own run file, tag file and
two branches. Proposed: one `spike-curated` wave (`SEEDS` already takes several files; ids are fixed by endpoint, and
Tobler reads ids and keywords, not wave names), a published register of curated records (country, topic, checks served,
completeness, licence status, last read), and a quarterly re-read of counts, fields and licence text. To confirm before
building: nothing in mcp-tools.md or the golden test depends on the wave names, and the tags carry over (re-tagging is
under a cent).

**Rob's idea: per-country topic sources Tobler users can swap (not in the queue; needs the Tobler chat).** Tobler's
`catalogue/checks.json` has 62 checks over 13 topics; each check lists, per region, the atlas ids that answer it. Today
that table is hand-written and covers the UK, parts of the US, NL and AU. The idea: fill it for every country, with the
model proposing, and let users swap services per topic in the workspace. First thinking:
- **Split facts from choice.** The atlas owns the candidates for each check and country (what exists, who publishes it,
  licence, live or not, coverage, how well it fits, and why). Tobler owns the selection: defaults plus each user's swaps.
  The bridge is a table keyed by check id and country, not hand-copied ids.
- **The model proposes, rules decide.** Retrieval is deterministic (`find_datasets` with the check's concept and search
  words, home country, geometry). Haiku ranks the shortlist with structured output (fits the check, authority,
  completeness, field to name features). Rules then gate it: answers, licence known, the right geometry, the named field
  exists, covers the country. Nothing passes on the model's word alone.
- **Evaluate first.** The UK, NL and AU picks already made by hand are ground truth: hold some back and measure whether
  the pipeline finds them before trusting it elsewhere. Measure missed authoritative sources, not just agreement.
- **Honest gaps.** A country with no good source for a check stays "not checked", not filled with a weak layer.
- **Trust in the UI.** Each choice shows publisher, licence, status, and default or user-chosen; a run records which
  services it used and why, so a swapped source shows in the evidence.
- Cost is small: 62 checks by about 200 countries is about 12k decisions, a few dollars at batch rates.
- Depends on ranking (queue item 4) and the curated register (item 3).

## 2026-11-29 (morning): checks that fail the sweep on a wrong result

`atlas/watch.py` runs at the end of each sweep and fails the run (so GitHub emails Rob) when a result looks wrong:
a missed night, the resolving rate under 97% or down half a point, a new curated endpoint not answering or due to
retire, OSM copy ages, the monthly files refresh, a re-tag batch error. Rules in the handover ("Components").
- **Fire on a change, not a state.** A curated record that stays down would otherwise turn every night red, and a
  check that is always red gets ignored. A standing problem is a note in REPORT.md; a new one fails the run.
- **Publish first, fail last**, as with the retirement cap: the state and report are always written, and pages and
  backup run whatever the sweep's result.
- **Thresholds from the real history**: resolving 98.7%, 98.0%, 97.9% on 26-28 Nov; the 97% floor and 0.5-point drop sit
  just outside that. If they prove noisy, change the constants, not the rule.
- `|| true` audit: of 31 lines, the two in the sweep's re-tag step hid real failures (now `RETAG_FAILED`). The rest copy
  optional logs, allow an empty commit, or read an HTTP code on purpose, except two in osm.yml (record and kept plan),
  left for the next osm change.
- **Not solved: a run that never starts.** watch.py sees a missed night only when the next sweep runs; a GitHub outage
  stops both. That needs something outside GitHub (Rob's call).

## 2026-11-29 (morning): Rob's calls, answered in one sitting

- **Unread terms: Claude reads them and proposes** (Hutton Open Data Licence, Historic England's hub, the OSM copyright
  page, NSW EPA, Tasmania, WA contaminated sites, Earth Search, Planetary Computer, CMR-STAC, Source Cooperative). Each
  gets a licence class with a short quote and the URL; Rob sees only the doubtful ones. Unknown stays unknown until read.
- **FEMA and TCEQ: allowed, commercial use too** (Rob). Their robots.txt is about crawlers; Tobler fetching a layer for
  a user's site is not a crawl, and both are US public data. The sweep still leaves them to a hand check
  (`manual_check`): an automated nightly check *is* a crawler.
- **BGS 50k artificial ground: add it under the strictest statement** (non-commercial; a record that is not open), so
  Tobler can screen with it and flags it.
- **Viewer header**: "Public map and data services from around the world, layer by layer, with licences and health
  checks." Done the same day (site/index.html).
- **NRW pollution incidents: skip.** Tobler reports Welsh incidents as not checked.
- **Scotland's Local Landscape Areas: a restricted record.** Rob made a Spatial Hub account and shared the terms: the
  account is personal and not transferable, commercial use depends on account permissions, and sharing with commercial
  partners needs a licence (e.g. a Public Sector Contractor Licence). So the atlas can't host or serve the data under
  Rob's account. Record with `info.access: "restricted"` and the landing page only, like HSE's zones.
- **Shipping density: host the World Bank/IMF GeoTIFFs as a COG on R2** for `sample`, in place of Esri's tiles-only copy.
- **Requester-pays AWS datasets: list them, flagged** (`info.requester_pays`), never fetched by the sweep.
- **National-authority rule: Africa only**; judge each new region's wave on its own.
- **Source Cooperative republishing: later, after launch.** Our own static STAC catalogue first.
- **Name index: stays parked**; revisit after ranking.
- Claude's call, no question needed: **EA aquifer designations** stay "not checked" (no official service; council and
  consultant copies only). **EA landfill** was never open: its Conditional Licence allows commercial use (24 Nov), so it
  came off the list.

## 2026-11-29 (midday): queue item 2, the small jobs from Rob's calls

- **Terms read** (search excerpts of the publishers' own pages; the workspace's page reads needed an approval that timed
  out). Historic England: OGL v3, but the credit is "© Historic England <year>" plus the OS line, not "© Crown Copyright";
  fixed on all five HE records. Hutton LCA: the Institute's Open Data Licence allows any use, commercial included, so it is
  open now, with its credit line. NSW EPA licensed premises: the POEO public register is CC BY 4.0 on Data.NSW, so open
  (matched by content: the layer maps that register). Tasmania's regulated sites: the LIST's conditions need a Data
  Licence Agreement for commercial products, so still not open. OSM's copyright wording confirmed. WA stays out.
- **BGS 50k artificial ground** (`4322e91755020186`, wave spike-ukground): not open under the strictest statement. BGS's
  REST layer refuses queries (probe round 60), so it is map images plus WMS GetFeatureInfo: a check can say whether a point
  is on artificial ground, not count it round a site. The record says so.
- **Scotland's Local Landscape Areas** (`23e9f9f5e575b7f3`, hosted, spike-files). Correction to the morning's call: the
  dataset is OGL v3 on its Spatial Hub record; the account terms govern access, not the data's licence. Rob gave the
  Spatial Hub API key as the secret `SCOT_DATA_HUB`; the files workflow fills it into the source URL at download time
  (masked in the log, checked: no key in the log, files or results). Monthly with the other files. 690 areas from 26 of 32
  councils; six councils give none (Aberdeen City, Angus, Dundee City, East Renfrewshire, Renfrewshire, Na h-Eileanan Siar),
  so the record says partial and "not checked" for those, not "none". Live: fetch_features round Linlithgow returns
  Airngath Hill, Bathgate Hills, Avon Valley, Bo'ness and Avonbridge East.
- The key is personal to Rob's account: only the monthly download uses it. Tobler reads the atlas's copy.

## 2026-11-29 (afternoon): the hand-started sweep read, four WCS records fixed, and a curated register

**The 29 Nov sweep (hand-started 08:20; GitHub ran no scheduled sweep that night).** The stale "missing"/"unmatched"
entries from 23-26 Nov are gone, and the WFS records on datamap.gov.wales answer. Ten curated endpoints were left:
- **Four were a matching bug, not real**: the values wave's terrain WCSs (Spain MDT05, Norway DTM, NRW DGM1, Canada
  HRDEM) are given as the bare service, with no `#coverage` in their address, so the sweep's curated match (by layer
  address, 26 Nov) could never find them. Probe round 61 showed every coverage they name is still listed. Fix in
  `atlas/sweep.py` (`match_key`, `ogc_layer_name`, `name_keys`): a curated OGC endpoint with no fragment matches by
  `info.type_name` or the coverage/layer in its `sample_url` (coverageId, coverage, identifier, typeName, layers),
  ignoring case and a namespace prefix; with no name at all, the service listing any layer is the check. Two tests.
  Record ids unchanged (the seeds weren't touched). Takes effect with tonight's sweep.
- **Two are a host problem**: Victoria's EPA priority sites (opendata.maps.vic.gov.au WFS, HTTP 504 since 29 Nov). Look
  again on 1 Dec; a WFS timing out on one night is usually the host.
- **Four are landing pages or a 403**: PDOK's WKPB article page (404), NSW's record-of-notices data page (404),
  LandMark's /data page (404) and DAERA's trade consents service (403 since 25 Nov). The data endpoints of the first two
  answer. Not repointed: finding the new pages needs a web lookup Rob has to approve in this chat. Left for the next session.
- The UK OSM release of 29 Nov reads by range (Scotland transport, FlatGeobuf and GeoParquet, 206 with CORS for
  asktobler.com). Round 60's range read had used a region that doesn't exist ("edinburgh"); regions are counties and
  nations. The B-road count is still to check.

**A curated register** (queue item 3, the part that needed no decision). `python -m atlas.curated_register` joins the
seeds, the waves' datasets.parquet, the liveness state and Tobler's public `catalogue/checks.json` into one row per
record: record id, seed, country, nation, topics, the Tobler checks that point at it, completeness, licence, protocols,
worst status, last feature count, data date. First snapshot: `docs/curated-register-2026-11-29.csv`, 237 records, all
published; 92 used by a Tobler check. Not yet built by a workflow (that waits on the one-wave question).
- **Finding: 22 of the 114 atlas ids in Tobler's checks are crawled datasets, not curated records** (offshore cables,
  wind leases, pipelines, marine protected areas, US critical habitat, active faults and others). A crawled dataset's id
  isn't fixed the way a curated one is: a regrouping or a retirement can change or drop it. All 22 are published today.
  Proposal: make them curated records (same endpoints, fixed ids, pinned in `vocab/record_ids.yaml` to the ids Tobler
  already uses), so Tobler's checks all point at the tier that's never retired. Rob's call.

## 2026-11-29 (afternoon, later): Rob's two calls, and the work for them

Rob, 29 Nov: yes to one curated wave and to curating the crawled datasets Tobler's checks name, in the order proposed
(carry-forward rule first, the merge after the sweeps have come back clean, ~2 Dec).

- **Carry-forward** (`atlas.spike.carry_curated`, `atlas/merge.py --previous`, spike.yml). A curated endpoint that fails
  its check on a spike run but passed on the wave's last run passes again (`q_pass_rule: carried`, `check_status` stays
  `fail`, the run log lists them). The merge reads the wave's last layers from its results branch; `PREVIOUS` in a run
  file adds other waves (for spike-curated's first run, the old curated waves: curated uids are the same in both). A new
  curated record still has to pass. Why: with every endpoint of a record on a down host, the record dropped from the
  wave and, its first endpoint gone, would have come back with a new id. Tested end to end on spike-ukpollution's real
  results: SEPA authorisations with every endpoint forced to fail drops without the carry and keeps its id with it.
- **Landing pages repointed** (probe rounds 61-62 checked each from GitHub's runners): NSW record of notices to the
  `-iar` page (200), DAERA trade consents to the DAERA publication page (200; the old landing was the FeatureServer's
  HTML, 403), PDOK WKPB to the API's own page (data.overheid.nl's page 404s to the runners), LandMark to its front page
  (/data is gone, 404 even with a slash; id `c5bf5efd023d90cc` pinned, as that was its only endpoint). The data
  endpoints of all four were answering throughout. Takes effect at the next run of each wave.
- **The 22 crawled sources** are seeded in `vocab/seeds/tobler-sources.yaml`, from the published waves by a one-off
  script: same endpoints (with their info), title, description, licence text, extent, concepts from their tags plus the
  keyword `tobler-source`, ids pinned. A local dry run built all 22 ids (the hosts the workspace can reach passed their
  checks; EEA, EMODnet and UNEP-WCMC can't be reached from here). At publish the curated record replaces the crawled
  copy because curated waves come first and combine keeps the first of a dataset id. If one fails its check on its first
  curated run it simply isn't in the wave, and the crawled copy, same id, is still published.
  - Licences not read by hand yet: Crown Estate (England/Wales/NI) Open and Public Data Licences (GIS) v1.1;
    UNEP-WCMC (MARPOL areas, coral reefs, IMMAs); EEA Natura 2000 and CDDA ("(c) EEA"); NOAA NMFS (none stated). Queue.
  - Geometry for EMODnet's four set by hand (their WFS capabilities don't say).
- **Fixed on the way**: a seed's `geometry_type: line` (2 records) wasn't counted by `api_data` (it knew only "polyline").
- Not done here: the merged run itself (held to ~2 Dec), nation/completeness for the 22, a tag run for the merged wave
  (optional: every `tags-*` branch is read at publish and the ids don't change).

## 2026-11-29 (14:00): licences, nation and completeness for the 22 Tobler sources

Queue item 3's second step, done while the merged run waits for clean sweeps. Read by hand (web pages and the layers'
own ArcGIS Online items; NOAA's host can't be reached from the workspace, so that one is inferred). Thirteen rules in
`vocab/licence_overrides.yaml`; the other nine (Crown Estate Scotland OGL, EMODnet CC BY, Native Land CC0) already read
as open.
- **The Crown Estate, Open Data Licence (GIS) v1.1** (gas storage pipelines, wind cables, wind sites): not open. Free and
  revocable; use, combine and publish in the ordinary course of business, but no resale, no commercial gain directly from
  providing the data, no competing portal. Rob accepted it for Tobler on 24 Nov. Recorded `open: false` with terms
  saying screening and reports are fine and serving the data isn't.
- **Round 5 PDAs are under the Public Data Licence**, not the Open Data one: view only, no combining with other data, so
  an overlay isn't allowed. All three Round 5 areas are already rows in Wind Site Agreements (Open Data). Noted for
  Tobler in mcp-tools.md (drop the PDAs source); the record stays, pinned, with view-only terms.
- **UNEP-WCMC's three** (coral reefs 2003, MARPOL special areas, IMMAs): its General Data License (excluding WDPA) bars
  commercial use of the data or derived work without written permission, and redistribution. Not open. The IMMA layer is
  IUCN's task force's; its own terms not read.
- **EMODnet's WDPA layer**: EMODnet labels it CC BY 4.0, but it is built wholly from the WDPA, which EMODnet can't
  relicense; the WDPA's terms (no commercial use, no redistribution, derived work included) still apply. Recorded not
  open, by address, so the crawled copy changes at tonight's publish. Tobler already treats it as non-commercial.
- **EEA Natura 2000 and CDDA**: CC BY 4.0 per the EEA catalogue records (the services say only "(c) EEA"). Open, by
  address, so every crawled layer of those services gets it too.
- **GEM active faults**: CC BY-SA 4.0 (GEM's licence); the Esri-hosted copy says CC BY. Open, share-alike noted.
- **NOAA NMFS critical habitat**: US federal work, public domain inferred, as with FEMA (docs/us-licences.md).
- **Nation and completeness** on every endpoint of the 22. Compilations (EMODnet, GEM, Native Land, IMMAs, coral reefs,
  CDDA) are `partial`; publishers' own registers (Crown Estate, Crown Estate Scotland, Natura 2000, NMFS, MARPOL)
  `complete`. Takes effect with the merged run.
- **Found on the way**: the CDDA record is EEA's small-scale viewing layer (generalised boundaries) on releases 18 and
  21; the current public release is 23 (`natda-poly 2024-2025`). Queue: repoint after the merged run.
- Tested: the 53 tests (publish golden unchanged: none of its fixture datasets use these endpoints); every rule
  simulated against the 22 seed records (13 matched, as meant); the seed builds all 35 endpoint layers with the new
  fields. Not tested: a publish with the rules (tonight's pages run), the merged run.

## 2026-11-29 (afternoon): a quarterly refresh of the curated records

Queue item 3's refresh rule (Rob's go, 29 Nov). The sweep asks every night whether a curated layer answers; nothing read
what it says, so a renamed field, an emptied layer or a changed licence would only show as a bad Tobler result.
- `atlas/curated_refresh.py` reads count, fields, geometry type and licence text for every curated endpoint, keyed
  `<seed id>:<n>` (the curated layer names), so it needs only the seeds, not the published index. Diff with the last
  snapshot. **Alerts** (the run fails, GitHub emails Rob): a field gone, a count fallen to zero, a geometry type changed,
  a licence text changed. Notes: new fields, type changes, count changes (25%+ listed apart), a layer no longer listed,
  a licence no longer given, failed reads. Licence text is compared after stripping HTML and whitespace, so a portal
  reformatting doesn't read as a change; a failed read carries the last reading forward.
- Why quarterly: licences and schemas change slowly, and a quarter is how often the OSM copy is rebuilt too. The 15th
  keeps clear of the OSM builds (1st-4th) and the files refresh (3rd).
- Why fail on those four only: each would make a Tobler check wrong or unlawful without anything else noticing. A count
  change is normal (registers grow), so it's a note.
- Also: `curated_register --refresh` adds `licence_read`; spike.yml passes the snapshot for the curated wave; watch.py
  fails the sweep if the last refresh is over 100 days old (a missed quarter shows within a week).
- First run 29 Nov (baseline): 460 endpoints, 181 read, 258 not read (191 landing pages, APIs, hosted files), 21
  failed: Victoria EPA's WFS (504, known), the EEA's bio.discomap (timeouts at 40 s), and robots.txt refusals (FEMA,
  TCEQ, World Bank ship density). Fixed after: robots refusals count as not read, and failed reads get a second look at
  120 s, one request per host, as the sweep does.
- Tested: 65 tests (10 new for the rules, 1 for watch); local runs against the hosts the workspace reaches; live runs
  in Actions. Run 2 was cancelled (the uncapped second look would have taken ~50 minutes); the second look now has a
  10-minute budget and no retries. Run 3 compared against the baseline: no alerts; real count changes on the live
  storm-overflow layers (South West Water 846 -> 1,342, Scottish Water 2,091 -> 1,273, Yorkshire 2,178 -> 1,896), as
  expected for layers that track current activity; 8 failed (Victoria's 504, the EEA's six).
- **Open: the EEA's bio.discomap times out** for the layer JSON even at 120 s, from GitHub's runners. The sweep's
  view of the same services is still to compare. Looked at next time, not blocking.

## 2026-11-29 (night): each endpoint's stored CRS for Tobler (`native_crs`)

Tobler's data pack writes service layers into a QGIS project, and QGIS must be told a service layer's CRS (Tobler's
request, 29 Nov afternoon).
- **Where it comes from.** The crawl always recorded a CRS per layer (`Layer.native_crs`), but endpoints never carried
  it. The publish step now reads it from the wave's layer file (one more column in `actions-fetch.sh`) and writes
  `native_crs` into each endpoint's `info`, which `get_dataset` already returns as `details`. No Worker change, no D1
  change, no re-crawl: crawled layers get it at the next publish. Tried locally on all 20 waves: 316,534 endpoints given
  one, 482 distinct codes, under 4 minutes.
- **Only where it means "stored in".** ArcGIS feature, map and image services (the layer's wkid) and WFS (`DefaultCRS`).
  WMS lists every CRS it will serve, often 4326 first, so it gets none; nor do WMTS, WCS and vector tiles. A wrong CRS
  misplaces the layer in QGIS, which is worse than none. Only EPSG codes (1024 to 32767; Esri's 102100 and 102113 become
  3857); Esri's own codes and old vendor ids (one `EPSG:42101` turned up) are left out. Rules in
  `atlas.endpoints.native_crs`, tested in `tests/test_native_crs.py`.
- **Curated records** are built from their seeds, so the crawl never read their metadata. The spike now reads every
  curated ArcGIS layer's `sourceSpatialReference` and every curated WFS type's `DefaultCRS` (one capabilities read per
  service) after its checks: every curated layer, not just the two per service the checks sample. They get it with the
  merged curated run (~2 Dec). A seed may set `native_crs` by hand. Live read 29 Nov: NRW's SPA layer is stored in
  EPSG:3395 (World Mercator), not 27700.
- Not covered by the golden publish test (its fixture's layer file has no `native_crs` column); the new test covers the
  join. ArcGIS image services crawled so far carry no CRS (the crawl didn't record one for them).

## 2026-11-29 (night): council layers with country-sized extents, flagged at publish

Tobler's request of 26 Nov: a search over a site in Linlithgow returned Runnymede Borough Council's (Surrey) layers,
not marked `extent_may_be_overstated`. The crawl's `too-big-local` rule keys on the crawl's publisher type, and
Runnymede's layers were typed `public-body`. Audit of the published index: 710 council-named datasets with boxes over
8 degrees and no flag, mostly typed regional-gov or public-body.
- **New publish rule** (`atlas.extents.wide_local`, run in combine.py over every wave): a local authority, by type or
  by name (borough/district/city/county council, gemeente, kommune, kaupunki, comune di...), whose box is over 150,000
  km2 gets `too-big-local`. 150,000 because a real council can be big: Highland's box is ~66,000 km2. Regional
  councils, fishery councils, water management districts and Alaska's boroughs are left out. Measured and curated
  extents are left alone.
- On the 29 Nov index it flags **210 datasets** (Marlborough NZ 36, Runnymede 34, Amsterdam 32, Kouvola 22, North
  Hertfordshire 17, Ottawa 13...). The flag cuts the dataset's fit in `find_datasets` to 0.2 and sets
  `extent_may_be_overstated`; nothing is dropped. Tests in `tests/test_native_crs.py`.
- Not done: measuring the true extent of these (ArcGIS `returnExtentOnly`, as the spike does for flagged layers); the
  next crawl of each wave would. Tobler's own check (one feature at the site before offering) stays the real guard.

## 2026-11-30 (morning): the first watched sweep, seventeen Spatial Hub layers, and the trusted rule

**The 30 Nov sweep** (the first with `atlas/watch.py`) failed on one rule: the nightly re-tag of 18 changed datasets
crashed (`TypeError: 'float' object is not subscriptable`). A blank text column comes back from parquet as NaN, a float
that counts as true, so `(v or "")[:1500]` in `tagging.describe` broke. Fixed with a NaN-safe `txt()`, test
`tests/test_tagging_describe.py`. The 18 keep their old tags until their text next changes (the list wasn't kept).
Everything else was clean: resolving 98.4% (from 97.9%), curated not answering down from 10 to 4 (the four terrain WCSs
read ok, so the 29 Nov matching fix took; Victoria answered), and the 4 left are the landing pages the merged curated
run repoints. **healthchecks.io was not pinged**: the log shows `HEALTHCHECKS_PING_URL` reached the step empty, so the
secret isn't saved under that name. Rob is re-saving it (30 Nov).

**Credits** after the morning publish: Hutton LCA names the dataset; Local Landscape Areas carry the OGL line. Both ok.

**Spatial Hub: seventeen more Scotland-wide layers hosted** (Rob, 30 Nov: use the key for any Spatial Hub data types
needed). The Spatial Hub's catalogue API needs no key (probe rounds 63-64): every layer checked is OGL "Open" except
Wind Turbines and Historic Environment Records ("Restricted"), which stay out. Same route as Local Landscape Areas.
- Four from the gate's call 1: conservation areas (681, all 32 councils + Cairngorms), green belt (113, 20 councils),
  core paths (36,478, all 32 + both parks), local nature conservation sites (3,261, 28 councils).
- Thirteen from Rob's four groups: AQMAs, contaminated land (Part IIA determined), smoke control areas, TPO points and
  areas, Article 4 directions, vacant and derelict land, housing and employment land supply, town centres, country
  parks, renewable energy sites (points and areas). Ids and coverage in `docs/mcp-tools.md` (30 Nov).
- **A files run publishes as soon as it converts**, so a new source with unknown fields went out first with only the
  standard Spatial Hub fields, and the files workflow now logs each GeoJSON source's field names (names, never values).
  From that list: vacant and derelict land's `owner_1`, `owner_2` and `address` are left out (could name private
  owners); TPO free-text `notes` left out. Nothing personal was published at any point.
- Coverage notes name the councils missing, so Tobler says "not checked" for them. Some lists are short by nature
  (AQMAs 7 councils, contaminated land 8), but the layer can't confirm the rest have none: e.g. West Lothian has no
  AQMA in the layer, though Linlithgow has had one since 2016, as far as we know. Housing and employment land publish only site references.
- All seventeen are in the monthly refresh (3rd). Tagged with the files tag run (under a cent each time).

**AU OSM dry build** (Rob's go, 27 Nov; started 05:45, no other Geofabrik builds that day). Attempt 1 built 11 of 14:
ACT, New South Wales and Victoria were refused on all three tries (one shard). Peak memory 793 MB (Western Australia).
A second attempt of that shard started on its own at 06:52.

**Ranking, first half: the automatic trusted rule** (`atlas/trust.py`, `tests/test_trust.py`; not wired into the
publish yet). Rules in order: curated; registry; Esri copy (a Living Atlas item on an ArcGIS Online organisation; one
pointing at the publisher's own server is not a copy); auto (a government, public-body or international publisher on a
host or organisation that serves only such publishers, 95%+ of the datasets whose type we know, and no Esri copies);
none. Hosts are judged as a whole government host or else by registered domain, so shared state domains (hessen.de,
bc.ca) count and contractors' mixed servers, generic arcgis.com and cloud buckets don't. Two earlier tries were wrong:
"one publisher owns the host" failed every shared government domain; counting unknown-type publishers against a host
failed Saskatchewan. On the published index: 88% trusted; untrusted are copies (3,720), businesses, universities, NGOs,
unknown publishers and mixed hosts. So `trusted` is mostly a filter; the lift in ranking has to come from curated first
and best in class. **Best in class**: `vocab/best_in_class.yaml` now names each body's own hosts and organisations, picked
by hand from the index (name matching was too loose: "EPA" found Illinois EPA and Naturvårdsverket; "DCCEEW" found NSW's
department). 16,215 datasets from 36 of the 44 bodies; thin: EPA (10), Copernicus (3), GEBCO (6); none yet: GBIF,
Overture, KNMI, TNO/NLOG, Bureau of Meteorology, DCCEEW, Ordnance Survey's own hosts, USFWS's own. Planned contract note
added (`docs/mcp-tools.md`, 30 Nov). Rob chose ranking as the next build (30 Nov).

## 2026-11-30 (evening): a Netherlands data pack for Tobler's constraints screen

**Asked.** Tobler's NL screen near Zuid-Beijerland ran 5 baseline layers (27 for a Lake District site); the three EEA
services timed out at about 62 s. Tobler asked for NL sources in seven groups, with licences, fields and whether a box
query answers in under 10 s.

**Done.** Probe rounds 67-69 (GitHub's runners, box near 51.75 N, 4.33 E). 25 curated records in
`vocab/seeds/nl-pack.yaml` (keyword `nl-pack`), licence rules in `vocab/licence_overrides.yaml`, ids computed with
`record_id` and listed in `docs/nl-data-pack-reply-2026-11-30.md`. They join the merged curated run (queue item 3);
nothing published today. Every new endpoint answered in 0.3-1.4 s.

**Decided.**
- National live services where they answer (LIWO flood maps, keringen, RCE, BAG, RIVM Netkaart, BRP, AERIUS); the
  province's own (Zuid-Holland) where the national one doesn't answer or doesn't exist, marked `nation` Zuid-Holland.
- `eu-emodnet-natura2000` curated with its crawled id `2edf9cd303464f05` (pinned) as the European Natura 2000
  fallback: all ten EEA discomap requests timed out, including the bare service list, so it's the host, not box size.
- Water boards' IMWA layers kept, licence read as CC BY-SA 4.0 (the keringen API page says CC0; the dataset record says
  CC BY-SA). Esri Nederland's fast Bodemkaart left out on its terms.
- BIJ12's Informatiekaart Natuur (national NNN, meadow bird and goose areas) did not answer GitHub (seven timeouts):
  not curated. National downloads with no live service (NNN, BRO soil map, Provinciaal Landschapsbeleid) and an EEA
  hosted copy are Rob's calls.

**Not tested.** The Worker's own WFS request shape (1.1.0, CRS84) on the new records: `mcp-ask` after the merged run.

## Handover history (moved from the handover, 29 Nov)

Word for word as it stood at commit 8e9c21f. Facts still needed are in the handover; this is the record.

### Hosted OpenStreetMap copy (25 Nov)

Taken over from Tobler (design: project doc `claude/osm-copy-design.md`; request: Tobler's `docs/atlas-requests.md`,
25 Nov; decisions.md 25 Nov). The atlas owns the bucket `atlas-data`, the build, refresh, licence and records; Tobler owns
the kinds and tags (`catalogue/osm-snapshot.json`), the reader (`js/osmsnapshot.js`) and the Overpass fallback.

- **Code:** `osm/` (`plan.py` picks the smallest Geofabrik extracts under a market's roots; `kept_plan.py` keeps a plan
  and reuses it when Geofabrik refuses the plan job; `build.py` turns one filtered
  extract into one FlatGeobuf and one GeoParquet per group; `publish.py` writes the manifest and report; `record.py`
  writes the atlas record; `check_spec.py` compares `osm/spec.json` with Tobler's file; `r2-s3-env.sh` makes R2 S3
  credentials). Workflow `.github/workflows/osm.yml`: plan, up to `MAX_PARALLEL` build jobs, publish.
- **Spec:** `osm/spec.json` is a copy of Tobler's file; the build stops if Tobler's kinds, groups, keep_tags or version
  differ (the last release stays live). To take a Tobler change: copy those four keys across, keep `markets`, push.
  27 Nov: took Tobler's `b road` (`highway=secondary`, transport, lines; 14 kinds). Asked for the UK, but kinds apply
  to every market, so NL and AU get it too (per-market kinds would need a build change; not done). First release with it: UK `2026-11-29`. NL still without.
- **Streaming build (atlas change, 25 Nov):** features go to lz4 Arrow files per group in 200k chunks, GDAL writes the
  FlatGeobuf from them (its spatial index does the Hilbert sort), and the GeoParquet is written batch by batch from the
  FlatGeobuf. Same features as Tobler's version (checked on a 1.5M-building test file and on the real UK: 42 extracts,
  identical counts per group and identical FlatGeobuf bytes). Peak memory for Ireland's 418 MB extract went from 7.4 GB to
  1.3 GB, so Texas (729 MB) and California (norcal and socal, about 670 MB each) should need about 2.2 GB on a normal runner.
- **Runs so far:** dry builds on 25 Nov (UK 50 of 50; NL 8 of 12 and UK 42 of 50 when Geofabrik refused some).
  **First atlas publish, UK, 26 Nov 06:38-06:50** (run 45769663315, Rob's go): 50 of 50 extracts, none carried, 7.62 GB
  FlatGeobuf, 3.09 GB GeoParquet, manifest 447 kB, release `osm/2026-11-26/`. Data still as of 24 Nov 21:21 UTC (Geofabrik
  had no newer UK extract that morning). Checked through `probe` round 52: manifest 200 with CORS for asktobler.com,
  range reads of a FlatGeobuf and a GeoParquet answer 206 with the right magic bytes. The 12 minutes (not 40) was the
  streaming build with six jobs.
- **28 Nov, first weekly runs: both failed, nothing published.** UK (run 46154856976) and NL (run 46163467746) were
  refused by Geofabrik in the plan job (curl exit 7).
- **28 Nov evening: every three months, not weekly (Rob).** The site checks need the kinds, not last week's edits.
  Commit 16412d3 (decisions.md, contract note in mcp-tools.md):
  - Crons: 05:41 UTC on the 1st (uk), 2nd (nl), 3rd (au), 4th (us) of February, May, August and November. Next: 1 and
    2 Feb 2027. Markets in `runs/osm-quarterly.env` (was osm-weekly.env). A release between runs is a dispatch with
    `publish=yes` (Rob's go).
  - **The lifecycle rule must be 200 days** (was 30): Rob set it on 28 Nov; read back on 29 Nov. `CARRY_DAYS` is 100.
    `osm/health.py` warns if the rule is under 200 days, a manifest is over 100 days old or its files over 170.
  - `runs/osm.env` still names osm-weekly.env in a comment; editing that file starts a build, so fix it when next used.
- **28 Nov, 18:37 UTC: GitHub stopped serving the repository for a while.** Every running job failed at checkout with
  "Repository not found", the first UK publish (run 46174128883) was cancelled with two build jobs unfinished, the
  chat's sign-in was refused, and **no scheduled run started overnight** (no sweep on the night of 28-29 Nov). Rob
  reconnected GitHub on 29 Nov 07:13; cause not known. Four shards of release `2026-11-28` were uploaded and no
  manifest points to them; the 200-day rule clears them.
- **UK published with B roads, 29 Nov 07:15-07:29** (run 46237173487, Rob's go): 50 of 50 extracts, none carried or
  missing, 23.7M features, 7.68 GB FlatGeobuf, 3.12 GB GeoParquet, release `osm/2026-11-29/`, data as of 27 Nov 21:21
  UTC. `b road` is in the manifest's kinds; the record says "every three months" and `refresh: quarterly`. spike-osm,
  pages and deploy-mcp ran after it. The kept plan `plan-uk.json` is on results/osm. Not checked: a count of B roads,
  a range read of the new files through `probe`, Tobler's page reading them.
- **Lifecycle rule confirmed at 200 days** (osm-health, 29 Nov 07:14: `osm-old-releases`, prefix `osm/20`).
- Commit 16412d3 is on main; the `tests` workflow passed on it on 29 Nov (27 tests).
- **NL has no B roads** (release 27 Nov predates the kind). Rob, 29 Nov: leave it until the scheduled build on 2 Feb.
- **Publishing:** `PUBLISH=yes` (or dispatch `publish=yes`) checks the token can write, uploads files to
  `osm/<release>/<extract>/`, then the manifest `osm/<market>.json`, then writes `vocab/seeds/osm.yaml` and commits it.
  Once `spike-osm` is in `runs/published.txt`, it also runs spike-osm, pages and deploy-mcp itself.
- **Records:** `osm-copy-<market>` (wave `spike-osm`), publisher OpenStreetMap contributors, licence via
  `vocab/licence_overrides.yaml` (host `data.asktobler.com`, layers `^osm-copy-`: ODbL 1.0, open, "© OpenStreetMap
  contributors"). The record id follows the manifest URL. The OSM copyright page's wording was written from what OSMF
  publishes but not re-read on 25 Nov (the workspace can't reach it): read it once in a browser.

**Still to do, in order:**
1. **First publish (done 26 Nov):** UK published, see "Runs so far". `uk` is in `runs/osm-quarterly.env`, so its three-monthly cron rebuilds and publishes it; `runs/osm.env` is back to `PUBLISH=no`. An extract a run can't
   build keeps its last entry (`carried`) if under 100 days old.
2. **First record (done 26 Nov):** `osm-copy-uk`, dataset id `0e3b9e398d081f86`, wave `spike-osm` (second in
   `runs/published.txt`, after spike-files), tagged for under a cent (concepts road, rail, power-line, building). Live
   checks through `mcp-ask`: `get_dataset` returns it with the manifest endpoint, release, data date and feature counts;
   a text search near Linlithgow finds it; a `road` search there ranks it 9th of 30, below DfT statistics layers (the
   best-in-class ranking work would fix that). Each publish now reruns spike-osm, pages and deploy-mcp itself.
3. **NL and AU dry builds, then publish each** (a day apart, for Geofabrik). **NL dry build, 26 Nov 07:23-07:36** (run
   45774894317): 10 of 12 extracts, Flevoland and Noord-Holland refused twice (HTTP 000); 10.4M features (9.8M
   buildings), 3.5 GB FlatGeobuf, 1.4 GB GeoParquet, peak memory under 1 GB per extract. Don't publish NL without
   Noord-Holland (Amsterdam): rerun the dry build on a quiet day first. **NL dry build retry, 27 Nov 06:15-06:26** (run
   45950777779, attempt 2 after the plan job couldn't connect): **12 of 12**, none carried, no refusals (so the new
   backoff wasn't exercised), 12.4M features, 4.19 GB FlatGeobuf, 1.69 GB GeoParquet, peak 908 MB, data as of 26 Nov
   21:21 UTC. **NL published 27 Nov 16:11-16:18** (run 46031400709, Rob's go): 12 of 12, release `osm/2026-11-27/`,
   12.4M features. Probe round 59: manifest 200 with CORS, Noord-Holland and Flevoland files answer range reads (206,
   right magic bytes). Record `osm-copy-nl`, id `227eacf1e3842a0f`, tagged for under a cent; `get_dataset` opens it live.
   `nl` is in `runs/osm-quarterly.env`. **Next: AU dry build**, not on a Saturday: set for Mon 30 Nov 06:15 London (Rob's go, 27 Nov), after checking the weekend's UK and NL runs (they failed: see 28 Nov above). **US on hold (Rob, 25 Nov).** US: 54 extracts once the five regional
   bundles are skipped (check the plan line says 54); 6 shards is fine for disk (90 GB free per runner) and memory.
4. **Old releases (25 Nov; 200 days since 28 Nov, see above):** an R2 lifecycle rule on `atlas-data` (Rob set it) deletes objects under `osm/20`
   30 days after upload (the weekly-era figures follow). The prefix catches only the dated release folders, never the manifests (`osm/<market>.json`).
   30, not 14: a live manifest can point into a release up to 14 days old (`carried`) and then wait 7 days for the next
   run. `osm/health.py` reads the rule back from the Cloudflare API and checks each manifest's age; it runs in the
   nightly sweep (section "Hosted OpenStreetMap copy" in results/liveness REPORT.md) and on its own via `osm-health`
   (push `runs/osm-health.env`). It warns if a manifest is over 10 days old or points to files over 23 days old: the one
   way the rule could delete live files is weekly publishing stopping.
5. Cost at three-monthly builds: about two releases kept per market (200-day rule), under $1 a month for the UK and NL.

### Liveness sweep (built 17 Nov)

**29 Nov morning: curated records are checked every night** (decisions.md, 29 Nov). Natural England moved its SAC layer
from 0 to 1 on 27 Nov and Tobler's England SAC check went "not checked" unnoticed. Now curated services are due nightly
and go first, a curated layer gone from its service is "missing" on the first visit, OGC layers match with their
`#name`, and **REPORT.md's top lists every curated endpoint not answering**: read that line first. To repoint a record
whose layer moved, change its URLs in the seed, pin its old id in `vocab/record_ids.yaml`, bump the wave's run file.
SAC England is repointed (id kept, live-checked). A sweep was started by hand at 08:20 on 29 Nov: **its REPORT.md should
show the stale "missing"/"unmatched" curated entries from before 26 Nov's fix gone**; any left are real or a matching
problem (watch the WFS ones on datamap.gov.wales, now matched by layer name for the first time).

**28 Nov, two guards on retiring** (decisions.md, 28 Nov evening). Nothing has retired yet; the first are due about
2 Dec (47), rising to about 2,100 a night on 11 and 12 Dec if everything failing now stays failing.
- **Cap:** over `RETIRE_CAP` (3,000) retirements in one run, none are retired, REPORT.md says "Retirements held", and
  the run fails in its last step (GitHub emails Rob). The state is still published. After a look, set `RETIRE_CAP` in
  runs/sweep.env above the number for one run, then empty it again.
- **Curated records are never retired by the sweep.** REPORT.md lists any that have failed long enough ("Curated
  endpoints failing long enough to retire"); each needs a person. They stay published, marked failing.
- **Backups:** the state is saved after every sweep (see "Where things live"). To restore, push a saved copy back as
  state.parquet on results/liveness.
- Pushing runs/sweep.env on a day that has already had its sweep runs one with nothing due, which rewrites REPORT.md
  with zeros for the day (history.csv keeps both lines). That happened on 28 Nov at 17:23.

**26 Nov evening, bug fixed:** curated endpoints (layer names `<record id>:<n>`) never matched a crawled layer's uid, so
the sweep marked them "missing" (51) or "unmatched" (60); the first would have retired about 7 Dec. They are now found by
layer URL (`match_key` in sweep.py; decisions.md). The failing ones clear on their next visit (every 3 days): check
REPORT.md on 27-29 Nov that curated records read "ok".

**27 Nov:** resolving fell to 98.0% (99.4% on 24 Nov). The biggest part was the host cut-off counting all of
services2.arcgis.com as one host; fixed the same afternoon (per organisation on shared ArcGIS Online hosts, decisions.md).
A live recheck found 1,326 of 1,334 services2 services fine, so the rate should recover as those come due again (3 days).
Curated records read "ok" on 27 Nov. FEMA NFHL is now checked by hand (`manual_check`), so the sweep leaves it out.
**28 Nov:** 97.9%, not yet recovering; services2.arcgis.com still shows 1,261 failing endpoints. Look again on 30 Nov.

`atlas/sweep.py`, nightly via the `sweep` workflow. Details and reasoning in `docs/decisions.md` (17 Nov).
- Rechecks published services: resolving every 7 days, failing every 3, retired every 28; up to 45k services a night.
- One visit per service: metadata (service JSON + /layers, or GetCapabilities) plus one small data request on one
  layer, rotating weekly. Tells us: resolves, layer still listed, text changed, returns data.
- Retires an endpoint after 3 failed checks over 14+ days (30 if the whole host was down). Retired endpoints come
  back if they answer again.
- Publisher text edits are measured against the first visit's baseline, then re-tagged in the same run
  (`results/tags-sweep`). Over 50k in a night is treated as a bug, not re-tagged.
- combine.py applies it at publish time: retired endpoints out, `"status":"failing"` on failing ones, latest data
  check in `check`, refused ArcGIS Query removed from capabilities. The viewer shows "not answering" or
  "sample request failed" against an endpoint.
- **Time limit fixed 24 Nov evening, and it held on 25 Nov:** 168.5 minutes, all 45,000 due services checked (24 Nov had
  run 307 minutes). Now a service checks the clock only once it has a slot (256 first pass, 16 second look), and anything
  still running past the deadline is cancelled and stays due. REPORT.md says how many were cut.
- First full pass done 23 Nov: 577k published endpoints, 100% checked at least once; resolving 99.4% on 24 Nov, 99.1% on
  25 Nov. 24 Nov hosts down: all EEA discomap hosts (bio, climate, image, land, water), services.bgr.de, www.ine.es.

### Spatial index (18 Nov, evening)

`find_datasets` now reads a quadtree cell key table, `ds_cell` (1.88M keys: home country + cell, and concept + home +
cell), instead of scanning the extent indexes. Built in `atlas/api_data.py` (`cell_keys`), read by `cellSelect` in
the Worker: keep the two in step (**`tests/test_cells.py` now checks they are**; keep the Worker's "spatial index" and
"tools" heading comments, the test finds the block by them), and bump `CELLS_VERSION` if keys are made differently (forces a full reload).
Live rows read per search (mcp-check, `debug: true` shows `rows_read` and `index`):

| Search | Before | Now |
|---|---|---|
| Edinburgh 5 km | 271k (+ count) | 25k |
| Edinburgh road, query, line | 264k | 330 |
| Gulf of Mexico, oil-gas | 264k | 849 |
| US protected-area | 264k | 10k |
| Nigeria, no text | 264k | 17k |
| UK, no text | 36k + 160k count | 84k |

- Area and concept searches return every match as a slim row, ranked and folded in the Worker; full rows are read for
  the kept 100 only. `matches` is exact (up to 20,000).
- Large areas without a concept: the Worker counts the area's keys (up to 20k). Few: cells. Many: the 60k best-scored
  datasets world-wide from the rank index (which now covers extent and home), as a sample (`matches_capped`).
- Text (FTS) and `include_other_countries` use the old paths. A text search still needs an area (lon/lat or bbox).
- `datasets` is WITHOUT ROWID. Full reload: 338 MB of SQL, 84 pieces, ~8 minutes, tables swapped at the end.
- Testing: rebuild the published data with `bash .github/actions-fetch.sh` (about 3 min), `python -m atlas.api_data`,
  load the SQL into SQLite and copy the file over the local D1 file under `worker/.wrangler/state/v3/d1/`, then
  `wrangler dev --local` (set `database_id` to any UUID and put `ATLAS_KEY` in `worker/.dev.vars`; both are
  ignored by git). Local D1 reports the same rows_read as the live one.

### Search changes for Tobler (17 Nov, from the Tobler chat)

- `find_datasets` returns each dataset's `geometry` (point/line/polygon from the ArcGIS crawl; known for 128k of 256k, most WFS say only "features") and takes `geometry` to filter (unknowns kept).
- It also leaves out national publishers' datasets whose country doesn't touch the area (`home` column; country areas with 3° of waters in `vocab/country_areas.geojson`; any European country admits "EUROPE" datasets; international publishers and `vocab/extent_overrides.yaml` entries are always kept). `include_other_countries` widens it. This stopped Kentucky wells and US census blocks coming up for Nigeria.
- New D1 columns `gtypes` and `home`: a change in table layout now forces a full reload (`__schema__` in rows.json). Every SQL statement is on one line, because the deploy cuts load files at lines ending in ";".
- `parts get` streams part by part and takes a column list, so a small machine can read Europe's layers.
- Tobler uses the MCP server live, through a service binding from its Worker. Keep the Worker name `atlas-mcp`: the binding points at it.

### UK protected sites and Tobler fixes (22 Nov)

Details in decisions.md (22 Nov) and the contract note in mcp-tools.md.
- `vocab/seeds/uk-protected.yaml`: 24 records, one per designation and nation, on each designating body's own feature
  service. Written by a one-off script from live metadata; to refresh counts and dates, re-read the layers and edit.
  Licences and attribution statements: `vocab/licence_overrides.yaml` (rules `^uk-...:`).
- Hosted from open downloads by the `files` workflow (`runs/files.env`, spec key `source_url`): JNCC offshore MPAs
  (`jncc-offshore-mpas`, version 20251203) and England's NSIP boundaries (`pins-nsip-england`, planning.data.gov.uk,
  refreshed daily at source: rerun `files` then bump `runs/spike-files.env` to refresh).
- **Record ids are fixed** (`record_id` in atlas/datasets.py): a hosted file takes its landing endpoint's uid, any
  other record its first endpoint's.
- Publish-time hand fixes (`atlas/hand_fixes.py`): concepts (`vocab/concept_overrides.yaml`) and publisher types by name
  (`vocab/publisher_type_overrides.yaml`).
- `mcp-ask` workflow: push `runs/mcp-ask.jsonl` (one call per line) for quick live MCP calls; results on `results/mcp-ask`.
- Workspace can't reach gis.daera-ni.gov.uk, JNCC or planning.data.gov.uk: use `probe`.

### The broadened UK pack (23 Nov)

Details in decisions.md (23 Nov) and the contract note in mcp-tools.md (with every record id).
- `vocab/seeds/uk-pack.yaml`: 45 records for landscape, heritage, peat, farmland quality, flood zones and the SSSI Impact
  Risk Zones, per nation, on each publisher's own service (wave `spike-ukpack`). Keyword `uk-screening-pack` lists them all.
- Two are not open on purpose: Carbon and Peatland 2016 (non-commercial licence) and Hutton's LCA (JHI licence unread).
- SSSI IRZ `irzcode` decoding: `vocab/sssi_irz_codes.json`, `docs/sssi-irz-codes.md`.
- Curated WFS records name their feature type in `info.type_name` (Worker and viewer use it).
- Reachable from GitHub but not from the workspace: inspire.hes.scot, map.sepa.org.uk, maps.gov.scot/server,
  datamap.gov.wales, gis.daera-ni.gov.uk, environment.data.gov.uk, druid.hutton.ac.uk, irz.geodata.org.uk.
  Refuse GitHub: maps.data.gov.scot (403), cagmap.snh.gov.uk (no answer), historicengland.org.uk and
  portal.historicenvironment.scot (403 bot checks).

### UK contamination, step 1 (24 Nov)

Details in decisions.md (24 Nov), the contract note in mcp-tools.md, and the project docs
`claude/contamination-and-pollution-screening.md` and `claude/contamination-tobler-reply.md`.
- `vocab/seeds/uk-ground.yaml`: 16 records (keyword `uk-ground-pack`).
- Every curated UK record carries `nation`, `completeness` (complete | partial) and `completeness_note` in its endpoint
  info.
- Most of these licences are not open, each with its reason (decisions.md). Radon accepted as OGL by Rob (24 Nov);
  EA landfill's Conditional Licence accepted for screening (still not open).
- The tag workflow takes `RETAG_CONCEPTS` and `RETAG_TITLE`. **Clear `BATCH_ID` in a run file before reusing it**.

### UK contamination, step 2 (24 Nov, afternoon)

- `vocab/seeds/uk-pollution.yaml`: 6 records (keyword `uk-pollution-pack`): SEPA authorisations, NRW installation and
  waste permits, DAERA pollution incidents (1 km) and trade discharge consents, NIEA historical land use.
- SEPA's SPRI and Defra's national AQMA layer aren't available as services.

### US contamination (24 Nov, afternoon)

- `vocab/seeds/us-contamination.yaml`: 10 EPA records (keyword `us-contamination-pack`). Public domain. Completeness is per
  federal programme; state lists aren't in them. 25 Nov: 11 more (see below).

### EA downloads, storm overflows, England Peat Map (24 Nov, evening)

- Hosted (`vocab/files/ea-*.yaml`, wave `spike-files`): EA industrial permits, waste permits, serious pollution incidents.
  Personal fields dropped by keep-list. **Monthly refresh on the 3rd** (`runs/files-monthly.env`, which also refreshes
  NSIP); the files job publishes its own refreshes. Check the first one on 3 Dec.
- Curated (`vocab/seeds/uk-water-peat.yaml`, wave `spike-ukwaterpeat`): 8 water companies' live storm overflows, the 2025
  annual returns (England and Wales), Scottish Water (not open), England Peat Map extent, observations, restoration.
- Still open: NRW incidents (manual quarterly download) and Scotland's Local Landscape Areas (Spatial Hub account),
  both Rob's call. Probe: a `FULL ` line keeps a small download whole; never use it on files with personal data.

### Pollution screening: US additions, Netherlands, Australia (25 Nov, night)

Gap review: project doc `claude/pollution-sources-gap-review-2026-11-25.md`. Contract note with every id in
docs/mcp-tools.md (25 Nov night); reasons in decisions.md.
- **US** (`us-contamination.yaml`, 21 now): + UST Finder releases (licence not stated), USACE FUDS (3), nonattainment (7).
- **Netherlands** (`vocab/seeds/nl-pollution.yaml`, keyword `nl-pollution-pack`, 7, all open): WKPB Wbb decisions (WBA)
  through **OGC API Features**, RIVM releases and drinking water zones (WFS), Zeeland and Noord-Holland landfills.
- **Australia** (`vocab/seeds/au-pollution.yaml`, keyword `au-pollution-pack`, 9): `nation` is the state. NSW licences and
  Tasmania aren't open (licence not stated / not specified). **NPI** hosted from its download
  (`vocab/files/au-npi-facilities.yaml`, keep-list drops names, ABN, addresses); it isn't in `files-monthly.env` yet:
  NPI updates once a year (by 31 March), so a refresh each April is enough (add it to the monthly list if that's easier).
- **Worker (atlas-mcp):** protocol `ogc-api-features` (with `info.query`, a fixed filter), and WFS/ArcGIS answers in a
  projected CRS now fail instead of returning metre coordinates (PDOK's MapServer WFS does this).
- **Licences:** `licences.recognise` (combine.py) re-reads `open_licence` with the fixed rule: licences given as URLs count,
  NC/ND don't. Upgrade-only except where NC/ND is named.
- **Still open, in order:**
  1. EU industrial emissions register: EEA's hosts didn't answer GitHub on 25 Nov, nor on 26 Nov (probe round 53:
     sdi.eea.europa.eu and industry.eea time out, discodata 502). Try a probe again; if the download
     answers (`sdi.eea.europa.eu/webdav/datastore/public/eea_v_4326_10_m_ied-eprtr_p_2007-2024_v15_r00/`), host it like the
     EA files (files.py would need a `layer` key for a multi-layer GeoPackage).
  2. NL: host PDOK's BRO soil decisions (SLD, CC0, WMS only as a service) from PDOK's download; Bodemloket has no service.
  3. Rob's calls: WA contaminated sites (custom licence), UK past land use (BGS 50k artificial ground: licence statements
     conflict), EA aquifer designations (no official service found), NSW licences and Tasmania (licence unread/unstated).
  4. Not found: Queensland EMR/CLR (not public), Defence PFAS areas (PDFs), US state cleanup lists (crawl copies only).

### Best in class and the fill wave (24 Nov, night)

Details in decisions.md (24 Nov, night).
- **Purpose (Rob):** the standout global and national sources (NASA, USGS, Copernicus, GEBCO, Geoscience Australia,
  BGS...) should lead broad searches. The registry's weekly list, sorted by number of services, surfaced volume
  (Brisbane City Council) instead. Agreed split:
  - **Trusted** (authoritative for its own data): to become mostly automatic (government or international body on its
    own domain or ArcGIS Online organisation); Rob reviews only odd cases. Not built yet.
  - **Best in class**: `vocab/best_in_class.yaml`, Rob's list. Not used by the pipeline yet; the plan is a ranking boost
    in broad searches and a `best_in_class` flag (contract note first), matched by host or organisation, never by name.
- Publisher issues #2-#13 stay **open** on purpose: closing one declines everything unticked, and open issues hold back
  the weekly lists. Rob has ticked 3 in #2 (Geoscience Australia, ONS, Institut Cartogràfic Valencià). Retire them when
  the automatic trusted rule is built.
- **Fill wave** (`vocab/seeds/fill.yaml`, `spike-fill`, last in publish order): 5,100 datasets, 463 passing, $0.03 to tag.
  Live checks: Met Office climate layers (its own organisation, credited "Met Office"), USGS National Map hydrography,
  NASA ARIA layers all come back through `find_datasets`; mcp-check passed.
- **Still thin, and the next steps:**
  - NASA GIBS: 2,884 layers, 1 with a description, so they fail the quality bar. Fix: join each layer to NASA's own text
    (`gibs.earthdata.nasa.gov/layer-metadata/v1.0/<layer>.json` lists its CMR `conceptIds`; CMR's collection `summary`
    is NASA's description). Reachable from GitHub (probe round 44).
  - Smithsonian GVP (399 WFS types, no descriptions; website blocks bots), SoilGrids depth layers, WRI: curated records
    for the few that matter, or leave.
  - Copernicus Marine: 84 MB capabilities, over the client's 30 MB cap (`max_bytes` in atlas/net.py).
  - GloFAS: 502 during the crawl only; rerun. USGS mineral resources (mrdata): robots.txt disallows.
  - Not found or refused: Bureau of Meteorology (403 to GitHub), KNMI (key), TNO/NLOG (no public service found),
    SEDAC geoserver (timeout), NASA NEO, World Bank map services. Copernicus Land comes via EEA; Terrascope blocks GitHub.

### Screening zones (26 Nov, evening)

Tobler's eight requests (project doc `claude/research-asset-reaches.md`, section 3). Contract note with ids and fields in
docs/mcp-tools.md (26 Nov evening); handback for Tobler in the project, `claude/screening-zones-atlas-handback-2026-11-26.md`.
- `vocab/seeds/screening-zones.yaml` (keyword `screening-zones-pack`, wave `spike-zones`): HSE consultation zones
  `a15122ad188c6d23`, Natura 2000 NL `9727d665d1fefb83` (OGC API), FEMA NFHL flood hazard zones `043582eb571bb87f`, EPA
  Sole Source Aquifers `00e494c4df69f701`. Tagged for under a cent. Live checks (mcp-ask, 21:24): all four open with
  `get_dataset`, the three data records return the right features (Nijkerk, Houston, Long Island).
- **New field `info.access: "restricted"`** (HSE): a record of data that exists but isn't published; landing only.
- FEMA's robots.txt disallows automated checks and it refuses GitHub's runners: since 27 Nov both endpoints carry
  `manual_check`, so the spike and sweep don't fetch it ("checked by hand", probe 54).
  Same footing as the EA flood zones. Never count the whole layer (it times out).
- IRZ decoding, England's SPZs and flood zones were already done; Victoria's catchments and extractive areas are crawled.
- **Texas and California (Rob's pick, late evening):** six TCEQ capture zone records (2, 5, 20, 50, 100 year, half-mile;
  `70c9684b9b239e17`, `6687b431d240e1c5`, `e33f7be1786fa951`, `b2ee5931a554b370`, `2aa46121508c506a`, `396d3904b71f7349`),
  licence not stated, TCEQ's robots.txt is "Disallow: /" (same footing as FEMA, Rob agreed). California: restricted record
  `b2617fec04a664c5` (no zone layer on the State Water Board's public server; well locations are public on GAMA).
  Spike run 2 lost FEMA to a transient connection refusal (it would have dropped out of the publish); run 3 put it back.
  If a curated host is down on a spike run, rerun before the publish settles.
- **Still open:** other US states' wellhead layers (crawled for MN, MA, OK, MI, DE, ND); RIVM Netkaart (data.rivm.nl/geo/nl didn't answer
  GitHub twice: retry with probe); in concept searches these records rank below local layers (Natura 2000 18th near Nijkerk,
  NFHL not in Houston's top 20) until best-in-class ranking is built. Not found as services: NL radar areas, Basisnet attention
  areas, Victoria wind exclusions, a UK aerodrome safeguarding layer (a few councils publish their own, licences unstated).

### Sustainability review (27 Nov, night): do this before new waves

A cold read of the handover, then of the code at 88f04a5 (nothing was run). Verdict: cheap to run and readable, but
nothing catches a wrong result on a green run. The atlas is now three things with different upkeep: the crawled index
(267k datasets), about 250 hand-curated records, and hosted data (the OpenStreetMap copy and the downloaded files). The
original brief ("we link, we don't copy"; filtering replaces people) describes only the first.

**What the review found** (as of 27 Nov; struck through where 28 Nov's work answers it):
- ~~No tests anywhere~~; 24 tests since 28 Nov, covering the publish step, the retiring rules and the cell keys. The
  crawlers, tagging and the Worker's tools still have only live checks. 365 commits in 12 days.
- Licences are rewritten at publish time by three of combine.py's seven patch steps, in a fixed order, including 1,345
  lines of `vocab/licence_overrides.yaml` matched by host and layer pattern. ~~None of it is tested.~~ Tested on the
  fixture; 98 of the 166 override rules have a dataset in it.
- ~~`results/liveness` has one copy and no history~~ (backed up after every sweep). ~~Nothing caps retirements in a
  night~~ (capped at 3,000; curated never retired).
- The workflows hold 28 `|| true` and 20 `if: always`: a step can fail and the run still go green. GitHub emails Rob on
  a failed run, so the gap is wrong results, not failed ones.
- ~~Dependencies are `>=` with no lock file; `wrangler@4` is installed fresh on each deploy.~~ Pinned.
- The quadtree cell keys are written twice (`atlas/api_data.py` and the Worker), ~~kept in step by a comment~~ now by a
  test; the vocabulary and country outlines are copied too (not tested).
- The MCP Worker reads detail files from the viewer's Pages site (see "Watch out").
- Ranking is the unbuilt part: curated records rank below local layers in concept searches.
- 53 branches and 55 run files; every new wave adds two of each.

**The work, in order. Items 1 to 4 were done on 28 Nov (commit 3227fdb), so new waves and markets are no longer held:**
1. ~~**Tests for the publish step**~~ done 28 Nov.
2. ~~**A retirement cap** and a dated backup of `state.parquet`~~ done 28 Nov.
3. ~~**Pin dependencies**~~ done 28 Nov.
4. ~~**A cell-key test**~~ done 28 Nov.
5. **Next: turn the dated "check this" notes into checks that fail a run** (curated records read "ok", resolving rate,
   manifest ages, the monthly files refresh). Go through the `|| true` lines and keep only the ones that are meant.
6. **A week or two of running unattended**, to see whether it does.
7. **Ranking:** trusted and best in class (item 3 below).
8. **Move the detail files to R2**, which also ends the Worker's dependence on the viewer's layout (item 7 below).
9. **A refresh rule for each tier.** Curated records need a scheduled check of licence text and counts, not just
   liveness.
10. **Rob's call, in writing, before any commercial use:** hosts whose robots.txt disallows automated access but which
    Tobler fetches live (FEMA, TCEQ), and the licences marked "accepted for screening" or unread.

### Known gaps and next steps (rough priority)

**The sustainability review's items 1 to 4 are done; its item 5 is next, alongside the dated checks below.**

1. **The OpenStreetMap copy:** UK (26 Nov) and NL (27 Nov) published, each in the atlas as a record. Three-monthly
   since 28 Nov; UK republished 29 Nov with B roads; NL has none until its scheduled build on 2 Feb (Rob, 29 Nov: leave it
   until then). Next AU dry build, Mon 30 Nov.
   **The nightly sweep:** none ran on 28-29 Nov (see the OSM section's 18:37 note); one was started by hand at 08:20 on
   29 Nov. Check tonight's scheduled one starts (a 30 Nov line in history.csv).
   **Pollution screening:** next steps in its section above (EU register, BRO soil decisions, Rob's licence calls).
2. **Sweep retirements** are due from ~2 Dec (capped and backed up since 28 Nov): check REPORT.md that nothing retires
   wrongly and no curated endpoint is listed as due. Check on 30 Nov that resolving is back near 99% (97.9% on 28 Nov). Expected real retirements:
   oceandata.rad.rutgers.edu, gis1.mgipu.hr, gis12.cookcountyil.gov. Watch the EEA discomap hosts (all down on 24 and 28 Nov).
   Around 9 to 13 Dec about 1,000 to 2,100 a night are projected: under the cap, but look at the first big night.
3. **Best in class:** GIBS descriptions via CMR, then the ranking boost and flag (with the publisher registry stage 2
   release: `publisher_id`, `trusted`, `hosted_by`, `publisher_credit`, `trusted_only`, licence classes, one full reload;
   design in `docs/publisher-registry-design.md` and `docs/trusted-services-design.md`).
4. **US quality.**
   - Licences (17 Nov): Rob approved inferring public domain for US federal works (`atlas/licences.py`, labelled
     "inferred"). See `docs/us-licences.md`.
   - Still open: almost no US layers are joined to data.gov or Hub catalogue records (158 of 2,076 catalogues gave
     records). That join is the way to real licences for state and local data, and better US descriptions.
5. **Global source failures** (on their side): Terrascope (blocks cloud addresses), FAO io.apps GeoServer (502),
   UNEP-WCMC proxied ImageServers (token error), GFW tiles (robots.txt).
6. **Smaller items.**
   - The data's own date per record (`details.data_date`) is only on the curated UK records and hosted files; the sweep
     could read `editingInfo.lastEditDate` for crawled ArcGIS layers.
   - Offshore points still rank England-wide land layers above offshore records (bounding boxes; footprints would fix it).
   - ArcGIS layers that can't page (HES): `fetch_features` and the viewer retry without `resultRecordCount`; the viewer
     side still needs a look in a real browser.
   - Trim long credit strings used as publisher names (the fill wave adds more: "Contains Met Office data licensed...").
   - Add WMTS/WCS data checks. True footprints for false extents. An admin-area hierarchy.
   - Proposed new concepts: landscape-character-area, habitat-network, great-crested-newt-risk-zones. There is no
     wildfire, earthquake or volcano concept; the fill wave uses natural-hazard.
   - The viewer's header still says "Public map services from UK government and agencies" (public text: Rob's call).
   - Add a few UK pack records to mcp-check (a WFS one, HES, SEPA surface water, the IRZ).
   - Actions still run on Node 20 actions (checkout@v4 and friends), now forced onto Node 24 with a warning: bump them.
7. **Size limits.** GitHub Pages is capped at 1 GB; the site is ~203 MB (gzipped detail shards in `data/dz/`). A
   `size-limit` job fails at 800 MB. R2 (`atlas-data`, now in place) is the next step (`docs/viewer-data-size.md`). Not
   yet tested in Safari or Firefox.
8. **Actions concurrency.** The free plan runs 20 jobs at once; a 20-shard wave queues everything else (including the
   sweep) until shards finish. The osm workflow uses up to 6 build jobs (`MAX_PARALLEL`); its weekly crons are on
   Saturday and Sunday mornings, away from the crawl waves, which are started by hand.
9. **Africa.** 8,688 passing datasets under Rob's national-authority rule (a trial for Africa only; judge before
   extending it, `AUTHORITY_PASS_COUNTRIES` in quality.py). GNPC, Kenya's petroleum department and ANPG's ArcGIS Online
   need a token. Nigeria and Tanzania still need domain discovery (`docs/spikes/africa-scoping.md`).
10. **Tobler requests** (`docs/mcp-tools.md` has the log). Name index: waiting on Rob's licence call.
11. **Hosted download datasets** (`atlas/files.py`, specs `vocab/files/*.yaml`, wave `spike-files`): 18 GEM trackers
    (CC BY 4.0; some left out on licence grounds), JNCC offshore MPAs, NSIP, EA files. To refresh GEM: put the new file in
    a folder, update `source`/`release`/`citation`, run `python -m atlas.files --source-dir DIR vocab/files/<id>.yaml`,
    bump `runs/spike-files.env`, push. These could move to `atlas-data` too, when Pages fills up.
12. **Values at a point** (capability `sample`; `atlas/sampling.py`, `vocab/sample_rules.yaml`, wave `spike-values`).
    Open: shipping density from Esri's tiles-only copy (hosting the World Bank GeoTIFFs as a COG on R2 is Rob's call);
    GEBCO's OPeNDAP at CEDA is slow and sometimes 403; next elevation sources: LINZ 1 m COGs, other German states,
    Flanders WCS; Denmark, Finland, Sweden need keys. Add false-positive image services to `never` in sample_rules.yaml.
13. **UK pack follow-ups.** Read the James Hutton Institute Open Data Licence; read Historic England's Open Data Hub terms
    in a browser once. Gaps Tobler reports as "not checked": Dark Sky Parks, Scotland's Local Landscape Areas, Cadw
    battlefields, NI flood maps and farmland classification.

### Watch out

- **The MCP Worker reads dataset details from the viewer's detail files on GitHub Pages** (`data/dz/xxx.json.gz`).
  Changing the viewer's data layout changes the MCP server: treat it as a contract change (`docs/mcp-tools.md`).
  This broke `get_dataset`/`fetch_features` for an hour on 17 Nov. `mcp-check` (push `runs/mcp-check.env`) tests the
  three tools Tobler uses live; the deploy smoke test now opens a dataset too.
- **A vocab or publish-rule change can stop the publish** (28 Nov): the pages workflow runs the tests first. See
  "Tests and pins" for how to accept a meant change.
- **ArcGIS Online search seeds:** the crawler now brackets the query (`(query) type:... access:public`). Before 24 Nov an
  unbracketed `owner:A OR owner:B` matched most of ArcGIS Online (119,745 items in one run).
- **The OSM copy's files are read by Tobler's page directly**, not through the MCP: the layout and manifest format in
  `docs/mcp-tools.md` are as binding as the tool fields. The manifest goes up last; never overwrite a release's files.
- **Geofabrik throttles heavy downloaders.** On 25 Nov, after about four UK builds in a day between the two repos, it
  refused connections (HTTP 000) for 4 of NL's 12 extracts and 8 of the UK's 50. Since 26 Nov the build backs off: a
  refused extract is tried again after about 15 minutes, then 30 (plus up to a minute of jitter; `RETRY_WAITS` in the
  build step), and one that fails three times is left out of the release and its outline. Worst case adds ~47 minutes.
  Don't run several builds back to back. **26 Nov:** the NL dry build (the day's second build, after the UK publish)
  still lost Flevoland and Noord-Holland on both tries. **27 Nov:** the plan job couldn't connect to Geofabrik at all
  (curl exit 7), yet a probe runner a minute later fetched the index and Flevoland at once (round 54), and a rerun of the
  failed job (fresh runner) built 12 of 12 with no refusals. So the refusals look tied to particular runner addresses,
  not to time: if a whole job is refused, rerun it (`POST .../actions/runs/<id>/rerun-failed-jobs`) rather than wait.
  A refused plan job publishes nothing and the last release stays live. **28 Nov:** both first weekly runs were refused
  the same way in the plan job. Since that evening a refused plan job plans from the plan kept on results/osm
  (`osm/kept_plan.py`); a market has no kept plan until its next good run, so until then a refusal still needs a rerun.
  Since 28 Nov evening the copy is built every three months, so this matters four times a year per market.
- **GitHub starts scheduled runs late.** 28 Nov's Saturday osm crons (05:41, 07:11, 08:41 UTC) started at 14:28, 16:07
  and 17:10.

- **ArcGIS Online's shared hosts** (services2.arcgis.com and friends) carry thousands of organisations. Since 27 Nov the
  sweep's host cut-off, second look and host-down rule work per organisation there (`host_key` in sweep.py); before
  that, one organisation's blip marked 859 other services "host down" in a night.


## 2026-11-30 (evening): Australia data pack
Rob asked for the Australian pack Tobler requested on 23 Nov (item 4), to share with people in Australia. 29 curated
records in `vocab/seeds/au-pack.yaml` (keyword `au-pack`), joining the merged curated run on 1 Dec. Reply and ids:
`docs/au-data-pack-2026-11-30.md`.
- **Crawled datasets curated with their crawled ids.** 28 of the 29 were already in `spike-canz` (three of them not
  passing: NSW SHR curtilages and Victoria's Heritage Register and Inventory, all without descriptions). Each keeps its id
  (pinned) so nothing anyone already used breaks; same pattern as the Tobler sources (29 Nov). Only the record's own
  service's twins are kept as endpoints (its MapServer, FeatureServer, WMS, WFS, and Victoria's open-data GeoServer);
  copies in other web maps (Victoria's offshore wind and LandFolio maps) are left out, because they come and go and would
  set off the nightly curated check. Those copies drop out of the published index with the crawled dataset.
- **Checked from the runners** (probe rounds 70-72): layer JSON, count and a box query in the Worker's own form, in a box
  in the state each covers. All answered in about a second. SA's LocationSA service answered 403 twice: not included.
- **Licences read** from each publisher's catalogue (Digital Atlas, data.gov.au, DataVic, Data.NSW, DataWA, QLD) or
  service. NNTT: CC BY 4.0 from its own Geospatial Data Model (Feb 2025); data.gov.au says "not specified" and Data.NSW
  "CC BY". WA's State Register: the service says CC BY 3.0 AU, DataWA says "Custom (Active Acceptance)": recorded as not
  open until read. SNES's licence is matched by title (the service states none).
- WA's "Heritage List (DPLH-090)" is the local heritage lists, not the State Register: swapped for DPLH-006.
- Terms recorded: NNTT's disclaimer (not to be relied on for cultural heritage matters); Victoria's RAP contact fields can
  name a person; WA's custom terms and restricted-place flags.
- `tests/test_curated_check.py` now covers `au-pack` (ids, pins, GBRMP's new id).

## 2026-12-01 (evening): the curated tier goes live

- **Sweep, 1 Dec:** clean. First night at the full 45,000 services; resolving 98.1% (98.4% on 30 Nov); re-tag 441 of 441
  ($0.04); no retirements. The ping step still said "no HEALTHCHECKS_PING_URL secret": Rob had saved it on the Tobler
  repo; moved to this one at 20:36. Check the 2 Dec log.
- **spike-curated** (runs 46737918900, 46739827609, 46741368959): 269 records, 266 passing, ids all held, 232 stored
  CRS reads, none carried.
- **A curated title tripped the junk-title rule.** "…(EMODnet Human Activities copy of the EEA dataset)" matched
  `copy of` in `JUNK_TITLE` (quality.py), so the record failed the bar at score 95. Retitled ("…, from the EEA
  dataset"); same id. No other curated title matches. The rule was written for crawled layers; exempting curated
  records is in the queue (it changes the publish golden file).
- **The three EEA records fail in the curated wave** (HTTP 503) and so are filtered out at publish; their passing
  copies in spike-global (same ids) stand. Checked live: `get_dataset` on `2764f9d94e700980` answers, without the
  curated `nation`/`completeness`.
- **The EEA is down for everyone, not blocking GitHub** (probe round 73): every sdi.eea.europa.eu address, the
  catalogue included, returns 503 with a page titled "Temporary disruption to European Environment Agency online
  services". Earlier notes ("times out from GitHub and Tobler's Worker") were this outage. Sizing the Natura 2000
  (2024 release, `eea_v_3035_100_k_natura2000_p_2024_v01_r00`) and CDDA v23 (Aug 2025,
  `eea_v_3035_100_k_natda-poly_p_2024-2025_v23_r00`, CC BY 4.0) downloads waits on it; `runs/probe.urls` holds the list.
- **Tagged** 30 new records (tags-curated, run 46751711621, under a cent). **Published** at 21:49 (pages) and 22:00
  (deploy-mcp 46754207075): spike-curated replaces the ten curated waves in published.txt; 264,984 datasets.
- **Live checks** (mcp-ask run 46755319463, mcp-check 46755319491, both green): `fetch_features` on NL pack
  `edb54a87113dd2bb` and `b52247b4ddfd1745` (the Worker's WFS 1.1.0 / CRS84 request works), EMODnet Natura 2000, NNTT
  `8fa7060f008aa060`, VHR `b4f5f4ab73f3734f`; `get_dataset` on GBRMP `541ead1d03884da2` and `4d4f3f1290943689`;
  `a9cad137cd6e2466` has `native_crs` EPSG:27700; a text search for nl-pack near Hoeksche Waard finds 31. Not
  checked: the viewer in a browser.

## 2026-12-02 (early): data for Tobler's CAP skill, scoped

Tobler's request of 1 Dec (night): four items, reported to Rob before anything is built or hosted. Reply:
`docs/cap-data-reply-2026-12-02.md`. No spend.
- **A new workflow, `peek`** (`atlas/peek.py`, `runs/peek.txt`, results on `results/peek`, a folder per run, no force
  push). The probe reads the first bytes of a URL; this reads a zip's central directory and single members by range and
  describes GeoTIFFs with rasterio. Written because the coverage grid is 154 GB of zips on Zenodo. Its members turned
  out to be stored uncompressed, so one country's files can be copied out without the archive.
- **Minor roads go in their own group or not at all.** Tobler's reader takes every feature of a group in the box and
  stops at 20,000; five road classes are 245,597 ways in a 40 km box on London. Counted on public Overpass (two
  queries refused with 502 and were rerun in round 75).
- **Coverage grid:** the uncertainty bands are the mean shifted by a constant per technology, and the UK has no 4G
  ground-truth label. Both go in the record's notes if it is hosted.
- **Travel time:** CC BY 4.0 as stated in the figshare record and its README. Nodata isn't set in the files; layer 10
  has a nodata cell on land.
- **World Port Index:** NGA's site was under maintenance (503); the CSV came from the link on its maintenance page.
  Licence left as not confirmed rather than assumed from the publisher being a US agency.
- Probe round 73 (the EEA downloads) was replaced in `runs/probe.urls`; it is in git history for when the EEA is back.

## 2026-12-02: first sweep retirements
47 endpoints retired on 2 Dec, the first night the 14-day window allowed. All real failures (21 dados.gov.pt
timeouts, 7 Tulare County DNS, token-required or removed services, one layer gone). Nothing curated, hosted or slow
retired. Two of the three expected failures (Rutgers OPeNDAP, gis1.mgipu.hr) recovered; Cook County answered on 20 Nov,
which restarted its count, so it is still failing rather than retired. The retire rule behaved as designed. mcp-check
green afterwards. Same night: curated not answering rose from 4 to 14 (TCEQ DNS failure across six records, GBRMPA
hub page 404) and the healthchecks.io ping failed; both left as "Due" for 3 Dec.

## 2 Dec night: Rob's calls on hosting (CAP data, Dutch and SA files)

Rob answered the open calls in one sitting. Yes to: the Dutch NNN, BRO soil map and provincial landscape policy
downloads, and South Australia's heritage places, through the files route; minor roads (tertiary, unclassified,
residential, service, track) as a seventh OSM group `minor-roads`, built now rather than waiting for the February
builds (about 3 GB more on R2 across uk, nl and au, about 5 cents a month; builds are free); the mobile coverage
slice for the whole world (4.27 GB, about 6 cents a month) rather than three markets; the travel-time layers; and the
world lists. The minor-roads build waits on Tobler adding the kinds to its spec, because check_spec stops a build
whose spec differs from Tobler's. Still open: the EEA hosting (EEA down) and the Eskdalemuir circles.

## 2 Dec night: OSM spec version 2 copied from Tobler

Tobler pushed `catalogue/osm-snapshot.json` version 2 (`8e0e91b`) with the CAP kinds, and the atlas copied its kinds,
groups, keep_tags and version into `osm/spec.json`; markets unchanged. build.py, publish.py and the manifest already
take their groups from the spec, so the seventh group `minor-roads` needed no code change: a hand-made test extract
(masts with and without `tower:type`, police, fire, ferry, harbour, a residential street, an A road and a footway)
built seven files with every feature in the expected group and the plain mast, the footway and `landuse=port` left
out. record.py's group wording updated ("Seven files", ports, masts, police and fire, B roads, which it had missed
since 29 Nov) and the title gains "minor roads"; this rewords the three OSM records at their next publish, so they get
re-tagged then (pennies). No build or publish yet: NL dry build is next.

## 3 Dec: NL dry build of OSM spec version 2

Run 47060061691, publish=no, release folder 2026-12-03 (not uploaded). 12 of 12 extracts. Shard 4's runner was refused
by Geofabrik (Groningen, Zeeland, HTTP 000); cancelled during its 30-minute wait and rerun on a fresh runner, which
built both: the waits again rescued nothing. Against the 27 Nov release: minor-roads 1,400,844 features (estimate
1.39M), 389 MB FlatGeobuf and 162 MB GeoParquet; utilities +10,483 (masts, estimate 11-13k); community +1,483 (police
463 + fire 1,014 estimated, 1,477); transport +78,097, nearly all B roads, which the 27 Nov NL release didn't have
(ports and ferry terminals were estimated at about 1,000). Other groups moved by OSM edits only. Manifest says
spec_version 2 with seven files per extract. NL as a whole: 13.9M features, 4.6 GB FlatGeobuf, 1.9 GB GeoParquet
(+417 MB and +173 MB). Publishing NL brings its B roads forward from February too.

## 3 Dec: NL OSM publish, spec version 2

Rob's go 09:20. Run 47075142550: 12 extracts built, 11 uploaded. Noord-Brabant's `buildings.parquet` failed R2's
CompleteMultipartUpload (`InvalidPart`); the upload step left the extract out and publish carried its 27 Nov entry, as
designed. Not rerun in place: re-running the shard would rewrite files in a release folder a live manifest already
points at. It fills on NL's next build (a new release folder). Then the reset of `runs/osm.env` to PUBLISH=no went up
in the same push as the probe edit, so `[skip ci]` (which GitHub reads only on the push's newest commit) didn't apply
and a dry build started; cancelled within a minute. Watch-out added to the handover. Probe round 77 and mcp-check
green.


## 3 Dec 2026: planning applications and marine licences, scoped (no publish)

Rob passed on a Tobler user's question: can Tobler show planning applications near a site, and offshore the equivalents
(marine licences, notices to mariners). Read-only scan of the published waves, probe round 78 and an mcp-ask; full notes
in the project doc `claude/planning-and-permits-scan-2026-12-03.md`.
- The `planning-application` concept already finds crawled council layers (about 10 GB councils pass, plus the ACT,
  Moreton Bay, Sunshine Coast, a few US counties). Live: Nottingham and Canberra found by concept; Spelthorne and ACT
  return features; Nottingham's polygons layer moved (82 to 91) and fails.
- planning.data.gov.uk's `planning-application` dataset returns count 0 (entity API, 3 Dec): no national England source.
- Spatial Hub planning applications (Scotland, OGL, all 34 authorities daily) answer 403 without the key, so only the
  `files` route can carry them. Rob's call (handover call 4).
- MMO marine licence cases by status are on the MMO's ArcGIS Online (edited 19 Feb 2026); the older `MCMS_Data` service
  stopped in 2019. Candidate curated records; Rob's call (handover call 3).
- No open source found for notices to mariners (UKHO terms; Kingfisher has no open feed found; NGA unreachable).
- A `marine-activity` search at the Tyne mouth returns Scottish fishing and aquaculture layers first: ranking (queue 4).

## 3 Dec 2026 (afternoon): MMO marine licence records published; Scotland planning applications parked

Rob's yes to both (select-one questions). (a) `vocab/seeds/uk-marine-licences.yaml`, 8 records written by a one-off
script from the MMO's live services (the variation-requested lines need a token: left out). Extents of the decided
areas and points were near-world (bad coordinates in a few applications), set by hand to the MMO area. spike-curated
run 4: 277 present, 274 passing (only the known EEA three fail); tag run 8 requests, $0.00, all `marine-activity`;
a concept rule adds `planning-application`. Live: fetch_features returns cases at the Tyne mouth and Pagham. In a
`marine-activity` search at the Tyne mouth they rank 5th and 6th behind Scottish layers (ranking, queue 4).
(b) The Spatial Hub layer's first trial (a council CQL filter got HTTP 400; then the first 2,000 features) showed the
open version has one attribute, `local_auth`. Without reference, dates or status it can't answer "what is going on
now", so it isn't worth a weekly copy. Trial layers taken out (spike-files run 7); specs kept for later.

## 5 Dec 2026: curated repoints, deploy token, skipped sweep slots, plan review
- **deploy-mcp has failed since 4 Dec 22:44** (`Authentication error [code: 10000]` on `wrangler d1 list`). The same
  secret still writes to R2 (backup at 09:16 copied its files), so the token works but lacks D1. Likely the atlas's
  `CLOUDFLARE_API_TOKEN` was replaced with, or edited to match, Tobler's new `tobler-deploy` token (Workers template:
  Workers and R2, no D1) on 4 Dec ~21:22. Rob's to fix (add D1 Edit, or restore the atlas token). The live MCP serves
  the 4 Dec 18:16 load meanwhile. deploy-mcp now stops with a plain message when Cloudflare refuses the token.
- **Skipped sweep slots cancel themselves.** A slot that found today's sweep done finished "success", which set off
  pages, backup and deploy-mcp three extra times a day. `due` now cancels the run (needs `actions: write`); pages,
  backup and deploy-mcp ignore cancelled or skipped upstream runs.
- **Dead man's switch works**: "pinged (ok)" on 4 and 5 Dec. Nothing changed; the 2 Dec failure didn't recur.
- **Curated titles skip the junk-title rule** (queue item 1): hand-written titles. `tests/test_quality_curated.py`;
  golden file unchanged (no fixture record affected).
- **spike-curated run 5:** NOAA critical habitat repointed from NOAA Coast's OceanReports (token required since 4 Dec)
  to NOAA Fisheries' own `NMFS_ESA_Critical_Habitat_gdb` layer 1, id pinned; GBRMPA landing page to the ArcGIS Online
  item (hub site gone); TCEQ landing pages to TCEQ's SWAP viewer (old page 404). TCEQ's data host is down for everyone,
  TCEQ's own viewer included: wait, don't repoint. Derby's layer gone with most of its WFS on 4 Dec: wait a week, then
  drop. LandMark's repoint is in global.yaml since 29 Nov but takes effect only when spike-global next runs (not since
  16 Nov); landing page only, not worth a rerun on its own. Result: 274 of 277 passing (the three EEA, as before).
- **NSIP's `release` text** no longer names 22 Nov; the conversion date is in `converted`. Next monthly run.
- **Plan review** (Rob asked): HANDOVER.md had grown to 39 KB against its own 20 KB rule. Split: reference material
  (how it runs, workspace notes, tests, watch-outs, components) moved to `docs/OPERATIONS.md`; HANDOVER keeps state,
  due, queue, calls. Proposed, not done (touches Tobler's side): split mcp-tools.md into the current contract and a
  change log.


## 5 Dec 2026 (evening): Rob's calls answered; WA heritage licence; AU flood and UK planning scoped
Rob answered the open calls (18:29).
- **Cloudflare token:** replaced by Rob during the day. deploy-mcp green at 15:13 (curated run 5 and the 193 retirements
  live). mcp-check green (18:39). NOAA critical habitat returns 38 features within 10 km of Seattle (mcp-ask 18:31).
- **OSM spec v2:** go for AU, UK and NL Noord-Brabant, one a day. AU publish started 18:30 (osm run 10).
- **WA heritage:** Rob said accept the licence. Marked open at 18:33, then put back at 19:20 before any publish:
  DataWA's own `custom_license_text` (read from its API) for the State Register limits use to internal purposes, "not
  for any external or further display", and the Aboriginal Cultural Heritage Register's is a "Non-commercial licensing
  agreement" with external use needing DPLH's approval. The overrides now quote that. Back to Rob. DWER's flood layers
  are under the same kind of agreement.
- **Eskdalemuir circles:** dropped (Rob). Off the calls list.
- **EEA downloads' sizes:** still unknown. sdi.eea.europa.eu answers 503 with the outage notice (probe round 79). Known
  from the catalogue: Natura 2000 end-2024 (published 1 Dec 2025, SHP and GeoPackage) and Nationally designated areas
  v23 (Aug 2025, GeoPackage and GDB; a July 2026 release is listed on the EEA site). Sizes when the host answers.
- **Australian flood:** Rob's yes "if we can find state level data". Scoped in `docs/au-flood-scope-2026-12-05.md`:
  NSW EPI flood planning, Queensland's floodplain assessment overlay (CC BY 4.0, 118 sub-basins), Victoria's planning
  flood overlays (LSIO/FO/SBO from `plan_overlay`, 42,607, CC BY 4.0; needs the Worker to put the box inside a
  CQL filter), Tasmania's TSFM rasters (values at a point), the ACT extent (moved to ArcGIS Online). WA not open; SA and
  NT have no statewide layer. Not built: queue item 5.
- **UK planning applications:** Rob asked for a coherent plan, including non-spatial sources and AI tools to make site
  plans spatial. `docs/uk-planning-applications-plan-2026-12-05.md`: four steps (open sources now, incl. REPD; licence
  emails to PlanIt, GLA, Improvement Service; a `find_applications` tool; boundaries from site plans on demand, staged
  as in Plan2Map). Replaces call 3 (Spatial Hub). Calls for Rob in the doc.
- **AU OSM publish** (osm run 10, 18:30-19:49): release `2026-12-05`, spec v2, 14 extracts, 3.54 million features.
  Shard 0 was refused by Geofabrik (`act`, `new-south-wales`: HTTP 000), so ACT, NSW and Victoria are carried from
  2026-11-30 (v1). Not rerun the same evening (no back-to-back builds): a separate AU publish for the three, like
  Noord-Brabant. pages and deploy-mcp ran after it (both green). Run file back to `PUBLISH=no` with `[skip ci]`.
- **WA heritage, final (20:27):** Rob read the WA statements (PlanWA's purpose, wa.gov.au terms, ACHIS's copyright
  notice) and decided both registers are fine for Tobler's use. Both marked open; the licence text says the State
  Register rests on its service's CC BY 3.0 AU statement and the Aboriginal register on Rob's decision (no open licence
  stated; DataWA lists non-commercial terms). Revisit if DPLH says otherwise. Call 2 closed.
- **AU and NL check sources for Tobler (21:37-22:05).** Rob's Perth log: 3 topics, 14 of 19 checks not checked. Cause is
  wiring, not data: Tobler's `checks.json` has no AU or NL sources, and `osmSnapshotMarkets` is `["uk","nl"]`, so AU's
  OSM checks went to Overpass (down). Wrote `docs/au-nl-check-sources-2026-12-05.md`: each check mapped to curated
  atlas ids, with name and code fields read from live `fetch_features` (mcp-ask 21:39, 21:56; all AU and NL records
  answered, three with no features near the test point). Rob's next step: a joint design chat on per-country defaults
  users can change (atlas publishes defaults, Tobler keeps user changes).
- **US (Rob, 21:50-22:11).** Tobler's US checks are pollution-only (5 checks: NMFS critical habitat, TRI/ICIS-Air,
  NPDES, Superfund, RCRA/brownfields); the atlas's 32 US curated records are mostly EPA, plus FEMA NFHL (curated but not
  wired to `water.flood-zones`), FUDS, sole-source aquifers, Texas capture zones. HIFLD Open was taken offline 25 Aug
  2025 (SeerAI keeps a CC BY 4.0 archive on Source Cooperative). Rob's go: (1) **US OSM copy for six states** (Texas,
  California, New York, Washington, Colorado, Maine): `osm/spec.json` US roots set to those states (was all of `us`
  minus the regional bundles). Cost: extracts ~3.1 GB, ~13-15 GB a release, ~$0.45/month for two releases on R2. Dry
  build started 22:12 (osm run 11, `PUBLISH=no`): plan gave 7 extracts in 6 shards. (2) **A US federal pack plus state
  packs for those six states** (queue item 5b). The hold on the US OSM copy is lifted for these states only.
- **US OSM dry build** (osm run 11, 22:12-22:45, `PUBLISH=no`): 7 of 7 extracts built (Texas, NorCal, SoCal, New York,
  Washington, Colorado, Maine), none refused or carried. 38.3 million features. Peak memory 2.35 GB (Texas; SoCal
  2.24 GB, NorCal 1.82 GB) on 16 GB runners, so no further split needed. Size per release: FlatGeobuf 13.5 GB +
  GeoParquet 6.2 GB = **19.7 GB**, above the 13-15 GB estimate because spec v2's `minor-roads` adds 4.6 GB (buildings
  12.1 GB). Two releases kept: ~39 GB, about **$0.60 a month** on R2. Ready to publish in the one-a-day order (after
  AU's rerun, 8 Dec), Rob's go of 22:11 covering it.

## 7 Dec 2026

- **Four download-only sources hosted (Tobler's request of 7 Dec ~13:05, Rob's yes).** National NNN `fc9f45c1e7d37e4e`
  (PDOK INSPIRE GML, 46,967 parcels), BRO soil map `1974a617115df3b0` (PDOK GeoPackage, 48,025 soil areas joined to
  their main unit), Provinciaal Landschapsbeleid `69aaa1a9a875ff64` (35 areas), SA Heritage Places `d2a9190e12581225`
  (polygons only: the points cover the same 22,278 places; shapefile zip of 28 Jun 2026, as the GeoJSON zip dates from
  2023). Licences read from each publisher: all open for commercial use, but each states two things (feed versus
  register), so the stricter is recorded and both quoted. NNN and landscape policy differ from the 30 Nov pack reply.
  SA drops street address, parcel and valuation numbers (most places are houses). About 25 MB of tiles on Pages, so no
  cost. Monthly refresh. Reply: `docs/hosted-copies-reply-2026-12-07.md`.
- **files.py:** `layer` and GeoPackage joins (the existing Access join logic, now `apply_joins`). `--failed-file`: a
  spec that fails to download or convert is skipped and keeps its old copy; files.yml publishes the rest and fails at
  the end, so Rob gets an email. Before, one moved file stopped every hosted file's monthly refresh. Missing dates were
  written as the text "NaT"; now they're left out (rerun for the three new specs with dates and Scotland's TPO layers;
  GEM bioenergy at its next manual refresh). Tests: `tests/test_files.py` (first tests for files.py).
- **Watch-out: deploy-mcp's `cancel-in-progress`.** At 13:51 a workflow_run deploy, chained from the 13:50 scheduled
  sweep (cancelled, then pages and deploy skipped), cancelled the files run's own deploy just after every step had
  passed. The Worker and D1 had loaded (the mcp-ask check at 13:52 answered), but the files run went red. If it
  happens again, look at the deploy's steps before rerunning anything.

## 9 Dec 2026

- **The UK outline's strips are real gaps; the outline fix is on hold for Rob** (Tobler's request of 9 Dec; reply
  `docs/osm-outline-reply-2026-12-09.md`). The live `uk.json` outline has 212 holes, 210 under 5 km wide. Tobler's
  guess was shrink-before-join; `osm/publish.py` already joins first. The cause is upstream: Geofabrik's county
  outlines leave 412 slivers between neighbours (102 km², median 32 m wide, widest 1.1 km), and each county file holds
  only what its outline cut, so a feature wholly inside a sliver is in no file (120 largest slivers scanned in the
  hosted files: 140 buildings cross into one, none lies inside). Crossing features are whole in both files (1,612 of
  1,614 on six borders). NL, AU and the US plan have no slivers. Rob's instruction was to stop if border features are
  dropped, so nothing was changed. Proposed: build England from Geofabrik's one England extract (a no-split list in
  `osm/spec.json`), which drops the 47 county ids from the manifest; then a build check for slivers and narrow holes.
  A manifest can be rebuilt without rebuilding data (publish.py needs only the plan and each extract's stats; or swap
  the outline in the live manifest and put it with wrangler), at no cost, but there is no honest wider outline to
  publish until the gaps are filled. Not checked against OpenStreetMap itself: Overpass and Geofabrik can't be reached
  from the workspace.
- **Great Britain is one extract (Rob's yes 06:32 was for England as one; extended after the dry build).** A market's
  `whole` list in `osm/spec.json` names extracts `plan.py` doesn't split; a plan kept before it is refused for that
  market. `publish.py` gained `outline_check`: slivers (holes in the joined extracts) and holes in the outline that
  vanish when pulled in by 2.5 km, measured in a local equal-area projection, so a sea or an estuary that is wide
  somewhere passes. In the report; `osm.yml` fails the run on any at its last step, after the manifest is out, since
  the outline leaves a gap out and is still honest (the files.yml pattern: publish what's good, then go red).
  **Run 12** (England whole, `PUBLISH=no`): 4 of 4, England 17 min and 3.3 GB peak; outline 212 holes to 9; the check
  failed on 8 slivers between England's and Scotland's outlines (2.66 km2, widest 457 m, Solway to the Cheviots).
  **Run 13** (Great Britain whole, `PUBLISH=no`): 2 of 2, green; Great Britain 2.2 GB extract, 40 min, 4.3 GB peak;
  29.7 million features; FlatGeobuf 9.45 GB + GeoParquet 3.96 GB = 13.4 GB a release (buildings 5.27 GB in one file);
  manifest 7 kB (was 447 kB); outline one hole (Irish Sea), no slivers. Against the live outline it loses 1,536 km2,
  all open sea. The cost of one file: a refused download carries all of Great Britain from the last release, and no
  lookup has been timed against a 5 GB file. Publish waits on Rob.
- **UK published as one Great Britain extract (Rob's go 08:16; osm run 14).** Release `2026-12-09`, live about 09:20,
  2 of 2 built, none carried, data as of 8 Dec, spec v2. Live outline: one hole (Irish Sea). The Hampshire and
  Wiltshire sliver now has 772 buildings wholly inside it (none in the county files), which settles that the gaps were
  real. Range reads from the workspace, old county files then the new file: Doncaster 10 km buildings 20 s, 23 s;
  Leeds 2 km buildings 21 s, 39 s; transport the same. Not timed in a browser. Run file reset with `[skip ci]`.
- **Tobler's UK gaps message (9 Dec, late morning); reply `docs/uk-gaps-reply-2026-12-09.md`.**
  - **EMODnet "failing every run" was our fault.** The four EMODnet records made curated on 29 Nov
    (`tobler-sources.yaml`) have no `info.type_name`, and as curated records their `layer_name` is "<record id>:0".
    The Worker's `wfsType` used that, so EMODnet answered "Feature type :0 unknown" to every `fetch_features` for ten
    days. Nothing caught it: the sweep matches a curated OGC layer by the `#name` in its url, so the records read as
    alive, and `mcp-check` has no EMODnet line. Fixed in the Worker (`wfsType` now falls back to the name after `#`
    before `layer_name`); deployed 11:36; all four checked live. **Still to do:** add `type_name` to those four seeds
    at the next curated run, and put one curated WFS fetch in `mcp-check` (queue item 1).
  - **Peatlands of Wales hosted** (`02cc6d750c3c890b`, `vocab/files/wales-peatlands-thickness.yaml`). Tobler asked for
    it curated; the publisher's OGL layers are dissolved (one country-wide multipolygon per depth value, 8 MB for a
    2 km box), and the undissolved layer DataMapWales also serves states no licence. So the OGL thickness layer is
    hosted, split into its 24,260 patches by a new spec key, `explode`. 1.3 MB on Pages; no cost. Not in the monthly
    refresh: the source is a 2022 publication. Made without asking Rob first: small, free, open and easy to undo.
  - **England's surface water (RoFSW) is not hosted.** No national download exists. The EA's WMS
    (`.../spatialdata/nafra2-risk-of-flooding-from-surface-water/wms`, layer `rofsw`) answers GetFeatureInfo as JSON
    with geometry and `risk_band`: bbox of one 1 km square, 101 px, `i=50&j=50&buffer=50&feature_count=20` returns
    that square's three multipolygons in about a second; `propertyName=risk_band` returns the bands alone. Only at
    1:50,000 or closer (a wider box returns nothing, silently). Proposed to Rob as a live record instead of a 15 to
    35 GB copy.
  - **EA consented discharges can't be hosted:** this dataset's special conditions forbid publishing. Not the same
    as the permit files' conditions.
  - **Site names in the EA permit copies can be personal names** (waste sites especially). Put to Rob.
  - **Wales has no battlefields register**; RCAHMW's NMRW layer has 147 battle-site points (OGL v3). Put to Rob.
  - Seen in passing: a text search for "peat" near Tregaron lists England's peat layers first (ranking, queue item 3).
- **Rob's three answers (9 Dec, 13:13), built the same afternoon.**
  - **Surface water: one request, not a grid.** First built as a grid of 0.012 degree cells (the layer answers only at
    1:50,000 or closer, and at 101 px that is the widest box). Six cells at a time drew HTTP 429 from the EA after
    about 40 MB in 20 s. The scale limit is per pixel, not per box: a larger image at 0.0001 degrees a pixel, the
    centre pixel and a buffer of half the image returns everything in the area in one request (5 km box: 136
    features, attributes in 2 s; 100 with shapes, 8 MB, 2.6 s; a 20 km box took 22 s, so the image is capped at 1,500
    px and a wider area is read round its centre, `area_read`). One retry after 3 s on a 429. Record
    `uk-ea-surface-water-flood-risk` = `41de546bf15fc7fa`, protocol `api` with `info.feature_info` (the `api`
    protocol is checked by a plain GET of `check_url`, here a small GetFeatureInfo). Curated run 6: 278 present, 275
    passing (the three EEA). The retired 2015 record `50580970eebca32e` is crawled and still listed.
  - **Welsh battle sites hosted** (`wales-nmrw-battle-sites` = `b3d0003fdf8875a2`): the NMRW's 147 BATTLE SITE
    records by a CQL filter in the spec's `source_url`. In the monthly refresh.
  - **Person-only site names withheld in the EA permit copies** (Rob: site names are fine, people's names aren't).
    `withhold_personal_names` in the spec; `looks_personal` withholds a title, initials and a surname, or a listed
    given name and a surname, unless a company or place word is present. Shape alone can't tell a person from a
    place (8,181 waste site names are two or three capitalised words; most are places), hence the given-name list.
    3 industrial and 251 waste names on the 9 Dec copies. Known misses: uncommon first names; a person's name inside
    a trading name is kept on purpose.
- **Tobler's message of 9 Dec (~14:10): Green Belt, conservation areas, wide concepts, old surface water.** Rob
  (14:52): push access yes; host only if there's no other route. Reply `docs/green-belt-reply-2026-12-09.md`.
  - **Green Belt, England: live, not hosted.** MHCLG serves its compilation from its own GeoServer WFS
    (`dclg_inspire:England_Green_Belt_<year>_WGS84`, one layer a year from 1997; 2025-26 added 26 Oct 2026). Found
    through the data.gov.uk record's resources. Curated as `uk-mhclg-green-belt-england` (curated run 7). Checked
    against MHCLG's 2025-26 statistics: 177 councils and 1,632,727 ha against 177 and 1,632,730. Planning Data's
    `green-belt` is the same data and would have meant hosting. The layer name carries the year, so the record is
    repointed each autumn with its id pinned (Due list). New info key `authority_field` (the council) used here and
    on both conservation area records.
  - **Conservation areas, England: HE live, Planning Data only for HE's gaps.** HE's layer marks each council with no
    data by one placeholder (NAME "No data available for publication by HE", 36 on 9 Dec): new info keys
    `no_data_field`, `no_data_value`. Planning Data's file has areas inside 20 of the 36 (found by which of its
    organisation ids fall inside the placeholders; neighbours crossing an edge left out). Hosted as
    `eng-conservation-areas-gaps`, those 20 councils only, so nothing duplicates HE (Planning Data has HE's areas too,
    and duplicates of its own). New files.py option `lookup` names the council from its id. The 16 left have no
    national data. HE's record keeps its crawled id `80e7b5e449003b93` (pinned).
  - **The old surface water map out of concept search.** Not one record but thirteen (EA and Defra group copies of the
    uFMfSW-era extents, depths, directions and suitability; newest data edit April 2024). A `concept_overrides` rule
    with `set: []`; text search still finds them. Chosen over a new "superseded" field because that belongs in the
    ranking work (queue item 3), which also takes Tobler's three concept examples (designation against inventory,
    superseded editions, the same data under two publishers).
  - Wales: one Green Belt in an adopted plan (Newport), plus Future Wales "areas for consideration" with a
    presumption against major development; no layer. Northern Ireland: PPS 21 (2010) replaced area-plan Green Belts
    with one countryside policy. Both answered in the reply, not built.
  - **Watch-out, seen 9 Dec:** a files run and a curated run pushed a minute apart. The curated chain's pages build
    cancelled the one the files run had started (pages has `cancel-in-progress`), so the files run's publish step
    failed though nothing was lost: the later pages build and deploy-mcp carried both. Push them one after the other,
    or expect that red run.
- **Scotland's green belt, the 12 missing councils** (Rob, 17:04: check them). Eleven have none (four by searching the
  whole adopted plan, Moray by its own statement, three read in part, three islands not read). South Ayrshire has one
  (STRAT2, Ayr/Prestwick/Troon) but licenses it non-commercial only, so it isn't served; Tobler says "green belt here,
  not checked". Recorded as `council_status` on `f7e8eea9a381b07e` (files run). Open: ask South Ayrshire for OGL (Rob's
  call 6).

## 2026-12-12: `licence` is the publisher's statement; the curation goes in `licence_note`

Tobler's report appendix was printing curated licence text with who read it and when, and its classifier read the notes as part of the licence. `licence` is now the licence as the publisher states it, or `"unknown"`; `licence_note` holds where it was read, conflicts, caveats and the atlas's own inferences. 164 rules in `vocab/licence_overrides.yaml` were split (names and "atlas owner's decision" wording stay in notes only). `get_dataset` and `fetch_features` return both; `find_datasets` returns `licence` only.
- **US federal inference** (17 U.S.C. §105): `licence` is `"unknown"`, the inference is in the note, `open_licence` stays true. This changes crawled US federal rows as well as curated ones.
- **Conflicts**: where the stricter statement is applied, `licence` carries the stricter one, so a classifier reading `licence` alone doesn't call the record open.
- **Commonwealth Heritage List**: `licence` CC BY 3.0 (catalogue record), note says the service's copyright text reads "All rights reserved". Open status unchanged; the atlas owner to confirm.
- **NOAA critical habitat**: the item states no licence (its licence text only says the data aren't the legal definitions), so `licence` is `"unknown"`.

## 2026-12-12: queue item 1 (checks that fail a run) finished; NL OSM on spec v2

- **Due checks, 08:15.** DAERA NI's hosted layers answer again (all seven curated, HTTP 200). BGS Detailed Geology
  returns a "Site Maintenance... We'll be back soon" page with HTTP 500: planned work, not a moved layer. UNH's GEBCO
  still timing out from GitHub's runners (11 and 12 Dec); from the workspace the proxy can't reach it, so no reading.
  Cook County: `gis12.cookcountyil.gov` answers, but `/arcgis/rest/services` is a 404 and the root redirects to their
  Hub; the ArcGIS server is gone. 70 of 130 endpoints retired, the other 60 (failing since 26-28 Nov) will follow on
  their own. None curated; nothing to do unless we want the Hub crawled.
- **osm.yml: report-step failures fail the run.** `record.py` and saving the kept plan no longer end in `|| true`. A
  failure still lets the report go out; it is written into `report-<market>.json` (`report_step_failed`), RUNS.txt
  and the summary, and a new last step fails the run. The kept-plan line used to hide two cases under one `|| true`:
  "not a fresh plan, nothing to save" (normal) and "saving failed". Only the second counts now. Tried locally with a
  failing stub and with a plan made from the kept one.
- **osm.yml: a stalled download is a failed try.** curl had no time limit, so a transfer that stalled could hold a
  build job to its 300 minutes. Now `--speed-limit 10000 --speed-time 120 --connect-timeout 60`, and curl's exit code
  counts: a transfer cut off after a 200 header used to read as `200` and hand osmium a partial file (which then failed
  as "tags-filter failed", not retried). Tried against a local server that stalls, answers and returns 429.
  Correction: the commit message (92452d7) says shard 5 of run 48951779478 sat for hours. It didn't: I misread the
  elapsed time. It took ~60 minutes, which is the 15- and 30-minute back-off for two refused extracts, as designed.
- **Sweep: what a failing host said.** After the checks, one small fetch (20 s, no retries, first 50 KB) per host that
  was down and per curated service not answering, up to 40. REPORT.md shows the status and the start of the page
  (title first, HTML stripped) after each curated line ("said today: ...") and under the down-hosts line. It tells a
  maintenance page (BGS today) from a dead server (Cook County's IIS 404) from a host that doesn't answer. Wrapped so
  a failure never costs the night's state or report. Four tests; tried live against BGS, Cook County and LandMark.
- **probe.yml** clears the previous body and headers before each fetch (OPERATIONS' watch-out about stale bodies is
  gone).
- **mcp-check took 20 minutes, not 4-9: UNH's GEBCO.** Two readers (the values section's own, and
  `atlas/sample_check.py` for the 15-city elevation section) read `sample_url`s directly with a 60 s timeout; with UNH
  down since 11 Dec, ~17 reads each waited the full minute. Now 30 s, and a host that times out once is skipped
  everywhere for the rest of the run (`sample_check.TIMED_OUT`, shared), with a line saying so. My first fix covered
  only the values reader, and the 09:34 runs still took 20 minutes; the second covers both. Nothing wrong with the
  Worker or D1.
- **Surface water retry: not added.** The line passed on both 12 Dec runs (0.6 s and 1.2 s). The queue's condition
  ("if it flakes") hasn't happened; the 07:23 failure was the wrong UK telecom cables box, already fixed.
- **NL OSM published** (osm run 15, 48951779478; Rob's go 5 Dec, confirmed 08:20): release `2026-12-12`, 10 of 12
  built on spec v2 including Noord-Brabant; Limburg and Zuid-Holland carried from `2026-12-03` (v2) after Geofabrik
  refused shard 5's runner. All 12 now on v2. spike-osm, pages, deploy-mcp green; the two new steps green. Run file
  back to `PUBLISH=no` with `[skip ci]` (no build started). Note in mcp-tools.md.

## 12 Dec 2026, afternoon: `fetch_features` native coordinates (Tobler's request, ~08:00, item 2)

- **Why:** Rob decided Tobler, not the publisher's server, chooses every datum transformation. Tobler's survey found
  ArcGIS servers letting some BNG features through `outSR=4326` unshifted (77–94 m) where their OSTN15 grid stops.
  The atlas's own request was `outSR=4326&f=geojson`, no `datumTransformation`, `maxAllowableOffset` = width/1000,
  `geometryPrecision=6`: Tobler's copies carry whatever the server did, and are simplified.
- **Built:** `native: true` on `fetch_features` (contract note first, mcp-tools.md 12 Dec afternoon).
  - ArcGIS: Esri JSON (`f=json`), because it states the `spatialReference` it answered in; `outSR` = the layer's
    `sourceSpatialReference`, else its extent's. Victoria's bushfire layer is why: stored 7844, map 7899. No
    simplification, precision or quantization. The answer's spatialReference must match the one asked for, or the
    endpoint fails natively. Rings are rebuilt into polygons in the Worker (holes by containment; RFC 7946 winding).
  - OGC API: `crs=` the collection's `storageCrs`, checked against `Content-Crs`; no `storageCrs` means no native.
  - WFS: no `srsName` (the server's default CRS), read from the GeoJSON `crs` member, else the recorded
    `native_crs`; else no native. Geographic answers in north-east order are swapped back to east-north and say so.
  - GetFeatureInfo: never native (the box would have to be in the layer's CRS).
  - Hosted copies: their WGS 84 as held, with `conversion` from the index. **files.py now records** each copy's
    conversion (source CRS, pyproj's operation, accuracy, whether a better one lacked its grid), `simplify_deg` and
    `coordinate_decimals`; live from the next files run (3 Jan). On GitHub's runners BNG goes through "OSGB36 to
    WGS 84 (6)" (Helmert, ~2 m): no OSTN15 grid there. Not the 77–94 m problem, but not OSTN15 either.
  - Where nothing reads natively: WGS 84 as before, `native: false` and `native_reason`. Never silent.
- **Tested:** 27 new tests (helpers run from the Worker source by `tests/native_driver.mjs`; files.py conversion
  record); full suite 171 passed. Live, from a local run of the Worker under Node against the real services: MCZs
  (27700, 23 pages, 68 outlines, areas match `Shape__Area` to 1e-9, all valid after one fix: a Purbeck Coast hole whose
  first vertex touches the outer had become a second polygon); PDOK Natura 2000 (28992 via storageCrs); Zuid-Holland
  NNN WFS (28992); CAPAD (4283); Victoria bushfire (7844); NSW bush fire (3857/102100); text search, empty answers,
  attributes only; surface water falls back; a hosted copy says "not recorded". The same seven read without `native`
  as before. **Not tested live:** a geographic WFS or OGC API answering north-east (unit-tested only: no curated layer
  reaches one first), an Esri-only wkid (`units` path), a WKT-only layer.
- **Live:** deploy-mcp 48975924781 green (smoke test included); mcp-ask on the deployed MCP (12 Dec afternoon): the
  same seven calls answer as in the local run, 0.5-3.9 s, and the MCZs without `native` unchanged.
- Seen in passing: CAPAD's Cooleman Ridge outline self-intersects in the publisher's data; native passes it through.

## 12 Dec 2026, evening: native mode's extras (Tobler's phase B design, change 9)

- **Why:** Tobler's phase B review asked for three more things from native mode: `sourceSpatialReference` beside a
  map service's `spatialReference`, a way to say which CRSs it can read so one call returns native or WGS 84 with the
  reason, and server-side simplification with the tolerance in native units (unsimplified wide fetches would time
  out on phones). Each hosted copy's lineage, the fourth, was already done in the afternoon (`conversion`).
- **Built** (contract note first, mcp-tools.md 12 Dec evening), all additive, native mode only:
  - `accept_crs`: a list of EPSG codes. An endpoint stored in anything else (or in a CRS with no EPSG code) fails
    natively with "stored in EPSG:n, not in accept_crs", so the existing fallback gives WGS 84 with that as
    `native_reason`. Checked before the read on ArcGIS and OGC API (the stored CRS is known from the description), and
    after it on WFS (only the answer says). An entry that isn't an EPSG code is an input error, never dropped: a typo
    would otherwise turn native reads into WGS 84 quietly. Hosted copies ignore it (they hold only WGS 84).
    Alternative considered: return native anyway and let Tobler fall back with a second call. Rejected: that's the
    round trip the request asked to save.
  - `native_tolerance`: ArcGIS `maxAllowableOffset`, which ArcGIS reads in `outSR`'s units, so the stored CRS's own.
    The answer says `simplified: {tolerance, units, by}`. WFS and OGC API answer unsimplified with a `simplify_note`.
    The atlas doesn't simplify itself: Douglas-Peucker in the Worker would be one more geometry step outside Tobler's
    pipeline, and Tobler's design generalises far features itself after measuring.
  - `source_spatial_reference` and `layer_spatial_reference` on ArcGIS answers, as the service states them.
- **Tested:** 5 new tests (accept_crs parsing and refusal, the reason's words, the schema, the tolerance reaching
  ArcGIS only); full suite 174 passed. Live, from a local run of the Worker under Node against the real services:
  MCZs with `accept_crs` [27700] native, [28992] falls back with the reason; NSW bush fire (3857) falls back;
  ZH NNN WFS both ways; Victoria bushfire source 7844 beside layer 7899; CAPAD 4283; PDOK with a tolerance gives the
  note; Welsh peat (hosted) native whatever `accept_crs` says; bad inputs refused; MCZs without `native` unchanged
  (the new inputs ignored). Tolerance: MCZs within 60 km of the Solent, 136,391 vertices unsimplified, 6,780 at 5 m,
  1,967 at 50 m. ArcGIS rounds coordinates within the tolerance (whole metres at 5 m; 0.00001° at 0.0001°), noted in
  the contract.

- **Live:** deploy-mcp 48995881088 green (smoke test included); mcp-ask 48996451413 on the deployed MCP: the same
  calls answer as in the local run (0.1-5.9 s), the 5 m tolerance reported on the MCZs, and the MCZs without
  `native` unchanged.

## 13 Dec 2026, evening: US OSM copy published (six states, Colorado to follow)

- **Rob's go, 16:50:** "publish what we have, then fill the gap". osm run 16 (`MARKET=us`, `PUBLISH=yes`), ahead of AU's
  rerun for ACT, NSW and Victoria. Geofabrik refused the plan step's index request; it planned from the plan kept on
  5 Dec (same seven extracts).
- **Published 6 of 7, release `2026-12-13`**, data as of 12 Dec 21:21 UTC, spec version 2: Texas, NorCal, SoCal, New York,
  Washington, Maine. 35.1 million features; FlatGeobuf 12.3 GB + GeoParquet 5.6 GB. **Colorado missing**: curl exit 7
  (HTTP 000) three times on shard 5's runner, the per-runner refusal of queue item 9. Nothing to carry on a first
  release, so the outline leaves Colorado out and sites there go to Overpass.
- **Checked from here:** `us.json` 200 with `Access-Control-Allow-Origin: https://asktobler.com`; range reads 206 with the
  `fgb` magic bytes on Texas buildings, Maine water and NorCal minor roads; `outline_check` ok (no holes, no slivers);
  record `osm-copy-us` written (16ccb55). Not checked: a lookup from Tobler's reader (Tobler doesn't read `us` yet).
- `runs/osm.env` back to `PUBLISH=no`; `us` added to `runs/osm-quarterly.env` (first scheduled build 4 Feb 2027).
- **Next:** Colorado (a US rerun, one Geofabrik build a day), then "fill the gap": a dry build of the rest of the US.
- **18:40, Rob's yes to a whole-US dry build:** `osm/spec.json` US market back to root `us` with the five regional
  bundles skipped (the definition before 5 Dec). Nothing rebuilds until `runs/osm.env` is pushed (set for Mon 14 Dec
  ~06:15, one Geofabrik build a day). The kept plan (six states, 5 Dec) no longer matches the market, so a refused index
  request fails the plan step instead of quietly building six states; rerun the job. Live `us.json` is unchanged.


## 2026-12-13: Empty detail files after a Pages deploy

**What happened.** Pages run 49142623814 (dispatched 17:47, "success" at 17:57:48) left 1,478 of 4,096 `dz` files
answering 200 with 0 bytes (Tobler's report: 1,385). The build log and the artifact (downloaded and checked) had no empty
files: everything was written by 17:52, uploaded by 17:52:18. The empty files all carry a 17:57:33-36 timestamp, the end
of GitHub's `syncing_files` phase, which took 5 minutes 10 seconds (the rerun's took about 7 s). Pages keeps the plain and
gzip variants of a URL separately: on `dz/00a.json.gz` the gzip copy was whole (17:52:34) and the plain one empty
(17:57:34); on `dz/cab.json.gz` the other way round. So the fault was GitHub's, mid-sync, and nothing in our workflow
could have stopped it except checking the live site afterwards.

**Done.** Reran `pages` (run 49159834194, deployed 20:33:25); all 4,096 `dz` files and a sample of 300 `f/`/`t/` files
read non-empty both ways. `pages.yml` fails on any empty file under `_site/data` and has a `live-check` job
(`.github/check-live-pages.sh`) that reads every `dz` file plain and gzipped after deploy, rechecks failures after 60 s,
and fails the run if any remain. The script was run from the workspace during the redeploy: it found 1,818 bad answers on
the old deploy and passed after it. The Worker's `readShard` re-reads an empty or unparsable body once with a fresh query
string and `no-store`, then tries `d/`, and names the file in its error (`tests/test_read_shard.py`, run against the
Worker's own source; 6 of its 10 cases fail on the old code).

**Not done, and why.** The live check fails the run but doesn't redeploy by itself: an automatic rerun could loop on a
GitHub-side fault. A bad copy already in Cloudflare's cache stays there up to the hour, but every read through it now
takes the uncached retry.

## 14 Dec 2026, morning: whole-US OSM dry build (osm run 17)

- **Run** (Rob's yes 13 Dec 18:36; `PUBLISH=no`): 06:21-09:21 UTC. Plan from a fresh Geofabrik index: **54 extracts**
  (49 states with California as NorCal and SoCal, DC, Puerto Rico, US Virgin Islands), 9 per shard.
- **Built 45 of 54.** Shard 2's runner was refused every download (curl exit 7, HTTP 000, three tries each): Arizona,
  Delaware, Illinois, Missouri, New Mexico, Oregon, Tennessee missing; Maine and Washington would be carried from the
  live 13 Dec release. The other five shards got everything. This is queue item 9 (retry on a fresh runner, not in-job
  waits), and a whole-US publish needs it first, or seven states are holes.
- **Sizes for the 45:** 111.8 million features; FlatGeobuf 39.7 GB + GeoParquet 18.8 GB = **58.6 GB** (buildings 31.8,
  minor roads 15.9, water 8.0). All 54 roughly 65-70 GB a release. Peak memory 2.3 GB (Texas): no memory problem.
- **Outline check failed, as feared:** 7 slivers between extracts (317 km², widest 2.2 km) and 6 holes nowhere wider than
  5 km (78 km²). Unlike Great Britain's, they are mostly **water between states**: Long Island Sound (307 km², NY/CT),
  the sea off the NH/MA line, Lake Superior off Duluth-Superior (MN/WI), and three tiny ones (under 0.1 km²) on the
  Chattahoochee (AL/GA). Not checked: whether any feature lies wholly inside them (the dry build uploads nothing).
- Nothing published; live `us.json` is still the six-state release of 13 Dec. `runs/osm.env` stays `PUBLISH=no`.
- **For Rob:** how to treat the water slivers, and the retry fix before a publish.

## 14 Dec 2026, mid-morning: what the US slivers hold; retry rounds built (Rob's go 09:38: probe, then the retry fix)

- **All 54 outlines, checked here** (the dry build's check saw only the 47 it had): **8 slivers**, the 7 above plus one
  on land at the Kansas, Missouri and Oklahoma corner (0.047 km², 90 m wide).
- **osm-probe** (new: `osm/sliver_probe.py`, `.github/workflows/osm-probe.yml`; asks Overpass, by the spec's kinds, what
  lies wholly inside each sliver; no Geofabrik downloads). Run 1 got 3 of 8 answers (busy servers sent non-JSON pages);
  run 2, with longer pauses, got all 8:
  - KS/MO/OK corner: **4 minor roads wholly inside** (ways 115433429, 115433445, 115433470, 115433492), 6 crossing.
  - Lake Superior, MN/WI (1.3 km²): **one building wholly inside, Wisconsin Point Lighthouse** (way 1104395937).
  - Long Island Sound (307 and 0.6 km²), the sea off NH/MA/ME (8.3 km²), the three on the Chattahoochee (AL/GA):
    **nothing inside**. Crossing features (a power line, a water body) are whole in a neighbour's file already.
  - So, across the whole US, a full publish would leave 5 features in no file.
- **Retry rounds (queue item 9), built:** `osm/build_shard.sh` and `osm/upload.sh` (moved out of osm.yml); a build job
  makes one pass with no in-job waits; refused extracts go to `retry1`, then `retry2`, each dealt over three fresh
  runners. Tests `tests/test_osm_retry.py`; refusal path run locally (a refused URL lands in the refused list). **Not yet
  run in Actions**: the next osm run is its first real test.
- **10:05, Rob's yes: accept the probed slivers, then publish the whole US.** `osm/spec.json` US market has
  `accepted_slivers` (8 entries: where, `max_area_km2`, what each loses, when probed). `publish.py`'s `outline_check`
  passes a sliver or narrow hole only if a recorded point lies within about 2 km of it and it is no bigger than recorded;
  passed ones are listed under `accepted`, entries that matched nothing under `accepted_not_seen`. A new, moved or grown
  gap still fails the run. Checked on all 54 outlines: 8 slivers and 7 holes accepted, ok; with any one entry removed, it
  fails. Tests in `tests/test_osm_outline.py` (22 OSM tests pass).
- **Cost, corrected:** the bucket's lifecycle rule keeps a release 200 days (not 30), so at quarterly builds about three
  US releases are kept at once: roughly 200 GB, about $3 a month, not $1-2 (plus this week's six-state release, 18 GB,
  until it ages out). Said to Rob before the publish.
- **Publish set for Tue 15 Dec ~06:15** (one Geofabrik build a day), the retry rounds' first real run.


## 2026-12-15 (early): contract rule for Tobler's releases; UKCS blocks back; ids Tobler binds held at publish

Tobler's request of 14 Dec ~23:30 (`docs/atlas-requests.md`) and its watch's issue #1. Rob's yes 05:49.

- **Why the request.** asktobler.com now runs a hand-cut release (v1, v2…) while beta follows main; both read the live
  atlas, and the release can't change until the next one.
- **UKCS blocks (`b7511d28c5973e49`) was dropped, not re-id'd.** GB crawl, 16 Nov 01:15: scored 60 but failed the bar
  (description 35 characters; a pass needs 50 whatever the total; no licence). Tobler bound it at 07:20 (its `defad9a`),
  when the MCP still served failing records; the index went passing-only at 16:57 (`f5d9efb`) and it dropped at the next
  load. Unseen for a month because place-finding reads NSTA directly. NSTA's layer is live, last edited Jan 2026.
- **How ids behave.** Curated: from the slug, pinned when repointed, never retired by the sweep. Hosted: the
  publisher's landing-page address (moving our files to R2 doesn't change them). Crawled: the best-scoring endpoint's
  hash in its group, so a recrawl or remerge can swap it (23% of published records, 62k, have more than one endpoint),
  and a quality rule, retirement or passing-only can drop it. No crawled wave has been recrawled since 15-16 Nov, so no
  crawled id has actually been re-minted yet; retirements happen nightly. The spike-global rerun would be the first.
- **Of the 207 ids Tobler binds** (main `ded48a3`; no release tag yet): 189 curated, 14 hosted, 4 crawled. The 4 are now
  curated with their ids (curated run 8, `tobler-sources.yaml`, pinned): UKCS blocks, NSTA surface points
  `ccf3d4481f921797`, NSTA hydrocarbon fields `ec6cbc6727d51fb9`, EA water abstraction licences `02f871844d7c6748`.
  Licences as the items state (read 15 Dec): blocks and surface points none (unknown); fields "NSTA Open User Licence"
  (terms not read, no rule); EA OGL v3. The surface points' declared extent reaches longitude -133: measured from its
  309 features instead. curated_check: 284 present, 281 passing (the three EEA).
- **The rule** (top of `docs/mcp-tools.md`): only add; anything else after a dated **Retiring:** note and Tobler's next
  `v*` tag after it; a retired id keeps answering until then; the OSM copy too (a new spec beside the current one, to
  agree with the Tobler chat).
- **Held at publish** (`atlas/tobler_bound.py`, `combine.py --hold`, called from `.github/actions-fetch.sh`, so pages,
  deploy-mcp, publishers and the sweep all see it): every `atlas_id` in Tobler's `catalogue/` on main and the newest
  `v*` tag (fallback `vocab/tobler_bound.txt`, refresh with `--snapshot`). A bound id that failed the bar comes back from
  its wave, marked passing; retired endpoints stay on it, `"status": "failing"`; never dropped as covered. An id in no
  wave is an error annotation, not a failed run: Tobler's own nightly check catches it too, and failing every publish
  over a Tobler typo would stop the atlas. The hold ends when neither main nor the release binds the id. Tests
  `tests/test_tobler_hold.py`; checked on the GB wave with the live state (blocks back with its id).
- **Costs of the rule:** meaning changes become new fields plus a wait; a dead service Tobler binds stays listed
  (failing) until the release moves on. **Would have broken it:** the four crawled ids (now fixed); ranking (queue item
  3) changes what `find_datasets` returns, so note it as a behaviour change and wait a release; a kinds spec change on
  the shared OSM manifest.
- **Load:** Tobler's nightly check is ~400 `get_dataset` calls (one D1 row and one cached detail file each, no publisher
  calls). Nothing to do.
- **Seen in passing:** the EA abstraction layer has `Licence_Holder_Name`, which can name individuals; it's served live
  by the EA, but like the EA permit copies it may want a `terms` note. Not done.

## 15 Dec 2026, morning: whole-US OSM copy published (osm run 18)

- `MARKET=us`, `PUBLISH=yes` pushed 06:15 (Rob's yes 14 Dec 10:03; cost said: about $3 a month). Builds 06:16-07:55.
- **54 of 54 built**, release `2026-12-15`, data as of 14 Dec 21:21 UTC; 133.1 million features; FlatGeobuf 47.3 GB +
  GeoParquet 22.4 GB = 69.7 GB. Nothing carried or missing; Colorado is in.
- **Retry rounds:** no runner was refused, so all six retry slots found nothing to do and stopped in 5-13 s. Their
  rebuild path is still untested in Actions.
- **Outline check ok:** 0 slivers, 0 narrow holes, 15 accepted (the 8 probed slivers and 7 holes they leave),
  `accepted_not_seen` empty.
- **Checked from here:** `us.json` 200 with CORS for asktobler.com; 54 regions, the six earlier ids all present; range
  reads 206 with the `fgb` magic bytes for buildings and water in Arizona, Colorado, Florida, Illinois, Puerto Rico;
  record `osm-copy-us` retitled "United States" (ba06c12).
- **The run is red, but not for OSM:** the record chain's pages run (49492707457) deployed fine, then its live check
  ("Live data files are non-empty", added 13 Dec) got HTTP 429 from GitHub Pages on 3,193 of 8,792 files and failed,
  so deploy-mcp wasn't started. Started by hand (49495966120, success). **Fault:** that live check asks Pages for every
  data file at once; it needs to go slower, or count 429 as "not checked" rather than empty. Not fixed here.
- `runs/osm.env` back to `PUBLISH=no`.


## 15 Dec 2026, evening: robustness plan phase 0 started (detail shards on R2, capacity measured, schedules on Cloudflare)

Plan: `claude/atlas-robustness-plan-2026-12-15.md` in the claude.ai project (agreed in outline that morning). Rob's
yeses at 20:27: items 1 (shards to R2) and 2 (measurements), and Cloudflare Cron Triggers (decision 3).

- **Detail shards on R2.** The pages build now also writes every `dz/<xxx>.json.gz` to `atlas-data` under `details/`
  (`atlas/shards_r2.py`): objects named by content hash (`details/dz/<xxx>.<hash16>.json.gz`, never overwritten, so an
  unchanged shard isn't uploaded again and a reader never sees half a build), then `details/current.json` last, only
  after R2 lists every object it names with a size above zero; a copy of each manifest under `details/manifests/`.
  The Worker (`details()`) reads R2 first through the `DATA` binding (manifest cached 60 s per isolate) and falls back
  to Pages when the binding or manifest is missing, a read fails, or the id isn't in R2's shard. A response header
  `x-atlas-details` (`r2`, `pages`, `pages-after-r2`) says which answered; deploy-mcp's smoke test prints it and warns
  if not `r2`. **No contract change**: `get_dataset` and `fetch_features` return the same. The Pages copy and the
  fallback go after 14 clean nights (the plan's phase 0 gate). **Not moved:** the hosted files (`files/` -> `data/f/`),
  because their Pages URLs are in records Tobler reads; that is its own step with a contract note. **Nothing is
  deleted:** old shard objects stay until Rob agrees a prune (about 100 MB per build at most; most shards change
  little). Tested: `tests/test_shards_r2.py`, nine new cases in `tests/test_read_shard.py` (R2 first, every fallback,
  manifest read once), and `wrangler dev --local` with a local R2 and a one-row D1: an id in R2's shard answered with
  `x-atlas-details: r2`, one not in it went to Pages.
- **Pages live check and 429s** (fault noted this morning): 8 requests at a time instead of 32, and files that only ever
  got HTTP 429 are a warning ("not checked"), not a failed run, so the OSM record chain reaches deploy-mcp.
- **Capacity measured nightly** (`atlas/capacity.py`): the sweep times its full index rebuild (`/usr/bin/time -v`:
  peak memory, minutes), the service checks and the whole job, and writes `capacity.csv` and a "Capacity" section at
  the end of REPORT.md on results/liveness: tonight, the most in 14 nights, the limit (runner memory, 350 minutes) and
  the share. Over 75% of a limit is a note, never a failed run. This turns the review's "3-5x ceiling" into a trend.
- **Schedules on Cloudflare** (`cron/`, Worker `atlas-cron`, deployed by `deploy-cron.yml`). One Cron Trigger at :23
  each hour (1 of 250 on Workers Paid; no new cost); `cron/src/schedule.js` lists what is due and dispatches it through
  `workflow_dispatch` with a `scheduled` input: sweep 03:23, 09:23, 15:23; files on the 3rd 04:23; curated refresh 15
  Feb/May/Aug/Nov 06:23; publishers Mondays 10:23; OSM quarterly 05:23 on the 1st-4th, sending the old cron strings
  that osm.yml maps to a market. GitHub's schedules are gone from those workflows (two triggers would build OSM
  twice); **the sweep keeps GitHub's 21:23 slot as a backup** (it stops if today's ran). The sweep records what
  started it (`trigger` in capacity.csv) and REPORT.md notes a night started by the backup. A dispatch is retried twice
  on a 5xx; a 401/403/404/422 stops at once and the scheduled event fails (Workers Logs, observability on).
  **Needs Rob:** a fine-grained GitHub token (this repo only, Actions: read and write) in the repo secret
  `ATLAS_DISPATCH_TOKEN`; until then deploy-cron fails on purpose, the sweep runs only from the 21:23 backup, and
  the first other workflow due is publishers on Monday 21 Dec. Tested: `tests/test_cron.py` (every slot, inputs each
  workflow declares, no workflow left with a GitHub schedule but the sweep, retries), `test_osm_schedule.py` now reads
  the slot strings from schedule.js, and a `wrangler dev --test-scheduled` firing.

## 16 Dec 2026, morning: robustness phase 1 built (endpoint register, dataset_key, first_seen, lookup_layer)

Design agreed 15 Dec (`claude/atlas-phase1-design-2026-12-15.md` in the claude.ai project). What was decided while
building, beyond the design:
- **`ep`'s primary key is (skey, layer, ekey)**, not (skey, layer): one layer can have several published endpoints
  (a crawled copy and a curated record of the same layer; WMS and WFS on one OGC address). Still one key range read.
- **Three columns on `datasets`**: `dkey`, `first_seen` and `fs_basis` (the contract promises `first_seen_basis`).
- **The register stores `moved_skey`/`moved_layer`/`moved_url`**, not a `moved_to` endpoint key: the sweep's
  same-title target may not be in the index at all.
- **A dataset with no endpoint carrying a key keeps its id as key** when that id was a key last time: a curated record
  repointed by hand keeps its pinned id though every endpoint is new.
- **"Same dataset, new layer" and "repointed" need the replacement to arrive when or after the old endpoint left**:
  a sibling that was there all along isn't where it went. The first register marks no moves (no order of events).
- **`svc.last_checked`** carries `last_checked` for matches: one row per service, up to ~45k writes a night, where per
  endpoint it would be ~250k.
- **Only deploy-mcp builds the register** (`IDENTITY=1` in actions-fetch.sh), and keeps it only after a load that
  worked, so the next publish starts from what D1 holds. pages and the sweep don't build it.
- **first_seen backfill**: the earliest of the 18 liveness backups (28 Nov to 15 Dec) holding each endpoint, with the
  crawl date where earlier. Curated records were all crawled again on 15 Dec, so the backups matter for them.
- **ID churn, measured** by replaying key assignment over the 18 backups: 14 -> 15 Dec 0 ids, 0 keys changed; over all
  17 steps 5 ids changed (five EMODnet WMS layers moving from crawled datasets into curated records, 2 Dec), 0 keys.
  No crawled-wave recrawl fell in the window: the recrawl figure waits for phase 3's gate.

## 2026-12-16 (evening): Rob's decisions on the robustness plan; standing replaces the publisher registry

- **Curated tier kept, as "the records Tobler binds".** All 208 records in Tobler's `catalogue/kept.json` are curated
  (284 in the tier; the rest are packs for Tobler). No hand-picking beyond binds and packs. The `curated` field keeps its
  name. Rob had read the plan's "a curated tier that never got curated" as this tier; the part that stalled is the
  publisher registry (four entries in `vocab/publishers.yaml`, issues #2-#13 unticked).
- **Standing replaces the manual registry.** An automatic score per dataset: authority level of the publisher (rules,
  `best_in_class.yaml`, a pre-filled national list for UK/US/AU/NL with evidence links, a one-off model pass for the
  rest), own service vs Esri copy (`trust.py`), health from the sweep history, licence class, completeness, freshness,
  ArcGIS Online `numViews` (Rob: yes, small boost only; capped, neutral when missing, compared within a country), and
  Tobler use. Rob sees edge cases only, in a chat; silence keeps the rule's answer. Tested against an 80-search
  reference set (60/40 development/held back; measured: authority in the top 3, missed from the top 20, copy above own
  service, failing layer in the top 5). Ships behind `rank: "standing"` until Tobler's next release. Design:
  `claude/atlas-standing-design-2026-12-16.md` (claude.ai project). Takes over queue item 3.
- **Phase 4's new repo for OSM extracts and hosted copies: yes.** Rob creates it, empty, when phase 4 starts.
- **Phase 2 seen done on Tobler's side**: its `docs/atlas-requests.md` (16 Dec ~08:30) says it no longer depends on
  stable ids; 205 of 208 kept records found by `lookup_layer`. Runs still call `fetch_features` by id until Tobler's
  publisher-reader switch.
- **Two new Tobler asks, not yet in the queue** (its atlas-requests.md, 16 Dec): `readEndpoints` paging clears
  `exceededTransferLimit` on a failed page (so `may_be_more` reads false with a page missing); SNES `b22a06982f5260d2`
  answers 503 on `fetch_features` (read without geometry).

## 2026-12-16 (night): Tobler's phase 3 asks built; paging fix; two AU landing pages; standing steps 1 and 2

Rob passed on Tobler's asks at 19:10 and said "go with what you think best" on the order: paging, the AU 404s, phase 3,
then standing steps 1-2.
- **Paging** (Tobler's ask 16 Dec ~09:30). `mergePages` in the Worker: a further ArcGIS page that fails ends paging with
  `exceededTransferLimit` kept, so `may_be_more` stays true, and the answer says `pages_note`. Pages after the gap are
  dropped so features stay in the server's order. Tested on the Worker's source (`tests/test_paging.py`); deployed
  (deploy-mcp 49881999654, smoke test green). Not reproduced live: it needs a publisher to fail mid-answer.
- **AU Ramsar `19cf6887948dea7f` and GA waste facilities `3e2cf0ee7b684466` "404 since 16 Dec"**: only their Hub landing
  pages, not the data (both services answer). Hub serves a crawler version of its pages to user agents that look like
  bots (ours has "+https://...", so does Googlebot's); that version 404s when Hub can't resolve the `owner::slug`
  address. Ramsar's item changed owner (`erin` -> `DCCEEW_Geospatial`); the GA slug went too. The other 30 Hub
  landing pages pass with the same agent, so this isn't a blanket block. Repointed both to item-id addresses on the
  Digital Atlas (`/datasets/<item id>`), which don't depend on owner or slug and answer our agent; Ramsar's points at
  the Digital Atlas item, whose CC BY 4.0 is the licence the record cites (AMSIS's copy says CC BY 3.0 AU). Ids
  unchanged (an id comes from the first endpoint, the data service). Curated run 9 (49882566388): 284 present, 281
  passing (the three EEA, as before). **Seventy-four other curated landing pages use `owner::slug` Hub addresses** and
  can break the same way: queued (repoint to item ids by a Hub lookup).
- **OSM release manifests** (phase 3, items 3-4). `osm/release_manifest.py` reads every file of a release back from R2
  (`head_object` for ETag and size, a streamed read for SHA-256) and writes `osm/<market>/<release>.json` = the market
  manifest plus `sha256`/`etag`/`size` (and `parquet_*`) per file, and `pinned`. Fails on a missing file or a size
  that disagrees with the manifest. osm.yml now writes it (never over an existing one) before the market manifest,
  which then carries the same hashes; a carried extract reuses the hashes from the live release's manifest when its
  ETag still matches. `osm-pin.yml` back-filled the four live releases (run 49883169006): uk 2026-12-09 (28 files,
  13.4 GB), nl 2026-12-12 (168), au 2026-12-05 (190), us 2026-12-15 (756, 69.7 GB, under 4 minutes). Checked from
  data.asktobler.com: each equals its live manifest apart from the hashes; sampled files' SHA-256, size and the
  public ETag match. Release manifests sit outside the lifecycle rule, so they outlive their files.
- **Hosted copy snapshots** (phase 3, items 1-2). `atlas/snapshots.py`: `files/<id>/<converted>/` in R2 with the tiles
  byte for byte and an index adding each tile's `sha256` and `bytes`, `atlas_source.conversion`, `conversion_basis`
  and `snapshot`. Never overwritten (same tiles: left alone; different tiles under the same date: the run fails).
  Kept for good for now (67 MB for all 50). `files-snapshot.yml` made the first ones; files.yml now makes one after
  every conversion. **Conversion records for copies converted before 12 Dec** were worked out without converting
  again: from the spec where it settles it (EA's easting/northing columns: "Inverse of British National Grid + OSGB36
  to WGS 84 (6)", the ~2 m Helmert; GEM's lon/lat sheets: none), else from the CRS the publisher's current file states
  (pyogrio `read_info`), with `conversion_basis` saying which and when. GEM's two vector files (no download URL) stay
  `null`, "not recorded". **First snapshots, files-snapshot run 49883937141:** 49 copies, all public and checked
  (a tile per copy hashed from data.asktobler.com; scot-green-belt every tile against the repo; CORS for asktobler.com).
  The 14 Tobler binds, as recorded: the EA three and the three Spatial Hub layers (their GeoJSON states EPSG:27700)
  via "OSGB36 to WGS 84 (6)", ~2 m; NL BRO soil map from RD New via "Amersfoort to WGS 84 (4)", ~1 m (not
  RDNAPTRANS); NNN and landscape policy from EPSG:3035 via "ETRS89 to WGS 84 (1)"; SA heritage from GDA2020 via
  "GDA2020 to WGS 84 (2)", ~3 m; JNCC, NPI, England's conservation area gaps and Peatlands of Wales: none (WGS 84
  already). The uploads took ~45 minutes (one tile at a time); fine for a monthly run of a few copies.
- **Standing step 1: how many published datasets have an ArcGIS Online item.** Of 263,405 published (the R2 detail
  shards, 16 Dec 07:02): an item page as landing page 5,035; a Hub landing page 27,788; hosted on ArcGIS Online 1,393:
  **34,216 certain (13%)**. Another 108,077 are on other ArcGIS servers; a sample of 400 searched on ArcGIS Online by
  service address (https and http, service and layer) found an item for 82, 20.5% (95%: 16.5-24.5%), so about
  **22,000 more (18-26k)**. 121,112 have no ArcGIS endpoint (not counted; OGC items exist but are rare). **About
  56,000 in all (52-61k), 21%.** Rob guessed ~30k: right for the certain part, about half the likely total. Median
  views among the sampled hits: 2,504. Item ids are already known for 9,241 distinct items (12,037 datasets); 20,615
  datasets have only a Hub slug page.
- **`numViews` kept in the harvest**: `PortalRecord.item_id`/`views` (ArcGIS Online harvest: id and views; Hub feeds:
  the id when the identifier or landing page holds one), carried onto `Layer.agol_item`/`agol_views` in spike. Not
  in datasets, D1 or the contract yet. Tests: `tests/test_portal_items.py`.
- **Backfill, planned (not built):** a separate nightly job (`views.yml`, from atlas-cron), not inside the sweep: the
  sweep runs 213 of 350 minutes and this shouldn't share its failure. (1) Known ids: `id:(a OR b ...)` searches, 100
  items a request, ~95 requests for all 9,241. (2) By service address, `url:"https://..." OR url:"http://..."`, one
  search a service: ~34k other-server services, the 20,615 slug-only Hub datasets and the 1,393 hosted ones, **capped
  at 3,000 searches a night** (~2.5 weeks), anonymous, 2 a second, with the atlas's agent. (3) Then refresh views for
  known items monthly, by id (cheap). Results on `results/views` (`views.parquet`: dataset_id, item_id, views,
  views_at, found_by), backed up to R2. Used only from step 5 (ranking), as a percentile within its country.
- **Standing step 2: the reference set.** `tests/ranking/searches.yaml`: 80 searches, 20 a market, 12 development and
  8 held back each, written from who publishes what; scorer `tests/ranking/score.py`; `ranking-eval.yml` runs it
  live. **Baseline** (run 49885602913, results/ranking): development 48: top 3 26, missed 12, Esri copy above 0,
  failing in the top 5 4, MRR 0.488 (UK 0.738, AU 0.562, NL 0.336, US 0.314: US missed 6 of 12, FEMA's NFHL among
  them). Held back 32: top 3 17, missed 3, copy above 1, failing in top 5 2, MRR 0.444. **Two flaws seen in the set**
  (left as written; Rob's call whether to correct): matching is on the publisher only, so `uk-councils-leeds` scores
  #1 on an ONS layer that isn't council boundaries; and `nl-landscape-maastricht` doesn't accept IPO, which publishes
  Provinciaal Landschapsbeleid for the provinces (it came top). Fixing either after seeing results risks fitting the
  set to the ranking, so it needs a rule written first (e.g. an optional title pattern for every search).

## 16 Dec 2026, 20:30: the atlas's copy of the voice deleted

Rob, 20:28: "you can delete the voice files". Tobler's v2 (cut 19:30) and its preview serve the voice from Tobler's own
bucket `tobler-assets` through `/hosted/voice/` (checked: asktobler.com answers 200 for the manifest there). Deleted
`atlas-data/voice/kokoro-82m-v1.0/` (six model files and the manifest) with a new run-file workflow, `voice-retire.yml`,
which lists first, refuses a folder that isn't a voice version or holds over 20 objects, and checks the listing is
empty afterwards. Still pointing at the old address: github.io's `?stay=1` page (everything else there redirects to
tobler-web) and Tobler's Node voice scripts (`scripts/browser-voice.mjs`, `voice-samples.mjs`, a test in
`test/config.test.mjs` that only compares strings). Told Rob, for the Tobler chat. To bring the copy back: `voice.yml`
at the revision in mcp-tools.md. `voice.yml` itself stays.

## 16 Dec 2026, late night: Tobler's open asks (layer_count, SNES, manifest base)

Rob passed on Tobler's open list (23:38). Already done before this session: the failed-page fix (16 Dec night,
`mergePages`, `pages_note`), the contract rule for the live release (15 Dec; the nightly-check load answered then:
no need to spread it), and the 13 Dec empty `dz` hardening (pages fails on an empty file, R2's copy refuses one, the
Worker reads R2 first and re-reads a bad Pages copy past the cache). Built tonight (mcp-tools.md 16 Dec late night):
- **SNES 503s were the Worker's memory, not DCCEEW.** The layer sends 7 species a page, ~8 MB a page with geometry at
  the tolerance a small box gets (box width / 1000). Reading two more pages in parallel and building the MCP reply
  peaked at ~134 MB of heap in Node (Workers have 128 MB; Cloudflare answers a bare 503). Now further ArcGIS pages are
  read only while the publisher's bytes stay under 8 MB (`PAGE_BUDGET`), and a single answer over 9 MB (`ANSWER_CAP`)
  isn't parsed. Both say so (`pages_note`, or an error naming the size and `include_geometry: false`). Measured: 8.1 MB
  answer peaks at ~81 MB, 10.4 MB at ~102 MB, hence the caps. General, not a rule for SNES. Live: the Latrobe box with
  geometry now returns 7 and the note (7.6 s); without geometry it reads to the limit.
- **Overlapping pages.** Checking SNES without geometry live gave 14 of 20 across 3 pages: DCCEEW's server repeats
  records between offsets (offset 7 repeats three of page one's seven). Further pages now leave out features already
  in the answer by object id (`id`, else OBJECTID/FID/OID); `pages_repeated` counts them and `may_be_more` stays true.
- **`layer_count`** (Tobler's F101): an empty ArcGIS answer with no error asks `where=1=1&returnCountOnly=true` once,
  uncached, 15 s, without Tobler's `where` or the box; `layer_count` or `layer_count_error`. Live: England's SAC layer
  in Edinburgh and with `where: 1=0` at the Wash both say 1,919; a box with features carries none.
- **OSM release manifests' base:** `osm/release_manifest.py` writes the release manifest with `base` moved up a folder
  (`""` -> `"../"`) and, with `--market-out`, the market manifest with its own base; osm.yml uses both. The four
  back-filled release manifests stay as they are (Tobler pins their SHA-256). The carried-extract age is noted in
  mcp-tools.md beside `carried`.
- Tests: `tests/test_fetch_answer.py` runs the Worker's whole `readEndpoints` against a fake publisher
  (`tests/fetch_driver.mjs`); paging and release-manifest tests extended. Still open from Tobler's list: P3c, source
  coordinates for projected hosted copies (its own step).

## 18 Dec 2026, morning: the nightly publish race, mcp-check for the phase 0 gate

- **What happened.** No publish on 17 or 18 Dec. GitHub's 21:23 backup sweep started at 00:50 and 01:50 UTC, so it
  counted as the new day's sweep. Cloudflare's 03:23 dispatch queued behind it (sweep's group doesn't cancel), found
  the day done and cancelled itself. Its `workflow_run` started a pages run that does nothing, but pages has
  `cancel-in-progress: true` in one shared group, so it cancelled the real build (run 50225605555, 04:34). deploy-mcp
  then had nothing to deploy. deploy-mcp carried the same risk.
- **Fix (Rob's go 07:15).** sweep.yml's `due` step: a `schedule` run that starts before 21:00 UTC (i.e. GitHub started
  the 21:23 backup after midnight) stands down; the backup only covers its own day. pages and deploy-mcp: runs set off
  by a cancelled or skipped upstream get their own concurrency group (`<name>-<run_id>`), real runs share `<name>-live`.
- **mcp-check now runs by itself.** The phase 0 gate (14 nights green) couldn't be counted: mcp-check only ran on a
  push or by hand, last on 16 Dec. Now after every deploy-mcp that succeeded (`workflow_run`), and daily at 11:23 from
  atlas-cron (`schedule.js`, test in tests/test_cron.py). Each run appends `date,time,result,trigger,run` to
  `history.csv` on results/mcp-check (the branch is still force-pushed; history is carried forward). Gate restarted
  from 18 Dec.
- **Checked:** tests 355 passed; deploy-cron green; pages (push) green incl. live-check; deploy-mcp smoke `r2`,
  identity incremental 0 rows; mcp-check started by deploy-mcp twice, both green, history.csv written. Not seen yet: a
  full night under the new rules.
- **The resolving floor (not changed; Rob's call 12).** 95.0% on 18 Dec against a 95% floor (96.2, 95.6, 95.1, 95.0
  over four nights). Of 28,698 checked, unretired endpoints not resolving, 23,389 (81%) are on 78 hosts that are
  wholly down (80%+ of 20+ endpoints failing). Without those hosts the rate is 99.0%. EEA alone is 1,748 endpoints.
  Retirement takes such hosts out of the figure, but slower than new outages arrive this week (243, 268, 381 retired).
  Options: (a) floor measured without wholly-down hosts, at 97%, with down hosts reported and alerted separately
  (new down host holding curated records or over N endpoints); (b) drop the floor, keep the half-point drop rule;
  (c) lower it again. Recommended (a).

## 18 Dec 2026, morning: the resolving floor reads the rate without wholly-down hosts (Rob's call 12: option a)

- **Rule.** atlas/watch.py's floor (97%) and drop (1 point a night) now read `resolving_rate_up`: the resolving rate
  over checked, unretired endpoints on hosts that are not wholly down. Wholly down = 50%+ of a host's 20+ endpoints
  failing at their last check (`hosts_wholly_down`, `HOST_OUTAGE_SHARE` in atlas/sweep.py; today's 80%-of-services
  `down` list is unchanged). Outages become a note ("Hosts wholly down: N holding M endpoints (+/- since ...)"); a
  curated record on a down host still fails the night through the curated rule. The overall rate stays in REPORT.md.
  Rows before 18 Dec keep the old rule (95% and half a point on the overall rate). New history.csv columns:
  `resolving_rate_up`, `hosts_down`, `hosts_down_endpoints`, `hosts_down_curated`.
- **Why 50%, not 80%.** Back-tested on the 21 states in the liveness-backup release (28 Nov-18 Dec). At 80% the
  measure fell to 96.8-97.2% on 11-14 Dec: Cabo Verde, Rutgers and the NWT test hosts were 60-70% failing while their
  endpoints were rechecked over several nights, so an outage only left the measure halfway through. At 50%: lowest
  97.8% (11 Dec), largest one-night fall 0.64 points (10 Dec, as new outages began). Neither rule would have failed a
  night in the window. 18 Dec: overall 95.0%, without down hosts 98.7%; 91 hosts down, 21,872 endpoints, none curated.
- **Not covered.** A slow fault of ours below a point a night and above 97% won't fail a night; the weekly look at the
  report is what catches that. Robots refusals still count as not resolving, as before.

## 21 Dec 2026: Tobler's note after cutting v3 (recorded, nothing decided)

Rob passed on the Tobler chat's note. Tobler v3 is tagged and live on asktobler.com. Its pages call only
`find_datasets` and `get_dataset`; its scripts still call `lookup_layer` and `fetch_features`; nothing of Tobler's
calls `vocabulary`. Its runs now read pinned, hash-checked files on `atlas-data`, so published snapshots and releases
are add-only. Recorded in mcp-tools.md (who calls each tool; the 21 Dec entry) and HANDOVER.md. No code, workflow or
bucket change. One gap found while writing it down: the 200-day lifecycle rule on `osm/20*` deletes OSM release
folders that Tobler may have pinned. Left as it is; it's Rob's call 13 in HANDOVER.md.

## 22 Dec 2026, evening: Hub landing pages by item id; the EA line gets its one retry

- **Hub landing pages.** Every curated `owner::slug` Hub address now uses the item id on the same site
  (`/datasets/<item id>`). It was 43 records, not 74: the 16 Dec figure counted mentions in the seeds (73, since most
  records give the page twice). 30 of the 43 have a `landing` endpoint the sweep checks; 13 (tobler-sources) only a
  `landing_page`. Each id came from the data service's own `serviceItemId` (35) or the Hub page (8, the AU ones), and was
  accepted only if the item is public and its service address is the record's. Checked with the atlas's agent (Hub
  serves bots a different page): all 43 new addresses answer 200 with the same page title as the old one.
- **mcp-check's failure this morning (08:01)** was the EA's surface water WMS timing out at 25 s near Hull; the 11:23
  run passed. One retry after 30 s now, only for a timeout or a 429, and the line says when it was used (queue item 1
  allowed for this). **Phase 0 gate:** it asks for 14 days of success only, so by the letter it restarts on 23 Dec
  (earliest pass 5 Jan). Every deploy's smoke test and every empty-shard check stayed clean, so Rob may waive it.
- **The 18 Dec fixes work:** on 21 and 22 Dec GitHub's late backup sweep stood down after midnight, and the 03:23 run,
  pages and deploy-mcp all completed.

## 22 Dec 2026, night: ArcGIS Online views, the backfill job (standing step 1)

`atlas/views.py`, `views.yml`, daily at 13:23 UTC from atlas-cron; results on results/views and R2 `atlas-backup/views/`.
Two changes from the 16 Dec plan, both from measuring first:
- **20 addresses a search, not one.** 120 random services: the same items in batches of 10 and 20 as one at a time, none
  missing or added; 40 made the address too long. A night's cap stays 3,000 requests, two a second.
- **Layers are searched as well as services, and a layer match wins.** The `url:` search matches a whole address
  exactly. CAPAD: the department's own item is on `/FeatureServer/0` with 71,651 views; the items on `/FeatureServer` are
  three people's copies with 133-182. Searching services only, as planned, would have recorded the copies.
Of several items on one address the most viewed is kept. No item found means no row (not zero views). Items are refreshed
by id after 28 days, addresses searched again after 180. Ten failures in a row stop a run; over 20% failing turns it red.
Nothing reads the result until ranking (step 5); no contract change. Trial from the workspace: 489 datasets, 45 requests,
0 failed, 224 with views (46%; curated and US only, so not the index's share).

## 22 Dec 2026, 20:37: Rob's answers

- **Authority levels, the model pass:** yes (about $0.15 on Haiku at batch rates, under $1 with retries). After the rules
  and the national list, so it only sees names they can't place. Nothing is marked top level on the model's word alone.
- **Phase 0 gate:** 22 Dec 08:01's mcp-check failure doesn't restart it. The fault was the EA's server; `r2` answered
  every smoke test. Earliest pass stays 31 Dec.
- **MHCLG planning data consultation** (closes 30 Dec): no response.
- First full views run (51148855118): 3,000 requests, 0 failed, 30 minutes; 58,089 addresses searched, 203,962 to go;
  17,375 of 265,083 datasets have a count (12,249 by landing page, 4,894 by layer, 232 by service).

## 22 Dec 2026, late evening: authority levels built (standing step 3), nothing live

- **What.** `atlas/authority.py` gives every dataset a level (national or international authority, national, regional,
  local, academic, other, unknown) and says on what basis. Order of evidence: the server, ArcGIS organisation or address
  path of a listed body (`vocab/national_bodies.yaml`: 101 bodies in the four markets and 9 international, each with an
  evidence link); the credit, only on a government, shared, curated or Esri-copy server; words in the name; the crawl's
  publisher type, except `public-body`, `unknown` and `curated-collection`, which say nothing; then the model.
- **Why servers before credits.** PDOK credits everything to "PDOK" but its addresses name the owner (19 of them), and
  councils, states and ministries all carry the type `public-body`. A credit alone never gives the top level on a
  reuser's server; it's kept in `authority_claim`.
- **Devolved bodies are `regional`,** as the design says; Rob is asked whether they should be the authority for their nation.
- **Misnamed publishers** (`vocab/publisher_corrections.yaml`): the 18 servers in the handover, plus 8 more with the same
  fault (MassGIS, Utah Geological Survey, Wyoming DEQ, Maryland SHA, Utah Wildlife, Illinois DNR, Ohio PUC, Sandy City):
  1,365 datasets. Each was looked at; dwrmapserv.utah.gov is Wildlife, not Water. A correction needs both the server and
  the wrong name, so a good credit on the same server is left alone.
- **The model pass** (authority run 51172328125, Haiku 5.5, batch): 2,902 names and 178 controls. **Cost $0.27**, over
  the $0.15 estimate (1,230 input tokens a name, not 770: the tool's description and non-Latin names), under the $1
  Rob allowed. Controls: 174 of 178 agree, 153 of 154 where the model was sure, but controls are easy names. By hand: 60
  random "sure" answers, none wrong; the unsure ones were mostly right, except 828 "im Auftrag von <village>" names it
  split between regional and local, now a rule (local: the plan is the municipality's). Answers in `vocab/authority_model.csv`; 338
  foreign bodies it calls the national authority count as `national`, since nothing is top on its word alone.
- **Result.** Unknown: 3,557 of 265,083 (85,785 on the first pass, before the model). Four markets: 973, of which 904 are Logan City Council's
  planning scheme on WSP's server.
- **Edge cases** for Rob: `docs/authority-edge-cases-2026-12-22.md`.
- **Not live.** Nothing in the publish or the Worker imports it (a test checks). Names and types ship with the ranking
  change, behind `rank: "standing"`. Tobler's v4 is out (the publish already reads its bound ids), so the 15 Dec rule's
  "after Tobler's next release" is met for step 5; it still needs its contract note first.

## 22 Dec 2026, 21:39: Rob took all the authority recommendations; applied, still not live

- **Levels** (`vocab/national_bodies.yaml`): the twelve devolved bodies are national authorities; so are the Crown Estate,
  Defra group's two organisations (uncredited layers), the National Heavy Vehicle Regulator, Het Waterschapshuis, the twelve
  provinces' joint set, and RVO for Natura 2000 only, by address. National: UK-AIR, Canal & River Trust, CSIRO, AIMS,
  ProRail, Informatiehuis Water. Regional: DC, Susquehanna, the Gulf council, tribal governments. Academic: North West Atlas.
  Australian state agencies stay regional; **step 5 should test ranking a state's own body first, inside its state, for
  planning, mining, heritage and land titles.**
- **Names** (`vocab/publisher_corrections.yaml`): 40 more server corrections, 66 in all, covering 5,973 datasets. Checked by
  host name, folders, extent or website title. "Ncboc" is Newton County, Georgia, found by its extent.
- **`edition`**: a new field, `superseded` or `draft`, for servers that keep old versions beside the current one. Logan City
  Council only so far: 737 superseded, 13 draft, of 904.
- **A guest rule:** a council's or charity's layer in a listed body's ArcGIS organisation keeps its own level.
- Unknown is now 2,603 of 265,083, and 19 in the four markets. No model call, so no cost.

## 22 Dec 2026, late: standing step 4: ranking set corrected, licence class, health, and the publish that waits for Rob

**(a) Ranking set (Rob's call 11, closed).** Every search now has a `title` pattern the result's own title must match as
well as the publisher (underscores read as spaces), and `nl-landscape-maastricht` accepts IPO. Written from the atlas's
seeds and what the bodies call their data, committed before any score (the two commits before this entry), then checked
for existence against the index, not against any search's answer. That check changed one pattern: `risico` alone also
matches a province's soil compaction risk. The saved 16 December answers, scored again:

| | top 3 | missed | right body, wrong layer first | MRR |
|---|---|---|---|---|
| development (48), as first scored | 26 | 12 | not counted | 0.488 |
| development, corrected set | 20 | 17 | 11 | 0.416 |
| held back (32), as first scored | 17 | 3 | not counted | 0.444 |
| held back, corrected set | 13 | 9 | 12 | 0.343 |

**The corrected rows are the "before" for step 5.** Three development searches can't be won by ranking, because the index
has no such layer from that body: Defra's AQMAs, CAL FIRE's hazard zones, Victoria's flood extents. They stay in the set
(a miss is a miss for Tobler) and are named so nobody tunes for them. Scored on results/ranking,
`2026-12-16-baseline-rescored-2026-12-22` (no per-search lines for the held-back set).

**(b) Licence class** (`atlas/licences.py` `classify`, `python -m atlas.licences DATASETS.parquet`). By rule, from the
published `licence`, `open_licence` and `licence_note`; it changes none of them.

| | UK | US | AU | NL | other | all |
|---|---|---|---|---|---|---|
| open | 4,483 | 78 | 9,455 | 2,179 | 47,861 | 64,056 |
| open-inferred | 0 | 3,406 | 0 | 0 | 0 | 3,406 |
| esri-mla | 6 | 3 | 16 | 0 | 1,498 | 1,523 |
| restricted | 537 | 140 | 244 | 3 | 4,512 | 5,436 |
| stated | 2,687 | 1,377 | 411 | 1 | 36,154 | 40,630 |
| unknown | 3,118 | 62,795 | 7,257 | 4,804 | 72,058 | 150,032 |

- **A credit isn't a licence.** The design says `stated` is any licence text we can't place. Most of what sits in the
  licence field is a credit ("King County": 78,545 datasets) or a bare copyright line (5,430), which say who made or owns
  the data and nothing about use. Those are `unknown`, not `stated`. Placeholders ("License Not Specified", INSPIRE's
  "conditions unknown") are `unknown` too.
- Text naming Esri's agreement is `esri-mla` even where it also names an open licence (33 datasets).
- **Open licences the old rule misses:** 5,299 datasets are `open` here while `open_licence` says false, because
  `OPEN_LICENCES` in quality.py doesn't read the Open Government Licence's own address (hyphens), Canada's or Ontario's,
  opendata.swiss's codes or Germany's GeoNutzV. `open_licence` is a field Tobler reads, so it isn't touched here.
- An old fault seen on the way: "Raleigh, NC 27603" reads as non-commercial in quality.py (64 datasets, one of which had
  been crawled as open). `licence_class` doesn't repeat it.

**(c) Health** (`atlas/health.py`). The state holds only each endpoint's latest check, so on its own it can't give a share.
The nightly backups can: 25 of them (28 Nov-22 Dec, none missing) hold every check since 28 Nov and the last one before
that, 2.6 million in all. A full 30 days from 27 Dec. A dataset gets about four checks in 30 days (a curated one, one a
night), so the share moves in quarters: "missed some", not an uptime. Downloading 400 MB of backups each publish is no
way to run it, so the sweep will keep the last 30 days in a new state column, `recent`, back-filled once from the backups
(+0.3 MB on 16.8 MB). Today: ok 238,034, failing 18,143, flaky 6,054, empty 943, unknown 1,909.
Flaky is two or more missed days and over a tenth of them; the first try, two misses flat, called curated records flaky
for 2 in 25.

**(d) The publish, built and waiting for Rob** (branch `standing-step4-publish`: combine.py, viewer_data.py, sweep.py,
sweep.yml). New columns in datasets.parquet and one new object, `standing`, in each detail record. Publisher names and
types stay as they are. A fault in the new fields leaves them blank with an error in the log; it can't stop a publish.
**Before and after, on the full index** (same waves, tags and sweep state): 265,083 rows and all 32 existing columns equal;
the D1 load byte for byte the same (344 MB of SQL and the row hashes); 828 viewer files byte-identical; all 4,096 detail
shards equal once `standing` is taken out. The Worker names every field it returns, so its answers don't change either.
Shards grow from 130 to 133 MB. add_standing takes about a minute here and doesn't raise the peak memory (5 GB).
A share changes for about 14,700 datasets a night, so nearly every shard is uploaded nightly; in D1 (step 6) load the
label and `failing_since`, not the share or the count.

## 22 Dec 2026, 23:20: Rob's answers on step 4: merge now, and the licence cases

- **Merge and publish now:** yes. Branch `standing-step4-publish` into main.
- **ONS's licence page link** (1,430 datasets): `open`. ONS's page puts boundaries, maps and lookups under OGL v3; Northern
  Ireland postcodes need a separate licence for commercial use. UK is now 5,913 open, 1,257 stated; all 65,486 and 39,200.
- **Kept as built:** credits and bare copyright lines `unknown`; "no conditions apply" `stated`; Living Atlas copies with no
  terms `unknown`; Canadian cities' own licences `stated`. Defra's UK-AIR link (49) stays `stated` too: its page mixes OGL
  with Ordnance Survey terms that need a licence for commercial use.
- **`open_licence`** is put right in step 6 on the datasets that name an open licence (5,299, and ONS's 1,430), with a
  contract note first.

## 22 Dec 2026, 23:50: step 4's publish checked live

Pages 51195694373 (live-check green), deploy-mcp 51197728990, mcp-check 51199293467, all green. Every one of the 4,096 live
detail files on R2 was compared with the build before it: 262,812 records, all with `standing`, none different once it is
taken out. The D1 load had 0 rows to write. The viewer opens a dataset's details with the new files at desktop and phone
size, no script errors (run locally on the full build, not on the live page). Health has no share or `flaky` until the
first sweep with `recent` (23 Dec, 03:23).

## 23 Dec 2026, early: data for Tobler's CAP skill built and published (queue 2 iii to v; Tobler, 12 Dec)

Rob, 22 Dec 23:12: fill the gaps for communication, access and proximity. Hosting was his yes of 2 Dec. Reply for Tobler:
`docs/cap-data-reply-2026-12-22.md`.

- **One world file a technology, not 642 country files** (a change from the 2 Dec plan). All countries but Kosovo sit on one
  grid, so nothing is resampled; a reader needs no country code and a border site reads properly. Whole percent in a byte:
  the rounding (half a point) is nothing beside a margin of 40 to 50 points. 0.26 GB against 4.27.
- **Kosovo** is 0.15 of a cell off the grid and goes on the nearest cells. 98 border cells are claimed by two countries;
  the higher value stays. All 214 countries read back equal to the source (one cell each).
- **Correction to 2 Dec:** the margin is constant within a country and technology, not across countries (4G below the
  estimate: UK 0.515, Ghana 0.116, US 0.345). Published as `margins.json`.
- **A failed run, and why.** The first coverage build stopped after 75 minutes at Kosovo: the grid check was right, and
  ten files had been read before assuming all 214 matched. Reading every header first takes four minutes. Also:
  `peek.RangeFile` now waits when Zenodo says 429, and three archives at once cut the build to 23 minutes.
- **A list that can't place a row stops.** Emergency departments come as addresses; a hospital dropped would read as "none
  near here". Postcodes through postcodes.io (ONS), Dutch addresses through PDOK, which must agree on the postcode.
- **Small typed-out tables** (`vocab/tables/`) are allowed where a public body publishes only a PDF: Wales's 12, first.
- **Not read:** NHS England's statistics pages (robots.txt) and the AIHW's API (blocks automated readers).
- Runs: grids 51197500865 (travel) and 51214059154 (coverage); files 51198840965; curated run 11 51218064154. Tagging
  under a cent.

## 23 Dec 2026, 07:10: Rob's three answers on the CAP data

- **AU OSM rebuild (ACT, NSW, Victoria): yes, publish.** One build with helipads and ambulance stations, once Tobler's spec v3
  adds them (still v2 today). Not started.
- **Coverage authors: no email now;** usage is low. Ask when Tobler goes commercial, before anyone pays.
- **World Port Index: yes,** host it if NGA's site is still down at the end of January.

## 23 Dec 2026, morning: standing step 5, the ranking behind `rank: "standing"`; Australia on OSM spec v3

**Checks first.** The 03:23 sweep passed (resolving without down hosts 97.5% against the 97% floor; 8 curated not answering:
TCEQ's six, LandMark, and Canada's elevation service, new today). `recent` holds: 2,597,898 checks on 578,109 endpoints from
25 backups, and the state has the column. Tobler's OSM spec reached version 3 at 07:23.

**Australia rebuilt** on spec 3 (Rob's yes, 07:10; osm run 51275973982): release `2026-12-23`, 14 of 14 extracts, none
carried, no slivers, 3.1 GB. ACT, NSW and Victoria have `minor-roads`. New kinds read back from the published files.

**The ranking.** One number per match, a product: fit (square root), text relevance (square root), authority, trust, health,
edition, licence, views (5% at most). In the Worker (`STANDING`, `standingScore`), opt-in, and answering in the usual order
with `rank_applied: "fit"` until D1 has the columns (step 6). `api_data.py --standing` writes them; deploy-mcp doesn't pass it.
- **A body's top mark is only for its own subject** (`vocab/body_concepts.yaml`). Without it the US EPA's county boundaries beat
  the Census Bureau's and Geoscience Australia crowded out Western Australia's geological survey. Written from the bodies'
  subjects and committed before any score with it. Australian state bodies count as the authority where the constitution
  leaves a subject to the states. It took development from 0.565 to 0.614.
- **Curated records count as the authority for their concepts,** the design's "bound records first". No change to the MRR;
  it lifts world lists by volunteers (airports). A version lifting only low-level publishers' records scored 0.640; not used,
  since the only case for it was the score.
- **The weights are round first guesses, not tuned.** Tuned on three markets they did no better on the fourth (0.604 against
  0.614), so the best-looking tuned set (0.660) was fitting noise.

**Before and after** (local copy of today's index, the Worker's own code; "before" is 0.412 today against 0.416 on 16 Dec's index):

| | top 3 | missed | Esri copy above | failing in top 5 | wrong layer first | MRR |
|---|---|---|---|---|---|---|
| development (48), usual order | 20 | 18 | 0 | 5 | 11 | 0.412 |
| development, standing | 33 | 7 | 3 | 1 | 15 | 0.614 |
| held back (32), usual order | 13 | 9 | 1 | 4 | 12 | 0.344 |
| held back, standing (run once) | 24 | 4 | 2 | 0 | 8 | 0.687 |

By market, held back: UK 0.342 to 0.938, AU 0.750 to 1.000, NL 0.227 to 0.523, US 0.057 to 0.286. Better 41, worse 1 (USGS
elevation at Asheville, 4th to 5th). **The held-back set is now used for this design.** A later change to the ranking
needs fresh held-back searches before a claim like this one.

**What got worse, or isn't solved:**
- **Subjects councils hold.** The set barely tests these: nearly every right answer in it is a national or state body. A probe of ten
  subjects in Leeds, Houston, Brisbane and Utrecht: local bodies in the first five fell from 88 to 63 of 200. Some of that is
  right (Dutch buildings from Kadaster), some wrong: Brisbane's planning schemes drop out of the first five behind Queensland's.
- **A curated record with a side concept can come first:** SSSI Impact Risk Zones for `planning-application` in Leeds.
- **The right body's wrong layer** is still first more often on development (11 to 15). Standing knows who, not which layer.
- Still missed on development: three the index doesn't hold (AQMAs, CAL FIRE's zones, Victoria's flood extents), US counties
  near Chicago (the Census Bureau's other boundaries come first), CBS districts, Brisbane flood, Dutch external safety.
- Brisbane's own "[Superseded]" titles aren't marked `edition`; only Logan's server is.

**Known cases:** airports near Glen Affric (2 km, `query`) 32nd and 38th of 38 to 3rd and 4th, behind Global Energy
Monitor's LNG and coal terminals, which are curated and tagged `port-airport` too. Natura 2000 near Nijkerk 5th to 2nd with the
text, RVO's 20th to 4th by concept alone. NFHL in Houston 63rd to 1st. State's own body first inside its state: already so
in most places by fit; it improves near a border (Albury 9th to 3rd for planning, 11th to 4th for land titles), where the
neighbour's layers still reach over because extents are boxes. South Australia and the Northern Territory mostly have no layer of
their own that the probe found.

Tested: 450 tests; 198 varied calls give the same answer as the deployed code when `rank` isn't given; the D1 load without the
flag is byte for byte the same. Not tested: D1 itself (SQLite stood in), and `rank: "standing"` live, which waits on step 6.
Seen on the way: `worker/src/vocab.json` lacks five concepts that `vocab/concepts.yaml` has (groundwater-protection, mining-legacy,
air-quality-area, contaminated-land, pollution-source), so the `vocabulary` tool doesn't list them.

## 23 Dec 2026, 09:10: councils keep their subjects, and standing step 6 is live (Rob's calls 18 and 19: fix first, then load)

- **34 new searches** whose right answer is a council (`dev-local` 16, `held-local` 18, no town in both), written and committed before
  the change. They showed step 5 as built was doing real harm there: development MRR 0.860 in the usual order, 0.470 by standing.
- **The fix:** `local` in `vocab/body_concepts.yaml`: councils are the authority for planning, parking, trees, waste, licensing,
  community facilities and greenspace everywhere, with contaminated land, brownfield and rights of way in Great Britain, and
  parcels, addresses and schools in the US. No weight changed.

| MRR | usual order | standing, before the fix | standing now |
|---|---|---|---|
| councils, development (16) | 0.860 | 0.470 | 0.743 |
| councils, held back (18, run once) | 0.686 | not run | 0.691 |
| national and state, development (48) | 0.412 | 0.614 | 0.614 |
| national and state, held back (32) | 0.344 | 0.687 | 0.687 |

- So on council subjects standing is level with the usual order, not better. Worse on the held-back 18: parking in Olympia (10th to 18th), parcels at
  Baraboo (1st to 8th; the county's other layers come first). On development, Glasgow's libraries (1st to 15th): the council's
  services are failing in the sweep, so sinking them is right.
- **Step 6:** deploy-mcp 51287577677, one full reload; D1 821 to 829 MB. deploy-mcp now passes `--standing`, stops if the standing
  fields are blank on over 2% of datasets, and its smoke test fails unless Houston's flood search really ranks by standing.
- **Checked live** (ranking-eval 51289917440 and 51290323500): all four sets score the same as the local copy, in both orders.
  234 default searches gave the same answer from the old code and table as from the new (locally).
- **Both held-back sets are now used.** The next ranking change needs new searches.
- **Left from the design's step 6:** `trusted_only` and `exclude_licence_class` (the columns are loaded, so no reload), the
  same fields on `get_dataset` and `lookup_layer`, and `open_licence` put right on 6,729 datasets (contract note first).
- Seen: FEMA layers with no country recorded turn up in Glasgow.

## 23 Dec 2026, afternoon: standing step 6, the rest: filters, fields, vocabulary

- **"Trusted" is whose server it is, no more.** `trusted_only` keeps `trust` = `curated`, `registry`, `auto` or `listed`. It doesn't mean right,
  current, answering, openly licensed or the authority for the subject. Contract note first, as pushed at each step.
- **`listed` is new, and why.** Built on `trust` as it stood, the filter dropped England's National Parks, National Nature Reserves and Local Nature Reserves
  near Hexham: Natural England's organisation, the Met Office's, CSIRO's and others miss `auto`'s 95% because the crawl read some publisher types
  wrong. 1,213 datasets on a listed body's own server now say `listed` instead of `none`. Turned down: calling them `auto` (it would move the standing order,
  and both held-back sets are used), and counting any national authority as trusted (446 are Esri-hosted items that only credit one).
- **A filter never falls back.** `rank: "standing"` answers in the usual order when the columns aren't loaded, and says so; the filters give an error,
  because an unfiltered answer that looks filtered is worse than none.
- **A `trusted: false` entry in publishers.yaml now gives `none`,** so the published value alone says whether a dataset is trusted. No dataset changed.
- **Why the vocabulary went stale:** `worker/src/vocab.json` was written by hand on 15 Nov, with nothing to say it was a copy; concepts.yaml changed on 24 Nov. It was
  six concepts short (`landfill` too, not the five counted this morning), four definitions old, and lacked the capability `cloud`. The tags and searches
  always had them. Now generated, with a test.
- **Proved.** Against the full index: a local build matched live D1 row for row before the change (0 to write). After it, 1,212 rows
  differ, in `trust` only. 482 calls (the 114 reference searches in the usual order, `fit`, `standing` and without a concept, plus 26 others), old Worker and table against
  new: same results, same order; the only difference is `trust` inside `standing`. 463 tests.
- **Live:** deploy-mcp 51346027833, incremental; mcp-check 51348102223 green; mcp-ask 51349986641 (both filters, a bad class, a lookup). The push's own deploy
  (51343886713) was cancelled by the one pages set off, after its load had finished. A push touching `atlas/` and `worker/` together does this.
- **`open_licence`: built, waiting for Rob** (branch `open-licence-fix`). 6,727 datasets to `true`, none the other way, none that Tobler binds. Two of the 6,729 are held back:
  ONS's UK postcode directories, because Northern Ireland's postcodes need a separate licence for commercial use (ONS's licence page, read again
  today). `is_open_licence` in quality.py is left alone: the crawl scores with it, and scores break ties in the usual order.
- **Publisher issues:** closing one as Rob makes `publishers.yml` write its unticked bodies to a declined list, and once none is open Monday's
  run opens a new batch. Retire the workflow before closing. #2 has three ticks (Geoscience Australia, ONS, Institut Cartogràfic Valencià): all
  three are trusted today without the registry.

## 23 Dec 2026, late afternoon: `open_licence` put right, and standing step 7 (Rob's calls 20 and 21)

- **`open_licence`: yes, and the two postcode directories too.** 6,729 datasets go to true. Held back in the draft, ONS's two UK postcode directories are open on
  Rob's call; their `licence_note` says that commercial use of the Northern Ireland postcodes needs a separate licence. The rule is `recognise()` in
  licences.py, by the licence class's own rules, so flag and class agree but for 33 Esri copies. A correction, so no **Retiring:** entry.
- **An older fault put right with it:** the full text of the OGL says "commercially and non-commercially", which read as non-commercial and cost two datasets their flag.
- **Step 7: yes.** `publishers.yml`, `runs/publishers.env` and the Monday slot removed and the cron Worker redeployed first; then #2-#13 closed with a comment each. Nothing
  was recorded as declined. publishers.yaml is hand overrides only. `atlas/publishers.py` keeps its matching (trust.py uses it); its `candidates` and
  `apply` commands have no caller now.
- **Proved** on the full index: `open_licence` is the only D1 column that changes; 482 calls in the same order.

**Tobler's river ask (22 Dec), scoped only.** The index holds none of the four layers it names, from the publisher that matters:
- *US, 3DHP:* only NOAA's April 2025 status maps of the programme. *Australia:* Geofabric's drainage divisions, not its streams; no Vicmap Hydro. *Netherlands:* no TOP10NL water. *UK:*
  OS Open Rivers through Esri UK (`6c50b7f1cf667d7c`), whole and OGL, not curated.
- So: probe each service (box query, name field, stored CRS, flow permanence field, page limits, speed, licence as stated), then four or five curated records in one
  seed file, hosted copies where a service is slow or capped, one curated run, a tag run (cents), a contract note. The permanence field decides
  how useful each is, and isn't checked for any of them.
- *Source coordinates* (their ask 5 of 16 Dec, P3c) is a separate step for hosted copies; a live service already gives them through `native: true`.
- `ref`, `highway` are kept today, and the Australian `minor-roads` gap closed with the 23 Dec rebuild.

## 23 Dec 2026, 16:00: correction on rivers, and Tobler's comparison of standing

- **Correction to the entry above: the index does hold national river lines for two of the four markets.** The search looked for the products' names, not the
  layers'. *Australia:* Geofabric whole, from the Bureau of Meteorology's data in the Digital Atlas of Australia's organisation: "AHGF Mapped Stream - All" `5655af5615c9c975`, "- Major, Named"
  `1c895a807e8058b2`, "AHGF Hydro Line" `86f5c971523a4f15` and the network streams. *US:* the National Map's NHD, "Flowline - Large Scale" `2346515a73c436f0` and "- Small Scale"
  `51985572b3a6cd5c` (`hydro.nationalmap.gov`); 3DHP's own service isn't in. All crawled, none curated, none read for names or flow permanence. *Netherlands:* PDOK
  has 72 datasets that might hold water lines, not looked at. Still missing: Vicmap Hydro, TOP10NL's water, and OS Open Rivers except through Esri UK.
- **Tobler compared `rank: "standing"` on 151 of its own searches and won't switch yet** (its atlas-requests.md, 23 Dec ~14:30; the project doc
  `claude/atlas-standing-compare-2026-12-23.md`). Better 12, worse 13. It asks for authority only in the nation a body covers (the Environment Agency beats SEPA near Moffat), and
  the right body's best-matching layer first (BGS's "Rare earth elements" for quarries). Both are ranking changes: new searches first.
- **The Kenyan railways in Scotland, cause found, not fixed:** `wwfke-giscoe.wwfkenya.org`'s datasets carry the country GB, so the UK keeps them. `ebf396cf81dc8e22` is failing too.

## 23 Dec 2026, evening: the best river layer in each market (queue 2 vii; Rob's four yeses), and a wrong country put right

- **Chosen by Rob, on cards, from a probe of 17 real places** (`docs/spikes/rivers-probe-2026-12-23.md`): 3DHP in the US, Geofabric across Australia with Vicmap Hydro
  in Victoria, OS Open Rivers in Great Britain, TOP10NL's lines and areas in the Netherlands. Reply for Tobler: `docs/rivers-reply-2026-12-23.md`.
- **3DHP over NHD, though NHD has the better field.** NHD's flow code splits perennial, intermittent and ephemeral, and 3DHP dropped it; but NHD's server mostly timed
  out. NHD is retired, so a hosted copy wouldn't go stale: Rob's yes to that as the next job, size and cost first.
- **OS Open Rivers is hosted because of Esri UK's terms, not speed.** They allow use only with ArcGIS software and bar passing the data on. `6c50b7f1cf667d7c` still says
  `open_licence: true` (it names the OGL): Esri UK's other copies need the same look.
- **TOP10NL over its INSPIRE version,** which has the same lines and CC0, because TOP10NL is stored in RD and INSPIRE's `persistence: perennial` is only "watercourse" renamed.
- **Vicmap by the state's WFS, not its ArcGIS copy:** GDA2020 as stored, against Web Mercator.
- **Caught before publishing:** `rename` in a file spec does nothing for GeoPackages, so the first local conversion of OS's file had no river names.
- **WWF Kenya's 116 datasets: GB to KE,** by a new file of corrections by server (`vocab/country_corrections.yaml`, `hand_fixes.countries`), at publish. KE hides its
  southern African layers from searches there, as GB did; the server is down anyway. Ten more servers
  (65 datasets) followed the same evening on Rob's yes; the list is in the probe notes.
- **Found, not fixed:** `fetch_features` with `text` on WFS and OGC API layers filters only the first `limit` features, and can say 0 with `may_be_more: false`.
- Runs: curated run 12 51389916367 (294 present, 291 passing, the three EEA failing); files 51392987616; tag runs curated 7 and files 13, under a cent.

## 24 Dec 2026, evening: NHD's stream lines hosted for six states (Rob's yes, on cards), and name search put right

- **Hosted because of one field.** NHD says perennial, intermittent or ephemeral; 3DHP has the same lines and dropped it. Release `2026-12-24`: 8,242,544 lines, 5.47 GB, about 10 cents a month (R2 storage goes
  from $0.015 to $0.0185 a GB on 15 March 2027 for accounts like ours). nhd run 2, 51643250835: nine minutes, downloads included. 20,971 lines compared with USGS's files, coordinates to the last bit: none different.
- **Rob's four answers:** all six states; FlatGeobuf only (GeoParquet can be added beside it); the polygon's code as a second field; keep what lies past the state line.
- **`wbarea_fcode` is ours, joined by USGS's key.** NHD's line down a wide river is an "Artificial Path" with no class: a third of Maine's lines, and the Hudson, Colorado and Penobscot. Without the
  join every big river reads "not stated". Dammed rivers run through lake polygons (the Columbia at Wenatchee), so the contract tells Tobler to keep named lines.
- **NAD 83 kept, not converted.** It cost nothing, and it's what the queue's P3c wants for other copies.
- **State borders:** USGS cuts by river basin, so files run past the state line, and into Canada in Maine's, mapped as densely as inside. The outline is the basins, about 1 km in. None of the six states touch.
- **Turned down:** the live NHD server (timed out most of the time on 23 Dec); `files/` GeoJSON tiles (too big); clipping to states (cuts streams); streams only (a reader can filter, and canals matter).
- **Caught before publishing:** (1) New York's file, repackaged in September 2026, is labelled NAD 83 with NAVD 88 heights; the first run stopped on it, nothing uploaded. (2) 3,565 rounding gaps of a few square metres between Maine's
  basins grew into holes in the outline when it was shrunk, one of 1,167 km2 of false "not covered"; closed when the coverage is made, and the report counts holes.
- **Correction to 23 Dec:** "a hosted copy wouldn't go stale" is nearly right. USGS reissued four states' files in 2025 and 2026 (NY, PA, RI, AR); New York's latest edits are still from 2023. The manifest carries USGS's date and ETag
  for each state, so a yearly look is enough.
- **`fetch_features` with `text` on WFS and OGC API layers** reads the whole area, 1,000 features at a time, and says how many it checked. Before, it looked at the first `limit`. Live 17:36 UTC; the Avon in Vicmap and the Waal
  in TOP10NL found with a limit of 3. A server-side filter was the alternative: WFS and OGC API servers don't share one that works everywhere.
- **The 24 Dec checks:** all passed. The nightly load also rewrites about 160,000 rows of last-checked dates after each full sweep; that is normal. The sweep's margin is down to a quarter of a point (97.25% against 97%), a little lower each day since 21 Dec.

## 24 Dec 2026, night: the sweep records only what it saw

Rob's yes at 23:05 UTC to all three cards: build the five rules, run the runner probe, add a second look from the Worker.
Findings and replay: `docs/spikes/sweep-false-failures-2026-12-24.md`, `docs/spikes/sweep-replay/`. Design:
`claude/sweep-not-checked-design-2026-12-24.md` in the claude.ai project. How it works now: OPERATIONS.md, "The sweep
records only what it saw".

- **Why.** "Failed" meant three things: the service sent an error, sent nothing, or was never asked. On 24 Dec 11,081 of
  35,808 failing endpoints had never been asked (the give-up after ten network failures), and on four of 27 nights a
  batch of healthy hosts was silent to that night's runner only (22 Dec: inspire.govconnect.de and a dozen more).
- **What changed.** Not asked records nothing. A first silence is held and asked again the next night. A host where
  nothing answers is remembered as a host and retires whole after 3 nights over 30 days. The sweep slows down on a
  host's first refusal or silence, and retries a host's whole queue if its second look answers. Nothing retires on
  silence or a refusal until the atlas Worker (`POST /reach`) has failed to get an answer too.
- **Replay on the 27 saved nights** (today's rules reproduce history.csv exactly): the floor measure on 24 Dec 98.8%
  instead of 97.25%, lowest 98.4%, no night the rate rules fail, 301 fewer retirements and none added.
- **Changed from the design shown to Rob, and why.** (1) From a host's second silent night its unasked services read
  `host-down`, not their last result: two nights of nothing is evidence about the host, and a layer on a dead server
  shouldn't read "ok" to Tobler for a month. (2) Refusals (403, 429, 503) wait for the second look too, and the second
  look counts as agreeing unless Cloudflare gets a status under 400: a 403 is as much about who asks as silence is.
  (3) Ten refusals in a row stop the asking for the night, as ten silences do.
- **Turned down.** A check of our own network before blaming hosts (a canary): no night in the history shows a blip of
  ours, so there is no case for it. Lowering the floor, or adding content, as Rob ruled out. A new status value: the
  state's statuses and every field Tobler reads keep their meaning, and what wasn't seen lives in new columns.
- **Not known yet.** Whether the 81 hosts silent since 8-12 Dec are down or refusing data-centre addresses. The runner
  probe and the Worker's second look are what will say.
- **Found by trying it for real.** The first trial of the new loop against real services asked a silent host 16 times,
  not 10: services already queued when a host turned slow went out in a burst. A unit test had passed with "at least
  28 not asked"; it now says exactly 30 and counts the knocks.


## 2027-01-02: the atlas in its own right; fields and codes kept; what the atlas hasn't got

Rob's answers (cards, 2 Jan ~09:50): a product in its own right, by invitation; start the first build; log pilot teams' searches in
full and Tobler's as concept, country and count only; the snapshot under CC BY 4.0. Design and architect review:
`claude/atlas-open-pilot-design-2027-01-02.md` in the claude.ai project.

- **Fields and codes come from what the sweep already downloads**, so they cost no requests. They live beside the state, not in it: the
  state is copied every night and read whole by four callers. Add-only files instead of one rewritten file: nothing to merge, and the
  history comes free. *Alternative:* a schema crawl, which would ask 190,000 services for something we were throwing away.
- **Codes of fields that look personal are dropped** (an "Inspector" domain is a staff list). A kind of owner or agency is kept.
- **Discovery reuses the ordinary crawler and quality bar** on a sample, instead of guessing from titles. *Alternative:* a metadata-only count, which would have
  said "100,000 missing" and not that two thirds wouldn't pass.
- **The first run's finding** (its counts were too low, see the evening note; the share holds at 8%)**:** the atlas had read about 7% of what its known organisations host on ArcGIS Online. Organisations got in through Hubs or Esri's collections,
  which list a few items each. My morning sample said 22%; it only took organisations with five or more services already in the index, which flattered it.
- **The quality bar isn't enough for these accounts.** It was written for servers and catalogues, where somebody decided to publish. Coursework passes because ArcGIS writes a description
  for every analysis output. Of 100 that passed, 41 were junk (Claude's reading, one pass): 27 of 32 from universities, 14 of 65 from official bodies. A rule for generated descriptions
  would catch 7 of those 14, leaving 7 of 58; that rule was written after reading the same hundred, so it needs a fresh hundred before it's believed.
- **The pass rates are estimates from samples:** older official services 45% of 284 looked at (39 to 51%).
- **US searches, baseline** (`held-us2`, top three): 6 of 20 in the usual order, 9 of 20 with standing. One pattern is known to be generous: King County's farmland parcels count as parcels. Left
  alone, because patterns don't change after an answer is seen.

## 2027-01-02, evening: the first US batch, and what checking it found

- **A refusal had been read as "nothing there".** ArcGIS Online refuses with HTTP 200 and an error in the body. In the first dry run 188 of 457 organisations
  came back blank. The harvester now waits, retries and stops on a refusal, and a run with over 2% unread is marked INCOMPLETE. Complete counts:
  193,759 services hosted, 15,044 in the atlas, about 171,000 never seen. The "20,000 from official bodies" estimate is withdrawn.
- **The first crawl of the batch overran and saved nothing.** The data checks were all queued at once, so the time limit didn't reach them. They now run 500 at a
  time, in six parts that are each saved. The whole crawl then took about 65 minutes.
- **One of each numbered series.** A river's flood map published once per foot of water is one find, not forty. Sets of eight or more that differ only by a number keep
  the first. *Alternative:* group by shared description, which would have thrown away dozens of EnviroAtlas layers that differ in words. *Cost:* the other
  water levels aren't searchable.
- **The id check's first answer was a false alarm.** Ten datasets share an endpoint with another and have no stored key; two blanks compared as different. Fixed, and the
  replay shows no changes.
- **Layers about private people are turned away from batches.** The quality bar asks whether a layer is described and answers, not whether anyone should be helped to find it.
  Read from field names and titles, never records. It errs towards refusing: some harmless layers go (congressional districts, which carry members' names).
  Layers already published aren't touched by the rule; that is Rob's call.
- **Junk:** about 8 in a fresh 100 (Claude's reading, one pass), inside the 10% target but not clearly: the range is roughly 4% to 15%.

## 2027-01-02, night: datasets about private people are tagged, not dropped

Rob's call (20:23): we point at other people's services and don't host this, so tag them, tell the owners, and write about it.

- **Tagged means:** out of search and the viewer, opened by id with a warning, and never fetched. `fetch_features` relays records through our Worker,
  so without the refusal "we only point to it" wasn't true.
- **No filter, no count, not in any published file.** A public "sensitive" flag would be a list of the worst layers. The repo is public too, so the list is
  hashed endpoints (`vocab/sensitive.txt`, `atlas/sensitive.py`). That avoids a ready-made list; it isn't secrecy, and the raw crawl branches still
  name these layers. *Alternative:* a private list on R2, which this chat has no key to write.
- **Field names alone mislead.** They flagged 372 datasets. Counting filled-in values (counts only, never rows) left 81: 39 with contact details, 18 about health,
  crime or voting, 24 that couldn't be checked and are tagged to be careful. One publisher's 67 "customer" layers are empty. "IS NOT NULL" counts empty text as
  filled, which had made them look full.
- **Not covered:** layers with personal records under field names the rule doesn't know, and anything that isn't ArcGIS. Parcel owners, graves, elected officials and business
  directories were left untagged.
- **Cost of a mistake:** a publish stops if the list is missing or empty, rather than quietly putting them back in search.
