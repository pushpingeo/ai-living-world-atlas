# River layers for each market (23 Dec 2026)

Answers item 1 of Tobler's request of 22 Dec. What was tried, with counts and timings: `docs/spikes/rivers-probe-2026-12-23.md`.

## What to read

| Market | Atlas id | Layer | Name field | Perennial or not | Stored grid | Licence |
|---|---|---|---|---|---|---|
| US | `e4bd569397e86d42` | USGS 3DHP flowlines, live | `gnisidlabel` | **not stated** | Web Mercator (EPSG:3857) | open, "no use constraints" |
| Australia | `5655af5615c9c975` | Geofabric mapped streams, live | `Name` | `Perennial` | GDA94 (4283) | CC BY 4.0 |
| Victoria | `fd569732fa9677d2` | Vicmap Hydro, live (WFS) | `name` | **not stated** | GDA2020 (7844) | CC BY 4.0 |
| Great Britain | `20465e496dc989cf` | OS Open Rivers, hosted copy | `watercourse_name`, `watercourse_name_alternative` | **not stated** | WGS 84 only for now | OGL v3 |
| Netherlands, narrow water | `38dea5705dcf63aa` | TOP10NL lines, live | `naamnl`, `naamfries` | dry ditches marked | RD (28992) | CC BY 4.0 |
| Netherlands, wide water | `e2b9d01498d8099f` | TOP10NL areas, live | `naamnl`, `naamfries` | **not stated** | RD (28992) | CC BY 4.0 |

Attribution lines are on each record. All answer a box query.

**For the watercourses check (`water.watercourses`):**
- **US:** 3DHP. Leave out the connectors (`featuretypelabel` of "Waterbody Connector", "Surface Connector" or "Hydro Unenforced Connector") when
  you count streams.
- **Australia:** Geofabric. In Victoria read Vicmap for the lines, and Geofabric for whether a stream is perennial.
- **Netherlands:** read both, or the Waal and every other wide river is missed. In the lines, `typewater` of "greppel, droge sloot" is a dry ditch. In the areas, leave
  out `zee` (sea) and `droogvallend` (tidal flats), and decide whether lakes count.
- **Great Britain:** OpenStreetMap stays first. OS Open Rivers leaves out the smallest streams, so nothing found there isn't "none".

**For named points (V1's figures):** all six, by the name field. Best for confluences are Geofabric, 3DHP and OS Open Rivers, whose lines meet at shared ends.
Australian and Victorian names are in capitals, so compare without case. A name can sit on a different channel in two sources: at Gila Bend, Arizona, 3DHP and EPA's older
NHDPlus put Quilotosa Wash kilometres apart. Use more than one point.

**Whether a stream runs all year.** Where the publisher says, the endpoint's details have `flow_permanence_field` and `flow_permanence_values`. Where it doesn't, they
have `flow_permanence: "not stated by the publisher"`: show that as not known, never as perennial. Geofabric says only "Perennial" or "Non Perennial",
so it can't separate intermittent from ephemeral.

## What isn't available

- **Ephemeral washes in the US.** NHD has the code and 3DHP dropped it: at Gila Bend, 1,320 of 1,520 lines are ephemeral in NHD and plain channels in 3DHP. NHD's own
  server mostly timed out on 23 Dec, so don't bind it. Rob has said yes to hosting NHD's names and codes, for the six states with an OpenStreetMap copy; size and cost come first.
- **Northern Ireland.** No layer with river names was found. DAERA's network has lines and stream order, no names. OpenStreetMap stays the source.
- **OS Open Rivers in British National Grid.** The hosted copy is converted to WGS 84 with a stated accuracy of 2 m, rounded to about 1 m. The
  publisher's coordinates come with P3c.
- **Don't bind `6c50b7f1cf667d7c`,** the same OS data through Esri UK. Its Open Data Terms allow use only with ArcGIS software.

## Watch out

- **`text` in `fetch_features` misses names on Vicmap and TOP10NL.** On WFS and OGC API layers it fetches `limit` features and filters those, so with a small limit it can
  answer 0 with `may_be_more: false` when the name is there (the Avon, the Waal and the Hierdensche Beek, 23 Dec). An older fault, not yet fixed. Read the
  service directly and filter on the name field, or use a small area with `limit: 100`. ArcGIS layers and the hosted copy filter first and are fine.
- **Page limits:** 3DHP 2,500; Geofabric 2,000; Vicmap 5,000; TOP10NL 1,000. Around Nijmegen a 10 km box is 3,768 lines, four pages and 4 to 7 seconds.
- **Bind by id.** In a topic search for river lines, `rank: "standing"` puts each market's record first, but the default order has them between 4th and 54th.

## Tested and not tested

- **Tested, 23 Dec:** each candidate at real places in its market, a small stream and a big river. On the live server, each record fetched features; stored coordinates came back for
  all but the hosted copy. OS's 193,722 links and 106,086 names all made it into the copy, and links still meet.
- **Not tested:** any of this from Tobler's pages or Worker; how the services do at busy times; the lines against ground truth. Comparisons between layers are in the probe notes.
