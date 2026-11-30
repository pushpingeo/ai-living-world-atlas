# Australia data pack (30 Nov 2026)

Reply to Tobler's request of 23 Nov (`docs/atlas-requests.md` in the Tobler repo, item 4: "national packs for the other
focus markets"), built on 30 Nov evening at Rob's ask. 29 curated records in `vocab/seeds/au-pack.yaml`, keyword
`au-pack`. They **go live with the merged curated run** (1 Dec, queue item 3). Until then the crawled copies of 28 of them
are already in the atlas under the same ids, with crawled metadata.

How it was checked: every service was asked from GitHub's runners (probe rounds 70-72, 30 Nov 16:50-17:30 UTC) for its
layer description, a count, and features in a test box in the state it covers, using the same query the MCP server's
`fetch_features` sends (lon/lat out). NNTT and GBRMPA are on ArcGIS Online and were read directly. All answered in about
a second. Licences were read from each publisher's own catalogue record or service, and quoted as they state them.

**Ids.** 28 of the 29 were already in the crawled index (`spike-canz`) and keep the id they had there (pinned). The
curated record replaces the crawled copy at publish, so an id anyone has already used still works. One is new:
`au-gbrmp-zoning`, `541ead1d03884da2`.

Test boxes: Latrobe Valley VIC (146.3-146.7 E, 38.10-38.35 S), Hunter NSW (150.8-151.2 E, 32.4-32.8 S), Gladstone QLD,
Perth hills WA, Hobart TAS, and the reef off Gladstone.

## National: matters of national environmental significance and protected areas

| What | Record | Id | Publisher | Licence | Name / code / class fields | Features | In the test box |
|---|---|---|---|---|---|---|---|
| Protected areas, terrestrial (CAPAD) | `au-capad-terrestrial` | `2eebaf74780b369a` | DCCEEW | CC BY 4.0 | `NAME` / `PA_ID` / `TYPE` | 14,492 | Tanjil East bushland reserve, Traralgon South flora and fauna reserve |
| Protected areas, marine (CAPAD) | `au-capad-marine` | `630e5b048e552af7` | DCCEEW | CC BY 4.0 | `NAME` / `PA_PID` / `TYPE` | 5,337 | Great Barrier Reef Coast Marine Park |
| Indigenous Protected Areas | `au-indigenous-protected-areas` | `868a2b1a726ec1d0` | DCCEEW and NIAA | CC BY 3.0 | `NAME` / `IPA_ID` / `STATUS` | 120 | Risdon Cove |
| Ramsar wetlands | `au-ramsar-wetlands` | `19cf6887948dea7f` | DCCEEW | CC BY 4.0 | `RAMSAR_NAME` / `REFCODE` / `WETLAND_NAME` | 121 | none (correct: Corner Inlet and Gippsland Lakes are outside it) |
| World Heritage areas and buffer zones | `au-world-heritage-areas` | `61907761b95f5793` | DCCEEW | CC BY 4.0 | `NAME` / `PLACE_ID` / `STATUS` | 49 | Australian Convict Sites (Cascades Female Factory), with its buffer zone |
| National Heritage List | `au-national-heritage-list` | `392cae6cd0f61949` | DCCEEW | CC BY 3.0 | `NAME` / `PLACE_ID` / `CLASS` | 151 | Cascades Female Factory |
| Commonwealth Heritage List | `au-commonwealth-heritage-list` | `aed8fd81aeede592` | DCCEEW | CC BY 3.0 | `NAME` / `PLACE_ID` / `CLASS` | 385 | Anglesea Barracks, Hobart GPO |
| Australian Marine Parks (Commonwealth waters) | `au-marine-parks` | `f37a921726605439` | DCCEEW, Parks Australia | CC BY 4.0 | `RESNAME` / `POLYGONID` / `ZONENAME` | 216 | none (correct: the box is inside the GBRMP) |
| Great Barrier Reef Marine Park zoning | `au-gbrmp-zoning` | `541ead1d03884da2` (new) | GBRMPA | CC BY 4.0 | `PERMIT_DESC` / `NAME` / `TYPE` | 755 | Habitat Protection zone at Rock Cod Shoal |
| Threatened and migratory species (SNES) | `au-snes-species` | `b22a06982f5260d2` | DCCEEW | CC BY 3.0 AU (matched by title) | `VERNACULAR_NAME` / `MAP_TAXON_ID` / `PRESENCE_CATEGORY` | 4,382 | yes (answer too big to read whole: ask without geometry) |
| EPBC Act referrals | `au-epbc-referrals` | `45338ab24233a8dd` | DCCEEW | CC BY | `NAME` / `REFERENCE_NUMBER` / `STATUS_DESCRIPTION` | 8,111 | Gippsland Offshore Wind Transmission (2024/09980), Gippsland Renewable Energy Zone |

- **SNES** is one modelled range per listed species, each marked known, likely or may occur. A box returns every species
  whose range covers it: the screen's "which listed species may be here", not survey records. Sensitive species are left
  out of the public data. The polygons are huge; call `fetch_features` with `include_geometry: false`.
- **Threatened ecological communities** have no national service that I could find. NSW and WA publish their own; not in
  this pack.

## National: native title (National Native Title Tribunal)

All six are on the Tribunal's own ArcGIS Online organisation, CC BY 4.0 (the NNTT's Geospatial Data Model, Feb 2025).
The Tribunal says the data is for general information and shouldn't be relied on for cultural heritage matters; that is
in each record's `terms`.

| What | Record | Id | Name / code / class | Features | Latrobe Valley box |
|---|---|---|---|---|---|
| Determinations (National Native Title Register) | `au-nntt-determinations` | `8fa7060f008aa060` | `Name` / `Tribunal_ID` / `Determination_Type` | 692 | Gunai/Kurnai People (VCD2010/001) |
| Determination outcomes | `au-nntt-determination-outcomes` | `f64cc3f15f3d5ccf` | `Name` / `Tribunal_ID` / `Determined_Outcome` | 1,179 | Gunai/Kurnai People |
| Register of Native Title Claims | `au-nntt-claims-register` | `8e8b8467f00e0865` | `Name` / `Tribunal_ID` / `Status` | 101 | none in the Hunter box |
| Schedule of applications | `au-nntt-applications-schedule` | `a4ccc0c74f6aafd7` | `Name` / `Tribunal_ID` / `Status` | 190 | none in the Hunter box |
| Indigenous Land Use Agreements | `au-nntt-iluas` | `8c6257abf59b7e80` | `Name` / `Tribunal_ID` / `Agreement_Status` | 1,549 | Gunaikurnai Settlement ILUA (VI2010/003) |
| Registered Native Title Bodies Corporate | `au-nntt-rntbcs` | `f32bb82f084dbb6b` | `Corporation_Name` / `ICN` / `Related_Determination` | 298 | Gunaikurnai Land & Waters Aboriginal Corporation RNTBC |

## States: heritage and Aboriginal cultural heritage

| What | Record | Id | Publisher | Licence | Name / code / class | Features | Test box |
|---|---|---|---|---|---|---|---|
| NSW State Heritage Register (curtilages) | `au-nsw-state-heritage-register` | `55e692cc1e2515d7` | Heritage NSW | CC BY | `ITEMNAME` / `LISTINGNO` / `LISTING` | 1,825 | Wambo Homestead |
| Victorian Heritage Register | `au-vic-heritage-register` | `b4f5f4ab73f3734f` | Heritage Victoria | CC BY 4.0 | `SITE_NAME` / `VHR_NUM` / `HERITAGE_OBJECT` | 2,682 | Morwell Power Station and Briquette Factory |
| Victorian Heritage Inventory (archaeology) | `au-vic-heritage-inventory` | `5e29dc2787eb459d` | Heritage Victoria | CC BY 4.0 | `SITE_NAME` / `VHI_NUM` / `HERITAGE_OBJECT` | 7,228 | Driffield 4 |
| Areas of Aboriginal cultural heritage sensitivity (VIC) | `au-vic-aboriginal-heritage-sensitivity` | `94fa3aef061c3fc8` | First Peoples - State Relations | CC BY 4.0 | `sensitivity` / `vdpid` | 57,203 | yes |
| Registered Aboriginal Parties (VIC) | `au-vic-registered-aboriginal-parties` | `db9039ba8a64b753` | First Peoples - State Relations | CC BY 4.0 | `name` / `id` / `short_name` | 12 | Gunaikurnai Land and Waters Aboriginal Corporation |
| Queensland heritage register | `au-qld-heritage-register` | `b19cd3b661b2c825` | Queensland DETSI | CC BY 4.0 | `placename` / `place_id` / `status` | 1,798 | Gladstone Central State School |
| WA State Register of Heritage Places | `au-wa-state-heritage-register` | `3b3efd78f912f886` | WA DPLH | **not open** (see below) | `place_name` / `place_no` / `her_record` | 2,325 | Daylesford, Bassendean |
| WA Aboriginal Cultural Heritage Register | `au-wa-aboriginal-heritage-register` | `a79dc68d784ed6b8` | WA DPLH | **not open** (Custom, Active Acceptance) | `name` / `ach_identifier` / `place_type` | 15,289 | Riley Road, Stoneville (modified tree) |
| Tasmanian Heritage Register | `au-tas-heritage-register` | `6683cee900a98c5d` | Heritage Tasmania (the LIST) | CC BY 3.0 AU | `THR_NAME` / `THR_ID` / `REG_STATUS` | 5,522 | Hobart townhouses |

- **Victoria's sensitivity layer** is what decides whether a project needs a mandatory Cultural Heritage Management Plan.
  It doesn't show where Aboriginal places are. The **RAP** layer says which Traditional Owner organisation evaluates the
  plan; its contact, phone and email fields can name a person, and the record's terms say to leave them out.
- **WA's State Register** says CC BY 3.0 AU on the service (2014) but DataWA lists it as "Custom (Active Acceptance)".
  Until someone reads DataWA's terms it is marked not open. The **Aboriginal Cultural Heritage Register** is Custom only.
  It flags restricted and culturally sensitive places, and says when a boundary isn't reliable.
- **South Australia** isn't here: the LocationSA service refused GitHub's runners twice (403). data.sa.gov.au has the
  SA Heritage Places as a CC BY GeoJSON download (updated daily), so hosting a copy would fix it. That's a call for Rob.
- **Local heritage** (councils' planning-scheme overlays) isn't in the pack in any state.

## States: bushfire

| What | Record | Id | Publisher | Licence | Name / code / class | Features | Test box |
|---|---|---|---|---|---|---|---|
| Bush fire prone land (NSW) | `au-nsw-bushfire-prone-land` | `ea5f8d6f9aebcc29` | NSW RFS | CC BY | `d_Category` / `Category` | 638,289 | Vegetation Category 1 |
| Designated bushfire prone areas (VIC) | `au-vic-bushfire-prone-areas` | `57c249ab7014f1eb` | Vic DTP | CC BY 4.0 | `lga_name` / `plan_number` | 76 | Baw Baw, Latrobe |
| Bush fire prone areas, OBRM-026 (WA) | `au-wa-bushfire-prone-areas` | `dff89fa939732600` | WA DFES | CC BY 4.0 | `designation` / `planningarea` / `type` | 236 | Bush Fire Prone Area (Armadale) |

Queensland's and South Australia's statewide bushfire layers weren't found as services. Victoria's Bushfire Management
Overlay (planning) is a separate layer, not included.

## Already in the atlas for Australia

The pollution pack (`au-pollution-pack`, 9 records: EPA Victoria, NSW EPA, Queensland, Tasmania, Geoscience Australia
waste and mine waste), the National Pollutant Inventory (hosted), Geoscience Australia elevation (5 m lidar and 1 second,
values at a point), and the OpenStreetMap copy (`osm-copy-au`).

## Not checked or not found

- Flood: no national service; each state and many councils publish their own. Not in this pack.
- NT and ACT heritage registers; SA bushfire; national threatened ecological communities.
- Whether each service also answers Tobler's Worker (Cloudflare) wasn't tested. The runners are cloud machines too, and
  they all answered.
