// Runs the Worker's native-CRS helpers (the block of worker/src/index.js between the "native crs" and "tools"
// headings) on cases from stdin, for tests/test_native_fetch.py. Read from the source, so the test exercises what is
// deployed. Each case: {fn, args}; the answer is the list of results.
import { readFileSync } from "node:fs";
const src = readFileSync(new URL("../worker/src/index.js", import.meta.url), "utf8");
const a = src.indexOf("/* ---------------- native crs"), b = src.indexOf("/* ---------------- tools");
if (a < 0 || b < a) { console.error("the native crs block's headings have moved in worker/src/index.js"); process.exit(2); }
const fns = new Function(src.slice(a, b) + "\nreturn { epsgOf, crsCode, esriToGeoJSON, looksNorthEast, swapAxes, acceptSet: (l) => { try { const s = acceptSet(l); return s ? [...s].sort() : null; } catch (e) { return { error: e.message }; } }, notAccepted: (code, list, id) => notAccepted(code, list ? new Set(list) : null, id) };")();
const cases = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify(cases.map((c) => fns[c.fn](...c.args) ?? null)));
