/**
 * Harvest Macro - anonymous live counter for the website and the program.
 *
 * POST /ping   {id, v, run, tables, done, cpu, ram, ramPct}  (the program, every 5 minutes and on start/stop)
 * GET  /stats  -> {active, running, tables, done, cpu, ram, ramPct, at}
 *
 * `id` is a random number the program makes up anew every time it is started. Names, accounts and IP
 * addresses are not stored; entries disappear 11 minutes after the last ping.
 */
import { DurableObject } from "cloudflare:workers";

const LIVE = 11 * 60e3, MAX_IDS = 5000, HEAD = { "content-type": "application/json", "access-control-allow-origin": "*", "x-content-type-options": "nosniff" };
const reply = (o, status = 200, cache = "no-store") => new Response(JSON.stringify(o), { status, headers: { ...HEAD, "cache-control": cache } });
const num = (v, max) => (typeof v === "number" && isFinite(v) && v >= 0 ? Math.min(v, max) : 0);

export class Room extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.seen = new Map(); this.done = 0; this.saved = 0; this.hits = new Map(); this.hitsAt = 0;
    ctx.blockConcurrencyWhile(async () => {
      const s = await ctx.storage.get("s"); if (s) { this.seen = new Map(s.seen); this.done = s.done; }
    });
  }
  // who: used only here, in memory, against floods; forgotten every 10 minutes
  ping(who, a) {
    const now = Date.now(); if (now - this.hitsAt > 600e3) { this.hits.clear(); this.hitsAt = now; }
    const h = (this.hits.get(who) || 0) + 1; this.hits.set(who, h); if (h > 60) return null;
    const old = this.seen.get(a.id); if (!old && this.seen.size >= MAX_IDS) return this.sum(now);
    // a table can be ready every 40 minutes at best, so 30 tables give at most a few harvests between two pings
    const gone = old ? (now - old.t) / 60e3 : 5; this.done += Math.min(num(a.done, 60) | 0, Math.ceil(gone * 3) + 6);
    this.seen.set(a.id, { t: now, r: a.run === true ? 1 : 0, n: a.run === true ? num(a.tables, 30) | 0 : 0, c: num(a.cpu, 100), m: num(a.ram, 16384), p: num(a.ramPct, 100) });
    const out = this.sum(now);
    if (now - this.saved > 60e3) { this.saved = now; this.ctx.storage.put("s", { seen: [...this.seen], done: this.done }); }
    return out;
  }
  sum(now = Date.now()) {
    let running = 0, tables = 0, cpu = 0, ram = 0, pct = 0, k = 0;
    for (const [id, e] of this.seen) {
      if (now - e.t > LIVE) { this.seen.delete(id); continue; }
      running += e.r; tables += e.n; if (e.m) { cpu += e.c; ram += e.m; pct += e.p; k++; }
    }
    const avg = (v, d) => (k ? +(v / k).toFixed(d) : 0);
    return { active: this.seen.size, running, tables, done: this.done, cpu: avg(cpu, 2), ram: avg(ram, 0), ramPct: avg(pct, 2), at: now };
  }
}

export default {
  async fetch(req, env) {
    const u = new URL(req.url), room = env.ROOM.get(env.ROOM.idFromName("all"));
    if (req.method === "GET" && u.pathname === "/stats") return reply(await room.sum(), 200, "public, max-age=15");
    if (req.method === "GET" && u.pathname === "/") return reply({ name: "harvest-stats", ok: true });
    if (req.method === "POST" && u.pathname === "/ping") {
      const raw = await req.text(); if (raw.length > 600) return reply({ err: "size" }, 413);
      let a; try { a = JSON.parse(raw); } catch { return reply({ err: "json" }, 400); }
      if (!a || typeof a.id !== "string" || !/^[0-9a-f]{32}$/.test(a.id)) return reply({ err: "id" }, 400);
      const out = await room.ping(req.headers.get("cf-connecting-ip") || "?", a);
      return out ? reply(out) : reply({ err: "slow down" }, 429);
    }
    return reply({ err: "?" }, 404);
  },
};
