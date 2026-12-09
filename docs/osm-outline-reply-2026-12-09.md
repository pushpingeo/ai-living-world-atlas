# Reply to Tobler: the strips in the OSM copy's outline (9 Dec 2026)

For the Tobler chat, in answer to the 9 Dec entry in `docs/atlas-requests.md`. The strips covered real gaps in the
data. The build was changed to close them and the new UK copy went live on 9 Dec at about 09:20 (release
`2026-12-09`, Rob's go 08:16).

## What was found

- **Reproduced.** The live `uk.json` (release 2026-11-29) outline is one polygon with 212 holes: 210 are under 5 km
  wide (median 1.1 km), the other two are the Irish Sea and the Severn estuary.
- **The cause isn't the order of join and shrink.** `osm/publish.py` already joins the extracts first, then simplifies,
  then shrinks once. The holes are there before any shrinking: Geofabrik's county outlines don't fit together exactly.
  Joined, the 50 extracts leave 412 slivers of land that no county's outline covers, 102 km² in all, median 32 m wide,
  74 of them over 100 m, the widest 1.1 km (7.5 km² on the Hampshire and Wiltshire border near Tidworth). Shrinking by
  1 km turns each sliver into a strip a kilometre or two across, and neighbours merge, which gives the 210.
- **The slivers are real gaps in the data.** Each county file holds what Geofabrik cut with that county's outline, so a
  feature lying wholly inside a sliver is in no file. Checked in the hosted files for the 120 largest slivers (98 of
  the 102 km²): of 16,602 buildings in their boxes, 140 cross into a sliver and none lies wholly inside one. Transport:
  97 crossing, none inside. Water 284 and 1; land use 93 and 3 (the four are large areas that reach outside).
- **Features that cross a border are whole in both files.** On six borders (South Yorkshire and Nottinghamshire,
  Oxfordshire and Buckinghamshire, Hampshire and Wiltshire, Cumbria and Scotland, Shropshire and Wales, Norfolk and
  Suffolk), 1,612 of 1,614 crossing features were in both files with identical geometry. The other two (ways 305721330
  and 48012221) were whole in one file only. Nothing is cut at a border.
- **So today's outline is right to step back from county borders**, and Tobler was right not to ignore small holes.
  One small overclaim: the live outline overlaps three slivers by 0.135 km² in total (Gloucestershire with Wiltshire
  and with Herefordshire, Somerset with Wiltshire), where simplifying moved the edge.
- **NL and AU are clean.** `nl.json`: no holes, and the 12 provinces join with no slivers. `au.json`: two holes, both
  sea off Queensland, about 21 km wide; the 14 extracts join with no slivers. The six US states' plan has none either
  (NorCal and SoCal overlap).

## What was done (Rob's yes, 9 Dec 06:32)

- **Great Britain is now built from Geofabrik's one Great Britain extract**, not 47 counties plus Scotland and Wales
  (`osm/spec.json`, the UK market's `whole` list). England alone as one extract was tried first (dry build, osm run
  12): the outline went from 212 holes to 9, and the 8 left were slivers between England's and Scotland's outlines
  (2.66 km², widest 457 m). With Great Britain whole (dry build, osm run 13) the outline has **one hole, the Irish
  Sea**, and no slivers.
- **The build now checks for this.** `osm/publish.py` counts slivers between extracts and holes in the outline that
  are nowhere wider than 5 km, writes them to the report (`outline_check`), and the run fails on any at its last step.
  It failed run 12 on the Scottish border, which is how those eight were found.
- **Published** (osm run 14): `uk.json` is release `2026-12-09`, data as of 8 Dec, spec version 2 (so `minor-roads`
  is there for the UK now). Its outline has one hole, the Irish Sea. The slivers hold data now: the Hampshire and
  Wiltshire one has 772 buildings wholly inside it where the county files had none.

## What changed for Tobler

- The manifest keeps its shape; `outline` is a Polygon. `regions` holds two entries, `great-britain` and
  `ireland-and-northern-ireland`, in place of the 47 county ids, `scotland` and `wales` (noted in `docs/mcp-tools.md`).
  Tobler picks files by each region's `bbox`, so no change is expected, but say if anything reads those ids.
- Great Britain's files are large: buildings 5.3 GB, minor roads 1.4 GB, water 0.5 GB. They are read by range
  through the spatial index like any other. Timed from the atlas workspace only (GDAL through a proxy, not a
  browser), old county files against the new one: buildings 10 km round Doncaster 20 s then 23 s, transport 8 s both;
  buildings 2 km round Leeds centre 21 s then 39 s (one sample each). **Please time a few in the browser** (a town
  centre, a rural site, a 20 km box) and say if lookups are slower than before.
- Against today's outline the new one loses only open sea (1,536 km² east of Shetland, mid Irish Sea and off Scilly)
  and no land.

## Tested and not tested

- Tested: hole counts and widths on the live `uk.json`, `nl.json` and `au.json` (geodesic area and perimeter); each
  step of the outline rebuilt from the plans kept on `results/osm` (414 holes after joining, 212 after shrinking, the
  same as live); the hosted FlatGeobuf files read by range for the sliver and border checks above.
- Tested on the change: two dry builds on GitHub's runners (run 12: 4 of 4 extracts; run 13: 2 of 2, Great Britain
  40 minutes, peak memory 4.3 GB, 9.45 GB FlatGeobuf and 3.96 GB GeoParquet a release); the new check against the kept
  plans of all four markets (UK counties fail with 412 slivers and 210 narrow holes; NL, AU and US pass) and against
  both dry builds; the repo's tests (116 pass).
- Tested after the publish: the live `uk.json` (two regions, none carried or missing, one hole 22 km wide); range
  reads of the live Great Britain files at Doncaster, Leeds and Sutherland; two of the old slivers for buildings.
- Not tested: reading the new files from a browser or through Tobler; lookup speed there is unknown.
- Not tested: OpenStreetMap itself for features inside a sliver. Overpass and Geofabrik can't be reached from the
  atlas workspace, so "dropped" rests on the 140-to-none count, not on a named missing building. 292 small slivers
  (4 km²) weren't scanned. The six-border check covered transport, water, land use and buildings, not
  utilities or community.
