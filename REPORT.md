# Spike report: USGOV-2027-01

Run time 32.5 min; 119238 HTTP requests; 0 blocked by robots.txt.

## Coverage
- Catalogues harvested: 0/0 (records linking to services: 0)
- ArcGIS server roots reachable: 0/0
- Services crawled OK: 34290/34403 (skipped for time: 0); by type {'arcgis-vectortileserver': 257, 'arcgis-imageserver': 44, 'arcgis-mapserver': 3839, 'arcgis-featureserver': 30150}
- **Layers found: 63278** ({'arcgis-featureserver': 56441, 'arcgis-mapserver': 6536, 'arcgis-vectortileserver': 257, 'arcgis-imageserver': 44})
- Distinct title+publisher (rough dedupe): 47454

## Metadata quality
- Abstract of 50+ chars: 43%
- Any licence/constraints text: 38%; recognised open licence: 4%
- Keywords: 3%; WGS84 extent: 99%
- Linked to a catalogue record: 53%
- Code-like layer titles (before using catalogue names): 50%; junk-flagged: 10%
- **Declares an ISO theme (directly or via INSPIRE/DGU crosswalk): 0%** {'none': 63201, 'keyword': 77}
- Publisher type: {'central-gov': 40346, 'regional-gov': 22932}

## Datasets (endpoints grouped)
- **Datasets: 56083** from 63278 endpoints; passing: 14893
- Reachable by more than one protocol: 433
- Endpoints per dataset: {1: 52229, 2: 2545, 3: 563, 4: 273, 5: 122, 6: 95, 7: 50, 8: 206}
- Grouping rules used: {'title-extent': 3814, 'catalogue': 32, 'arcgis-pair': 15}
- Role (all / passing): {'data': 55604, 'elevation': 334, 'imagery': 74, 'basemap': 71} / {'data': 14639, 'elevation': 189, 'imagery': 42, 'basemap': 23}
- Capabilities offered: {'query': 49372, 'download': 6438, 'tiles': 5969, 'render': 5714, 'time': 492}

## Coverage and detail
- Coverage level (from extent): {'national': 20583, 'regional': 14694, 'local': 13062, 'global': 9241, 'continental': 4797, 'unknown': 901}
- Extent source: {'declared': 56584, 'measured': 6694}; suspect-extent flags: {'world': 6589, 'shared-default': 4324}
- Endpoints that allow browser access (CORS): 63278
- Detail estimate source: {'none': 59048, 'display': 2412, 'stated': 1649, 'tile-cache': 125, 'pixel-size': 44}
- Detail level, all layers: {'unknown': 59048, '1:500k': 1291, '1:25k': 925, '1:2M': 878, '1:100k': 835, '1:5k': 188, 'coarser': 113}
- Detail level, passing layers: {'unknown': 15116, '1:500k': 406, '1:25k': 389, '1:100k': 266, '1:2M': 247, '1:5k': 60, 'coarser': 47}

## Liveness (sample, up to 2 layers per service)
- {'ok': 32708, 'unchecked': 27516, 'fail': 2335, 'empty': 719}
- Returns data: 0.915; returns data or valid empty: 0.935

## Quality bar
- **Pass: 16531 layers (26%)**; distinct among passing: 13568
- Score median 66.0; bands {'[40, 50)': 183, '[50, 60)': 19870, '[60, 70)': 15373, '[70, 80)': 10187, '[80, 101)': 17665}

## Size
- layers.parquet: 29.57 MB for 63278 layers

## Top service errors
- {'code': N, 'message': 'Token Required', 'messageCode': 'G: 60
- {'code': N, 'message': 'Invalid URL', 'details': ['Invalid: 48
- TimeoutError: : 2
- {'code': N, 'message': 'Token Required.', 'details': None}: 1
- {'code': N, 'message': 'Item does not exist or is inaccess: 1
- HTTP N: 1

AI-tag agreement is not in this run (needs the API key); it comes next.
