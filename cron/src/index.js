// atlas-cron's entry point: only the default export here (the schedule and dispatch code is in schedule.js, which
// tests/test_cron.py runs in node).
import { runDue } from "./schedule.js";

export default {
  async scheduled(event, env, ctx) {
    if (!env.GITHUB_TOKEN) { console.error("atlas-cron: no GITHUB_TOKEN secret; nothing dispatched"); return; }
    const results = await runDue(env, event.scheduledTime);
    for (const r of results) (r.ok ? console.log : console.error)(`atlas-cron ${new Date(event.scheduledTime).toISOString()}`, JSON.stringify(r));
    if (results.some((r) => !r.ok)) throw new Error("atlas-cron: a dispatch failed (see the log line above)");
  },
};
