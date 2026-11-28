// Runs the Worker's own spatial-index code (the block of worker/src/index.js between the "spatial index" and "tools"
// headings) on cases from stdin, for tests/test_cells.py. The block is read from the source, not copied, so the test
// exercises what is deployed.
import { readFileSync } from "node:fs";
const src = readFileSync(new URL("../worker/src/index.js", import.meta.url), "utf8");
const a = src.indexOf("/* ---------------- spatial index"), b = src.indexOf("/* ---------------- tools");
if (a < 0 || b < a) { console.error("the spatial index block's headings have moved in worker/src/index.js"); process.exit(2); }
const fns = new Function(src.slice(a, b) + "\nreturn { cellLevel, cellsAt, cellSelect };")();
const cases = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify(cases.map((c) => {
  const lv = fns.cellLevel(...c.ds);
  return { level: lv, cells: fns.cellsAt(c.ds, lv), sql: fns.cellSelect(c.area, [c.home], c.concept || null) };
})));
