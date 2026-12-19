# Liveness sweep 2026-12-19

## Checks

- Note: Hosts wholly down: 91 holding 21,886 endpoints; overall resolving 95.0%
- Note: Curated endpoints not answering: 7, no change since the last run
- Note: Curated endpoints failing long enough to retire: 7, no change since the last run

- Services checked today: 21,136 of 21,136 due (197.7 min, 49,122 requests)
- Service results today: ok 19,272, fail 1,853, robots 11
- Endpoints checked today: 68,829: ok 58,609, fail 5,041, host-down 4,130, missing 912, unmatched 126, robots 11
- Second look (slow retry of failed services): 59 of 1,463 answered

- **Curated endpoints not answering: 7.** Tobler names these directly, so each needs a look today (a moved layer means repointing the record and pinning its id in vocab/record_ids.yaml):
  - 2aa46121508c506a fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-19 06:45:20 UTC You Browser...")
  - 396d3904b71f7349 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-19 06:45:20 UTC You Browser...")
  - 6687b431d240e1c5 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-19 06:45:20 UTC You Browser...")
  - 70c9684b9b239e17 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-19 06:45:20 UTC You Browser...")
  - b2ee5931a554b370 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-19 06:45:20 UTC You Browser...")
  - c5bf5efd023d90cc fail (HTTP 404; since 2026-11-19): https://www.landmarkmap.org/data (said today: HTTP 404: "404: This page could not be found - 404 This page could not be found .")
  - e33f7be1786fa951 fail (HTTP 522; since 2026-12-02): https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (said today: HTTP 522: "tceq.texas.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-19 06:45:20 UTC You Browser...")

- Published endpoints: 578,125; checked at least once: 578,125 (100%)
- **Resolving at last check: 95.0%** of checked endpoints that aren't retired (target 98%)
- **Resolving without wholly-down hosts: 98.7%** (floor 97%; atlas/watch.py). Wholly down (50%+ of 20+ endpoints failing at last check): 91 hosts holding 21,886 endpoints, 0 of them with curated records. Largest: ingtgeo.gov.cv 2,442, gisservices.mainroads.wa.gov.au 1,951, oceandata.rad.rutgers.edu 1,927, ide.cime.es 1,534, cgsarcimage.mines.edu 965, www.sandbox.geomatics.gov.nt.ca 921, lithospheric-mantle.gs.cloud.ga.gov.au 727, www.ogd.stadt-zuerich.ch 711
- By protocol: api 100.0%, arcgis-featureserver 95.6%, arcgis-imageserver 71.9%, arcgis-mapserver 89.5%, arcgis-vectortileserver 97.8%, cloud 100.0%, download 85.7%, geojson 100.0%, landing 98.5%, ogc-api-features 100.0%, opendap 0.0%, wcs 83.5%, wfs 97.9%, wms 97.4%, wmts 87.1%
- Data checks on record (one sampled layer per service per visit): ok 293,678, unchecked 9,097, fail 6,736, empty 1,379
- Retired: 5,579 endpoints (395 today); revived today: 4
- **Curated endpoints failing long enough to retire: 7.** The sweep never retires a curated record; each needs a look: 70c9684b9b239e17 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); 6687b431d240e1c5 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); e33f7be1786fa951 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); b2ee5931a554b370 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); 2aa46121508c506a https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); 396d3904b71f7349 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer (failing since 2026-12-02); c5bf5efd023d90cc https://www.landmarkmap.org/data (failing since 2026-11-19)
- Failing but not yet retired: 27,335
- Hosts down today (80%+ of 20+ services failed): ags.geology.sk, bio.discomap.eea.europa.eu, cgsarcimage.mines.edu, climate.discomap.eea.europa.eu, dados.gov.pt, geospat.gatech.edu, gh.space.gov.rw, gis.dublin.ca.gov, gis.forest-atlas.org, gis.georgetown.org, gis.nola.gov:6443, gisweb.cityoflivermore.net, land.discomap.eea.europa.eu, oceandata.rad.rutgers.edu, risegis.ri.gov, sgi2.isprambiente.it, terra.library.brocku.ca, tharcgis2.thewoodlands-tx.gov, wms.geo.ag.ch, www.appstest.geomatics.gov.nt.ca, www.ogd.stadt-zuerich.ch, www.sandbox.geomatics.gov.nt.ca
  - ags.geology.sk said: no answer (TimeoutError)
  - bio.discomap.eea.europa.eu said: no answer (ClientResponseError)
  - cgsarcimage.mines.edu said: no answer (TimeoutError)
  - climate.discomap.eea.europa.eu said: no answer (ClientResponseError)
  - dados.gov.pt said: no answer (TimeoutError)
  - geospat.gatech.edu said: no answer (TimeoutError)
  - gh.space.gov.rw said: HTTP 200, empty body
  - gis.dublin.ca.gov said: HTTP 200: "Sign In - JavaScript must be enabled to sign in"
  - gis.forest-atlas.org said: HTTP 503: "503 Service Temporarily Unavailable - 503 Service Temporarily Unavailable"
  - gis.georgetown.org said: HTTP 404: "Not Found - Not Found HTTP Error 404. The requested resource is not found."
  - gis.nola.gov:6443 said: no answer (TimeoutError)
  - gisweb.cityoflivermore.net said: no answer (ClientConnectorCertificateError)
  - land.discomap.eea.europa.eu said: no answer (ClientResponseError)
  - oceandata.rad.rutgers.edu said: no answer (TimeoutError)
  - risegis.ri.gov said: no answer (ClientConnectorError)
  - sgi2.isprambiente.it said: HTTP 502: "502 - Risposta non valida ricevuta dal server Web in funzione come server proxy o gateway. - Errore del server 502 - Risposta non valida ricevuta dal server..."
  - terra.library.brocku.ca said: HTTP 403: "Just a moment... - Enable JavaScript and cookies to continue"
  - tharcgis2.thewoodlands-tx.gov said: HTTP 522: "thewoodlands-tx.gov | 522: Connection timed out - Connection timed out Error code 522 Visit cloudflare.com for more information. 2026-12-19 06:45:20 UTC You..."
  - wms.geo.ag.ch said: HTTP 473: "Kanton Aargau — Kein Zugriff - Hauptmenü Kanton Aargau Logo Kanton Aargau Hinweis Wir optimieren unsere Sicherheit! Daher ist die gewünschte Applikation über..."
  - www.appstest.geomatics.gov.nt.ca said: no answer (ClientConnectorDNSError)
  - www.ogd.stadt-zuerich.ch said: no answer (TimeoutError)
  - www.sandbox.geomatics.gov.nt.ca said: no answer (ClientConnectorDNSError)
- Publisher text changes today: 29 datasets. 29 sent for re-tagging (~$0.00).

## Hosts with most failing endpoints

- ingtgeo.gov.cv: 2,442
- gisservices.mainroads.wa.gov.au: 1,951
- oceandata.rad.rutgers.edu: 1,927
- ide.cime.es: 1,534
- gis.ngdc.noaa.gov: 1,061
- cgsarcimage.mines.edu: 965
- www.sandbox.geomatics.gov.nt.ca: 921
- dados.gov.pt: 847
- lithospheric-mantle.gs.cloud.ga.gov.au: 727
- www.ogd.stadt-zuerich.ch: 711
- www.appstest.geomatics.gov.nt.ca: 691
- gis.forest-atlas.org: 688
- geodienste.komm.one: 417
- gh.space.gov.rw: 406
- land.discomap.eea.europa.eu: 403

Rules: curated endpoints rechecked every night; others every 7 days if resolving, every 3 if failing, every 28
if retired. Retired after 3 failed
checks over 14+ days (30 when the whole host was down). Robots.txt refusals are not failures.

## Re-tagging


- Requests: 29; succeeded: 29
- Model: claude-haiku-5-5 (batch rates)
- Tokens: {"input_tokens": 15999, "output_tokens": 6083, "cache_read_input_tokens": 99036, "cache_creation_input_tokens": 3537}
- **Cost: $0.00** (estimated from token counts and published batch prices)

## Hosted OpenStreetMap copy

- Lifecycle rules on atlas-data: 2
  - `Default Multipart Abort Rule`: prefix `(whole bucket)`, abort incomplete multipart uploads, enabled
  - `osm-old-releases`: prefix `osm/20`, delete after 200 days, enabled
- uk: release 2026-12-09, manifest 10 days old, oldest release pointed to 2026-12-09 (10 days)
- nl: release 2026-12-12, manifest 7 days old, oldest release pointed to 2026-12-03 (16 days), 2 carried
- au: release 2026-12-05, manifest 14 days old, oldest release pointed to 2026-11-30 (19 days), 3 carried
- us: release 2026-12-15, manifest 4 days old, oldest release pointed to 2026-12-15 (4 days)

## Capacity

| | Tonight | Most in 14 nights | Limit | Share of limit |
|---|---|---|---|---|
| Index rebuild, peak memory | 5,132 MB | 5,399 MB | 15,701 MB | 34% |
| Sweep job, minutes | 207.4 min | 245.7 min | 350.0 min | 70% |

Index rebuild took 3.1 min; the service checks 197.8 min. History in capacity.csv.

Started by: Cloudflare's cron (atlas-cron).
