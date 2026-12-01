# figshare 7638134
title: Travel time to cities and ports in the year 2015
doi: 10.6084/m9.figshare.7638134.v4; version 4; published 2022-10-13T06:27:38Z; modified 2023-05-30T12:05:15Z
licence (as the record gives it): {"value": 1, "name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/"}

description:
<p><strong>The dataset and the validation are fully described in a Nature Scientific Data Descriptor </strong><a href="https://www.nature.com/articles/s41597-019-0265-5" target="_blank"><strong>https://www.nature.com/articles/s41597-019-0265-5</strong></a><strong><br>
</strong></p>
<p><strong>If you want to use this dataset in an interactive environment, then use this link</strong></p>
<p><a href="https://mybinder.org/v2/gh/GeographerAtLarge/TravelTime/HEAD" target="_blank"><strong>https://mybinder.org/v2/gh/GeographerAtLarge/TravelTime/HEAD</strong></a></p>
<p><br></p>
<p>The following text is a summary of the information in the above Data Descriptor.</p>
<p><br></p>
<p>The dataset is a suite of global travel-time accessibility indicators for the year 2015, at approximately one-kilometre spatial resolution for the entire globe. The indicators show an estimated (and validated), land-based travel time to the nearest city and nearest port for a range of city and port sizes.</p>
<p><br></p>
<p>The datasets are in GeoTIFF format and are suitable for use in Geographic Information Systems and statistical packages for mapping access to cities and ports and for spatial and statistical analysis of the inequalities in access by different segments of the population.</p>
<p><br></p>
<p>These maps represent a unique global representation of physical access to essential services offered by cities and ports.</p>
<p><br></p>
<p><strong>The datasets</strong></p>
<p>travel_time_to_cities_x.tif (where x has values from 1 to 12)</p>
<p>The value of each pixel is the estimated travel time in minutes to the nearest urban area in 2015. There are 12 data layers based on different sets of urban areas, defined by their population in year 2015 (see PDF report).<br>
</p>
<p><br></p>
<p>travel_time_to_ports_x (x ranges from 1 to 5)<br>
</p>
<p>The value of each pixel is the estimated travel time to the nearest port in 2015. There are 5 data layers based on different port sizes.<br>
</p>
<p><br></p>
<p><strong>Format </strong>Raster Dataset, GeoTIFF, LZW compressed</p>
<p><strong>Unit </strong>Minutes<br>
</p>
<p><strong>Data type </strong>Byte (16 bit Unsigned Integer)<br>
</p>
<p><strong>No data value </strong>65535<br>
</p>
<p><strong>Flags </strong>None<br>
</p>
<p><strong>Spatial resolution</strong> 30 arc seconds<br>
</p>
<p><strong>Spatial extent<br>
</strong></p>
<p>Upper left -180, 85<br>
</p>
<p>Lower left -180, -60</p>
<p>Upper right 180, 85</p>
<p>Lower right 180, -60</p>
<p><strong>Spatial Reference System (SRS) </strong>EPSG:4326 - WGS84 - Geographic Coordinate System (lat/long)<br>
</p>
<p><strong>Temporal resolution </strong>2015<br>
</p>
<p><strong>Temporal extent </strong>Updates may follow for future years, but these are dependent on the availability of updated inputs on travel times and city locations and populations.</p>
<p><br></p>
<p><strong>Methodology </strong>Travel time to the nearest city or port was estimated using an accumulated cost function (accCost) in the gdistance R package (van Etten, 2018). This function requires two input datasets: (i) a set of locations to estimate travel time to and (ii) a transition matrix that represents the cost or time to travel across a surface.<br>
</p>
<p><br></p>
<p>The set of locations were based on populated urban areas in the 2016 version of the Joint Research Centre’s Global Human Settlement Layers (GHSL) datasets (Pesaresi and Freire, 2016) that represent low density (LDC) urban clusters and high density (HDC) urban areas (https://ghsl.jrc.ec.europa.eu/datasets.php). These urban areas were represented by points, spaced at 1km distance around the perimeter of each urban area.</p>
<p><br></p>
<p>Marine ports were extracted from the 26th edition of the World Port Index (NGA, 2017) which contains the location and physical characteristics of approximately 3,700 major ports and terminals. Ports are represented as single points</p>
<p><br></p>
<p>The transition matrix was based on the friction surface (https://map.ox.ac.uk/research-project/accessibility_to_cities) from the 2015 global accessibility map (Weiss et al, 2018).</p>
<p><br></p>
<p><strong>Code</strong></p>
<p>The R code used to generate the 12 travel time maps is included in the zip file that can be downloaded with these data layers. The processing zones are also available.</p>
<p><br></p>
<p><strong>Validation</strong></p>
<p>The underlying friction surface was validated by comparing travel times between 47,893 pairs of locations against journey times from a Google API. Our estimated journey times were generally shorter than those from the Google API. Across the tiles, the median journey time from our estimates was 88 minutes within an interquartile range of 48 to 143 minutes while the median journey time estimated by the Google API was 106 minutes within an interquartile range of 61 to 167 minutes. Across all tiles, the differences were skewed to the left and our travel time estimates were shorter than those reported by the Google API in 72% of the tiles. The median difference was −13.7 minutes within an interquartile range of −35.5 to 2.0 minutes while the absolute difference was 30 minutes or less for 60% of the tiles and 60 minutes or less for 80% of the tiles. The median percentage difference was −16.9% within an interquartile range of −30.6% to 2.7% while the absolute percentage difference was 20% or less in 43% of the tiles and 40% or less in 80% of the tiles.</p>
<p><br></p>
<p>This process and results are included in the validation zip file.</p>
<p><br></p>
<p><strong>Usage Notes</strong></p>
<p>The accessibility layers can be visualised and analysed in many Geographic Information Systems or remote sensing software such as QGIS, GRASS, ENVI, ERDAS or ArcMap, and also by statistical and modelling packages such as R or MATLAB. They can also be used in cloud-based tools for geospatial analysis such as Google Earth Engine.</p>
<p><br></p>
<p>The nine layers represent travel times to human settlements of different population ranges. Two or more layers can be combined into one layer by recording the minimum pixel value across the layers. For example, a map of travel time to the nearest settlement of 5,000 to 50,000 people could be generated by taking the minimum of the three layers that represent the travel time to settlements with populations between 5,000 and 10,000, 10,000 and 20,000 and, 20,000 and 50,000 people.</p>
<p><br></p>
<p>The accessibility layers also permit user-defined hierarchies that go beyond computing the minimum pixel value across layers. A user-defined complete hierarchy can be generated when the union of all categories adds up to the global population, and the intersection of any two categories is empty. Everything else is up to the user in terms of logical consistency with the problem at hand.</p>
<p><br></p>
<p>The accessibility layers are relative measures of the ease of access from a given location to the nearest target. While the validation demonstrates that they do correspond to typical journey times, they cannot be taken to represent actual travel times. Errors in the friction surface will be accumulated as part of the accumulative cost function and it is likely that locations that are further away from targets will have greater a divergence from a plausible travel time than those that are closer to the targets. Care should be taken when referring to travel time to the larger cities when the locations of interest are extremely remote, although they will still be plausible representations of relative accessibility. Furthermore, a key assumption of the model is that all journeys will use the fastest mode of transport and take the shortest path.</p>

24 files, 7354841484 bytes
- travel_time_to_cities_1.tif  451133922  https://ndownloader.figshare.com/files/14189804
- travel_time_to_cities_2.tif  441652102  https://ndownloader.figshare.com/files/14189807
- travel_time_to_cities_3.tif  442038696  https://ndownloader.figshare.com/files/14189810
- travel_time_to_cities_4.tif  435220807  https://ndownloader.figshare.com/files/14189816
- travel_time_to_cities_5.tif  431762883  https://ndownloader.figshare.com/files/14189819
- travel_time_to_cities_6.tif  426715454  https://ndownloader.figshare.com/files/14189825
- travel_time_to_cities_7.tif  418515893  https://ndownloader.figshare.com/files/14189831
- travel_time_to_cities_8.tif  415391003  https://ndownloader.figshare.com/files/14189837
- travel_time_to_cities_9.tif  412028412  https://ndownloader.figshare.com/files/14189840
- travel_time_to_cities_10.tif  411514170  https://ndownloader.figshare.com/files/14189843
- travel_time_to_cities_11.tif  420516009  https://ndownloader.figshare.com/files/14189849
- travel_time_to_cities_12.tif  402462348  https://ndownloader.figshare.com/files/14189852
- travel_time_to_cities_metadata.pdf  70010  https://ndownloader.figshare.com/files/14189855
- travel_time_to_ports_1.tif  453863053  https://ndownloader.figshare.com/files/14189864
- travel_time_to_ports_2.tif  450488010  https://ndownloader.figshare.com/files/14189870
- travel_time_to_ports_3.tif  446652960  https://ndownloader.figshare.com/files/14189873
- travel_time_to_ports_4.tif  445276909  https://ndownloader.figshare.com/files/14189879
- travel_time_to_ports_5.tif  442467991  https://ndownloader.figshare.com/files/14189885
- travel_time_to_ports_metadata.pdf  99160  https://ndownloader.figshare.com/files/14189888
- global_access_map_Rscript.zip  2450  https://ndownloader.figshare.com/files/15157445
- validation.zip  6758584  https://ndownloader.figshare.com/files/15157454
- zones.zip  197222  https://ndownloader.figshare.com/files/15157457
- README.txt  7918  https://ndownloader.figshare.com/files/37847109
- Metadata_Travel time to the cities and the ports in the year 2015__V02.csv  5518  https://ndownloader.figshare.com/files/37847112

## travel_time_to_cities_1.tif (451133922 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28696.9449; p1/25/50/75/99 [13.0, 176.0, 410.0, 65535.0, 65535.0]; distinct 1109; lowest [0, 1, 2, 3, 4, 5] highest [1175, 1176, 1183, 1187, 1206, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [320]
at London (-0.128, 51.507): [0]
at Glen Affric (-4.9, 57.3): [493]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [107]
at Veluwe (5.8, 52.1): [66]
at Sydney (151.21, -33.87): [6568]
at Simpson Desert (137.0, -25.0): [5960]

## travel_time_to_cities_2.tif (441652102 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28649.9378; p1/25/50/75/99 [7.0, 115.0, 272.0, 65535.0, 65535.0]; distinct 740; lowest [0, 1, 2, 3, 4, 5] highest [815, 882, 903, 924, 974, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [112]
at London (-0.128, 51.507): [91]
at Glen Affric (-4.9, 57.3): [295]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [0]
at Veluwe (5.8, 52.1): [43]
at Sydney (151.21, -33.87): [0]
at Simpson Desert (137.0, -25.0): [2024]

## travel_time_to_cities_3.tif (442038696 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28632.0904; p1/25/50/75/99 [11.0, 95.0, 204.0, 65535.0, 65535.0]; distinct 616; lowest [0, 1, 2, 3, 4, 5] highest [802, 828, 854, 900, 903, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [22]
at London (-0.128, 51.507): [79]
at Glen Affric (-4.9, 57.3): [171]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [17]
at Veluwe (5.8, 52.1): [34]
at Sydney (151.21, -33.87): [6144]
at Simpson Desert (137.0, -25.0): [5537]

## travel_time_to_cities_4.tif (435220807 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28607.2756; p1/25/50/75/99 [5.0, 52.0, 123.0, 65535.0, 65535.0]; distinct 733; lowest [0, 1, 2, 3, 4, 5] highest [799, 810, 820, 838, 864, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [11]
at London (-0.128, 51.507): [26]
at Glen Affric (-4.9, 57.3): [186]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [10]
at Veluwe (5.8, 52.1): [12]
at Sydney (151.21, -33.87): [74]
at Simpson Desert (137.0, -25.0): [2118]

## travel_time_to_cities_5.tif (431762883 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28600.4855; p1/25/50/75/99 [4.0, 45.0, 107.0, 65535.0, 65535.0]; distinct 566; lowest [0, 1, 2, 3, 4, 5] highest [772, 798, 824, 869, 872, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [48]
at London (-0.128, 51.507): [16]
at Glen Affric (-4.9, 57.3): [153]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [14]
at Veluwe (5.8, 52.1): [14]
at Sydney (151.21, -33.87): [25]
at Simpson Desert (137.0, -25.0): [1942]

## travel_time_to_cities_6.tif (426715454 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28595.9647; p1/25/50/75/99 [4.0, 39.0, 93.0, 65535.0, 65535.0]; distinct 535; lowest [0, 1, 2, 3, 4, 5] highest [778, 784, 806, 823, 850, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [4]
at London (-0.128, 51.507): [16]
at Glen Affric (-4.9, 57.3): [183]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [8]
at Veluwe (5.8, 52.1): [16]
at Sydney (151.21, -33.87): [173]
at Simpson Desert (137.0, -25.0): [2021]

## travel_time_to_cities_7.tif (418515893 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28582.7117; p1/25/50/75/99 [2.0, 24.0, 60.0, 65535.0, 65535.0]; distinct 503; lowest [0, 1, 2, 3, 4, 5] highest [756, 759, 781, 784, 828, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [6]
at London (-0.128, 51.507): [19]
at Glen Affric (-4.9, 57.3): [92]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [30]
at Veluwe (5.8, 52.1): [21]
at Sydney (151.21, -33.87): [50]
at Simpson Desert (137.0, -25.0): [1096]

## travel_time_to_cities_8.tif (415391003 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28581.4514; p1/25/50/75/99 [2.0, 21.0, 54.0, 65535.0, 65535.0]; distinct 538; lowest [0, 1, 2, 3, 4, 5] highest [758, 809, 835, 856, 881, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [0]
at London (-0.128, 51.507): [14]
at Glen Affric (-4.9, 57.3): [68]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [25]
at Veluwe (5.8, 52.1): [19]
at Sydney (151.21, -33.87): [17]
at Simpson Desert (137.0, -25.0): [1803]

## travel_time_to_cities_9.tif (412028412 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28578.3546; p1/25/50/75/99 [2.0, 17.0, 43.0, 65535.0, 65535.0]; distinct 528; lowest [0, 1, 2, 3, 4, 5] highest [769, 787, 815, 832, 859, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [7]
at London (-0.128, 51.507): [20]
at Glen Affric (-4.9, 57.3): [48]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [8]
at Veluwe (5.8, 52.1): [7]
at Sydney (151.21, -33.87): [27]
at Simpson Desert (137.0, -25.0): [1804]

## travel_time_to_cities_10.tif (411514170 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 29096.3452; p1/25/50/75/99 [0.0, 14.0, 45.0, 65535.0, 65535.0]; distinct 492; lowest [0, 1, 2, 3, 4, 5] highest [756, 759, 781, 784, 828, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [65535]
at London (-0.128, 51.507): [0]
at Glen Affric (-4.9, 57.3): [51]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [0]
at Veluwe (5.8, 52.1): [9]
at Sydney (151.21, -33.87): [0]
at Simpson Desert (137.0, -25.0): [1096]

## travel_time_to_cities_11.tif (420516009 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28581.8476; p1/25/50/75/99 [0.0, 25.0, 65.0, 65535.0, 65535.0]; distinct 530; lowest [0, 1, 2, 3, 4, 5] highest [772, 778, 806, 823, 850, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [4]
at London (-0.128, 51.507): [0]
at Glen Affric (-4.9, 57.3): [153]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [0]
at Veluwe (5.8, 52.1): [12]
at Sydney (151.21, -33.87): [0]
at Simpson Desert (137.0, -25.0): [1942]

## travel_time_to_cities_12.tif (402462348 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.008333333333, 0.008333333333); bounds (-180.0, -60.0, 180.0, 85.0)
nodata (None,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'DataType': 'Generic', 'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'RepresentationType': 'THEMATIC'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 4000000 of 4000000; min 0 max 65535 mean 28546.8042; p1/25/50/75/99 [0.0, 8.0, 31.0, 65535.0, 65535.0]; distinct 499; lowest [0, 1, 2, 3, 4, 5] highest [756, 758, 781, 784, 828, 65535]
band 1: cells equal to nodata or not finite: 0; such values []
at Linlithgow (-3.6, 55.977): [0]
at London (-0.128, 51.507): [0]
at Glen Affric (-4.9, 57.3): [48]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [0]
at Veluwe (5.8, 52.1): [7]
at Sydney (151.21, -33.87): [0]
at Simpson Desert (137.0, -25.0): [1096]

## travel_time_to_ports_1.tif (453863053 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.00833333, 0.00833333); bounds (-180.000144, -60.0, 179.999712, 84.999942)
nodata (65535.0,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'STATISTICS_MAXIMUM': '42751', 'STATISTICS_MEAN': 'nan', 'STATISTICS_MINIMUM': '0', 'STATISTICS_STDDEV': 'nan'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 2255627 of 4000000; min 0 max 1085 mean 142.7310; p1/25/50/75/99 [13.0, 79.0, 128.0, 195.0, 367.0]; distinct 706; lowest [0, 1, 2, 3, 4, 5] highest [908, 920, 976, 1013, 1034, 1085]
band 1: cells equal to nodata or not finite: 1744373; such values [65535]
at Linlithgow (-3.6, 55.977): [48]
at London (-0.128, 51.507): [2]
at Glen Affric (-4.9, 57.3): [171]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [0]
at Veluwe (5.8, 52.1): [50]
at Sydney (151.21, -33.87): [1]
at Simpson Desert (137.0, -25.0): [2106]

## travel_time_to_ports_2.tif (450488010 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.00833333, 0.00833333); bounds (-180.000144, -60.0, 179.999712, 84.999942)
nodata (65535.0,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'STATISTICS_MAXIMUM': '42077', 'STATISTICS_MEAN': 'nan', 'STATISTICS_MINIMUM': '0', 'STATISTICS_STDDEV': 'nan'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 2255627 of 4000000; min 0 max 1103 mean 138.3846; p1/25/50/75/99 [11.0, 69.0, 120.0, 200.0, 366.0]; distinct 704; lowest [0, 1, 2, 3, 4, 5] highest [927, 939, 982, 1032, 1053, 1103]
band 1: cells equal to nodata or not finite: 1744373; such values [65535]
at Linlithgow (-3.6, 55.977): [19]
at London (-0.128, 51.507): [67]
at Glen Affric (-4.9, 57.3): [157]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [45]
at Veluwe (5.8, 52.1): [64]
at Sydney (151.21, -33.87): [52]
at Simpson Desert (137.0, -25.0): [2034]

## travel_time_to_ports_3.tif (446652960 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.00833333, 0.00833333); bounds (-180.000144, -60.0, 179.999712, 84.999942)
nodata (65535.0,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'STATISTICS_MAXIMUM': '41694', 'STATISTICS_MEAN': 'nan', 'STATISTICS_MINIMUM': '0', 'STATISTICS_STDDEV': 'nan'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 2255627 of 4000000; min 0 max 1100 mean 113.8652; p1/25/50/75/99 [8.0, 45.0, 88.0, 167.0, 356.0]; distinct 697; lowest [0, 1, 2, 3, 4, 5] highest [923, 935, 978, 1028, 1049, 1100]
band 1: cells equal to nodata or not finite: 1744373; such values [65535]
at Linlithgow (-3.6, 55.977): [6]
at London (-0.128, 51.507): [23]
at Glen Affric (-4.9, 57.3): [52]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [6]
at Veluwe (5.8, 52.1): [55]
at Sydney (151.21, -33.87): [10]
at Simpson Desert (137.0, -25.0): [1897]

## travel_time_to_ports_4.tif (445276909 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.00833333, 0.00833333); bounds (-180.000144, -60.0, 179.999712, 84.999942)
nodata (65535.0,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'STATISTICS_MAXIMUM': '42024', 'STATISTICS_MEAN': 'nan', 'STATISTICS_MINIMUM': '0', 'STATISTICS_STDDEV': 'nan'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 2255627 of 4000000; min 0 max 1138 mean 129.7381; p1/25/50/75/99 [8.0, 50.0, 109.0, 195.0, 375.0]; distinct 739; lowest [0, 1, 2, 3, 4, 5] highest [962, 973, 1032, 1066, 1087, 1138]
band 1: cells equal to nodata or not finite: 1744373; such values [65535]
at Linlithgow (-3.6, 55.977): [18]
at London (-0.128, 51.507): [49]
at Glen Affric (-4.9, 57.3): [83]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [36]
at Veluwe (5.8, 52.1): [73]
at Sydney (151.21, -33.87): [126]
at Simpson Desert (137.0, -25.0): [1877]

## travel_time_to_ports_5.tif (442467991 bytes)
driver GTiff; 43200 x 17400 px; bands 1; dtypes ['uint16']
crs EPSG:4326; pixel (0.00833333, 0.00833333); bounds (-180.000144, -60.0, 179.999712, 84.999942)
nodata (65535.0,); blocks [(1, 43200)]; tiled False; compress lzw; overviews band 1 []
layout {'COMPRESSION': 'LZW', 'INTERLEAVE': 'BAND'}
dataset tags {'AREA_OR_POINT': 'Area'}
band 1: description None; tags {'STATISTICS_MAXIMUM': '41694', 'STATISTICS_MEAN': 'nan', 'STATISTICS_MINIMUM': '0', 'STATISTICS_STDDEV': 'nan'}; scale 1.0 offset 0.0 units None
band 1 (window 2000 px from 6W 59N): valid 2255627 of 4000000; min 0 max 1085 mean 100.2758; p1/25/50/75/99 [5.0, 32.0, 72.0, 149.0, 344.0]; distinct 690; lowest [0, 1, 2, 3, 4, 5] highest [908, 920, 976, 1013, 1034, 1085]
band 1: cells equal to nodata or not finite: 1744373; such values [65535]
at Linlithgow (-3.6, 55.977): [6]
at London (-0.128, 51.507): [2]
at Glen Affric (-4.9, 57.3): [52]
at North Sea (2.0, 57.0): [65535]
at Amsterdam (4.9, 52.37): [0]
at Veluwe (5.8, 52.1): [50]
at Sydney (151.21, -33.87): [1]
at Simpson Desert (137.0, -25.0): [1877]
