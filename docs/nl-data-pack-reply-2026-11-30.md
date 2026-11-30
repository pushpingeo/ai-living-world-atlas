# Netherlands data pack: what the atlas found (30 Nov, evening)

Reply to Tobler's request of 30 Nov (afternoon) in `docs/atlas-requests.md`. Every endpoint below was asked from
GitHub's runners (probe rounds 67-69, 30 Nov 15:55-16:17 UTC) for a box near 51.75 N, 4.33 E: the site box
4.28-4.38 E, 51.72-51.78 N (about 7 x 7 km), or the Hoeksche Waard box 4.20-4.65 E, 51.70-51.85 N where the site box
was empty. Times are one request each, so read them as "fast" or "not", not as a benchmark.

The new records are in `vocab/seeds/nl-pack.yaml` (keyword `nl-pack`). **Their ids are fixed now** (computed with the
pipeline's own `record_id`), but they **go live with the merged curated run** (queue item 3, 1-2 Dec). Until then
`get_dataset` and `fetch_features` won't find them. Licences are quoted as the publisher states them. No change to
`docs/mcp-tools.md`.

## First: two things Tobler can fix today

1. **Use the RVO Natura 2000 record for the Netherlands, not the EEA's.** It has been curated since 26 Nov:
   `9727d665d1fefb83` (PDOK OGC API, Public Domain Mark, 209 features, `naam_n2k`, `nr`, `beschermin`). Near the site it
   answered in 0.76 s with Haringvliet (VR+HR, NL1000015). It ranks low in a concept search (18th near Nijkerk), which is
   why the screen didn't pick it; ranking is queue item 4.
2. **Groundwater and soil decisions are already there**: RIVM groundwater protection areas `3405c2be84260997`,
   abstraction areas `b668c500d2cd403f`, bore-free zones `5f87eb3c3010bb00`, WKPB soil decisions `231d99a8a7586e28`
   (all answered; none near the site). AHN heights at a point: the `netherlands-ahn-dtm-featureinfo` record.

## The EEA question

All ten requests to `bio.discomap.eea.europa.eu` timed out at 60 s: the small box, the large box (3.7-5.0 E,
51.4-52.1 N), the plain layer description and even the service list. `discomap.eea.europa.eu` answered 502. So it's
not box size: the host doesn't answer cloud machines. GitHub has seen every EEA discomap host down since 24 Nov, and
Tobler's Worker saw the same 62 s. Whether it is down for everyone I can't say: the EEA's own viewers may still work in
a browser, and the workspace can't reach the host to check.

**European default:** use EMODnet's copy of the EEA Natura 2000 polygons, now curated as `eu-emodnet-natura2000` with
the id it already had, **`2edf9cd303464f05`**. It answered in 0.6 s (site box: Haringvliet) and 0.7 s for the large box
(2.2 MB). CC BY 4.0, EU member states only, no UK; `release_da` says which EEA release it copies. In the Netherlands use
RVO's. CDDA has no fast equivalent found: a hosted copy of the EEA downloads (Natura 2000 and CDDA, CC BY 4.0) is the
fix, and it is a call for Rob (below).

## 1. Biodiversity

| What | Record (id) | Endpoint | Publisher | Licence as stated | Coverage | Data date | Name / code fields | Under 10 s |
|---|---|---|---|---|---|---|---|---|
| Natura 2000 NL | `nl-rvo-natura2000` `9727d665d1fefb83` (existing) | OGC API Features | RVO (PDOK) | Public Domain Mark 1.0 | NL, land and sea | 12 Nov 2026 | `naam_n2k` / `nr`, class `beschermin` | yes, 0.76 s |
| Natura 2000, Europe (fallback) | `eu-emodnet-natura2000` `2edf9cd303464f05` | WFS | EMODnet (Cogea), from EEA | CC BY 4.0, with EMODnet's attribution line | EU | EEA release in `release_da` | `sitename` / `sitecode`, class `sitetype` | yes, 0.6 s |
| Natuurnetwerk Nederland | `nl-zh-natuurnetwerk` `4c505f40f1311973` | WFS | Provincie Zuid-Holland | Publiek domein | **Zuid-Holland only** | current | class `Onderverdeling` | yes, 1.1 s (324 in the Hoeksche Waard) |
| Meadow bird areas | `nl-zh-meadow-bird-areas` `100577f938cfc1b0` | WFS | Provincie Zuid-Holland | Publiek domein | Zuid-Holland only | Herziening 2025 | class `Onderverdeling`, date `Herziening` | yes, 0.7 s (5) |
| Goose rest areas | `nl-zh-goose-rest-areas` `9772d2ee6febccbe` | WFS | Provincie Zuid-Holland | Publiek domein | Zuid-Holland only | current | none read (0 in the Hoeksche Waard) | yes, 0.6 s |
| Nitrogen deposition | `nl-aerius-total-deposition` `0943b3dd7ccc1f53` | WFS (stored in RD) | RIVM (AERIUS) | Publiek domein | hexagons near nitrogen-sensitive habitat only | year 2024 | code `receptor_id`, value `total_deposition` (mol N/ha/yr), `zoom_level` | yes, 0.6 s (93 hexagons) |

- **National NNN, meadow bird and goose areas:** BIJ12's Informatiekaart Natuur has all of them nationally (WFS, public
  domain), but it **did not answer GitHub's runners** (seven requests, all 60 s timeouts). It may work from Tobler's
  Worker; not tested. PDOK has the national NNN as a **download only** (INSPIRE GML, CC0). A hosted copy is a call for Rob.
- **Nitrogen:** AERIUS's hexagons cover nitrogen-sensitive habitat in and around Natura 2000, not the whole country; an
  empty answer elsewhere means "not calculated", not zero. The same service has `relevant_habitats` (fields not read
  yet). RIVM's 1 km national deposition grid (GDN) is published as zip downloads, not a working service (the old
  `data.rivm.nl/geo/gdn` address is gone).
- **National parks and other national protected areas:** not checked. Since the Wet natuurbescherming (2017) the
  national layer that matters is Natura 2000 plus the provinces' NNN.

## 2. Water

| What | Record (id) | Endpoint | Publisher | Licence | Coverage | Fields | Under 10 s |
|---|---|---|---|---|---|---|---|
| Flood depth, 1 in 10 a year | `nl-ror3-flood-depth-t10` `c9be2e5c9091c9cc` | WFS | Rijkswaterstaat (LIWO), on Lizard | CC0 1.0 | NL | class `legenda` ("tussen 1,5 en 2,0 m"), `ror` | yes, 0.4 s |
| ... 1 in 100 | `nl-ror3-flood-depth-t100` `edb54a87113dd2bb` | WFS | same | CC0 1.0 | NL | same | yes, 1.1 s |
| ... 1 in 1,000 | `nl-ror3-flood-depth-t1000` `23f830af03a8b07d` | WFS | same | CC0 1.0 | NL | same | yes, 1.0 s |
| ... 1 in 10,000 | `nl-ror3-flood-depth-t10000` `b11dc75c1d2aaa4c` | WFS | same | CC0 1.0 | NL | same | not timed |
| Primary defences with legal standard | `nl-primary-flood-defences-norms` `eaa82aacf611ec76` | WFS | same | CC0 1.0 | NL | code `TRAJECT_ID`; `NORM_SW`, `NORM_OG` (return period, years) | yes, 0.8 s (21-1, 21-2, 25-2) |
| Regional defences | `nl-regional-flood-defences` `4563cecca85eb8ee` | WFS | same | CC0 1.0 | NL | `beheerder`, `norm` | yes, 1.4 s |
| Water boards' defences | `nl-waterboards-flood-defences` `e5d917180e6b0ea9` | OGC API | Het Waterschapshuis (PDOK) | **conflicting: CC0 1.0 (API page) vs CC BY-SA 4.0 (dataset record)** | NL, water boards | `naam` / `code`, class `categoriewaterkering` | yes, 0.4 s |
| Water boards' protection zones | `nl-waterboards-protection-zones` `651b240144413f48` | OGC API | Het Waterschapshuis (PDOK) | **CC BY-SA 4.0** | NL, water boards | code `code`, class `zoneringtype` | yes, 0.5 s |
| Rijkswaterstaat's protection zones | `nl-rws-primary-defence-protection-zone` `3afdb03b529ce946` | WFS | Rijkswaterstaat | CC0 1.0 | RWS-managed defences only | class `zone` | yes, 0.8 s (Hellegatsdam) |
| Groundwater, abstraction, bore-free | existing RIVM records (above) | WFS | RIVM | Public Domain Mark | NL | `pompstat`, `label` | yes, 0.7 s (none near) |

- The flood maps are the Floods Directive's third cycle, the ones on risicokaart.nl and in LIWO. The depth layers are
  many small polygons: **10,271 in the site box for 1 in 100**. Query a small box, or around the site itself, not a
  45 km reach.
- They show depth **if** that scenario happens. Behind primary defences, areas appear in the rarer scenarios; that is a
  failure scenario, not a prediction. Parts of the site box show 1.5-2.0 m in the 1 in 100 and 1 in 1,000 maps.
- PDOK's INSPIRE flood risk and hazard collections are the 2018 assessment (0 risk zones near the site): use LIWO's.
- The waterschap layers are share-alike. Fine to use commercially; a redistributed database built from them has to
  carry the same licence.

## 3. Heritage

| What | Record (id) | Endpoint | Licence | Coverage | Fields | Under 10 s |
|---|---|---|---|---|---|---|
| Rijksmonumenten (points) | `nl-rce-rijksmonumenten` `c01b690926120ca5` | WFS (RCE) | CC BY 4.0 | NL | code `rijksmonument_nummer`, class `hoofdcategorie`, `rijksmonumenturl`; no name field | yes, 0.8 s (farms near the site) |
| Protected townscapes | `nl-rce-protected-townscapes` `38e3c6f56443a76f` | WFS (RCE) | CC BY 4.0 | NL, state-protected | `NAAM` / `BRON_ID`, `JURSTATUS`, `AANGEWEZEN` | yes, 0.7 s |
| World Heritage **and buffer zones** | `nl-rce-world-heritage` `8c37bb367155f3c3` | WFS (RCE) | CC BY 4.0 | NL | `NAAM` / `REF_NR`, class `WAARDE` (property, bufferzone) | yes, 0.5 s (Kinderdijk, Van Nelle) |
| High archaeological value | `nl-zh-archaeology-high-value` `7f87520e311460a7` | WFS | Publiek domein | Zuid-Holland only | class `Onderverdeling` | yes, 0.6 s (111 in the Hoeksche Waard) |

- Publisher: Rijksdienst voor het Cultureel Erfgoed. PDOK's INSPIRE copy of the monuments (OGC API, 0.3 s) has no
  category or name, so the RCE's own WFS is the record.
- **Archaeology nationally: not published as data.** The AMK has not been maintained since 2014 and has no service;
  the IKAW is a WMS picture only. Provinces and municipalities hold the current maps.

## 4. Landscape

- **National landscapes and rijksbufferzones are no longer national policy**: the provinces took them over. PDOK has a
  national compilation, "Provinciaal Landschapsbeleid (voorheen Nationale Landschappen)", as a **download only**
  (INSPIRE GML, 4.2 MB, CC BY 4.0). A hosted copy is a call for Rob.
- **World Heritage buffer zones:** in `nl-rce-world-heritage` (`WAARDE` = bufferzone).
- **Provincial designations:** per province. Zuid-Holland: `nl-zh-quiet-areas` `b2675ae9e3899f3a` (stiltegebieden,
  0.8 s) and the meadow bird areas above. The province has more (Bijzonder Provinciaal Landschap Midden-Delfland,
  landschapsparken, the Limes and Waterlinies WHS zones); not added.

## 5. Ground

| What | Record (id) | Endpoint | Licence | Coverage | Fields | Under 10 s |
|---|---|---|---|---|---|---|
| Soil map 1:50,000 (BRO, 2025) | `nl-zh-soil-map` `26aeef445477115c` | WFS | Publiek domein | **Zuid-Holland only** | `Bodemclassificatie_naam` / `_code`, class `Legenda_versimpeld` | yes, 0.6 s (72 near the site) |
| Peat meadow areas | `nl-zh-peat-meadows` `1ca59aff62d63b99` | WFS | Publiek domein | Zuid-Holland only | class `Onderverdeling` | yes, 0.8 s |
| Soil contamination | existing WKPB `231d99a8a7586e28` | OGC API | CC BY 4.0 | NL, partial | (see contract) | yes, 0.3 s (none near) |
| Elevation | existing AHN point sample | WMS feature-info | CC0 | NL | value | (checked 20 Nov) |

- **The national BRO soil map is a download only** (PDOK atom, CC0; no WFS or OGC API). Esri Nederland serves it fast
  on ArcGIS Online, but under Esri Nederland's terms of use, so I left it out. A hosted copy of the BRO file is a call
  for Rob. Peat: the soil map's peat classes (`Veengronden`) are the national answer once it is hosted.
- Bodemloket (wider soil investigations) still has no open service.

## 6. Safety and assets

| What | Record (id) | Endpoint | Licence | Coverage | Fields | Under 10 s |
|---|---|---|---|---|---|---|
| Homes (BAG addressable units) | `nl-bag-addressable-objects` `ff22b0891119a0ce` | OGC API | Public Domain Mark 1.0 | NL | code `identificatie`, class `gebruiksdoel` (woonfunctie = home) | yes, 0.9 s (page of 100) |
| Overhead high-voltage lines | `nl-rivm-overhead-power-lines` `b52247b4ddfd1745` | WFS | Publiek domein | NL, overhead only | `naam_fe` / `fe_code`, `spanning__`, `rekenafs_1` | yes, 0.5 s (Maasvlakte-Abbenbroek 380 kV) |
| Gas transmission pipelines | `nl-zh-gasunie-pipelines` `bea8e6b649189434` | WFS | Publiek domein | **Zuid-Holland, Gasunie only** | code `Leiding`, `StatusOper` | yes, 0.6 s (1,435 pieces in the Hoeksche Waard) |

- BAG pages at 100 by default (PDOK allows up to 1,000). For counting homes in a large reach, the OSM copy's buildings
  are lighter; use BAG near the site.
- **Not published as open data:** the national register of hazardous pipelines and external-safety contours (REV:
  shown on the Atlas Leefomgeving, but its API needs an OAuth account); radar disturbance areas (maps in the
  Omgevingsregeling and RVO's viewer, already noted 26 Nov); aerodrome safeguarding as a national layer. Keep the
  computed buffers, labelled as such. Zuid-Holland also publishes TenneT lines and a "risicogebieden externe
  veiligheid" layer (none near the site).

## 7. Land use

| What | Record (id) | Endpoint | Licence | Coverage | Fields | Under 10 s |
|---|---|---|---|---|---|---|
| Agricultural parcels with crop | `nl-brp-crop-parcels` `cb6b5456f94fa3bb` | OGC API | Public Domain Mark 1.0 | NL, declared parcels | `gewas` / `gewascode`, class `category`, `jaar` (2025) | yes, 0.6 s |

- **Allocated land use: not published nationally as features.** Omgevingsplannen are in the DSO; PDOK's "Geometrieën
  Omgevingswet" is vector tiles only. CBS's Bestand Bodemgebruik is 2017, too old to rely on.

## Licences that limit commercial use

None of the 25 new records is non-commercial. Two need care: the water boards' IMWA layers are **CC BY-SA 4.0**
(share-alike; the keringen layer's API page says CC0, its dataset record CC BY-SA, so the stricter reading is used),
and EMODnet's Natura 2000 needs its attribution line. Left out on terms: Esri Nederland's Bodemkaart.

## What wasn't tested

- The Worker asks WFS with version 1.1.0 and CRS84; these probes used WFS 2.0 and EPSG:4326 (same servers, GeoServer
  throughout). `mcp-check` after the curated run tests the Worker's own requests.
- The 1 in 10,000 depth layer was not timed (its siblings were). Fields for the goose areas and AERIUS's habitats
  weren't read (no features in the box, or too large to read).
- BIJ12 and the EEA were tested from GitHub only.

## Calls for Rob (in HANDOVER)

1. Host the national downloads that have no live service: NNN (PDOK, CC0), BRO soil map (CC0), Provinciaal
   Landschapsbeleid (CC BY 4.0). Small files; same route as the Spatial Hub layers.
2. Host the EEA's Natura 2000 and CDDA downloads (CC BY 4.0) as the European default, since the EEA's services don't
   answer cloud machines.
