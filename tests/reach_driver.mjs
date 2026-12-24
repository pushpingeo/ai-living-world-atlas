// Runs the Worker's reach block (worker/src/index.js, "reach" to "entry") with the address parsing it relies on, for
// tests/test_reach.py. Read from the source, not copied. stdin: {known: [service url, ...], services: [...],
// answers: {"<host>": status | "throw"}}  stdout: what POST /reach would return, and the URLs fetched.
import { readFileSync } from "node:fs";
const src = readFileSync(new URL("../worker/src/index.js", import.meta.url), "utf8");
const cut = (from, to) => { const a = src.indexOf(from), b = src.indexOf(to); if (a < 0 || b < a) { console.error(`headings moved: ${from}`); process.exit(2); } return src.slice(a, b); };
const fns = new Function(cut("/* ---------------- lookup by address", "/* ---------------- tools") + cut("/* ---------------- reach", "/* ---------------- entry")
  + "\nreturn { parseAddress, skeyOf, reach, reachUrl };")();
const input = JSON.parse(readFileSync(0, "utf8"));
const known = new Set();
for (const u of input.known) known.add(await fns.skeyOf(fns.parseAddress(u)[0]));
const env = { DB: { prepare: () => ({ bind: (k) => ({ first: async () => (known.has(k) ? { skey: k } : null) }) }) } };
const fetched = [];
const fetcher = async (url) => {
  fetched.push(url);
  const a = input.answers[new URL(url).host];
  if (a === "throw" || a === undefined) { const e = new Error("no answer"); e.name = "TimeoutError"; throw e; }
  return { status: a, body: { cancel: async () => {} } };
};
const out = await fns.reach(env, { services: input.services }, fetcher);
console.log(JSON.stringify({ out, fetched }));
