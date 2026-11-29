# Spike report: UKGROUND

Run time 0.3 min; 36 HTTP requests; 0 blocked by robots.txt.

## Coverage
- Catalogues harvested: 0/0 (records linking to services: 0)
- ArcGIS server roots reachable: 0/0
- Services crawled OK: 0/0 (skipped for time: 0); by type {}
- **Layers found: 37** ({'landing': 17, 'arcgis-featureserver': 10, 'wfs': 5, 'arcgis-mapserver': 4, 'wms': 1})
- Distinct title+publisher (rough dedupe): 17

## Metadata quality
- Abstract of 50+ chars: 100%
- Any licence/constraints text: 100%; recognised open licence: 38%
- Keywords: 100%; WGS84 extent: 100%
- Linked to a catalogue record: 0%
- Code-like layer titles (before using catalogue names): 0%; junk-flagged: 0%
- **Declares an ISO theme (directly or via INSPIRE/DGU crosswalk): 8%** {'none': 34, 'keyword': 3}
- Publisher type: {'public-body': 25, 'local-gov': 12}

## Datasets (endpoints grouped)
- **Datasets: 17** from 37 endpoints; passing: 17
- Reachable by more than one protocol: 17
- Endpoints per dataset: {2: 15, 3: 1, 4: 1}
- Grouping rules used: {'catalogue': 14, 'arcgis-ogc': 4}
- Role (all / passing): {'data': 17} / {'data': 17}
- Capabilities offered: {'query': 16, 'download': 3, 'feature-info': 1, 'render': 1}

## Coverage and detail
- Coverage level (from extent): {'national': 17, 'local': 12, 'regional': 8}
- Extent source: {'curated': 37}; suspect-extent flags: {}
- Endpoints that allow browser access (CORS): 0
- Detail estimate source: {'none': 32, 'stated': 5}
- Detail level, all layers: {'unknown': 32, '1:100k': 3, '1:2M': 2}
- Detail level, passing layers: {'unknown': 32, '1:100k': 3, '1:2M': 2}

## Liveness (sample, up to 2 layers per service)
- {'ok': 36, 'unchecked': 1}
- Returns data: 1.0; returns data or valid empty: 1.0

## Quality bar
- **Pass: 37 layers (100%)**; distinct among passing: 17
- Score median 92.0; bands {'[80, 101)': 37}

## Size
- layers.parquet: 0.07 MB for 37 layers

## Top service errors

AI-tag agreement is not in this run (needs the API key); it comes next.
