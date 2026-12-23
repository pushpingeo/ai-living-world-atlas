# Data for the CAP skill: what's in the atlas now (22 to 23 Dec 2026)

Answers Tobler's requests of 1 Dec (coverage, travel time, airports, ports) and 12 Dec (emergency care). The 2 Dec reply
(`docs/cap-data-reply-2026-12-02.md`) has the background; this says what can be read today and what can't.

## Ready to read

| CAP line | Atlas id | How to read it |
|---|---|---|
| 4G, 3G, 2G coverage | `1d79cc52bfa7d249` | one cloud GeoTIFF a technology, whole percent, 255 = no estimate |
| Travel time to a port (any, large, medium, small, very small) | `1feaefe1d255d99b` | one cloud GeoTIFF a layer, minutes, 65535 = no value |
| Travel time to a city (50,000 and over; 5,000 and over) | `1d831a71099feed5` | the same |
| Nearest airport with scheduled flights, however far | `5dcd88939c43f3d7` | hosted copy, four tiles for the world (4,332 airports, about 0.2 MB): read whole |
| Airfields and heliports within reach | `faad1a77bf005bc3` | hosted copy, 10-degree tiles (71,455 sites): `type`, `scheduled_service` |
| Emergency departments, Scotland | `e2ba3a91ebc8c716` | 61 open sites; use `CurrentDepartmentType` = `Type 1` (30) |
| Emergency departments, Wales | `b9f086a5fa7a3683` | all 12 major departments, all 24-hour |
| Emergency departments, Netherlands | `b34e7d2854e3bfa9` | all 79; `open_24h` (76 yes), `trauma_level` 1 to 3 |
| Hospitals, US | `1ac487ceadf18126` | FEMA's copy of HIFLD: `TRAUMA`, `HELIPAD`, `STATUS`. No emergency department field |
| Ambulance stations, Australia | `f88e6e8e5ceca690` | Geoscience Australia, 1,170 |
| Coastguard rescue helicopter bases, UK | `b6810671bd4221b3` | Department for Transport, 2024: all ten, `name`, with taskings a month. Already crawled, not curated: ask before binding it. Licence not stated on the service |

**The grids are one world file each, not one per country.** `details.sample.method` is `cog`; `use.file_url` is the file
itself with nothing to fill in, so Tobler needs no country code and a site on a border reads properly. The publisher's
country files share one grid, so placing them moved nothing (Kosovo's alone is off it, and moved about 100 m). 512-pixel tiles, deflate, overviews, CORS open to Tobler.
A value costs the header (about 60 KB) and one tile. Folders are never written over, so a pin holds.

**Say these on the card, because they can change an answer:**
- **A switched-off network still reads as covered.** The model never lets coverage fall. 3G is off in the UK, Australia and
  the US; 2G is off in Australia, and in the US since 3 August 2026. Tobler's switch-off table is needed before 2G or 3G is
  shown. Until then, show 4G only.
- **The coverage margin is wide and depends on the country** (`margins.json`, `sample.margins_url`). This corrects the 2 Dec
  reply, which said it was the same everywhere for a technology: that held for the UK and the Netherlands only.
- **The UK has no published 4G figure behind its estimate.**
- **Travel times are for 2015, by the fastest land route,** and run about 14 minutes quicker than Google's at the median.
- **No value isn't a no.** 255 and 65535 mean not checked.
- **A heliport on the list isn't a place you may land.** Permission, lighting and hours aren't known.

**Coverage licence, for a commercial product.** The authors release the grid as CC BY 4.0. It was trained on the GSMA's
coverage data, which is sold and whose academic licence bars commercial use. The authors say no GSMA values are passed
on. The record says all this and credits the GSMA data; nobody has asked the authors to confirm. Rob, 23 Dec: ask them when Tobler goes commercial, before anyone pays.

## Not ready

- **Ports as a list.** NGA's site is still down (503 on 22 Dec), so its current terms can't be read. Its 2009
  edition, and copies that quote the 2019 one, say no copyright is claimed, with a disclaimer that must go with any reuse. Rob, 23 Dec: if the site is still down at the end of January, host it anyway.
  Until then: the travel times to a port above, and `port` from OpenStreetMap within reach.
- **Emergency departments, England.** NHS England's statistics pages, where departments are listed by type, tell automated
  readers to keep out, so they weren't read. No other open list with department type was found. Read "not checked".
- **Emergency departments, Northern Ireland.** Not looked for yet.
- **Emergency departments, Australia.** The one national layer with the field (Healthdirect, through Geoscience Australia)
  was due to be withdrawn on 30 November and refuses requests now; its replacement is for government only. The AIHW's
  hospital list refuses automated readers. States not checked. Stopgap: 406 of about 1,220 hospitals in OpenStreetMap
  there say `emergency=yes` (4,884 of about 7,500 in the US; too few to list in Great Britain or the Netherlands).
- **Emergency departments, US.** Medicare's hospital list has a yes or no for emergency services (4,501 yes of 5,435) and is
  public, but gives addresses only. Placing them all needs a geocoding step; queued.
- **Air ambulance bases, and rescue helicopters outside the UK.** No published layer found; only the UK was searched. A
  short hand-made table with a source on every row is something the atlas will hold (`vocab/tables/`, as for Wales).
  Whether a base flies at night has to come from the operator, the UK's ten included. Queued.

## Two more OpenStreetMap kinds (12 Dec, item 4): yes to both

Counts from Geofabrik's taginfo, data to 21 Dec. Small enough to cost nothing; they'd go in `transport` (helipad) and
`community` (ambulance station).

| | GB | IE+NI | NL | AU | US |
|---|---|---|---|---|---|
| `aeroway` = helipad | 1,360 | 294 | 180 | 1,346 | 12,765 |
| `aeroway` = heliport | 29 | 1 | 6 | 2 | 169 |
| `emergency` = ambulance_station | 696 | 74 | 301 | 747 | 2,336 |

`emergency` in `keep_tags`: yes. Tobler adds all three to `catalogue/osm-snapshot.json` (spec v3) and the next builds take
them. **Australia's ACT, NSW and Victoria** still have no `minor-roads` file; Rob has said yes to publishing that build (23 Dec). It waits for Tobler's
spec v3, so one build does both.

## What was and wasn't tested

- Tested: every travel-time layer compared with the author's file at about 130 points, and one cell in each of the 214
  coverage countries, all equal; both read back through the public address with a range request and Tobler's origin
  allowed; the values at Linlithgow, Glen Affric and six other places. Each list and service fetched on the live MCP server;
  coverage, ports, both airport lists and Scotland's emergency departments also found by topic search (the other five
  weren't searched for). All 152 hospital sites placed.
- Known: in a topic search near Glen Affric the two airport lists come 32nd and 38th of 38. Bind them by id; the ranking is
  the atlas's next piece of work.
- Not tested: reading a grid from a browser or from Tobler's Worker; the positions of hospitals against a map, one by one;
  how current OurAirports is; the coverage estimate against any real signal.
