# Liveness sweep 2027-01-02

## Checks

- **FAIL: Hosted file pins-nsip-england: data from 2026-11-22, over 38 days old. The monthly files refresh (3rd of the month) didn't update it; see the files workflow's runs**
- Note: Hosts wholly down: 117 holding 35,008 endpoints (-1,314 since 2027-01-01); overall resolving 93.2%
- Note: Curated endpoints not answering: 10, no change since the last run
- Note: Curated endpoints failing long enough to retire: 7, no change since the last run
- Note: 2,048 services weren't asked (their hosts had stopped answering): last results kept, due tomorrow

- Services checked today: 26,176 of 26,176 due (146.9 min, 57,026 requests)
- Service results today: ok 22,116, not-asked 2,048, fail 1,983, robots 29
- Endpoints checked today: 79,226: ok 65,847, host-down 8,327, fail 3,137, missing 1,542, robots 237, unmatched 136
- Second look (slow retry of failed services): 43 of 1,472 answered; 11 hosts answered it, and 14 of 14 more of their services answered when asked again
- Not asked tonight: 2,048 services (4,595 endpoints) on 47 hosts that had stopped answering. They keep their last result and are due tomorrow. Largest: vector.sitg.ge.ch 676, geoserver.055055.it 205, geoserver-ucvv.055055.it 165, geodienste.hamburg.de 133, www.ogd.stadt-zuerich.ch 106, water.discomap.eea.europa.eu 68, image.discomap.eea.europa.eu 57, www.wms.nrw.de 55
- No answer, held to confirm: 108 endpoints (99 new tonight). They answered at their last check; they are asked again tomorrow and count as failing only if silent again

- **Curated endpoints not answering: 10.** Tobler names these directly, so each needs a look today (a moved layer means repointing the record and pinning its id in vocab/record_ids.yaml):
  - 22b2d6f7fc349934 fail (HTTP 503; since 2026-12-25): https://data.gov.au/data/dataset/npi (said today: HTTP 503: "<link rel="shortcut icon" type="image/x-icon"...")
  - 2aa46121508c506a fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2027-01-02 05:54:13 UTC You Browser...")
  - 396d3904b71f7349 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2027-01-02 05:54:13 UTC You Browser...")
  - 6687b431d240e1c5 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2027-01-02 05:54:13 UTC You Browser...")
  - 70c9684b9b239e17 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2027-01-02 05:54:13 UTC You Browser...")
  - 8d25d1f7b39def53 fail ({'code': 500, 'messageCode': 'CONT_0044', 'message': 'Error invoking service', 'details': ['Error generating token']}; since 2027-01-01): https://utility.arcgis.com/usrsvcs/servers/602d312d41514bcb9b6758d0812746af/rest/services/AGOL/INSPIRE/MapServer (said today: HTTP 500: "Error: Error invoking service - ArcGIS Portal Directory Error Error invoking service Error: 500")
  - b2ee5931a554b370 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2027-01-02 05:54:13 UTC You Browser...")
  - c5bf5efd023d90cc fail (HTTP 404; since 2026-11-19): https://www.landmarkmap.org/data (said today: HTTP 404: "404: This page could not be found - 404 This page could not be found .")
  - e33f7be1786fa951 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2027-01-02 05:54:13 UTC You Browser...")
  - f10189e9a8785772 fail (TimeoutError: ; since 2026-12-24): https://www.wcs.nrw.de/geobasis/wcs_nw_dgm (said today: no answer (TimeoutError))

- Published endpoints: 578,159; checked at least once: 578,159 (100%)
- **Resolving at last check: 93.2%** of checked endpoints that aren't retired (target 98%)
- **Resolving without wholly-down hosts: 99.2%** (floor 97%; atlas/watch.py). Wholly down (50%+ of 20+ endpoints failing at last check): 117 hosts holding 35,008 endpoints, 1 of them with curated records (www.wcs.nrw.de). Largest: ingtgeo.gov.cv 2,369, dados.gov.pt 2,202, vector.sitg.ge.ch 2,072, oceandata.rad.rutgers.edu 1,927, geoservices.wallonie.be 1,494, geodienste.hamburg.de 1,158, www.mozgis.gov.mz 1,011, ide.cime.es 916
- By protocol: api 100.0%, arcgis-featureserver 93.2%, arcgis-imageserver 70.7%, arcgis-mapserver 88.2%, arcgis-vectortileserver 94.4%, cloud 100.0%, download 85.7%, geojson 100.0%, landing 98.2%, ogc-api-features 100.0%, opendap 0.0%, wcs 76.7%, wfs 96.9%, wms 94.8%, wmts 98.4%
- Data checks on record (one sampled layer per service per visit): ok 312,684, unchecked 9,853, fail 8,016, empty 1,558
- Retired: 13,720 endpoints (648 today); revived today: 13
- **Answer from another network but not from the sweep's: 2 hosts.** Not retired. They are refusing the runner, not down; each needs a look: maps.cob.org, spatialportalarcgistst.dpie.nsw.gov.au
- **Curated endpoints failing long enough to retire: 7.** The sweep never retires a curated record; each needs a look: 70c9684b9b239e17 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); 6687b431d240e1c5 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); e33f7be1786fa951 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); b2ee5931a554b370 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); 2aa46121508c506a https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); 396d3904b71f7349 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); c5bf5efd023d90cc https://www.landmarkmap.org/data (failing since 2026-11-19)
- Failing but not yet retired: 37,624
- Hosts down today (we stopped asking, or 80%+ of 20+ services failed): ags.dep.state.fl.us, arcgis.argyll-bute.gov.uk, ca.dep.state.fl.us, climate.discomap.eea.europa.eu, copernicus.discomap.eea.europa.eu, g3w-suite.comune.capannori.lu.it, geo.umbriaterritorio.it, geodatenportal.sachsen-anhalt.de, geodienste.bremen.de, geodienste.ch, geodienste.hamburg.de, geomayenne.fr, geos.sazp.sk, geoserver-ucvv.055055.it, geoserver.055055.it, geoserver.aachen.de, geoservices.wallonie.be, geospat.gatech.edu, gh.space.gov.rw, gis.cityofredlands.org, gis.deq.wyo.gov, gis.forest-atlas.org, gis.nola.gov:6080, gis.nola.gov:6443, gis.srwmd.state.fl.us, gisservices.countyofessex.ca, iip.ekoportal.gov.pl, image.discomap.eea.europa.eu, land.discomap.eea.europa.eu, mappe.cittametropolitana.fi.it, maps.cityofrochester.gov, maps.etcog.org, mapy.geology.cz, oceandata.rad.rutgers.edu, risegis.ri.gov, service.gdi-sh.de, services.maps.arizona.edu, sgi2.isprambiente.it, sigma.madrid.es, spatial.infrastructure.gov.au, terra.library.brocku.ca, tharcgis2.thewoodlands-tx.gov, ukair.maps.rcdo.co.uk, vector.sitg.ge.ch, water.discomap.eea.europa.eu, webgis.co.humboldt.ca.us, webmap.whistler.ca, wms.geo.ag.ch, ws.carmen.developpement-durable.gouv.fr, wwfke-giscoe.wwfkenya.org, www.appstest.geomatics.gov.nt.ca, www.geodatenportal.sachsen-anhalt.de, www.geomayenne.fr, www.mapping.glasgow.gov.uk, www.mozgis.gov.mz, www.ogd.stadt-zuerich.ch, www.wms.nrw.de
  - ags.dep.state.fl.us said: HTTP 500: "Application Error - ArcGIS Web Adaptor Could not access any server machines. Please contact your system administrator."
  - arcgis.argyll-bute.gov.uk said: HTTP 503: "Argyll and Bute Council - Website Maintenance Page - Argyll and Bute Council Realising our Potential Together Down for essential maintenance Sorry, we're doing..."
  - ca.dep.state.fl.us said: HTTP 500: "Application Error - ArcGIS Web Adaptor Could not access any server machines. Please contact your system administrator."
  - climate.discomap.eea.europa.eu said: HTTP 403: "403 Forbidden - 403 Forbidden Microsoft-Azure-Application-Gateway/v2"
  - copernicus.discomap.eea.europa.eu said: HTTP 403: "403 Forbidden - 403 Forbidden Microsoft-Azure-Application-Gateway/v2"
  - g3w-suite.comune.capannori.lu.it said: no answer (TimeoutError)
  - geo.umbriaterritorio.it said: no answer (ClientOSError)
  - geodatenportal.sachsen-anhalt.de said: no answer (TimeoutError)
  - geodienste.bremen.de said: no answer (TimeoutError)
  - geodienste.ch said: HTTP 403: "Forbidden"
  - geodienste.hamburg.de said: no answer (TimeoutError)
  - geomayenne.fr said: HTTP 403: "Request unsuccessful. Incapsula incident ID: 1015000210791207688-591688485903467894"
  - geos.sazp.sk said: no answer (ClientConnectorCertificateError)
  - geoserver-ucvv.055055.it said: no answer (TimeoutError)
  - geoserver.055055.it said: no answer (TimeoutError)
  - geoserver.aachen.de said: no answer (TimeoutError)
  - geoservices.wallonie.be said: no answer (ClientConnectorCertificateError)
  - geospat.gatech.edu said: no answer (TimeoutError)
  - gh.space.gov.rw said: no answer (ClientConnectorCertificateError)
  - gis.cityofredlands.org said: HTTP 403: "Attention Required! | Cloudflare - Please enable cookies. Sorry, you have been blocked You are unable to access cityofredlands.org Why have I been blocked?..."
  - gis.deq.wyo.gov said: no answer (ClientOSError)
  - gis.forest-atlas.org said: HTTP 503: "503 Service Temporarily Unavailable - 503 Service Temporarily Unavailable"
  - gis.nola.gov:6080 said: no answer (TimeoutError)
  - gis.nola.gov:6443 said: no answer (TimeoutError)
  - gis.srwmd.state.fl.us said: no answer (TimeoutError)
  - gisservices.countyofessex.ca said: no answer (TimeoutError)
  - iip.ekoportal.gov.pl said: HTTP 403, empty body
  - image.discomap.eea.europa.eu said: HTTP 403: "403 Forbidden - 403 Forbidden Microsoft-Azure-Application-Gateway/v2"
  - land.discomap.eea.europa.eu said: HTTP 403: "403 Forbidden - 403 Forbidden Microsoft-Azure-Application-Gateway/v2"
  - mappe.cittametropolitana.fi.it said: no answer (TimeoutError)
  - maps.cityofrochester.gov said: no answer (TimeoutError)
  - maps.etcog.org said: no answer (TimeoutError)
  - mapy.geology.cz said: no answer (TimeoutError)
  - oceandata.rad.rutgers.edu said: no answer (TimeoutError)
  - risegis.ri.gov said: no answer (ClientOSError)
- Publisher text changes today: 12 datasets. 12 sent for re-tagging (~$0.00).

## Hosts with most failing endpoints

- ingtgeo.gov.cv: 2,369
- vector.sitg.ge.ch: 2,072
- oceandata.rad.rutgers.edu: 1,927
- dados.gov.pt: 1,787
- geoservices.wallonie.be: 1,283
- geodienste.hamburg.de: 1,158
- www.mozgis.gov.mz: 1,011
- ide.cime.es: 916
- wms.geo.bs.ch: 888
- wms.geo.ag.ch: 869
- wms.inspire.geoportail.lu: 832
- www.sandbox.geomatics.gov.nt.ca: 816
- gisservices.mainroads.wa.gov.au: 731
- www.ogd.stadt-zuerich.ch: 709
- geodienste.ch: 688

Rules: curated endpoints rechecked every night; others every 7 days if resolving, every 3 if failing, every 28
if retired. Retired after 3 failed
checks over 14+ days (30 when the whole host was down). Robots.txt refusals are not failures. A service we
didn't ask keeps its last result; a first silence is held and asked again the next night; nothing retires on
silence or a refusal alone without a second look from another network.

## Re-tagging


- Requests: 12; succeeded: 12
- Model: claude-haiku-5-5 (batch rates)
- Tokens: {"input_tokens": 4814, "output_tokens": 2553, "cache_read_input_tokens": 38907, "cache_creation_input_tokens": 3537}
- **Cost: $0.00** (estimated from token counts and published batch prices)

## Hosted OpenStreetMap copy

- Lifecycle rules on atlas-data: 2
  - `Default Multipart Abort Rule`: prefix `(whole bucket)`, abort incomplete multipart uploads, enabled
  - `osm-old-releases`: prefix `osm/20`, delete after 200 days, enabled
- uk: release 2026-12-09, manifest 24 days old, oldest release pointed to 2026-12-09 (24 days)
- nl: release 2026-12-12, manifest 21 days old, oldest release pointed to 2026-12-03 (30 days), 2 carried
- au: release 2026-12-23, manifest 10 days old, oldest release pointed to 2026-12-23 (10 days)
- us: release 2026-12-15, manifest 18 days old, oldest release pointed to 2026-12-15 (18 days)

## Capacity

| | Tonight | Most in 14 nights | Limit | Share of limit |
|---|---|---|---|---|
| Index rebuild, peak memory | 4,968 MB | 5,422 MB | 15,983 MB | 34% |
| Sweep job, minutes | 157.1 min | 251.1 min | 350.0 min | 72% |

Index rebuild took 3.7 min; the service checks 146.9 min. History in capacity.csv.

Started by: Cloudflare's cron (atlas-cron).
