# Australian and Dutch sources for Tobler's checks (5 Dec 2026)

From the atlas chat, for the Tobler chat. Rob asked (21:37) after a Perth screen came back with three topics where a UK
site gets about eleven. Every atlas id below is a curated record on the publisher's own service; every field name was
read from a live `fetch_features` answer tonight (mcp-ask, 21:39 and 21:56 UTC). Shaped like `checks.json` `sources`
entries, and meant to become the first per-country default set (see "Later").

## Why Perth got three topics

1. **`catalogue/checks.json` has no Australian or Dutch sources.** Of 62 checks, sources cover the UK nations, the US,
   "World" and European seas. In Perth only the World layers ran (IMMA, GEM faults, Native Land).
2. **`js/config.js`: `osmSnapshotMarkets: ["uk", "nl"]`.** Australia isn't listed, so all twelve OSM checks went to
   Overpass, which was down. The atlas's AU copy is on spec v2 since 19:49 tonight (Perth fully built; ACT, NSW and
   Victoria still v1 until 8 Dec). **Adding `"au"` is the biggest single fix.**
3. **The bring-in offer picked a crawled layer** (DPLH-108, "not confirmed for commercial use") because the curated WA
   Aboriginal register isn't wired to any check.

Biodiversity came back "insufficient evidence" because `bio.national-sites` is a must-check with no AU source. CAPAD
fixes that.

## Regions

`in` is decided on real outlines for the UK (`data/ref/uk-areas.json`). AU and NL need the same: states and territories
(ABS ASGS 2021 STE, CC BY 4.0) and provinces (CBS/PDOK bestuurlijke gebieden, CC BY 4.0). Until then, the national
records can use the country, and the state ones their state's box (the `extent` below, from the atlas record).

## Australia

National records (in: Australia):

| Check | atlas_id | Record | name_field | code_field | Notes |
|---|---|---|---|---|---|
| bio.national-sites | `2eebaf74780b369a` | CAPAD terrestrial | `NAME` | `PA_ID` | All protected areas; `TYPE` for class (Conservation Park, Nature Reserve…), `IUCN`. **Fixes the must-check** |
| landscape.national-parks | `2eebaf74780b369a` | CAPAD terrestrial | `NAME` | `PA_ID` | where `TYPE = 'National Park'` |
| bio.marine-protected | `630e5b048e552af7` | CAPAD marine | `NAME` | `PA_PID` | |
| bio.marine-protected | `f37a921726605439` | Australian Marine Parks (zones) | `RESNAME` | `POLYGONID` | `ZONENAME` as class |
| bio.marine-protected | `541ead1d03884da2` | Great Barrier Reef Marine Park zoning | `PART_DESC` | `NAME` | `ALT_ZONE` (colour) as class |
| bio.ramsar | `19cf6887948dea7f` | Ramsar wetlands | `RAMSAR_NAME` | `REFCODE` | |
| heritage.world-heritage, whs-buffer | `61907761b95f5793` | World Heritage areas and buffers | `NAME` | `PLACE_ID` | `STATUS` ("Declared property"; buffer value not seen tonight: check) |
| heritage.listed-buildings | `392cae6cd0f61949` | National Heritage List | `NAME` | `PLACE_ID` | `CLASS` (Historic, Natural, Indigenous) |
| heritage.listed-buildings | `aed8fd81aeede592` | Commonwealth Heritage List | `NAME` | `PLACE_ID` | |
| indigenous (new: native title) | `8fa7060f008aa060` | Native title determinations | `Name` | `Tribunal_ID` | `Determined_Outcome`: "exists" vs "does not exist" matters |
| indigenous (new) | `8e8b8467f00e0865` | Register of Native Title Claims | `Name` | `Tribunal_ID` | none near Perth (correct) |
| indigenous (new) | `8c6257abf59b7e80` | Indigenous Land Use Agreements | `Name` | `Tribunal_ID` | `Agreement_Type` |
| bio (new: threatened species) | `b22a06982f5260d2` | SNES modelled distributions | `SCIENTIFIC_NAME` | `MAP_TAXON_ID` | `PRESENCE_CATEGORY`; many overlapping polygons: count species, not features |
| context (new: EPBC referrals) | `45338ab24233a8dd` | EPBC Act referrals | `NAME` | `REFERENCE_NUMBER` | `REFERRAL_DECISION`, `YEAR`: "what's been proposed nearby" |
| bio (Indigenous Protected Areas) | `868a2b1a726ec1d0` | IPAs | `NAME` | | |
| ground.landfill | `3e2cf0ee7b684466` | GA waste management facilities | `facility_name` | `unique_record_id` | `facility_infrastructure_type` |
| ground.mining-waste | `7d565ad35e8e82b5` | GA mine waste | `MINE_WASTE_NAME` | `ENO` | `WASTE_STRUCTURE` |
| topo.elevation | `cc91e7a6f623140a`, then `ba5a7a94ce2dd648` | GA 5 m lidar, 1 second DEM | | | values, identify |
| all OSM checks | `osm-copy-au` | OSM copy | | | add `"au"` to `osmSnapshotMarkets` |

State records:

| Check | State | atlas_id | Record | name_field | code_field | Notes |
|---|---|---|---|---|---|---|
| heritage.listed-buildings | NSW | `55e692cc1e2515d7` | State Heritage Register | `ITEMNAME` | `LISTINGNO` | |
| heritage.listed-buildings | VIC | `b4f5f4ab73f3734f` | Victorian Heritage Register | `SITE_NAME` | `VHR_NUM` | |
| heritage.scheduled-monuments | VIC | `5e29dc2787eb459d` | Victorian Heritage Inventory (archaeology) | `SITE_NAME` | `VHI_NUM` | |
| heritage.listed-buildings | QLD | `b19cd3b661b2c825` | Queensland heritage register | `placename` | `place_id` | |
| heritage.listed-buildings | WA | `3b3efd78f912f886` | State Register of Heritage Places | `place_name` | `place_no` | open on Rob's decision 5 Dec |
| heritage.listed-buildings | TAS | `6683cee900a98c5d` | Tasmanian Heritage Register | `THR_NAME` | `THR_ID` | |
| heritage (new: Aboriginal heritage) | WA | `a79dc68d784ed6b8` | Aboriginal Cultural Heritage Register | `name` | `ach_identifier` | show `terms`; respect `restricted_place`, `culturally_sensitive`, `boundary_reliable`. Open on Rob's decision |
| heritage (new: Aboriginal heritage) | VIC | `94fa3aef061c3fc8` | Areas of cultural heritage sensitivity | | `vdpid` | `sensitivity` = YES: "inside" answer |
| indigenous | VIC | `db9039ba8a64b753` | Registered Aboriginal Parties | `name` | `id` | who to consult |
| hazards (new: bushfire) | NSW | `ea5f8d6f9aebcc29` | Bush fire prone land | | | `d_Category` as class (Vegetation Category 1-3, Buffer); 638k features: dense |
| hazards (new: bushfire) | VIC | `57c249ab7014f1eb` | Designated bushfire prone areas | `lga_name` | `plan_number` | inside |
| hazards (new: bushfire) | WA | `dff89fa939732600` | Bush fire prone areas (OBRM-026) | `designation` | | inside |
| air.permitted-sites | NSW | `dda78b96ce8f48f7` | Environment protection licences | `AcountablePartyName` | `EPL` | `PrimaryScheduledActivity`; licence not stated |
| air.permitted-sites | QLD | `0ae1001313dcb65a` | Environmental authorities | `primary_holder` | `permit_ref_no` | `era` |
| air.permitted-sites | TAS | `36077cbc2b19b3af` | EPA regulated sites | `CLIENT_NAME` | `SITEID` | `ACTIVITY_CATEGORY` |
| ground.council-records (contaminated land) | NSW | `72bdef1614fc2fda` | Contaminated land notified to the EPA | `SiteName` | | `ContaminationActivityType` |
| ground.council-records | NSW | `7c8ed69c4821d0ef` | Record of notices | `Site_Name` | `Area_No` | |
| ground.council-records | VIC | `ecfa7155cd9c6baf` / `ef7d25de438c6e16` | EPA Priority Sites (points / areas) | `address` | `notice_number` | `issue` |

National Pollutant Inventory (`au-npi-facilities`, hosted) suits `air.permitted-sites` for every state; its id is in
mcp-tools.md.

**Not covered yet:** flood (the atlas's AU flood pack, scoped tonight), farmland and land use (national CLUM to add),
groundwater protection (WA's is under DataWA terms), landscape designations (no AU equivalent), SA and NT heritage, QLD
and SA bushfire, surface water. Say "no source for this state", not "none".

## Netherlands

All in: Netherlands unless marked Zuid-Holland (ZH), Zeeland or Noord-Holland (NH).

| Check | atlas_id | Record | name_field | code_field | Notes |
|---|---|---|---|---|---|
| bio.sac | `9727d665d1fefb83` | Natura 2000 (RVO) | `naam_n2k` | `sitecode_h` | where `beschermin` contains `HR` |
| bio.spa | `9727d665d1fefb83` | Natura 2000 (RVO) | `naam_n2k` | `sitecode_v` | where `beschermin` contains `VR` |
| bio.national-sites | `4c505f40f1311973` | Natuurnetwerk (NNN) | `Onderverdeling` | | **ZH only**; national NNN is queue 2(ii) |
| bio (meadow birds) | `100577f938cfc1b0` | Meadow bird areas | `Werkingsgebied` | | ZH |
| water.flood-zones | `c9be2e5c9091c9cc`, `edb54a87113dd2bb`, `23f830af03a8b07d` | ROR3 flood depth T10, T100, T1000 | | | classes: `legenda` (depth band) |
| water (flood defences) | `eaa82aacf611ec76` | Primary defences and their legal standard | `TRAJECT_ID` | | `NORMGRP_O` |
| water (flood defences) | `4563cecca85eb8ee`, `e5d917180e6b0ea9` | Regional / water-board defences | `naam` | `code` | |
| water (protection zones) | `651b240144413f48` | Water-board protection zones | | `code` | building restrictions near dikes |
| water.source-protection | `3405c2be84260997`, `b668c500d2cd403f`, `5f87eb3c3010bb00` | Groundwater protection, abstraction areas, bore-free zones (RIVM) | `pompstat` | `sid` | `label` as class |
| heritage.listed-buildings | `c01b690926120ca5` | Rijksmonumenten | `hoofdcategorie` | `rijksmonument_nummer` | points; `kwaliteit_geometrie` |
| heritage (conservation areas) | `38e3c6f56443a76f` | Protected town- and villagescapes | `NAAM` | `BRON_ID` | |
| heritage.world-heritage, whs-buffer | `8c37bb367155f3c3` | World Heritage (RCE) | `NAAM` | `REF_NR` | `WAARDE` = bufferzone for buffers |
| heritage.scheduled-monuments | `7f87520e311460a7` | Archaeology, high value | `Werkingsgebied` | | ZH; national AMK not published |
| landscape.local-designations | `b2675ae9e3899f3a` | Quiet areas | `Werkingsgebied` | | ZH |
| ground.peat | `1ca59aff62d63b99`, `26aeef445477115c` | Peat meadows; BRO soil map | `Werkingsgebied`; `Bodemclassificatie_naam` | | ZH |
| ground.council-records | `231d99a8a7586e28` | Soil Act decisions (WKPB) | | | national |
| ground.landfill | `b822efc24a0a7512` | Former landfills | `locatie` | `code` | Zeeland |
| ground.landfill | `56b77c065cb619e9` | Former landfills | `loc_naam` | `loc_code` | NH |
| air.permitted-sites | `73963d5137969e18` | Industrial releases (RIVM, E-PRTR) | `productionsite_name` | `nationalid` | |
| air (new: nitrogen deposition) | `0943b3dd7ccc1f53` | AERIUS total deposition | | `receptor_id` | `total_deposition` (mol/ha/yr): value_at_site. Decisive for Dutch permits |
| community.homes | `ff22b0891119a0ce` | BAG addressable units | | | where `gebruiksdoel` contains `woonfunctie`; better than OSM for homes |
| material.power-lines | `b52247b4ddfd1745` | High-voltage lines (RIVM Netkaart) | `naam_fe` | `fe_code` | `spanning__`, `rekenafs_1` (calculation distance) |
| material.pipelines | `bea8e6b649189434` | Gasunie pipelines | `Leiding` | | ZH |
| land.farmland-grade | `cb6b5456f94fa3bb` | Crop parcels (BRP) | `gewas` | `gewascode` | land use, not a grade: label it so |
| topo.elevation | `netherlands-ahn-dtm-featureinfo` | AHN heights | | | values |

## Later: per-country defaults that users can change

Rob wants each country to have a default set of sources per check that users can swap. The tables above are that default
set for AU and NL, written by hand. Proposed split, to agree in a joint design chat:
- the **atlas** publishes the defaults (check id → atlas ids, fields, filter, region, licence) as a file or an MCP
  tool, curated and tested;
- **Tobler** reads them, shows them, and keeps each user's or project's changes.

## Test after wiring

One site in each state capital (Perth, Sydney, Melbourne, Brisbane, Hobart, Adelaide, Darwin, Canberra) and two in the
Netherlands (Hoeksche Waard, Nijkerk), before and after. Count topics answered, and must-checks answered, against a UK
site. Perth tonight: 3 topics, 14 of 19 checks not checked.
