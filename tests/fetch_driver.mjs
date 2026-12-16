// Runs the Worker's own readEndpoints (worker/src/index.js, whole) against a fake publisher, for tests/test_fetch_answer.py.
// Each case: {d, a, limit, eps, nat, routes}; routes are tried in order, the first whose `match` is in the URL answers.
// A route: {match, status, body} or {match, status, page: {features, pad, more}} (a GeoJSON page of `features`
// features, each carrying `pad` characters, saying exceededTransferLimit when `more`), or {match, throws: "TimeoutError"}.
// The answer per case: {result} or {error}, plus `seen` (the URLs asked, in order).
import { readFileSync } from "node:fs";
let src = readFileSync(new URL("../worker/src/index.js", import.meta.url), "utf8");
const vocab = JSON.parse(readFileSync(new URL("../worker/src/vocab.json", import.meta.url), "utf8"));
const areas = JSON.parse(readFileSync(new URL("../worker/src/country_areas.json", import.meta.url), "utf8"));
src = src.replace(/^import VOCAB from .*$/m, "const VOCAB = __vocab;").replace(/^import AREAS from .*$/m, "const AREAS = __areas;")
  .replace(/^export default \{/m, "const __worker = {");
const { readEndpoints } = new Function("__vocab", "__areas", src + "\nreturn { readEndpoints };")(vocab, areas);

function page({ features, pad = 0, more = false, start = 0 }) {
  return JSON.stringify({ type: "FeatureCollection",
    features: Array.from({ length: features }, (_, i) => ({ type: "Feature", geometry: { type: "Point", coordinates: [146.5, -38.2] },
      properties: { i: start + i, pad: "x".repeat(pad) } })),
    ...(more ? { exceededTransferLimit: true } : {}) });
}

const out = [];
for (const c of JSON.parse(readFileSync(0, "utf8"))) {
  const seen = [];
  globalThis.fetch = async (url) => {
    seen.push(url);
    const r = c.routes.find((x) => url.includes(x.match));
    if (!r) return new Response("no route", { status: 404 });
    if (r.throws) { const e = new Error("boom"); e.name = r.throws; throw e; }
    const off = +(url.match(/resultOffset=(\d+)/)?.[1] || 0);
    const body = r.page ? page({ ...r.page, start: off }) : typeof r.body === "string" ? r.body : JSON.stringify(r.body);
    return new Response(body, { status: r.status || 200 });
  };
  try {
    const res = await readEndpoints(c.d, c.a, c.v || [146.3, -38.35, 146.7, -38.1], c.limit, c.eps, c.nat || false);
    out.push({ result: { ...res, features: res.features.map((f) => f.properties.i) }, seen });
  } catch (e) {
    out.push({ error: String(e.message || e), seen });
  }
}
console.log(JSON.stringify(out));
