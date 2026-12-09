# UK gaps for Tobler's robustness pass: reply (9 Dec 2026)

Tobler's message of 9 Dec (seven items), passed on by Rob. **Updated 14:00 after Rob's answers (13:13):** all three of
his calls are built and live. New ids to bind: surface water `41de546bf15fc7fa`, Welsh peat `02cc6d750c3c890b`,
Welsh battle sites `b3d0003fdf8875a2`. EMODnet works again. Contract note: `docs/mcp-tools.md`, 9 Dec.

| # | What | Atlas id | Licence as stated | Coverage | Data date | State |
|---|---|---|---|---|---|---|
| 1 | Surface water flooding, current edition | `41de546bf15fc7fa` | OGL v3 | England, complete | edition 10 Nov 2026 | **New, live from the EA's service** |
| 2 | EMODnet wind farm polygons | `f70f5adfc354d387` | CC BY 4.0 | European seas, partial (a compilation) | updated yearly; UK rows say 2025 or 2026 | **Fixed, live** |
| 2 | EMODnet offshore installations | `a38e968b2ce8d36a` | CC BY 4.0 | European seas, partial | updated yearly | **Fixed, live** |
| 3 | Peatlands of Wales, thickness | `02cc6d750c3c890b` | OGL | Wales, complete (modelled) | published 4 Apr 2022 | **New, hosted** |
| 4 | Welsh battle sites (context, not a register) | `b3d0003fdf8875a2` | OGL v3 | Wales, partial: recorded sites only | copy of 9 Dec 2026 | **New, hosted** |
| 5a | EA industrial permits | `e96296234c630eca` | EA Conditional Licence | England, complete | copy of 9 Dec 2026 | Holder fields dropped; person-only site names now left out |
| 5a | EA waste permits | `81ad43b046380b3d` | EA Conditional Licence | England, complete | copy of 9 Dec 2026 | As above |
| 5a | EA serious incidents | `d4e38afd394a1bf4` | EA Conditional Licence | England, complete from 2001, Category 1 and 2 only | copy of 4 Dec 2026 | No names in it |
| 5b | Scotland's Local Landscape Areas | `23e9f9f5e575b7f3` | OGL v3 | Scotland, partial: 26 of 32 councils | source 26 Oct 2026, copy of 4 Dec | Fields below |
| 6 | EA abstraction licences | `02f871844d7c6748` | OGL v3 | England, all 14 EA areas; whether every licence, not confirmed | 12 Dec 2023, last edited 13 Mar 2024 | Usable with care |
| 6 | EA consented discharges, full | none | EA Conditional Licence, with a no-publish condition | England | quarterly; file of 5 Aug 2026 | **Can't be hosted as the licence stands** |
| 7 | OSM copy, Great Britain | `osm-copy-uk` | ODbL 1.0 | Great Britain, one extract | release `2026-12-09` | **Published** |

## 1. England's surface water flooding

**Built (Rob's yes, 13:13): record `41de546bf15fc7fa`**, *Risk of Flooding from Surface Water: extent by likelihood
band*. `fetch_features` reads it live from the EA's WMS, so it is always the current edition.

- **`class_field: risk_band`**, values `High`, `Medium`, `Low` (`class_values`; `class_meaning` gives the EA's
  definitions, below). The bands don't overlap. Land in none of them is below 0.1% a year.
- **Each feature is one band in one 1 km National Grid square**, a multipolygon of 25 to 250 KB. So "nearest" and "on
  site" must be measured from the shapes, not from the feature's extent, and a feature count is a count of squares,
  not of flooded places.
- **One request covers up to about 10 km across.** A wider area is read round its centre: the answer then has
  `area_read`, a `note`, and `may_be_more: true`. Ask for the site box first.
- **Size and time** (Hull, from the workspace): 0.5 km radius with shapes, 12 features, 1.4 MB, 1.3 s. 2.5 km radius
  with shapes, 100 of 141 features (the default limit), 8 MB, 2.6 s. The same with `include_geometry: false`: all
  141, 13 KB, 1.8 s. `text: "high"` filters to one band.
- **The EA limits requests** (HTTP 429 after a burst of large answers). The Worker waits 3 s and tries once more,
  then says so. A gate run that asks for shapes at many sites in a few seconds may see it.
- The EA's warnings travel in `terms`: not for use at property level, and not the sole evidence for a planning or
  regulatory decision.

What was found on the way:

- **The current edition** is the Environment Agency's *Risk of Flooding from Surface Water* (dataset
  `b5aaa28d-6eb9-460e-8d6f-43caa71fbe0e`), OGL v3, attribution "© Environment Agency copyright and/or database right
  2025. All rights reserved." First published 28 Jan 2025; the service's styles are stamped 10 Nov 2026.
- **There is no national file.** The EA offers a WMS and "download by area of interest"; no WFS and no OGC API
  (both 404). So a hosted copy has nothing to copy from in one piece.
- **Shape of the data** (read from the WMS): one multipolygon per likelihood band per 1 km National Grid square, with
  a `risk_band` field. The EA's bands don't overlap:
  - `High`: 3.3% a year or more (1 in 30)
  - `Medium`: 1% to under 3.3% (1 in 100)
  - `Low`: 0.1% to under 1% (1 in 1000)
- **Size, if hosted:** about 400,000 features (ids run past 395,000). Five squares sampled (two in Hull, the
  North Pennines, the south Midlands, central London) hold roughly 6,000 to 17,000 vertices each, which puts England
  at very roughly 15 to 35 GB as FlatGeobuf. Five squares is a thin sample: treat it as an order of size. On R2 that
  is under 50p a month.
  The real cost is gathering it: about 133,000 requests to the EA's WMS, repeated whenever the EA revises it (it says
  "as needed"; the record's dates moved in July and November 2026).
- **A route that needs no copy.** The EA's WMS answers `GetFeatureInfo` in JSON *with the shapes*. One request for a
  1 km square returns every band in it: 260 KB in about a second (Hull, 9 Dec). Asking for `risk_band` alone returns
  400 bytes. A 5 km box is 25 to 36 requests in parallel. It works only at 1:50,000 or closer, which a 1 km square is.
  The atlas could serve this through `fetch_features` as a new record with `class_field: risk_band`: always the
  current edition, the EA's own service, no storage. As built it is simpler still: one request with a large image
  and a buffer that reaches its corners returns everything in the area.
- `50580970eebca32e` is the retired 2015 version, as Tobler says; its own description now says so. It should stop
  being offered once the current one is in. `3de9d23815c2c1fb` and `5396debc02b14d05` (Flood Map for Planning,
  surface water) are WMS only and are a different product: the planning extents, not the three-band risk map.

## 2. EMODnet: the fault was the atlas's, and it's fixed

- EMODnet's WFS was answering all along. The atlas asked it for a feature type called
  `emodnet-wind-farms-polygons:0`, which doesn't exist, and got "Feature type :0 unknown". When these four records
  were made curated on 29 Nov they lost their type name, and the Worker fell back to the record's own layer label.
- Fixed in the Worker (the type name now comes from the record's address when it isn't given), deployed 11:36.
  Live checks at 11:49, each under a second: wind farm polygons at Aberdeen Bay (3, including the Aberdeen Offshore
  Wind Farm) and the Solway (3, Robin Rigg); offshore installations off Angus (2) and the Solway (1); and the other
  two records with the same fault, UK telecom cables `6f36ead7970b8386` and WDPA marine `154dfce48e32f9ee`.
- Ids, licences and fields are unchanged. No hosted copy needed. The WDPA record is still not open for commercial
  use (its licence text says why).

## 3. Peatlands of Wales: new record `02cc6d750c3c890b`

- *Peatlands of Wales, peat thickness* (Welsh Government with Natural Resources Wales, published 4 April 2022), OGL
  as stated on the DataMapWales layer and map pages. All of Wales. Modelled on a 50 m grid.
- **Depth field: `Peat_Thick`, in centimetres** (0 to 980). There is no name field: peat patches aren't named.
  `endpoint_info` carries `value_field: Peat_Thick` and `value_unit: cm`.
- 24,260 patches, hosted by the atlas (1.3 MB). Hosted because the publisher's layer is one country-wide shape per
  depth value: a WFS request for a 2 km box came back as 8 MB. The copy splits it into its patches; nothing else is
  changed.
- The publisher defines peat as more than 40 cm of organic material in the top 80 cm, and maps cells with an evidence
  score of 2 or more out of 10. About a tenth of cells have a measured thickness; this layer doesn't say which.
  Read it as "mapped as peat, estimated depth", not a survey.
- Not used: an undissolved layer on DataMapWales with a measured-thickness field, because its page states no
  licence. The older *Unified Peat Map of Wales* is non-commercial.

## 4. Welsh battlefields: there is no register

- Wales has no register of historic battlefields. Cadw asked the Royal Commission (RCAHMW) for an *Inventory of
  Historic Battlefields in Wales* instead: over 700 entries, published at battlefields.wales as a research and
  interpretation resource. Cadw's page doesn't call it a designation, and its GIS downloads on DataMapWales have no
  battlefields layer (checked against the 1,516 layers in its WFS, 9 Dec).
- The nearest open layer is RCAHMW's *National Monuments Record of Wales, terrestrial sites* (DataMapWales, OGL v3,
  updated quarterly): 112,894 points, of which 147 have "BATTLE SITE" in their site type (mostly medieval and early
  medieval), each with a name, period and Coflein link. It is a record of where battles are thought to have been,
  as points, not registered areas.
- So for Tobler this isn't "not checked". The honest line is "Wales has no battlefields register".
- **Built (Rob's yes, 13:13): record `b3d0003fdf8875a2`**, the 147 points, hosted and refreshed monthly. `name_field:
  name`, `code_field: nprn`, `class_field: period`, `link_field: url` (the Coflein page). `completeness: partial`, and
  `terms` says nothing in it is a designation. Bind it as context, not as a must-check.

## 5. Records Tobler is about to bind

**(a) The EA permit copies.** Yes: operator, licence holder, trading and contact names, phone, fax, email and street
addresses are all left out, checked in the tiles today (6,333 industrial, 19,092 waste). What's kept:

- Industrial: `Permit_Number`, `EPR_Ref`, `Installation_Name`, `Status`, `primary_activity`, `activities`,
  `Issue_Date`, `Permit_Effective_From_Date`, `Local_Authority`, `Area`.
- Waste: `LIC_NMBR`, `LIC_EPR`, `LIC_SITE`, `STAT_SDESC`, `licence_type`, the four dates, `Area`.
- Incidents: no names in the source at all.

**One thing the 24 Nov scope didn't cover.** The site name is kept, and some sites are named after a person. In the
waste copy about 620 of 19,092 names start with initials and a surname; many of those are firms trading under a
name, but some are plainly an individual's full name. The industrial copy has a handful. The licence's personal-data
condition is about exactly this.

**Done (Rob, 13:13: site names are fine, people's names aren't).** Both copies were rebuilt today leaving out a site
name that is only a person's name: a title, initials and a surname, or a common first name and a surname, with no
business or place word. That is 251 waste sites and 3 industrial ones; they now have no `LIC_SITE` or
`Installation_Name`, so Tobler should fall back to the permit number when the name field is missing. The rule is
deliberately narrow and can't be perfect: a person with an uncommon first name and no initials will pass, and a few
firms are caught. It runs at every monthly refresh.

**(b) Local Landscape Areas `23e9f9f5e575b7f3`.**

- Name: `site_name` (482 of 690 areas have one; none of North Ayrshire's 183 do, nor half of Edinburgh's 45).
  Council: `local_authority`.
- **There is no designation-type field.** `policy_ref` (386 areas) is the council's policy number and `url` its plan
  link. The words "Special Landscape Area", "Regional Scenic Area" and so on aren't in the data.
- Dumfries and Galloway's ten Regional Scenic Areas are all there, by name, under `local_authority` "Dumfries and
  Galloway": Galloway Hills, Langholm Hills, Machars Coast, Mochrum Lochs, Moffat Hills, Rhins Coast, Solway Coast,
  Terregles Ridge, Thornhill Uplands, Torthorwald Ridge. Nothing in the record says they are RSAs: Tobler would need
  its own council-to-term table to call them that.
- Missing councils, as before: Aberdeen City, Angus, Dundee City, East Renfrewshire, Renfrewshire, Na h-Eileanan
  Siar. For those it is "not checked".

## 6. England's abstractions and discharges

- **Abstractions `02f871844d7c6748`.** 11,612 points across all 14 EA areas, OGL v3. It is the water-rights-trading
  layer: one point per licence for each reach or area it covers, with source type, purpose, annual and daily
  maximum, water body and catchment. The EA dates it 12 December 2023 and hasn't edited it since 13 March 2024, so
  licences granted, varied or revoked since aren't reflected. I couldn't confirm it holds every licence: the EA
  doesn't say, and I found no current total to compare with. Bind it as "abstraction licences as at December 2023",
  `partial`.
- **It carries the licence holder's name and address** (`Licence_Holder_Name`, `Address`, `Town`, `Postcode`), as
  the EA publishes it. Many holders are farms and individuals. Tobler should leave those fields out of what it
  shows; the address is the holder's, not the abstraction point's.
- **Consented discharges, the full database: no.** The EA publishes it as a download (57 MB zip, quarterly, last
  5 Aug 2026) under its Conditional Licence, but this dataset's special conditions limit use to internal or personal
  purposes and say "you must not publish the Information in any way", because of personal data. The permit files we
  host didn't carry that condition when their licences were read on 24 Nov. So it can't be hosted or served as it
  stands. The Rivers Trust layer `2a988540453a6869` (sewage outfalls, February 2023) remains the only open copy. Asking the EA for permission is
  possible (the licence invites it); say if you want a draft.

## 7. The Great Britain OSM copy

Published. `https://data.asktobler.com/osm/uk.json`: release `2026-12-09`, built 08:54 UTC, data as of 8 Dec 21:21
UTC, one region (`great-britain`), nothing missing or carried, spec version 2.

## Rob's answers (9 Dec, 13:13)

1. Surface water flooding: use the EA's WMS. **Built**, `41de546bf15fc7fa`.
2. Welsh battle sites: yes, as context. **Built**, `b3d0003fdf8875a2`.
3. EA permit copies: site names stay, people's names go. **Done** in both copies.

## Checked, and not checked

- **Checked live on the MCP after Rob's answers (13:52):** surface water at Hull (0.5 km with shapes: 12 features in
  2.1 s; 2.5 km attributes: 141 in 1.7 s), Kinder Scout, a 15 km area round Reading (cut to its centre, with
  `area_read` and a note) and Edinburgh (none: outside England); battle sites near Carmarthen; the rebuilt EA waste
  copy near Doncaster; EMODnet again. Larger answers with shapes (100 features, 8 MB) were run with the same code from
  the workspace, not through the MCP. Tests: 136 pass.
- **Checked live on the MCP, 9 Dec morning:** the four EMODnet records after the fix; `get_dataset` on the five records Tobler
  named; abstractions near Cambridge; the peat record (53 patches within 1 km of Cors Caron in 0.5 s, none in
  central Cardiff; found by concept after tagging). The EA's WMS, DataMapWales and EMODnet were read directly from
  the workspace.
- **Not checked:** any Tobler screen end to end; how often the EA's request limit bites in a gate run; the name rule
  beyond its tests and a read of samples. The surface water size is an estimate from five squares. The count of
  person-like site names is a pattern match, not a read of each name. Whether the abstraction layer is every licence.
