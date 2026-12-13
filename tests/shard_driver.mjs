// Runs the Worker's readShard/details (the block of worker/src/index.js from GOOD_ONLY to `const info =`) against a
// fake fetch, for tests/test_read_shard.py. Read from the source, so the test exercises what is deployed.
// stdin: [{call: "readShard"|"details", arg, responses: {url-prefix: [answer, answer, ...]}}]; each answer is
// {status, body} (body text) or {status, gz: text} (gzipped) or {throw: message}. Answers for a url are used in order.
// Output per case: {value} or {error}, plus the urls fetched and whether each asked for no-store.
import { readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
const src = readFileSync(new URL("../worker/src/index.js", import.meta.url), "utf8");
const a = src.indexOf("const GOOD_ONLY"), b = src.indexOf("const info = ");
if (a < 0 || b < a) { console.error("readShard's block has moved in worker/src/index.js"); process.exit(2); }
const sep = (u) => (u.includes("?") ? "&" : "?");
const cases = JSON.parse(readFileSync(0, "utf8"));
const out = [];
for (const c of cases) {
  const seen = [], used = {};
  const fetch = async (url, opts = {}) => {
    seen.push({ url: url.replace(/fresh=\d+/, "fresh=N"), noStore: opts.cache === "no-store" });
    const key = Object.keys(c.responses).sort((x, y) => y.length - x.length).find((k) => url.startsWith(k));
    const list = c.responses[key] || [{ status: 404, body: "" }];
    const i = used[key] = (used[key] ?? -1) + 1;
    const ans = list[Math.min(i, list.length - 1)];
    if (ans.throw) throw new Error(ans.throw);
    const body = ans.gz !== undefined ? gzipSync(Buffer.from(ans.gz)) : Buffer.from(ans.body ?? "");
    return new Response(ans.status === 204 ? null : body, { status: ans.status });
  };
  const fns = new Function("fetch", "sep", src.slice(a, b) + "\nreturn { readShard, details };")(fetch, sep);
  try {
    const value = c.call === "details"
      ? await fns.details({ DATA_BASE: "https://x/data/" }, c.arg)
      : await fns.readShard(c.arg);
    out.push({ value, seen });
  } catch (e) {
    out.push({ error: e.message, seen });
  }
}
console.log(JSON.stringify(out));
