// Runs the Worker's own find_datasets (worker/src/index.js, read from the source, not copied) against a SQLite file
// standing in for D1. Used by tests/test_standing_rank.py and tests/ranking/local.py.
//   node find_driver.mjs   stdin: {db: "<sqlite file>", calls: {name: arguments}, worker?: "<index.js>"}   stdout: {name: answer | {error}}
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
process.removeAllListeners("warning");
const { DatabaseSync } = await import("node:sqlite");
const input = JSON.parse(readFileSync(0, "utf8"));
const here = join(dirname(fileURLToPath(import.meta.url)), "../worker/src");
const src = readFileSync(input.worker || join(here, "index.js"), "utf8").replace(/^import .*$/gm, "").replace("export default {", "const _worker = {");
const read = (f) => JSON.parse(readFileSync(join(here, f), "utf8"));
const { findDatasets } = new Function("VOCAB", "AREAS", src + "\nreturn { findDatasets };")(read("vocab.json"), read("country_areas.json"));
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
const out = {};
for (const [name, a] of Object.entries(input.calls)) {
  try { out[name] = await findDatasets({ DB }, a); } catch (e) { out[name] = { error: String(e.message || e) }; }
}
console.log(JSON.stringify(out));
