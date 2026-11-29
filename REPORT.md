# Curated refresh, 2026-11-29

460 curated endpoints: 181 read, 8 failed, 271 not read (landing pages, downloads, APIs, hosted files, robots.txt). Licence text read on 127; fields on 165; counts on 158.

## Alerts

None.

## Big count changes (25% or more)

- **uk-south-west-water-storm-overflows-live:0** https://services-eu1.arcgis.com/OMdMOtfhATJPcHe3/arcgis/rest/services/NEH_outlets_PROD/FeatureServer/0: 846 -> 1,342
- **uk-scottish-water-storm-overflows-live:0** https://services3.arcgis.com/Bb8lfThdhugyc4G3/arcgis/rest/services/Scottish_Water_Storm_Overflow_Activity/FeatureServer/0: 2,091 -> 1,273

## Not read: robots.txt bars us

- us-fema-nfhl-flood-hazard-zones:0 https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28
- us-tx-tceq-capture-zone-2yr:0 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer/11
- us-tx-tceq-capture-zone-5yr:0 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer/12
- us-tx-tceq-capture-zone-20yr:0 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer/14
- us-tx-tceq-capture-zone-50yr:0 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer/15
- us-tx-tceq-capture-zone-100yr:0 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer/16
- us-tx-tceq-capture-zone-half-mile:0 https://gisweb.tceq.texas.gov/arcgis/rest/services/SWAPV/SourceWaterAssessment_PRD/MapServer/17
- worldbank-ship-density-global:0 https://tiledimageservices.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/Global_Ship_Density_Global/ImageServer
- worldbank-ship-density-commercial:0 https://tiledimageservices.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/Global_Ship_Density_Commercial/ImageServer
- worldbank-ship-density-fishing:0 https://tiledimageservices.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/Global_Ship_Density_Fishing/ImageServer
- worldbank-ship-density-oil-and-gas:0 https://tiledimageservices.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/Global_Ship_Density_Oil_and_Gas/ImageServer
- worldbank-ship-density-passenger:0 https://tiledimageservices.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/Global_Ship_Density_Passenger/ImageServer
- worldbank-ship-density-leisure:0 https://tiledimageservices.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/Global_Ship_Density_Leisure/ImageServer

## Failed reads

- au-vic-epa-priority-sites:0 (wfs): HTTP 504
- au-vic-epa-priority-sites-areas:0 (wfs): HTTP 504
- eea-cdda-national-sites:0 (arcgis-mapserver): HTTP 0 TimeoutError:
- eea-cdda-national-sites:1 (arcgis-mapserver): HTTP 0 TimeoutError:
- eea-natura2000-birds-sites:0 (arcgis-mapserver): HTTP 0 TimeoutError:
- eea-natura2000-birds-sites:1 (arcgis-mapserver): HTTP 0 TimeoutError:
- eea-natura2000-habitats-sites:0 (arcgis-mapserver): HTTP 0 TimeoutError:
- eea-natura2000-habitats-sites:1 (arcgis-mapserver): HTTP 0 TimeoutError:

## Smaller count changes

- uk-yorkshire-water-storm-overflows-live:0: 2,178 -> 1,896

The sweep checks every night that curated layers answer; this reads what they say. Licence changes are for a person to read: update `vocab/licence_overrides.yaml` if the terms really changed.
