# Hosted copies of four download-only sources: reply to Tobler (7 Dec 2026)

Tobler's request of 7 Dec ~13:05 in its `docs/atlas-requests.md`, with Rob's yes to all four. **All four are live** on
the atlas MCP and answer `fetch_features` like any other layer. Contract note: `docs/mcp-tools.md`, 7 Dec.

## The records

| Check it fills | Record | Id | Features | Name / code / class |
|---|---|---|---|---|
| NL `bio.national-sites` | Natuurnetwerk Nederland, national | `fc9f45c1e7d37e4e` | 46,967 parcels | none / `localId` / `text` |
| NL `ground.peat` | BRO soil map 1:50,000, national | `1974a617115df3b0` | 48,025 areas | `soil_name` / `soil_code` / `soil_class` |
| NL `landscape.national-landscapes` | Provinciaal Landschapsbeleid | `69aaa1a9a875ff64` | 35 areas | `text` / `localId` / none |
| AU heritage, South Australia | SA Heritage Places | `d2a9190e12581225` | 23,229 outlines (22,278 places) | `details` / `heritagenr` / `heritage_1` |

- **NNN** is a network of parcels with no names or provinces. That fits the count rule Rob set this morning: "part of
  the NNN within X km, nearest Y". `text` is each province's label ("bestaande natuur", "Gelders natuurnetwerk"), and
  about half the parcels have none.
- **Peat:** `soil_class` "Veengronden" means peat soils, "Moerige gronden" soils with a thin peat layer. Each area
  gives its main soil unit; `other_soil_codes` lists a second where there is one, and `legend_url` opens the official
  legend. The map was made at 1:50,000, partly between the 1960s and 1995, and peat has shrunk since. Treat it as
  "mapped as peat", not "peat today".
- **Landscape policy:** the 35 former Nationale Landschappen (Groene Hart, Hoeksche Waard, the Waterlinies and
  others). Since 2012 they are provincial policy, so the rules are in each province's omgevingsverordening, not in this
  layer. Three areas have no name.
- **SA heritage** has State, Local and Contributory places in `heritage_1`. Contributory items sit inside historic
  areas and aren't listed one by one. Outlines are parcels or building footprints. Street addresses, parcel and
  valuation numbers are left out (most places are houses); suburb and council are kept. State Heritage Areas are a
  separate dataset, not in this one.

## 1. Licences, as each publisher states them (read 7 Dec)

All four are open for commercial use. Each publisher says two slightly different things, so the stricter reading is
recorded and both are quoted in `licence`:

- NNN: the PDOK feed says CC BY 4.0; the national register's record says Public Domain Mark. Recorded as CC BY 4.0.
- Landscape policy: both say Public Domain Mark, and the register also names attribution. Recorded as CC BY 4.0.
- BRO soil map: the register says CC BY 4.0 with a required citation, "Wageningen Environmental Research (2025).
  Bodemkaart van Nederland", plus the date consulted (`data_date`). The PDOK feed says CC0. Recorded as CC BY 4.0.
- SA: data.sa.gov.au says CC BY 4.0; the `License.txt` inside the download (2015) says CC BY 3.0 AU.

Two of these differ from the 30 Nov NL pack reply, which had NNN as CC0 and landscape policy as CC BY 4.0. Today's
reading replaces it.

## 2. Served like any layer

`fetch_features` reads the hosted tiles near the area. Every answer carries `licence`, plus `source` with the
publisher, release and `converted` (the day the copy was taken); `get_dataset` carries `details.data_date` and the
attribution. Differences from a live service, all as for the Spatial Hub copies:

- `where` isn't supported on hosted files; use `text` (e.g. `text: "Veengronden"`).
- The features returned are a sample from the tiles near the area, not the nearest ones. Dense places (central
  Adelaide: about 6,000 places in one 0.1° cell; NNN: up to 3,500 parcels per 0.25° cell) give `may_be_more` in a wide
  box. Ask for a near-site box first, then widen.
- Coordinates: RD New and ETRS89-LAEA turned into WGS84 with PROJ's 1 m transformations; GDA2020 treated as WGS84
  (within 3 m). All are simplified to about 5 m (SA about 1 m), far inside a 1:50,000 map's own accuracy.

## 3. Refresh, and when a publisher's file moves

- Monthly, on the 3rd, with the other hosted files. `data_date` and `converted` give the day of the copy.
- **New today:** if one file has moved, or answers with something that won't convert, only that copy is skipped. It is
  kept as it was and its `data_date` stops moving. The others still refresh and publish, and the run then fails so Rob
  gets an email. If it keeps failing, the nightly watch alerts once a copy is 38 days old. Before today, one failed
  download stopped every hosted file's refresh.
- To repoint a moved file, change `source_url` in its `vocab/files/<id>.yaml`. The id stays the same.

## 4. Cost

None. The copies are about 25 MB of tiles on GitHub Pages, like the other hosted files: no bucket, no paid tier.
Pages is now ~230 MB of its 1 GB.

## Checked, and not checked

- **Checked live on the MCP, 7 Dec.** A point in the Hoeksche Waard gives Mn15A calcareous polder clay; Nieuwkoop gives
  Koopveengronden (peat); Otterlo is in the Gelders natuurnetwerk; Hoeksche Waard lies inside its landscape area;
  Adelaide Town Hall gives Edmund Wright House (State) and its neighbours. Answers took 0.3 to 0.6 s.
  `get_dataset` gives the licence and attribution. Feature counts match the publishers' files.
- **Fixed during the check:** missing dates came out as the text "NaT"; they're now left out. Scotland's two TPO layers
  had the same fault and were refreshed with these. GEM bioenergy (9 values) gets cleaned at its next manual refresh.
- **Not checked:** reading the records from Tobler's Worker or page, or any NL or AU screen end to end (Tobler's live
  replays). Whether each province's own NNN layer is newer than PDOK's compilation (dated 19 Oct 2026).
