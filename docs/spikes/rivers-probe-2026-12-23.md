# River layers per market: what the probes found (23 Dec 2026)

For Tobler's ask of 22 Dec (its `docs/atlas-requests.md`, item 1). Every candidate read live from the chat's workspace,
16:20 to 16:45 UTC, over a 10 km box at 17 places. Rob chose from this the same evening: 3DHP, Geofabric, Vicmap, TOP10NL
(both) and OS's own file hosted; see `docs/rivers-reply-2026-12-23.md`.

| Layer | Names | Perennial or not | 10 km box: lines, distinct names | Page limit | Time for the box | Stored CRS | Licence as stated |
|---|---|---|---|---|---|---|---|
| US 3DHP Flowline (`usgs_3dhp_all/MapServer/50`) | `gnisidlabel` | **no field** | Catoctin MD 315, 11; Gila Bend AZ 1,520, 7; Moab 87, 4; Fairbanks 116, 9; St Louis 43, 4 | 2,500 | 0.5 to 1.4 s (one of 3.4) | 3857 | "None. All data are open and non-proprietary"; credit appreciated |
| US NHD large scale (`2346515a73c436f0`) | `gnis_name` | `fcode`: 46006 perennial, 46003 intermittent, 46007 ephemeral | Gila Bend 1,520, 7 (1,320 ephemeral) | 2,000 | **4 s once, then 66 to 90 s, 502s and timeouts** | 3857 | none on the service; the download says no constraints |
| US NHD small scale (`51985572b3a6cd5c`) | `GNIS_NAME` | `FCODE` | Catoctin 57, 11; Gila Bend timed out | 2,000 | 3 to 16 s | 3857 | as above |
| US NHDPlus v2.1, EPA (`watersgeo.epa.gov`, layer 2) | `gnis_name` | `fcode` | Catoctin 57, 11; Gila Bend 44, 5; Moab 20, 3; St Louis 14, 2; **Fairbanks 0** | 2,000 | 0.2 to 0.4 s | 3857 | none stated (federal) |
| AU Geofabric Mapped Stream, All (`5655af5615c9c975`) | `Name` (capitals) | `Perennial` | Moorabool 1,191, 7; Avon 342, 13; Toowoomba 161, 5; Alice Springs 43, 2; Echuca 66, 2 | 2,000 | 1.0 to 1.9 s | 4283 (GDA94) | CC BY 4.0 |
| AU Geofabric Major, Named (`1c895a807e8058b2`) | `Name` | `Perennial` | Toowoomba **0**; Moorabool 43, 2 | 2,000 | 0.3 to 1.4 s | 4283 | CC BY 4.0 |
| AU Geofabric Network Stream (`8406a292a0b53e49`) | `Name` | `Perennial` | Moorabool 33, 7; Avon 46, 10 | 2,000 | 1.0 to 1.5 s | 3857 | CC BY 4.0 |
| VIC Vicmap Hydro watercourse, WFS (`opendata.maps.vic.gov.au`, `hy_watercourse`) | `name` (capitals) | **no field** (`origin`, `construction`: natural or made) | Moorabool 1,354, 7; Avon 621, 42; Echuca 974, 5 (read from its ArcGIS copy) | 5,000 | 2.2 to 2.5 s (ArcGIS copy 0.7 to 4) | **7844 (GDA2020)**; its ArcGIS copy is 3857 | CC BY 4.0 |
| UK OS Open Rivers, Esri UK's copy (`6c50b7f1cf667d7c`) | `name1`, `name2` | no field (`form`: river, tidal, lake, canal) | Moffat 144, 42; Reading 98, 15; Linlithgow 98, 24; **N Ireland 0** | 2,000 | 0.2 to 0.6 s | 27700 | OGL **plus Esri UK's terms**, below |
| NL TOP10NL `waterdeel_lijn` (PDOK OGC API) | `naamnl` | `typewater`: watercourse, or "greppel, droge sloot" (dry ditch) | Geul 1,264, 9; Hierden 3,335, 7; Nijmegen 3,768, 4 | 1,000 | 2 to 7 s (2 to 4 pages) | 28992 | CC BY 4.0 |
| NL TOP10NL `waterdeel_vlak` (areas) | `naamnl` | `typewater` | Nijmegen 838, 18 (the Waal is only here) | 1,000 | 0.7 to 2 s | 28992 | CC BY 4.0 |
| NL BRT hydrography, INSPIRE WFS (`17db5d99de785026`) | `geographicalName` | `persistence` | the same lines and names as `waterdeel_lijn` | 1,000 | 1.5 to 3.9 s | 4258 | CC0 |

All answer a box query.

- **3DHP drops the one thing NHD has.** At all five places its lines are NHD's (`workunitid` "NHD"; 1,520 = 1,520 at Gila Bend), without
  the flow code: 1,320 ephemeral washes read as plain "Channel Line". NHD is retired and its state downloads date from Dec 2023, so a copy wouldn't go stale.
- **NHD's server can't be relied on.** Of eight spaced requests one came back (50 s, from NHDPlus HR beside it) while 3DHP answered in
  0.5 s. Our sweep reads it as healthy, 5 of 5, because it asks for little.
- **Downloads:** NHD by state, GeoPackage, 56 files, 50 GB zipped (TX 2.5, CA 1.9, WA 2.0, CO 1.1, NY 0.95, ME 0.4). OS Open Rivers, GeoPackage, 52 MB, 2026-10.
- **Esri UK's terms rule its copy out.** Its Open Data Terms (v14082025) allow use only with ArcGIS software, and not passing the data to third
  parties. OS's own download is plain OGL. Our record says `open_licence: true`; that needs a look, with Esri UK's other layers.
- **"AHGF Hydro Line" (`86f5c971523a4f15`) isn't rivers:** cliffs, dam walls, levees, rapids, tunnels.
- **How far apart the layers sit** (same name, a point every 50 m; a comparison, not an accuracy): Geofabric against Vicmap 3 m median, 16 m at 90% (Moorabool), 5 and 79
  m (Avon). EPA against 3DHP 11 and 26 m (Catoctin). At Gila Bend the two put the name Quilotosa Wash on channels kilometres apart.
- **INSPIRE's `persistence: perennial` is TOP10NL's "watercourse" renamed** (counts match exactly), not an observation of flow. TOP10NL says only what was mapped.
- **Northern Ireland:** no named river lines found. DAERA's river network has no names.
- Left out: Esri's NHDPlus HR (Esri Master License).

## Servers filed under the wrong country (put right the same evening, on Rob's yes)

Method: address ending against the country, and servers where half or more of the datasets lie outside it. `wwfke-giscoe.wwfkenya.org` is done.

| Server | Now | Should be | Datasets |
|---|---|---|---|
| mcgisportal.co.middlesex.nj.us (Middlesex County, New Jersey) | CA | US | 32 |
| services3.arcgis.com/SdyShniSh24zEgVJ ("Kent Wildlife Trust"; all in Narok, Kenya) | GB | KE | 13 |
| services5.arcgis.com/OPWUcdDffev2U01p ("Brentwood Borough Council"; points at 40.4 N 80.0 W, Pennsylvania) | GB | US | 7 |
| mapsrefdev.brgm.fr (BRGM; Europe-wide mineral layers) | CZ | FR | 5 |
| services1.arcgis.com/mSGV2hCLXHNsfQqK ("MAP Norfolk"; Norfolk County, Ontario) | GB | CA | 2 |
| services.arcgis.com/LGtNQDlIZBdntoA9 (New Mexico Community Data Collaborative) | CA | US | 2 |
| services3.arcgis.com/tuNLpt6Wfhd22qmO (American University of Beirut) | US | LB | 1 |
| services.arcgis.com/XSeYKQzfXnEgju9o (Esri UK Education; Kibera, Nairobi) | RW | KE | 1 |
| services7.arcgis.com/jbdCPRrwkIrZb0KZ, services9.arcgis.com/IkktFdUAcY3WrH25 (one South African layer each) | RW | ZA | 2 |

A different fault, right country but data about elsewhere, so search hides it: WorldPop (GB, 154, Africa), CSE Senegal (SN, 125, West
Africa), Western Michigan University (US, 110, Middle East). These need marking as wider, not a new country.
