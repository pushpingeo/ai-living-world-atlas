# Liveness sweep 2026-12-26

## Checks

- Note: Hosts wholly down: 107 holding 26,995 endpoints (+2,482 since 2026-12-25); overall resolving 94.1%
- Note: Curated endpoints not answering: 10, no change since the last run
- Note: Curated endpoints failing long enough to retire: 7, no change since the last run
- Note: 2,202 services weren't asked (their hosts had stopped answering): last results kept, due tomorrow
- Note: 1,193 endpoints retired today: look at which hosts before the next big night

- Services checked today: 24,635 of 24,635 due (150.3 min, 53,150 requests)
- Service results today: ok 20,896, not-asked 2,202, fail 1,508, robots 29
- Endpoints checked today: 76,568: ok 64,016, host-down 6,491, fail 4,833, missing 1,061, unmatched 131, robots 36
- Second look (slow retry of failed services): 23 of 1,354 answered; 8 hosts answered it, and 0 of 1 more of their services answered when asked again
- Not asked tonight: 2,202 services (6,603 endpoints) on 44 hosts that had stopped answering. They keep their last result and are due tomorrow. Largest: vector.sitg.ge.ch 909, geodienste.hamburg.de 318, www.mozgis.gov.mz 162, sigma.madrid.es 71, www.ogd.stadt-zuerich.ch 66, ingtgeo.gov.cv 58, climate.discomap.eea.europa.eu 49, geodienste.bremen.de 45
- No answer, held to confirm: 926 endpoints (926 new tonight). They answered at their last check; they are asked again tomorrow and count as failing only if silent again

- **Curated endpoints not answering: 10.** Tobler names these directly, so each needs a look today (a moved layer means repointing the record and pinning its id in vocab/record_ids.yaml):
  - 22b2d6f7fc349934 fail (HTTP 503; since 2026-12-25): https://data.gov.au/data/dataset/npi (said today: HTTP 503: "<link rel="shortcut icon" type="image/x-icon"...")
  - 2aa46121508c506a fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-26 05:59:23 UTC You Browser...")
  - 396d3904b71f7349 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-26 05:59:23 UTC You Browser...")
  - 6687b431d240e1c5 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-26 05:59:23 UTC You Browser...")
  - 70c9684b9b239e17 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-26 05:59:23 UTC You Browser...")
  - 8d25d1f7b39def53 fail ({'code': 500, 'messageCode': 'CONT_0044', 'message': 'Error invoking service', 'details': ['Error generating token']}; since 2026-12-25): https://utility.arcgis.com/usrsvcs/servers/602d312d41514bcb9b6758d0812746af/rest/services/AGOL/INSPIRE/MapServer (said today: HTTP 500: "Error: Error invoking service - ArcGIS Portal Directory Error Error invoking service Error: 500")
  - b2ee5931a554b370 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-26 05:59:23 UTC You Browser...")
  - c5bf5efd023d90cc fail (HTTP 404; since 2026-11-19): https://www.landmarkmap.org/data (said today: HTTP 404: "404: This page could not be found - 404 This page could not be found .")
  - e33f7be1786fa951 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-26 05:59:23 UTC You Browser...")
  - f10189e9a8785772 fail (TimeoutError: ; since 2026-12-24): https://www.wcs.nrw.de/geobasis/wcs_nw_dgm (said today: no answer (TimeoutError))

- Published endpoints: 578,159; checked at least once: 578,159 (100%)
- **Resolving at last check: 94.1%** of checked endpoints that aren't retired (target 98%)
- **Resolving without wholly-down hosts: 98.5%** (floor 97%; atlas/watch.py). Wholly down (50%+ of 20+ endpoints failing at last check): 107 hosts holding 26,995 endpoints, 0 of them with curated records. Largest: ingtgeo.gov.cv 2,442, oceandata.rad.rutgers.edu 1,927, gisservices.mainroads.wa.gov.au 1,920, ide.cime.es 1,211, geodienste.hamburg.de 1,158, www.sandbox.geomatics.gov.nt.ca 921, wms.geo.bs.ch 888, wms.geo.ag.ch 869
- By protocol: api 100.0%, arcgis-featureserver 93.9%, arcgis-imageserver 70.8%, arcgis-mapserver 90.0%, arcgis-vectortileserver 94.5%, cloud 100.0%, download 85.7%, geojson 100.0%, landing 98.2%, ogc-api-features 100.0%, opendap 0.0%, wcs 79.4%, wfs 97.7%, wms 95.5%, wmts 86.1%
- Data checks on record (one sampled layer per service per visit): ok 303,600, unchecked 9,477, fail 7,848, empty 1,464
- Retired: 8,732 endpoints (1,193 today); revived today: 0
- **Answer from another network but not from the sweep's: 1 hosts.** Not retired. They are refusing the runner, not down; each needs a look: sigpraia.gov.cv
- **Curated endpoints failing long enough to retire: 7.** The sweep never retires a curated record; each needs a look: 70c9684b9b239e17 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); 6687b431d240e1c5 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); e33f7be1786fa951 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); b2ee5931a554b370 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); 2aa46121508c506a https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); 396d3904b71f7349 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); c5bf5efd023d90cc https://www.landmarkmap.org/data (failing since 2026-11-19)
- Failing but not yet retired: 31,100
- Hosts down today (we stopped asking, or 80%+ of 20+ services failed): ags.geology.sk, bio.discomap.eea.europa.eu, cityimg.capetown.gov.za, climate.discomap.eea.europa.eu, copernicus.discomap.eea.europa.eu, geodatenportal.sachsen-anhalt.de, geodienste.bremen.de, geodienste.ch, geodienste.hamburg.de, geopublic.scc.qld.gov.au, geoserver.aachen.de, gis.forest-atlas.org, gis.haldimandcounty.ca, gis.nola.gov:6080, gis.nola.gov:6443, gis.srwmd.state.fl.us, gisccapps.charlestoncounty.org, gismaps.myescambia.com, gsi.geodata.gov.ie, iip.ekoportal.gov.pl, image.discomap.eea.europa.eu, ingtgeo.gov.cv, land.discomap.eea.europa.eu, maps.cityofrochester.gov, maps.co.bastrop.tx.us, maps.decaturil.gov, maps1.brampton.ca, mapy.geoportal.gov.pl, njmaps1.rad.rutgers.edu, oceandata.rad.rutgers.edu, portal.space.gov.rw, risegis.ri.gov, service.gdi-sh.de, sgi2.isprambiente.it, sigma.madrid.es, terra.library.brocku.ca, tharcgis2.thewoodlands-tx.gov, vector.sitg.ge.ch, water.discomap.eea.europa.eu, webgis.co.humboldt.ca.us, webgis10.ine.cv, wms.geo.ag.ch, ws.carmen.developpement-durable.gouv.fr, www.geodatenportal.sachsen-anhalt.de, www.mapping.glasgow.gov.uk, www.mozgis.gov.mz, www.ogd.stadt-zuerich.ch, www.sandbox.geomatics.gov.nt.ca, www.wms.nrw.de
  - ags.geology.sk said: no answer (TimeoutError)
  - bio.discomap.eea.europa.eu said: HTTP 403: "403 Forbidden - 403 Forbidden Microsoft-Azure-Application-Gateway/v2"
  - cityimg.capetown.gov.za said: HTTP 404: "ERDAS APOLLO :: GeoServices / Service not found. - ERDAS APOLLO 2023 GeoServices Home > GeoServices Directory 404 Error: Service not found."
  - climate.discomap.eea.europa.eu said: HTTP 403: "403 Forbidden - 403 Forbidden Microsoft-Azure-Application-Gateway/v2"
  - copernicus.discomap.eea.europa.eu said: HTTP 403: "403 Forbidden - 403 Forbidden Microsoft-Azure-Application-Gateway/v2"
  - geodatenportal.sachsen-anhalt.de said: no answer (TimeoutError)
  - geodienste.bremen.de said: no answer (TimeoutError)
  - geodienste.ch said: HTTP 403: "Forbidden"
  - geodienste.hamburg.de said: no answer (TimeoutError)
  - geopublic.scc.qld.gov.au said: no answer (TimeoutError)
  - geoserver.aachen.de said: no answer (TimeoutError)
  - gis.forest-atlas.org said: HTTP 503: "503 Service Temporarily Unavailable - 503 Service Temporarily Unavailable"
  - gis.haldimandcounty.ca said: no answer (TimeoutError)
  - gis.nola.gov:6080 said: no answer (TimeoutError)
  - gis.nola.gov:6443 said: no answer (TimeoutError)
  - gis.srwmd.state.fl.us said: no answer (TimeoutError)
  - gisccapps.charlestoncounty.org said: no answer (ServerDisconnectedError)
  - gismaps.myescambia.com said: no answer (ClientConnectorSSLError)
  - gsi.geodata.gov.ie said: no answer (ClientConnectorError)
  - iip.ekoportal.gov.pl said: HTTP 403, empty body
  - image.discomap.eea.europa.eu said: HTTP 403: "403 Forbidden - 403 Forbidden Microsoft-Azure-Application-Gateway/v2"
  - ingtgeo.gov.cv said: no answer (TimeoutError)
  - land.discomap.eea.europa.eu said: HTTP 403: "403 Forbidden - 403 Forbidden Microsoft-Azure-Application-Gateway/v2"
  - maps.cityofrochester.gov said: no answer (TimeoutError)
  - maps.co.bastrop.tx.us said: no answer (TimeoutError)
  - maps.decaturil.gov said: no answer (TimeoutError)
  - maps1.brampton.ca said: no answer (TimeoutError)
  - mapy.geoportal.gov.pl said: no answer (TimeoutError)
  - njmaps1.rad.rutgers.edu said: no answer (ClientConnectorCertificateError)
  - oceandata.rad.rutgers.edu said: no answer (TimeoutError)
  - portal.space.gov.rw said: HTTP 500: "Runtime Error - Server Error in '/server' Application. Runtime Error Description: An application error occurred on the server. The current custom error..."
  - risegis.ri.gov said: no answer (ClientOSError)
  - service.gdi-sh.de said: no answer (TimeoutError)
  - sgi2.isprambiente.it said: no answer (TimeoutError)
  - sigma.madrid.es said: HTTP 403: "Access Denied - Access Denied You don't have permission to access..."
- Publisher text changes today: 16 datasets. 16 sent for re-tagging (~$0.00).

## Hosts with most failing endpoints

- ingtgeo.gov.cv: 2,442
- oceandata.rad.rutgers.edu: 1,927
- gisservices.mainroads.wa.gov.au: 1,920
- ide.cime.es: 1,211
- vector.sitg.ge.ch: 1,009
- www.sandbox.geomatics.gov.nt.ca: 921
- wms.geo.bs.ch: 888
- wms.geo.ag.ch: 869
- geodienste.hamburg.de: 865
- wms.inspire.geoportail.lu: 771
- lithospheric-mantle.gs.cloud.ga.gov.au: 727
- www.ogd.stadt-zuerich.ch: 711
- gis.forest-atlas.org: 688
- geodienste.ch: 549
- geoservices.jura.ch: 537

Rules: curated endpoints rechecked every night; others every 7 days if resolving, every 3 if failing, every 28
if retired. Retired after 3 failed
checks over 14+ days (30 when the whole host was down). Robots.txt refusals are not failures. A service we
didn't ask keeps its last result; a first silence is held and asked again the next night; nothing retires on
silence or a refusal alone without a second look from another network.

## Re-tagging


- Requests: 16; succeeded: 16
- Model: claude-haiku-5-5 (batch rates)
- Tokens: {"input_tokens": 6813, "output_tokens": 3384, "cache_read_input_tokens": 53055, "cache_creation_input_tokens": 3537}
- **Cost: $0.00** (estimated from token counts and published batch prices)

## Hosted OpenStreetMap copy

- Lifecycle rules on atlas-data: 2
  - `Default Multipart Abort Rule`: prefix `(whole bucket)`, abort incomplete multipart uploads, enabled
  - `osm-old-releases`: prefix `osm/20`, delete after 200 days, enabled
- uk: release 2026-12-09, manifest 17 days old, oldest release pointed to 2026-12-09 (17 days)
- nl: release 2026-12-12, manifest 14 days old, oldest release pointed to 2026-12-03 (23 days), 2 carried
- au: release 2026-12-23, manifest 3 days old, oldest release pointed to 2026-12-23 (3 days)
- us: release 2026-12-15, manifest 11 days old, oldest release pointed to 2026-12-15 (11 days)

## Capacity

| | Tonight | Most in 14 nights | Limit | Share of limit |
|---|---|---|---|---|
| Index rebuild, peak memory | 4,868 MB | 5,422 MB | 15,982 MB | 34% |
| Sweep job, minutes | 157.7 min | 251.1 min | 350.0 min | 72% |

Index rebuild took 4.9 min; the service checks 150.4 min. History in capacity.csv.

Started by: Cloudflare's cron (atlas-cron).
