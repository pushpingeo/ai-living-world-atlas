// Runs the Worker's lookup block (worker/src/index.js, between the "lookup by address" and "tools" headings) for
// tests/test_identity.py and tests/test_lookup.py. Read from the source, not copied, so the tests exercise what is deployed.
//   node lookup_driver.mjs parse   stdin: [url, ...]                        stdout: [[service, layer, skey], ...]
//   node lookup_driver.mjs lookup  stdin: {db: "<sqlite file>", calls: [{url, layer?, title?}, ...]}
//                                  stdout: [{value} | {error}, ...]   (D1 stood in for by node:sqlite)
import { readFileSync } from "node:fs";
const src = readFileSync(new URL("../worker/src/index.js", import.meta.url), "utf8");
const a = src.indexOf("/* ---------------- lookup by address"), b = src.indexOf("/* ---------------- tools");
if (a < 0 || b < a) { console.error("the lookup block's headings have moved in worker/src/index.js"); process.exit(2); }
const fns = new Function(src.slice(a, b) + "\nreturn { parseAddress, skeyOf, lookupLayer };")();
const input = JSON.parse(readFileSync(0, "utf8"));
const mode = process.argv[2];
if (mode === "parse") {
  const out = [];
  for (const u of input) { const [s, l] = fns.parseAddress(u); out.push([s, l, await fns.skeyOf(s)]); }
  console.log(JSON.stringify(out));
} else if (mode === "lookup") {
  process.removeAllListeners("warning");
  const { DatabaseSync } = await import("node:sqlite");
  const db = new DatabaseSync(input.db);
  const reads = [];
  const DB = {
    prepare(sql) {
      let args = [];
      const st = {
        bind(...xs) { args = xs; return st; },
        async first() { reads.push(sql); return db.prepare(sql).get(...args) ?? null; },
        async all() { reads.push(sql); return { results: db.prepare(sql).all(...args), meta: {} }; },
      };
      return st;
    },
  };
  const out = [];
  for (const c of input.calls) {
    reads.length = 0;
    try { out.push({ value: await fns.lookupLayer({ DB }, c), queries: reads.length }); }
    catch (e) { out.push({ error: String(e.message || e) }); }
  }
  console.log(JSON.stringify(out));
} else { console.error("mode: parse | lookup"); process.exit(2); }
