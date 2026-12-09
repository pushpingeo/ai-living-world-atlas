# Green Belt, conservation areas, wide concepts, old surface water: reply (9 Dec 2026)

Tobler's message of 9 Dec (~14:10, a tester at a solar site north-west of Wimborne Minster), passed on by Rob. Rob's
steer (14:52): host only where there's no other route. Contract note: `docs/mcp-tools.md`, 9 Dec evening.

| # | What | Atlas id | Licence as stated | Coverage | Data date | How |
|---|---|---|---|---|---|---|
| 1 | Green Belt, England | `3564abcf6e20b945` | OGL v3 | England, complete (177 councils) | as at 31 Mar 2026 | **Live, MHCLG's own WFS** |
| 1 | Green Belt, Scotland | `f7e8eea9a381b07e` | OGL v3 | partial: 20 councils | monthly copy | Hosted (since 30 Nov) |
| 1 | Green Belt, Wales | none | | | | No national layer; one small Green Belt (Newport) |
| 1 | Green Belt, Northern Ireland | none | | | | No separate Green Belt policy since 2010 |
| 2 | Conservation areas, England | `80e7b5e449003b93` | OGL v3 (HE Open Data Hub terms) | partial: no data from 36 councils, each marked | edited 9 Oct 2026 | **Live, now curated** |
| 2 | Conservation areas, England: the gaps | `3eaf87babe29452a` | OGL v3 | 20 of those 36 councils | monthly copy | **Hosted**, from planning.data.gov.uk |
| 2 | Conservation areas, Wales | `6a17ac6df27d1044` | OGL | Wales | layer date 30 Sep 2025 | In the index, not yet curated |
| 2 | Conservation areas, Scotland | `28bb28f4c35862b3` | OGL v3 | complete (32 councils + Cairngorms) | monthly copy | Hosted (since 30 Nov) |
| 4 | Retired surface water map | `50580970eebca32e` and 12 more | | | | **Out of concept search** from the next publish |

## 1. Green Belt

**England: bind `3564abcf6e20b945`** (`uk-mhclg-green-belt-england`). Not planning.data.gov.uk's copy. Both come from the same MHCLG
compilation, but MHCLG also serves it from its own WFS (`maps.communities.gov.uk/geoserver/dclg_inspire`, one layer
per year from 1997), so the atlas reads it live and hosts nothing. The record reads the 2025-26 layer, which went up on
26 Oct 2026.

- **What a feature is:** one council's share of one Green Belt. 181 features, 177 councils, 16 Green Belts.
  - `GB_Name` (`name_field`) is the Green Belt, named after its urban core: "London", "South West Hampshire",
    "Merseyside and Greater Manchester".
  - `LAD_NM` (`authority_field`, new key) is the council, `LAD_CD` (`code_field`) its code, and `Area_ha` its share.
  - So the tester's "Dorset" was the council, not the Green Belt. The site is in **South West Hampshire** Green Belt,
    Dorset's part of it (checked live at the site, 9 Dec).
- **Licence as stated:** the data.gov.uk record's text says OGL v3 ("Source: Office for National Statistics licensed
  under the Open Government Licence v.3.0; Contains OS data © Crown copyright and database right 2023"). Its CKAN
  licence field says "cc-by", which is wrong for this record. Planning Data's copy says OGL v3. The WFS states no fees
  and no access constraints. The record carries OGL v3 and the attribution line above.
- **Data date:** boundaries as at 31 March 2026. A local plan adopted since then may have moved them; the record says so.
- **Is every council in it? Yes.** MHCLG's statistics for 2025-26 (published 22 Oct 2026) give 177 authorities with
  Green Belt, 1,632,730 ha, around sixteen urban cores. The layer has 177 councils, 1,632,727 ha and 16 Green Belts.
  `completeness: complete`.
- **Size and speed:** a 4 km box at the Wimborne site returned 1 feature, 857 KB, in 1.1 s; one near Barnsley, 3
  features, 2.8 MB. The shapes are whole council shares, so ask for the site box, not a county. Central London: none,
  correctly.
- **Upkeep:** MHCLG adds a layer each October. The record will be repointed to 2026-27 then, with its id pinned so it
  doesn't change (a dated check in the handover).
- **Planning Data's `green-belt`** has the same data (its features carry the same `E06000059/South West Hampshire`
  reference; entry date 22 Oct 2026), although its dataset page says its collector last ran in April 2025. Not needed
  while MHCLG's WFS answers.

**Scotland:** `f7e8eea9a381b07e`, as in the contract since 30 Nov. Partial: 20 councils, and the layer can't say
whether the other 12 have none.

**Wales: no national layer, and almost no Green Belt.**
- Wales has one small Green Belt in an adopted plan: Newport's LDP (2015) keeps a Green Belt on its west side, between
  Newport and Cardiff. Its replacement plan, in preparation, keeps it. Not in the atlas. I didn't check whether Newport
  publishes it as data.
- Elsewhere Welsh plans use **green wedges**, council by council. That's a local designation, not Green Belt.
- **Future Wales (2021) matters more for a screen.** Policies 22 and 34 show "areas for consideration" for Green Belts
  around Wrexham and Deeside and north of Newport and Cardiff. Until Strategic Development Plans designate them,
  decisions should not permit major development there, except in very exceptional circumstances. Those areas are
  drawn on a strategic diagram, not published as a layer.
- So for Tobler: outside Newport, "no Green Belt designated in Wales". Near Newport or Cardiff, or Wrexham and Deeside,
  add that Future Wales restricts major development in its areas for consideration and the check can't map them.

**Northern Ireland: no Green Belt check to make.** Older area plans drew Green Belts, but PPS 21 (2010) replaced them:
the same countryside policy now applies everywhere outside settlement limits, until each council adopts its new plan.
So "not applicable in Northern Ireland; countryside policy (PPS 21) applies outside settlements". Not checked further.

## 2. Conservation areas

**England: bind both, read together.**

- **`80e7b5e449003b93`, Historic England's layer, now curated** (same id). Live, edited 9 Oct 2026, 8,749 features.
  `name_field: NAME`, `authority_field: LPA`, `date_field: DATE_OF_DE` (text, dd/mm/yyyy). Licence: HE Open Data Hub
  terms, released under OGL, "© Historic England and Local Planning Authorities 2026. Contains Ordnance Survey data
  © Crown copyright and database right 2026." HE calls it indicative, not definitive.
- **How "no data" differs from "none":** each of the 36 councils with no data is covered by **one placeholder area**
  named "No data available for publication by HE". The record says so in two new keys, `no_data_field: NAME` and
  `no_data_value`. So:
  - site inside a placeholder: **not checked** (then read the gap-filler below);
  - site in a council with data and in no area: **none in HE's layer**. HE's layer is indicative, so the council's own
    map still decides;
  - never show the placeholder as a conservation area.
- **`3eaf87babe29452a` (`eng-conservation-areas-gaps`), hosted:** Planning Data has the councils' own areas for **20 of the 36**: Ashford,
  Brent, Dover, Enfield, Greenwich, Hammersmith and Fulham, Harrow, Hart, Islington, Knowsley, Leeds, Leicester,
  Newcastle, Norwich, Oldham, Rochford, Rother, Sevenoaks, Stratford-on-Avon, Sutton. 624 areas, monthly. Only those
  councils, so nothing duplicates HE's layer. `name_field: name`, `code_field: reference`, `authority_field:
  organisation`, `date_field: designation-date`, `link_field: documentation-url`, and Planning Data's `quality`
  (`authoritative` means from the council). Stratford-on-Avon lists 76 areas but maps 1, Greenwich 14 of 24 and
  Harrow 27 of 31: treat those three as partly checked.
- **No national data at all for 16 councils:** Cheshire East, Cheshire West and Chester, Chesterfield, Craven, Isle of
  Wight, Malvern Hills, Mid Devon, Rugby, Rushmoor, Solihull, South Hams, Tunbridge Wells, Wakefield, West
  Lancashire, Windsor and Maidenhead, Wokingham. "Not checked" there. Some publish their own layer; not looked at.
- **Why not Planning Data's whole dataset instead of HE's?** It says it's a work in progress and has duplicates
  (some areas twice, once from HE and once from the council), and it's a download, not a service, so it would have to
  be hosted. HE's layer is live and clean; Planning Data fills its holes.

**Wales:** `6a17ac6df27d1044`, Cadw's *Conservation Area Boundaries in Wales* (OGL; layer dated 30 Sep 2025), in the
index. Still to curate (handover queue item 4). **Scotland:** `28bb28f4c35862b3`, complete. **Northern Ireland:**
not looked at this time.

## 3. Concept tags that are too wide

Agreed on every example. This is the ranking work (handover queue item 3), so it's answered here and fixed there
rather than patched one tag at a time:

- **Designation against inventory or scheme.** The plan: a second tag (`designation` / `inventory` / `scheme` /
  `grid`) set by rules on publisher and title, and `find_datasets` ranking designations first for `protected-area`
  and `heritage-site`. NHLC grid squares, LNRS areas, stewardship agreements and the Priority Habitats Inventory would
  stop crowding out SSSI, SAC, SPA, listed buildings and scheduled monuments.
- **Superseded editions** (four Built Up Areas, LSOAs under `settlement`): the ranking marks the newest edition best in
  class (`vocab/best_in_class.yaml` already has the mechanism) and demotes the rest.
- **The same dataset under two publishers** (Chalk Rivers from Natural England and from the Defra group organisation):
  the lookup by service address in the same work joins them, or marks one as the copy.
- Meanwhile, Tobler's checks that bind record ids aren't affected. Only concept searches are.

## 4. The retired surface water map

Done, and wider than asked. `50580970eebca32e` is one of **thirteen** layers of the old map in the index: extents at
3.3%, 1% and 0.1%, depths, flow directions and the suitability layer, on both the EA's and the Defra group's ArcGIS
Online organisations. Their newest data edit is April 2024, before the current map (January 2025). All thirteen lose
their concepts (`vocab/concept_overrides.yaml`), so a `flood-risk` concept search stops returning them from the next
publish. A text search still finds them by title. Not touched: `1b5f4da0bacc4431` (Indicative Flood Risk Areas, a
different product).

## Scotland and Wales, checked (9 Dec, late; Rob asked at 17:04)

**Scotland.** `f7e8eea9a381b07e` has green belt from 20 councils. The other 12 were checked against their adopted
plans, and the result is now in the record as **`council_status`**, one line per council:

| Council | Green belt? | How checked |
|---|---|---|
| Angus | none | LDP 2016, whole text searched: no mention (32 of "conservation area", so the text read) |
| Dundee City | none | LDP 2019, whole text searched |
| East Ayrshire | none | LDP2 (adopted 8 April 2024), whole text searched |
| North Ayrshire | none | LDP2 (2019), whole text searched. A West Kilbride community plan asks for one; it isn't designated |
| Moray | none | The council's own statement (it uses Countryside Around Towns around Elgin, Forres, Buckie, Keith, Lossiemouth) |
| Highland | none found | Inner Moray Firth LDP2 (Inverness), read in part; uses green networks |
| Dumfries and Galloway | none found | LDP2 (2019), read in part |
| Scottish Borders | none found | LDP 2024, read in part; uses Countryside Around Towns |
| Orkney, Shetland, Na h-Eileanan an Iar | not read, none known | No green belt in any list of Scotland's green belts found |
| **South Ayrshire** | **yes** | LDP2 (2022), policy STRAT2: three areas around Ayr, Prestwick and Troon, about 3,840 ha |

- **South Ayrshire is the gap that matters.** The council serves its green belt live
  (`gisext.south-ayrshire.gov.uk/.../Inspire/OpenData/MapServer/10`), but both its ArcGIS item and its
  SpatialData.gov.scot record license it for personal, non-commercial use only, with no passing it on. That's
  presumably why it isn't in the Spatial Hub layer. So the atlas doesn't serve it, and for a site in South Ayrshire
  Tobler should say "there is green belt in this council; not checked", never "none". Rob's call: ask the council to
  release it under OGL (a short email; draft on request).
- "Read in part" means the parts of the plan I could reach (the web reader covered about the first fifth to quarter of
  each), plus the policy lists. No mention of green belt anywhere I read, and each uses another designation.
- Not checked: Aberdeen City, East Renfrewshire, Renfrewshire and the other councils in the layer are taken as given.

**Wales.** Nothing to add to section 1 above: Newport's green belt (LDP 2015) is the only one in force, and Newport
publishes it only on its plan's PDF maps (none found as data). Tobler's line stays "no green belt designated" outside
Newport, with the Future Wales caveat near Newport, Cardiff, Wrexham and Deeside.

## Checked, and not checked

- **Checked from the workspace, 9 Dec afternoon:** MHCLG's WFS with the Worker's own two request forms (1.1.0 CRS84,
  1.0.0 EPSG:4326) at the Wimborne site, Barnsley and central London; lon/lat order is right. The whole 2025-26 layer
  against MHCLG's statistics. HE's layer: fields, the 36 placeholders, edit date. Planning Data at test points in
  Islington, Greenwich, Leeds, Newcastle and Norwich. The gap-filler built locally (624 features, 0.2 MB). Tests: 137
  pass.
- **Checked live on the MCP, 9 Dec 15:20 and 15:41** (after curated run 7, the files run and the curated tag run):
  - Green Belt `3564abcf6e20b945`: at the Wimborne site, 1 feature (Dorset, South West Hampshire) in 1.7 s, and with
    its shape in 1.5 s; central London, none, 0.2 s; Barnsley 5 km, Barnsley and Wakefield, 1.2 s. `get_dataset`
    shows `authority_field`, `completeness: complete`, `data_date: 2026-03-31`.
  - HE `80e7b5e449003b93`: St Albans, the St Albans conservation area; Leeds centre, the "No data available"
    placeholder, as it should. `get_dataset` shows `no_data_field` and `no_data_value`.
  - Gap-filler `3eaf87babe29452a`: Leeds centre 3 areas, Islington 7, each with its council in `organisation`; St
    Albans none (HE has it), as it should.
  - Concept search: `flood-risk` near Hull returns none of the 13 old layers (164 matches). A text search for "risk of
    flooding from surface water" puts `41de546bf15fc7fa` first and still lists four old layers further down, by
    design. `land-use-plan` near Wimborne puts the Green Belt record 2nd.
  - **Not good yet, ranking:** `flood-risk` near Hull ranks the current surface water map 26th of 164, and
    `heritage-site` in central Leeds doesn't show HE's conservation areas in the top 20 of 58. Tobler's checks bind
    ids, so they aren't affected; concept search is, and that's queue item 3. The gap-filler's own tags go live with
    the deploy after its tag run (started 15:34).
- **Not checked:** any Tobler screen end to end. Newport's Green Belt as data. Northern Ireland's conservation areas.
  Whether the 16 councils with no national data publish their own layers.
