# Spike report: CURATED

Run time 3.7 min; 695 HTTP requests; 17 blocked by robots.txt.

## Coverage
- Catalogues harvested: 0/0 (records linking to services: 0)
- ArcGIS server roots reachable: 0/0
- Services crawled OK: 0/0 (skipped for time: 0); by type {}
- **Layers found: 527** ({'landing': 209, 'arcgis-featureserver': 142, 'arcgis-mapserver': 58, 'wfs': 51, 'api': 24, 'wms': 20, 'arcgis-imageserver': 9, 'ogc-api-features': 6, 'wcs': 4, 'cloud': 2, 'opendap': 1, 'download': 1})
- Distinct title+publisher (rough dedupe): 277

## Metadata quality
- Abstract of 50+ chars: 100%
- Any licence/constraints text: 100%; recognised open licence: 76%
- Keywords: 100%; WGS84 extent: 100%
- Linked to a catalogue record: 0%
- Code-like layer titles (before using catalogue names): 0%; junk-flagged: 0%
- **Declares an ISO theme (directly or via INSPIRE/DGU crosswalk): 11%** {'none': 469, 'keyword': 58}
- Publisher type: {'central-gov': 190, 'public-body': 171, 'regional-gov': 87, 'international': 39, 'business': 20, 'local-gov': 12, 'civil-society': 4, 'academic': 2, 'curated-collection': 2}

## Datasets (endpoints grouped)
- **Datasets: 277** from 527 endpoints; passing: 274
- Reachable by more than one protocol: 215
- Endpoints per dataset: {1: 58, 2: 197, 3: 16, 4: 3, 5: 3}
- Grouping rules used: {'catalogue': 201, 'arcgis-ogc': 21, 'title-extent': 6}
- Role (all / passing): {'data': 246, 'elevation': 31} / {'data': 243, 'elevation': 31}
- Capabilities offered: {'query': 234, 'download': 118, 'render': 49, 'sample': 40, 'feature-info': 16, 'tiles': 8, 'pixels': 4, 'cloud': 2, 'catalog': 1, 'raster-functions': 1}

## Coverage and detail
- Coverage level (from extent): {'national': 226, 'regional': 116, 'global': 115, 'continental': 51, 'local': 19}
- Extent source: {'curated': 527}; suspect-extent flags: {}
- Endpoints that allow browser access (CORS): 0
- Detail estimate source: {'none': 480, 'pixel-size': 28, 'stated': 19}
- Detail level, all layers: {'unknown': 480, '1:2M': 21, '1:100k': 10, '1:5k': 8, '1:500k': 6, '1:25k': 2}
- Detail level, passing layers: {'unknown': 471, '1:2M': 21, '1:100k': 10, '1:5k': 8, '1:500k': 6, '1:25k': 2}

## Liveness (sample, up to 2 layers per service)
- {'ok': 409, 'unchecked': 107, 'fail': 11}
- Returns data: 0.974; returns data or valid empty: 0.974

## Quality bar
- **Pass: 518 layers (98%)**; distinct among passing: 274
- Score median 95.0; bands {'[70, 80)': 28, '[80, 101)': 499}

## Size
- layers.parquet: 0.2 MB for 527 layers

## Top service errors

AI-tag agreement is not in this run (needs the API key); it comes next.
