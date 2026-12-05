# Current planning applications for the UK: a plan (5 Dec 2026)

Rob, 5 Dec: "a coherent, sensible plan for getting current planning applications for the UK", including non-spatial
sources and AI tools that can turn site plans into geometry. Builds on the 3 Dec scan
(`claude/planning-and-permits-scan-2026-12-03.md`). Research by web search and the atlas's own probes; nothing built.

## What Tobler needs

A screen asks "is anything going on near this site?". The useful answer is a list of applications within a reach, each
with a reference, a one-line description, status, key dates, a link to the council's page, and a location good enough
to say "200 m north-east". A point does that. A red-line boundary is better (overlap, adjacency), but it's a second step.
It has to be honest about coverage: "no applications found" only where we have a source for that council.

## The landscape (December 2026)

**No national open feed exists in any of the four nations.**

- **England.** planning.data.gov.uk has a `planning-application` dataset, but it's empty or near-empty and marked "not
  ready for use". MHCLG is consulting (closes **30 Dec 2026**) on a *mandatory* data standard for applications and
  decisions, made law by secondary legislation, with LPAs publishing a subset as open data. That is the long-term
  national source, but realistically it's 2027-28 before councils are publishing to it. Over 200 LPAs are in Open
  Digital Planning (PlanX, BOPS, the Digital Planning Register), and some already publish application APIs.
- **London.** Planning London Datahub: all 35 authorities, daily, with an API. Licence not stated.
- **Scotland.** Spatial Hub's open version holds only the boundary and the council name (checked 3 Dec), so it's
  useless for "what is going on". The premium version has the fields but is restricted.
- **Wales.** Nothing national. Welsh Government publishes PDF lists of called-in and DNS cases. Some councils
  publish weekly lists as spreadsheets.
- **Northern Ireland.** The NI Planning Portal (2022) holds every application; OpenDataNI has annual statistics only.
- **Already in the atlas:** about ten English councils' own layers (Nottingham, Spelthorne, Wigan, York…), NSIPs
  (hosted), MMO marine licence cases, Scotland's renewables from the Spatial Hub.

**Non-council sources with locations, all open:**
- **REPD** (DESNZ, Renewable Energy Planning Database): every UK renewable project over 150 kW through planning, with
  coordinates and planning status, quarterly (last: October 2026, published 13 Nov). OGL. **Not in the atlas yet.**
  For energy sites this is the single most useful source.
- **Planning Inspectorate casework** (England): decided appeals over five years, with LPA and site address, via Open
  Data Communities (linked data and CSV). Decided cases only, no geometry.
- **NSIP register** (England and Wales): already hosted.

**Aggregators:**
- **PlanIt** (planit.org.uk, run by one person, Andrew Speakman): about 20.8 million applications from 417 UK
  authorities, all four nations, about 91% located as points. Free JSON/CSV/GeoJSON API, rate-limited, about 30
  councils out of date. **No licence or terms of use stated**: commercial use is unknown.
- Commercial (paid licences): Searchland, LandTech, Glenigan, Landmark, Plota, Barbour ABI. All built by scraping
  council portals.

## The plan

Four steps, cheapest and most certain first. Each is useful by itself.

### 1. Open sources with locations now (atlas, about a day)
- **REPD as a hosted file** (files route, quarterly): points with technology, capacity, status and dates. Concept
  `planning-application`, plus a new `energy-project` tag. OGL.
- **Curate the passing council layers** into a `uk-planning-apps` seed, with `completeness: partial` and the council
  named, so a screen can say which councils are covered. Fix Nottingham's moved layer.
- **A coverage table** (which LPAs have a live source) as a small hosted file, so Tobler can say "Linlithgow: West
  Lothian, not covered" rather than "none found".

### 2. Ask about licences (Rob, a few emails)
- **PlanIt:** ask Andrew Speakman whether Tobler can query the API commercially (live lookups near a site, not bulk
  copying), on what terms, and whether a paid tier exists. If yes, this alone covers the UK at point level.
- **Planning London Datahub:** ask the GLA for the licence.
- **Improvement Service (Scotland):** the existing call 3. Is there a way to use the premium fields?
- **MHCLG:** consider responding to the consultation (closes 30 Dec), asking that site boundaries be in the open
  subset. It's a short window and the ask matters for Tobler.

### 3. A live "applications near here" tool (atlas Worker, about two days, after 2)
One MCP tool, `find_applications(lon, lat, radius_km, since)`, that queries the sources in order: the council's own
layer if curated, PlanIt if licensed, REPD for energy, NSIPs, and later the MHCLG national dataset. It returns points with
`source`, `licence`, `location_precision` (`boundary`, `address-point`, `postcode`) and `link`. It caches by LPA and day
(not per request: the KV rule) and never copies a source in bulk unless its licence allows it.
This is the same pattern as `fetch_features`: the atlas knows the sources; Tobler asks one question.

### 4. Boundaries from documents, on demand (Tobler, a spike, then an evaluation)
Most applications come with a site location plan: a PDF map with a red line. Turning that into a polygon is now a
solved-enough research problem, *if it's done in stages*:
- **Plan2Map** (arXiv 2606.02747, 2026): 208 UK planning documents with verified boundaries. A staged agent (read
  the PDF → locate it from address, postcode or grid reference → register the map image to a basemap → segment the
  red line → project to coordinates) reaches **mean IoU 0.74, median 0.90**. Asking a vision model for GeoJSON in one
  pass gets **0.11**. Most of the remaining errors are in locating and registering the map, not reading it.
- **MHCLG and i.AI's "Extract"** does the same for historic planning maps (finding ground control points with AI).
- Commercial: Mapdex (AI georeferencing), Bunting Labs (plans and plats to GIS).

The Tobler version follows our own rule: the model reads and points; code does the geometry. The vision model finds the
map, the scale bar, the red line and any labelled roads or grid references. Deterministic code matches those to OS Open
or OSM features and fits the transform. A segmentation model traces the line. The output keeps `method`,
`confidence` and the source document, and is always labelled "derived from the applicant's plan, not an official
boundary". It runs **only for applications near a user's site**, not in bulk, so cost stays small (one or two model
calls per document).

Evaluation before it ships: a held-back set of applications where the council publishes the boundary (Nottingham,
Wigan, Spelthorne do), with IoU and "would the screen's answer change?" as the measures. Plan2Map is "research use only",
so we'd use it for development, not as our test set.

**Licence note.** The plans themselves are the applicant's or agent's copyright, and councils publish them for
inspection. A derived boundary is closer to a fact than a copy, but we don't republish the plan image. We link to the
council's page. Worth a line from a lawyer before it goes commercial.

**The cheaper half of step 4:** where an application has only an address, geocode it to a point (OS Open UPRN or
Code-Point Open, both OGL) and say `location_precision: address-point`. PlanIt already does this for 91%.

## Calls for Rob

1. Go on step 1 (REPD hosted, council layers curated, coverage table)?
2. Send the PlanIt, GLA and Improvement Service emails? I can draft them.
3. Respond to the MHCLG consultation by 30 Dec?
4. Step 4 is Tobler's: worth a spike after the CAP work?

The Spatial Hub question (old call 3) folds into this plan.
