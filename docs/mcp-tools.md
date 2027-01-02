# What Tobler relies on (the MCP contract)

Tobler (github.com/pushpingeo/tobler) uses the atlas through the MCP server at
`https://atlas-mcp.robdunfey.workers.dev/mcp`, reached from Tobler's own Worker by a service binding.
The Tobler and atlas chats work separately, so this page is the agreement between them: the atlas chat
keeps everything listed here working, and changes or removes any of it only as the rule below allows.

**How this contract changes (from 15 Dec 2026).** Two Tobler versions read the atlas at once: the release on
asktobler.com (v1, v2…, cut by hand) and main on beta.asktobler.com. The release can't change until the next one, so:
- **Adding is always fine:** a new tool, optional input, output field, concept id or dataset id.
- **Anything else waits a release.** Retiring or renaming a tool, input, output field or concept id, changing what a
  field or behaviour means, or retiring a dataset id Tobler binds needs a dated entry under "Requests and changes"
  starting **Retiring:**, saying what goes and what replaces it. It happens only after Tobler has tagged a release
  (`v*` in pushpingeo/tobler) dated after that entry.
- **A retired dataset id keeps answering `get_dataset`** with its last record until then.
- **Ids Tobler binds** are every `atlas_id` under `catalogue/` on Tobler's main and its newest release tag. The atlas
  keeps them as curated records with pinned ids, so a recrawl, regroup, quality rule or the liveness sweep can't change
  or drop one. Every publish reads that list (`atlas/tobler_bound.py`) and keeps each id: one that failed the quality
  bar is brought back from its wave, and retired endpoints stay on it marked `"status": "failing"`. The run's summary
  lists what it held. An id that is in no wave can't be held and is reported as an error.
- **The OSM copy** follows the same rule. If main needs a new spec before the release can take it, it's built beside
  the current one (its own manifest), not over it. *(To agree with the Tobler chat.)*

**15 Dec 2026, evening: no contract change.** The Worker now reads dataset details from R2 first, with GitHub Pages as
the fallback (decisions.md, 15 Dec evening). `get_dataset` and `fetch_features` answer exactly as before. Hosted file
URLs (`.../data/f/...` on Pages) are unchanged; moving them will come with its own note here.

**2 Jan 2027: datasets about private people are tagged `sensitive`** (Rob's yes, 20:25). A few dozen published datasets look like
records about private people. None is an id Tobler binds. For those only: `find_datasets` leaves them out; `get_dataset` and
`lookup_layer` add `sensitive: true` (`get_dataset` also `sensitive_note`); `fetch_features` refuses, because it would pass the
records through our Worker. There is no filter for the tag and searches don't say how many were left out, on purpose. Every other
dataset answers as before, without the field. If a Tobler run kept one of these ids, its re-read says "Not fetched": treat as "not checked".

**21 Dec 2026: who calls what, after Tobler's v3** (Tobler's note of 21 Dec, entry under "Requests and changes").
asktobler.com serves v3; v1 and v2 pages are no longer served. Tobler's pages call only `find_datasets` and
`get_dataset`. Its scripts call `lookup_layer` and `fetch_features` directly. Nothing of Tobler's calls `vocabulary`.
Each tool below says who calls it. A tool with no page caller is still under the rule above: no retiring without a
**Retiring:** entry first.

## Tools and fields Tobler uses

**`find_datasets`** (called by Tobler's pages, through its Worker)
- Inputs: `lon`, `lat`, `radius_km` or `bbox` [w, s, e, n]; `concept` (vocabulary id); `capability: "query"`;
  `geometry` (`point` | `line` | `polygon`; datasets with unknown geometry are kept); `limit` (Tobler asks for 100).
- Behaviour: national publishers' datasets are left out when their country doesn't touch the area
  (`include_other_countries` widens it). Tobler depends on this to keep foreign layers out.
- Outputs read per result: `id`, `title`, `publisher`, `publisher_type`, `coverage`, `licence`,
  `extent_may_be_overstated`, `geometry` (list), `country`. Top level: `matches`, `results`.

**`fetch_features`** (from 21 Dec: no v3 page calls it; Tobler's shadow scripts do, comparing the two read routes.
v3's API on asktobler.com would still pass a call on until Tobler's next release; the preview's Worker already refuses it)
- Inputs: `id`; `lon`, `lat`, `radius_km` or `bbox`; `limit` (50–100); `text` (name-like fields, server-side on
  ArcGIS; on WFS and OGC API every feature in the area is read and checked, with `text_searched`, `text_total` and `text_note`, 24 Dec).
- Outputs read: `returned`, `features` (GeoJSON in WGS84 with properties).
- Also on ArcGIS answers: `may_be_more`, `pages_read`, `pages_note` (paging stopped early: a page didn't come back, or
  the answer got too big; or the publisher's pages overlapped, with `pages_repeated`; 16 Dec), and on an empty answer `layer_count` or `layer_count_error` (the whole layer's count;
  16 Dec, late). Details under "Requests and changes".
- WFS requests must keep giving the bbox in CRS84 (fixed 17 Nov; without it, layers in a national grid came back empty).
- `native: true` (12 Dec): geometry in the layer's stored CRS, untransformed and unsimplified, with `native`,
  `native_crs`, `axis_order`, `crs_basis` (and `esri_wkid`/`esri_latest_wkid` on ArcGIS, `conversion` on hosted
  copies). `native: false` plus `native_reason` where it can't. Details under "Requests and changes", 12 Dec afternoon.
  With it, optionally: `accept_crs` (the EPSG codes you can read; others come back WGS 84 with the reason) and
  `native_tolerance` (simplify on an ArcGIS server, in the stored CRS's units). ArcGIS answers also carry
  `source_spatial_reference` and `layer_spatial_reference`. Details under 12 Dec evening.

**`get_dataset`** (Tobler's data pack, 29 Nov; called by Tobler's pages, through its Worker)
- Inputs: `id`.
- Outputs read: `catalogue_page`; per endpoint `protocol`, `url`, `layer`, `details.type_name` (WFS) and
  `details.native_crs`.
- `details.native_crs` is the CRS the layer is stored in, as `"EPSG:<code>"`, on ArcGIS feature, map and image services
  and WFS only. Left out where it isn't known to be an EPSG code (Esri's own codes, WKT only) and on WMS, WMTS, WCS,
  vector tiles, files and landing pages: a WMS lists every CRS it will serve, not the one it stores. Web Mercator's
  Esri ids (102100, 102113) are given as `EPSG:3857`.

**`lookup_layer`** (called by Tobler's scripts, to refresh its kept records; not by its pages)
- Inputs: `url`, `layer?`, `title?`. Outputs and meanings: the 15 Dec night entry under "Requests and changes".

**`vocabulary`**: no longer called by anything of Tobler's (21 Dec; it was diagnostics only). The concept ids below
still matter: Tobler sends them to `find_datasets`.

Concept ids Tobler maps to (in `js/atlasfeatures.js`): power-plant, mineral-extraction, oil-gas, port-airport,
settlement, school, health-facility, greenspace, tourism-recreation, road, rail, river, pipeline, power-line,
protected-area, heritage-site, admin-boundary, maritime-boundary, offshore-wind-site, renewable-potential.
Renaming or removing one of these breaks a Tobler search.

## Hosted OpenStreetMap copy (files Tobler reads directly)

Not an MCP tool: Tobler's page reads these files itself (`js/osmsnapshot.js` in pushpingeo/tobler), with HTTP range
requests. The atlas builds and publishes them (`osm/`, `.github/workflows/osm.yml`); Tobler owns the kinds and tags
(`catalogue/osm-snapshot.json` in its repo). The same rule applies as for the tools: no change to anything below
without a note under "Requests and changes" first. New, optional fields can be added.

**Where.** Public R2 bucket `atlas-data`, folder `osm/`, served at `https://data.asktobler.com/osm/` (CORS allows
GET and HEAD with a `Range` header from asktobler.com, www.asktobler.com, pushpingeo.github.io and localhost:8000).
Tobler stores only that folder URL; every path in a manifest is relative to the manifest, so the domain can move.

**Layout.**

| Path | What | Caching |
|---|---|---|
| `osm/<market>.json` | The manifest for a market: `uk`, `nl`, `au`, `us` | 5 minutes |
| `osm/<market>/<release>.json` | That release's manifest, never overwritten: the market manifest as published, with each file's hashes (16 Dec) | immutable |
| `osm/<release>/<extract id>/<group>.fgb` | FlatGeobuf with a packed Hilbert R-tree; one per extract and group | immutable |
| `osm/<release>/<extract id>/<group>.parquet` | GeoParquet 1.1 (bbox covering column, zstd), same features | immutable |

- `<release>` is the build day, `YYYY-MM-DD` (UTC). `<extract id>` is Geofabrik's id and may contain a slash
  (`us/texas`). Groups: `transport`, `utilities`, `water`, `landuse`, `community`, `buildings`, and `minor-roads`
  from spec version 2 (2 Dec). A release built from spec version 1 has no `minor-roads` file and no key for it in
  `regions[].files`: read that as "not in this copy", not as "none". `spec_version` in the manifest says which.
- The manifest is uploaded **last**, after every file of the release, so a reader never sees half a release. A
  release folder is never written into once it exists (the build refuses), and an older release is kept for as
  long as a manifest may still point into it (see `carried`). The bucket's lifecycle rule deletes release folders
  (`osm/20…`) 200 days after upload; manifests are outside the rule (28 Nov; it was 30 days while the copy was weekly).
- **Release manifests** (16 Dec, Tobler's ask): `osm/<market>/<release>.json` is uploaded before `osm/<market>.json`
  moves to that release, and never overwritten (the build fails rather than replace one). It outlives its files: the
  lifecycle rule doesn't touch it, so an old one says what a release held after its folder has gone.
- Features in both formats: `osm_type` (`node` | `way` | `relation`), `osm_id`, `tags` (JSON text holding only the spec's
  `keep_tags`), geometry in WGS84 (points, lines, polygons and multipolygons mixed; FlatGeobuf geometry type Unknown).
  Closed ways and multipolygon relations of area kinds are whole polygons; line kinds stay lines.

**Manifest fields** (`version` 1). Tobler reads the ones in bold.

| Field | Meaning |
|---|---|
| `about` | One line of text: what this is, licence and credit |
| **`version`** | Manifest format version (1). Raised only with a contract note |
| `spec_version` | `version` of the kinds spec the release was built from |
| `market` | `uk`, `nl`, `au` or `us` |
| **`kind_groups`** | `{kind name: group}` for every kind in the release (e.g. `"railway": "transport"`) |
| **`release`** | The release folder, `YYYY-MM-DD` |
| `built_at` | When the manifest was made (ISO 8601, UTC) |
| **`base`** | Prefix for file paths, relative to the manifest URL; empty means beside the manifest. In a release manifest (`osm/<market>/<release>.json`, a folder deeper) it is `"../"` from the next build on; the four back-filled on 16 Dec (uk `2026-12-09`, nl `2026-12-12`, au `2026-12-05`, us `2026-12-15`) keep `""` and their paths are relative to `osm/`. They are never rewritten |
| `data_as_of` | `{oldest, newest}`: OpenStreetMap replication times of the extracts (ISO 8601, UTC) |
| **`outline`** | GeoJSON Polygon or MultiPolygon the copy covers: the union of the built extracts, simplified and drawn about 1 km inside, so it never claims ground it doesn't hold. A search box must be inside it to use the copy |
| **`regions[]`** | One per built extract: `id`, `name`, **`data_as_of`**, **`bbox`** [w, s, e, n], **`files`** |
| **`regions[].files.<group>`** | **`path`** (to the `.fgb`), **`features`** (0 means skip), `bytes`, and `parquet` (path to the `.parquet`, when built; added 25 Nov) |
| `regions[].files.<group>` hashes | From 16 Dec, in release manifests and in market manifests from the next build on: `sha256` (hex, of the `.fgb` bytes), `etag` (R2's ETag, quotes removed; not an MD5 for files uploaded in parts), `size` (bytes, as R2 has it); and `parquet_sha256`, `parquet_etag`, `parquet_size` for the `.parquet`. Read from the bucket after upload, so they describe what is served |
| `pinned` | Only where the hashes are: `{about, hash: "sha256"}` |
| `carried` | Extract ids this run couldn't build that kept their entry from the previous manifest (release under 100 days old; 14 before 28 Nov). Their `files` paths point into that older release folder, and their own `data_as_of` stays. Added by Tobler's workflow on 25 Nov, kept. The 200-day lifecycle counts from each folder's own upload, so a carried extract's files go 200 days after *their* release folder was uploaded, before the manifest's `release` would suggest: count a pin's life from the oldest folder its paths name |
| `missing` | Extract ids planned but neither built nor carried (they're outside `outline`) |

**Atlas records.** One per market copy, `osm-copy-<market>` in `vocab/seeds/osm.yaml` (wave `spike-osm`): publisher
"OpenStreetMap contributors", ODbL 1.0 with the credit "© OpenStreetMap contributors", endpoint `cloud` at the
manifest URL with `data_date`, `release`, `groups`, `features`, a coarse `coverage_outline` and the share-alike terms in
its details. Rewritten after every published build.

## Requests and changes

- **24 Dec 2026, night: the liveness sweep stops recording failures it hasn't seen. No field, value or id changes.**
  `health`, `failing_since`, `last_checked` and an endpoint's `"status": "failing"` mean what they did. What changes is
  how often they are wrong: a service the sweep didn't ask keeps its last result, and a first night of no answer is
  asked again before it counts. From the first sweep with it (25 Dec) fewer datasets read `failing` that were fine; on
  24 Dec about 14,000 endpoints did. `last_checked` stays the last time the service was really asked. The Worker has a
  new route, `POST /reach`, for the sweep's own use (can Cloudflare reach a host the runner can't): not an MCP tool,
  not for Tobler, and it fetches only addresses already in the atlas. Nothing for Tobler to do. Why and how:
  `docs/decisions.md`, 24 Dec night.

- **22 Dec 2026, evening: 43 curated catalogue pages move to item-id addresses. No field, id or data service changes.**
  `catalogue_page` (and the `landing` endpoint, where a record has one) for 43 curated records on ArcGIS Hub sites goes
  from `/datasets/<owner>::<slug>` to `/datasets/<item id>` on the same site. The page is the same; the old address
  breaks when an item changes owner, as Ramsar's (AU) did on 16 Dec. `lookup_layer` on an old landing address will
  answer that it has moved or gone; nothing of Tobler's looks up landing pages that we know of. Live after curated run 10.

Newest first. Tobler's chat adds requests here; the atlas chat marks them done or declined.

- (24 Dec 2026, evening: **a hosted copy of USGS's NHD stream lines, for perennial, intermittent and ephemeral.** Files live since 24 Dec 2026, 18:33 UTC (release `2026-12-24`); atlas record `b247595879fcf1cc`, live since 19:02 UTC and checked on the
  deployed server. Rob's yes, 24 Dec. Additive:
  new files and one new record; no tool, id or field changes. When to read it and when 3DHP: `docs/rivers-reply-2026-12-23.md`.) Six states: Texas, California, New York,
  Washington, Colorado, Maine. Read by range request, as the OpenStreetMap copy is; `fetch_features` can't read it.
  - **Files,** at `https://data.asktobler.com/`: `nhd/us.json` (the manifest, cached 5 minutes), `nhd/us/<release>.json` (that release's own, never overwritten, `base: "../"`) and
    `nhd/<release>/us/<state>/flowlines.fgb` (FlatGeobuf, packed Hilbert R-tree, one per state). Release folders are add-only and outside the 200-day rule, which covers `osm/20*` only.
  - **Manifest:** `version`, `market`, `release`, `built_at`, `base`, `outline`, `regions[]` (`id`, `name`, `data_as_of`, `bbox`, `files`) and the per-file `path`, `features`, `bytes`,
    `sha256`, `etag`, `size` mean what they do in the OpenStreetMap copy. New: `crs`, `fields`, `flow_permanence`, and `source` on each region (address, bytes, ETag and date of USGS's zip).
  - **Fields on a line:** `permanent_identifier` (NHD's own stable id), `gnis_name` (null where unnamed), `fcode`, `wbarea_fcode` (null where none).
  - **Reading the class:** `fcode` 46006 perennial, 46003 intermittent, 46007 ephemeral; 46000 is a stream with no class given, so "not stated". A line down a wide river or through a lake is an
    "Artificial Path", 55800, with no class of its own: `wbarea_fcode` is the code of the polygon it runs through, joined by USGS's own key, and takes the same 460xx values on a river.
  - **A dammed river runs through a lake polygon, so don't drop those lines.** The Columbia at Wenatchee is 55800 with `wbarea_fcode` 39004, a perennial lake. Where the polygon is a lake, reservoir or marsh, some codes
    say so for the water there: perennial 39004, 39009 to 39012, 43615, 43621, 46602; intermittent 39001, 39005, 39006, 43614, 46601. A named line is the river; an unnamed one is usually a pond's connector. The
    manifest's `flow_permanence` lists only the 460xx codes. Codes from USGS's own table, `NHDFCode`.
  - **The browser library returns a line whose box is just outside yours** (one or two in 200 in our tests). Clip to the box before counting.
  - **Every line is kept,** pipelines (428xx), canals (336xx), connectors (33400) and coastline (56600) too: filter by `fcode`.
  - **Coordinates are the publisher's own, NAD 83 (EPSG:4269), longitude then latitude, not WGS 84.** Nothing was transformed or rounded. A box in WGS 84 should be widened by a few metres.
  - **Edges:** USGS cuts a state's file by river basin (HUC8), so it runs past the state line, and `outline` says how far (drawn about 1 km inside). Inside it, nothing found means NHD maps none; outside, not
    checked. A line can be in two states' files: count by `permanent_identifier`.

- (24 Dec 2026: **`fetch_features` with `text` searches the whole area on WFS and OGC API layers.** Live since 24 Dec 2026, 17:36 UTC; checked on the deployed server. The fault noted on 23 Dec.) Until now the
  atlas fetched `limit` features and looked for the name among those, so a small limit could answer 0 with `may_be_more: false` when the name was there.
  - Now it reads the area's features 1,000 at a time and keeps the matches, until it has `limit` of them or has read everything in the box. It stops early at
    25 pages, 24 MB or about 25 seconds.
  - **New fields, on these answers only:** `text_searched` (how many features were read and checked) and `text_total` (how many the publisher says are in the
    box, where it says). `text_note` says why when it stopped before the end.
  - `may_be_more` keeps its meaning and becomes true where it was wrongly false: 0 with `may_be_more: false` now means every feature in the box was checked.
  - ArcGIS layers and hosted copies are unchanged (they filter first). Searches without `text` are unchanged. A `text` search on a busy box can take longer: a
    3,170-line TOP10NL box took 2 seconds over four pages.
  - `text` still matches any part of a name, in any text field: "Waal" with `limit: 3` near Nijmegen gives three pieces of the Maas-Waalkanaal. Ask for more, or
    compare the name yourself.

- (23 Dec 2026, evening: **65 more datasets get the right country.** Live since 23 Dec 2026, evening; checked in New Jersey and Narok. Rob's yes. The same fault as WWF Kenya's below, on ten
  other servers: Middlesex County, New Jersey (32, CA to US), Kenyan layers under "Kent Wildlife Trust" (13, GB to KE), Pennsylvanian ones under "Brentwood
  Borough Council" (7, GB to US), BRGM's test server (5, CZ to FR) and six with one or two each. They leave searches in the wrong country and appear in the right
  one. A correction: no id, field or meaning changes, and none is a record Tobler binds.)

- (23 Dec 2026: **river layers for each market: six curated records.** Tobler's request of 22 Dec, item 1. Live since 23 Dec 2026, 18:05 UTC; checked
  on the deployed server. Additive. What to read for what: `docs/rivers-reply-2026-12-23.md`.)
  - US `e4bd569397e86d42` (3DHP), Australia `5655af5615c9c975` (Geofabric; same id as the crawled record), Victoria `fd569732fa9677d2` (Vicmap Hydro, its
    WFS), Great Britain `20465e496dc989cf` (OS Open Rivers, hosted), the Netherlands `38dea5705dcf63aa` (TOP10NL lines) and `e2b9d01498d8099f` (areas).
  - **New optional details on an endpoint,** all left out where they don't apply: `flow_permanence_field` and `flow_permanence_values` (the publisher's value to
    `perennial`, `non-perennial` or `not stated`) where a layer says whether a stream runs all year; `flow_permanence: "not stated by the publisher"` where it
    doesn't, which means not known, never "perennial"; `dry_values` (values of `class_field` that mean a ditch mapped as dry); `name_field_alternative`.
  - `6c50b7f1cf667d7c` (OS Open Rivers through Esri UK) stays findable. **Don't bind it:** Esri UK's Open Data Terms allow use only with ArcGIS software.
  - **Known fault, fixed 24 Dec (entry above):** `text` on a WFS or OGC API layer is applied after fetching only `limit` features, so it can answer 0 with
    `may_be_more: false` when the name is there. Use a small area and `limit: 100`, or read the service directly.

- (23 Dec 2026, ~16:08: **a wrong country put right: 116 datasets go from `country: "GB"` to `"KE"`.** Live since 23 Dec 2026, 16:29 UTC. Tobler's third
  point of 23 Dec, ~14:30.) Everything on `wwfke-giscoe.wwfkenya.org`, WWF Kenya's server, was filed under Great Britain, so
  `find_datasets` kept its African and world layers at UK sites ("Railways" `ebf396cf81dc8e22` first near two Scottish ones). They leave
  UK answers and are kept where the area touches Kenya. A correction: no id, field or meaning changes, the ranking doesn't move, and none is a
  record Tobler binds. The server itself has stopped answering, so all 116 read `failing`.

- (23 Dec 2026: **`open_licence` put right: 6,729 datasets go from `false` to `true`.** Live since 23 Dec 2026. A correction, not a change of
  meaning: `open_licence` still says "the publisher names an open licence", and these do, in forms the old rule couldn't read.)
  - **Which:** opendata.swiss's terms codes (3,014), ONS's licence page (1,430), Germany's GeoNutzV (about 1,100), Canada's, Ontario's and
    some Canadian cities' Open Government Licences (739), the UK's OGL given by its address (about 260), CC BY-SA by its short name (94).
  - **None is a record Tobler binds.** Nothing goes from `true` to `false`. `licence`, scores and the order of results don't move.
  - **`open_licence` and `standing.licence_class` now agree,** but for 33 Esri copies that name an open licence for the source under Esri's own terms
    (`open_licence: true`, `licence_class: "esri-mla"`). Read the class there.
  - **Two carry a limit in `licence_note`:** ONS's UK postcode directories (`f0441b75727a0c63`, `c90fd63eac6c52c3`) are marked open (Rob, 23 Dec), but commercial
    use of the Northern Ireland postcodes in them needs a separate licence. Read `licence_note` (`get_dataset`) before using them commercially.

- (23 Dec 2026, afternoon: **filters on trust and licence, and the standing fields on `get_dataset` and `lookup_layer`.** The rest
  of standing step 6. Additive and opt-in. Live since 23 Dec 2026, 13:49 UTC; checked on the deployed server.)
  - **Nothing changes for a call that doesn't ask.** No default, order, count or existing field moves.
  - **`trusted_only: true`** (new optional input, `find_datasets`) keeps only datasets whose `trust` is one of:
    - `curated`: a hand-picked record, on the body's own service or hosted by the atlas;
    - `registry`: on a server listed by hand in `vocab/publishers.yaml` and marked trusted there;
    - `auto`: a government, public or international body, on a server (or ArcGIS Online organisation) where at least 95% of
      the datasets whose publisher type is known come from such bodies, and none is an Esri copy;
    - `listed`: missed by the rule above, but on the own server or ArcGIS Online organisation of a body in
      `vocab/national_bodies.yaml` (1,213 datasets). **A new value of `trust`:** these read `none` until now, among them Natural
      England's uncurated layers, the Met Office's and CSIRO's. `rank: "standing"` weighs `listed` exactly as `none`, so no order moves.

    It leaves out `copy` (an Esri Living Atlas copy on Esri's servers) and `none` (everything else: businesses, charities,
    universities, unknown publishers, servers with a mix). **Trusted says whose server it is, nothing more:** not that the
    data is right, current, answering or openly licensed, nor that the body is the authority for the subject
    (`authority_for` says that). Which datasets are trusted can change from night to night; what the word means can't
    without a **Retiring:** entry.
  - **`exclude_licence_class`** (new optional input, `find_datasets`): a list of classes to leave out, or one as a string:
    `open`, `open-inferred`, `esri-mla`, `restricted`, `stated`, `unknown`. A dataset with no class counts as `unknown`.
    `unknown` is over half the index (nothing said about terms), so leaving it out is a strict search. The class is the atlas's reading
    of the publisher's words, not legal advice.
  - **`filters_applied`** (new output, only when either is used): what was filtered on. Both narrow `matches` as well as `results`.
    A value that isn't recognised is an error. So is asking while the index has no standing fields: these never answer unfiltered.
  - **`standing`** (new output object) on `get_dataset`, and on each match of `lookup_layer`: `authority` (level), `authority_for`
    (the dataset's own concepts its publisher is the authority for), `trust`, `trusted` (as `trusted_only` reads it), `licence_class`,
    `health` (`ok`, `flaky`, `failing`, `empty`, `unknown`), `views` (ArcGIS Online views; `null` is not known, never zero), and, only where there is one,
    `failing_since` and `edition` (`superseded`, `draft`). `get_dataset` adds `best_in_class` (the body's name) where there is one.
    `standing` is `null` if the index has no standing fields.
  - **Two healths on a `lookup_layer` match:** the match's own `health` is that one layer's address at its last check, as before;
    `standing.health` is the whole dataset's over 30 days. They can differ.
  - **`vocabulary`** lists six concepts it was missing (`landfill`, `contaminated-land`, `groundwater-protection`, `pollution-source`,
    `air-quality-area`, `mining-legacy`), today's wording for `brownfield`, `water-quality`, `air-quality` and `waste`, and the capability
    `cloud`. The data has carried them all since November; only this list was behind. No concept id is renamed or removed.

- (23 Dec 2026: **`rank: "standing"` on `find_datasets`.** Standing steps 5 and 6. Additive, opt-in. Live since 23 Dec 2026,
  08:45 UTC; checked on the deployed server.)
  - **The default order doesn't change.** Without `rank`, or with `rank: "fit"`, the answer is what it was, field for field.
  - **`rank: "standing"`** (new optional input) orders the same matches by who publishes them as well as how they fit:
    the body that holds the job for its subject first (a council for the subjects councils hold), its own service before a copy, a layer that has stopped answering
    or an old edition well down, an open licence and ArcGIS Online views as small nudges. `matches` and which datasets
    qualify stay the same; only the order moves, and with it which ones make the `limit`.
  - **New outputs, only when `rank` is given:** `rank_applied` (`"standing"` or `"fit"`), `rank_note` when what was asked
    couldn't be done, and on each result a `standing` object: `score`, `authority`, `authority_for_it` (the publisher is the authority for the
    concept you asked about), `trust`, `health`, `licence_class`, and `edition` where the publisher marks one (`superseded`, `draft`).
  - **If the database ever lacks the standing fields, `rank: "standing"` answers in the usual order and says so:** `rank_applied: "fit"` and a `rank_note`. Check `rank_applied`, don't assume it.
  - **Ready to try, on Rob's word.** On the live server, 114 reference searches: the right source in the top 3 goes from 62 to
    84, missed from 28 to 12. National and state subjects gain most; council subjects (planning, parking, trees) stay
    level with the usual order. It knows who should answer, not which of their layers: the right body's wrong layer can
    still come first.
  - It becomes the default only after a **Retiring:** note for the old order and Tobler's next release.

- (23 Dec 2026, morning: **OSM copy, spec version 3**, Tobler's ask of 23 Dec ~07:40. Additive.) Three new kinds:
  `helipad` and `heliport` in the `transport` group, `ambulance station` in `community`; and `emergency` joins the kept
  tags. No kind, group or path changes. Markets move one build at a time: Australia first (Rob's yes, 23 Dec), rebuilt
  whole, which also gives ACT, New South Wales and Victoria the `minor-roads` file they lack; UK, NL and US at their
  February builds. Until a market's `spec_version` says 3, read a missing kind in its `kind_groups` as "not in this copy",
  not as "none". An extract Geofabrik refuses is carried from its older release, so it lacks the new kinds although the
  manifest's `spec_version` says 3: `carried` names it. `ref` and `highway` stay in the kept tags (they are today).

- (23 Dec 2026, **done: data for the CAP skill**, Tobler's requests of 1 and 12 Dec) Additive: ten new records and one new
  template use; no field, tool or existing id changes. What to read for each CAP line, the caveats that change an answer,
  and what isn't available: `docs/cap-data-reply-2026-12-22.md`.
  - **World grids, `sample.method: cog`:** mobile coverage 2024 `1d79cc52bfa7d249` (4G, 3G, 2G), travel time to ports
    `1feaefe1d255d99b` and to cities `1d831a71099feed5`. One endpoint a layer. **`use.file_url` is a whole file with no
    placeholder**: read the pixel at (lon, lat) in EPSG:4326. The endpoint's `url` is the folder's `manifest.json#<layer>`
    (sizes and SHA-256), not the grid. In `details.sample`: `nodata` (255 or 65535: "not checked", never "none"),
    `units`, `technology` or `target`, `margins_url` (coverage), `how`, `note`.
  - **Folders under `grids/` on `atlas-data` are add-only**, like `files/<id>/<date>/`: a new edition is a new folder.
  - **Hosted lists:** airports with scheduled flights `5dcd88939c43f3d7`, all airfields and heliports `faad1a77bf005bc3`,
    emergency departments for Scotland `e2ba3a91ebc8c716`, Wales `b9f086a5fa7a3683` and the Netherlands `b34e7d2854e3bfa9`.
  - **Services:** US hospitals with trauma level `1ac487ceadf18126`, Australian ambulance stations `f88e6e8e5ceca690`.
  - **A carried OSM extract can lack a newer group.** A region in a manifest that was carried from an earlier release has
    only the groups that existed then: Australia's ACT, NSW and Victoria have no `minor-roads` file today. (Tobler, 22 Dec.)

- (21 Dec, ~15:30, **Tobler's note after cutting v3; nothing asked, nothing changed here.** Passed on by Rob.) Tag
  `v3` on pushpingeo/tobler, cut 21 Dec; asktobler.com serves it. Tobler's nightly contract check runs against v3 and
  against its main.
  - **Callers:** as in the 21 Dec paragraph at the top of this page. `lookup_layer` and `fetch_features` have script
    callers only, so they stay until a **Retiring:** entry and a Tobler release after it. `vocabulary` has no Tobler
    caller; nothing here plans to retire it.
  - **Pinned files matter more than tools now.** Tobler's runs read the hosted copies and the OSM releases from
    pinned, hash-checked files on `atlas-data` (Tobler's `catalogue/pins.json`). A pinned file that is deleted or
    rewritten reads "not checked" in every run until Tobler re-pins. Tobler asks: keep published releases and
    snapshots in place, and only add. **Where the atlas stands:** hosted-copy snapshots (`files/<id>/<date>/`) are
    never overwritten and have no lifecycle rule, so they meet this. Per-release OSM manifests are never overwritten.
    **Not met as asked:** OSM release folders (`osm/20*`) are still deleted 200 days after upload by the bucket's
    lifecycle rule (16 Dec entry: "the 200-day lifecycle on release folders stays"), so an OSM pin lasts 200 days from
    its oldest folder, not for good. Going by the release dates, the first could go from about June 2027 (not
    checked against the bucket).
    Whether to drop that rule is Rob's call (HANDOVER.md, call 13): it adds storage cost.
  - **Open asks:** Tobler's `docs/atlas-requests.md` stands as it is; no new ones.

- (16 Dec, late night: **`layer_count`, a size budget for `fetch_features`, and two OSM manifest notes**; Tobler's
  asks in its atlas-requests.md of 14 Dec ~17:30 (F101), 15 Dec ~21:10 (SNES) and 16 Dec ~20:45. Noted here in the
  same commit as the Worker change, deployed after it. All additive; nothing retired.)
  - **`layer_count` / `layer_count_error`** (new outputs, ArcGIS only). When `fetch_features` on an ArcGIS feature or
    map layer gets no features back for the area and no error, the Worker asks the layer once more,
    `<layer>/query?where=1=1&returnCountOnly=true&f=json`: no geometry filter, and without Tobler's `where` or `text`
    (the question is whether the layer holds anything, not whether the filter matched). The answer then carries
    `layer_count` (an integer, 0 included) or, if that request fails, `layer_count_error` (one of "the count request
    answered HTTP <n>", "the count request failed: <the server's message>", "the count request didn't answer JSON",
    "the count request timed out after 15 s"). Uncached, 15 s at most, never turns the answer into an error. Not on
    WFS, OGC API, hosted copies or GetFeatureInfo answers, and not when features came back and only the atlas's own
    after-the-fetch `text` filter left none. Absent means "not asked", as on older answers.
  - **Size budget** (SNES `b22a06982f5260d2`). The 503s were the Worker, not DCCEEW: the layer sends 7 species a page,
    about 8 MB a page with geometry (continent-wide ranges at the detail a small box gets), and reading the next pages
    in parallel took the Worker past its 128 MB memory, which Cloudflare answers with a bare 503. Now further ArcGIS
    pages are read only while the publisher's bytes stay under 8 MB; when that stops paging, `may_be_more` is true and
    `pages_note` says so, e.g. "stopped after 1 page (8.1 MB from the publisher, with geometry): reading more would
    overrun the atlas's memory, so there may be more; include_geometry: false reads the rest far smaller". A single
    answer over 9 MB isn't parsed: that endpoint fails with "the publisher's answer was <n> MB, more than the atlas can
    pass on (with geometry): ask with include_geometry: false, or for a smaller area". **For SNES, ask with
    `include_geometry: false`:** the same page is 3 KB, and species names per box (`VERNACULAR_NAME`,
    `SCIENTIFIC_NAME`, `PRESENCE_CATEGORY`) read whole to `limit`. No rule for this one record: the budget applies to
    every ArcGIS layer. `may_be_more` keeps its meaning; `pages_note` has a second reason. A failed page still wins
    (its wording is unchanged).
  - **Overlapping pages: `pages_repeated`** (new output). Checking SNES live showed DCCEEW's server pages badly: in the
    Latrobe box, offset 7 repeats three of the first page's seven species and offset 14 repeats two more, so the atlas
    was passing on duplicates. Further pages now leave out any feature already in the answer (same object id: the
    GeoJSON `id`, or an `OBJECTID` / `FID` / `OID` attribute; features with none are all kept). When any are left out,
    `pages_repeated` says how many, `may_be_more` is true (a server whose pages overlap may skip some too) and
    `pages_note` says "the publisher's pages overlapped (<n> repeated features left out), so its paging may skip some
    too: there may be more". A failed page's or the size budget's note takes its place if either also happened.
    For a species list in a box from SNES, treat the answer as possibly short.
  - **OSM release manifests' `base`** (16 Dec ~20:45, item 1): from the next build, `osm/<market>/<release>.json`
    carries `base: "../"`, so its paths resolve against the manifest as this page says. The four back-filled on 16 Dec
    keep `base: ""` (paths relative to `osm/`) and are never rewritten. Market manifests keep `base: ""`.
  - **Carried extracts and the 200-day delete** (item 2): noted beside `carried` above.
  - **14 Dec ~23:30, keep the contract for the live release: done 15 Dec** (the rule at the top of this page). The
    load of Tobler's nightly check was answered in the 15 Dec entry: no need to spread it out.

- (16 Dec, ~17:45, Tobler's ask in its atlas-requests.md: **versions Tobler can pin**, items 1-4; **done 16 Dec
  evening**; item 5, source coordinates, is its own later step.) **Hosted copies:** every copy in `files/` is also
  published to R2 as `https://data.asktobler.com/files/<id>/<YYYY-MM-DD>/index.json` plus its tiles
  (`<key>.json.gz`, `application/gzip`, no content-encoding, so the SHA-256 is of the bytes served), cached as
  immutable and never overwritten. The date is the copy's `atlas_source.converted`. The first snapshots are today's
  tiles byte for byte (no reconversion); from the next conversion, `files.yml` publishes a new dated folder each time.
  Kept for good for now (about 67 MB for all 50 copies; no lifecycle rule), so a pin is never cut short by the atlas.
  The snapshot's `index.json` is the copy's index with, added: `tiles[].sha256` and `tiles[].bytes`;
  `atlas_source.conversion` (as files.py records it: `{from, operation, accuracy_m, best_available}`, or a "none
  (...)" line, or `null` where it couldn't be worked out) and `atlas_source.conversion_basis` (recorded at conversion,
  or worked out later from the spec or from the CRS in the publisher's current file, with the dates); and `snapshot`
  (`date`, `of`, `made`, `about`). `data/f/<id>/` on Pages is unchanged and stays "the newest" until robustness phase 4
  retires it (with its own note here). The Worker's `fetch_features` still reads Pages. **OSM:** each release now has its own manifest,
  `osm/<market>/<release>.json`, never overwritten, with `sha256`, `etag` and `size` for every `.fgb` and `.parquet`
  (fields in the table above). Back-filled for the four live releases by `osm-pin.yml`; new builds write theirs
  (`osm.yml`) before the market manifest moves, and the market manifest then carries the same hashes. Additive: no
  field changes meaning, the market manifests' shape is unchanged until their next build. The 200-day lifecycle on
  release folders stays. **The voice:** `voice/kokoro-82m-v1.0/` stayed until Rob said the preview and the release
  read Tobler's copy. **Retired 16 Dec, 20:30** (Rob's go 20:28; Tobler's v2, cut 19:30, reads `tobler-assets`):
  deleted from `atlas-data` by `voice-retire.yml`. Only github.io with `?stay=1` and Tobler's Node voice scripts still
  named the old address.

- (16 Dec, ~09:30, Tobler's ask in its atlas-requests.md: **a page that fails no longer clears "may be more"**; done
  16 Dec evening.) `fetch_features` on ArcGIS, when a layer's pages are read in parallel: a further page that errors,
  times out or has no `features` now ends paging with `may_be_more: true`, and the answer carries
  `pages_note: "a page of the answer didn't come back, so there may be more"` (the wording Tobler's own reader uses).
  Pages after the missing one aren't added, so the features stay in the server's order. Before, that case cleared
  `exceededTransferLimit` and `may_be_more` could read false with a page missing. A page that comes back saying
  nothing more still clears it, as before. Additive: `pages_note` is new; `may_be_more` now says what it always meant.
  Tested on the Worker's own code (`tests/test_paging.py`); not reproduced live (needs a publisher to fail mid-answer).

- (15 Dec, night; **deployed 16 Dec 2026, 07:00 UTC: `lookup_layer`, `dataset_key` and `first_seen`**, robustness plan
  phase 1; Rob's yes 15 Dec 21:33. Answers Tobler's 26 Nov ask to look a service address up, and the 28 Nov SAC move.)
  Additive; nothing existing changes. Live and checked (mcp-check 16 Dec: one line per status). As built, beyond the
  list below, all additive: each answer also carries `url` and `layer` (as asked) and `service` (the service as the
  atlas records it), and `note` where there is something to say; `moved.to` is `{url, layer}`; `gone` holds the last
  `dataset_id` and `dataset_key` inside it; `moved.since` is null when the move was found from your `title`; matches
  carry `first_seen_basis` too. A layer given but not on record for a known service answers `service_only` (with a
  note), as below. http and https, case in ArcGIS paths, `/query` and query strings don't matter.
  - **`lookup_layer`** `{url, layer?, title?}`. `url` is a service or layer address (ArcGIS with or without the layer
    number, `/query` or `?f=json`; OGC with or without `typeName`/`layers`/`#name`). `layer` (ArcGIS number or OGC
    name) overrides one in the URL; `title` is the layer title you stored, used only to find a layer that moved within
    the same service. Returns `status`, one of:
    - `current`: in the index. `matches[]`.
    - `moved`: this layer left but its dataset lives on. `moved` (`to`: service URL and layer, `basis`, `since`) and
      `matches[]` for where it is now.
    - `gone`: the layer left and its dataset with it. `gone` (`since`, `reason`, `last_ok`) and the last `dataset_id`
      and `dataset_key`.
    - `service_only`: no layer given or found, the service is known. `matches[]` for its datasets (up to 50, `total`).
    - `not_in_atlas`: never published by the atlas. It means "not indexed", not "doesn't exist".
  - Each `matches[]` entry: `dataset_id`, `dataset_key`, `title`, `layer`, `layer_title`, `protocol`, `publisher`,
    `licence`, `open_licence`, `curated`, `first_seen`, `health` (`ok` or `failing since <date>`), `last_checked`.
  - **"Moved" is only said on evidence the atlas holds:** the same dataset now on another layer, a hand repoint, or the
    nightly sweep finding exactly one layer with the same title in the same service when the recorded one went. No
    live look at the service during a lookup, and no guessing a move to another host from a similar title: that shows
    as `gone` until a recrawl or repoint links them.
  - **`dataset_key`** on `find_datasets`, `get_dataset` and `lookup_layer` results. Equal to `id` at first; kept when
    the dataset's best endpoint, grouping or score changes, where `id` today can change. Worth storing beside `id`,
    with the service URL, layer and title. Phase 3 will derive `id` from it, with a **Retiring:** note here first.
  - **`first_seen`** (`YYYY-MM-DD`) and `first_seen_basis` (`crawl` | `publish`) on the same results: the earliest
    crawl of any of the dataset's endpoints, or the earliest publish seen (the liveness backups go back to 28 Nov). For
    dates before 16 Dec it means "on or before".
  - Tobler can use these now; no Tobler release is needed.
  - Known: England's SAC on layer 0 answers `gone` ("layer no longer listed", 13 Dec): that was a crawled copy, retired
    before the sweep recorded moves. The curated SAC on layer 1 (`a9cad137cd6e2466`) is `current`. A layer that goes
    from now on, with one same-title layer left in its service, shows as `moved`.

- (15 Dec, ~06:30, **keep the contract for the live release, and the missing UKCS blocks record**: Tobler's
  `docs/atlas-requests.md`, 14 Dec ~23:30, and its watch's issue #1. Done; Rob's yes 15 Dec 05:49.) The rule is at the
  top of this page. No tool, field or meaning changes; nothing is retired.
  - **UKCS blocks `b7511d28c5973e49`** wasn't re-id'd or merged. Its 35-character description failed the quality bar in
    the GB crawl (16 Nov); Tobler bound it that morning, while the MCP still served failing records, and it dropped out
    when the index went passing-only that afternoon. Same id, back now.
  - **Tobler's four crawled ids are now curated** with the ids they had (`vocab/seeds/tobler-sources.yaml`, pinned in
    `vocab/record_ids.yaml`): UKCS blocks `b7511d28c5973e49`, NSTA surface points `ccf3d4481f921797`, NSTA hydrocarbon
    fields `ec6cbc6727d51fb9`, EA water abstraction licences `02f871844d7c6748`. All 207 ids Tobler binds are now curated
    (193) or hosted copies (14). Record values may change a little at the curated run (descriptions written by hand,
    the surface points' extent measured from its features, the EA's publisher type `public-body`); ids and fields don't.
  - **Held at publish**, as above, from the next pages and MCP deploy.
  - **Load:** Tobler's nightly check (~400 `get_dataset` calls) reads one database row and one cached detail file per
    call and never calls a publisher. No need to spread it out.

- (13 Dec, 20:50, **empty detail files on Pages; `get_dataset` / `fetch_features` errors now name the file**:
  Tobler's `docs/atlas-requests.md`, 13 Dec. Done.) Pages run 49142623814 (17:57) served 1,478 of the 4,096
  `dz/<xxx>.json.gz` files as 200 with 0 bytes; the uploaded artifact had none empty, so GitHub's file sync wrote them.
  Redeployed 20:33; all 4,096 checked non-empty, plain and gzipped. No field changes. **Error wording changes:**
  - Before: a bare `Unexpected end of JSON input` (or another `JSON.parse` message).
  - Now, when a detail file is empty or won't parse, it is re-read once past every cache and then the old `d/` layout is
    tried (gone since 17 Nov, so it 404s); if all fail the error is
    `atlas data file dz/<xxx>.json.gz came back empty (HTTP 200, 0 bytes), and again when re-read uncached`, or
    `... won't parse (<n> bytes: <reason>) ...`, or `...; re-read: HTTP <status>`. Hosted-file tiles in
    `fetch_features` use the same reader, so an unreadable tile says `atlas data file f/<path>.json.gz ...`.
    All start `atlas data file `, which Tobler can match to blame the atlas.
  - `pages` now fails if the build has any empty data file, and a `live-check` job reads every live `dz` file (and 300
    of `f/` and `t/`) plain and gzipped after each deploy, failing the run (and the email) if any is empty.
- (12 Dec, evening, **`fetch_features` native: `accept_crs`, `native_tolerance`, both ArcGIS spatial references**:
  Tobler's phase B design, change 9. Noted here first, then made the same day.) Additive: with none of them, native mode
  answers exactly as in the afternoon entry below.
  - **`accept_crs`** (input, native mode only): a list of the CRSs Tobler can read, as EPSG codes (`27700`, `"27700"`
    or `"EPSG:27700"`). An endpoint whose stored CRS isn't on the list, or has no EPSG code (`native_crs: null`), isn't
    read natively; if no endpoint can be, the answer is the usual WGS 84 fallback: `native: false` and a
    `native_reason` that names the stored CRS (e.g. "stored in EPSG:3857, not in accept_crs"). One call, native or
    WGS 84, with the reason. **Hosted copies** (`geojson`) ignore it: they hold only WGS 84, so they always answer
    `native: true`, `EPSG:4326`, with their `conversion`.
  - **`native_tolerance`** (input, native mode only): simplify on the publisher's server, with this tolerance in the
    stored CRS's own units (metres for BNG, RD and MGA; degrees for GDA94/GDA2020 geographic; feet where the CRS is in
    feet). ArcGIS only, as `maxAllowableOffset`, which ArcGIS reads in the units of `outSR`. The answer then has
    `simplified: { tolerance, units: "stored CRS", by: "publisher's server (ArcGIS maxAllowableOffset)" }` in place of
    `simplified: false`. WFS and OGC API Features can't simplify on the server: they answer unsimplified, with
    `simplified: false` and `simplify_note`. The atlas doesn't simplify geometry itself. Without it, nothing is simplified.
    ArcGIS also rounds the coordinates it returns, within the tolerance (seen 12 Dec: whole metres at 5 and 50 m on
    the MCZs; 0.00001° at 0.0001° on Victoria's bushfire areas). Vertex counts seen: MCZs within 60 km of the Solent,
    136,391 unsimplified, 6,780 at 5 m, 1,967 at 50 m.
  - **ArcGIS, both spatial references, as the service states them:** `source_spatial_reference` (the layer's
    `sourceSpatialReference`, the CRS its data is stored in; `null` where the service doesn't state it) and
    `layer_spatial_reference` (the layer's own `spatialReference`, which on a map service is the map's CRS). Each is
    `{ wkid, latestWkid }` (and `wkt` where given). The geometry is in the first where it's stated, else the second,
    as `crs_basis` says; where the two differ on a map service, the map's CRS is a reprojection by the server.
  - **Units:** unchanged. `units` comes back only where `native_crs` is null; with an EPSG code, read the units from
    the EPSG registry.
  - **What wasn't changed:** the search box (WGS 84); paging, `limit`, `may_be_more`; the WGS 84 path without
    `native`.
- (12 Dec, afternoon, **`fetch_features` with `native: true`**: Tobler's request of 12 Dec ~08:00, item 2. Noted here
  first, then made the same day.) Additive: without `native`, nothing changes.
  - **Today's WGS 84 request, for the record:** ArcGIS layers are read with `outSR=4326&f=geojson`, no
    `datumTransformation`, `maxAllowableOffset` = area width / 1000 (degrees) and `geometryPrecision=6`. The publisher's
    server picks the datum transformation itself, or applies none where its grid stops, so copies read this way carry
    whatever error Tobler's survey found (77–94 m on some MCZ and Scottish MPA features), and are simplified.
  - **Input:** `native: true` (default false).
  - **Geometry:** in the CRS the layer is stored in, untransformed and **not simplified** (no `maxAllowableOffset`, no
    `geometryPrecision`, no quantization). Coordinates are always **east, north** (x = easting or longitude): where a
    service answers north-east (OGC API Features and WFS in a geographic CRS such as EPSG:4258 or 4283 follow the EPSG
    axis order), the atlas swaps them back and says `axis_swapped: true`. Swapping is not a transformation.
  - **Output fields added in native mode:**
    - `native`: true when the geometry is in the stored CRS as above; false otherwise (see below).
    - `native_crs`: `"EPSG:<code>"`, or `null` where the service's CRS has no EPSG equivalent (Esri-only ids such as
      102003 or 54009, or WKT only). Same rule as `get_dataset`'s `details.native_crs` (EPSG codes 1024–32767; Esri's
      102100/102113 given as EPSG:3857).
    - `axis_order`: always `"east-north"`.
    - ArcGIS only: `esri_wkid` and `esri_latest_wkid` exactly as the service states them; `wkt` where the service gives
      one; `units` (the service's own word, e.g. `"esriFeet"`) only when `native_crs` is null and the service states
      them. With an EPSG code, take units from the EPSG registry: the atlas doesn't keep a copy.
    - `crs_basis`: how the atlas knows it's the stored CRS. `"stored"`: the service says so (ArcGIS
      `sourceSpatialReference`, OGC API `storageCrs`) or it's the atlas's own copy. `"service-default"`: the service's
      default CRS (ArcGIS layers without `sourceSpatialReference`, which hosted feature layers store in; WFS default CRS).
      On an ArcGIS **map** service without `sourceSpatialReference` the default may be the map's CRS rather than the
      data's: treat `"service-default"` on `arcgis-mapserver` with care.
    - `simplified`: false for services. Hosted copies: see below.
  - **Where native can't be had:** `native: false` with `native_reason`, and the geometry is WGS 84 exactly as without
    `native` (`native_crs` then `"EPSG:4326"` with `crs_basis: "transformed by the publisher"`). Never silent. Cases:
    GetFeatureInfo endpoints (England's surface water: the box would have to be given in the layer's CRS); an OGC API
    collection that states no `storageCrs`; a WFS that doesn't say which CRS it answered in; an ArcGIS answer whose
    `spatialReference` isn't the one asked for. A dataset with several endpoints tries each natively first.
  - **Hosted copies** (`geojson`): `native: true`, `native_crs: "EPSG:4326"`, `crs_basis: "stored"`, because that is what
    the copy holds, but the copy was itself converted. `conversion` says how: `{from, operation, accuracy_m,
    best_available}` (pyproj's choice on GitHub's runners; e.g. BNG sources go through "OSGB36 to WGS 84 (6)", a
    Helmert, about 2 m, because the runners have no OSTN15 grid), or `"not recorded"` for copies converted before
    the next files run (3 Jan; or a manual run). `simplified_at_conversion_deg` gives the copy's simplification
    (default 0.0005°) for outlines.
  - **The search box** is still WGS 84 (Tobler grows it ~200 m and filters by true distance afterwards). ArcGIS takes
    it as `inSR=4326` and transforms it with its own method; WFS 1.1.0 takes it with a CRS84 suffix; OGC API as
    `bbox` (CRS84 by default). No service so far needs the box in its own CRS.
  - Everything else as now: paging, `limit`, `may_be_more`, `text`, `where`, `licence` and `licence_note`.
  - **Test layers (checked live 12 Dec, from a local run of the Worker):**
    - BNG: Natural England's Marine Conservation Zones `2470b667af95db9c` (FeatureServer, EPSG:27700,
      `service-default`, 3 a page: 68 MCZs over 23 pages; every outline's area matches the service's `Shape__Area`).
    - RD: PDOK Natura 2000 `9727d665d1fefb83` (OGC API, `storageCrs` EPSG:28992, `stored`) and Zuid-Holland's
      Natuurnetwerk `4c505f40f1311973` (WFS, default EPSG:28992, `service-default`).
    - GDA94: CAPAD terrestrial `2eebaf74780b369a` (EPSG:4283, `stored`; Canberra). One CAPAD outline, Cooleman Ridge,
      self-intersects in the publisher's own data: native mode passes geometry through as published, so make it
      valid before overlaying.
    - GDA2020: Victoria's bushfire prone areas `57c249ab7014f1eb` (stored EPSG:7844 while the map service is in
      7899: the case where `sourceSpatialReference` matters).
    - Others seen: NSW bush fire prone land `ea5f8d6f9aebcc29` answers EPSG:3857 (`esri_wkid` 102100); England's
      surface water `41de546bf15fc7fa` gives `native: false` (GetFeatureInfo); Welsh peat `02cc6d750c3c890b` (hosted)
      gives `conversion: "not recorded"` until the next files run.

- (15 Dec, 08:10, **US OSM copy: the whole country**, release `2026-12-15`, spec version 2; Rob's yes 14 Dec 10:03.
  Only adds, per the rule above.) `osm/us.json` now has 54 regions: every state (California as `norcal` and `socal`), DC,
  Puerto Rico and the US Virgin Islands; ids `us/<state>`, so the six earlier ids stay and `us/colorado` is back. Data as
  of 14 Dec, 133 million features, 69.7 GB; nothing carried or missing. The outline leaves out 8 small gaps between
  state outlines that no extract covers (open water, bar the Wisconsin Point Lighthouse and 4 minor roads at the
  Kansas/Missouri/Oklahoma corner; listed in `osm/spec.json`), so sites there go to Overpass. Record `osm-copy-us`.
  For Tobler: add `"us"` to `osmSnapshotMarkets` to start reading it.

- (13 Dec, 18:05, **US OSM copy: first release**, `2026-12-13`, spec version 2; Rob's go 13 Dec 16:50)
  `osm/us.json` is live: six of the seven planned extracts (Texas, NorCal, SoCal, New York, Washington, Maine), data as
  of 12 Dec, 35.1 million features, 17.9 GB. **Colorado is `missing`** (Geofabrik refused its runner three times; a first
  release has nothing to carry), so the outline leaves it out and Colorado sites go to Overpass until the next US run.
  Manifest shape as for the other markets; `regions[]` ids are `us/texas`, `norcal`, `socal`, `us/new-york`,
  `us/washington`, `us/maine`. Outline check: no holes, no slivers. Record `osm-copy-us`. For Tobler: add `"us"` to
  `osmSnapshotMarkets` to start reading it.

- (12 Dec, 09:21, **NL OSM copy: Noord-Brabant on spec version 2**, release `2026-12-12`; Rob's go 5 Dec, confirmed 12 Dec)
  `osm/nl.json` points to release `2026-12-12`. All 12 provinces now have the seven v2 groups, `minor-roads` included:
  ten built today (Noord-Brabant among them, no longer carried from v1), **Limburg and Zuid-Holland carried** from
  `2026-12-03`, which was already v2 (Geofabrik refused one runner). No change to the manifest's shape. Checked from
  here: manifest 200; `2026-12-12/noord-brabant/buildings.fgb`, `2026-12-03/limburg/transport.fgb` and
  `2026-12-03/zuid-holland/minor-roads.fgb` answer a range request (206) with `access-control-allow-origin:
  https://asktobler.com`.
- (12 Dec, **licence and licence_note split**: Tobler's request of 12 Dec; noted here first, then made the same day.)
  Additive for readers of `get_dataset` and `fetch_features`; the text of `licence` changes for curated records.
  - **`licence`** becomes the licence as the publisher states it, or `"unknown"` where the publisher states none. It no
    longer carries who read it, when, where it was found, caveats or the atlas's own inferences.
  - **New `licence_note`**: the curation note (where the licence was read, conflicts between statements, caveats, the
    atlas's inference). Left out when there is none. May name a person or a decision date, so Tobler keeps it out of
    outputs and prints it, without names, only in the sources appendix.
  - **Where it is returned:** `get_dataset` and all three paths of `fetch_features` (ArcGIS/OGC, GetFeatureInfo,
    hosted files) return both `licence` and `licence_note`. `find_datasets` returns `licence` only (now the clean text);
    `licence_note` is not added there, to keep search rows slim. `open_licence` is unchanged and is still the atlas's
    judgement: it can be true while `licence` is `"unknown"` (US federal works under 17 U.S.C. §105).
  - **Two records decided:** Commonwealth Heritage List (`au-commonwealth-heritage-list`): `licence` "CC BY 3.0" (the
    catalogue record), note records that the service's own copyright text says "All rights reserved"; unchanged open
    status, Rob to confirm. NOAA NMFS critical habitat (`06ab03dddac3cdd2`): the publisher states no licence (the item's
    licence text only says the data aren't the official legal definitions), so `licence` is `"unknown"` and the note
    carries the §105 inference; `open_licence` stays true.
  - Done in the repo 12 Dec: 164 hand-recorded licence rules split, the Worker returns both fields. The Worker deploys
    with the push; the data side is live at the next publish and D1 reload (until then `licence_note` is absent and
    `licence` is still the old text). Where two statements conflict and the stricter is applied, `licence` carries the
    stricter one (BGS artificial ground, NRW landfill and permits, WDPA layers, waterboard flood defences).
- (9 Dec, late, **Scotland's Green Belt: the 12 councils missing from the layer**; reply
  `docs/green-belt-reply-2026-12-09.md`, "Scotland and Wales, checked".) Additive. `f7e8eea9a381b07e` gains
  **`council_status`** in its endpoint details: for each of the 12 councils with nothing in the layer, one of `none
  (plan searched)`, `none (council's statement)`, `none found (plan read in part)`, `not read, none known`, `has green
  belt, not served (licence)`. Only South Ayrshire is the last: it has a green belt (Ayr, Prestwick, Troon) under a
  non-commercial licence, so a site there is "green belt here, not checked", never "none". Councils in the layer
  don't appear in `council_status`.
- (9 Dec evening, **Green Belt, conservation areas and the retired surface water layers**: Tobler's request of 9 Dec
  ~14:10; reply `docs/green-belt-reply-2026-12-09.md`.) Additive, plus one removal from concept search. No field Tobler
  already reads changes.
  - **New record `3564abcf6e20b945`** (`uk-mhclg-green-belt-england`, curated run 7), England's Green Belt read live from MHCLG's
    own WFS, the 2025-26 layer (boundaries as at 31 March 2026). One feature per council per Green Belt:
    `name_field: GB_Name` (the Green Belt, e.g. "South West Hampshire"), `code_field: LAD_CD`, **new key
    `authority_field: LAD_NM`** (the council, e.g. "Dorset"), plus `Area_ha`. `completeness: complete` (177 councils).
    Shapes are a council's whole share, up to a few MB; ask for the site box. MHCLG adds a layer each October: the
    record is repointed then, with its id pinned.
  - **`80e7b5e449003b93` becomes a curated record** (same id), Historic England's conservation areas, live.
    `name_field: NAME`, `authority_field: LPA`, `date_field: DATE_OF_DE` (text, dd/mm/yyyy). `completeness: partial`.
    **New keys `no_data_field: NAME` and `no_data_value: "No data available for publication by HE"`**: 36 features are
    placeholders, one per council with no data. A site inside one is "not checked", not "none"; don't show the
    placeholder as a conservation area.
  - **New hosted record `3eaf87babe29452a`** (`eng-conservation-areas-gaps`), the councils' own conservation areas
    from planning.data.gov.uk for 20 of those 36 councils, and nothing else. `name_field: name`, `code_field:
    reference`, `authority_field: organisation`, `date_field: designation-date`, `link_field: documentation-url`,
    and `quality` (`authoritative`: from the council). Read it with `80e7b5e449003b93`, never alone. The other 16
    councils are named in its `completeness_note`: "not checked" there.
  - **Thirteen layers of the retired surface water map lose their concepts** (`50580970eebca32e` and twelve more of
    the same 2013 edition: extents, depths, flow directions, suitability; list in `vocab/concept_overrides.yaml`). A
    concept search (`flood-risk`) stops returning them from the next publish; a text search still finds them by title.
    Use `41de546bf15fc7fa`.
- (9 Dec, **UK gaps for Tobler's robustness pass**: Tobler's message of 9 Dec; reply `docs/uk-gaps-reply-2026-12-09.md`.)
  No field Tobler reads has changed. Three things are new or different on the live MCP:
  - **The four EMODnet records answer again**: wind farm polygons `f70f5adfc354d387`, offshore installations
    `a38e968b2ce8d36a`, UK telecom cables `6f36ead7970b8386`, WDPA marine `154dfce48e32f9ee`. They had failed since
    29 Nov because the Worker asked for a feature type that doesn't exist (the record's own layer label); it now takes
    the type from the endpoint's address when `info.type_name` is missing. Same ids, fields and licences.
  - **New record `02cc6d750c3c890b`**, *Peatlands of Wales, peat thickness* (OGL, Wales, 2022), a hosted file read
    like the others. Depth is `Peat_Thick` in cm; `endpoint_info.value_field` and `value_unit` say so. No name field.
  - **New record `41de546bf15fc7fa`** (afternoon, Rob's yes 13:13), England's current *Risk of Flooding from Surface
    Water*, read live from the EA's WMS. `class_field: risk_band` (`High`, `Medium`, `Low`; `class_meaning` in
    `endpoint_info`). Each feature is one band in one 1 km grid square. **New answer fields for this record only:**
    when the area is wider than one request can cover (about 10 km), `area_read` (the box actually read) and `note`,
    with `may_be_more: true`. Features carry an `id`. `where` isn't supported; `text` filters by band.
  - **New record `b3d0003fdf8875a2`**, battle sites in Wales from the National Monuments Record (OGL v3, 147 points,
    hosted, monthly). Context only: Wales has no battlefields register. `name_field: name`, `code_field: nprn`,
    `class_field: period`, `link_field: url`.
  - **The EA permit copies `e96296234c630eca` and `81ad43b046380b3d`** now leave out a site name that is only a
    person's name (3 and 251 records): `Installation_Name` or `LIC_SITE` can be missing. Use the permit number then.
  - **Nothing hosted for England's consented discharges:** they can't be published under their licence.
- (9 Dec, **Great Britain becomes one extract in the UK copy**: Tobler's request of 9 Dec, Rob's yes 06:32; **live 9 Dec ~09:20,
  release `2026-12-09`**, Rob's go 08:16, also the UK's first release on spec version 2) `regions[]` in `uk.json` has two entries,
  `great-britain` and `ireland-and-northern-ireland`, in place of the 47 county ids, `scotland` and `wales`; files at
  `osm/<release>/great-britain/<group>.fgb`. The manifest's shape is unchanged. Why: Geofabrik's outlines leave slivers
  between neighbours, and a feature wholly inside one was in no file (`docs/osm-outline-reply-2026-12-09.md`): 412
  between England's counties, and still 8 on the Scottish border with England built as one (dry build, 9 Dec).
  `outline` then steps back only from the coast and the copy's outer edge. Tobler picks files by `regions[].bbox`, so
  nothing should change on its side; the files are much larger than a county's (buildings about 5 GB), so tell the
  atlas chat if lookups slow down. Optional and new in the build's report on `results/osm`
  (not in the manifest): `outline_check`.
- (7 Dec, **four download-only sources hosted**: Tobler's request of 7 Dec ~13:05, Rob's yes) Additive; nothing
  existing changes. Hosted files like the Spatial Hub layers: `fetch_features` reads the tiles near the area, `where`
  isn't supported (use `text`), and `source.converted` plus `details.data_date` give the day the copy was taken.
  Refreshed monthly on the 3rd. **If a publisher's file moves or won't convert, that copy is skipped and kept as it
  was** (its `data_date` stops moving), the others still refresh, and Rob gets an email; after 38 days the nightly
  watch alerts too. Licences read from each publisher on 7 Dec: all four allow commercial use, but each states two
  things, so the stricter reading is recorded and both are quoted in `licence`.

  | Record (slug) | Features | Licence recorded | Name / code / class fields | Notes |
  |---|---|---|---|---|
  | `nl-nnn-national` `fc9f45c1e7d37e4e` | 46,967 parcels | CC BY 4.0 (feed); register says Public Domain Mark | — / `localId` / `text` | for `bio.national-sites`. A network, not named sites: no name or province field. `text` is the province's own label ("bestaande natuur", "Gelders natuurnetwerk"); half have none |
  | `nl-bro-soil-map` `1974a617115df3b0` | 48,025 areas | CC BY 4.0 with citation (register); feed says CC0 | `soil_name` / `soil_code` / `soil_class` | for `ground.peat`: `soil_class` "Veengronden" (peat) or "Moerige gronden" (thin peat). Main unit only; `other_soil_codes` lists a second. `legend_url` opens the unit. 1:50,000, mapped 1960s-1995 in part: peat may have shrunk since |
  | `nl-provincial-landscape-policy` `69aaa1a9a875ff64` | 35 areas | Public Domain Mark with attribution named; recorded as CC BY 4.0 | `text` / `localId` / — | for `landscape.national-landscapes`. The former Nationale Landschappen, now provincial policy: rules are in each province's omgevingsverordening. Three areas unnamed |
  | `au-sa-heritage-places` `d2a9190e12581225` | 23,229 outlines (22,278 places) | CC BY 4.0 (data.sa.gov.au); file says CC BY 3.0 AU | `details` / `heritagenr` / `heritage_1` | State, Local and Contributory places (Contributory items sit in historic areas and aren't listed one by one). Outlines are parcels or building footprints. No street address (most are houses). State Heritage Areas aren't in it |

  **Ids (live 7 Dec 13:51):** NNN `fc9f45c1e7d37e4e`, BRO soil map `1974a617115df3b0`, landscape policy
  `69aaa1a9a875ff64`, SA heritage places `d2a9190e12581225`. Reply with details: `docs/hosted-copies-reply-2026-12-07.md`.
  Tiles are 0.25° (NL) and 0.1° (SA); the
  40-tile cap is only reached past about 60 km. The limit that matters is features: central Adelaide has about 6,000
  places in one 0.1° cell, NNN up to 3,500 parcels per cell, so a wide box comes back with `may_be_more` and the
  features returned are not the nearest ones. Ask for a near-site box first, then widen. Coordinates: from RD New and ETRS89-LAEA with PROJ's 1 m
  transformations, GDA2020 treated as WGS84 (within 3 m), all simplified to about 5 m (SA about 1 m).
- (5 Dec, 19:49, **OSM copy, Australia: spec version 2 published**, release `2026-12-05`; Rob's go 5 Dec) Manifest
  `osm/au.json` now says `spec_version: 2`. 11 of 14 extracts are built on v2 (seven groups, `minor-roads` included).
  **ACT, New South Wales and Victoria are carried** from `2026-11-30` (spec v1: six groups, no `minor-roads`, no masts,
  ports, police or fire) because Geofabrik refused the runner. They're listed in the manifest's `carried`. Tobler's reader
  should treat a missing group file as "not in this release" for those regions. A separate publish for the three follows
  on a later day (like NL's Noord-Brabant).
- (5 Dec, 20:30, **WA heritage registers now open, on Rob's decision**) `au-wa-state-heritage-register`
  (`3b3efd78f912f886`) and `au-wa-aboriginal-heritage-register` (`a79dc68d784ed6b8`): `open_licence` true. The State
  Register's service says CC BY 3.0 AU; the Aboriginal Cultural Heritage Register has no open licence stated (DataWA lists
  DPLH's non-commercial terms), so its `licence` and `terms` say the call is Rob's, not a stated licence. Tobler should
  show `terms` with any finding from the Aboriginal register: the sensitivity flags, "not clearance under the Act", and
  the enquiry form for errors. Ids and fields unchanged. Live at the next publish (tonight's sweep or any push that
  rebuilds pages). The NOAA repoint below is live (deploy 15:13; 38 features within 10 km of Seattle).
- (5 Dec, **live since the 15:13 deploy: NOAA critical habitat repointed**; same id `06ab03dddac3cdd2`)
  NOAA Coast's OceanReports folder now asks for a token (since 4 Dec), so the record points at NOAA Fisheries' own
  layer: `NMFS_ESA_Critical_Habitat_gdb/FeatureServer/1` on services2.arcgis.com (all designations drawn as areas,
  final and proposed, 2,114 features). **Fields change:** `COMNAME` (name_field, species), `LISTENTITY` (code_field),
  `CHSTATUS` (class_field: Final or Proposed), plus `SCIENAME`, `FR`, `ECFR`, `PUBDATE`, `EFFECTDATE`. Designations drawn as
  river lines (most salmon, steelhead, sturgeon) are in layer 0 of the same service and are **not** in this record: a
  screen near a salmon river should say so. Checked 5 Dec: a box over Puget Sound returns 47 features (Chinook,
  bocaccio, yelloweye rockfish). Also: GBRMPA zoning (`541ead1d03884da2`) and the six TCEQ capture-zone records keep
  their data endpoints; only their landing pages moved (GBRMPA's hub is gone; TCEQ's site was reorganised). TCEQ's
  `gisweb` host is down for everyone since 2 Dec (TCEQ's own viewer uses it): Tobler's Texas groundwater check should
  report "not checked" until it answers. Derby's contaminated sites (`5ef41092de2010de`) is gone from Derby's WFS (4 Dec,
  most of its layers went); kept for a week in case it comes back.
- (3 Dec, **published: marine licence cases (MMO), 8 curated records**; Rob's yes 3 Dec) Additive. Seed
  `vocab/seeds/uk-marine-licences.yaml`: the MMO's case system by status and geometry, on the MMO's own ArcGIS Online.
  Concepts `marine-activity` and `planning-application` (a hand rule, so a planning search near the coast finds them).
  Fields: `caseref`, `projtitle` (name), `orgname`, `projectty`, `licencety`, `casestatus`, `submitdate`, start and
  end dates, `link` (the case on the MMO public register). OGL, acknowledge the MMO. **A periodic extract, not live**
  (data last edited 19 Feb 2026): `details.completeness_note` says so; a report should give the case link and the
  extract date, never "current status". Scottish waters (Marine Directorate) and Welsh inshore (NRW) aren't in it:
  "not checked" there. Checked live 3 Dec: `fetch_features` returns cases at the Tyne mouth and Pagham Harbour.

  | Record | Id | Features |
  |---|---|---|
  | Submitted: areas | `d33c818a897c56dd` | 266 |
  | Submitted: lines | `118c6bde6bc207ff` | 3 |
  | Submitted: points | `6461b1ce838a8022` | 50 |
  | Decided: areas | `028bdb29de1f33a8` | 11,562 |
  | Decided: lines | `b7423730aabbd728` | 280 |
  | Decided: points | `85a60173fd5b13cb` | 666 |
  | Variation requested: areas | `0562a51a0b1b989c` | 199 |
  | Variation requested: points | `6b929e863c0f0d17` | 38 |

  Also known, no change: `concept: "planning-application"` already finds the crawled council layers (about 10 GB
  councils, the ACT, Moreton Bay, Sunshine Coast); there's no national England source (planning.data.gov.uk's dataset
  is empty). Scotland's Spatial Hub planning applications are **not** hosted: the open version carries only the
  council name (no reference, dates or status), so it can't say what is going on now.

- (3 Dec, **published: NL OSM release `2026-12-03`, spec version 2**) `osm/nl.json` now has `spec_version: 2` and the
  seventh file `minor-roads` for 11 of 12 provinces. **Noord-Brabant is `carried`** from release `2026-11-27` (its R2
  upload failed with a multipart error): until NL is rebuilt, its `files` have six groups and no `minor-roads` key, and
  none of the new kinds. Checked from GitHub's runners: manifest 200, `2026-12-03/utrecht/minor-roads.fgb` answers a
  range request (206) with `access-control-allow-origin: https://asktobler.com`; `mcp-check` green after deploy-mcp.
  UK and AU are still spec version 1.

- (2 Dec night, **done in the spec, not yet built: OSM kinds spec version 2**, Tobler's `8e0e91b`) `osm/spec.json` now
  matches Tobler's `catalogue/osm-snapshot.json` version 2 (`check_spec.py` passes against Tobler's main). New kinds:
  `telecoms mast` (utilities; `man_made` = mast or tower with `tower:type=communication`, or
  `communication:mobile_phone=yes`), `port` (`harbour=yes` or `industrial=port`) and `ferry terminal` (transport),
  `police` and `fire station` (community), and `minor road` in the seventh group `minor-roads`. `keep_tags` adds
  `tower:type`, `communication:mobile_phone`, `harbour`, `industrial` and `iata`. **Contract:** one more file per
  extract, `<group>` = `minor-roads`, and one more key in `regions[].files`; nothing existing changes. Releases already
  live (uk `2026-11-29`, nl `2026-11-27`, au `2026-11-30`) are spec version 1 and have neither the new kinds nor the
  file until each market is rebuilt. Order: NL dry build first (sizes against the CAP reply's estimates), then publish
  uk, nl and au on separate days. Each publish will be noted here with its release date.

- (2 Dec night, **done: the briefing's voice model hosted**, Tobler's request of 2 Dec night) New files on
  `data.asktobler.com`, nothing else changed. Base `https://data.asktobler.com/voice/kokoro-82m-v1.0/`, same names as
  `onnx-community/Kokoro-82M-v1.0-ONNX` at revision `1939ad2a8e416c0acfeecc08a694d14ef25f2231`:
  `onnx/model_quantized.onnx` (92,361,116 bytes), `config.json`, `tokenizer.json`, `tokenizer_config.json`,
  `voices/bf_lily.bin` and `voices/bm_daniel.bin` (522,240 bytes each). `manifest.json` lists each file's `path`,
  `bytes`, `sha256`, plus `source.repo`, `source.revision`, `licence` (Apache 2.0), `attribution`, `total_bytes`
  (93,409,250). SHA-256 of the model and voices match Hugging Face's own. Files: `Cache-Control: public,
  max-age=31536000, immutable`; manifest: 5 minutes. Range requests answer 206 with CORS for `https://asktobler.com` and
  `https://pushpingeo.github.io` (checked from GitHub's runners). **Contract:** a version's files never change; a new
  model or voice comes under a new folder, noted here first. Workflow `voice.yml`, report on `results/voice`.

- (2 Dec, **answered, nothing changed: Eskdalemuir zones and Scotland's Local Landscape Areas**, Tobler's request of
  2 Dec) No field or tool change. Full reply in the project doc `claude/eskdalemuir-lla-handback-2026-12-02.md`.
  - **Eskdalemuir:** no public body publishes the zones as data. The array's crossing point is published as a grid
    reference (E 326500, N 604964, British National Grid by inference; DESNZ consultation Annex 14, 7 Jul 2026). In
    force: 50 km consultation zone (2005 Direction) and a 10 km exclusion zone in MOD practice; 15 km is proposed only
    (consultation closed 5 Aug 2026, no response yet). Drawing circles is Rob's call.
  - **Local Landscape Areas `23e9f9f5e575b7f3`, checked live 2 Dec 18:50 (`mcp-ask`):** Dumfries and Galloway is in
    the layer, 18 areas within 45 km of (-3.9, 55.1), Moffat Hills among them (`pub_llandd.78`). Fields on its
    features: `site_name`, `local_authority`, `la_s_code`, `sh_date_uploaded` (2017-01-04 for D&G), `last_published_on`
    and three Spatial Hub ids. **There is no designation-type field**, and "Regional Scenic Area" appears nowhere: the
    name is just "Moffat Hills". `policy_ref` and `url`, which the record names as `code_field` and `link_field`, are
    empty for D&G (the converter drops empty fields); other councils not checked. So Tobler shows `site_name` and
    `local_authority`, and labels the designation itself ("local landscape designation", or the council's own term if
    Tobler keeps a short table). D&G's areas were last sent to the Spatial Hub in 2017.

- (2 Dec, **answered, nothing built or hosted: data for the CAP skill**, Tobler's request of 1 Dec night) No field, tool
  or file change yet. Full reply: `docs/cap-data-reply-2026-12-02.md`. In short:
  - **OpenStreetMap kinds:** the atlas will build `telecoms mast` (utilities), `port` and `ferry terminal` (transport),
    `police` and `fire station` (community), and `iata` in `keep_tags`. `minor road` (all five classes) will be built
    **only as a group of its own**: in `transport` it would put every main road and railway lookup over the reader's
    20,000-feature cap. **Live in the spec 2 Dec night (see the entry above); first files with the next build:** a seventh group, `minor-roads`, one more file per
    extract and one more key in `regions[].files`; nothing existing changes. Tobler: read it in a small box first (a
    40 km box of minor roads is 245,597 ways in London, 2,013 at Glen Affric), pin the mast rule (see the reply), and
    note that main and B roads alone are 39,597 ways in London's 40 km box, over the cap today. Please don't add the
    kinds to `catalogue/osm-snapshot.json` until Rob has agreed the group. Next scheduled builds: 1 to 4 Feb.
  - **Mobile coverage** (Koebe and others, CC BY 4.0 as stated, with GSMA attribution wording to check) and **travel
    time** (Nelson and others, CC BY 4.0 as stated): both can be served as cloud-optimised GeoTIFFs on R2 with the
    existing `sample.method: cog`; Tobler would need a way to read one (it reads values through ArcGIS `getSamples`
    only today). Hosting waits on Rob. No record ids yet.
  - **World lists:** OurAirports for airports (public domain by its repository's licence file; use its
    `scheduled_service` field rather than an IATA code) and NGA's World Port Index for ports (licence not confirmed:
    NGA's site was down for maintenance). Not hosted or shipped yet.
- (30 Nov evening, **done: Australia data pack**, Tobler's request of 23 Nov, item 4; Rob's ask 30 Nov) Additive, no format
  change. 29 curated records, keyword `au-pack`, live with the merged curated run (1-2 Dec): CAPAD terrestrial and
  marine, IPAs, Ramsar, World and National and Commonwealth Heritage, Australian Marine Parks, GBRMP zoning, SNES species
  ranges, EPBC referrals, six NNTT native title layers, state heritage registers (NSW, VIC, QLD, WA, TAS), Victoria's
  Aboriginal heritage sensitivity and RAP areas, WA's Aboriginal Cultural Heritage Register, and bushfire prone areas
  (NSW, VIC, WA). **28 keep the id their crawled copy already has**; `au-gbrmp-zoning` is new (`541ead1d03884da2`). Ids,
  fields and test results: `docs/au-data-pack-2026-11-30.md`. Two WA records are not licence-open. Each record's first
  endpoint names `name_field`, `code_field` and `class_field` in its info.
- (30 Nov morning, **AU OpenStreetMap copy published**, Rob's go) Additive, no format change.
  - `https://data.asktobler.com/osm/au.json` is live: release `2026-11-30`, 14 of 14 extracts (the six states, ACT, NT and
    the external territories), none carried or missing, data as of 29 Nov 21:21 UTC, with B roads. Atlas record
    `osm-copy-au`, dataset id `3c927c4124dbf7f1`. Rebuilt every three months with the UK and NL (next early February).
    Tobler can switch its AU site checks from Overpass to the copy. Checked live: manifest 200 with CORS for
    asktobler.com; range reads of NSW buildings, Victoria transport (GeoParquet) and ACT utilities answer 206.
- (30 Nov, **planned, not live: the ranking release**, handover queue item 4) One release, one full D1 reload, after
  the merged curated run. **Additive fields** on `find_datasets` and `get_dataset`: `trust` (`curated`, `registry`,
  `auto`, `copy`, `none`), `trusted` (bool), `best_in_class` (the body's name or null), `publisher_id`, `hosted_by`,
  `licence_class` (`open`, `open-inferred`, `esri-mla`, `restricted`, `stated`, `unknown`). **New inputs**:
  `trusted_only`, `exclude_licence_class`. **Ranking**: curated records first for their concepts, then best-in-class,
  then a small boost for trusted. **One change to an existing field**: `publisher` shows the registry name where one
  matches, with the crawled credit kept as `publisher_credit` (545 datasets today: BGS, NSTA, Ordnance Survey and
  the three Rob ticked). The rule is in `atlas/trust.py`; on today's index 88% of datasets come out trusted (copies,
  businesses, universities, NGOs and mixed hosts don't) and 16,215 are best in class. Tobler: nothing to do until
  this entry says live; say here if any of it doesn't suit.
- (30 Nov, **done: thirteen more Scotland-wide Spatial Hub layers hosted**, Rob's yes 30 Nov) Additive, same pattern as
  the four below (OGL v3, monthly, `details.completeness_note` names the councils missing: report those as "not
  checked"). Owner names and addresses (vacant and derelict land) and TPO free-text notes are left out.

  | Record | Id | Features | Councils |
  |---|---|---|---|
  | Air Quality Management Areas | `cf12888a4f25ca7d` | 11 | 7 of 32 |
  | Contaminated Land (Part IIA determined) | `da3c5447d0749e3b` | 38 | 8 of 32 |
  | Smoke Control Areas | `dabb0a38f36f56a7` | 178 | 18 of 32 |
  | Tree Preservation Orders: points | `41d27db2068fda92` | 6,247 | 4 of 32 |
  | Tree Preservation Orders: areas | `f3f9740986ab62e9` | 4,936 | 28 of 32 |
  | Article 4 Directions | `3d237571f19d2882` | 596 | 17 of 32 |
  | Vacant and Derelict Land | `762423cd01cc073f` | 3,091 | 32 of 32 |
  | Housing Land Supply | `20e9a146db36bebb` | 6,166 | 32 of 32 |
  | Employment Land Supply | `0e76443aabae7a21` | 1,927 | 28 of 32 |
  | Town Centres | `084825ea893cf6a7` | 414 | 29 of 32 |
  | Country Parks | `fda75efa872b6134` | 52 | 20 of 32 |
  | Renewable Energy Sites: points | `4c700e0e6329abae` | 9,338 | 12 of 32 |
  | Renewable Energy Sites: areas | `9c500e49227bd21f` | 1,015 | 6 of 32 |

  Housing and employment land supply publish only site references on the Spatial Hub (no capacity or status).
  Renewable energy sites come from council planning records only, so Energy Consents Unit schemes may be missing; for
  operating sites the OSM copy's power kinds are the better source (the UK's REPD isn't in the atlas yet).
- (30 Nov, **done: four Scotland-wide Spatial Hub layers hosted**, call 1 of the gate-gaps reply; Rob's yes 30 Nov)
  Additive. Hosted files like Local Landscape Areas (`fetch_features` on the tiles; OGL v3; refreshed monthly on the
  3rd). `details.nation` is Scotland; `completeness` and `completeness_note` name the councils missing, which Tobler
  should report as "not checked", not "none". Fields as named in `details` (`name_field`, `code_field`, `link_field`);
  every feature also has `local_authority` and `la_s_code`.

  | Record | Id | Features | Completeness | Name field |
  |---|---|---|---|---|
  | Conservation Areas, Scotland | `28bb28f4c35862b3` | 681 polygons | complete (32 councils + Cairngorms NP) | `site_name` |
  | Green Belt, Scotland | `f7e8eea9a381b07e` | 113 polygons | partial (20 councils; the other 12 in `council_status`, 9 Dec) | `local_authority`; `policy`, `url` |
  | Core Paths, Scotland | `115666c8313dcd13` | 36,478 lines | complete (32 councils + both national parks) | `path_name`; `path_code`, `grade` |
  | Local Nature Conservation Sites, Scotland | `baa42aa2b7384b06` | 3,261 polygons | partial (none from Fife, Highland, Na h-Eileanan an Iar, South Lanarkshire, Cairngorms NP) | `site_name`; `type` |

- (29 Nov night, **done: council layers with country-sized extents now flagged**, half of Tobler's request of 26 Nov)
  No field change. 210 more datasets carry `extent_may_be_overstated: true` from the next publish, Runnymede's 34
  among them (decisions.md, 29 Nov night). The other half, **looking a record up by service address**, is not built:
  it needs an address index in D1 and so a full reload; planned with the ranking reload (handover queue item 4).
- (29 Nov night, **answered: the replay gate's data gaps**, Tobler's request of 29 Nov evening) No field or tool
  change. Line-by-line answer in `docs/gate-gaps-reply-2026-11-29.md`: ids for what's in the index now (landscape
  character, local nature reserves, conservation areas in England and Wales, national trails), what needs curating or
  hosting, and what isn't published (rights of way nationally, low flying, military and aerodrome safeguarding). The
  OpenStreetMap kinds: please don't add them to `catalogue/osm-snapshot.json` until the groups are agreed (paths and
  woodland may want their own groups). Four calls are with Rob.
- (29 Nov night, **done in code: `get_dataset` in the contract, and `details.native_crs`**, Tobler's request of 29 Nov
  afternoon) Additive. `get_dataset` and the fields Tobler's data pack reads are listed under "Tools and fields" above.
  `native_crs` is new, inside each endpoint's `details` (no Worker change). **When:** crawled layers get it at the next
  nightly publish (the crawl recorded it all along; the publish step now carries it through). **Curated records** (all
  of Tobler's checks) get it from the merged curated run due about 2 Dec, which reads each curated ArcGIS layer's
  `sourceSpatialReference` and each curated WFS type's `DefaultCRS`; until then their `native_crs` is absent. A seed may
  set `native_crs` on an endpoint by hand, and that wins. Live read on 29 Nov: Natural England, NatureScot and HE
  layers `27700`; **NRW's SPA layer is stored in `3395` (World Mercator)**, so don't assume 27700 for a UK publisher.

- (29 Nov 14:00, **done: licences read for the 22 Tobler sources; nation and completeness added**) No field or tool
  changes. Values change: `licence`, `open_licence`, `attribution` and `terms` from rules in
  `vocab/licence_overrides.yaml`; `details.nation`, `completeness`, `completeness_note` on every endpoint. The rules that
  match by address (EEA, EMODnet WDPA, GEM faults, NOAA) reach the published crawled copies at tonight's publish; the
  Crown Estate and UNEP-WCMC rules and the nation fields arrive with the merged curated run (~2 Dec).
  - **Two things for Tobler's chat** (Tobler keeps its own licence text per source in `checks.json`, so nothing breaks):
    1. `material.wind-leases` uses **Round 5 PDAs `b19662f3493ef9a3`**, labelled there as the Open Data Licence. It is
       under The Crown Estate's **Public Data Licence**, which is view only ("must not copy, use, Manipulate or reproduce",
       manipulate including combining with other data). The three Round 5 areas are already rows in Wind Site
       Agreements `4d4f3f1290943689` (`Wind_Round` = '5', Open Data Licence), which the same check uses. Suggest dropping
       the PDAs source; today a Celtic Sea site likely reports each Round 5 area twice.
    2. **UNEP-WCMC's three** (`bio.coral-reefs` `26712d28f51a6645`, `material.marpol-special-areas` `751ddc65885f897d`,
       `bio.marine-mammal-areas` `f89a739e0de5befe`) are under UNEP-WCMC's General Data License: no commercial use of the
       data or work derived from it without written permission, no redistribution. Tobler says "check terms before
       commercial use"; they could sit behind the same non-commercial switch as the WDPA.
  - Readings, for Tobler's own records: EEA Natura 2000 and CDDA are CC BY 4.0 (EEA catalogue); GEM's faults CC BY-SA
    4.0 (GEM's licence; the Esri-hosted copy says CC BY); NOAA NMFS critical habitat US public domain (inferred); Crown
    Estate England/Wales/NI Open Data Licence as Rob accepted (not open: no resale, no competing portal, revocable). The
    CDDA record is EEA's small-scale viewing layer (generalised boundaries; releases 18 and 21, current is 23): the
    atlas will look at repointing it.

- (29 Nov afternoon; **live 1 Dec 22:00 UTC**: Tobler's 22 crawled sources become curated records; the curated waves
  merge. Three EEA records (`2764f9d94e700980`, `68cb5df76ffaecad`, `26326b863be227ce`) are still served from their
  crawled copies, without `nation`/`completeness`, until the EEA's services answer again; the EMODnet Natura 2000 record
  `2edf9cd303464f05` was retitled "Natura 2000 sites, Europe (EMODnet Human Activities, from the EEA dataset)", same id) Nothing should change for Tobler: ids, keywords, fields and tool shapes stay the same. Noting it before it runs
  (about 2 Dec), as the contract asks.
  - 22 of the atlas ids in `catalogue/checks.json` were crawled datasets, whose ids aren't fixed (a regroup can change
    one, a retirement can drop it). They become curated records with **the same ids** (`vocab/seeds/tobler-sources.yaml`,
    pinned in `vocab/record_ids.yaml`): EMODnet installations, UK telecom cables, WDPA (marine), wind farms; Crown
    Estate and Crown Estate Scotland leases, cables and pipelines; UNEP-WCMC MARPOL areas, coral reefs, IMMAs; GEM
    active faults; Native Land territories; EEA CDDA, Natura 2000 SAC and SPA; NOAA NMFS critical habitat. Each keeps its
    endpoints, title, description and licence text. New keyword on all 22: `tobler-source`.
  - What changes underneath: their endpoint uids (curated layers are named `<record>:<n>`), so the sweep starts their
    history afresh, and they are checked every night and never retired.
  - The ten small curated waves (`spike-ukprotected` ... `spike-values`) become one, `spike-curated`. Wave names appear
    only in these notes; nothing Tobler reads names a wave.
  - Licences for the 22 were read at 14:00 on 29 Nov (entry above).

- (29 Nov morning, **done: England's SAC layer moved from 0 to 1**, Tobler's request of 28 Nov from the Wirral run)
  Nothing changes for Tobler: `uk-ne-sac` keeps its id `a9cad137cd6e2466` and its fields (`SAC_NAME`, `SAC_CODE`).
  - Natural England republished the service on 27 Nov at 17:42 UTC with the layer at id 1 (1,919 features, data dated
    27 Nov). The record now points there; `get_dataset` shows the layer 1 URL and `data_date` 2026-11-27.
  - Checked live through `mcp-ask` (29 Nov 08:17): `fetch_features` round the Wirral (10 km) returns the Dee Estuary
    SAC, the same as a direct query on layer 1; SPA still works.
  - **Ids now survive a moved layer:** a curated record's id is its first endpoint's address hash, so repointing would
    have given it a new id. `vocab/record_ids.yaml` pins the old one; the same will be done for any future move.
  - **The health check now catches this:** curated services are checked every night, a curated layer that is no longer
    in its service is "missing" on the first visit (it used to read "unmatched", which counted as answering), and
    REPORT.md on results/liveness lists every curated endpoint not answering at its top. Only Natural England's SAC
    service had moved; its other nine services (SPA, Ramsar, SSSI, MCZ, ancient woodland, priority habitats, IRZ,
    NNR, LNR) are still on layer 0, and every NatureScot and NRW protected-site layer answered on 29 Nov.

- (28 Nov evening, **the OpenStreetMap copy is rebuilt every three months, not weekly; B roads live for the UK**)
  No change to the layout, the manifest's fields or the files. Rob's decision: the site checks need the kinds, not last
  week's edits.
  - **Schedule:** 1 February, May, August and November for the UK, the 2nd for NL (then AU on the 3rd and the US on the
    4th once they publish). Next: 1 and 2 February 2027. A release between runs, for a new kind say, is started by hand:
    ask here.
  - **What Tobler will see:** `data_as_of` up to about three months old, so the data date Tobler shows matters more
    than it did. `carried` entries may now point into a release up to 100 days old. The manifest's `about` and the
    record's abstract say "every three months", and the record's `info.refresh` is `quarterly` (was `weekly`).
    The comment at the top of Tobler's `js/osmsnapshot.js` and the 25 Nov request still say weekly.
  - **`b road`** (`highway=secondary`, transport group) is in the UK release `2026-11-28`. NL's live release
    (`2026-11-27`) predates the kind: an NL site check that asks for B roads gets none from the copy until NL is rebuilt
    (see the handover for when).
- (27 Nov afternoon, **NL OpenStreetMap copy published; FEMA NFHL checked by hand**) Additive, no format change.
  - `https://data.asktobler.com/osm/nl.json` is live: release `2026-11-27`, 12 of 12 extracts, none carried or missing,
    data as of 26 Nov 21:21 UTC. Atlas record `osm-copy-nl`, dataset id `227eacf1e3842a0f` (concepts road, rail,
    port-airport, power-line). Rebuilt and published weekly from Saturday 28 Nov (07:11 UTC cron), as the UK is (every three months since 28 Nov: see above).
    Tobler can switch its NL site checks from Overpass to the copy. In searches it still ranks low (not in the top 10
    for "OpenStreetMap" near Amsterdam), as the UK record does, until best-in-class ranking is built.
  - FEMA NFHL (`043582eb571bb87f`): both endpoints now carry `manual_check` (already used by the Geoscience Australia
    elevation records). The sweep leaves the record out, so it no longer reads "failing" when FEMA refuses GitHub's
    runners. `fetch_features` is unchanged (checked live: Houston, zone X 0.2%).

- (26 Nov evening, **screening zones**, Texas and California added late evening: Tobler's eight requests from `claude/research-asset-reaches.md` section 3) Additive.
  New wave `spike-zones`, keyword `screening-zones-pack`, seed `vocab/seeds/screening-zones.yaml`. Same endpoint fields as
  the other packs (`nation`, `completeness`, `completeness_note`). Record ids are fixed.
  - **New field, `info.access: "restricted"`** (with `access_note` and `how_to_check`): a record of data that exists but
    isn't published for re-use. It has a landing endpoint only, so `fetch_features` has nothing to fetch. A check that
    meets it should say "not available from open data", never "none". `completeness` is `none` on such a record.

    | Record | Id | Notes |
    |---|---|---|
    | HSE consultation zones, Great Britain | `a15122ad188c6d23` | **restricted**: given to councils through HSE's Planning Advice Web App, where developers can check a site themselves (free; HSE's advice is charged) |
    | Natura 2000 sites, Netherlands (RVO, PDOK) | `9727d665d1fefb83` | OGC API Features, Public Domain Mark. Name `naam_n2k`, code `nr`, class `beschermin`: `HR` (110), `VR+HR` (57), `VR` (38), `HR groeve` (4). 209 features for 162 areas, so count areas by `nr`. Complete; a few boundaries are drafts (`status`) |
    | Flood hazard zones, NFHL (FEMA) | `043582eb571bb87f` | MapServer layer 28. Class `FLD_ZONE` (A, AE, AH, AO, AR, A99, V, VE = Special Flood Hazard Area; X with `ZONE_SUBTY` "0.2 PCT ANNUAL CHANCE FLOOD HAZARD" = 0.2%; X alone = minimal; D = undetermined), flag `SFHA_TF` (T inside the SFHA). **partial** (digital maps only; layer 0 shows where). Small boxes only: a whole-layer count times out. robots.txt disallows automated checks, so the sweep doesn't sample its data; licence inferred (US federal) |
    | Sole Source Aquifers (EPA, NEPAssist) | `00e494c4df69f701` | MapServer layer 6. Name `SSA_NAME`, code `SSA_ID`. 93 features, complete |

  - **Already in the atlas (no change):**
    - IRZ decoding: done 23 Nov (`details.irzcode`, `vocab/sssi_irz_codes.json`); Tobler already has it.
    - England's merged SPZs: `uk-ea-source-protection-zones` (`6c3e0babf56f294e`), the EA's merged layer on ArcGIS Online
      rather than its MapServer. Same zones and classes, including 1c/2c/3c.
    - England's flood zones: `uk-ea-flood-zones` (`5ffe9c81924b8082`) is already the current combined dataset
      (Flood_Zones_2_3_Rivers_and_Sea). The retired separate FZ2 and FZ3 datasets were never in the atlas; some councils
      publish their own copies (Bristol, Hyndburn, York, Birmingham), which stay crawled. The EA's "Flood Zones plus
      Climate Change" is crawled (`9c9cae8c6f9bf40d`).
    - Victoria: Special Water Supply Catchment Areas (`a404a7c53842294a`) and Extractive Industry Interest Areas
      (`6240e2d57c2d6319`), both crawled from the Victorian Government's Mapshare and passing.
  - **US wellhead protection, Texas and California (Rob's pick, 26 Nov late evening):**

    | Record | Id | Notes |
    |---|---|---|
    | TX well capture zones, 2-year time of travel (TCEQ) | `70c9684b9b239e17` | 10,915 zones |
    | TX well capture zones, 5-year | `6687b431d240e1c5` | 10,914 |
    | TX well capture zones, 20-year | `e33f7be1786fa951` | 10,912 |
    | TX well capture zones, 50-year | `b2ee5931a554b370` | 10,913 |
    | TX well capture zones, 100-year | `2aa46121508c506a` | 10,914 |
    | TX well capture zones, half-mile fixed radius | `396d3904b71f7349` | 1,622 (where TCEQ had too little data to model) |
    | California source protection areas (DWSAP) | `b2617fec04a664c5` | **restricted**: delineated in each source assessment, no statewide layer published |

    Texas: TCEQ's own SWAP service, one layer per zone; code field `SOURCE_ID` (the well), `system_field` `PWS_ID`.
    `nation` is "Texas", completeness complete. TCEQ's 10-year layer is empty, so it isn't here. **Licence not stated**
    (`open_licence` false; TCEQ's disclaimer only). robots.txt disallows automated checks, same footing as FEMA (Rob, 26 Nov).
    One check would normally use one of the time-of-travel layers (5-year is a common choice), not all of them: that's
    Tobler's call. California publishes public water system well locations (GAMA GIS) but no zones; Tobler could compute
    a ring round those wells, labelled as computed, if that's wanted.
  - **Not found as a service:** Dutch radar disturbance areas (a map in the Omgevingsregeling and RVO's viewer); Basisnet
    attention areas (IPLO: the Basisnet "is not yet geometrically bounded", so keep the computed 30 m / 200 m along the
    routes); Victoria's wind energy facility exclusion areas (rules in clause 52.32, not one layer); a national UK aerodrome
    safeguarding layer. For aerodromes, a few councils publish their own (City of London and South Ayrshire's Prestwick,
    both crawled and passing; Gateshead for Newcastle, Fife for Dundee and Fife airports, Buckinghamshire for Denham and
    Luton, Lambeth for RAF Kenley, an Edinburgh 30 km zone). Licences mostly unstated, so keep the computed 13 km / 30 km ring,
    labelled as such.
  - **Not yet:** RIVM's Netkaart (public domain, WFS on `data.rivm.nl/geo/nl`) didn't answer GitHub twice on 26 Nov. To retry.
  - **Atlas fix found on the way (sweep):** curated endpoints were being marked "missing" by the liveness sweep and would
    have started retiring about 7 Dec. Fixed 26 Nov (decisions.md). Nothing for Tobler to change.

- (25 Nov night, **pollution screening for the US, Netherlands and Australia; two Worker changes**; gap review in the
  project, `claude/pollution-sources-gap-review-2026-11-25.md`) Additive. Same fields as the UK and US packs
  (`details.nation`, `completeness`, `completeness_note` on every endpoint). Record ids are fixed.
  - **`nation` is the jurisdiction a record covers.** For Australia that is the state ("New South Wales", "Victoria",
    "Queensland", "Tasmania"), or "Australia" for the two national records, so a state record that is `complete`
    means "none in that state", never "none in Australia".
  - **US, 11 more** (keyword `us-contamination-pack`, wave `spike-uscontamination`):

    | Record | Id | Completeness |
    |---|---|---|
    | Leaking underground storage tank releases (EPA UST Finder) | `053f4bf868642493` | **partial**: state data is a 2018-2021 snapshot; **licence not stated** (`open_licence` false) |
    | FUDS properties, points (USACE) | `625da70c6d8bd535` | complete (FY2024 inventory) |
    | FUDS property boundaries | `ff1c69bfd453b771` | **partial** (about 3,000 of 10,150 drawn) |
    | FUDS munitions response sites | `445cd4ff6a722354` | complete |
    | Nonattainment areas: ozone 2015 `a83dc70f27dfe083`, ozone 2008 `da21bdced2a4095c`, PM2.5 annual 2012 `b0894c21ad432656`, PM2.5 24-hour 2006 `77e43826a4a096cb`, PM10 1987 `9189980baa488a83`, SO2 2010 `aa58c8923bb7c7ef`, lead 2008 `dc8913dbf8ce35ba` | | complete (areas not listed are attainment) |

    Fields: UST `Status` (Open, No Further Action, Unknown), `Substance`, `Closed_With_Residual_Contaminat`,
    `Within_SPA`/`Within_WHPA`; filter `where: "Status='Open'"` for live cases. FUDS `STATUS`, `ELIGIBILITY`;
    munitions `PROJECTSTATUS`, `RELATIVEPRIORITY`. Nonattainment `current_status` (Nonattainment or Maintenance),
    `classification` (severity), `area_name`. **Personal data:** UST `Name`/`Address` can be a private home, FUDS
    `CURRENTOWNER` can name a private owner: `terms` says leave them out. Live 25 Nov: all 11 returned features for a
    small box (Houston, Hattiesburg, San Diego, Los Angeles) in 0.2-0.6 s.
  - **Netherlands, 7** (keyword `nl-pollution-pack`, wave `spike-nlpollution`); all open:

    | Record | Id | Protocol | Completeness |
    |---|---|---|---|
    | Soil Protection Act decisions on serious contamination (Kadaster WKPB, `grondslag_code` WBA) | `231d99a8a7586e28` | **ogc-api-features** | **partial** (the Wbb ended 1 Jan 2024; many sites never had a decision) |
    | Industrial releases to air and water (RIVM, E-PRTR) | `73963d5137969e18` | wfs | complete above E-PRTR thresholds |
    | Groundwater protection areas (RIVM) | `3405c2be84260997` | wfs | complete |
    | Drinking water abstraction areas, waterwingebieden (RIVM) | `b668c500d2cd403f` | wfs | complete |
    | Bore-free zones (RIVM) | `5f87eb3c3010bb00` | wfs | complete |
    | Former landfills, Zeeland | `b822efc24a0a7512` | wfs | **partial** (one province) |
    | Former landfills closed before 1996, Noord-Holland (NAVOS) | `56b77c065cb619e9` | arcgis-mapserver | **partial** (one province) |

    The RIVM water zones are the Dutch counterpart of source protection zones: waterwingebied about SPZ 1,
    grondwaterbeschermingsgebied SPZ 2/3; the bore-free zones restrict drilling below a depth (piling, ground source
    heat). RIVM releases: one row per site, pollutant and medium (`mediumcode` AIR or WATER), so count sites by
    `nationalid`. WKPB: a decision says serious contamination was found, not its state today.
  - **Australia, 9 services and 1 hosted file** (keyword `au-pollution-pack`, wave `spike-aupollution`; NPI in
    `spike-files`):

    | Record | Id | nation | Completeness | Licence |
    |---|---|---|---|---|
    | Priority Sites Register, points (EPA Victoria) | `ecfa7155cd9c6baf` | Victoria | complete (sites under a current notice) | CC BY 4.0 |
    | Priority Sites Register, areas | `ef7d25de438c6e16` | Victoria | **partial** | CC BY 4.0 |
    | Contaminated land notified to the EPA (s60) | `72bdef1614fc2fda` | New South Wales | complete (notified sites only) | CC BY |
    | Contaminated land record of notices (CLM Act register) | `7c8ed69c4821d0ef` | New South Wales | complete | CC BY |
    | Environment protection licences | `dda78b96ce8f48f7` | New South Wales | complete | **not stated** |
    | Environmental authority locations | `0ae1001313dcb65a` | Queensland | complete | CC BY 4.0 |
    | EPA regulated sites (the LIST) | `36077cbc2b19b3af` | Tasmania | complete (EPA-regulated) | **not specified** |
    | Waste management facilities (Geoscience Australia) | `3e2cf0ee7b684466` | Australia | complete | CC BY 4.0 |
    | Mine waste (Geoscience Australia) | `7d565ad35e8e82b5` | Australia | **partial** | CC BY 4.0 |
    | National Pollutant Inventory facilities (hosted copy, 8,140) | `22b2d6f7fc349934` | Australia | complete | CC BY 4.0 |

    **Personal data:** NSW `Owner`/`Occupier` and `AcountablePartyName`, Queensland `primary_holder`, Tasmania
    `CLIENT_NAME` can name private individuals (`terms` says leave them out). The NPI copy leaves out business names,
    ABN, street address and website.
  - **Live check (mcp-ask, 25 Nov 22:48 UTC, after the deploy):** all 17 NL and AU records returned features for a small
    box at a known place in 0.2-3.5 s (Utrecht, Rotterdam, Overijssel, Zeeland, IJmuiden; Melbourne, Sydney, Brisbane,
    Hobart, Perth, the Pilbara, Newcastle NSW), through the protocol listed. The WKPB record (OGC API, `grondslag_code=WBA`)
    returned 17 decisions near Utrecht. Regressions: US UST and SEPA unchanged. `find_datasets` finds the new records by
    concept (Rotterdam `pollution-source`, Sydney `contaminated-land`). The deploy's smoke test passed; mcp-check wasn't run separately.
  - **Worker change 1: `ogc-api-features` endpoints.** `fetch_features` reads OGC API Features collections
    (`<collection>/items?bbox=...&limit=...`, CRS84 by default). `endpoints[].info.query` is a fixed filter the
    Worker always adds (the WKPB record: `grondslag_code=WBA`). `text` is filtered after the fetch, as for WFS; `where`
    doesn't apply. `get_dataset` gives a `query_url` template.
  - **Worker change 2: WFS answers in a projected CRS now fail instead of returning.** PDOK's MapServer WFS ignores
    the requested CRS and answers in Dutch RD metres; before 25 Nov such features came back with metre coordinates. Now
    the attempt fails with "the server answered in a projected CRS" (and the next endpoint, if any, is tried). This
    can only turn wrong answers into errors.
  - **Open licences given as URLs (publish-time fix).** `open_licence` now reads `creativecommons.org/...` URLs and
    similar (14,432 more datasets open, mostly AU, NZ, NL), and NC or ND licences no longer count as open (296).
  - **Gaps (report as "not checked"):** EU industrial emissions register (EEA's servers didn't answer GitHub on
    25 Nov); NL Bodemloket (no open service), BRO soil decisions and investigations (WMS only), REV hazardous
    installations (PDOK's copy has latitude and longitude swapped); WA contaminated sites (custom licence, personal use),
    Queensland's EMR/CLR (not published), Defence PFAS areas (PDF maps); US state cleanup lists; UK past land use (BGS
    artificial ground: licence statements conflict) and EA aquifer designations (no official service found).
- (25 Nov, **hosted OpenStreetMap copy: the atlas takes over**; Tobler's `docs/atlas-requests.md`, 25 Nov) New section
  above, "Hosted OpenStreetMap copy": the layout and manifest format as Tobler's own build made them, unchanged, plus
  one optional field (`files.<group>.parquet`). The build now lives in the atlas (`osm/`, workflow `osm`), with the same
  Geofabrik extracts and tags; `osm/check_spec.py` stops a build if Tobler's `catalogue/osm-snapshot.json` kinds, groups,
  keep_tags or version no longer match the atlas's copy (`osm/spec.json`), so ask for new kinds here first. Tested:
  Tobler's 17 `osmsnapshot` tests pass on fixtures rebuilt with the atlas's scripts. **Status:** dry builds only until Rob
  agrees the switch; Tobler's workflow is still the one publishing. Then the Tobler chat retires `osm-extracts.yml`.

- (24 Nov evening, **England's current pollution, storm overflows, England Peat Map**) Additive. Same fields as the UK
  packs (`nation`, `completeness`, `completeness_note` in endpoint details).
  - **3 hosted EA files** (wave `spike-files`; `vocab/files/ea-*.yaml`), fetched like the GEM and JNCC files
    (`fetch_features` reads the 1° tiles near the area; `where` isn't supported on hosted files):

    | Record | Id | Features |
    |---|---|---|
    | Industrial installation permits, England | `e96296234c630eca` | 6,333 (in force and ended; superseded versions left out) |
    | Waste site permits, England | `81ad43b046380b3d` | 19,092 (in force and ended) |
    | Serious pollution incidents (Category 1 and 2), England, 2001 to date | `d4e38afd394a1bf4` | 17,507 |

    Status fields: `Status` (Effective = in force) on installations, `STAT_SDESC` (Issued = in force) on waste sites;
    activity in `primary_activity` / `activities` and `licence_type`. Incidents: `EIL_WATER`, `EIL_LAND`, `EIL_AIR`
    (Category 1 to 4), `pollutant_types`, `pollutants`, `NOT_DATE`. **Licence:** EA Conditional Licence, `open_licence`
    false, accepted by Rob for screening (in `terms`). **Operator and holder names, contacts and street addresses are
    not in the copy** (some are private individuals). Refreshed monthly (3rd of the month); `details.data_date` is the
    download day. Say on a report that an incident near a site doesn't mean its owner caused it.
  - **13 curated records** (wave `spike-ukwaterpeat`, `vocab/seeds/uk-water-peat.yaml`; keyword `uk-water-peat-pack`):

    | Record | Id | Completeness |
    |---|---|---|
    | Storm overflows live: Anglian `590f8c58e1f154eb`, Wessex `44d4446b579eae51`, Severn Trent `ba844827cc3cfa78`, Yorkshire `834984471176a754`, South West `59dc11dc3b75f3ee`, United Utilities `69c7a58eed102b4f`, Northumbrian `8b2942f395985f0c`, Thames `4ae36af79367ade1` | | **partial** (each company's own area; no live layer for Southern or Welsh Water) |
    | Storm overflow spills in 2025, England and Wales (annual returns, all 11 companies) | `4123e7d7391d4cbd` | complete for 2025 |
    | Storm overflows live, Scottish Water (Rivers Trust copy, **not open**) | `e80013b64da35b0d` | complete for monitored overflows |
    | Peaty soil extent, England | `9c44057149e34495` | complete (modelled) |
    | Peat presence and depth observations, England | `202e4d558bbf7718` | **partial** (where surveyed) |
    | Peatland restoration register, England | `3a350525aee8b4cc` | **partial** (national schemes) |

    Live storm overflow `Status`: 1 discharging now, 0 not, -1 monitor offline (South West Water's fields are lower case:
    `status`). For "how often does it spill", use the annual returns' `countedSpills` and `totalDurationAllSpillsHrs`.
    Licences: water companies CC BY 4.0, annual returns and peat OGL. `terms` on the peat observations: leave out
    `surveyor` (names people).
  - **Speed, live 24 Nov:** 0.3-1.7 s for all of these except **peaty soil extent: ~20 s** (Natural England has
    dissolved it into very large polygons, up to ~550 km² each). Give it its own time budget, and treat a timeout as
    "not checked".
- (24 Nov afternoon, **US done**) **US contamination screening: EPA's national layers.** Additive. Same fields as the UK
  packs: `details.nation` ("United States"), `completeness`, `completeness_note`.
  - **10 new records** (wave `spike-uscontamination`, `vocab/seeds/us-contamination.yaml`), ids fixed; keyword
    `us-contamination-pack`. All public domain (`open_licence` true), attribution "U.S. Environmental Protection Agency".

    | Topic | Record | Completeness |
    |---|---|---|
    | Superfund NPL boundaries (polygons) | `5e0e98fb5909b1e1` | complete (EPA's federal list) |
    | Superfund NPL sites with status (points) | `c38ed5a534806b6f` | complete |
    | All Superfund sites, NPL and non-NPL (SEMS) | `a1a721163c4fb225` | complete |
    | Brownfields with EPA grant funding (ACRES) | `85b4bdc7c49e5055` | **partial**: only EPA-funded properties |
    | RCRA corrective action boundaries | `8427fb0a7235a865` | **partial**: only EPA Regions 1, 3, 4, 7, 10 (no Texas, California, Great Lakes, Southwest) |
    | Toxics Release Inventory facilities | `287038202610ca08` | complete (above the TRI thresholds) |
    | Air emission sources (ICIS-Air) | `41198ffb356b4b40` | **partial**: many minor sources are state-only |
    | Major water discharge permits (NPDES major) | `33493d9c2306128a` | complete |
    | All water discharge permits (NPDES, 1.9M points) | `85a67d0fcb04bf97` | complete; small boxes only |
    | Hazardous waste treatment, storage, disposal (RCRA TSD) | `07c5b1364a229296` | complete |

  - **How to read them.** "Complete" here means complete for EPA's federal programme. State cleanup sites aren't in any
    of these, so say "none in EPA's national records", not "none". NPL status: `Status` (NPL Site, Deleted NPL Site,
    Proposed NPL Site) on the points; `NPL_STATUS_CODE` (F, D, P, N, R...) on the boundaries. SEMS: `INTEREST_TYPE`
    SUPERFUND NPL or SUPERFUND (NON-NPL); a non-NPL record means EPA looked at the site, not that it is contaminated.
    Air: `where: "INTEREST_TYPE='AIR MAJOR'"` for large sources. FRS points carry `ACCURACY_VALUE` and `FAC_URL`.
  - **Personal data:** the RCRA boundaries carry facility contact names, emails and phones; `terms` says leave them out.
  - **Not curated:** EPA's 900k RCRA hazardous waste handlers (too broad for a screen), Cleanups in My Community
    (overlaps these), state lists (`concept: "contaminated-land"`, partial). The crawled EPA copies of some of these
    still exist under other ids; use these.
- (24 Nov afternoon, **step 2 done for Scotland, Wales and NI; England waits on Rob**) **UK contamination screening:
  current pollution.** Additive. Same fields as step 1 (`nation`, `completeness`, `completeness_note` in endpoint details).
  - **6 new records** (wave `spike-ukpollution`, `vocab/seeds/uk-pollution.yaml`), ids fixed; keyword `uk-pollution-pack`.

    | Topic | England | Wales | Scotland | Northern Ireland |
    |---|---|---|---|---|
    | Permitted sites | (download only: see gaps) | installations `44f83dc4a6a75e38`, waste sites `2301597b68920a17` (NRW) | all granted authorisations `b32daeca2c368112` (SEPA) | trade discharge consents `2abb7782c0d51447` (DAERA) |
    | Pollution incidents | (download only) | (download only) | (none found) | confirmed incidents per 1 km square, 2011-2024, `ca262452381e06c6` (DAERA) |
    | Past land use (step 1 gap) | – | – | – | Historical Land Use Database `ecea8189ad7c042f` (NIEA, ~14,600 sites) |

  - **How to read them.** SEPA: 120k points, mostly small water registrations (septic tanks); for pollution sources use
    `where: "regulatory_area IN ('Industrial Activities','Waste','Radioactive Substances')"` or filter on
    `authorisation_level` (PPC Part A, PPC Part B, Waste Management Licence...). NRW installations: `Primary_activity_desc_en`;
    NRW waste: `Operational_status` (Operational, Closed, Pre-Operational). DAERA incidents: only squares with an incident are
    in the layer, so a square that isn't there had none confirmed; `totals`, per-year `y2011`...`y2024`, source and severity
    fields. DAERA consents: `app_status` includes revoked and historic consents (`cons_type` "Trade (Historic)"), so filter
    on it. NI land use: `Descriptio` is the past use, `DBID` the source list; a list of past uses, not of contamination.
  - **Licences.** Open (OGL): SEPA, DAERA incidents, NI land use. Not open: NRW's permits (NRW licence only, like its
    landfill), DAERA consents (no licence stated). **Personal data:** SEPA's `authorisation_holder` and NRW's `Operator`
    include private individuals; `terms` says leave them out.
  - **Licence decisions (Rob, 24 Nov):** radon `3f1f871836efd2da` is now `open_licence` true (accepted as OGL). EA landfill
    (`3a4c49302d01deb3`, `7c9fa9e8c48a162a`) stays `open_licence` false, because the Conditional Licence isn't an open
    licence, but its `terms` now say it's accepted for screening use on those terms (site names and dates, no personal
    fields; re-read by Nov 2027).
  - **Speed, live 24 Nov:** 0.4-1.1 s per fetch_features.
  - **Gaps (report as "not checked"):** England's permits, pollution incidents and Pollution Inventory exist only as
    Environment Agency ZIP downloads, not services (the Pollution Inventory's licence allows internal use only, so it
    won't be added); SEPA's Pollutant Release Inventory is a 2018 shapefile only; NRW's pollution incidents are a download;
    Scotland has no incident layer; Defra's national AQMA map needs a token, so AQMAs come only from councils that publish
    their own (`concept: "air-quality-area"`, partial). Wales's permit layers were last edited December 2023.
- (24 Nov, Tobler reply `claude/contamination-tobler-reply.md`, **step 1 done**) **UK contamination screening:
  old sources and receptors.** Additive. Step 2 (current pollution: permits, release inventories, incidents, AQMAs)
  comes next.
  - **16 new records** (wave `spike-ukground`, `vocab/seeds/uk-ground.yaml`), ids fixed; keyword `uk-ground-pack` lists
    them all.

    | Topic | England | Wales | Scotland | Northern Ireland |
    |---|---|---|---|---|
    | Historic landfill | `3a4c49302d01deb3` EA | `69871d2785dc1d1b` NRW | (no national layer) | (none found) |
    | Authorised landfill | `7c9fa9e8c48a162a` EA | `98ddbba3cb0b50f8` NRW | (SEPA permits: step 2) | (none found) |
    | Coal mining risk | `ec38ddbef814026b` high risk, `73e7225df3f929e7` low risk (Mining Remediation Authority, GB-wide) | same | same | (not covered) |
    | Closed mining waste | `7719defbb5b780ef` EA | `4f4d8e01d0678a76` NRW | – | – |
    | Source protection zones | `6c3e0babf56f294e` EA | `5d4037034edc4d37` NRW | (none in this form) | (none in this form) |
    | Radon | `3f1f871836efd2da` UKHSA, whole UK and Isle of Man | | | |
    | Council records (**partial**) | Derby `5ef41092de2010de`, Lambeth `164c454dced356b7` and landfill `ac1475ee668c32b4`, Sheffield register `8d25d1f7b39def53` | – | Clackmannanshire `e310e4158da08197` | – |

  - **New field on every curated UK record (85: these 16 plus the 69 of 22-23 Nov):** `get_dataset`
    `endpoints[].details.nation` (England, Scotland, Wales, Northern Ireland, "England, Scotland, Wales", UK),
    `details.completeness` (`complete` or `partial`) and `details.completeness_note`. **This is what Tobler's reply called
    "coverage".** It's named completeness because dataset details already have `coverage`, which means extent size
    (local, regional, national...). `complete`: an empty answer means none in that nation. `partial`: silence never means
    none. Partial today: the 5 council layers, and England's post-1988 ALC (surveyed sites only).
  - **Class values, read live 24 Nov** (also in `details.class_values` where listed):
    - EA SPZ `number`: 1 (2,478), 1c (217), 2 (1,370), 2c (200), 3 (403), 3c (2), 4 (16). "c" = confined aquifer
      (subsurface activity only); 4 = zone of special interest. NRW SPZ `NUMBER`: 1, 2, 3 (integers).
    - Radon `CLASS_MAX` 1-6 per 1 km square: 1 under 1% of homes at or above the Action Level; 2 = 1-3%; 3 = 3-5%;
      4 = 5-10%; 5 = 10-30%; 6 = over 30%. `Advice` says "Radon measurement is advised" from class 2. Not for basements.
    - Coal mining `FEATURE_TY`: one value per layer ("Development High Risk Area - Subject to Change"); presence is the
      answer. Outside both layers: no recorded coal mining risk (coal only; metal mines and other workings aren't in it).
    - EA authorised landfill `status`: Effective, Issued, Closure, Expired, Expired (Inactive), Part Suspended.
      EA historic landfill `inert`: Yes (11,107), Y (2), blank (8,697).
  - **Licences, verbatim with where they were read.** Open: coal high risk area (OGL), both SPZ layers (OGL), NRW closed
    mining waste (OGL). **Not open, each for a reason:**
    - **EA landfill (both):** Environment Agency Conditional Licence. It allows commercial use, but this dataset's terms limit
      it to one year at a time and the data holds personal data (licence holders' names and addresses: `lic_hold`,
      `licholdadd`, `lic_name`). Show site names and dates; leave the personal fields out (`terms` says so).
    - **NRW landfill (both):** NRW says on data.gov.uk that it doesn't grant re-use of the full dataset (a redacted version
      under an NRW licence). NRW's ArcGIS item says OGL for historic landfill; they disagree, so not open.
    - **Radon:** unsettled. UKHSA's current item states no licence, its 2015 copy says OGL, and the underlying BGS data is
      under BGS's own licence. **Superseded the same afternoon: Rob accepted it as OGL, so it is now open.**
    - **Coal low risk area, EA closed mining waste:** no licence stated.
    - **Council layers:** no licence stated; Sheffield's is the OS INSPIRE end user licence.
  - **Speed, live 24 Nov:** 0.3-5.8 s per fetch_features (Lambeth and the coal low risk area slowest). Clackmannanshire's server takes ~20 s; radon has 254k squares
    (keep boxes small).
  - **Gaps (report as "not checked"):** no national historic landfill or contaminated-land layer for Scotland or Northern
    Ireland; no source protection zones in Scotland or NI in this form; NI has no coal mining risk layer; Carlisle publishes
    a layer but refuses the atlas's checks; York's register layer holds only a "test data" placeholder, so it was left out; most councils publish nothing. Historic land use (old maps) is not open data.
  - **New concepts** (all datasets re-tagged where relevant, 24 Nov): `contaminated-land`, `landfill`, `mining-legacy`,
    `groundwater-protection`, `pollution-source`, `air-quality-area`. `brownfield` now means land registers only; `waste`,
    `water-quality` and `air-quality` are narrower. `find_datasets` with `concept: "contaminated-land"` is the way to find
    council and state records anywhere.

- (23 Nov, Tobler request, **done**, live 23 Nov 23:55 UTC) **The UK pack, broadened: landscape, heritage, peat, farmland
  quality, flood zones and the SSSI Impact Risk Zones.** All additive (one additive field, `type_name`, below).
  - **45 new records** (wave `spike-ukpack`, `vocab/seeds/uk-pack.yaml`), each on the designating or publishing body's own
    service, ids fixed. Their keywords include `uk-screening-pack`, so `find_datasets` with `text: "uk-screening-pack"` and
    a UK box lists all 45 (checked live).

    | Topic | England | Scotland | Wales | Northern Ireland |
    |---|---|---|---|---|
    | National Parks | `e6b26569ae936cbc` | `2c64c45082dde4d4` Cairngorms, `31c64df372cb3cc8` Loch Lomond & Trossachs | `b92f5c5c3588e51d` | (none exist) |
    | National Landscapes (AONBs) / NSAs | `516acf7fb62329d4` | `cab9ecdbc9a0d348` NSAs | `c36dc458130de6ad` | `e592ebe2d66ea421` AONBs |
    | Other landscape | | `e3aaad523213b9e5` Wild Land Areas | `59dcdad44dc244ad` Special Landscape Areas (local plans, collated by NRW); `f4a9ac905085b8bb` Registered Historic Landscapes | |
    | Listed buildings | `983f6d4fe0ad19b7` | `11286ed717adf1b6` | `80195c0f4b64266b` | `f88428f3ab779e89` (filter, see below) |
    | Scheduled monuments | `3ab45d9b3f6c7b62` | `a6136b469d7f05be` | `2a620f0931d8f136` | `bd19212dd9c5657b` scheduled zones |
    | Parks and gardens | `cb837def8797354a` | `34e3e976f1938536` Inventory GDL | `72b425ef6d5c8d27` | `950ab4ea78ffb5d6` |
    | Battlefields | `eeddb3a335fe89ac` | `f4cbbfd5efdb9163` Inventory | (no layer found) | `94d72c520a2f4a38` (not statutory) |
    | World Heritage Sites | `88dd85f584df67eb` | `0d622d81aa3431a4` | `4af8b44459c04866` | `916bd027a2130550` |
    | Peat | | `c083949b58058a10` Carbon and Peatland 2016 (**not open**, see below) | | |
    | Farmland quality | `13092572fa28c747` provisional ALC; `5e7c583217c03078` post-1988 ALC | `339b7b656d0df917` LCA 1:250k (**licence not OGL**) | `ad19381cfa5083b1` predictive ALC v2 | (none found) |
    | Flood zones | `5ffe9c81924b8082` FZ2 and FZ3, rivers and sea | SEPA: river `f267f1d11983d686` medium, `e65fa9c5834c9d96` low; coastal `b998a526249919d6` medium, `53dde745af4ecbd8` low; surface water `874a454456a0df96` medium | NRW Flood Map for Planning: rivers `9474dd68603a995c`, sea `56805a5239c6052a`, surface water `75b9c6058f651588` | (none found) |
    | SSSI Impact Risk Zones | `05ca97cc51458e33` | | | |

  - **`get_dataset` endpoint details** (`endpoints[].details`) say which field to read: `name_field`, `code_field`,
    `link_field`, and per topic `grade_field` (listed buildings, parks and gardens, ALC), `zone_field` (EA: `flood_zone` FZ2/FZ3;
    NRW: `risk` "Flood Zone 2"/"Flood Zone 3"), `likelihood_field` (SEPA: `BAND_DESC`), `class_field` (Carbon and Peatland:
    `IMPORTANCE`, classes 1 and 2 nationally important; Hutton: `LCCODE`, 1-7). NI listed buildings: the layer is the whole
    Historic Buildings Record; listed ones have `CurrentGra` in `listed_values` (A, B+, B, B1, B2); "Record Only" and "Delisted"
    aren't listed. Wales predictive ALC: `predictive` is 1, 2, 3a, 3b, 4, 5, NA or U.
  - **SSSI Impact Risk Zones, decoded.** `details.irzcode` points to `vocab/sssi_irz_codes.json` (raw URL) and
    `docs/sssi-irz-codes.md`. The 13 digits are, in order: all consultations, infrastructure, wind and solar, minerals/oil/gas,
    rural non-residential, residential, rural residential, air pollution, combustion, waste, composting, discharges, water
    supply. 0 = no consultation for that category; any other digit selects a threshold text (verbatim from Natural England's
    checker). First digit 1 = all applications, 2 = all but householder; all zeros = none. All 208,189 zones decode.
  - **Licences, verbatim, with attribution** in `licence` and `attribution` (`vocab/licence_overrides.yaml` says where each was
    read). All OGL except: **Carbon and Peatland 2016** is under the UK **Non-Commercial** Government Licence (`open_licence`
    false); **Hutton's LCA** is under the James Hutton Institute Open Data Licence, whose terms we haven't read (`open_licence`
    false until someone does). Historic England's wording comes from its ArcGIS item ("Released under OGL", plus its Open Data
    Hub terms, whose page refuses bots). The EA's own attribution line wasn't readable (script-only page).
  - **New additive field: `type_name`.** A curated WFS record (Cadw, Welsh Government, NRW flood zones, EA flood zones) names
    its feature type in `details.type_name`; its `layer` is `<record id>:0`. `fetch_features` and `usage.query_url` use it.
  - **Speed, live 23 Nov (mcp-ask, one box per record where it should find something, limit 5):** all 45 returned features,
    0.2-1.8 s, except the IRZ (4.4 s, Leeds). Big layers, keep boxes small: SEPA surface water (8.2M polygons), NRW surface water
    (2.3M), Carbon and Peatland (440k), HE listed buildings (380k), Welsh ALC (255k), IRZ (208k). HES and Hutton can't page
    (up to 10,000 and 1,000 features per query); Hutton was ~20 s in an earlier direct test.
  - **Ranking, not changed:** in a plain concept search older crawled copies rank first (near Stonehenge the HE records come
    below Wiltshire's and HE's other layers). Use the ids. Crawled copies with other ids also exist for HES scheduled monuments
    (`25ffbbeec3836e1a`), SEPA river medium (`ce6e59e44174bf68`) and Hutton LCA (`bd18c4d31d168bf4`): prefer the new ids.
  - **Not found or not added (gaps to report as "not checked"):** Dark Sky Parks (no national layer; only council local-plan
    copies, e.g. Galloway Forest in D&G's LDP2, Northumberland's local plan); Scotland's Local Landscape Areas (on the
    Improvement Service's Spatial Hub, not checked); England's local landscape designations (council by council); Cadw's
    battlefields list (no layer found); Northern Ireland flood maps (DfI; only a DfC "premium" copy found) and farmland
    classification (none). Available but not asked for, so not added: England Peat Map (Natural England), Wales unified peat
    map (DataMapWales), HES listed-building outlines (746), Cadw WHS essential settings and significant views.

- (22 Nov, Tobler requests, **done**, live 22 Nov evening) **UK protected sites as fixed records, project outlines, and fixes.**
  All additive except the concept and publisher-type changes marked below.
  - **25 new records**, one per designation and nation, pointing at the designating body's own feature service (JNCC's
    offshore set is hosted by the atlas as tiles, because JNCC's OGC server doesn't answer cloud runners). Ids are fixed:

    | Nation | SAC | SPA | Ramsar | SSSI/ASSI | Marine | Ancient woodland | Other |
    |---|---|---|---|---|---|---|---|
    | UK offshore (JNCC) | | | | | `1d6371b702df0abc` SAC, SPA, MCZ, NCMPA, HPMA beyond 12 nm | | |
    | England (Natural England) | `a9cad137cd6e2466` | `8b28077c10e3e057` | `fc67624f3bd09663` | `0c53cecc65701f0c` | `2470b667af95db9c` MCZ | `4d20427c9827e672` | `f7fd85401cdf700f` priority habitats |
    | Scotland (NatureScot) | `7d382e1686a08bff` | `b10cb9d7a2892f7f` | `b2f1c178d39c0d0e` | `c6e90f0435ff9097` | `f682edebaabd1b8b` NCMPA inshore | `83edcb984cbc578d` | |
    | Wales (NRW) | `f1f2acb0cb971df9` | `0f71127c51a2172c` | `a6fa6c34e1ffe4c1` | `0761e0de1e55f269` | `10f54cd67c434aa8` MCZ | `dae5eef189e09f22` | |
    | Northern Ireland (DAERA) | `da17adda6e50b6da` | `7571a1f57be683da` | `a13d205bd42efeb8` | `e4d3902ce86a9334` ASSI | `6f8ffc3a4d831d53` all NI MPAs | | |

    Their keywords include `uk-statutory-designation`, so `find_datasets` with `text: "uk statutory designation"` lists
    them; concepts come from tagging as usual (protected-area, plus habitat, wetland, woodland or marine-activity).
  - **Licences and attribution, verbatim:** all are OGL v3.0 (checked). `get_dataset` gives each publisher's attribution
    statement in `attribution` (JNCC also `terms`); `vocab/licence_overrides.yaml` says where each was read. NRW's and
    DAERA's ArcGIS items carry thin licence text, so theirs come from DataMapWales and Open Data NI.
  - **New `get_dataset` details on these endpoints** (`endpoints[].details`): `name_field`, `code_field` (JNCC also
    `designation_field`: `SITE_STATU`), `data_date` and `data_date_source` (the data's own last edit, not our check).
  - **Overlaps to know:** sites straddling 12 nm are in JNCC's set and the country's; Dee and Severn estuary sites in
    both England's and Wales's. NatureScot's layers have one row per polygon part (Tobler already joins pieces).
  - **Natura 2000 and the UK, confirmed:** EMODnet's copy of the EEA Natura 2000 polygons (`2edf9cd303464f05`) has no UK
    sites (Dogger Bank returns only the Dutch Doggersbank; a Welsh/English box returns none). The EEA's centroid layer
    (`03094468579f7159`) still lists 924 UK sites, but from a 2013 release. Don't use either for UK sites.
  - **`fetch_features`, additive:** an ArcGIS layer whose page is smaller than `limit` (Natural England's MCZs send 3 a
    page) is now read page by page in parallel up to the limit; `pages_read` says how many pages when more than one.
    A WFS gets one 15 s wait (was two of 25 s: EMODnet Seabed Habitats' point layers failed after ~52 s); the error now
    says "timed out after 15 s". ArcGIS requests still wait 25 s. Hosted-file tiles retry once and a failed read is no longer
    cached for an hour (the likely cause of GEM's "tile 0_0 unreadable" on 18 Nov).
  - **Changed concepts (hand-set at publish time, `vocab/concept_overrides.yaml`):** 38 NSTA seismic survey layers
    are now `geology` only (were `oil-gas`), so "offshore platform" searches by `oil-gas` stop picking them. Licensing
    round prospects and areas stay `oil-gas`. Wreck layers (UKHO via EMODnet `d266bb32a493da90`, EMODnet heritage
    wrecks, NOAA, Historic England protected wrecks and others, 25 in all) are `heritage-site` and `shipping` (were
    mostly `seabed-habitat`).
  - **Changed publisher type:** The Crown Estate's layers (21) are `public-body` (were `business`), so they rank with
    other authorities; Crown Estate Scotland was already `regional-gov`. (`vocab/publisher_type_overrides.yaml`.)
  - **Speed, live 22 Nov (mcp-check, one box per record inside its nation, limit 50):** 0.2-3.1 s for 23 of the 25.
    JNCC at Dogger Bank 0.4 s (Dogger Bank and Southern North Sea SACs). Natural England's MCZs: 47 in 1.1 s over 16
    pages. **Slow: England's priority habitats** (818k polygons on Natural England's ArcGIS Online) took 1.4-20 s in
    direct tests and once timed out; keep boxes small and treat a timeout as "not checked".
  - **Ranking, not changed:** in a plain `protected-area` search at an offshore point these records come well down the
    list (Dogger Bank: places 58-75 of 188), behind England-wide land layers whose bounding boxes reach the North Sea.
    Use the ids above for the baseline rather than relying on search order.
  - **Project outlines (20 Nov request):** new hosted record **`03cc52745432ee74`**, the Planning Inspectorate's NSIP
    site boundaries from planning.data.gov.uk (285 projects with a location, OGL v3.0, attribution "© Crown copyright
    and database right 2026"). `details`: `name_field` name, `code_field` reference (EN010151…), `status_field`
    infrastructure-project-decision (pre-application, examination, decision, post-decision, withdrawn…), `type_field`,
    `link_field` documentation-url. A copy of 22 Nov: refreshed by hand (the source updates daily). NatureScot's Onshore
    Windfarm Proposals (`a0484a5671248c7a`) already ranks first for `power-plant` in Kintyre; its data predate Sept
    2024, which is why Cnoc Buidhe isn't in it. No GIS layer of Scottish Section 36 applications was found (the Energy
    Consents portal publishes cases, not boundaries); Wales's DNS not checked yet.
  - **Ids of hosted and curated records are now fixed** (they had followed whichever endpoint passed its check). On
    22 Nov a rerun gave the 18 GEM trackers other ids (e.g. extraction `97dd06297d3a4f43` instead of
    `11650fec8b9d8e5f`) for at most 15 minutes (about 20:35-20:50 UTC); they are back (checked live 20:55), and won't
    move again.
  - Already working, checked live 22 Nov: HES Scheduled Monuments `25ffbbeec3836e1a` (50 near Linlithgow, 2.2 s) and
    Hutton land capability `bd18c4d31d168bf4` (50, 3.5 s), since the 19 Nov no-paging fix; GEM extraction "Bonga" (3, 0.4 s).

- (20 Nov, Tobler request, **done**, live 08:00 UTC) **Land elevation at a point, national and global.** All additive; builds
  on `sample` from the depth request below.
  - **New `details.sample.method` values:** `api` (a point-height service: `sample_url` plus `value_path`, a JSON
    pointer such as `/elevations/0`) and `cog` (a cloud-optimised GeoTIFF: `use.file_url` names the file for a point,
    `details.sample.how` says how to fill it, then read the pixel). `identify` can now also be a MapServer identify
    (Geoscience Australia), with `value_path` saying where the number is.
  - **Any `sample` may carry its own templates** (`sample_url`, `file_url`). Placeholders the caller fills:
    `{lon}` `{lat}` and `{west}` `{south}` `{east}` `{north}` (WGS84, box half-size `box_deg`, default 0.001);
    `{x}` `{y}` and `{xmin}` `{ymin}` `{xmax}` `{ymax}` in `sample.crs` (box half-size `box_m`). Some services need
    a national grid (Swiss LV95, Dutch RD, UTM): the `crs` says which.
  - **`sample.browser: false`** marks a source a web page can't read directly (no CORS): fetch through a server.
  - **New records** (concept `elevation`): Scotland's 50 cm national lidar (COG) and one record per Scottish lidar
    survey (18, WMS feature-info); Copernicus GLO-30
    (COG on AWS, surface model, server-side only); France (IGN API), Japan (GSI API), Switzerland (swisstopo API),
    Spain (IGN 5 m WCS), Norway (Kartverket WCS), North Rhine-Westphalia (1 m WCS), Canada (NRCan HRDEM WCS),
    Netherlands (AHN feature-info), Australia (GA 5 m lidar and 1 second, MapServer identify).
  - **England's EA lidar WMS** and **Scotland's lidar WMS** layers now have `sample` (feature-info, metres).
  - Records whose host refuses GitHub's runners (Geoscience Australia) are checked by hand and show `unchecked`.
  - **`sample.nodata`** gives a service's no-data answer where it isn't empty: France's API answers -99999 outside
    its data, Scotland's surveys -9999 (or -999) outside the flown area. Treat these as "no value", not a height.
  - Live check (mcp-check, 20 Nov 08:13 UTC), heights read through the server's templates: Paris 34.83 m (IGN),
    Tokyo 3.6 m (GSI), Bern 553.8 m (swisstopo), Madrid 648 m (IGN Spain), Oslo 4.90 m (Kartverket), Cologne
    46.51 m (NRW), Ottawa 71.0 m (NRCan), Sydney 20.9 m (GA 5 m), Skye 121.7 m (Scotland 50 cm COG; 121.5 m by its
    WMS), Edinburgh 86.1 m (Scotland lidar phase 5), London 9.54 m (EA), Washington 18.4 m (3DEP). GLO-30 answered
    everywhere (read server-side). AHN gives nothing on buildings and water. CEDA's OPeNDAP refused repeated requests
    from GitHub (403) though single requests work: use the UNH image service for GEBCO in bulk.

- (19 Nov, Tobler request, **done**, live 20 Nov) **Values at a point: water depth and shipping density.** All additive.
  - **New capability `sample`**: the endpoint returns a number at a point, not a picture. `find_datasets` takes
    `capability: "sample"`. Picture-only services and vertically exaggerated ones (titles with 3.5x, 5x, 10x,
    "exaggeration", hillshade, colour ramps) never get it.
  - **`get_dataset` endpoints gain `details.sample`**, which says how to read the value:
    `method` (`identify`: ArcGIS ImageServer identify/getSamples; `feature-info`: WMS GetFeatureInfo as JSON, value
    in `field`; `opendap`: one grid cell by index; `lerc-tile`: ArcGIS tiled imagery, read the pixel from a LERC2D
    tile; `wcs`: GetCoverage of a tiny box, GeoTIFF), plus `value` (what the number is: `elevation`, `depth`,
    `density`, `class`, `measure`), `units` and `vertical_datum` where known. For `opendap` and `lerc-tile` it also
    gives the grid (origin, cell size, level) so the cell can be worked out. `use.sample_url` is a ready template
    with `{lon}` and `{lat}` (WGS84) for `identify` and `feature-info`.
  - **`get_dataset` gains `attribution`** (the publisher's attribution or citation line, verbatim) and **`terms`**
    (the publisher's terms of use, verbatim) where recorded. Both are omitted when we haven't recorded them.
  - **New records** (wave `spike-values`, concept `bathymetry` or `shipping`): GEBCO_2026 grid by OPeNDAP from CEDA
    (GEBCO's own distributor); GEBCO_2026 and its type-identifier grid as ImageServers at UNH CCOM; NOAA NCEI's DEM
    Global Mosaic; the World Bank/IMF Global Shipping Traffic Density (all vessels and five types, Esri-hosted tiles,
    CC BY 4.0).
  - **Licence fix:** EMODnet Bathymetry layers (ows.emodnet-bathymetry.eu) and EMODnet's vessel density coverages
    now carry CC BY 4.0 from EMODnet's terms, with EMODnet's attribution line. `open_licence` becomes true.
  - Ids already in the atlas don't change.
  - Live check (mcp-check, 20 Nov), values read through the server's own `sample_url`: off the Niger Delta (4.0N
    5.5E) GEBCO_2026 OPeNDAP -83 m (`dae2320fae0b26f0`), UNH image service -87 m (`9e5419ff6f330200`), NOAA mosaic
    -80 m (`962c2706d519ddd4`), GEBCO TID 40 (predicted, not measured; `77444d56f4682135`). Central North Sea: EMODnet
    DTM -87 m. Esri's own `gebco` copy said -140.5 m off the Niger Delta: prefer the GEBCO records. Shipping density
    ids: all vessels `a337942943e725dd`, commercial `2340ba1f3edf4c6d`, fishing `7ff33a9404410501`, oil and gas
    `7b04932bbcfb62ac`, passenger `11baa92a9a648e32`, leisure `26a0e614508f04e6`.
  - Watch `details.sample.value`: EMODnet's DTM 2016 and 2018 layers give depth as a positive number (`value:
    depth`); everything else in metres is `elevation`, negative below the datum.
  - Curated records' extents are set by hand, so they aren't flagged as overstated: `get_dataset` may show
    `extent_source: "curated"` (new value beside `declared` and `measured`).
  - A curated record whose host refuses crawlers in robots.txt (CEDA, Esri's tiled image services) shows its check
    as `unchecked`, not `fail`: we don't run automated checks there, and the record was checked by hand.

- (18 Nov, atlas change, **planned**, not yet live) **Publisher registry and trusted publishers**
  (`docs/publisher-registry-design.md`). When it ships, all additive except one:
  - `find_datasets` and `get_dataset` gain `publisher_id` (when matched), `trusted` (true/false) and, for data a
    partner hosts, `hosted_by` (e.g. Ordnance Survey data hosted by Esri UK). `find_datasets` gains `trusted_only`;
    trusted datasets get a small ranking boost.
  - **Changed text:** `publisher` shows the registry name when matched ("British Geological Survey" rather than
    "British Geological Survey (BGS)"); `get_dataset` keeps the crawled credit as `publisher_credit`.
  - New D1 columns, so one full reload (search keeps working during it).

- (18 Nov, atlas change, deployed ~14:38 UTC) **Spatial index for `find_datasets`.** Area and concept searches now read a quadtree cell
  key table instead of scanning the extent indexes: a 5 km search reads ~25k rows rather than ~270k (plus a count of
  as many again), and a concept search reads only that concept's datasets in the area (Gulf of Mexico oil-gas: ~1k
  rather than 264k). Details and measurements in `docs/decisions.md`. No input or output field changes. What can differ:
  - **Ranking sees every match** on area and concept searches, not only the 3,000 nearest in size, so the top results
    can change where an area holds more than 3,000 datasets (a city centre, a country-wide concept).
  - **`matches` is exact** on those searches (up to 20,000; above that `matches_capped`). On a large area without
    text or a concept that holds many datasets (the UK, the US, an ocean), results come from the 60,000 best-scored
    datasets world-wide, as before; `matches` then counts the ones in the area (typically a few thousand, not
    "10,000 capped"), with `matches_capped: true`.
  - `debug: true` reports `rows_read` for the whole search (all queries), plus `index`: `cells`, `rank` or `extent`.
  - `include_other_countries: true` and `text` searches use the same paths as before.

- (18 Nov) **Global Energy Monitor: 18 trackers as hosted datasets** (all CC BY 4.0, stated in each file; citation in
  every `fetch_features` `source`). Oil and gas extraction fields (outlines where mapped), gas pipelines and oil/NGL
  pipelines (routes, simplified to ~100 m), LNG terminals, oil and gas plants, coal plants, coal mines, coal
  terminals, wind, utility-scale solar, hydropower, geothermal, bioenergy, nuclear, iron and steel plants, cement
  plants, chemical plants, iron ore mines. Search with `text` "Global Energy Monitor" or the tracker name, or by
  concept (`pipeline`, `power-plant`, `oil-gas`, `mineral-extraction`, `port-airport`).
  - Hosted files are now **tiles**: the `geojson` endpoint URL ends in `index.json`, and `fetch_features` reads only
    the tiles near the area (all tiles for a `text` search; up to 40 nearest otherwise, with `matched_is_partial`).
  - **Left out:** solar rows sourced from TransitionZero (CC BY-NC 4.0, 18,732 rows); the integrated power tracker
    (repeats the individual trackers and carries the same non-commercial part); the methane emitters tracker (plumes
    are CC BY-NC-SA); coal mine boundaries (no licence stated); ownership, finance and LNG-carrier tables (not maps).
  - The extraction tracker keeps its id (11650fec8b9d8e5f). Field names are unchanged.

- (18 Nov) **Hosted download datasets: new endpoint protocol `geojson`.** Some sources only offer a download (Global
  Energy Monitor's trackers come as an .xlsx by request form). The atlas converts them (`atlas/files.py`) and hosts
  one GeoJSON at `…/data/f/<id>.geojson`; the dataset gets a `geojson` endpoint with `query` and `download`.
  `fetch_features` filters the file by area and `text` like any service, and adds `matched` (total in the area) and
  `source` (publisher, citation, licence, release). `where` isn't supported for these. Additive only. First one: GEM's
  Global Oil and Gas Extraction Tracker, once Rob has the March 2026 file.

- (18 Nov) **Tobler request: text search that holds up world-wide. Done** (deployed 18 Nov). `find_datasets`:
  - **`text`** now uses a full-text index (SQLite FTS5) over the **title, publisher, tags (concepts, ISO themes,
    keywords) and the first 300 characters of the description**. All words must match. Words of 4+ letters match as
    prefixes (`therm` finds thermal), and `"quoted phrases"` match exactly. AND, OR, NOT, NEAR and filler words
    (the, of, in, for) are ignored, and punctuation is dropped. Text that leaves no words is an error. Any area size
    works, up to the whole world.
  - **Large areas without text** (over 25 square degrees, roughly 5° by 5°: a region, a country or bigger): candidates are the
    best-scored datasets in the area rather than every one, so results are a good sample, not exhaustive. Add
    `text` or a `concept` to narrow it.
  - **Ranking:** text searches rank by relevance, then publisher authority (government and international bodies
    before local, academic, aggregators and businesses), then fit. Area searches rank by fit, then authority.
  - **Duplicates folded (new, on by default):** results with the same title and much the same extent (over half of
    the larger extent overlapping) are folded into the best-ranked one, listed in a new **`also_available_from`**
    field (`[{id, publisher, publisher_type}]`, up to 10). `fold_duplicates: false` turns it off.
  - **`matches`** now counts up to 10,000; above that, **`matches_capped: true`** is set. New field **`search`**
    says which path ran: `text`, `area` or `large-area`.
  - All field names Tobler uses are unchanged; the new ones are additive.

- (18 Nov) **Africa published, and national authorities pass without a description.** New wave `spike-africa`
  (8,688 passing datasets) added to `runs/published.txt`. It includes petroleum layers from ONHYM (Morocco), the
  Petroleum Authority of Uganda and ANPG (Angola), plus Mozambique's FNDS and WRI's Forest Atlas. Quality rule change
  (Rob's call): central-government and national public-body layers that answer and aren't junk now pass even with no
  description, and code-like or all-caps titles are tidied ("Petroleum agreements onshore"). Expect thinner
  `abstract` text on these. **A trial for Africa only** (country list in `atlas/quality.py`); other regions are
  unchanged until Rob decides.
  *Not available:* GNPC (Ghana), Kenya's State Department for Petroleum and ANPG's ArcGIS Online services need a login
  token. Additive only; no field changes.

- (17 Nov, night) **Tobler request: trusted global services, key-gated services, Esri copies. Design written, not
  built:** `docs/trusted-services-design.md`. Proposes, all additive: `licence_class` (open, open-inferred, esri-mla,
  restricted, stated, unknown) with `exclude_licence_class`; `trusted` and `trusted_only`; `source` and `copy_of` for
  Living Atlas copies, ranked after the publisher's own service; key-gated services (`access: "key"`, key held by the
  atlas Worker) starting with NASA FIRMS. Suggested order: licence class first. Waiting on Rob for the FIRMS key, the
  trusted list and the non-commercial question.
- (17 Nov, night) **Tobler request: EMODnet as feature services, with licences. Done, published ~22:45.** New wave
  `spike-emodnet` (`vocab/seeds/emodnet.yaml`), first in `runs/published.txt`: WFS and WMS of the EMODnet portals plus
  EMODnet's GeoNetwork (2,134 records). A layer's WFS and WMS on one server are one dataset, and `fetch_features`
  uses the WFS. Catalogue records join layers by server and layer name, so CC-BY 4.0 and descriptions come through.
  Human Activities: 251 passing, 156 fetchable as WFS, 178 with CC-BY 4.0. Examples: Heritage Ship Wrecks
  `ee41a8d58f1fe201`, UKHO worldwide wrecks `d266bb32a493da90` (3 wrecks at Rosebank), Pipelines `bb42a4c5b1c1508f`,
  Offshore Installations `a38e968b2ce8d36a`, Wind Farms (polygons) `f70f5adfc354d387`, Military Areas (polygons)
  `ff292558d2076043`, Dumped Munitions (polygons) `821bb9c912e8e65c`. Heritage Ship Wrecks has nothing east of
  Shetland; that's the data, not a fault.
  - **Ids changed:** the old WMS-only EMODnet records are replaced by these (datasets an earlier wave fully holds are
    dropped at publish). Fields unchanged.
  - **Not covered:** EMODnet Geology's and Physics' own servers refuse crawlers in robots.txt, so we don't crawl them
    directly (some Physics layers come in through catalogue links).
  - **"Prefer WFS over a WMS sibling" in general:** done wherever both are crawled, by the same grouping. Next step:
    probe `/wfs` beside known GeoServer WMS endpoints in future crawls, so siblings are found without seeding.
- (17 Nov, night) **Tobler request: mislabelled NSTA record (`bdb5d0a70436343e`). Done.** It wasn't only a title:
  the crawl had grouped NSTA's live service and its `_removed_` twin under one dataset, because they share a title
  and extent, and the removed one came first. Nine NSTA datasets were like this, including `29a134d61746d7dc`
  (pipeline linear, ED50). At publish time (`atlas/titles.py`), such datasets are now split: the original id keeps the
  live service, and the removed service becomes its own dataset with " – removed" in its title (for example
  `bdb5d0a70436343e` live, `16b89c1506aa0b84` removed; `29a134d61746d7dc` live, `d35c83cc47faa79b` removed). Where
  every endpoint is in a status-named service, the word is added to the title. Words: removed, decommissioned,
  abandoned, proposed, planned, superseded, obsolete, archived, expired, relinquished. **Not "historic"**: in
  service names it mostly means heritage (Historic Environment Scotland, Historic England), so it would mislabel
  live data. Also left out: "former" and "draft". *Contract effect:* new dataset ids appear for the split-off
  parts; existing ids keep working and now point at live data; field names are unchanged.
- (17 Nov, late evening) **Tobler request: `fetch_features` "No dataset with id". Done 21:15** (see the outage note
  below). Guarantee: every id `find_datasets` returns can be opened with `get_dataset` and passed to
  `fetch_features`. The deploy smoke test checks it after every MCP deploy, and `mcp-check` checks it on demand.

- (17 Nov, ~20:13–21:15, atlas fault, fixed) **`get_dataset` and `fetch_features` failed** with "No dataset with id"
  while `find_datasets` kept working. The MCP Worker reads dataset details from the viewer's detail files on GitHub
  Pages, and the viewer's switch to gzipped files (`d/xx.json` to `dz/xxx.json.gz`) moved them. The Worker now reads
  the new files (and the old ones as a fallback). Lesson for the atlas chat: a viewer data layout change is an MCP
  change. `mcp-check` (runs/mcp-check.env) now tests all three tools live.

- (17 Nov, atlas change, approved by Rob) **Inferred licence for US federal works.** For about 5-6k US datasets
  from federal agencies (NOAA, USFS, Census, BLM, USGS, BOEM…) that state no open licence, `licence` becomes
  "US federal government work: public domain in the US (inferred, 17 U.S.C. §105; not stated by the publisher)",
  followed by the publisher's credit line, and `open_licence` becomes true. Skipped when the credit names a
  non-federal party (a university, company, state or county). Field names and types don't change, so nothing
  in Tobler should break. Tobler may want to show "inferred" when it reports a licence: the word is always in the text.

- (17 Nov, parked by Rob) A nightly name index of named features (licence blocks, fields, protected areas,
  wind leases) so a named search is one query. Needs a licence check before any building.
