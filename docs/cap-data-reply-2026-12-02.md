# Data for the CAP skill: the atlas's reply (2 Dec 2026)

Tobler's request of 1 Dec (night), `docs/atlas-requests.md` in pushpingeo/tobler. Nothing is hosted, built or published
yet: this is the report Rob asked for before any of that. Evidence: probe rounds 74 and 75 (`results/probe`, in its
history) and peek runs 1 and 2 (`results/peek`). Spend: $0 (Actions minutes only, no model calls).

## 1. OpenStreetMap kinds

Counts are Geofabrik's taginfo, 1 Dec. "UK market" is Great Britain plus Ireland and Northern Ireland, as built.

| Kind | Tags | GB | IE+NI | NL | AU | Build? |
|---|---|---|---|---|---|---|
| telecoms mast | `man_made=mast` 14,051 (GB); `tower:type=communication` 11,216 | ~11-18k | ~3-8k | ~11-13k | ~6-9k | yes, `utilities` |
| port | `harbour=yes`, `industrial=port` (`landuse=port`: 0 in all four) | 178 | 70 | 180 | 229 | yes, `transport` |
| ferry terminal | `amenity=ferry_terminal` | 744 | 129 | 864 | 427 | yes, `transport` |
| police | `amenity=police` | 1,790 | 532 | 463 | 1,626 | yes, `community` |
| fire station | `amenity=fire_station` | 2,044 | 296 | 1,014 | 3,706 | yes, `community` |
| `iata` in keep_tags | on aerodromes | 105 | 20 | 15 | 651 | yes |
| minor road, all five classes | tertiary, unclassified, residential, service, track | 4.86M ways | 1.23M | 1.39M | 2.02M | yes, **in its own group** |
| minor road, tertiary and unclassified only | | 552k | 174k | 320k | 381k | not recommended |

- **The six small things are free.** Under 40,000 features a market between them, against 23.7M in the UK copy.
- **Mast needs its rule pinned.** "mast, or tower with tower:type=communication" can be read two ways. In GB 14,051
  things are `man_made=mast` but only 7,567 of those say `tower:type=communication` (the rest include lighting and
  monitoring masts); 3,577 towers say it. Suggested: (`man_made` mast or tower) with `tower:type=communication`, plus
  anything with `communication:mobile_phone=yes` (5,360 in GB). Add `tower:type` and `communication:mobile_phone` to
  keep_tags if the card should say which. Tobler's call: it owns the spec.
- **`landuse=port` matches nothing** in any of the four markets. Harmless; drop it or leave it.
- **`iata` is cheap but isn't the right test for "scheduled flights"** (see 4: OurAirports has a `scheduled_service` field).

**Minor roads and the phone.** The files are read by box with range requests, so a file's size isn't what a phone pays
for; the number of features in the box is. Tobler's reader takes every feature in a group inside the box, whatever its
kind, and stops at 20,000 per group (`MAX_PER_GROUP`). Ways counted in a box of 20 km each way (public Overpass, 1 Dec):

| Box (40 km square) | Tertiary + unclassified | All five classes | Main + B roads (today's kinds) |
|---|---|---|---|
| London | 25,085 | 245,597 | 39,597 |
| Amsterdam | 23,618 | 115,948 | not counted |
| Linlithgow (central Scotland) | not counted | 51,438 | not counted |
| Glen Affric (Highlands) | 146 | 2,013 | not counted |

A 4 km square of central London holds 6,357 ways of all five classes. At roughly 0.35 KB a feature (today's transport
files average that), London's 40 km box is about 85 MB for all five and about 9 MB for tertiary and unclassified.

So:
1. **In the `transport` group, minor roads would break the checks that already work**: every main road and railway
   lookup would read them and hit the cap. They have to be a group of their own (proposed name `minor-roads`: one more
   file per extract, an addition to the contract's group list).
2. **At a 20 km reach neither version fits a phone in a town**: tertiary and unclassified alone are over the cap in
   London and Amsterdam, so cutting to those two doesn't solve it and loses the service roads and tracks that are often
   the only road to a rural site.
3. **All five classes work if Tobler reads the group in a small box first** (2 km each way, widening only when it
   comes back empty). Where roads are dense the first box answers; where it's empty the wide box is cheap (2,013 ways
   around Glen Affric). That's Tobler's reader, not the atlas's files.
4. **Worth knowing now:** main and B roads alone are 39,597 ways in London's 40 km box, already over the cap. A CAP
   line with a 50 km reach in a city will come back capped from today's `transport` group.

Cost of all five classes: about 6.1M more ways in the UK market (10.7 times today's transport group), an estimated
1.8 to 2.1 GB of FlatGeobuf and 0.9 GB of GeoParquet on top of 10.8 GB; NL about 0.5 GB, AU about 0.7 GB. Storage is
about 5 cents a month. Tertiary and unclassified only would be about 0.25 GB for the UK. Sizes are estimates from
counts, not a build.

**When.** The next scheduled builds are 1 to 4 February. An earlier build is free but is three publishes (Rob's go) on
three days. Either way it waits on Tobler adding the kinds to `catalogue/osm-snapshot.json` (the build stops if the two
specs differ) and on the groups for the 29 Nov kinds (paths, woodland).

## 2. Mobile coverage (Koebe and others)

"A global mobile network coverage raster product at 1km resolution, 1999--2030", Zenodo `10.5281/zenodo.21594337`,
v1, published 29 Aug 2026, built 26 Aug 2026. Read: the record, README.md, metadata.yaml, manifest, the listing of all
22 archives (82,176 files), the build's config snapshot, and 24 UK and NL files opened whole (2016, 2020, 2024, 2025).

- **Licence as stated.** Zenodo record: `cc-by-4.0`. README: "CC-BY-4.0 (with source attribution per the GSMA MCE
  terms; released rasters are model output — observed MCE values are never redistributed)." The GSMA terms it points
  to weren't read; what attribution they ask for is a question for the authors.
- **Naming.** One zip per UN M49 subregion; inside, `{folder}/{tech}/{ISO3}_{tech}_{year}_v1.tif`, e.g.
  `combined/4G/GBR_4G_2024_v1.tif`. Folders: `combined` (the best estimate, 3 bands) and `ml`, `structural`, `vision`
  (one band each). `regions.csv` maps a country to its zip (GBR: `northern_europe.zip`; NLD: `western_europe.zip`;
  AUS: `australia_and_new_zealand.zip`). 214 countries, each with all three technologies, 1999 to 2030.
- **Format.** Cloud-optimised GeoTIFF, EPSG:4326, 30 arc-second cells (0.0083333°), float32, 256-pixel tiles, deflate,
  overviews 2, 4, 8. The UK file is 1250 x 1321 cells, bounds -8.651, 49.858 to 1.765, 60.866.
- **Bands (combined).** 1 "BMA mean probability", 2 "Conformal lower (5%)", 3 "Conformal upper (95%)".
- **Values.** A probability, 0 to 1. UK 2024 band 1: 2G 0.619 to 0.997 (mean 0.975); 3G 0.079 to 0.993 (mean 0.814);
  4G 0.026 to 0.997 (mean 0.797). It never reaches 0 or 1.
- **Nodata** -9999 in every band. 70% of the UK file is nodata: the sea. An offshore site reads nodata, which is "not
  checked", not "no signal".
- **The interval is a fixed width, not per-cell information.** Band 2 is band 1 minus a constant for the technology
  (2G 0.118, 3G 0.466, 4G 0.515 in 2016 to 2025, the same in the UK and NL), floored at 0; band 3 is band 1 plus a
  similar amount (0.12, 0.48 and 0.41 at Glen Affric, the one point read where it isn't capped at 1). Linlithgow, 4G,
  2024: 0.984, with bounds 0.469 and 1.0. Leaving bands 2 and 3 out loses nothing a reader could use, but the method
  note should say the 4G estimate is good to about plus or minus 0.5 by the authors' own calibration.
- **Which years are anchored.** The ground-truth table (`reliable_coverages.csv`) has labels published 2010 to 2021
  (`reliability.yaml`: `pub_year_range: [2010, 2021]`), so nothing after data year 2020 is anchored anywhere. UK: 2G
  and 3G labels for 2010, 2014 and 2016; **no 4G label at all**. NL: 4G labels 2014, 2016, 2017, 2018, 2020. AU: 4G
  2018 and 2020. Neither the README nor the metadata says where "modelled" ends and "projected" begins: 2021 to 2024
  modelled and 2025 on projected is the paper's wording, which wasn't read. 2024 and 2025 differ by under 0.01 at
  every point read.
- **3G in the UK reads 0.99 at Linlithgow in 2024**, where 3G is switched off: the switched-off table Tobler plans is
  needed, as its build notes say.
- **Size of the thin slice** (`combined`, 2G + 3G + 4G, 2024):

  | | As shipped (3 bands) | Band 1 only, float32 | Band 1 as whole percent in a byte |
  |---|---|---|---|
  | UK | 9.6 MB | 5.2 MB (measured) | 0.74 MB (measured) |
  | NL | 0.9 MB | 0.47 MB (measured) | 0.04 MB (measured) |
  | AU | 213.6 MB | about 115 MB (estimate) | about 15 MB (estimate) |
  | World, 642 files | 4.27 GB | about 2.3 GB (estimate) | about 0.35 GB (estimate) |

  The largest files are Russia (381 MB for 2G), Canada and the USA.
- **One thing that makes hosting easy:** the zips store their members uncompressed, so one country's files can be
  copied out by range request without downloading a multi-gigabyte archive. (It also means a file can be read in place
  on Zenodo at a fixed offset, but Zenodo rate-limits and isn't a tile server; not proposed.)
- **How it would be served:** files unchanged (the publisher's bytes, so no "changes made" note) at
  `data.asktobler.com/coverage/2024/{ISO3}_{tech}_2024_v1.tif`, one curated values record, concept `telecoms`,
  `sample.method: cog` with `file_url` built from the country code and technology, band 1, nodata -9999, year 2024,
  "modelled". Tobler has no cloud-GeoTIFF reader yet (it reads elevation through ArcGIS `getSamples`), so either it
  vendors one or its Worker reads the cell: Tobler's call, and the larger piece of work.
- **Not hosted. Waiting for Rob's go**, and for which shape: UK + NL + AU as shipped (224 MB, under a cent a month), or
  the world (4.27 GB, about 6 cents a month).

## 3. Travel time to ports and cities (Nelson and others)

"Travel time to cities and ports in the year 2015", figshare `10.6084/m9.figshare.7638134`, version 4 (13 Oct 2022).

- **Licence as stated.** The figshare record: "CC BY 4.0" (https://creativecommons.org/licenses/by/4.0/). The record's
  own README.txt: "Licence CC BY 4.0". CC BY 4.0 allows commercial use with attribution, so yes, Tobler may use it,
  crediting Nelson and others (2019) and saying it is 2015 data. The inputs' own terms (the Weiss and others friction
  surface, GHSL, the World Port Index) weren't read.
- **Layers** (README.txt). Ports, from the World Port Index 26th edition (2017): 1 large (160 ports), 2 medium (361),
  3 small (990), 4 very small (2,153), 5 any. Cities by 2015 population: 1 to 9 are bands from 5 to 50 million down to
  5,000 to 10,000; 10 is 20,000 and over, 11 is 50,000 and over, 12 is 5,000 and over.
- **Format.** 43200 x 17400 cells, 30 arc-seconds, EPSG:4326, 85 N to 60 S, uint16 minutes, LZW. Nodata is 65535 by
  the README but isn't set in the file. Not cloud-optimised: one strip per row, no tiles, no overviews. 400 to 450 MB
  a layer, 7.35 GB for the 17.
- **Values read:** Linlithgow, any port 6 minutes, large port 48; Glen Affric 52 and 171; Simpson Desert 1,877 and
  2,106. City of 50,000 and over: Linlithgow 4, Glen Affric 153, Simpson Desert 1,942.
- **A hole:** layer 10 (20,000 and over) reads 65535 at Linlithgow, on land, where layer 12 reads 0. Use 11 and 12; leave
  10 until that's understood.
- **How to serve:** convert to cloud-optimised GeoTIFFs (512-pixel tiles, deflate, nodata 65535 set) on R2, one world
  file a layer, two curated values records (`travel-time-ports`, `travel-time-cities`) with `sample.method: cog`,
  year 2015, "modelled". The five port layers and city layers 11 and 12: seven files, about 3 GB (estimate from the
  source sizes; not converted), about 5 cents a month. The conversion is a few minutes on a runner, free. Same reader
  question as the coverage grid.
- **Not hosted.** Needs Rob's go.

## 4. World lists

**Airports: OurAirports.**
- Publisher: OurAirports (David Megginson and contributors), `github.com/davidmegginson/ourairports-data`, rebuilt
  daily; read at the commit of 1 Dec 2026.
- Licence as stated: the data repository's LICENSE file is the Unlicense text, opening "This is free and unencumbered
  software released into the public domain." ourairports.com's own data page wasn't reached from the runner.
- 86,410 records: small airport 42,791, heliport 23,300, closed 13,703, medium airport 4,106, seaplane base 1,274,
  large airport 1,174, balloonport 62.
- **It has the field CAP wants:** `scheduled_service` is "yes" for 4,337 (UK 57, NL 5, AU 159, US 698). 9,054 have an
  IATA code, and in the UK the 44 with a code and no scheduled service include Sywell, RNAS Yeovilton and Whalsay
  airstrip. Use `scheduled_service`, not the code.
- Keep: `ident`, `type`, `name`, `latitude_deg`, `longitude_deg`, `iso_country`, `municipality`, `scheduled_service`,
  `iata_code`, `icao_code`. The scheduled ones alone are 410 KB (160 KB gzipped): small enough to ship with Tobler.
- Volunteer-maintained: the scheduled flag is as current as its editors.

**Ports: the World Port Index (Pub 150).**
- Publisher: US National Geospatial-Intelligence Agency, Maritime Safety Information. `UpdatedPub150.csv`, file dated
  5 Nov 2026, from the download link NGA's site offers while it is under maintenance.
- **Licence: not confirmed.** The file carries no statement and msi.nga.mil was showing a maintenance page (HTTP 503),
  so NGA's current terms weren't read. The printed 2009 edition's title page says "© COPYRIGHT 2009 BY THE UNITED
  STATES GOVERNMENT / NO COPYRIGHT CLAIMED UNDER TITLE 17 U.S.C."; that is an older edition, not this file. Recorded as
  unknown until the site is back.
- 3,809 ports in 195 countries. Harbor Size: very small 2,109, small 1,023, medium 376, large 174, blank 127. UK 186,
  NL 18, AU 66. 3,349 have a UN/LOCODE.
- Keep: `World Port Index Number`, `Main Port Name`, `Alternate Port Name`, `UN/LOCODE`, `Country Code` (a country name,
  despite the heading), `Harbor Size`, `Harbor Type`, `Latitude`, `Longitude`; perhaps `Maximum Vessel Draft (m)` and
  `Lifts - 100+ Tons` for heavy equipment. 554 KB (116 KB gzipped). `Harbor Use` is "Unknown" for 3,472.
- Positions are to the nearest arc-minute (about 1.9 km): a distance to a port is good to a couple of kilometres.
- It is the list Nelson's port layers were built from (the 2017 edition), so the size classes match item 3's.

## What was and wasn't tested

- Tested: every number above was read from the publisher's own files or APIs on 1 and 2 Dec from GitHub's runners,
  except OurAirports (cloned here) and the estimates marked as such. The peek script was tested against a local range
  server before it ran.
- Not tested: reading any of these from a browser or from Tobler's Worker (CORS, speed); a build with the new kinds;
  a converted travel-time file; Australia's coverage files (sized from the listing, not opened); the paper behind the
  coverage grid; the GSMA terms; NGA's licence page; ourairports.com's data page.
