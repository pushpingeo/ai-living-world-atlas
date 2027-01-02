/* AI Living World Atlas: MCP server (Streamable HTTP, stateless JSON responses).
   Private for now: every request needs the key, as "Authorization: Bearer <key>", "X-Api-Key: <key>",
   or "?key=<key>" for clients that can't set headers. */
import VOCAB from "./vocab.json";
import AREAS from "./country_areas.json";

const SERVER = { name: "ai-living-world-atlas", version: "0.1.0" };
const PROTOCOLS = ["2025-06-18", "2025-03-26", "2024-11-05"];
const WFS_WAIT_MS = 15000;    // one wait per WFS endpoint
const ARCGIS_WAIT_MS = 25000; // and per ArcGIS request (as before: Natural England's priority habitats can take 20 s)
const MAX_PAGES = 25;         // pages read for layers with a small page size
const FEATURE_PREF = ["arcgis-featureserver", "ogc-api-features", "wfs", "arcgis-mapserver", "geojson", "api"]; // api: only with info.feature_info

// The classes atlas/licences.py gives (CLASSES there; tests/test_trusted_licence.py checks the two lists match).
const LICENCE_CLASSES = ["open", "open-inferred", "esri-mla", "restricted", "stated", "unknown"];

/* ---------------- tool definitions ---------------- */
const TOOLS = [
  {
    name: "find_datasets",
    description:
      "Find public map datasets covering a place, ranked so the ones whose extent best matches the area come first " +
      "(zoom out for national/global layers, in for local ones). Filter by concept (what the data is, e.g. protected-area), " +
      "ISO theme, role, service capability and minimum detail. Use `vocabulary` for valid concept and theme ids. " +
      "Returns dataset ids for get_dataset and fetch_features. Coverage: the UK, Europe, the US, Canada, Australia and New Zealand in depth, plus global datasets (protected areas, power plants, mines, terrain, water, settlements). Elsewhere, expect mainly global layers.",
    inputSchema: {
      type: "object",
      properties: {
        lon: { type: "number", description: "Longitude of a point of interest (WGS84)" },
        lat: { type: "number", description: "Latitude of a point of interest (WGS84)" },
        radius_km: { type: "number", description: "Size of the area around the point, default 5" },
        bbox: { type: "array", items: { type: "number" }, minItems: 4, maxItems: 4, description: "[west, south, east, north] instead of a point" },
        concept: { type: "string", description: "Concept id, e.g. protected-area, flood-risk, school" },
        theme: { type: "string", description: "ISO 19115 topic category code, e.g. environment, transportation" },
        role: { type: "string", enum: VOCAB.roles },
        capability: { type: "string", enum: VOCAB.capabilities, description: "Only datasets with an endpoint that can do this" },
        min_detail: { type: "string", enum: Object.keys(VOCAB.detail_levels), description: "At least this detailed (datasets with unknown detail are kept unless known_detail_only)" },
        known_detail_only: { type: "boolean" },
        text: { type: "string", description: "Words to search for in the title, publisher, tags (concepts, themes, keywords) and the start of the description. All words must match; words of 4+ letters also match as prefixes (therm → thermal); \"quoted phrases\" match exactly. Works for any area size, up to the whole world." },
        fold_duplicates: { type: "boolean", description: "Fold results with the same title and much the same extent into the best-ranked one, listed under also_available_from. Default true." },
        browser_ready: { type: "boolean", description: "Only datasets a web page can load directly (CORS)" },
        geometry: { type: "string", enum: ["point", "line", "polygon"], description: "Only datasets with layers of this geometry (datasets whose geometry isn't recorded, such as most WFS layers, are kept)" },
        include_other_countries: { type: "boolean", description: "Also return datasets from national publishers whose country doesn't touch the area. Off by default: such layers usually claim a wider extent than they hold." },
        rank: { type: "string", enum: ["fit", "standing"], description: "fit (default): by how well the extent matches the area. standing: also by who publishes it (the responsible body before others, its own service before a copy), health and licence. rank_applied in the answer says which was used." },
        trusted_only: { type: "boolean", description: "Only datasets on a server we can tie to a responsible body: hand-picked records, listed bodies' own servers, and servers that carry only government or international bodies. Leaves out Esri copies, businesses, charities, universities and unknown or mixed servers. It says whose server it is, not that the data is right, current or openly licensed." },
        exclude_licence_class: { type: ["array", "string"], items: { type: "string", enum: LICENCE_CLASSES }, description: "Licence classes to leave out: open, open-inferred (US federal works), esri-mla, restricted, stated (terms we can't place), unknown (nothing said about terms; over half the index)." },
        limit: { type: "integer", minimum: 1, maximum: 100, description: "Default 20" },
      },
    },
  },
  {
    name: "get_dataset",
    description: "Full record for one dataset: publisher description, licence, themes and concepts (with where they came from), " +
      "detail and extent notes, attribution line and terms where recorded, standing (who publishes it, trust, health, licence class), and every endpoint with what it can do and a " +
      "ready-to-use request URL. Endpoints with the 'sample' capability return a number at a point (a depth, a density): " +
      "details.sample says how (method, value, units) and use.sample_url is the request.",
    inputSchema: { type: "object", properties: { id: { type: "string" } }, required: ["id"] },
  },
  {
    name: "fetch_features",
    description: "Fetch features from a dataset within an area, as GeoJSON in WGS84 (or, with native: true, in the layer's stored CRS). Geometry is simplified to suit the area, " +
      "and results are capped, so use counts for totals and a smaller area for detail. Works for datasets with a 'query' capability. " +
      "An empty ArcGIS answer carries layer_count (the whole layer's count), so 'none here' can be told from 'the server sent nothing'. " +
      "Layers with very large shapes read fastest with include_geometry: false.",
    inputSchema: {
      type: "object",
      properties: {
        id: { type: "string", description: "Dataset id from find_datasets" },
        lon: { type: "number" }, lat: { type: "number" }, radius_km: { type: "number", description: "Default 2" },
        bbox: { type: "array", items: { type: "number" }, minItems: 4, maxItems: 4 },
        where: { type: "string", description: "Optional ArcGIS SQL filter, e.g. \"STATUS='Designated'\" (ArcGIS endpoints only)" },
        text: { type: "string", description: "Only features with this text in a name-like field (name, title, road number…), e.g. 'M9' or 'Kipoi'. ArcGIS endpoints: searched on the server; WFS and OGC API: every feature in the area is read and checked (text_searched), up to a limit that text_note reports." },
        limit: { type: "integer", minimum: 1, maximum: 500, description: "Default 100" },
        include_geometry: { type: "boolean", description: "Default true; false returns attributes only" },
        native: { type: "boolean", description: "Geometry in the layer's stored CRS, untransformed and not simplified (native_crs says which; coordinates east, north). Where that can't be had: native false, native_reason, and WGS84 as usual. The area is still given in WGS84." },
        accept_crs: { type: "array", items: { type: ["integer", "string"] }, description: "Native mode only: the CRSs you can read, as EPSG codes (27700 or \"EPSG:27700\"). A layer stored in any other CRS comes back in WGS84 with native false and the reason. Hosted copies (WGS84 only) ignore it." },
        native_tolerance: { type: "number", exclusiveMinimum: 0, description: "Native mode only: simplify on the publisher's server with this tolerance, in the stored CRS's units (ArcGIS only; other services answer unsimplified and say so). Default: no simplification." },
      },
      required: ["id"],
    },
  },
  {
    name: "lookup_layer",
    description: "Look up a public map service or layer by its address (ArcGIS REST or OGC: WMS, WFS, WCS, WMTS, OGC API). " +
      "status is one of: current (in the index: matches), moved (it left, but the atlas has evidence of where it went: moved.to, moved.basis, " +
      "and matches for where it is now), gone (it left: gone.since, gone.reason), service_only (no layer given: matches for every layer on the service), " +
      "or not_in_atlas (not indexed, which doesn't mean it doesn't exist). Each match has the dataset's id and dataset_key, licence, publisher, " +
      "health and standing; use get_dataset for the rest. 'moved' is only reported on the atlas's own evidence, never guessed from a similar title on another host.",
    inputSchema: {
      type: "object",
      properties: {
        url: { type: "string", description: "A service or layer address, e.g. .../MapServer, .../FeatureServer/3, a WFS address with typeName=..., an OGC API collection. Query strings and /query are fine." },
        layer: { type: ["string", "integer"], description: "ArcGIS layer number, or OGC layer or type name. Overrides one in the url." },
        title: { type: "string", description: "The layer's title as you stored it. Used only to find a layer that has moved within the same service." },
      },
      required: ["url"],
    },
  },
  {
    name: "vocabulary",
    description: "The controlled lists: ISO 19115 themes, concepts (with definitions and their theme), roles, capabilities and detail levels.",
    inputSchema: { type: "object", properties: {} },
  },
];

/* ---------------- helpers ---------------- */
const json = (obj, status = 200, extra = {}) =>
  new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json", ...cors(), ...extra } });
const cors = () => ({
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "authorization, content-type, x-api-key, mcp-protocol-version, mcp-session-id",
  "access-control-allow-methods": "POST, GET, OPTIONS",
});

function authorised(req, env) {
  const key = env.ATLAS_KEY;
  if (!key) return false; // no key configured: refuse everything rather than run open
  const url = new URL(req.url);
  const given = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "") ||
    req.headers.get("x-api-key") || url.searchParams.get("key") || "";
  if (given.length !== key.length) return false;
  let diff = 0;
  for (let i = 0; i < key.length; i++) diff |= key.charCodeAt(i) ^ given.charCodeAt(i);
  return diff === 0;
}

function areaOf(lon, lat, radiusKm) {
  const dLat = radiusKm / 111.32;
  const dLon = radiusKm / (111.32 * Math.max(Math.cos((lat * Math.PI) / 180), 0.05));
  return [lon - dLon, lat - dLat, lon + dLon, lat + dLat];
}

function queryArea(a, defaultKm) {
  if (Array.isArray(a.bbox) && a.bbox.length === 4) return a.bbox.map(Number);
  if (typeof a.lon === "number" && typeof a.lat === "number") return areaOf(a.lon, a.lat, a.radius_km || defaultKm);
  throw new Error("Give either lon and lat, or bbox [west, south, east, north].");
}

function geoArea(b) {
  const lat = ((b[1] + b[3]) / 2) * Math.PI / 180;
  return Math.max(0, b[2] - b[0]) * Math.max(0, b[3] - b[1]) * Math.max(Math.cos(lat), 0.05);
}

function fit(b, v) {
  const i = [Math.max(b[0], v[0]), Math.max(b[1], v[1]), Math.min(b[2], v[2]), Math.min(b[3], v[3])];
  if (i[0] >= i[2] || i[1] >= i[3]) return 0;
  const av = geoArea(v);
  const ai = geoArea(i);
  const ab = Math.max(geoArea(b), av * 1e-4);
  const cov = ai / av, spec = ai / ab;
  // Size match on a log scale: a global layer for a 10 km site isn't a perfect fit, but it isn't zero either
  // (with a plain ratio every regional or global layer scored 0 for a small area, so ranking fell back to
  // quality score and local layers with inflated extents came first).
  const sizeMatch = 1 / (1 + Math.abs(Math.log10(Math.max(ab, 1e-12) / Math.max(av, 1e-12))) / 2);
  return cov * Math.min(1, Math.max(spec, sizeMatch));
}

const unwrap = (s) => (s ? s.split(",").filter(Boolean) : []);

// Dataset details come from the viewer's detail shards on GitHub Pages. Since 17 Nov they are gzipped and keyed by
// 3 characters (dz/xxx.json.gz); the old layout (d/xx.json) is tried if the new one isn't there. A file that arrives
// already unzipped is read as it is. (The viewer layout change on 17 Nov broke this for ~1 hour: keep them in step.)
// Only good answers are cached: with a plain cacheTtl Cloudflare also keeps a 404 or 5xx for the hour, so a file
// that was briefly missing (a Pages deploy) stayed "unreadable" (GEM tile 0_0, 18 Nov). A failed read is retried once.
const GOOD_ONLY = { cacheTtlByStatus: { "200-299": 3600, "404": 0, "500-599": 0 } };
// Pages deploy of 13 Dec 17:57 (pages run 49142623814) served 1,478 of 4,096 dz files as 200 with an empty body,
// though the uploaded artifact had none empty: GitHub's file sync wrote them, and Pages' CDN then cached them. A 200
// is cached here for an hour whatever its body, so a body that is empty or won't parse is read again past every cache
// (fresh query string, no-store), and the error names the file. The bad copy may stay in Cloudflare's cache for the
// hour, but every read through it takes the uncached retry.
const NO_CACHE = { cache: "no-store", cf: { cacheTtl: 0 } };
const shardName = (url) => String(url).replace(/^.*\/data\//, "").replace(/\?.*$/, "");
async function parseShard(buf) {
  const b = new Uint8Array(buf);
  if (!b.length) throw new Error("came back empty (HTTP 200, 0 bytes)");
  try {
    if (b[0] === 0x1f && b[1] === 0x8b) {
      const s = new Response(buf).body.pipeThrough(new DecompressionStream("gzip"));
      return JSON.parse(await new Response(s).text());
    }
    return JSON.parse(new TextDecoder().decode(buf));
  } catch (e) {
    throw new Error(`won't parse (${b.length} bytes: ${e.message})`);
  }
}
// null: the file isn't there (404, or another error twice). Throws, naming the file, when it is there but unreadable.
async function readShard(url) {
  let r = await fetch(url, { cf: GOOD_ONLY });
  if (!r.ok && r.status !== 404) r = await fetch(url, { cf: GOOD_ONLY });
  if (!r.ok) return null;
  try {
    return await parseShard(await r.arrayBuffer());
  } catch (first) {
    let again;
    try {
      again = await fetch(`${url}${sep(url)}fresh=${Date.now()}`, NO_CACHE);
    } catch (e) {
      throw new Error(`atlas data file ${shardName(url)} ${first.message}; re-read failed (${e.message})`);
    }
    if (!again.ok) throw new Error(`atlas data file ${shardName(url)} ${first.message}; re-read: HTTP ${again.status}`);
    try {
      return await parseShard(await again.arrayBuffer());
    } catch (e) {
      throw new Error(`atlas data file ${shardName(url)} ${first.message}, and again when re-read uncached`);
    }
  }
}

// The old layout (d/xx.json) hasn't been published since 17 Nov, so in practice the fallback 404s; it's kept because
// it costs one request and only runs when the new file fails.
// Since 15 Dec the pages build also writes the shards to R2 (atlas/shards_r2.py): details/current.json says which
// object holds each shard (details/dz/<xxx>.<hash>.json.gz; objects are never overwritten). R2 is read first. Pages
// stays as the fallback, used when the binding or manifest is missing, a read fails, or the id isn't in R2's shard
// (a build R2 didn't get), until 14 clean nights retire it (robustness plan, phase 0).
const MANIFEST_KEY = "details/current.json", MANIFEST_TTL_MS = 60000;
const detailsKey = (shard, h) => `details/dz/${shard}.${h}.json.gz`;
let manifestCache = { at: 0, value: null };
async function detailsManifest(env) {
  if (!env.DATA) return null;
  const now = Date.now();
  if (manifestCache.value && now - manifestCache.at < MANIFEST_TTL_MS) return manifestCache.value;
  try {
    const o = await env.DATA.get(MANIFEST_KEY);
    const m = o ? JSON.parse(await o.text()) : null;
    if (m && m.dz) manifestCache = { at: now, value: m };
  } catch { /* keep the last good manifest, or none */ }
  return manifestCache.value;
}
// {shard} from R2; {shard: null} when R2 says there's no such shard; null when R2 couldn't answer.
async function detailsFromR2(env, id) {
  const m = await detailsManifest(env);
  if (!m) return null;
  const p = id.slice(0, 3), h = m.dz[p];
  if (!h) return { shard: null };
  try {
    const o = await env.DATA.get(detailsKey(p, h));
    return o ? { shard: await parseShard(await o.arrayBuffer()) } : null;
  } catch { return null; }
}

async function details(env, id) {
  const r2 = await detailsFromR2(env, id);
  const seen = (src) => { if (env.TRACE) env.TRACE.add(src); };
  if (r2 && r2.shard && r2.shard[id]) { seen("r2"); return r2.shard[id]; }
  seen(r2 ? "pages-after-r2" : "pages");
  let shard = null, err = null;
  try { shard = await readShard(`${env.DATA_BASE}dz/${id.slice(0, 3)}.json.gz`); } catch (e) { err = e; }
  if (!shard) {
    try { shard = await readShard(`${env.DATA_BASE}d/${id.slice(0, 2)}.json`); } catch (e) { err = err || e; }
  }
  if (!shard && err) throw err;
  return (shard && shard[id]) || null;
}

const info = (e) => { try { return JSON.parse(e.info || "{}"); } catch { return {}; } };
// A curated WFS record names its feature type in info.type_name (its layer_name is "<record id>:<n>"); crawled WFS
// layers use layer_name.
// A WFS endpoint's feature type: info.type_name, else the name after "#" in its url, else layer_name. Curated records
// written from a crawled copy (the four EMODnet ones, 29 Nov) have no type_name and a layer_name of "<record id>:0",
// which the server refused ("Feature type :0 unknown") on every request until 9 Dec.
const wfsType = (e) => info(e).type_name || (String(e.url || "").includes("#") ? decodeURIComponent(String(e.url).split("#").pop()) : "") || e.layer_name;
const sep = (u) => (u.includes("?") ? "&" : "?");

function usage(e) {
  const inf = info(e);
  const caps = e.capabilities || [];
  const out = {};
  if (e.protocol === "arcgis-featureserver" || (e.protocol === "arcgis-mapserver" && caps.includes("query")))
    out.query_url = `${e.url}/query?where=1%3D1&outFields=*&outSR=4326&f=geojson&geometry={west},{south},{east},{north}&geometryType=esriGeometryEnvelope&inSR=4326`;
  if (e.protocol === "arcgis-mapserver" && caps.includes("render"))
    out.image_url = `${e.service_url}/export?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=256,256&format=png32&transparent=true&f=image&layers=show:${e.layer_name}`;
  if (e.protocol === "arcgis-mapserver" && caps.includes("tiles")) out.tile_url = `${e.service_url}/tile/{z}/{y}/{x}`;
  if (e.protocol === "arcgis-imageserver") out.image_url = `${e.service_url}/exportImage?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=256,256&format=png&f=image`;
  if (e.protocol === "wms")
    out.image_url = `${e.service_url}${sep(e.service_url)}service=WMS&request=GetMap&version=1.1.1&layers=${encodeURIComponent(e.layer_name)}&styles=&srs=EPSG:3857&bbox={bbox-epsg-3857}&width=256&height=256&format=image/png&transparent=true`;
  if (e.protocol === "wfs") {
    const fmt = (inf.output_formats || []).find((x) => /json/i.test(x));
    out.query_url = `${e.service_url}${sep(e.service_url)}service=WFS&request=GetFeature&version=1.1.0&typeName=${encodeURIComponent(wfsType(e))}&srsName=urn:ogc:def:crs:OGC:1.3:CRS84&bbox={west},{south},{east},{north},urn:ogc:def:crs:OGC:1.3:CRS84` + (fmt ? `&outputFormat=${encodeURIComponent(fmt)}` : "");
    if (!fmt) out.note = "This WFS only offers GML.";
  }
  if (e.protocol === "ogc-api-features")
    out.query_url = `${e.url.split("#")[0].replace(/\/$/, "")}/items?bbox={west},{south},{east},{north}&limit=100&f=json${inf.query ? `&${inf.query}` : ""}`;
  if (e.protocol === "wmts" && inf.tile_template) out.tile_template = inf.tile_template;
  if (inf.feature_info) out.note = "No WFS: fetch_features reads this through the WMS's GetFeatureInfo, one request for the area, up to about 10 km across. The service answers only at 1:50,000 or closer.";
  // capability "sample": a value at a point. {lon},{lat} in WGS84; feature-info takes a small box round the point
  // ({west},{south},{east},{north}, e.g. +-0.001 degrees) and reads the centre pixel.
  const smp = caps.includes("sample") ? inf.sample || {} : null;
  if (smp && smp.method === "identify")
    out.sample_url = `${e.service_url}/identify?f=json&geometryType=esriGeometryPoint&returnGeometry=false&returnCatalogItems=false&geometry=` +
      `%7B%22x%22%3A{lon}%2C%22y%22%3A{lat}%2C%22spatialReference%22%3A%7B%22wkid%22%3A4326%7D%7D`;
  if (smp && smp.method === "feature-info")
    out.sample_url = `${e.service_url}${sep(e.service_url)}service=WMS&request=GetFeatureInfo&version=1.3.0&layers=${encodeURIComponent(e.layer_name)}` +
      `&query_layers=${encodeURIComponent(e.layer_name)}&styles=&crs=CRS:84&bbox={west},{south},{east},{north}&width=101&height=101&i=50&j=50&info_format=application/json`;
  // a curated record can carry its own templates (point APIs, WCS in a national grid, OPeNDAP, cloud files):
  // {url} and {service_url} are filled here; the rest ({lon} {lat}, {x} {y} and {xmin}.. in sample.crs) by the caller
  const fillSvc = (t) => t.replaceAll("{url}", e.url.split("#")[0]).replaceAll("{service_url}", e.service_url || e.url.split("#")[0]);
  if (smp && smp.sample_url) out.sample_url = fillSvc(smp.sample_url);
  if (smp && smp.file_url) out.file_url = fillSvc(smp.file_url);
  if (smp && smp.method === "lerc-tile" && smp.tile_url)
    out.tile_url = smp.tile_url.replace("{service_url}", e.service_url).replace("{level}", String(smp.level));
  return out;
}

/* ---------------- countries an area touches ---------------- */
// Each country with its waters (3 degrees round it), from Natural Earth. A national publisher's layer is about its
// own country whatever extent it declares, so search leaves out those whose country doesn't touch the area.
const EUROPE = new Set("AD AL AT BA BE BG BY CH CY CZ DE DK EE ES FI FO FR GB GG GI GR HR HU IE IM IS IT JE LI LT LU LV MC MD ME MK MT NL NO PL PT RO RS SE SI SK SM UA VA XK".split(" "));
const ringsOf = (g) => (g.type === "Polygon" ? [g.coordinates[0]] : g.coordinates.map((p) => p[0]));
const COUNTRIES = AREAS.features.map((f) => {
  const rings = ringsOf(f.geometry);
  const xs = rings.flat().map((p) => p[0]), ys = rings.flat().map((p) => p[1]);
  return { iso: f.properties.iso2, rings, bbox: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] };
});
function inRing([x, y], ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
// Countries whose area meets the box: a vertex of the country inside the box, or a point of the box inside the
// country. Edges crossing with no vertex either side are missed, which the 3-degree margin makes rare.
function countriesTouching(v) {
  const [w, s, e, n] = v;
  const pts = [[(w + e) / 2, (s + n) / 2], [w, s], [w, n], [e, s], [e, n]];
  const out = new Set();
  for (const c of COUNTRIES) {
    if (c.bbox[0] > e || c.bbox[2] < w || c.bbox[1] > n || c.bbox[3] < s) continue;
    if (c.rings.some((r) => r.some(([x, y]) => x >= w && x <= e && y >= s && y <= n)) || pts.some((p) => c.rings.some((r) => inRing(p, r)))) out.add(c.iso);
  }
  if ([...out].some((c) => EUROPE.has(c))) out.add("EU");
  return out;
}


const noPaging = (u) => u.replace(/&resultRecordCount=\d+/, "");

/* ---------------- spatial index (18 Nov) ---------------- */
// Quadtree cell keys, built by atlas/api_data.py (cell_keys): keep the two in step. A dataset sits at the finest level
// where its extent spans at most 2 x 2 cells, with one key per cell, prefixed by its home country (and by concept in
// the concept keys). A search reads, for each home it keeps: the exact cells over the area at every coarser level (the
// bigger datasets) and every key under the area's own cells (the area's size and smaller). Keys are our own digits and
// ISO codes, so they go into the SQL as literals (D1 allows only 100 bound parameters).
const MAX_LEVEL = 18;
function cellLevel(x0, y0, x1, y1) {
  for (let lv = MAX_LEVEL; lv >= 0; lv--) {
    const w = 360 / 2 ** lv, h = 180 / 2 ** lv;
    if (Math.floor((x1 + 180) / w) - Math.floor((x0 + 180) / w) <= 1 && Math.floor((y1 + 90) / h) - Math.floor((y0 + 90) / h) <= 1) return lv;
  }
  return 0;
}
function quadkey(ix, iy, lv) {
  let k = "";
  for (let b = lv - 1; b >= 0; b--) k += String(((iy >> b) & 1) * 2 + ((ix >> b) & 1));
  return k;
}
function cellsAt(v, lv) {
  const w = 360 / 2 ** lv, h = 180 / 2 ** lv, top = 2 ** lv - 1, out = [];
  const cx = (x) => Math.min(Math.max(Math.floor((x + 180) / w), 0), top), cy = (y) => Math.min(Math.max(Math.floor((y + 90) / h), 0), top);
  for (let ix = cx(v[0]); ix <= cx(v[2]); ix++) for (let iy = cy(v[1]); iy <= cy(v[3]); iy++) out.push(quadkey(ix, iy, lv));
  return out;
}
// SQL selecting the ids of datasets whose cells meet area v, for the given homes and optional concept.
// Ranges are read at the finest level where the area spans at most RANGE_SPAN cells a side: finer ranges hug the area
// more closely (fewer keys read from outside it) at the cost of more terms.
const RANGE_SPAN = 4;
function spanLevel(a, span) {
  for (let lv = MAX_LEVEL; lv >= 0; lv--) {
    const w = 360 / 2 ** lv, h = 180 / 2 ** lv;
    if (Math.floor((a[2] + 180) / w) - Math.floor((a[0] + 180) / w) < span && Math.floor((a[3] + 90) / h) - Math.floor((a[1] + 90) / h) < span) return lv;
  }
  return 0;
}
// OR terms as a balanced tree: SQLite refuses expressions more than 100 deep, which a flat chain of 160 ORs is.
const orTree = (t) => (t.length === 1 ? t[0] : `(${orTree(t.slice(0, t.length >> 1))} OR ${orTree(t.slice(t.length >> 1))})`);
// SQL selecting the ids (with repeats) of datasets whose cells meet area v, for the given homes and optional concept.
function cellSelect(v, homes, concept, span = RANGE_SPAN, box = true) {
  const e = 1e-9; // a hair wider, so a dataset whose extent only touches the area's edge isn't lost to rounding
  const a = [Math.max(-180, v[0] - e), Math.max(-90, v[1] - e), Math.min(180, v[2] + e), Math.min(90, v[3] + e)];
  const lq = spanLevel(a, span);
  const pre = concept ? `c:${concept}|` : "";
  const lit = (k) => `'${k.replace(/'/g, "''")}'`;
  const exact = [], ranges = [];
  for (const h of homes) {
    for (let lv = 0; lv < lq; lv++) for (const c of cellsAt(a, lv)) exact.push(lit(`${pre}${h}:${c}`));
    for (const c of cellsAt(a, lq)) ranges.push(`(key >= ${lit(`${pre}${h}:${c}`)} AND key < ${lit(`${pre}${h}:${c}4`)})`);
  }
  // Plain SELECT (DISTINCT here makes SQLite scan the id index instead); "id IN (...)" dedupes.
  // x0..y1: the dataset's extent rounded outwards, so datasets whose cell meets the area but whose extent doesn't are
  // dropped here, before any lookup.
  return `SELECT id FROM ds_cell WHERE ${orTree([`key IN (${exact.join(",") || "''"})`, ...ranges])}` + (box ?
    ` AND x0 <= ${+a[2].toFixed(6)} AND x1 >= ${+a[0].toFixed(6)} AND y0 <= ${+a[3].toFixed(6)} AND y1 >= ${+a[1].toFixed(6)}` : "");
}

/* ---------------- native crs (12 Dec) ---------------- */
// fetch_features with native: true returns geometry in the layer's stored CRS, untransformed, so Tobler can choose
// the datum transformation itself (its survey found ArcGIS servers letting BNG features through outSR=4326 with no
// shift at all where their OSTN15 grid stops). These helpers are pure: tests/native_driver.mjs runs them from here.

// "EPSG:<code>" for a code EPSG could have issued, else null. Same rule as atlas/endpoints.py native_crs: EPSG's CRS
// codes sit in 1024-32767; above are Esri's own (53xxx/54xxx, 102xxx) and old vendor ids. Web Mercator's ids -> 3857.
const WEB_MERCATOR_IDS = new Set([3857, 3785, 900913, 102100, 102113]);
function epsgOf(code) {
  const n = Number(code);
  if (!Number.isInteger(n)) return null;
  if (WEB_MERCATOR_IDS.has(n)) return "EPSG:3857";
  return n >= 1024 && n <= 32767 ? `EPSG:${n}` : null;
}

// accept_crs (Tobler's phase B, change 9): the CRSs the caller can read, as a Set of "EPSG:<code>", or null when not
// given. Numbers, "27700" and "EPSG:27700" (or any form crsCode reads) are accepted; anything else is an input error,
// never dropped quietly (a list shortened by a typo would turn native reads into WGS 84 without anyone noticing).
function acceptSet(list) {
  if (list == null) return null;
  if (!Array.isArray(list)) throw new Error("accept_crs must be a list of EPSG codes");
  return new Set(list.map((x) => {
    const c = typeof x === "number" ? epsgOf(x) : crsCode(x);
    if (!c) throw new Error(`accept_crs: ${JSON.stringify(x)} isn't an EPSG code`);
    return c;
  }));
}
// Why an endpoint stored in `code` (an "EPSG:<n>" or null) isn't read natively under accept_crs, or null when it is.
function notAccepted(code, accept, esriId) {
  if (!accept || (code && accept.has(code))) return null;
  return code ? `stored in ${code}, not in accept_crs` : `stored in a CRS with no EPSG code (${esriId ? `Esri ${esriId}` : "WKT only"}), so not in accept_crs`;
}

// A CRS name as WFS or OGC API writes it ("urn:ogc:def:crs:EPSG::28992", ".../def/crs/EPSG/0/28992", "EPSG:28992",
// CRS84) to "EPSG:<code>", or null.
function crsCode(s) {
  if (!s) return null;
  const t = String(s).trim();
  if (/CRS:?84\b/i.test(t)) return "EPSG:4326";
  const m = t.match(/EPSG(?::+|\/\d+\/)(\d+)\s*$/i) || t.match(/^(\d+)$/);
  return m ? epsgOf(m[1]) : null;
}

// Esri JSON geometry to GeoJSON, coordinates as given (x, y only: z and m aren't asked for). Polygon rings: Esri's
// outer rings run clockwise and holes anticlockwise (y up); each hole goes in the smallest outer ring holding its first
// vertex (any vertex: see below). Output follows RFC 7946 winding (outer anticlockwise). A hole that no outer ring holds is kept as an outer.
function ringArea(r) { let s = 0; for (let i = 0, j = r.length - 1; i < r.length; j = i++) s += (r[i][0] - r[j][0]) * (r[i][1] + r[j][1]); return s / 2; } // > 0 clockwise
function pointInRing(p, r) {
  let inside = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [xi, yi] = r[i], [xj, yj] = r[j];
    if ((yi > p[1]) !== (yj > p[1]) && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
const xy2 = (c) => [c[0], c[1]];
function esriToGeoJSON(g) {
  if (!g) return null;
  if (typeof g.x === "number") return Number.isNaN(g.x) ? null : { type: "Point", coordinates: [g.x, g.y] };
  if (Array.isArray(g.points)) return { type: "MultiPoint", coordinates: g.points.map(xy2) };
  if (Array.isArray(g.paths)) {
    const p = g.paths.map((a) => a.map(xy2));
    return p.length === 1 ? { type: "LineString", coordinates: p[0] } : { type: "MultiLineString", coordinates: p };
  }
  if (Array.isArray(g.rings)) {
    const rings = g.rings.map((a) => a.map(xy2)).filter((r) => r.length >= 4);
    const outers = [], holes = [];
    for (const r of rings) (ringArea(r) >= 0 ? outers : holes).push(r);
    const polys = outers.map((r) => ({ outer: r, area: Math.abs(ringArea(r)), holes: [] }));
    for (const h of holes) {
      // judged on the first vertex strictly inside an outer: a hole's first vertex can touch the outer's edge (Purbeck
      // Coast MCZ), and a test on that vertex alone made the hole a second polygon inside the first
      const holds = (p) => h.some((pt) => pointInRing(pt, p.outer));
      const home = polys.filter(holds).sort((a, b) => a.area - b.area)[0];
      if (home) home.holes.push(h); else polys.push({ outer: h.slice().reverse(), area: Math.abs(ringArea(h)), holes: [] });
    }
    // RFC 7946: outer anticlockwise (reverse Esri's clockwise), holes clockwise
    const out = polys.map((p) => [p.outer.slice().reverse(), ...p.holes.map((h) => h.slice().reverse())]);
    if (!out.length) return null;
    return out.length === 1 ? { type: "Polygon", coordinates: out[0] } : { type: "MultiPolygon", coordinates: out };
  }
  return null;
}

// Coordinates in degree range whose first axis looks like latitude: an answer in a geographic CRS's EPSG axis order
// (north, east), which OGC API Features and WFS 1.1.0 give for e.g. EPSG:4258 or 4283. Judged against the WGS 84 box
// asked for (1 degree of slack: the datum shifts are far smaller); projected coordinates are never judged.
function looksNorthEast(features, box) {
  const pts = [];
  const first = (c) => (Array.isArray(c) && typeof c[0] === "number" ? c : Array.isArray(c) ? first(c[0]) : null);
  for (const f of features.slice(0, 20)) { const p = first(f?.geometry?.coordinates); if (p) pts.push(p); }
  if (!pts.length || pts.some((p) => Math.abs(p[0]) > 180.0001 || Math.abs(p[1]) > 180.0001)) return false;
  const fits = (p, a, b) => p[a] >= box[0] - 1 && p[a] <= box[2] + 1 && p[b] >= box[1] - 1 && p[b] <= box[3] + 1;
  const en = pts.filter((p) => fits(p, 0, 1)).length, ne = pts.filter((p) => fits(p, 1, 0)).length;
  return ne > en;
}
function swapAxes(g) {
  if (!g) return g;
  const sw = (c) => (typeof c[0] === "number" ? [c[1], c[0], ...c.slice(2)] : c.map(sw));
  if (g.type === "GeometryCollection") return { ...g, geometries: g.geometries.map(swapAxes) };
  return { ...g, coordinates: sw(g.coordinates) };
}

/* ---------------- lookup by address (16 Dec) ---------------- */
// lookup_layer (robustness plan phase 1): a service or layer address -> the atlas's record for it, from the endpoint
// register (atlas/identity.py) in D1: svc (one row per service address) and ep (one row per endpoint ever published,
// tombstones included, keyed skey, layer, ekey). A lookup is one primary-key read on svc and one key range on ep.
// parseAddress must give what atlas/identity.py parse_address gives: tests/test_identity.py runs both on
// tests/fixtures/addresses.json. tests/lookup_driver.mjs runs this whole block against a local SQLite.
const ARC_RE = /^(.*\/(?:mapserver|featureserver|imageserver|vectortileserver))(?:\/(\d+))?(?:\/query)?$/;
const ARC_ANY = /\/(?:mapserver|featureserver|imageserver|vectortileserver)(?:\/|$)/i;
const OAPI_RE = /^(.*)\/collections\/([^/]+)(?:\/items(?:\/[^/]*)?)?$/;
const LAYER_PARAMS = ["typenames", "typename", "layers", "layer", "coverageid", "coverage", "identifier"];
const PLAIN_PROTOCOLS = new Set(["download", "cloud", "api", "landing", "geojson", "opendap"]);
const EP_CAP = 5000, MATCH_CAP = 50;
const decode = (s) => { try { return decodeURIComponent(s); } catch { return s; } };
function parseAddress(url) {
  let u = String(url ?? "").trim();
  if (u && !u.includes("://")) u = "https://" + u;
  const m0 = u.match(/^([a-z][a-z0-9+.-]*):\/\/([^/?#]*)([^?#]*)(?:\?([^#]*))?(?:#(.*))?$/i);
  if (!m0) return ["", ""];
  const host = m0[2].toLowerCase(), query = m0[4] || "", frag = m0[5] || "";
  let path = decode(m0[3]).replace(/\/+/g, "/").replace(/\/+$/, "");
  if (ARC_ANY.test(path)) {
    path = path.toLowerCase();
    const m = path.match(ARC_RE);
    if (m) return [host + m[1], m[2] || ""];
  }
  const o = path.match(OAPI_RE);
  if (o) return [host + o[1], o[2]];
  let layer = "";
  const q = {};
  for (const part of query.split("&")) {
    if (!part) continue;
    const i = part.indexOf("=");
    if (i < 0) continue;  // a key with no value, as Python's parse_qsl skips it
    const k = decode(part.slice(0, i).replace(/\+/g, " ")).toLowerCase(), v = decode(part.slice(i + 1).replace(/\+/g, " "));
    if (v) q[k] = v;      // the last one wins, as in Python's dict
  }
  for (const k of LAYER_PARAMS) if (q[k]) { layer = q[k].split(",")[0].trim(); break; }
  if (!layer && frag) layer = decode(frag).trim();
  if (path.endsWith("/query") && !layer) path = path.slice(0, -"/query".length);
  return [host + path, layer];
}
async function skeyOf(service) {
  const d = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(service));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("").slice(0, 16);
}
const titleKey = (t) => String(t || "").split(/\s+/).filter(Boolean).join(" ").toLowerCase();
const bareName = (l) => String(l).toLowerCase().split(":").pop().split("__").pop();
const isLive = (r) => !r.gone_since && !r.moved_skey;
// What "trusted" means everywhere in the atlas (docs/mcp-tools.md, 23 Dec 2026): these values of `trust` (atlas/trust.py).
const TRUSTED = ["curated", "registry", "auto", "listed"];
// A datasets row's standing fields, as get_dataset and lookup_layer give them (atlas/standing.py COLUMNS), or null where
// the table was loaded without them (every dataset loaded with them has an authority level).
function standingFields(r) {
  if (!r.authority) return null;
  return {
    authority: r.authority, authority_for: String(r.auth_for || "").split(",").filter(Boolean),
    trust: r.trust || "none", trusted: TRUSTED.includes(r.trust), licence_class: r.lclass || "unknown",
    health: r.health || "unknown", ...(r.failing_since ? { failing_since: r.failing_since } : {}),
    ...(r.edition ? { edition: r.edition } : {}), views: r.views ?? null,
  };
}
// Matches for endpoint rows: one per row, curated and healthy first, with the dataset's title, publisher and licence.
async function matchesFor(env, rows, svcUrls) {
  const ids = [...new Set(rows.map((r) => r.dataset_id))].slice(0, 100);
  const ds = new Map();
  if (ids.length) {
    // SELECT *: naming the standing columns would be an SQL error on a table loaded without them
    const res = await env.DB.prepare(`SELECT *, id IN (SELECT id FROM sensitive) AS sens FROM datasets WHERE id IN (${ids.map(() => "?").join(",")})`)
      .bind(...ids).all();
    for (const d of res.results) ds.set(d.id, d);
  }
  return rows
    .slice()
    .sort((x, y) => (y.curated - x.curated) || ((x.failing_since ? 1 : 0) - (y.failing_since ? 1 : 0)) ||
      String(x.layer).localeCompare(String(y.layer)) || String(x.protocol).localeCompare(String(y.protocol)))
    .map((r) => {
      const d = ds.get(r.dataset_id) || {};
      return {
        dataset_id: r.dataset_id, dataset_key: d.dkey || r.dataset_key, title: d.title ?? null,
        layer: r.layer || null, layer_title: r.layer_title || null, protocol: r.protocol,
        publisher: d.publisher ?? null, licence: d.licence || "not stated", open_licence: !!d.open_licence,
        curated: !!r.curated, first_seen: d.first_seen || r.first_seen || null,
        first_seen_basis: d.fs_basis || r.first_seen_basis || null,
        health: r.failing_since ? `failing since ${r.failing_since}` : "ok",
        last_checked: svcUrls.get(r.skey)?.last_checked || null,
        standing: standingFields(d), ...(d.sens ? { sensitive: true } : {}),
      };
    });
}
async function lookupLayer(env, a) {
  if (typeof a.url !== "string" || !a.url.trim()) throw new Error("Give url: a public service or layer address (ArcGIS REST or OGC).");
  const [service, fromUrl] = parseAddress(a.url);
  if (!service) throw new Error("That doesn't look like a web address.");
  const layer = a.layer !== undefined && a.layer !== null && String(a.layer).trim() !== "" ? String(a.layer).trim() : fromUrl;
  const skey = await skeyOf(service);
  const out = { url: a.url, layer: layer || null };
  const notIn = { status: "not_in_atlas", ...out, note: "The atlas hasn't indexed this address. That doesn't mean it doesn't exist." };
  const svc = await env.DB.prepare("SELECT skey, url, last_checked FROM svc WHERE skey = ?").bind(skey).first();
  if (!svc) return notIn;
  out.service = svc.url;
  const svcs = new Map([[skey, svc]]);
  let rows = layer ? (await env.DB.prepare(`SELECT * FROM ep WHERE skey = ? AND layer = ? LIMIT ${EP_CAP}`).bind(skey, layer).all()).results : [];
  let all = null;
  const readAll = async () => (all ??= (await env.DB.prepare(`SELECT * FROM ep WHERE skey = ? LIMIT ${EP_CAP}`).bind(skey).all()).results);
  if (layer && !rows.length) {
    // the same layer written another way: case, or with or without a namespace ("ns:rivers", "rivers")
    const ls = await readAll();
    rows = ls.filter((r) => String(r.layer).toLowerCase() === layer.toLowerCase());
    if (!rows.length) rows = ls.filter((r) => r.layer && bareName(r.layer) === bareName(layer));
    // the address itself is what the atlas indexed (a download, a landing page, an API), whatever layer it names
    if (!rows.length) rows = ls.filter((r) => r.layer === "" && PLAIN_PROTOCOLS.has(r.protocol));
  }
  // service_only: the service is known and no layer was given, or the one given isn't on record (contract: "no layer
  // given or found"): every layer of the service in the index now
  const serviceOnly = async (why) => {
    const live = (await readAll()).filter(isLive);
    const m = await matchesFor(env, live.slice(0, MATCH_CAP), svcs);
    const notes = [why, live.length > MATCH_CAP ? `The first ${MATCH_CAP} of ${live.length} layers; give a layer for one.` : "",
      !live.length ? "The atlas knows this service, but none of its layers is in the index now." : ""].filter(Boolean);
    return { status: "service_only", ...out, total: live.length, matches: m, ...(notes.length ? { note: notes.join(" ") } : {}) };
  };
  if (!layer) {
    const ls = await readAll();
    // an address the atlas indexed as it is (a tiled MapServer, a download) answers for itself; otherwise every layer
    const own = ls.filter((r) => r.layer === "");
    if (own.length && !ls.some((r) => r.layer !== "" && isLive(r))) rows = own;
    else return serviceOnly("");
  }
  if (!rows.length) {
    // rule 3 of "moved": the caller's stored title matches exactly one layer in the index on this service
    const t = titleKey(a.title);
    if (t) {
      const same = (await readAll()).filter((r) => isLive(r) && titleKey(r.layer_title) === t);
      const where = [...new Set(same.map((r) => r.layer))];
      if (where.length === 1) {
        return { status: "moved", ...out, moved: { to: { url: svc.url, layer: where[0] }, basis: "same title in the same service", since: null },
          matches: await matchesFor(env, same, svcs) };
      }
    }
    return serviceOnly(`The atlas has no record of layer ${layer} on this service.`);
  }
  const live = rows.filter(isLive);
  if (live.length) return { status: "current", ...out, matches: await matchesFor(env, live.slice(0, MATCH_CAP), svcs) };
  const mv = rows.filter((r) => r.moved_skey).sort((x, y) => String(y.moved_since || "").localeCompare(String(x.moved_since || "")))[0];
  if (mv) {
    let there = [];
    if (mv.moved_skey === skey) there = (await readAll()).filter((r) => r.layer === mv.moved_layer && isLive(r));
    else {
      const s2 = await env.DB.prepare("SELECT skey, url, last_checked FROM svc WHERE skey = ?").bind(mv.moved_skey).first();
      if (s2) svcs.set(s2.skey, s2);
      there = (await env.DB.prepare(`SELECT * FROM ep WHERE skey = ? AND layer = ? LIMIT ${MATCH_CAP}`).bind(mv.moved_skey, mv.moved_layer || "").all()).results.filter(isLive);
    }
    return { status: "moved", ...out, moved: { to: { url: mv.moved_url, layer: mv.moved_layer || null }, basis: mv.moved_basis, since: mv.moved_since || null },
      matches: await matchesFor(env, there, svcs),
      ...(!there.length ? { note: "Where it went isn't in the atlas's index yet: matches is empty until a recrawl or repoint." } : {}) };
  }
  const g = rows.slice().sort((x, y) => String(y.gone_since).localeCompare(String(x.gone_since)))[0];
  return { status: "gone", ...out, gone: { since: g.gone_since, reason: g.gone_reason, last_ok: g.last_ok || null,
    dataset_id: g.dataset_id, dataset_key: g.dataset_key } };
}

/* ---------------- paging (16 Dec) ---------------- */

// Adds a batch of further ArcGIS pages (in order, as fetched) to the first answer. A page that came back says whether
// there's more; a page that failed (null, an error, no features array) says nothing, so the answer keeps "there may be
// more" and notes the missing page (Tobler, 16 Dec: clearing exceededTransferLimit there let a layer read as whole with
// a page missing). A feature already in the answer (same object id) isn't added again: some servers' pages overlap
// (DCCEEW's SNES layer, 16 Dec: offset 7 repeats three of the first page's species), and a server whose pages overlap
// may skip some too, so the caller keeps "may be more" when any were dropped. Returns { added, stop, failed, dropped }.
function featureKey(f) {
  if (f?.id != null) return String(f.id);
  const a = f?.attributes || f?.properties || {};
  for (const k of Object.keys(a)) if (/^(objectid|fid|oid)$/i.test(k) && a[k] != null) return String(a[k]);
  return null;
}
function mergePages(gj, got) {
  let added = 0, dropped = 0;
  const seen = new Set(gj.features.map(featureKey).filter((k) => k != null));
  for (const g of got) {
    if (!g || !Array.isArray(g.features)) {
      gj.exceededTransferLimit = true;
      if (gj.properties) gj.properties.exceededTransferLimit = true;
      return { added, stop: true, failed: true, dropped };
    }
    for (const f of g.features) {
      const k = featureKey(f);
      if (k != null && seen.has(k)) { dropped++; continue; }
      if (k != null) seen.add(k);
      gj.features.push(f);
    }
    added++;
    if (!(g.exceededTransferLimit || g.properties?.exceededTransferLimit)) {
      gj.exceededTransferLimit = false;
      if (gj.properties) gj.properties.exceededTransferLimit = false;
      return { added, stop: true, failed: false, dropped };
    }
  }
  return { added, stop: false, failed: false, dropped };
}

// How much publisher JSON one answer may hold (16 Dec night; Tobler's SNES 503s). SNES's species ranges come 7 a page
// at about 8 MB a page with geometry, and reading three pages took the Worker past its 128 MB memory, which Cloudflare
// reports as a bare 503. Measured in Node on the Worker's own code: an 8 MB answer peaks at about 81 MB of heap
// through to the MCP reply, 10.4 MB at 102 MB. So further pages are read only while the bytes so far stay under
// PAGE_BUDGET, and a single answer over ANSWER_CAP isn't parsed at all: the error says how big it was and what to ask.
const PAGE_BUDGET = 8e6, ANSWER_CAP = 9e6;
// Further pages to read next: at most `left`, at most 8 at once, and only as many as fit in the budget at the size of
// the pages seen so far.
function pagesToRead(pageBytes, usedBytes, left, budget = PAGE_BUDGET) {
  const room = Math.floor((budget - usedBytes) / Math.max(pageBytes, 1));
  return Math.max(0, Math.min(left, room, 8));
}
const mb = (n) => (n / 1e6).toFixed(n < 1e7 ? 1 : 0);
function bigNote(pages, usedBytes, geometry) {
  return `stopped after ${pages} page${pages === 1 ? "" : "s"} (${mb(usedBytes)} MB from the publisher${geometry ? ", with geometry" : ""}): ` +
    "reading more would overrun the atlas's memory, so there may be more" +
    (geometry ? "; include_geometry: false reads the rest far smaller" : "; a smaller area may read whole");
}
function tooBig(bytes, geometry) {
  return `the publisher's answer was ${mb(bytes)} MB, more than the atlas can pass on` +
    (geometry ? " (with geometry): ask with include_geometry: false, or for a smaller area" : ": ask for a smaller area");
}

// Name search on WFS and OGC API layers (24 Dec): neither has a text filter every server supports, so the area's features
// are read TEXT_PAGE at a time and only the matches kept. Until then only the first `limit` features were looked at,
// and the answer could say 0 with may_be_more false when the name was there (Avon in Vicmap, Waal in TOP10NL).
// The matches are all that's held, so the bytes may run past PAGE_BUDGET; each page still has to be under ANSWER_CAP.
const TEXT_PAGE = 1000, TEXT_BYTES = 24e6, TEXT_MS = 25000;
const hasText = (t) => (f) => Object.values(f.properties || {}).some((x) => typeof x === "string" && x.toLowerCase().includes(t));
// How many features the publisher says are in the box, or null ("unknown" is allowed by WFS 2.0)
function statedTotal(gj) {
  for (const n of [gj.numberMatched, gj.totalFeatures]) if (Number.isInteger(n) && n >= 0) return n;
  return null;
}
// The next page's address, or null when that was the last. OGC API: the answer's own next link, its query put on our
// address (a server behind a proxy can name an inside host). WFS: startIndex, by the stated total; with no total, a
// page as long as was asked for, or one of a round hundred (a server's own cap), may not be the last.
function nextTextPage(protocol, url, gj, got, read, asked) {
  if (protocol === "ogc-api-features") {
    const next = (gj.links || []).find((l) => l.rel === "next" && l.href);
    return next ? url.split("?")[0] + new URL(next.href, url).search : null;
  }
  if (!got) return null;
  const total = statedTotal(gj);
  const more = total != null ? read < total : got >= asked || got % 100 === 0;
  return more ? `${url.replace(/&startIndex=\d+/, "")}&startIndex=${read}` : null;
}

// A whole-layer count beside an empty ArcGIS answer (Tobler's F101, 14 Dec): with no geometry filter and without the
// caller's `where`, since the question is whether the layer holds anything at all, not whether the filter matched.
const layerCountUrl = (layerUrl) => `${layerUrl.split("#")[0].replace(/\/$/, "")}/query?where=1%3D1&returnCountOnly=true&f=json`;
// {layer_count} or {layer_count_error} from the count request's HTTP status and body (null status: it never answered)
function readLayerCount(status, body, why) {
  if (status == null) return { layer_count_error: why || "the count request didn't answer" };
  if (status < 200 || status > 299) return { layer_count_error: `the count request answered HTTP ${status}` };
  let j;
  try { j = JSON.parse(body); } catch { return { layer_count_error: "the count request didn't answer JSON" }; }
  if (j && Number.isInteger(j.count) && j.count >= 0) return { layer_count: j.count };
  return { layer_count_error: `the count request failed: ${j?.error?.message || "no count in the answer"}` };
}

/* ---------------- tools ---------------- */
const CAND = 3000;

// Publisher types in the order an agent should trust a copy: a government's own service before an aggregator's.
const AUTH = { "central-gov": 1, "regional-gov": 1, "international": 1, "public-body": 0.95, "local-gov": 0.9,
  "academic": 0.8, "curated-collection": 0.7, "civil-society": 0.7, "business": 0.6, "unknown": 0.5 };
// Areas larger than this (square degrees) without text: the extent indexes don't narrow much, so candidates are read
// best-score-first and the read stops at the cap, instead of sorting every row by fit (that overloaded D1, 17 Nov).
const BIG_AREA = 25; // ~5° x 5°; 400 still let a Gulf of Mexico search (234) read most of the table (18 Nov)
const COUNT_CAP = 10000;
// Large areas without a concept: up to PROBE cell keys, read through the cells; more, and the SAMPLE best-scored
// datasets world-wide are read instead (18 Nov).
const PROBE = 20000, SAMPLE = 60000;
const HUGE = 20000; // square degrees (an ocean, a few continents): always many datasets, so no probe
// The cell paths return every match as a slim row (what ranking and folding need), up to SLIM_CAP; full rows are then
// read for the kept results only.
const SLIM = "d.id, d.title, d.publisher, d.ptype, d.score, d.xmin, d.ymin, d.xmax, d.ymax, d.xsus";
const SLIM_CAP = 20000;

/* Standing (rank: "standing"; step 5 of the standing design, 23 Dec 2026). One number per match: the product of the parts
   below, each about 1 at best, so any one can be read on its own. The weights are round numbers, not fitted ones: tuned on
   three markets of tests/ranking's development searches they did no better on the fourth (0.604 against 0.614, 23 Dec), and
   most can move a fifth either way without changing the score. Try a change with tests/ranking/local.py, on the
   development searches; the held-back ones are for the end.
   The columns come with a load made with --standing, which also sets meta.standing; without it the usual order is used, and said. */
const STANDING = {
  fit: 0.5,    // power on fit: 1 is today's strength, 0 ignores it
  words: 0.5,  // power on text relevance (0 to 1), when the search has text
  authority: { "authority-for-it": 1, "curated-for-it": 1, "national-authority": 0.8, "international-authority": 0.8, "national": 0.8, "regional": 0.7, "local": 0.6,
    "academic": 0.5, "other": 0.4, "unknown": 0.35 },
  trust: { "curated": 1.15, "registry": 1, "auto": 1, "copy": 0.85, "none": 0.9,
    "listed": 0.9 }, // none's weight, on purpose: 1,213 datasets renamed from none on 23 Dec 2026 without moving the order
  health: { "failing": 0.3, "empty": 0.3, "flaky": 0.95 },   // ok and unknown: 1 (not checked isn't a fault)
  edition: { "superseded": 0.2, "draft": 0.4 },
  licence: { "open": 1, "open-inferred": 1, "stated": 0.98, "esri-mla": 0.97, "restricted": 0.96, "unknown": 0.96 },
  views: 0.05, // at most this much more, by percentile within the country; no count is the middle, not the bottom
};
// "A body is not an authority for everything it publishes": the top mark is for the concept asked about (auth_for, from
// vocab/body_concepts.yaml), or, with no concept in the search, for any of the dataset's own.
// A curated record (one Tobler binds, or a pack needs) counts the same for its concepts, whoever publishes it: the
// design's "bound records first for their concepts". World lists by volunteers (airports, power plants) rest on this.
const authorityFor = (r, concept) => (r.auth_for && (!concept || r.auth_for.includes(`,${concept},`)) ? "authority-for-it"
  : concept && r.trust === "curated" ? "curated-for-it" : r.authority);
const STANDING_COLS = "d.authority, d.auth_for, d.trust, d.edition, d.lclass, d.health, d.views_pct";
function standingScore(r, f, rel, concept, w = STANDING) {
  return Math.pow(f, w.fit) * Math.pow(rel, w.words) * (w.authority[authorityFor(r, concept)] ?? w.authority.unknown) *
    (w.trust[r.trust] ?? w.trust.none) * (w.health[r.health] ?? 1) * (w.edition[r.edition] ?? 1) *
    (w.licence[r.lclass] ?? w.licence.unknown) * (1 + w.views * (r.views_pct ?? 0.5));
}

// User text -> FTS5 query: words ANDed, 4+ letter words as prefixes, "quoted phrases" kept. Never passes FTS syntax through.
function ftsQuery(text) {
  const parts = [];
  const s = String(text || "");
  for (const m of s.matchAll(/"([^"]+)"|([^\s"]+)/g)) {
    const words = (m[1] || m[2]).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").match(/[\p{L}\p{N}]+/gu) || [];
    if (!words.length) continue;
    if (m[1]) parts.push(`"${words.join(" ")}"`);
    else for (const w of words) {
      if (/^(and|or|not|near|the|of|in|for)$/i.test(w)) continue; // search operators and filler aren't search words
      parts.push(w.length >= 4 ? `"${w}"*` : `"${w}"`);
    }
  }
  return parts.join(" ");
}

const normTitle = (s) => String(s || "").toLowerCase().normalize("NFKD").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
function overlapShare(a, b) {
  const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
  if (w <= 0 || h <= 0) return 0;
  const area = (x) => Math.max((x[2] - x[0]) * (x[3] - x[1]), 1e-12);
  return (w * h) / Math.max(area(a), area(b)); // share of the larger: both extents must be much the same
}

async function findDatasets(env, a) {
  const v = queryArea(a, 5);
  if (a.geometry && !["point", "line", "polygon"].includes(a.geometry)) throw new Error("geometry must be point, line or polygon");
  if (a.rank != null && !["fit", "standing"].includes(a.rank)) throw new Error("rank must be fit or standing");
  if (a.trusted_only != null && typeof a.trusted_only !== "boolean") throw new Error("trusted_only must be true or false");
  const noClasses = a.exclude_licence_class == null ? [] : [...new Set([a.exclude_licence_class].flat())];
  const badClass = noClasses.find((c) => !LICENCE_CLASSES.includes(c));
  if (badClass !== undefined) throw new Error(`exclude_licence_class: ${JSON.stringify(badClass)} isn't one of ${LICENCE_CLASSES.join(", ")}`);
  const narrowed = a.trusted_only || noClasses.length > 0;
  // the standing columns are there only once a load has said so (meta.standing): naming a missing column is an SQL error
  const loaded = (a.rank === "standing" || narrowed) && !!(await env.DB.prepare("SELECT v FROM meta WHERE k = 'standing'").first())?.v;
  // an order can fall back and say so; a filter can't: an answer that looks filtered and isn't would be wrong
  if (narrowed && !loaded) throw new Error("trusted_only and exclude_licence_class need the standing fields, which aren't loaded in this index: ask without them");
  const standing = a.rank === "standing" && loaded;
  const slimCols = standing ? `${SLIM}, ${STANDING_COLS}` : SLIM;
  let mdm;
  if (a.min_detail) {
    mdm = VOCAB.detail_levels[a.min_detail];
    if (mdm === undefined) throw new Error(`min_detail must be one of ${Object.keys(VOCAB.detail_levels).join(", ")}`);
  }
  const touched = a.include_other_countries ? null : [...countriesTouching(v)].filter((c) => /^[A-Z]{2}$/.test(c));
  // touched includes "EU" when the area meets a European country; datasets about Europe as a whole have home "EU".
  // The filters, with column prefix P: "d." normally, "+d." on the cell path, where the unary plus stops SQLite from
  // reaching for the extent or rank indexes instead of starting from the cell keys.
  const filters = (P) => {
    const where = [`${P}xmin <= ?`, `${P}xmax >= ?`, `${P}ymin <= ?`, `${P}ymax >= ?`];
    const params = [v[2], v[0], v[3], v[1]];
    where.push(`${P}id NOT IN (SELECT id FROM sensitive)`); // records about private people: opened by id only (atlas/sensitive.py)
    if (!a.include_low_quality) where.push(`${P}pass = 1`);
    if (a.browser_ready) where.push(`${P}cors = 1`);
    if (a.role) { where.push(`${P}role = ?`); params.push(a.role); }
    if (a.concept) { where.push(`${P}concepts LIKE ?`); params.push(`%,${a.concept},%`); }
    if (a.theme) { where.push(`${P}themes LIKE ?`); params.push(`%,${a.theme},%`); }
    if (a.capability) { where.push(`${P}caps LIKE ?`); params.push(`%,${a.capability},%`); }
    if (a.geometry) { where.push(`(${P}gtypes LIKE ? OR ${P}gtypes = '' OR ${P}gtypes IS NULL)`); params.push(`%,${a.geometry},%`); }
    // both lists are ours and checked above, so they go in as literals (D1 allows only 100 bound parameters)
    if (a.trusted_only) where.push(`${P}trust IN (${TRUSTED.map((t) => `'${t}'`).join(",")})`);
    if (noClasses.length) where.push(`COALESCE(${P}lclass, 'unknown') NOT IN (${noClasses.map((c) => `'${c}'`).join(",")})`);
    if (touched) where.push(`(${P}home = '' OR ${P}home IS NULL${touched.length ? ` OR ${P}home IN (${touched.map((c) => `'${c}'`).join(",")})` : ""})`);
    if (mdm !== undefined) { where.push(a.known_detail_only ? `${P}detail_m <= ?` : `(${P}detail_m <= ? OR ${P}detail_m IS NULL)`); params.push(mdm); }
    return [where.join(" AND "), params];
  };
  const [cond, params] = filters("d.");
  const va = Math.max((v[2] - v[0]) * (v[3] - v[1]), 1e-9);
  const q = a.text ? ftsQuery(a.text) : "";
  if (a.text && !q) throw new Error("text has no searchable words");
  const sizeOrder = "CASE WHEN d.area > 0 THEN MAX(d.area / ?, ? / d.area) ELSE 1e18 END";
  let sql, countSql = null, binds, countBinds, how, index = "extent", sampled = false, slim = false, probeRows = 0;
  // The cell index serves every search except text (which has its own index) and a search across all countries.
  // An area over many countries (all of Europe is 50) gets coarser ranges, which keeps the SQL well under D1's 100 KB.
  const homes = touched ? ["", ...touched] : null, span = (touched && touched.length > 8 ? 2 : RANGE_SPAN);
  const cells = touched && !a.include_low_quality && !q ? cellSelect(v, homes, a.concept, span) : null;
  let useCells = !!cells && (a.concept || va <= BIG_AREA);
  if (cells && !useCells && va <= HUGE) {
    // A large area without a concept: cheap through the cells where the area holds few datasets (Nigeria: 2k), costly
    // where it holds many (the US: 90k). Count the keys (without the extent test, so the count reads at most PROBE).
    const pr = await env.DB.prepare(`SELECT COUNT(*) AS n FROM (${cellSelect(v, homes, null, span, false)} LIMIT ${PROBE})`).all();
    probeRows = pr.meta?.rows_read ?? 0;
    useCells = pr.results[0].n < PROBE;
  }
  if (q) {
    // Full-text: only rows matching the words are read, whatever the area.
    const fts = "SELECT id, rank FROM ds_fts WHERE ds_fts MATCH ? ORDER BY rank LIMIT 20000";
    sql = `SELECT d.*, f.rank AS rel FROM (${fts}) f CROSS JOIN datasets d ON d.id = f.id WHERE ${cond} ORDER BY f.rank LIMIT ${CAND}`;
    countSql = `SELECT COUNT(*) AS n FROM (SELECT 1 FROM (${fts}) f CROSS JOIN datasets d ON d.id = f.id WHERE ${cond} LIMIT ${COUNT_CAP})`;
    binds = [q, ...params]; countBinds = [q, ...params]; how = "text";
  } else if (useCells) {
    // Spatial index: only datasets with a cell over the area (and of the concept, if given) are looked up, and every
    // match comes back as a slim row, so the count is exact and ranking sees them all (no SQL sort or count).
    const [pcond, pparams] = filters("+d.");
    sql = `SELECT ${slimCols} FROM datasets d WHERE d.id IN (${cells}) AND ${pcond} LIMIT ${SLIM_CAP + 1}`;
    binds = pparams; how = va > BIG_AREA ? "large-area" : "area"; index = "cells"; slim = true;
  } else if (va > BIG_AREA && cells) {
    // A large area holding many datasets: read the best-scored datasets world-wide (their extent and home come from
    // the rank index, no lookup), keep those in the area, and look up only the first few thousand of them.
    const [pcond, pparams] = filters("+d.");
    const near = touched.length ? ` AND (home = '' OR home IS NULL OR home IN (${touched.map((c) => `'${c}'`).join(",")}))` : " AND (home = '' OR home IS NULL)";
    const top = `SELECT id FROM (SELECT id, xmin, xmax, ymin, ymax, home FROM datasets ORDER BY pass DESC, score DESC LIMIT ${SAMPLE}) ` +
      `WHERE xmin <= ? AND xmax >= ? AND ymin <= ? AND ymax >= ?${near} LIMIT ${2 * CAND}`;
    sql = `SELECT ${slimCols} FROM (${top}) c CROSS JOIN datasets d ON d.id = c.id WHERE ${pcond}`;
    binds = [v[2], v[0], v[3], v[1], ...pparams]; how = "large-area"; index = "rank"; sampled = true; slim = true;
  } else if (va > BIG_AREA) {
    sql = `SELECT d.* FROM datasets d WHERE ${cond} ORDER BY d.pass DESC, d.score DESC LIMIT ${CAND}`;
    countSql = `SELECT COUNT(*) AS n FROM (SELECT 1 FROM datasets d WHERE ${cond} LIMIT ${COUNT_CAP})`;
    binds = params; countBinds = params; how = "large-area";
  } else {
    // Candidates nearest in size to the area come first, so the cap drops the far-too-big and far-too-small ones.
    sql = `SELECT d.* FROM datasets d WHERE ${cond} ORDER BY ${sizeOrder} LIMIT ${CAND}`;
    countSql = `SELECT COUNT(*) AS n FROM (SELECT 1 FROM datasets d WHERE ${cond} LIMIT ${COUNT_CAP})`;
    binds = [...params, va, va]; countBinds = params; how = "area";
  }
  const [res, cntRes] = await Promise.all([env.DB.prepare(sql).bind(...binds).all(),
    countSql ? env.DB.prepare(countSql).bind(...countBinds).all() : null]);
  const over = slim && res.results.length > SLIM_CAP; // more matches than we take: rank the first SLIM_CAP
  const results = over ? res.results.slice(0, SLIM_CAP) : res.results;
  const cnt = countSql ? cntRes.results[0] : { n: results.length };
  // Text matches: relevance (FTS rank, more negative is better) first, then publisher authority; fit matters less,
  // since a world-wide search makes every extent look small. Area searches: fit, then authority, then score.
  const best = results.length && q ? Math.min(...results.map((r) => r.rel)) : 0;
  const ranked = results
    .map((r) => {
      const f = fit([r.xmin, r.ymin, r.xmax, r.ymax], v) * (r.xsus ? 0.2 : 1);
      const auth = AUTH[r.ptype] ?? 0.5;
      const rel = q ? (best < 0 ? r.rel / best : 1) : 1; // 1 for the best match, smaller for weaker ones
      if (standing) return { r, f, s: standingScore(r, f, rel, a.concept) };
      return { r, f, s: q ? rel * auth * (0.8 + 0.2 * Math.sqrt(f)) : f * auth };
    })
    .sort((x, y) => y.s - x.s || y.r.score - x.r.score);
  const limit = Math.min(a.limit || 20, 100);
  const kept = [];
  const fold = a.fold_duplicates !== false;
  for (const x of ranked) {
    if (kept.length >= limit && !fold) break;
    const b = [x.r.xmin, x.r.ymin, x.r.xmax, x.r.ymax], t = fold ? normTitle(x.r.title) : "";
    const twin = fold && kept.find((k) => k.t === t && overlapShare(k.b, b) > 0.5);
    if (twin) { (twin.also = twin.also || []).push({ id: x.r.id, publisher: x.r.publisher, publisher_type: x.r.ptype }); continue; }
    if (kept.length < limit) kept.push({ ...x, t, b }); // when full, keep scanning only to fold twins
  }
  const n = cnt ? cnt.n : results.length;
  const capped = countSql ? n >= COUNT_CAP : sampled || over;
  let fullRows = null;
  if (slim && kept.length) {
    // Full rows for the kept results only (ids are ours, but quote them anyway; D1 allows 100 bound parameters)
    const ids = kept.map((k) => `'${String(k.r.id).replace(/'/g, "''")}'`).join(",");
    fullRows = await env.DB.prepare(`SELECT * FROM datasets WHERE id IN (${ids})`).all();
    const byId = new Map(fullRows.results.map((r) => [r.id, r]));
    for (const k of kept) k.r = byId.get(k.r.id) || k.r;
  }
  return {
    area: v.map((n) => +n.toFixed(5)),
    matches: n,
    ...(capped ? { matches_capped: true } : {}),
    results: kept.map(({ r, f, s, also }) => ({
      id: r.id, dataset_key: r.dkey || r.id, first_seen: r.first_seen || null, first_seen_basis: r.fs_basis || null,
      title: r.title, publisher: r.publisher, publisher_type: r.ptype, role: r.role,
      fit: +f.toFixed(3), coverage: r.coverage, detail: r.detail || null,
      themes: unwrap(r.themes), themes_source: r.themes_src || null, concepts: unwrap(r.concepts),
      protocols: unwrap(r.protocols), capabilities: unwrap(r.caps),
      licence: r.licence || "not stated", open_licence: !!r.open_licence, quality_score: r.score,
      extent_may_be_overstated: !!r.xsus, browser_ready: !!r.cors,
      geometry: unwrap(r.gtypes), country: r.home || null,
      bbox: [r.xmin, r.ymin, r.xmax, r.ymax].map((n) => +n.toFixed(5)),
      ...(also && also.length ? { also_available_from: also.slice(0, 10) } : {}),
      ...(standing ? { standing: { score: +s.toFixed(3), authority: r.authority, authority_for_it: authorityFor(r, a.concept) === "authority-for-it", trust: r.trust, health: r.health,
        licence_class: r.lclass, ...(r.edition ? { edition: r.edition } : {}) } } : {}),
    })),
    ...(narrowed ? { filters_applied: { ...(a.trusted_only ? { trusted_only: true } : {}), ...(noClasses.length ? { exclude_licence_class: noClasses } : {}) } } : {}),
    ...(a.rank != null ? { rank_applied: standing ? "standing" : "fit" } : {}),
    ...(a.rank === "standing" && !standing ? { rank_note: "standing isn't loaded in this index yet, so these are in the usual order (fit)." } : {}),
    ...(touched ? { countries_in_area: touched } : {}),
    search: how,
    ...(a.debug ? { rows_read: (res.meta?.rows_read ?? 0) + (cntRes?.meta?.rows_read ?? 0) + probeRows + (fullRows?.meta?.rows_read ?? 0),
      query_rows_read: res.meta?.rows_read ?? null, count_rows_read: cntRes ? (cntRes.meta?.rows_read ?? null) : 0, probe_rows_read: probeRows,
      detail_rows_read: fullRows?.meta?.rows_read ?? 0, index } : {}),
    note: "fit = how well the dataset's extent matches the area (1 = same size and place)." +
      (sampled ? " Large area holding many datasets: candidates (and matches) are the best-scored datasets in it, not every one; add text or a concept to narrow."
        : over ? ` matches counts up to ${SLIM_CAP}; a smaller area or a concept narrows it.` : capped ? ` matches counts up to ${COUNT_CAP}.` : "") +
      (touched ? " National publishers' datasets are included only for the countries in the area (include_other_countries to widen)." : ""),
  };
}

// Datasets that look like records about private people (atlas/sensitive.py, 2 Jan 2027). Search leaves them out, get_dataset
// says so, and fetch_features refuses: it would pass the records through this Worker.
const SENSITIVE_NOTE = "This looks like records about private people (names with contact details, health, or similar), judged from its field names. " +
  "The atlas doesn't list it in search or fetch from it. Its publisher left it public; that doesn't make it fair to use.";
const isSensitive = async (env, id) => !!(await env.DB.prepare("SELECT id FROM sensitive WHERE id = ?").bind(id).first());

async function getDataset(env, a) {
  const row = await env.DB.prepare("SELECT * FROM datasets WHERE id = ?").bind(a.id).first();
  if (!row) throw new Error(`No dataset with id ${a.id}`);
  const d = (await details(env, a.id)) || {}, st = standingFields(row), sensitive = await isSensitive(env, a.id);
  return {
    id: row.id, dataset_key: row.dkey || row.id, first_seen: row.first_seen || null, first_seen_basis: row.fs_basis || null,
    title: row.title, publisher: row.publisher, publisher_type: row.ptype, role: row.role,
    ...(sensitive ? { sensitive: true, sensitive_note: SENSITIVE_NOTE } : {}),
    description: d.abstract || "", licence: d.licence || row.licence || "not stated", open_licence: !!row.open_licence,
    ...(d.licence_note ? { licence_note: d.licence_note } : {}),
    ...(d.attribution ? { attribution: d.attribution } : {}), ...(d.terms ? { terms: d.terms } : {}),
    catalogue_page: d.landing_page || null, keywords: d.keywords || [],
    themes: unwrap(row.themes), themes_source: row.themes_src || null, concepts: unwrap(row.concepts),
    tagging_reason: d.tag_reason || null,
    coverage: row.coverage, detail: row.detail || null, detail_m: row.detail_m, detail_source: d.detail_source || null,
    bbox: [row.xmin, row.ymin, row.xmax, row.ymax], extent_source: d.extent_source || "declared", extent_flags: d.extent_flags || [],
    quality_score: row.score, passes_quality_bar: !!row.pass,
    standing: st && { ...st, ...(d.standing?.best_in_class ? { best_in_class: d.standing.best_in_class } : {}) },
    endpoints: (d.endpoints || []).map((e, i) => ({
      index: i, protocol: e.protocol, url: e.url.split("#")[0], layer: e.layer_name, capabilities: e.capabilities,
      ...(e.plan ? { plan: e.plan } : {}),
      browser_ready: e.cors, last_check: e.check, details: info(e), use: usage(e),
    })),
  };
}

// Name-like text fields of an ArcGIS layer, read from its description (cached by Cloudflare for a day).
const NAMEY = /name|title|label|number|ref|road|route|site|project|plant|mine|facility|nom|nombre|naam/i;
async function textFields(url) {
  try {
    const r = await fetch(`${url}?f=json`, { headers: { "user-agent": "AI-Living-World-Atlas-MCP/0.1" }, cf: { cacheTtl: 86400 }, signal: AbortSignal.timeout(10000) });
    const j = await r.json();
    return (j.fields || []).filter((f) => f.type === "esriFieldTypeString" && NAMEY.test(`${f.name} ${f.alias || ""}`)).map((f) => f.name).slice(0, 8);
  } catch { return []; }
}
const sqlText = (s) => String(s).replace(/'/g, "''").toUpperCase().slice(0, 80);

async function fetchFeatures(env, a) {
  const d = await details(env, a.id);
  if (!d) throw new Error(`No dataset with id ${a.id}`);
  if (await isSensitive(env, a.id)) throw new Error(`Not fetched. ${SENSITIVE_NOTE}`);
  const v = queryArea(a, 2);
  const limit = Math.min(a.limit || 100, 500);
  const eps = (d.endpoints || []).filter((e) => (e.capabilities || []).includes("query") && FEATURE_PREF.includes(e.protocol))
    .sort((x, y) => FEATURE_PREF.indexOf(x.protocol) - FEATURE_PREF.indexOf(y.protocol));
  if (!eps.length) throw new Error("This dataset has no endpoint that can return features. Use get_dataset for image or tile endpoints.");
  if (a.native !== true) return readEndpoints(d, a, v, limit, eps, false);
  // native-only inputs, checked before any read (12 Dec evening)
  const accept = acceptSet(a.accept_crs);
  const tol = a.native_tolerance;
  if (tol != null && !(typeof tol === "number" && tol > 0 && isFinite(tol)))
    throw new Error("native_tolerance must be a positive number, in the stored CRS's units");
  // native: every endpoint is tried in its stored CRS first; only if none can be read that way is WGS 84 returned,
  // and then the answer says so (native: false, native_reason). Never a silent fallback (Tobler, 12 Dec).
  // nat is truthy in native mode and carries the native-only inputs.
  try { return await readEndpoints(d, a, v, limit, eps, { accept, tol: tol ?? null }); }
  catch (err) {
    const why = String(err.message || err).replace(/^Couldn't fetch features: /, "");
    const { type, features, ...head } = await readEndpoints(d, a, v, limit, eps, false);
    return { ...head, native: false, native_reason: why, native_crs: "EPSG:4326", axis_order: "east-north",
      crs_basis: "transformed by the publisher", type, features };
  }
}

// Layer and collection descriptions, cached by Cloudflare for a day (the stored CRS doesn't change often).
async function describe(url) {
  const r = await fetch(url, { headers: { "user-agent": "AI-Living-World-Atlas-MCP/0.1" }, cf: { cacheTtl: 86400 }, signal: AbortSignal.timeout(10000) });
  if (!r.ok) throw new Error(`its description answered HTTP ${r.status}`);
  return r.json();
}

// The whole-layer count for an empty ArcGIS answer: one request, uncached (a server that sent nothing for a while
// shouldn't be remembered as empty), 15 s at most. Never throws: a failure is layer_count_error.
async function layerCount(layerUrl) {
  try {
    const r = await fetch(layerCountUrl(layerUrl), { headers: { "user-agent": "AI-Living-World-Atlas-MCP/0.1" },
      cf: { cacheTtl: 0 }, signal: AbortSignal.timeout(15000) });
    return readLayerCount(r.status, await r.text());
  } catch (err) {
    return readLayerCount(null, null, err.name === "TimeoutError" ? "the count request timed out after 15 s" : `the count request failed: ${err.message || err}`);
  }
}

// One pass over a dataset's feature endpoints, in WGS 84 as before or (nat) in each layer's stored CRS.
async function readEndpoints(d, a, v, limit, eps, nat) {
  const errors = [];
  for (const e of eps) {
    if (e.protocol === "geojson") {
      // A download-only dataset the atlas hosts as one GeoJSON file (e.g. GEM's trackers): filter it here.
      try {
        const res = await fileFeatures(e, d, a, v, limit);
        if (!nat) return res;
        // the copy holds WGS 84; it was converted when the atlas made it, and files.py records how (from 12 Dec)
        const src = res.source || {}, { type, features, ...head } = res;
        return { ...head, native: true, native_crs: "EPSG:4326", axis_order: "east-north", crs_basis: "stored",
          conversion: src.conversion || "not recorded",
          ...(src.simplify_deg != null ? { simplified_at_conversion_deg: src.simplify_deg } : {}),
          ...(src.coordinate_decimals != null ? { coordinate_decimals: src.coordinate_decimals } : {}), type, features };
      } catch (err) { errors.push(`geojson: ${String(err.message || err)}`); continue; }
    }
    if (e.protocol === "api") {
      // a curated endpoint read through GetFeatureInfo (featureInfoFeatures); any other "api" endpoint isn't features
      if (!info(e).feature_info) { errors.push("api: not a feature endpoint"); continue; }
      if (nat) { errors.push("feature-info: read through WMS GetFeatureInfo with a lon/lat box; natively the box would have to be given in the layer's CRS"); continue; }
      try { return await featureInfoFeatures(e, d, a, v, limit); }
      catch (err) { errors.push(`feature-info: ${err.name === "TimeoutError" ? `timed out after ${ARCGIS_WAIT_MS / 1000} s (a smaller area may answer)` : String(err.message || err)}`); continue; }
    }
    let url, alts = [], crs = null; // crs (native): what the answer must be in, and how we know
    const [x0, y0, x1, y1] = v.map((n) => n.toFixed(6));
    const isArc = e.protocol !== "wfs" && e.protocol !== "ogc-api-features";
    const scan = !!a.text && !isArc; // a name search the atlas does itself, page by page
    const ask = scan ? Math.max(TEXT_PAGE, limit) : limit;
    try {
      if (e.protocol === "wfs") {
        const fmt = (info(e).output_formats || []).find((x) => /json/i.test(x));
        if (!fmt) { errors.push("WFS offers GML only"); continue; }
        // The bbox must say it's in degrees: without a CRS, WFS reads it in the layer's own CRS (e.g. British
        // National Grid metres), so a lon/lat box lands off Cornwall and returns nothing. CRS84 keeps lon/lat order.
        const head = `${e.service_url}${sep(e.service_url)}service=WFS&request=GetFeature&typeName=${encodeURIComponent(wfsType(e))}&outputFormat=${encodeURIComponent(fmt)}&maxFeatures=${ask}`;
        const crs84 = "urn:ogc:def:crs:OGC:1.3:CRS84";
        if (nat) {
          // no srsName: the server answers in its default CRS (the feature type's DefaultCRS) and names it in the
          // GeoJSON's crs member; the box keeps its CRS84 suffix
          url = `${head}&version=1.1.0&bbox=${x0},${y0},${x1},${y1},${crs84}`;
        } else {
          url = `${head}&version=1.1.0&srsName=${crs84}&bbox=${x0},${y0},${x1},${y1},${crs84}`;
          alts = [`${head}&version=1.0.0&srsName=EPSG:4326&bbox=${x0},${y0},${x1},${y1},EPSG:4326`];
        }
      } else if (e.protocol === "ogc-api-features") {
        // OGC API Features (e.g. PDOK's api.pdok.nl): the url is the collection; bbox and geometry are in CRS84 by default,
        // so there is no axis-order or projection question. Text is filtered here, after the fetch.
        // info.query: a fixed filter the record needs (e.g. PDOK WKPB grondslag_code=WBA: one law's decisions out of many)
        const base = e.url.split("#")[0].replace(/\/$/, "");
        const q = info(e).query ? `&${info(e).query}` : "";
        url = `${base}/items?bbox=${x0},${y0},${x1},${y1}&limit=${ask}&f=json${q}`;
        if (nat) {
          // OGC API Features Part 2: the collection states storageCrs; asked for it, the server returns the stored
          // coordinates (in that CRS's own axis order). The bbox stays CRS84 (bbox-crs defaults to it).
          const meta = await describe(`${base}?f=json`);
          if (!meta.storageCrs) throw new Error("the collection states no storageCrs, so its stored CRS isn't known");
          const code = crsCode(meta.storageCrs);
          if (!code) throw new Error(`its storageCrs (${meta.storageCrs}) isn't an EPSG code`);
          const no = notAccepted(code, nat.accept);
          if (no) throw new Error(no);
          if (!/CRS84/i.test(meta.storageCrs)) url += `&crs=${encodeURIComponent(meta.storageCrs)}`;
          crs = { native_crs: code, crs_basis: "stored", want: meta.storageCrs,
            ...(meta.storageCrsCoordinateEpoch != null ? { coordinate_epoch: meta.storageCrsCoordinateEpoch } : {}) };
        }
      } else {
        let where = a.where || "1=1";
        if (a.text) {
          const fields = await textFields(e.url);
          if (fields.length) where = `(${where}) AND (${fields.map((f) => `UPPER(${f}) LIKE '%${sqlText(a.text)}%'`).join(" OR ")})`;
          else e._filterAfter = true;
        }
        const common = `${e.url}/query?where=${encodeURIComponent(where)}&geometry=${x0},${y0},${x1},${y1}&geometryType=esriGeometryEnvelope&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=*&resultRecordCount=${limit}&returnGeometry=${a.include_geometry === false ? "false" : "true"}`;
        if (nat) {
          // Esri JSON, not GeoJSON: it states the spatialReference it answered in. outSR = the stored CRS
          // (sourceSpatialReference; a map service's layers can be stored in another CRS than the map, e.g.
          // Victoria's bushfire areas: stored 7844, map 7899), else the layer's own. No maxAllowableOffset, no
          // geometryPrecision, no quantization: the stored coordinates as they are.
          const meta = await describe(`${e.url}?f=json`);
          const sr = meta.sourceSpatialReference || meta.extent?.spatialReference || meta.spatialReference;
          if (!sr || (!sr.wkid && !sr.latestWkid && !sr.wkt)) throw new Error("the layer doesn't state a spatial reference");
          const out = sr.wkid || sr.latestWkid ? String(sr.wkid || sr.latestWkid) : encodeURIComponent(JSON.stringify({ wkt: sr.wkt }));
          const no = notAccepted(epsgOf(sr.latestWkid) || epsgOf(sr.wkid), nat.accept, sr.latestWkid || sr.wkid);
          if (no) throw new Error(no);
          // native_tolerance: ArcGIS reads maxAllowableOffset in outSR's units, i.e. the stored CRS's own
          url = `${common}&outSR=${out}&f=json` + (nat.tol ? `&maxAllowableOffset=${nat.tol}` : "");
          const srOf = (s) => (s ? { wkid: s.wkid ?? null, latestWkid: s.latestWkid ?? null, ...(s.wkt ? { wkt: s.wkt } : {}) } : null);
          crs = { sr, crs_basis: meta.sourceSpatialReference ? "stored" : "service-default",
            source_spatial_reference: srOf(meta.sourceSpatialReference), layer_spatial_reference: srOf(meta.spatialReference || meta.extent?.spatialReference) };
        } else {
          const tol = ((v[2] - v[0]) / 1000).toPrecision(2);
          url = `${common}&outSR=4326&f=geojson&maxAllowableOffset=${tol}&geometryPrecision=6`;
        }
        // Layers that can't page (supportsPagination false, e.g. Historic Environment Scotland's) refuse any query with
        // resultRecordCount ("Pagination is not supported."); without it they return up to their maxRecordCount, which
        // we cut to the limit below.
        alts = [noPaging(url)];
      }
      // a page of 1,000 that the server refuses, or that is too big to parse: the old size, still read to the end
      if (scan && ask > limit) alts.push(url.replace(/([?&](?:maxFeatures|limit)=)\d+/, `$1${limit}`));
    } catch (err) {
      errors.push(`${e.protocol}: ${err.name === "TimeoutError" ? "its description timed out" : String(err.message || err)}`);
      continue;
    }
    try {
      let r, gj, used = url, contentCrs = null, firstBytes = 0;
      const started = Date.now();
      const geometry = a.include_geometry !== false;
      // One wait per endpoint, not per attempt: a WFS that times out on 1.1.0 won't answer 1.0.0 any faster, and two
      // 25 s waits made EMODnet Seabed Habitats' point layers fail after ~52 s (Tobler, 22 Nov). A timeout ends the
      // endpoint; other errors still try the alternative request.
      const wait = e.protocol === "wfs" ? WFS_WAIT_MS : ARCGIS_WAIT_MS;
      for (const u of [url, ...alts]) {
        used = u;
        r = await fetch(u, { headers: { "user-agent": "AI-Living-World-Atlas-MCP/0.1" }, signal: AbortSignal.timeout(wait) });
        if (!r.ok) continue;
        contentCrs = r.headers.get("content-crs");
        const t = await r.text();
        firstBytes = t.length;
        // too big to parse safely: say so (the alternative request would be the same size or bigger)
        if (t.length > ANSWER_CAP) { gj = { error: { message: tooBig(t.length, geometry) }, _tooBig: true }; if (scan) continue; break; }
        try { gj = JSON.parse(t); } catch { gj = { error: { message: t.trimStart().startsWith("<") ? "the server answered in XML (an exception report)" : "not JSON" } }; }
        if (!nat && Array.isArray(gj.features) && notDegrees(gj.features)) {
          // Some WFS servers (MapServer, e.g. PDOK) ignore the requested CRS and answer in their own projected CRS
          // (Dutch RD metres). Passing those on would put features in the wrong place: treat it as a failed attempt.
          gj = { error: { message: "the server answered in a projected CRS, not lon/lat degrees (it ignored the requested CRS)" } };
          continue;
        }
        if (Array.isArray(gj.features)) break;
      }
      // ArcGIS layers whose page is smaller than the limit (Natural England's Marine Conservation Zones: 3 a page)
      // say exceededTransferLimit: read the next pages in parallel, up to the limit.
      // Pages are read in batches of up to 8, and only while the publisher's bytes stay under PAGE_BUDGET.
      let pages = 1, pagesFailed = false, pagesStopped = null, usedBytes = firstBytes, repeated = 0;
      if (e.protocol !== "wfs" && Array.isArray(gj?.features) && used === url && gj.features.length && gj.features.length < limit
          && (gj.exceededTransferLimit || gj.properties?.exceededTransferLimit)) {
        const size = gj.features.length;
        const more = Math.min(Math.ceil((limit - size) / size), MAX_PAGES - 1);
        let next = 1;
        while (next <= more) {
          const n = pagesToRead(usedBytes / pages, usedBytes, more - next + 1);
          if (!n) { pagesStopped = bigNote(pages, usedBytes, geometry); break; }
          const got = await Promise.all(Array.from({ length: n }, (_, i) => fetch(`${used}&resultOffset=${(next + i) * size}`,
            { headers: { "user-agent": "AI-Living-World-Atlas-MCP/0.1" }, signal: AbortSignal.timeout(wait) })
            .then((x) => (x.ok ? x.text() : null))
            .then((t) => { if (t == null) return null; usedBytes += t.length; try { return JSON.parse(t); } catch { return null; } })
            .catch(() => null)));
          next += n;
          const m = mergePages(gj, got);
          pages += m.added; pagesFailed = m.failed; repeated += m.dropped;
          if (m.stop || gj.features.length >= limit) break;
        }
      }
      if (!r.ok && !gj) { errors.push(`${e.protocol}: HTTP ${r.status}`); continue; }
      if (!Array.isArray(gj.features) && !gj._tooBig && a.text && !e._filterAfter && isArc) {
        // The server refused the text filter (some don't allow UPPER or LIKE): fetch without it and filter here.
        e._filterAfter = true;
        const plain = used.replace(/where=[^&]*/, `where=${encodeURIComponent(a.where || "1=1")}`).replace(/resultRecordCount=\d+/, "resultRecordCount=2000");
        const r2 = await fetch(plain, { headers: { "user-agent": "AI-Living-World-Atlas-MCP/0.1" }, signal: AbortSignal.timeout(25000) });
        gj = r2.ok ? await r2.json() : {};
      }
      if (!Array.isArray(gj.features)) { errors.push(`${e.protocol}: ${gj.error?.message || "not GeoJSON"}`); continue; }
      let search = null; // the name search's own account: text_searched, text_total, text_note
      if (scan) {
        const match = hasText(String(a.text).toLowerCase()), total = statedTotal(gj);
        const asked = Number(used.match(/[?&](?:maxFeatures|limit)=(\d+)/)?.[1]) || ask;
        const seen = new Set(gj.features.map(featureKey).filter((k) => k != null));
        let read = gj.features.length, why = null, twice = 0;
        let next = nextTextPage(e.protocol, used, gj, read, read, asked);
        gj.features = gj.features.filter(match);
        while (next && gj.features.length < limit) {
          if (pages >= MAX_PAGES) { why = `stopped after ${pages} pages`; break; }
          if (usedBytes + usedBytes / pages > TEXT_BYTES) { why = `stopped after ${mb(usedBytes)} MB from the publisher`; break; }
          const left = TEXT_MS - (Date.now() - started);
          if (left < 1000) { why = `stopped after ${Math.round(TEXT_MS / 1000)} s`; break; }
          let g = null;
          try {
            const x = await fetch(next, { headers: { "user-agent": "AI-Living-World-Atlas-MCP/0.1" }, signal: AbortSignal.timeout(Math.min(wait, left)) });
            const t = x.ok ? await x.text() : "";
            usedBytes += t.length;
            if (t && t.length <= ANSWER_CAP) g = JSON.parse(t);
          } catch { /* said below */ }
          if (!Array.isArray(g?.features)) { why = "a page of the answer didn't come back"; break; }
          const fresh = g.features.filter((f) => { const k = featureKey(f); if (k == null) return true; if (seen.has(k)) return false; seen.add(k); return true; });
          if (g.features.length && !fresh.length) { why = "the publisher's server repeated a page instead of giving the next"; break; }
          pages++; read += g.features.length; twice += g.features.length - fresh.length;
          for (const f of fresh) if (match(f)) gj.features.push(f);
          next = nextTextPage(e.protocol, next, g, g.features.length, read, asked);
        }
        // pages that overlap may skip some too, as SNES's did (16 Dec), so that isn't "every feature checked"
        if (!why && !next && twice) why = `the publisher's pages overlapped (${twice} repeated)`;
        search = { text_searched: read - twice, ...(total != null ? { text_total: total } : {}),
          ...(why ? { text_note: `${why}, so not every feature in the area was checked for the text: there may be more. A smaller area may be read whole` } : {}) };
        gj._more = !!next || twice > 0; // features in the area nobody has looked at
      }
      let nativeOut = null;
      if (nat) {
        // what the answer is in, checked against what was asked for; anything unclear ends this endpoint
        if (isArc) {
          // an empty answer states no spatialReference (MCZs searched for "Lyme"): nothing to place, so take the one asked for
          const sr = crs.sr, got = gj.spatialReference || (gj.features.length ? null : sr);
          if (!got) throw new Error("the answer doesn't state its spatial reference");
          const same = (got.wkid && (got.wkid === sr.wkid || got.wkid === sr.latestWkid)) || (got.latestWkid && (got.latestWkid === sr.latestWkid || got.latestWkid === sr.wkid))
            || (!sr.wkid && !sr.latestWkid && got.wkt && got.wkt === sr.wkt);
          if (!same) throw new Error(`asked for its stored CRS (${sr.latestWkid || sr.wkid || "WKT"}) but it answered in ${got.latestWkid || got.wkid || "WKT"}`);
          gj.features = gj.features.map((f) => ({ type: "Feature", geometry: esriToGeoJSON(f.geometry), properties: f.attributes || {} }));
          const code = epsgOf(got.latestWkid) || epsgOf(got.wkid);
          nativeOut = { native_crs: code, esri_wkid: got.wkid ?? null, esri_latest_wkid: got.latestWkid ?? null,
            ...(got.wkt ? { wkt: got.wkt } : {}), crs_basis: crs.crs_basis,
            source_spatial_reference: crs.source_spatial_reference, layer_spatial_reference: crs.layer_spatial_reference,
            simplified: nat.tol ? { tolerance: nat.tol, units: "stored CRS", by: "publisher's server (ArcGIS maxAllowableOffset)" } : false };
          if (!code) {
            // no EPSG equivalent: give the service's own unit word where its CRS is the one returned
            const svc = await describe(`${e.service_url || e.url.replace(/\/\d+$/, "")}?f=json`).catch(() => null);
            const ssr = svc?.spatialReference;
            if (svc?.units && ssr && (ssr.wkid === got.wkid || ssr.latestWkid === got.latestWkid)) nativeOut.units = svc.units;
          }
        } else if (e.protocol === "ogc-api-features") {
          if (contentCrs && crsCode(contentCrs.replace(/[<>]/g, "")) !== crs.native_crs)
            throw new Error(`asked for its storageCrs (${crs.want}) but it answered in ${contentCrs}`);
          nativeOut = { native_crs: crs.native_crs, crs_basis: crs.crs_basis, ...(crs.coordinate_epoch != null ? { coordinate_epoch: crs.coordinate_epoch } : {}) };
        } else {
          const named = gj.crs?.properties?.name, rec = info(e).native_crs;
          const code = named ? crsCode(named) : rec || null;
          if (named && !code) throw new Error(`it answered in ${named}, which isn't an EPSG code`);
          if (!code) throw new Error("the WFS didn't say which CRS it answered in");
          nativeOut = { native_crs: code, crs_basis: "service-default" };
        }
        if (!isArc) {
          // WFS's stored CRS is only known from its answer, so accept_crs is checked here for it (and again, harmlessly, for OGC API)
          const no = notAccepted(nativeOut.native_crs, nat.accept);
          if (no) throw new Error(no);
          nativeOut.simplified = false;
          if (nat.tol) nativeOut.simplify_note = `native_tolerance not applied: ${e.protocol === "wfs" ? "WFS" : "OGC API Features"} can't simplify on the server, and the atlas doesn't simplify geometry itself`;
        }
        if (!isArc && looksNorthEast(gj.features, v)) { gj.features = gj.features.map((f) => ({ ...f, geometry: swapAxes(f.geometry) })); nativeOut.axis_swapped = true; }
      }
      let raw = gj.features;
      if (a.text && e._filterAfter) raw = raw.filter(hasText(String(a.text).toLowerCase()));
      // nothing sent for the box (and no error): how many the whole layer holds tells "none here" from "sent nothing"
      const count = isArc && gj.features.length === 0 ? await layerCount(e.url) : null;
      const feats = raw.slice(0, limit).map((f) => ({
        type: "Feature",
        geometry: a.include_geometry === false ? null : f.geometry,
        properties: Object.fromEntries(Object.entries(f.properties || {}).slice(0, 40)
          .map(([k, val]) => [k, typeof val === "string" && val.length > 300 ? val.slice(0, 300) + "…" : val])),
      }));
      return {
        dataset: a.id, endpoint: { protocol: e.protocol, url: e.url.split("#")[0] }, area: v.map((n) => +n.toFixed(5)),
        returned: feats.length, may_be_more: feats.length >= limit || repeated > 0 || !!gj._more || !!gj.exceededTransferLimit || !!gj.properties?.exceededTransferLimit,
        ...(pages > 1 ? { pages_read: pages } : {}),
        ...(pagesFailed ? { pages_note: "a page of the answer didn't come back, so there may be more" }
          : pagesStopped ? { pages_note: pagesStopped }
          : repeated ? { pages_note: `the publisher's pages overlapped (${repeated} repeated feature${repeated === 1 ? "" : "s"} left out), so its paging may skip some too: there may be more` } : {}),
        ...(repeated ? { pages_repeated: repeated } : {}),
        ...(search || {}),
        ...(count || {}),
        licence: d.licence || "not stated", ...(d.licence_note ? { licence_note: d.licence_note } : {}),
        ...(nativeOut ? { native: true, ...nativeOut, axis_order: "east-north" } : {}),
        type: "FeatureCollection", features: feats,
      };
    } catch (err) {
      errors.push(`${e.protocol}: ${err.name === "TimeoutError" ? `timed out after ${(e.protocol === "wfs" ? WFS_WAIT_MS : ARCGIS_WAIT_MS) / 1000} s (the publisher's server is slow for this request; a smaller area may answer)` : String(err.message || err)}`);
    }
  }
  throw new Error("Couldn't fetch features: " + errors.join("; "));
}

// A map service whose GetFeatureInfo returns whole features as GeoJSON, read with one request (9 Dec 2026).
// For the Environment Agency's Risk of Flooding from Surface Water: the current edition has no WFS and no national
// file, but its WMS answers GetFeatureInfo with every feature within `buffer` pixels of pixel i,j. So the area is
// asked for as one image, the centre pixel, and a buffer that reaches its corners. The layer answers only at
// 1:50,000 or closer, which in degrees (CRS:84) is under 0.000124 a pixel: info.feature_info.deg_per_px (0.0001).
// A 20 km box took 22 s, so the image is capped at max_px a side (1,500: about 10 km east-west in England); a wider
// area is read round its centre and the answer says so. The publisher's features are one multipolygon per class
// per 1 km square (25 to 250 KB each): 100 with shapes is about 8 MB.
async function featureInfoFeatures(e, d, a, v, limit) {
  const g = info(e).feature_info;
  const per = Math.min(Number(g.deg_per_px) || 0.0001, 0.00012), maxPx = g.max_px || 1500;
  const noGeom = a.include_geometry === false;
  const cx = (v[0] + v[2]) / 2, cy = (v[1] + v[3]) / 2;
  const hx = Math.min((v[2] - v[0]) / 2, (maxPx * per) / 2), hy = Math.min((v[3] - v[1]) / 2, (maxPx * per) / 2);
  const cut = hx < (v[2] - v[0]) / 2 - 1e-9 || hy < (v[3] - v[1]) / 2 - 1e-9;
  const box = [cx - hx, cy - hy, cx + hx, cy + hy];
  const odd = (n) => Math.max(3, Math.round(n) | 1); // an odd size has a centre pixel
  const w = odd((2 * hx) / per), h = odd((2 * hy) / per);
  const base = e.url.split("#")[0], layer = encodeURIComponent(g.layer);
  const url = `${base}${sep(base)}service=WMS&version=1.3.0&request=GetFeatureInfo&layers=${layer}&query_layers=${layer}&styles=&crs=CRS:84` +
    `&bbox=${box.map((n) => n.toFixed(6)).join(",")}&width=${w}&height=${h}&i=${(w - 1) / 2}&j=${(h - 1) / 2}&buffer=${(Math.max(w, h) + 1) / 2}` +
    `&feature_count=${limit + 1}&info_format=application/json` + (noGeom && g.properties ? `&propertyName=${encodeURIComponent(g.properties)}` : "");
  const ask = () => fetch(url, { headers: { "user-agent": "AI-Living-World-Atlas-MCP/0.1" }, signal: AbortSignal.timeout(ARCGIS_WAIT_MS) });
  let r = await ask();
  // the EA's platform answers 429 after a burst of large answers (seen 9 Dec after ~40 MB in 20 s): one more try
  if (r.status === 429) { await new Promise((ok) => setTimeout(ok, 3000)); r = await ask(); }
  if (!r.ok) throw new Error(r.status === 429 ? "HTTP 429 (the publisher is limiting requests; try again shortly)" : `HTTP ${r.status}`);
  const text = await r.text();
  let gj;
  try { gj = JSON.parse(text); } catch { throw new Error(text.trimStart().startsWith("<") ? "the server answered in XML (an exception report)" : "not JSON"); }
  if (!Array.isArray(gj.features)) throw new Error("no features array in the answer");
  if (!noGeom && notDegrees(gj.features)) throw new Error("the server answered in a projected CRS, not lon/lat degrees");
  const t = a.text ? String(a.text).toLowerCase() : "";
  const kept = t ? gj.features.filter((f) => Object.values(f.properties || {}).some((x) => typeof x === "string" && x.toLowerCase().includes(t))) : gj.features;
  return {
    dataset: a.id, endpoint: { protocol: e.protocol, url: base }, area: v.map((n) => +n.toFixed(5)),
    ...(cut ? { area_read: box.map((n) => +n.toFixed(5)), note: `The area is wider than this service can answer in one request: only its centre (area_read) was read. Ask for a smaller area.` } : {}),
    returned: Math.min(kept.length, limit), may_be_more: cut || gj.features.length > limit,
    licence: d.licence || "not stated", ...(d.licence_note ? { licence_note: d.licence_note } : {}),
    type: "FeatureCollection",
    features: kept.slice(0, limit).map((f) => ({ type: "Feature", id: f.id, geometry: noGeom ? null : f.geometry, properties: f.properties || {} })),
  };
}

// True if any of the first features has a coordinate outside lon/lat degree range (a projected CRS such as RD or BNG).
function notDegrees(features) {
  let bad = false;
  const walk = (c) => { if (bad || !Array.isArray(c)) return; if (typeof c[0] === "number") { if (Math.abs(c[0]) > 180.0001 || Math.abs(c[1]) > 90.0001) bad = true; } else c.forEach(walk); };
  for (const f of features.slice(0, 20)) walk(f?.geometry?.coordinates);
  return bad;
}

function featBbox(g) {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  const walk = (c) => { if (typeof c[0] === "number") { w = Math.min(w, c[0]); e = Math.max(e, c[0]); s = Math.min(s, c[1]); n = Math.max(n, c[1]); } else c.forEach(walk); };
  if (g && g.coordinates) walk(g.coordinates);
  return [w, s, e, n];
}

// Hosted files (atlas/files.py): files/<id>/index.json lists gzipped GeoJSON tiles with their extents; only tiles
// touching the area are read. A plain .geojson (the first layout) still works.
const MAX_TILES = 40;       // without text: the nearest tiles are enough to return a sample
const MAX_TILES_TEXT = 300; // with text: every tile in the area, or a name search misses (tiles are small and gzipped)
async function fileFeatures(e, d, a, v, limit) {
  const t = a.text ? String(a.text).toLowerCase() : "";
  const keep = (f) => {
    const b = featBbox(f.geometry);
    if (b[0] > v[2] || b[2] < v[0] || b[1] > v[3] || b[3] < v[1]) return false;
    return !t || Object.values(f.properties || {}).some((x) => typeof x === "string" && x.toLowerCase().includes(t));
  };
  let hits = [], source = null, partial = false;
  if (/index\.json$/.test(e.url)) {
    const r = await fetch(e.url, { cf: GOOD_ONLY, signal: AbortSignal.timeout(15000) });
    if (!r.ok) throw new Error(`index: HTTP ${r.status}`);
    const idx = await r.json();
    source = idx.atlas_source || null;
    const base = e.url.replace(/index\.json$/, "");
    const near = idx.tiles.filter((x) => !(x.bbox[0] > v[2] || x.bbox[2] < v[0] || x.bbox[1] > v[3] || x.bbox[3] < v[1]));
    const cap = t ? MAX_TILES_TEXT : MAX_TILES;
    if (near.length > cap) partial = true;
    // tiles in batches of 12 at a time: a world-wide text search reads ~200 small tiles (21 s one by one, cold)
    const todo = near.slice(0, cap);
    for (let i = 0; i < todo.length; i += 12) {
      const batch = todo.slice(i, i + 12);
      const got = await Promise.all(batch.map(async (tile) => (await readShard(`${base}${tile.key}.json.gz`))
        || (await readShard(`${base}${tile.key}.json.gz?retry=1`))));
      got.forEach((gj, j) => {
        if (!gj || !Array.isArray(gj.features)) throw new Error(`tile ${batch[j].key} unreadable`);
        for (const f of gj.features) if (keep(f)) hits.push(f);
      });
      if (hits.length >= limit * 4 && !t) { partial = partial || i + 12 < near.length; break; }
    }
  } else {
    const r = await fetch(e.url, { cf: GOOD_ONLY, signal: AbortSignal.timeout(25000) });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const gj = await r.json();
    if (!Array.isArray(gj.features)) throw new Error("not GeoJSON");
    source = gj.atlas_source || null;
    hits = gj.features.filter(keep);
  }
  const feats = hits.slice(0, limit).map((f) => ({
    type: "Feature", geometry: a.include_geometry === false ? null : f.geometry,
    properties: Object.fromEntries(Object.entries(f.properties || {}).slice(0, 40)
      .map(([k, val]) => [k, typeof val === "string" && val.length > 300 ? val.slice(0, 300) + "…" : val])),
  }));
  return {
    dataset: a.id, endpoint: { protocol: "geojson", url: e.url }, area: v.map((n) => +n.toFixed(5)),
    returned: feats.length, matched: hits.length, ...(partial ? { matched_is_partial: true } : {}),
    may_be_more: partial || hits.length > feats.length,
    licence: d.licence || "not stated", ...(d.licence_note ? { licence_note: d.licence_note } : {}), ...(source ? { source } : {}),
    ...(a.where ? { note: "where isn't supported for hosted files; use text" } : {}),
    type: "FeatureCollection", features: feats,
  };
}

const HANDLERS = {
  find_datasets: findDatasets,
  get_dataset: getDataset,
  fetch_features: fetchFeatures,
  lookup_layer: lookupLayer,
  vocabulary: async () => VOCAB,
};

/* ---------------- MCP JSON-RPC ---------------- */
async function rpc(env, msg) {
  const { id, method, params = {} } = msg;
  const ok = (result) => ({ jsonrpc: "2.0", id, result });
  const fail = (code, message) => ({ jsonrpc: "2.0", id, error: { code, message } });
  switch (method) {
    case "initialize": {
      const v = PROTOCOLS.includes(params.protocolVersion) ? params.protocolVersion : PROTOCOLS[0];
      return ok({
        protocolVersion: v, capabilities: { tools: {} }, serverInfo: SERVER,
        instructions: "An index of public map services (UK, Canada, Australia, NZ, US, plus global sources so far), ranked by how well each dataset's extent fits your area. " +
          "Typical flow: find_datasets for a place and concept, get_dataset for licence and endpoints, fetch_features for data. " +
          "lookup_layer finds the record for a service or layer address you already have. " +
          "Publisher text is quoted as published; themes and concepts marked 'ai' were assigned by a model from fixed lists.",
      });
    }
    case "ping": return ok({});
    case "tools/list": return ok({ tools: TOOLS });
    case "tools/call": {
      const h = HANDLERS[params.name];
      if (!h) return fail(-32602, `Unknown tool ${params.name}`);
      try {
        const result = await h(env, params.arguments || {});
        return ok({ content: [{ type: "text", text: JSON.stringify(result) }], structuredContent: result });
      } catch (err) {
        return ok({ content: [{ type: "text", text: String(err.message || err) }], isError: true });
      }
    }
    default:
      if (method && method.startsWith("notifications/")) return null;
      return fail(-32601, `Method not found: ${method}`);
  }
}

/* ---------------- reach (24 Dec) ---------------- */
// POST /reach {services: [{url, protocol}]}: can this Worker reach each service? Not an MCP tool and not for Tobler:
// it is the liveness sweep's second look (atlas/elsewhere.py). The sweep runs on GitHub's runners, and some hosts drop
// those addresses while serving everyone else, so before an endpoint retires on silence its host is asked once from
// here, the network Tobler's own requests leave from. Only addresses already in the atlas's register are fetched (the
// svc table), so the route can't be used to fetch anything else. One GET each, 20 s, body unread.
// reached: true when any HTTP answer came back from the service; false on no answer, or Cloudflare's own 52x for an
// origin it couldn't reach; null when the address isn't in the atlas. answers: true when that answer wasn't an error
// (a status under 400), which is what the sweep goes by: a host that refuses the runner and refuses us too is no better off.
const REACH_MAX = 20, REACH_WAIT_MS = 20000;
const OGC_SERVICE = { wms: "WMS", wfs: "WFS", wmts: "WMTS", wcs: "WCS" };
function reachUrl(service, protocol) {
  const p = String(protocol || "").toLowerCase();
  if (p.startsWith("arcgis-") || ARC_ANY.test(service)) return `${service}?f=json`;
  if (OGC_SERVICE[p]) return `${service}${service.includes("?") ? "&" : "?"}service=${OGC_SERVICE[p]}&request=GetCapabilities`;
  return service;
}
async function reachOne(env, item, fetcher = fetch) {
  const url = String(item?.url ?? item ?? "");
  const out = { url, reached: null };
  if (!/^https?:\/\//i.test(url)) return { ...out, note: "not an http address" };
  const known = await env.DB.prepare("SELECT skey FROM svc WHERE skey = ?").bind(await skeyOf(parseAddress(url)[0])).first();
  if (!known) return { ...out, note: "not in the atlas" };
  const t0 = Date.now();
  try {
    const r = await fetcher(reachUrl(url, item?.protocol), { headers: { "user-agent": "AI-Living-World-Atlas-MCP/0.1" },
      redirect: "follow", cf: { cacheTtl: 0 }, signal: AbortSignal.timeout(REACH_WAIT_MS) });
    try { await r.body?.cancel(); } catch { /* nothing to cancel */ }
    return { ...out, reached: !(r.status >= 520 && r.status <= 530), answers: r.status >= 200 && r.status < 400, status: r.status, ms: Date.now() - t0 };
  } catch (e) {
    return { ...out, reached: false, answers: false, error: String(e?.name || e).slice(0, 60), ms: Date.now() - t0 };
  }
}
async function reach(env, body, fetcher = fetch) {
  const list = Array.isArray(body?.services) ? body.services.slice(0, REACH_MAX) : [];
  return { results: await Promise.all(list.map((x) => reachOne(env, x, fetcher))), asked: list.length, max: REACH_MAX };
}

/* ---------------- entry ---------------- */
export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors() });
    const url = new URL(req.url);
    if (url.pathname === "/" && req.method === "GET")
      return json({ name: SERVER.name, mcp_endpoint: "/mcp", auth: "Bearer key required" });
    if (url.pathname === "/reach") {
      if (!authorised(req, env)) return json({ error: "unauthorised" }, 401, { "www-authenticate": "Bearer" });
      if (req.method !== "POST") return json({ error: "method not allowed" }, 405);
      let body;
      try { body = await req.json(); } catch { return json({ error: "body must be JSON" }, 400); }
      return json(await reach(env, body));
    }
    if (url.pathname !== "/mcp") return json({ error: "not found" }, 404);
    if (!authorised(req, env)) return json({ error: "unauthorised" }, 401, { "www-authenticate": "Bearer" });
    if (req.method === "GET") return new Response("Server-sent events are not used by this server.", { status: 405, headers: cors() });
    if (req.method !== "POST") return json({ error: "method not allowed" }, 405);
    // which copy of the detail shards answered, as a response header (x-atlas-details) for the live checks
    const trace = new Set();
    env = { ...env, TRACE: trace };
    const withTrace = (r) => { if (trace.size) r.headers.set("x-atlas-details", [...trace].join(",")); return r; };
    let body;
    try { body = await req.json(); } catch { return json({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }, 400); }
    if (Array.isArray(body)) {
      const out = (await Promise.all(body.map((m) => rpc(env, m)))).filter(Boolean);
      return out.length ? withTrace(json(out)) : new Response(null, { status: 202, headers: cors() });
    }
    const res = await rpc(env, body);
    return res ? withTrace(json(res)) : new Response(null, { status: 202, headers: cors() });
  },
};
