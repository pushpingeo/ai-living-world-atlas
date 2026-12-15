// Runs the Worker's readShard/details (the block of worker/src/index.js from GOOD_ONLY to `const info =`) against a
// fake fetch, for tests/test_read_shard.py. Read from the source, so the test exercises what is deployed.
// stdin: [{call: "readShard"|"details", arg, responses: {url-prefix: [answer, answer, ...]}}]; each answer is
// {status, body} (body text) or {status, gz: text} (gzipped) or {throw: message}. Answers for a url are used in order.
// A case may add r2: {key: answer} for the Worker's R2 binding (DATA): answer {body} or {gz} or {throw}; a key not
// listed is missing. "details/current.json" given as {json: {...}} is the manifest. r2Seen lists the keys read.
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
  const r2Seen = [];
  const DATA = c.r2 && {
    get: async (key) => {
      r2Seen.push(key);
      const ans = c.r2[key];
      if (!ans) return null;
      if (ans.throw) throw new Error(ans.throw);
      const body = ans.json !== undefined ? Buffer.from(JSON.stringify(ans.json))
        : ans.gz !== undefined ? gzipSync(Buffer.from(ans.gz)) : Buffer.from(ans.body ?? "");
      const ab = body.buffer.slice(body.byteOffset, body.byteOffset + body.length);
      return { text: async () => body.toString("utf8"), arrayBuffer: async () => ab };
    },
  };
  const fns = new Function("fetch", "sep", src.slice(a, b) + "\nreturn { readShard, details };")(fetch, sep);
  try {
    const env = { DATA_BASE: "https://x/data/", DATA };
    const value = c.call === "details2"
      ? [await fns.details(env, c.arg[0]), await fns.details(env, c.arg[1])]
      : c.call === "details"
      ? await fns.details({ DATA_BASE: "https://x/data/", DATA }, c.arg)
      : await fns.readShard(c.arg);
    out.push({ value, seen, r2Seen });
  } catch (e) {
    out.push({ error: e.message, seen, r2Seen });
  }
}
console.log(JSON.stringify(out));
