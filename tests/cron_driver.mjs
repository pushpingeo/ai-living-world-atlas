// Runs cron/src/schedule.js's due() and runDue() for tests/test_cron.py. stdin: {call, when, responses?}
import { readFileSync } from "node:fs";
const mod = await import(new URL("../cron/src/schedule.js", import.meta.url));
const c = JSON.parse(readFileSync(0, "utf8"));
if (c.call === "due") console.log(JSON.stringify(mod.due(c.when).map((s) => [s.workflow, s.inputs])));
else {
  const sent = [], list = [...(c.responses || [])];
  const fake = async (url, opts) => { sent.push({ url, body: JSON.parse(opts.body), auth: opts.headers.authorization });
    const a = list.length > 1 ? list.shift() : list[0]; return new Response(a.body ?? null, { status: a.status }); };
  globalThis.setTimeout = (f) => f();
  const out = await mod.runDue({ REPO: "o/r", GITHUB_TOKEN: "t" }, c.when, fake);
  console.log(JSON.stringify({ out, sent }));
}
