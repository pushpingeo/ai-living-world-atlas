# Spike report: CURATED

Run time 2.2 min; 706 HTTP requests; 17 blocked by robots.txt.

## Coverage
- Catalogues harvested: 0/0 (records linking to services: 0)
- ArcGIS server roots reachable: 0/0
- Services crawled OK: 0/0 (skipped for time: 0); by type {}
- **Layers found: 537** ({'landing': 212, 'arcgis-featureserver': 147, 'arcgis-mapserver': 58, 'wfs': 52, 'api': 25, 'wms': 20, 'arcgis-imageserver': 9, 'ogc-api-features': 6, 'wcs': 4, 'cloud': 2, 'opendap': 1, 'download': 1})
- Distinct title+publisher (rough dedupe): 284

## Metadata quality
- Abstract of 50+ chars: 100%
- Any licence/constraints text: 99%; recognised open licence: 76%
- Keywords: 100%; WGS84 extent: 100%
- Linked to a catalogue record: 0%
- Code-like layer titles (before using catalogue names): 0%; junk-flagged: 0%
- **Declares an ISO theme (directly or via INSPIRE/DGU crosswalk): 11%** {'none': 479, 'keyword': 58}
- Publisher type: {'central-gov': 195, 'public-body': 176, 'regional-gov': 87, 'international': 39, 'business': 20, 'local-gov': 12, 'civil-society': 4, 'academic': 2, 'curated-collection': 2}

## Datasets (endpoints grouped)
- **Datasets: 284** from 537 endpoints; passing: 281
- Reachable by more than one protocol: 218
- Endpoints per dataset: {1: 62, 2: 200, 3: 16, 4: 3, 5: 3}
- Grouping rules used: {'catalogue': 204, 'arcgis-ogc': 21, 'title-extent': 6}
- Role (all / passing): {'data': 253, 'elevation': 31} / {'data': 250, 'elevation': 31}
- Capabilities offered: {'query': 241, 'download': 122, 'render': 49, 'sample': 40, 'feature-info': 16, 'tiles': 8, 'pixels': 4, 'cloud': 2, 'catalog': 1, 'raster-functions': 1}

## Coverage and detail
- Coverage level (from extent): {'national': 235, 'regional': 116, 'global': 115, 'continental': 52, 'local': 19}
- Extent source: {'curated': 537}; suspect-extent flags: {}
- Endpoints that allow browser access (CORS): 0
- Detail estimate source: {'none': 490, 'pixel-size': 28, 'stated': 19}
- Detail level, all layers: {'unknown': 490, '1:2M': 21, '1:100k': 10, '1:5k': 8, '1:500k': 6, '1:25k': 2}
- Detail level, passing layers: {'unknown': 481, '1:2M': 21, '1:100k': 10, '1:5k': 8, '1:500k': 6, '1:25k': 2}

## Liveness (sample, up to 2 layers per service)
- {'ok': 417, 'unchecked': 107, 'fail': 13}
- Returns data: 0.97; returns data or valid empty: 0.97

## Quality bar
- **Pass: 528 layers (98%)**; distinct among passing: 281
- Score median 95.0; bands {'[70, 80)': 29, '[80, 101)': 508}

## Size
- layers.parquet: 0.21 MB for 537 layers

## Top service errors

AI-tag agreement is not in this run (needs the API key); it comes next.
