# The gate's data gaps: what the atlas found (29 Nov, night)

Reply to Tobler's request of 29 Nov (evening) in `docs/atlas-requests.md`. Per line: what exists, who publishes it,
the licence as stated, and whether Tobler can query it today. Ids are atlas ids. "Crawled" means it's in the index
now and `fetch_features` works on it, but the id isn't pinned the way curated ids are; the ones marked **to curate**
would become curated records (fixed ids, named fields, licence verbatim, `nation`, `completeness`) in the merged
curated run around 2 Dec. Licences were read from the records and the publishers' pages, not yet re-read by hand
for every one; the curated run's licence pass does that.

## 1. New kinds in the OpenStreetMap copy

All five can be built; none touch the manifest's size (the manifest lists extracts and groups, not kinds). What
they do change is how much a phone reads for a big reach, because the reader fetches every feature of a group in
the box:

| Kind | Group | Size | Note |
|---|---|---|---|
| `settlement` (place = city, town, village, hamlet) | community | small | Points mostly; some areas |
| `power station` (power = plant) | utilities | small | |
| `cemetery` (landuse = cemetery, amenity = grave_yard) | landuse | small | |
| `path` (named or in a route relation; long-distance routes as lines) | transport | **large** | Named paths are a fraction of all footways, but route relations add long lines. Worth its own group (`paths`) so a check that doesn't need paths never reads them |
| `woodland` (landuse = forest, natural = wood) | landuse | **large** | Scotland's forests are big, detailed polygons. Same suggestion: its own group, or simplified |

Not measured yet: the workspace can't reach Geofabrik. A UK dry build (no publish) would give real numbers; that's a
call for Rob below. Tobler: please wait before adding these to `catalogue/osm-snapshot.json` until the groups are
agreed, because `check_spec.py` stops the build if the two files differ.

## 2. Local landscape designations

- **Scotland:** done 29 Nov. `23e9f9f5e575b7f3`, Local Landscape Areas (Spatial Hub, OGL v3), hosted by the atlas,
  26 of 32 councils (`completeness: partial`; the six missing councils are named in the record).
- **England:** no national layer. Council by council in the index (Tunbridge Wells, Sevenoaks, South Downs NPA...);
  Planning Data (MHCLG) has no local landscape dataset. "Not checked" outside councils that publish.
- **Wales:** no national layer for Special Landscape Areas (council by council: Caerphilly `7823af7cc3a8e1c8` and
  others). See 4 for Wales's national landscape layers.

## 3. Peat and carbon-rich soils

- **England:** open. `9c44057149e34495` Peaty soil extent (Natural England, England Peat Map, OGL v3), curated, already
  in the contract. Moorland Deep Peat (`7cdb15f24f578b7d`) is non-commercial.
- **Wales:** open, **not in the atlas yet**. *Peatlands of Wales* (NRW, 2022; peat over 40 cm in the top 80 cm, with
  depth), OGL, on DataMapWales with WFS. **To curate.** The older *Unified Peat Map of Wales* is non-commercial; skip it.
- **Scotland:** no open peat map as such. Carbon and Peatland 2016 (`c083949b58058a10`) is non-commercial. Open options,
  both weaker: the **National soil map of Scotland** (`11dd4084f2b19222`, James Hutton Institute, 1:250,000; peat and
  peaty soil units; JHI Open Data Licence, which allows commercial use) as a `coarse` source; and **Bare peat in
  Scotland from Sentinel 2** (`095dfe1eab553e0f`, Scottish Government, WFS; licence not stated, so unknown). A call
  for Rob below.

## 4. Landscape character

All three nations have an open national layer, all crawled and passing:

| Nation | Id | Publisher | Licence |
|---|---|---|---|
| Scotland | `8caac2b04b3e9fd5` | NatureScot, Landscape Character Assessment (types) | OGL |
| England | `4d962bfb9b077742` (FeatureServer); `78e2f9254920cc87` (WFS) | Natural England, National Character Areas | OGL |
| Wales | `ba39d6010ddcf505` | NRW, National Landscape Character Areas (LANDMAP's national layer) | OGL |

England's NCAs are 159 broad areas; county landscape character assessments are council by council. **To curate**
(all three), with name and type fields named.

## 5. Local nature sites

- **Local Nature Reserves:** Scotland `907c78bb7241f6ce` (NatureScot, OGL); England `7debacec105552c2` (Natural England,
  OGL); Wales `faf37a274b954a17` (NRW FeatureServer; the record says "Open Data under OSL", DataMapWales says OGL; to
  confirm). **To curate**, all three.
- **Local wildlife / nature conservation sites:** Scotland has a national gathering, *Local Nature Conservation Sites -
  Scotland* on the Spatial Hub (OGL per council record; the national one needs the same key as the Local Landscape
  Areas). England and Wales: none national. They're held by local record centres, often not open; council copies
  where published (Sheffield, St Helens...). "Not checked" elsewhere.

## 6. Conservation areas and green belt

- **Conservation areas, England:** Historic England `80e7b5e449003b93` (Historic England Open Data Hub terms; incomplete:
  councils that never sent theirs read "No data currently available for this district"). Planning Data's
  `conservation-area` dataset (MHCLG, OGL) gathers councils' own data plus HE's; it's an API and bulk download, not a
  service the atlas reads, so it would be a hosted download. **To curate** HE's, with `completeness: partial`.
- **Conservation areas, Wales:** `6a17ac6df27d1044` Conservation Area Boundaries in Wales (OGL). **To curate.**
- **Conservation areas, Scotland:** *Conservation Areas - Scotland*, Spatial Hub, Open Data; needs the key (call below).
- **Green belt, England:** Planning Data `green-belt` (MHCLG; 188 areas; OS OpenData attribution; bulk GeoJSON).
  Hosted download.
- **Green belt, Scotland:** *Green Belt - Scotland*, Spatial Hub, Open Data; needs the key.
- **Green belt, Wales:** none designated in force (Welsh plans use green wedges, council by council). Tobler can say
  "not applicable in Wales" rather than "not checked", if the check allows it.

## 7. Core paths and rights of way

- **Scotland, core paths:** *Core Paths - Scotland*, Spatial Hub, Open Data; needs the key. Council copies in the index
  meanwhile (Highland `23ae70174968b652`, Argyll and Bute `6516f280885a273e`...).
- **England and Wales, public rights of way:** **no national layer.** The definitive map is each highway authority's;
  many publish a working copy (York, Bristol, Wiltshire, Northumberland, Monmouthshire...), with mixed licences, and
  NRW's all-Wales copy dates from 2007 and says not to use it. OSM paths (1) stand in, and the check should say so.
- **National trails:** England `30934cc25d79e1b3` / `6998ad36ae976e24` (Natural England, OGL); Wales NRW National
  Trails on DataMapWales (OGL), not in the atlas yet. Scotland's Great Trails: nothing official found.

## 8. Probably not published

| Item | Answer |
|---|---|
| Aerodrome safeguarding | **No national layer.** A few published by councils or the Spatial Hub (Prestwick `0f09dafb986cb47b`, Edinburgh Airport on the Spatial Hub, restricted), licences mostly not stated |
| Military safeguarding | **No national layer.** Odd council copies (MOD zone in Carlisle `96a51239f1efe984`). The MOD doesn't publish its safeguarding maps as data |
| Military low flying | **No.** The UK Low Flying System is published as charts in the UK AIP, not as GIS |
| Private water supplies | Scotland: a Scottish Government WFS `438dbf5602216c4b` exists; licence not stated and it may carry addresses, so not usable until read. NI: DAERA register `f4deb78292d03ee5` (open). England and Wales: council registers, not published |
| CAR authorisations (Scotland) | Not found as an open layer. SEPA's public register is searchable, not a map service. Not checked further |
| Non-designated heritage | Scotland: yes, **Canmore / National Record of the Historic Environment** `5c4971f6be1abe66` (HES via the Scottish Government; licence to read). England: HERs are county by county, not open nationally. Wales: Coflein (RCAHMW), not checked |
| Allocated employment sites | Scotland: *Employment Land Supply* on the Spatial Hub (needs the key; open or restricted not checked). England and Wales: council by council in local plans (St Helens, Cannock Chase...) |

## Calls for Rob

1. **More Spatial Hub downloads with your key.** The key's use was agreed for Local Landscape Areas only. The same route
   would give Tobler Scotland-wide Conservation Areas, Green Belt, Core Paths and Local Nature Conservation Sites (all
   marked Open Data), which answer five of the gate's must facts.
2. **Planning Data downloads for England** (green belt, conservation areas): hosted downloads refreshed monthly, OGL, no
   key. A new source for the atlas.
3. **A UK OpenStreetMap dry build** this week to measure the new kinds, or wait for the 1 Feb build.
4. **Scotland's peat stand-in:** use the 1:250,000 soil map as a coarse source, or keep peat "not checked" in Scotland.
