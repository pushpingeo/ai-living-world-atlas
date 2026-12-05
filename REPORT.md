# Liveness sweep 2026-12-05

## Checks

- Note: Curated endpoints not answering: 16, no change since the last run
- Note: Curated endpoints failing long enough to retire: 1, no change since the last run

- Services checked today: 20,847 of 20,847 due (65.1 min, 49,055 requests)
- Service results today: ok 19,902, fail 818, robots 127
- Endpoints checked today: 62,604: ok 59,251, fail 1,177, missing 1,084, host-down 735, robots 234, unmatched 123
- Second look (slow retry of failed services): 17 of 739 answered

- **Curated endpoints not answering: 16.** Tobler names these directly, so each needs a look today (a moved layer means repointing the record and pinning its id in vocab/record_ids.yaml):
  - 06ab03dddac3cdd2 fail ({'code': 499, 'message': 'Token Required', 'details': []}; since 2026-12-04): https://coast.noaa.gov/arcgismc/rest/services/OceanReports/CriticalHabitatAreasNMFS/MapServer
  - 2aa46121508c506a fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 2aa46121508c506a fail (HTTP 404; since 2026-12-02): https://www.tceq.texas.gov/gis/swaview
  - 396d3904b71f7349 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 396d3904b71f7349 fail (HTTP 404; since 2026-12-02): https://www.tceq.texas.gov/gis/swaview
  - 541ead1d03884da2 fail (HTTP 404; since 2026-12-02): https://geohub-gbrmpa.hub.arcgis.com/
  - 6687b431d240e1c5 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 6687b431d240e1c5 fail (HTTP 404; since 2026-12-02): https://www.tceq.texas.gov/gis/swaview
  - 70c9684b9b239e17 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 70c9684b9b239e17 fail (HTTP 404; since 2026-12-02): https://www.tceq.texas.gov/gis/swaview
  - b2ee5931a554b370 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - b2ee5931a554b370 fail (HTTP 404; since 2026-12-02): https://www.tceq.texas.gov/gis/swaview
  - c5bf5efd023d90cc fail (HTTP 404; since 2026-11-19): https://www.landmarkmap.org/data
  - e33f7be1786fa951 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - e33f7be1786fa951 fail (HTTP 404; since 2026-12-02): https://www.tceq.texas.gov/gis/swaview
  - 5ef41092de2010de missing (curated layer no longer in the service; since 2026-12-04): https://maps.derby.gov.uk/wfs/wfs.exe

- Published endpoints: 578,103; checked at least once: 578,103 (100%)
- **Resolving at last check: 98.0%** of checked endpoints that aren't retired (target 98%)
- By protocol: api 100.0%, arcgis-featureserver 97.8%, arcgis-imageserver 97.5%, arcgis-mapserver 97.0%, arcgis-vectortileserver 97.8%, cloud 100.0%, download 85.7%, geojson 100.0%, landing 95.3%, ogc-api-features 100.0%, opendap 0.0%, wcs 98.4%, wfs 99.1%, wms 98.4%, wmts 94.8%
- Data checks on record (one sampled layer per service per visit): ok 267,894, unchecked 8,363, fail 6,025, empty 1,124
- Retired: 533 endpoints (193 today); revived today: 0
- **Curated endpoints failing long enough to retire: 1.** The sweep never retires a curated record; each needs a look: c5bf5efd023d90cc https://www.landmarkmap.org/data (failing since 2026-11-19)
- Failing but not yet retired: 10,341
- Hosts down today (80%+ of 20+ services failed): bio.discomap.eea.europa.eu, climate.discomap.eea.europa.eu, gisweb.cityoflivermore.net, image.discomap.eea.europa.eu, land.discomap.eea.europa.eu, sgi2.isprambiente.it, water.discomap.eea.europa.eu, www.ine.es, www.mozgis.gov.mz
- Publisher text changes today: 295 datasets. 295 sent for re-tagging (~$0.03).

## Hosts with most failing endpoints

- inspire.govconnect.de: 2,220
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
- moegis.environment.gov.rw: 194
- www.mozgis.gov.mz: 179
- geopau.gov.tn: 177

Rules: curated endpoints rechecked every night; others every 7 days if resolving, every 3 if failing, every 28
if retired. Retired after 3 failed
checks over 14+ days (30 when the whole host was down). Robots.txt refusals are not failures.

## Re-tagging


- Requests: 295; succeeded: 295
- Model: claude-haiku-5-5 (batch rates)
- Tokens: {"input_tokens": 124704, "output_tokens": 58822, "cache_read_input_tokens": 1039878, "cache_creation_input_tokens": 3537}
- **Cost: $0.03** (estimated from token counts and published batch prices)

## Hosted OpenStreetMap copy

- Lifecycle rules on atlas-data: 2
  - `Default Multipart Abort Rule`: prefix `(whole bucket)`, abort incomplete multipart uploads, enabled
  - `osm-old-releases`: prefix `osm/20`, delete after 200 days, enabled
- uk: release 2026-11-29, manifest 6 days old, oldest release pointed to 2026-11-29 (6 days)
- nl: release 2026-12-03, manifest 2 days old, oldest release pointed to 2026-11-27 (8 days), 1 carried
- au: release 2026-11-30, manifest 5 days old, oldest release pointed to 2026-11-30 (5 days)
- us: no manifest
