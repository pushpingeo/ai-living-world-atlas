# STAC APIs, the AWS Registry of Open Data and Source Cooperative: atlas scope

*Written 28 Nov 2026 in the atlas chat (project doc `claude/stac-and-aws-registry-scope-2026-11-28.md`); moved into the
repo 29 Nov. Nothing built. Queue item 6 in the handover.*

## Why
Lowest-overhead way to cover satellite imagery, DEMs and other big cloud datasets: we link, we don't copy. Others already run the scene-level indexes (millions of items, updated within hours). The atlas records that each collection exists, who publishes it, its licence, and whether the API answers. Tobler already plans to read Earth Search directly for eye in the sky (project doc `claude/eye-in-the-sky-build-brief.md`).

**Where this sits:** the atlas would have three sources. (1) Crawled vector services. (2) Curated national packs. (3) Registries for rasters, Earth observation and cloud-native files: STAC APIs, the AWS registry, Source Cooperative. Item 3 fills the atlas's biggest gap but doesn't replace 1 and 2. Screening still rests on national authoritative layers, which these registries barely hold for the UK, NL and Australia.

**Rule: index registries, don't crawl the web for files.** Discussed 28 Nov for GeoParquet. Google Dataset Search indexes landing pages with schema.org Dataset markup, not the files themselves, and as far as we know nobody indexes GeoParquet across the open web. A crawl would be low-yield and costly. GeoParquet metadata gives CRS, extent and geometry types but no licence, publisher or description, so we couldn't label what we found honestly. Parked option: Common Crawl's URL index would find `.parquet` links without crawling anything ourselves.

## 1. STAC as a protocol, at collection level only
- New protocol `stac`. One atlas record per STAC Collection; Items (scenes) are never crawled. In GIS terms the Collection is the dataset record and Items are the granules.
- Record fields come from the Collection JSON: title, description, `license` and `links rel=license`, `providers`, spatial and temporal `extent`, `item_assets` (bands), `summaries`. Endpoint = the API root plus the collection id, so Tobler can POST `/search` itself.
- Licence per collection, through the normal `licences.recognise` path. Expected: Sentinel = Copernicus legal notice (open, commercial allowed, attribution "Contains modified Copernicus Sentinel data <year>"); Landsat and NAIP = US public domain; Copernicus DEM = its own licence (read it); "proprietary" or "various" stays unknown until read.
- Catalogue credit separate from data credit (e.g. "Earth Search by Element 84").
- Liveness: one `GET /collections` per API in the nightly sweep, plus one small `POST /search` (limit 1) on one collection, rotating. Near-zero cost.
- Contract note in `docs/mcp-tools.md` before publishing (new protocol value, `info.stac_collection`, `info.stac_api`).

## 2. Curated first set (~6 APIs, ~40 records)
- Earth Search (Element 84): `https://earth-search.aws.element84.com/v1`. No service guarantee; the page states no licence or terms for the API itself.
- Microsoft Planetary Computer STAC (assets need a free SAS token signing step: note it in `info`).
- Copernicus Data Space Ecosystem STAC.
- NASA CMR-STAC (huge: curate collections, don't take all).
- Digital Earth Australia, Digital Earth Africa.
- Keep only collections that matter for Tobler's markets and screens: Sentinel-2 L2A, Sentinel-1, Landsat C2 L2, Copernicus DEM GLO-30/90, NAIP, land cover products. Tag for under a cent.
- If the curated waves are merged into one `spike-curated` wave first (queue item 3), these go there; otherwise wave `spike-stac`.
- Later, if it earns its place: stacindex.org as a seed list, like the publisher registry.

## 3. The AWS Registry of Open Data as a seed list
- What it is: AWS's public list of open datasets stored on AWS (registry.opendata.aws). Many are paid for by AWS's Open Data Sponsorship Program, but the data is owned and maintained by the publishers, not AWS.
- Why it's useful: every entry is a YAML file in `github.com/awslabs/open-data-registry` (`datasets/`), reachable from the workspace and Actions. Fields include Name, Description, License, ManagedBy, Tags, Documentation and Resources (S3 ARN, region, type, `RequesterPays`). It is machine-readable, licence-bearing and maintained by others.
- **Counted 28 Nov** (shallow clone, tags as the publishers set them, so approximate):
  - 1,508 files: 1,485 active, 23 deprecated.
  - **576 core geospatial**: tagged satellite imagery, earth observation, geospatial, elevation, lidar, aerial imagery, mapping, land cover or stac. About 870 if weather, climate, oceans, agriculture and similar tags are added (looser; "imaging" also catches medical imaging).
  - Biggest tags: satellite imagery 312, earth observation 269, geospatial 241. Life sciences (530) is the registry's other main theme.
  - 87 of the core set are tagged stac (overlap with section 1: one record, not two). Only 6 are requester-pays.
  - **Formats in the core 576** (text match on tags and descriptions): COG 146, GeoTIFF 127, NetCDF 107, STAC 101, HDF 68, CSV 47, shapefile/GeoPackage/GeoJSON 29, Zarr 25, LAS/LAZ 22, Parquet 15, COPC 7, GRIB 5, JPEG 2000 3, GeoParquet 3, PMTiles 1.
  - **About 211 (37%) show a cloud-native format** (COG, STAC, Zarr, Parquet, COPC, PMTiles, FlatGeobuf). These are the ones Tobler can likely use in the browser. The rest are mostly bulk science archives for people with compute.
  - Regions: us-west-2 382, us-east-1 55, ap-southeast-2 32, eu-central-1 25, eu-west-2 22, af-south-1 22.
- Plan: take the core set. Write one record per dataset, with the bucket as the endpoint and the docs as the landing page. Link each to its STAC collection where one exists. Rank or flag cloud-native ones above bulk archives (`info.cloud_native`).
- **Not yet checked: CORS.** Many buckets may not allow cross-site range reads. Before building, test a sample of about 20 of the cloud-native ones through `probe` (OPTIONS plus a range GET with an `Origin: https://asktobler.com` header). If a bucket blocks it, Tobler needs the Worker relay, which needs Rob's go in the Tobler repo.
- **Flag `RequesterPays: True` buckets** (`info.requester_pays`). Reading them costs whoever reads them, which means Tobler or the user. Never fetch them in liveness checks.
- Licence: take the YAML `License` text through the normal path; free text such as "see documentation" stays unknown.
- Dropouts: datasets do get deprecated. The sweep and a re-read of the YAML on each refresh catch them.

## 4. Source Cooperative as a seed list
- What it is: Radiant Earth's data publishing service (source.coop), in beta. Over a petabyte across 300+ products, mostly cloud-native geospatial (GeoParquet, PMTiles, COG, Zarr). Each product has a name, description, tags, an owner and stable URLs. Examples: cloud-native GeoParquet copies of Google Open Buildings (HDX) and Overture, EuroCrops.
- Why: it's the main place GeoParquet actually gets published. Indexing it covers most of what a web crawl for GeoParquet would find, with metadata attached.
- Care points: many products are re-packagings of someone else's data. The publisher is the original body, and Source Cooperative is `hosted_by`, which fits the publisher registry design. Licences sit per product and are sometimes missing; unknown stays unknown. Read Source's terms once.
- Next step: find whether it has a listing API or a catalogue file (the site is open source on GitHub, `source-cooperative/source.coop`). Then take the geospatial products as records, the same way as section 3.

## 5. Point the other way (small)
- Write a static STAC catalogue (`catalog.json` plus collections) for what the atlas hosts itself: the OSM copy per market and the hosted files (GEM, EA, JNCC, NSIP, NPI). Built from the manifests we already write, placed on `data.asktobler.com`. This makes our hosted data findable by other people's STAC tools.
- Possibly publish the same products on Source Cooperative later, for reach (Rob's call).

## Values wave
- Copernicus DEM GLO-30 COGs on AWS (via Earth Search `cop-dem-glo-30`) as a no-key global elevation fallback for `sample`. Compare with the current GLO-30 source first; don't change anything yet.

## Order
1. CORS probe on about 20 AWS cloud-native buckets plus Earth Search's Sentinel bucket (cheap; it decides how useful all this is to Tobler).
2. STAC records (sections 1-2).
3. AWS registry core set (section 3).
4. Source Cooperative (section 4).
5. Static STAC catalogue for our hosted data (section 5).

## Rob's calls (also in the handover's list)
- Add Earth Search, Planetary Computer, CMR-STAC and Source Cooperative to the commercial-use licence review (no API terms stated, or terms to read).
- Whether requester-pays datasets are listed at all, or left out.
- Whether to republish our hosted data on Source Cooperative.
