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

## US streams: NHD's copy or 3DHP? (added 24 Dec)

**Read both; they hold the same lines.** In seven 10 km boxes the counts matched to within two (exactly, once clipped to the box in the four checked).

| Question | Read |
|---|---|
| Does it flow all year, part of it, or only after rain? | **NHD copy**, in Texas, California, New York, Washington, Colorado and Maine |
| Anything outside the NHD copy's `outline` | **3DHP** (`e4bd569397e86d42`); the class is "not stated" |
| Which streams are there, newest mapping | **3DHP**: USGS puts new mapping there and has stopped updating NHD |
| Names and confluences | either |

- **How:** `https://data.asktobler.com/nhd/us.json`, then one FlatGeobuf per state by range request, as the OpenStreetMap copy is read. `fetch_features` can't read it. The reader needs its own
  small function: `element()` in `js/osmsnapshot.js` expects OpenStreetMap's fields, and without ids of that kind would keep only the first line. Everything else is in the contract, 24 Dec entry of `docs/mcp-tools.md`.
- **The class:** `fcode`, or `wbarea_fcode` where `fcode` is 55800 (a wide river's centre line). 46000 is "not stated", never perennial.
- **Dammed rivers sit in lake polygons:** the Columbia at Wenatchee is 55800 with 39004 (perennial lake). Keep named lines.
- **Coordinates are NAD 83,** not WGS 84: say so in the record, and transform before overlaying.
- **"Ephemeral" is what USGS's mappers wrote,** at different dates and by different habits from state to state: New York has 2 ephemeral lines and Maine 9, California 1.7 million. So "no ephemeral
  streams" in the north-east means none were classed that way. It isn't a ruling on whether a stream is protected.
- **Tested live, 24 Dec,** with Tobler's own FlatGeobuf library: Desert Center, California, has 140 lines, 129 of them ephemeral, where 3DHP has the same lines with no class. Also Blythe, Big Bend, and the Columbia,
  Hudson, Colorado and Penobscot. A 10 km box took 1 to 3 seconds, 5 to 7 requests, under 1 MB. **Not tested:** from Tobler's pages, on a phone, or against the ground.
- **The record's box spans all six states,** so searches in Ohio or Kansas can show it. The manifest's `outline` is what says whether a site is covered.
- **Gila Bend itself is in Arizona,** which isn't in the copy. Arizona is a 1.06 GB download, so roughly 0.5 to 0.7 GB more: Rob's call.

## What isn't available

- **Ephemeral washes outside the six states.** NHD has the code and 3DHP dropped it: at Gila Bend, Arizona, 1,320 of 1,520 lines are ephemeral in NHD and plain channels in 3DHP. NHD's own server mostly
  timed out on 23 Dec, so don't bind it.
- **Northern Ireland.** No layer with river names was found. DAERA's network has lines and stream order, no names. OpenStreetMap stays the source.
- **OS Open Rivers in British National Grid.** The hosted copy is converted to WGS 84 with a stated accuracy of 2 m, rounded to about 1 m. The
  publisher's coordinates come with P3c.
- **Don't bind `6c50b7f1cf667d7c`,** the same OS data through Esri UK. Its Open Data Terms allow use only with ArcGIS software.

## Watch out

- **`text` in `fetch_features` finds names on Vicmap and TOP10NL since 24 Dec.** It used to look only at the first `limit` features. It matches any part of a
  name, so "Waal" also finds the Maas-Waalkanaal: with a small limit, that may be all you get.
- **Page limits:** 3DHP 2,500; Geofabric 2,000; Vicmap 5,000; TOP10NL 1,000. Around Nijmegen a 10 km box is 3,768 lines, four pages and 4 to 7 seconds.
- **Bind by id.** In a topic search for river lines, `rank: "standing"` puts each market's record first, but the default order has them between 4th and 54th.

## Tested and not tested

- **Tested, 23 Dec:** each candidate at real places in its market, a small stream and a big river. On the live server, each record fetched features; stored coordinates came back for
  all but the hosted copy. OS's 193,722 links and 106,086 names all made it into the copy, and links still meet.
- **Not tested:** any of this from Tobler's pages or Worker; how the services do at busy times; the lines against ground truth. Comparisons between layers are in the probe notes.
