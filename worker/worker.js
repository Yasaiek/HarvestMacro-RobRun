// Statystyki Orbka i Loorka: aktywni użytkownicy i średnie zużycie CPU/RAM.
// Programy wysyłają co 15 minut anonimowy "ping" (losowy identyfikator instalacji, wersja, CPU, RAM),
// strony pobierają podsumowanie. Żadnych nazw, adresów IP ani kont – IP nie jest zapisywane.
//
//   POST /ping   {"app":"orbek"|"loorek","id":"<32 hex>","v":"0.3.6","cpu":0.4,"ram":61,"ramPct":0.4}
//   GET  /stats?app=orbek  ->  {"active":12,"cpu":0.6,"ram":58,"ramPct":0.4,"total":40,"at":...}

//
// Harvest Macro ("app":"harvest") liczy się osobno, bo ma też stoły: numer jest losowany przy każdym uruchomieniu
// programu, a wpis znika sam po 25 minutach ciszy.
//   POST /ping   {"app":"harvest","id":"<32 hex>","v":"1.5.0","run":true,"tables":6,"done":12,"cpu":1,"ram":180,"ramPct":1}
//   GET  /stats?app=harvest  ->  {"active":5,"running":4,"tables":21,"done":900,"cpu":1,"ram":180,"ramPct":1,"at":...}

const APPS = new Set(["orbek", "loorek"]);
const HARVEST_MS = 25 * 60 * 1000;  // program pisze co 10 minut i przy starcie/zatrzymaniu
const HARVEST_NEW_DAY = 40;         // uruchomień z jednego adresu na dobę
const ACTIVE_MS = 20 * 60 * 1000;   // aktywny = ping w ostatnich 20 minutach
const KEEP_DAYS = 30;               // starsze wpisy znikają
const MIN_GAP_MS = 5 * 60 * 1000;   // częściej z jednej instalacji – ignorowane
const NEW_PER_IP_DAY = 5;           // nowych instalacji z jednego adresu na dobę (przeciw nabijaniu licznika)

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
};
const json = (v, status = 200, extra = {}) =>
  new Response(JSON.stringify(v), { status, headers: { "Content-Type": "application/json", ...cors, ...extra } });

async function sha(text) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

const num = (v, lo, hi) => { const n = Number(v); return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : null; };

const cut = (v, hi) => Math.floor(num(v, 0, hi) || 0);

async function harvestStats(env) {
  const now = Date.now(), r = (v, d) => (v == null ? 0 : Math.round(v * 10 ** d) / 10 ** d);
  const [a, t] = await env.DB.batch([
    env.DB.prepare("SELECT COUNT(*) AS n, SUM(run) AS run, SUM(tables) AS tables, AVG(NULLIF(cpu, 0)) AS cpu, AVG(NULLIF(ram, 0)) AS ram, AVG(NULLIF(ram_pct, 0)) AS pct FROM harvest WHERE at > ?1").bind(now - HARVEST_MS),
    env.DB.prepare("SELECT n FROM totals WHERE k = 'harvest_done'"),
  ]);
  const x = a.results[0] || {};
  return { app: "harvest", active: x.n || 0, running: x.run || 0, tables: x.tables || 0, done: (t.results[0] || {}).n || 0, cpu: r(x.cpu, 2), ram: r(x.ram, 0), ramPct: r(x.pct, 2), at: now };
}

async function harvestPing(b, id, ip, env) {
  const now = Date.now(), last = await env.DB.prepare("SELECT at FROM harvest WHERE id = ?1").bind(id).first();
  if (!last) {
    const day = Math.floor(now / 864e5), h = await sha("harvest|" + ip + "|" + day + "|" + (env.SALT || "orbek"));
    const row = await env.DB.prepare("SELECT n FROM newids WHERE h = ?1").bind(h).first();
    if (row && row.n >= HARVEST_NEW_DAY) return json({ ok: false, err: "too many" }, 429);
    await env.DB.prepare("INSERT INTO newids (h, n, day) VALUES (?1, 1, ?2) ON CONFLICT(h) DO UPDATE SET n = n + 1").bind(h, day).run();
  }
  const run = b.run === true ? 1 : 0, min = last ? (now - last.at) / 60000 : 5;
  const done = Math.min(cut(b.done, 200), Math.ceil(min * 3) + 6); // stół jest gotowy najwyżej co 40 minut
  const q = [env.DB.prepare(
    `INSERT INTO harvest (id, v, run, tables, cpu, ram, ram_pct, at) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8)
     ON CONFLICT(id) DO UPDATE SET v = ?2, run = ?3, tables = ?4, cpu = ?5, ram = ?6, ram_pct = ?7, at = ?8`
  ).bind(id, String(b.v || "").slice(0, 16), run, run ? cut(b.tables, 30) : 0, num(b.cpu, 0, 100) || 0, num(b.ram, 0, 65536) || 0, num(b.ramPct, 0, 100) || 0, now)];
  if (done) q.push(env.DB.prepare("INSERT INTO totals (k, n) VALUES ('harvest_done', ?1) ON CONFLICT(k) DO UPDATE SET n = n + ?1").bind(done));
  await env.DB.batch(q);
  return json(await harvestStats(env));
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { headers: cors });

    if (url.pathname === "/ping" && req.method === "POST") {
      let b;
      try { b = await req.json(); } catch { return json({ ok: false, err: "bad json" }, 400); }
      const app = String(b.app || ""), id = String(b.id || "");
      if ((!APPS.has(app) && app !== "harvest") || !/^[0-9a-f]{32}$/.test(id)) return json({ ok: false, err: "bad ping" }, 400);
      const ip = req.headers.get("CF-Connecting-IP") || "?";
      if (env.PING_LIMIT) {
        const { success } = await env.PING_LIMIT.limit({ key: ip });
        if (!success) return json({ ok: false, err: "slow down" }, 429);
      }
      if (app === "harvest") return harvestPing(b, id, ip, env);
      const now = Date.now();
      const last = await env.DB.prepare("SELECT at FROM pings WHERE id = ?1 AND app = ?2").bind(id, app).first();
      if (last && now - last.at < MIN_GAP_MS) return json({ ok: true, skipped: true });
      if (!last) {
        // nowa instalacja: najwyżej kilka z jednego adresu na dobę; adres jest tylko skrótem (nie da się go odczytać)
        const day = Math.floor(now / 864e5);
        const h = await sha(ip + "|" + day + "|" + (env.SALT || "orbek"));
        const row = await env.DB.prepare("SELECT n FROM newids WHERE h = ?1").bind(h).first();
        if (row && row.n >= NEW_PER_IP_DAY) return json({ ok: false, err: "too many" }, 429);
        await env.DB.prepare("INSERT INTO newids (h, n, day) VALUES (?1, 1, ?2) ON CONFLICT(h) DO UPDATE SET n = n + 1").bind(h, day).run();
      }
      await env.DB.prepare(
        `INSERT INTO pings (id, app, v, cpu, ram, ram_pct, at, first) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?7)
         ON CONFLICT(id, app) DO UPDATE SET v = ?3, cpu = ?4, ram = ?5, ram_pct = ?6, at = ?7`
      ).bind(id, app, String(b.v || "").slice(0, 16), num(b.cpu, 0, 100), num(b.ram, 0, 65536), num(b.ramPct, 0, 100), now).run();
      return json({ ok: true });
    }

    if (url.pathname === "/stats" && req.method === "GET") {
      const app = url.searchParams.get("app") || "";
      if (app === "harvest") return json(await harvestStats(env), 200, { "Cache-Control": "public, max-age=60" });
      if (!APPS.has(app)) return json({ err: "app?" }, 400);
      const now = Date.now();
      const act = await env.DB.prepare(
        "SELECT COUNT(*) AS n, AVG(cpu) AS cpu, AVG(ram) AS ram, AVG(ram_pct) AS ram_pct FROM pings WHERE app = ?1 AND at > ?2"
      ).bind(app, now - ACTIVE_MS).first();
      const all = await env.DB.prepare("SELECT COUNT(*) AS n FROM pings WHERE app = ?1").bind(app).first();
      const r = (v, d = 1) => (v == null ? null : Math.round(v * 10 ** d) / 10 ** d);
      return json(
        { app, active: act.n || 0, cpu: r(act.cpu, 2), ram: r(act.ram, 0), ramPct: r(act.ram_pct, 2), total: all.n || 0, at: now },
        200, { "Cache-Control": "public, max-age=60" }
      );
    }

    return json({ name: "orbek-stats", ok: true });
  },

  // raz dziennie: usuń instalacje niewidziane od 30 dni
  async scheduled(_ev, env) {
    await env.DB.prepare("DELETE FROM pings WHERE at < ?1").bind(Date.now() - KEEP_DAYS * 864e5).run();
    await env.DB.prepare("DELETE FROM harvest WHERE at < ?1").bind(Date.now() - 864e5).run();
    await env.DB.prepare("DELETE FROM newids WHERE day < ?1").bind(Math.floor(Date.now() / 864e5) - 2).run();
  },
};
