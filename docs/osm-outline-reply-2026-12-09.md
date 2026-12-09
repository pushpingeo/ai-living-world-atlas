# Reply to Tobler: the strips in the OSM copy's outline (9 Dec 2026)

For the Tobler chat, in answer to the 9 Dec entry in `docs/atlas-requests.md`. Nothing has changed in the live copy
or its manifest. The outline fix is on hold, waiting on Rob, because the strips cover real gaps in the data.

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

## What happens next

The outline can only widen once the gaps are filled. The proposal put to Rob is to build England from Geofabrik's
single England extract instead of 47 counties, the way Scotland, Wales and Texas are already built. If he agrees:

- The manifest keeps its shape. `outline` stays a Polygon or MultiPolygon; `regions` loses the 47 county ids and gains
  `england`. That will be noted in `docs/mcp-tools.md` before it's made. Tobler picks files by each region's `bbox`, so
  no change is expected on its side, but say if anything reads county ids.
- The UK outline should come down to two holes (Irish Sea, Severn), worked out from the plan with the slivers filled.
- The build will fail if the joined extracts leave a sliver, or the outline has a hole under 5 km wide.

Until then nothing changes for Tobler: in England a search that reaches a county border still goes to Overpass.

## Tested and not tested

- Tested: hole counts and widths on the live `uk.json`, `nl.json` and `au.json` (geodesic area and perimeter); each
  step of the outline rebuilt from the plans kept on `results/osm` (414 holes after joining, 212 after shrinking, the
  same as live); the hosted FlatGeobuf files read by range for the sliver and border checks above.
- Not tested: OpenStreetMap itself for features inside a sliver. Overpass and Geofabrik can't be reached from the
  atlas workspace, so "dropped" rests on the 140-to-none count, not on a named missing building. 292 small slivers
  (4 km²) weren't scanned. The six-border check covered transport, water, land use and buildings, not
  utilities or community.
