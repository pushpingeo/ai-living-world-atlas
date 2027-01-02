// Runs the Worker's own find_datasets (worker/src/index.js, read from the source, not copied) against a SQLite file
// standing in for D1. Used by tests/test_standing_rank.py and tests/ranking/local.py.
//   node find_driver.mjs   stdin: {db: "<sqlite file>", calls: {name: arguments}, worker?: "<index.js>"}   stdout: {name: answer | {error}}
// With tool: "fetch" (and details), the calls go to fetch_features.
// With details: {<dataset id>: detail record}, the calls go to get_dataset instead, those records standing in for R2's shards.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
process.removeAllListeners("warning");
const { DatabaseSync } = await import("node:sqlite");
const input = JSON.parse(readFileSync(0, "utf8"));
const here = join(dirname(fileURLToPath(import.meta.url)), "../worker/src");
const src = readFileSync(input.worker || join(here, "index.js"), "utf8").replace(/^import .*$/gm, "").replace("export default {", "const _worker = {");
const read = (f) => JSON.parse(readFileSync(join(here, f), "utf8"));
const { findDatasets, getDataset, fetchFeatures } = new Function("VOCAB", "AREAS", src + "\nreturn { findDatasets, getDataset, fetchFeatures };")(read("vocab.json"), read("country_areas.json"));
const db = new DatabaseSync(input.db, { readOnly: true });
const DB = {
  prepare(sql) {
    let args = [];
    const st = {
      bind(...xs) { args = xs; return st; },
      async first() { return db.prepare(sql).get(...args) ?? null; },
      async all() { return { results: db.prepare(sql).all(...args), meta: {} }; },
    };
    return st;
  },
};
const shards = {};
for (const [id, d] of Object.entries(input.details || {})) (shards[id.slice(0, 3)] ??= {})[id] = d;
const obj = (x) => ({ text: async () => JSON.stringify(x), arrayBuffer: async () => new TextEncoder().encode(JSON.stringify(x)).buffer });
const DATA = { async get(key) {
  if (key === "details/current.json") return obj({ dz: Object.fromEntries(Object.keys(shards).map((k) => [k, "0"])) });
  return obj(shards[key.split("/").pop().split(".")[0]]);
} };
const run = input.tool === "fetch" ? (a) => fetchFeatures({ DB, DATA }, a) : input.details ? (a) => getDataset({ DB, DATA }, a) : (a) => findDatasets({ DB }, a);
const out = {};
for (const [name, a] of Object.entries(input.calls)) {
  try { out[name] = await run(a); } catch (e) { out[name] = { error: String(e.message || e) }; }
}
console.log(JSON.stringify(out));
