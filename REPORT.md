# Liveness sweep 2026-12-12

## Checks

- **FAIL: Resolving rate 95.4%, under the 97% floor**
- Note: Curated endpoints not answering: 18, no change since the last run
- Note: Curated endpoints failing long enough to retire: 1, no change since the last run

- Services checked today: 21,389 of 21,389 due (185.4 min, 50,533 requests)
- Service results today: ok 19,213, fail 2,052, robots 124
- Endpoints checked today: 65,196: ok 57,079, fail 4,156, host-down 2,094, missing 1,499, robots 233, unmatched 135
- Second look (slow retry of failed services): 86 of 1,776 answered

- **Curated endpoints not answering: 18.** Tobler names these directly, so each needs a look today (a moved layer means repointing the record and pinning its id in vocab/record_ids.yaml):
  - 2aa46121508c506a fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 2abb7782c0d51447 fail (TimeoutError: ; since 2026-12-12): https://gis.daera-ni.gov.uk/server/rest/services/Hosted/Industrial_Consents_Stations_Trade/FeatureServer
  - 396d3904b71f7349 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 4322e91755020186 fail (HTTP 500; since 2026-12-12): https://map.bgs.ac.uk/arcgis/rest/services/BGS_Detailed_Geology/MapServer
  - 4322e91755020186 fail (HTTP 500; since 2026-12-12): https://map.bgs.ac.uk/arcgis/services/BGS_Detailed_Geology/MapServer/WMSServer
  - 6687b431d240e1c5 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 70c9684b9b239e17 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - 7571a1f57be683da fail (TimeoutError: ; since 2026-12-12): https://gis.daera-ni.gov.uk/server/rest/services/Hosted/SPA/FeatureServer
  - 77444d56f4682135 fail (TimeoutError: ; since 2026-12-11): https://gis.ccom.unh.edu/server/rest/services/GEBCO2026/gebco_2026_tid_IS/ImageServer
  - 916bd027a2130550 fail (TimeoutError: ; since 2026-12-12): https://gis.daera-ni.gov.uk/server/rest/services/Hosted/World_Heritage_Site/FeatureServer
  - 9e5419ff6f330200 fail (TimeoutError: ; since 2026-12-11): https://gis.ccom.unh.edu/server/rest/services/GEBCO2026/gebco_2026_IS/ImageServer
  - a13d205bd42efeb8 fail (TimeoutError: ; since 2026-12-12): https://gis.daera-ni.gov.uk/server/rest/services/Hosted/Ramsar/FeatureServer
  - b2ee5931a554b370 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - c5bf5efd023d90cc fail (HTTP 404; since 2026-11-19): https://www.landmarkmap.org/data
  - da17adda6e50b6da fail (TimeoutError: ; since 2026-12-12): https://gis.daera-ni.gov.uk/server/rest/services/Hosted/SAC/FeatureServer
  - e33f7be1786fa951 fail (TimeoutError: ; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer
  - e4d3902ce86a9334 fail (TimeoutError: ; since 2026-12-12): https://gis.daera-ni.gov.uk/server/rest/services/Hosted/ASSI/FeatureServer
  - e592ebe2d66ea421 fail (TimeoutError: ; since 2026-12-12): https://gis.daera-ni.gov.uk/server/rest/services/Hosted/AONB/FeatureServer

- Published endpoints: 578,123; checked at least once: 578,123 (100%)
- **Resolving at last check: 95.4%** of checked endpoints that aren't retired (target 98%)
- By protocol: api 100.0%, arcgis-featureserver 95.2%, arcgis-imageserver 85.3%, arcgis-mapserver 90.5%, arcgis-vectortileserver 96.7%, cloud 100.0%, download 85.7%, geojson 100.0%, landing 98.1%, ogc-api-features 100.0%, opendap 0.0%, wcs 87.1%, wfs 98.1%, wms 97.5%, wmts 93.7%
- Data checks on record (one sampled layer per service per visit): ok 281,846, unchecked 8,759, fail 6,683, empty 1,275
- Retired: 4,045 endpoints (807 today); revived today: 2
- **Curated endpoints failing long enough to retire: 1.** The sweep never retires a curated record; each needs a look: c5bf5efd023d90cc https://www.landmarkmap.org/data (failing since 2026-11-19)
- Failing but not yet retired: 23,850
- Hosts down today (80%+ of 20+ services failed): api.dataforsyningen.dk, bio.discomap.eea.europa.eu, cityimg.capetown.gov.za, climate.discomap.eea.europa.eu, copernicus.discomap.eea.europa.eu, gh.space.gov.rw, gis.co.sauk.wi.us, gis.forest-atlas.org, gis.georgetown.org, gisportal.gillettewy.gov, gisweb.cityoflivermore.net, image.discomap.eea.europa.eu, jeffarcgis.jeffersoncountywi.gov, land.discomap.eea.europa.eu, sgi2.isprambiente.it, terra.library.brocku.ca, water.discomap.eea.europa.eu, webgis.arpa.piemonte.it, www.ine.es, www.ogd.stadt-zuerich.ch
- Publisher text changes today: 48 datasets. 48 sent for re-tagging (~$0.00).

## Hosts with most failing endpoints

- ingtgeo.gov.cv: 1,565
- oceandata.rad.rutgers.edu: 1,171
- www.fao.org: 998
- cgsarcimage.mines.edu: 836
- geo.pacioos.hawaii.edu: 803
- gisservices.mainroads.wa.gov.au: 659
- gis.forest-atlas.org: 635
- www.sandbox.geomatics.gov.nt.ca: 627
- gis.crete.gov.gr: 600
- geoservices.noord-holland.nl: 588
- www.appstest.geomatics.gov.nt.ca: 475
- gh.space.gov.rw: 437
- land.discomap.eea.europa.eu: 403
- image.discomap.eea.europa.eu: 392
- geodienste.komm.one: 381

Rules: curated endpoints rechecked every night; others every 7 days if resolving, every 3 if failing, every 28
if retired. Retired after 3 failed
checks over 14+ days (30 when the whole host was down). Robots.txt refusals are not failures.

## Re-tagging


- Requests: 48; succeeded: 48
- Model: claude-haiku-5-5 (batch rates)
- Tokens: {"input_tokens": 40934, "output_tokens": 10416, "cache_read_input_tokens": 166239, "cache_creation_input_tokens": 3537}
- **Cost: $0.01** (estimated from token counts and published batch prices)

## Hosted OpenStreetMap copy

- Lifecycle rules on atlas-data: 2
  - `Default Multipart Abort Rule`: prefix `(whole bucket)`, abort incomplete multipart uploads, enabled
  - `osm-old-releases`: prefix `osm/20`, delete after 200 days, enabled
- uk: release 2026-12-09, manifest 3 days old, oldest release pointed to 2026-12-09 (3 days)
- nl: release 2026-12-03, manifest 9 days old, oldest release pointed to 2026-11-27 (15 days), 1 carried
- au: release 2026-12-05, manifest 7 days old, oldest release pointed to 2026-11-30 (12 days), 3 carried
- us: no manifest
