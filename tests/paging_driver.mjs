// Runs the Worker's mergePages (the block of worker/src/index.js between the "paging" and "tools" headings) on cases
// from stdin, for tests/test_paging.py. Read from the source, so the test exercises what is deployed.
// Each case: {gj, got}; the answer per case is {result, gj} after merging.
import { readFileSync } from "node:fs";
const src = readFileSync(new URL("../worker/src/index.js", import.meta.url), "utf8");
const a = src.indexOf("/* ---------------- paging"), b = src.indexOf("/* ---------------- tools");
if (a < 0 || b < a) { console.error("the paging block's headings have moved in worker/src/index.js"); process.exit(2); }
const { mergePages } = new Function(src.slice(a, b) + "\nreturn { mergePages };")();
const cases = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify(cases.map(({ gj, got }) => ({ result: mergePages(gj, got), gj }))));
