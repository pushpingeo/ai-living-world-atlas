# Authority levels: edge cases for Rob (22 Dec 2026)

**Answered 22 Dec 2026, 21:39: Rob took every recommendation; all applied the same evening** (decisions.md). The tables
below are as he saw them. Two differences found while applying them: RVO has no offshore wind layers in the index, so only
its Natura 2000 layers moved up; and centralilmaps.com (1 layer) was left alone, as its owner isn't clear.

Standing step 3. Each has the level the rules give it now and the one recommended. Anything unanswered keeps "now".
Counts are datasets in the 22 Dec index. Nothing here is live.

Levels, highest first: national or international authority, national, regional, local, academic, other, unknown.

## UK
| # | Who | Datasets | Now | Recommended | Why |
|---|---|---|---|---|---|
| 1 | Devolved bodies: SEPA, NatureScot, HES, Scottish Forestry, Marine Directorate, Crown Estate Scotland, NRS; NRW, Cadw, RCAHMW; DAERA/NIEA, DfC | 1,886 | regional | national authority | each is the only authority for its subject in its nation; as "regional" SEPA ranks below the Environment Agency |
| 2 | Uncredited layers on Defra group's two ArcGIS organisations | about 270 | national | national authority | 144 name Natural England in the title; the organisation also carries the MMO's and the EA's |
| 3 | The Crown Estate | 22 | national | national authority | it grants the seabed leases, so its register is the source |
| 4 | UK-AIR maps on Ricardo's server | 50 | unknown | national | Defra's service on its contractor's server |
| 5 | Canal & River Trust | 20 | other | national | a charity, but the statutory navigation authority |
| 6 | "Oil & Gas Authority" on ukogl.org.uk | 12 | other | other (no change) | it's the UK Onshore Geophysical Library's server; NSTA has its own |
| 7 | "Atkins Geospatial" and "Scottish Government SpatialData.gov.scot" on msmap1.atkinsgeospatial.com | 816 | (as 1) | name both Marine Directorate | it's Scotland's marine plan map service; Atkins only hosts it |

## US
| # | Who | Datasets | Now | Recommended | Why |
|---|---|---|---|---|---|
| 1 | District of Columbia (DCGIS) | 936 | local | regional | does a state's job as well as a city's |
| 2 | State services run at a university: NH GRANIT, Illinois State Water Survey, Colorado Natural Heritage Program | 461 | academic | regional | the state's official source; Illinois's and Kentucky's geological surveys are already regional |
| 3 | Public bodies on .org and .com servers that the seed list calls businesses (Okaloosa County, Baltimore Metropolitan Council, Cape Cod Commission, SFMTA and a dozen more) | about 540 | other | local or regional, with their real names | same cure as the state domains: a correction per server |
| 4 | State agencies with clipped names ("Florida Dep", "Minnesota Mda", "Oregon O") | about 1,900 | regional | regional, with their real names | the level is right; the name is what people see |
| 5 | Susquehanna River Basin Commission; Gulf fishery council | 171 | national | regional | each covers one basin or one sea area |
| 6 | Tribal governments (Squaxin Island, Coeur d'Alene, Snoqualmie, Tulalip) | 115 | local or other | regional | sovereign governments; the scale has no level of its own for them |

## Australia
| # | Who | Datasets | Now | Recommended | Why |
|---|---|---|---|---|---|
| 1 | State agencies (planning, mining, heritage, land titles) | about 7,300 | regional | regional (no change) | by law they are the authority for these, but so are 50 US states; better handled in step 5, by ranking the state's body first for those subjects inside its own state |
| 2 | Logan City Council's planning scheme on WSP's server | 904 | unknown | local, named Logan City Council | at least 700 of them are older versions of the scheme (the current one is 9.2) or drafts; those should be marked too |
| 3 | CSIRO and AIMS | 546 | academic | national | national science agencies, but not the authority for what they map |
| 4 | National Heavy Vehicle Regulator | 15 | national | national authority | it administers the heavy vehicle law everywhere but WA and the NT |
| 5 | North West Atlas | 37 | national | academic | a research programme's data portal |

## Netherlands
| # | Who | Datasets | Now | Recommended | Why |
|---|---|---|---|---|---|
| 1 | Het Waterschapshuis (the water boards together) | 196 | regional | national authority | one national set, including the AHN height model and flood defences |
| 2 | The twelve provinces together (IPO) | 16 | regional | national authority | the provinces designate the nature network; this is their joint national set. Single provinces stay regional |
| 3 | RVO | 327 | national | national authority for Natura 2000 and offshore wind; national for the rest | 214 of the 327 are its heat atlas. Needs a rule by address path, not one level for the body |
| 4 | ProRail | 45 | other | national | state-owned, runs the rail network |
| 5 | Informatiehuis Water | 7 | regional | national | national water reporting, run jointly |
| 6 | Rijkswaterstaat and RIVM on hale connect | 24 | national (model) | national authority | their own INSPIRE services on a hosting company |

## Too small or too unclear to ask about
"IGO" (4) and a tree-felling list with no owner (6) in the Netherlands, and maps.crgov.com (9) in the US stay unknown.
