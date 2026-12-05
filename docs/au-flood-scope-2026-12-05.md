# Australian flood: what each state publishes (5 Dec 2026)

Rob's yes (5 Dec 18:29): "if we can find state level data that would be useful". There is no national flood service, so
this is a state-by-state pack, `vocab/seeds/au-flood.yaml`, keyword `au-flood`, concept `flood-risk`. Checked with probe
round 79 (GitHub's runners), the workspace (Victoria and DataWA answer it directly) and an mcp-ask of what the live
atlas returns for `flood-risk` around each capital. Not built yet: queue item 5 in HANDOVER.md.

## What the live atlas returns today (mcp-ask, 5 Dec 18:33, 15 km around each capital)

| Capital | What comes back |
|---|---|
| Sydney | NSW planning flood layers (crawled, licence "not stated"): good material, wrong licence |
| Brisbane | 338 matches, the top dozen all superseded Brisbane City Plan versions. Queensland's statewide overlay doesn't show |
| Melbourne | Nothing Victorian; a NSW layer and global ones. **Nothing useful** |
| Perth | DWER's floodplain mapping (crawled). **Not open** (see WA below) |
| Adelaide | City of Unley's flood areas only |
| Hobart | Tasmania's TSFM calibration rasters and TasWater summary |
| Darwin | Global layers only (and FEMA's US layer, which shouldn't be there) |
| Canberra | ACT 1% AEP extent and depth (CC BY 4.0, crawled, on ArcGIS Online) |

## The pack, state by state

| State | Record | Endpoint | Licence | Coverage | Notes |
|---|---|---|---|---|---|
| NSW | EPI Flood planning (`Planning/Hazard/MapServer/1`) | ArcGIS MapServer, 629 features, GDA94 | CC BY 4.0 (data.nsw "EPI - Flood"; data.gov.au copy says CC BY 3.0 AU) | Councils whose LEP maps flood planning land | Planning designation, not a flood model. Class field gives 1% AEP extent, Flood Planning Area etc. Id `5f6e05bf9b04db56` keeps its crawled id |
| NSW | Flood Data Portal studies | per study | mixed | per study | Leave out: hundreds of study-level layers |
| QLD | Queensland Floodplain Assessment Overlay (`AdminBoundariesFramework/MapServer/15`) | ArcGIS, 118 features (one per sub-basin) | CC BY 4.0 (data.qld package, read 5 Dec) | Whole state | Interim 2013 assessment; superseded where councils have detailed studies. Say so in the record |
| VIC | Planning flood overlays: LSIO, FO, SBO (UFZ zone) from Vicmap Planning `plan_overlay` | WFS (GeoServer, opendata.maps.vic.gov.au), 42,607 features | CC BY 4.0 (Vicmap) | Whole state, every planning scheme | **Needs a Worker change**: GeoServer refuses BBOX with CQL_FILTER, so the box must go into the filter (`BBOX(geom,...) AND scheme_code IN (...)`). Checked by hand: 27 overlays around the Maribyrnong. The statewide 1% AEP extent (FLOOD_EXTENT_1PC_AEP) is download-only (Datashare) |
| VIC | Flood history (`vic_flood_history_public`) | WFS | CC BY 4.0 | Observed floods | Optional second record |
| WA | DWER floodplain mapping (DWER-020, -014, -003…) | ArcGIS (SLIP Water) | **DataWA Active Acceptance: internal use only; publication or "further display" needs DWER's permission** | Mapped rivers | Not open. Same terms as the WA heritage registers. Leave out, or ask DWER |
| SA | No statewide service | | | | DEW's Flood Awareness Map is a viewer; Planning and Design Code flood overlays (Hazards (Flooding)) not checked yet. City of Unley's layers only |
| TAS | TSFM design flood events (`Public/SES_FloodMapping/MapServer`) | ArcGIS **raster** layers: depth, hazard, velocity, level for 2%, 1%, 0.5% AEP and 1% with climate change, riverine and overland | CC BY 4.0 (SES) | Whole state except King Island, Gordon-Franklin, Furneaux, Macquarie | Values at a point (identify), like the other values records: "1% AEP riverine depth here: 0.4 m" |
| ACT | 1% AEP flood extent (`ACTGOV_FLOOD_EXTENT/FeatureServer/0`, ArcGIS Online) | ArcGIS | CC BY 4.0 | Canberra's main catchments | Already crawled, id `171e0e02a823e5a3`. The old data4.actmapi folder is gone |
| NT | No territory-wide layer | | | | Town studies only (Alice Springs etc.) on NR Maps; not found as services |
| National | AFRIP (Geoscience Australia) | The old GeoServer now redirects to a Digital Atlas item | | Studies up to 2018 | Not worth a record |

## What it would give Tobler

Statewide answers for NSW (where councils have mapped it), Queensland (interim), Victoria (planning overlays), Tasmania
(modelled depth) and the ACT. WA is held back by its terms. SA and the NT have nothing statewide. A screen should say
"no statewide flood layer" there, not "no flood risk".

## To build (one sitting)

1. Worker: for WFS endpoints with `info.cql`, send `CQL_FILTER=BBOX(<geom>, x0,y0,x1,y1,'CRS:84') AND <cql>` and no
   `bbox` parameter. Contract note first (no field changes).
2. Seed `au-flood.yaml`: NSW, QLD, VIC (two), TAS (values, four or five layers), ACT. Licence overrides. Pins for the
   crawled ids.
3. spike-curated run, tag run (pennies), check, publish; `fetch_features` in each capital.
