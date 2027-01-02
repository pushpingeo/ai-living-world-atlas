// atlas-cron: the atlas's schedules, run from Cloudflare instead of GitHub's own cron (15 Dec 2026).
// Fires at :23 every hour (wrangler.toml) and dispatches each workflow due in that hour (UTC) through GitHub's
// workflow_dispatch API, with the token in the GITHUB_TOKEN secret (fine-grained: this repo, Actions read and write).
// The workflows decide what a scheduled run does from their `scheduled` input; dispatching twice is harmless for the
// sweep (it stops if today's is done), which is why it has three slots here and a backup slot on GitHub.
// Missed runs show elsewhere: the sweep's dead man's switch and capacity note; watch.py's file, refresh and OSM ages.

// One line per slot: when (UTC hour, day of month, month, weekday 0=Sun; null = any), workflow file, inputs.
export const SCHEDULE = [
  { hour: 3, workflow: "sweep.yml", inputs: { scheduled: "cloudflare 03:23" } },
  { hour: 9, workflow: "sweep.yml", inputs: { scheduled: "cloudflare 09:23" } },
  { hour: 15, workflow: "sweep.yml", inputs: { scheduled: "cloudflare 15:23" } },
  // the live MCP check once a day, after the night's publish (it also runs after every deploy-mcp): phase 0's gate
  { hour: 11, workflow: "mcp-check.yml", inputs: { scheduled: "cloudflare 11:23" } },
  // ArcGIS Online views (standing step 1): a capped number of searches a day, clear of the night's sweep and publish
  { hour: 13, workflow: "views.yml", inputs: { scheduled: "cloudflare 13:23" } },
  // what known publishers have put out that the atlas hasn't got (atlas/discover.py): a dry run, Saturdays, until Rob decides
  { hour: 17, weekday: 6, workflow: "discover.yml", inputs: { scheduled: "cloudflare Saturday 17:23" } },
  { hour: 4, day: 3, workflow: "files.yml", inputs: { scheduled: "monthly" } },
  { hour: 6, day: 15, months: [2, 5, 8, 11], workflow: "curated-refresh.yml", inputs: {} },
  // osm.yml maps these strings (its old GitHub crons) to a market: keep them in step with its "Which market" step
  { hour: 5, day: 1, months: [2, 5, 8, 11], workflow: "osm.yml", inputs: { scheduled: "41 5 1 2,5,8,11 *" } },
  { hour: 5, day: 2, months: [2, 5, 8, 11], workflow: "osm.yml", inputs: { scheduled: "41 5 2 2,5,8,11 *" } },
  { hour: 5, day: 3, months: [2, 5, 8, 11], workflow: "osm.yml", inputs: { scheduled: "41 5 3 2,5,8,11 *" } },
  { hour: 5, day: 4, months: [2, 5, 8, 11], workflow: "osm.yml", inputs: { scheduled: "41 5 4 2,5,8,11 *" } },
];

export function due(when, schedule = SCHEDULE) {
  const d = new Date(when);
  return schedule.filter((s) =>
    s.hour === d.getUTCHours() &&
    (s.day == null || s.day === d.getUTCDate()) &&
    (s.months == null || s.months.includes(d.getUTCMonth() + 1)) &&
    (s.weekday == null || s.weekday === d.getUTCDay()));
}

async function dispatch(env, s, fetchImpl = fetch) {
  const url = `https://api.github.com/repos/${env.REPO}/actions/workflows/${s.workflow}/dispatches`;
  const body = JSON.stringify({ ref: "main", inputs: s.inputs });
  let last = "";
  for (let i = 0; i < 3; i++) {
    try {
      const r = await fetchImpl(url, {
        method: "POST", body,
        headers: {
          authorization: `Bearer ${env.GITHUB_TOKEN}`, accept: "application/vnd.github+json",
          "x-github-api-version": "2022-11-28", "user-agent": "atlas-cron", "content-type": "application/json",
        },
      });
      if (r.status === 204) return { workflow: s.workflow, ok: true };
      last = `HTTP ${r.status}: ${(await r.text()).slice(0, 200)}`;
      if (r.status === 401 || r.status === 403 || r.status === 404 || r.status === 422) break; // won't get better
    } catch (e) { last = e.message; }
    await new Promise((res) => setTimeout(res, 5000 * (i + 1)));
  }
  return { workflow: s.workflow, ok: false, error: last };
}

export async function runDue(env, when, fetchImpl = fetch) {
  const out = [];
  for (const s of due(when)) out.push({ ...(await dispatch(env, s, fetchImpl)), inputs: s.inputs });
  return out;
}

