# Liveness sweep 2026-12-06

## Checks

- Note: Curated endpoints not answering: 13, no change since the last run
- Note: Curated endpoints failing long enough to retire: 1, no change since the last run

- Services checked today: 2,371 of 2,371 due (174.9 min, 5,722 requests)
- Service results today: ok 1,186, fail 1,163, robots 22
- Endpoints checked today: 9,068: ok 5,105, host-down 2,644, fail 820, missing 465, robots 30, unmatched 4
- Second look (slow retry of failed services): 2 of 773 answered

- **Curated endpoints not answering: 13.** Tobler names these directly, so each needs a look today (a moved layer means repointing the record and pinning its id in vocab/record_ids.yaml):
  - 2aa46121508c506a fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 396d3904b71f7349 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 4322e91755020186 fail (TimeoutError: ; since 2026-12-06): https://map.bgs.ac.uk/arcgis/rest/services/BGS_Detailed_Geology/MapServer
  - 4322e91755020186 fail (TimeoutError: ; since 2026-12-06): https://map.bgs.ac.uk/arcgis/services/BGS_Detailed_Geology/MapServer/WMSServer
  - 4322e91755020186 fail (TimeoutError: ; since 2026-12-06): https://www.bgs.ac.uk/datasets/bgs-geology-50k-digmapgb/
  - 6687b431d240e1c5 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 70c9684b9b239e17 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 9727d665d1fefb83 fail (TimeoutError: ; since 2026-12-06): https://www.pdok.nl/introductie/-/article/natura-2000
  - b2ee5931a554b370 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - b52247b4ddfd1745 fail (TimeoutError: ; since 2026-12-06): https://www.rivm.nl/hoogspanningslijnen/netkaart
  - c5bf5efd023d90cc fail (HTTP 404; since 2026-11-19): https://www.landmarkmap.org/data
  - e33f7be1786fa951 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 5ef41092de2010de missing (curated layer no longer in the service; since 2026-12-04): https://maps.derby.gov.uk/wfs/wfs.exe

- Published endpoints: 578,104; checked at least once: 578,104 (100%)
- **Resolving at last check: 98.1%** of checked endpoints that aren't retired (target 98%)
- By protocol: api 100.0%, arcgis-featureserver 98.2%, arcgis-imageserver 97.6%, arcgis-mapserver 97.1%, arcgis-vectortileserver 97.8%, cloud 100.0%, download 85.7%, geojson 100.0%, landing 96.9%, ogc-api-features 100.0%, opendap 0.0%, wcs 98.5%, wfs 99.1%, wms 98.4%, wmts 96.2%
- Data checks on record (one sampled layer per service per visit): ok 267,945, unchecked 8,364, fail 6,027, empty 1,126
- Retired: 532 endpoints (0 today); revived today: 1
- **Curated endpoints failing long enough to retire: 1.** The sweep never retires a curated record; each needs a look: c5bf5efd023d90cc https://www.landmarkmap.org/data (failing since 2026-11-19)
- Failing but not yet retired: 9,785
- Hosts down today (80%+ of 20+ services failed): api.dataforsyningen.dk, bio.discomap.eea.europa.eu, climate.discomap.eea.europa.eu, copernicus.discomap.eea.europa.eu, gh.space.gov.rw, gis.georgetown.org, gisweb.cityoflivermore.net, image.discomap.eea.europa.eu, inspire.govconnect.de, jeffarcgis.jeffersoncountywi.gov, land.discomap.eea.europa.eu, sgi2.isprambiente.it, water.discomap.eea.europa.eu, www.ine.es
- Publisher text changes today: 11 datasets. 11 sent for re-tagging (~$0.00).

## Hosts with most failing endpoints

- inspire.govconnect.de: 2,232
- gh.space.gov.rw: 449
- land.discomap.eea.europa.eu: 403
- image.discomap.eea.europa.eu: 392
- www.ine.es: 354
- climate.discomap.eea.europa.eu: 308
- gis.georgetown.org: 274
- water.discomap.eea.europa.eu: 258
- sgi2.isprambiente.it: 255
- www45.swfwmd.state.fl.us: 247
- bio.discomap.eea.europa.eu: 200
- copernicus.discomap.eea.europa.eu: 197
- www.mozgis.gov.mz: 179
- geopau.gov.tn: 177
- gisweb.cityoflivermore.net: 157

Rules: curated endpoints rechecked every night; others every 7 days if resolving, every 3 if failing, every 28
if retired. Retired after 3 failed
checks over 14+ days (30 when the whole host was down). Robots.txt refusals are not failures.

## Re-tagging


- Requests: 11; succeeded: 11
- Model: claude-haiku-5-5 (batch rates)
- Tokens: {"input_tokens": 4046, "output_tokens": 2296, "cache_read_input_tokens": 35370, "cache_creation_input_tokens": 3537}
- **Cost: $0.00** (estimated from token counts and published batch prices)

## Hosted OpenStreetMap copy

- Lifecycle rules on atlas-data: 2
  - `Default Multipart Abort Rule`: prefix `(whole bucket)`, abort incomplete multipart uploads, enabled
  - `osm-old-releases`: prefix `osm/20`, delete after 200 days, enabled
- uk: release 2026-11-29, manifest 7 days old, oldest release pointed to 2026-11-29 (7 days)
- nl: release 2026-12-03, manifest 3 days old, oldest release pointed to 2026-11-27 (9 days), 1 carried
- au: release 2026-12-05, manifest 1 days old, oldest release pointed to 2026-11-30 (6 days), 3 carried
- us: no manifest
