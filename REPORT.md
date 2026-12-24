# Spike report: CURATED

Run time 2.1 min; 717 HTTP requests; 17 blocked by robots.txt.

## Coverage
- Catalogues harvested: 0/0 (records linking to services: 0)
- ArcGIS server roots reachable: 0/0
- Services crawled OK: 0/0 (skipped for time: 0); by type {}
- **Layers found: 561** ({'landing': 218, 'arcgis-featureserver': 149, 'arcgis-mapserver': 60, 'wfs': 53, 'api': 25, 'wms': 20, 'cloud': 13, 'arcgis-imageserver': 9, 'ogc-api-features': 8, 'wcs': 4, 'opendap': 1, 'download': 1})
- Distinct title+publisher (rough dedupe): 295

## Metadata quality
- Abstract of 50+ chars: 100%
- Any licence/constraints text: 99%; recognised open licence: 76%
- Keywords: 100%; WGS84 extent: 100%
- Linked to a catalogue record: 0%
- Code-like layer titles (before using catalogue names): 0%; junk-flagged: 0%
- **Declares an ISO theme (directly or via INSPIRE/DGU crosswalk): 10%** {'none': 503, 'keyword': 58}
- Publisher type: {'central-gov': 207, 'public-body': 176, 'regional-gov': 89, 'international': 39, 'business': 20, 'local-gov': 12, 'academic': 12, 'civil-society': 4, 'curated-collection': 2}

## Datasets (endpoints grouped)
- **Datasets: 295** from 561 endpoints; passing: 292
- Reachable by more than one protocol: 224
- Endpoints per dataset: {1: 64, 2: 207, 3: 17, 4: 3, 5: 4}
- Grouping rules used: {'catalogue': 213, 'arcgis-ogc': 21, 'title-extent': 6}
- Role (all / passing): {'data': 264, 'elevation': 31} / {'data': 261, 'elevation': 31}
- Capabilities offered: {'query': 248, 'download': 128, 'render': 50, 'sample': 43, 'feature-info': 16, 'tiles': 8, 'cloud': 6, 'pixels': 4, 'catalog': 1, 'raster-functions': 1}

## Coverage and detail
- Coverage level (from extent): {'national': 241, 'global': 129, 'regional': 116, 'continental': 56, 'local': 19}
- Extent source: {'curated': 561}; suspect-extent flags: {}
- Endpoints that allow browser access (CORS): 0
- Detail estimate source: {'none': 500, 'pixel-size': 38, 'stated': 23}
- Detail level, all layers: {'unknown': 500, '1:2M': 31, '1:100k': 10, '1:5k': 8, '1:500k': 6, '1:25k': 6}
- Detail level, passing layers: {'unknown': 491, '1:2M': 31, '1:100k': 10, '1:5k': 8, '1:500k': 6, '1:25k': 6}

## Liveness (sample, up to 2 layers per service)
- {'ok': 437, 'unchecked': 111, 'fail': 13}
- Returns data: 0.971; returns data or valid empty: 0.971

## Quality bar
- **Pass: 552 layers (98%)**; distinct among passing: 292
- Score median 95.0; bands {'[70, 80)': 28, '[80, 101)': 533}

## Size
- layers.parquet: 0.22 MB for 561 layers

## Top service errors

AI-tag agreement is not in this run (needs the API key); it comes next.
