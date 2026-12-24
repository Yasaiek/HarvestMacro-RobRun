// Podglad na stronie: prawdziwe okno programu, a zamiast makra odpowiada mu ten plik. Wszystko tutaj jest udawane
// i nic nigdzie nie wychodzi. Czas leci szybciej niz w grze.
(() => {
  const qs = new URLSearchParams(location.search), wait = (s) => new Promise((r) => setTimeout(r, s * 1000)), sec = () => Date.now() / 1000;
  let lang = qs.get('lang') || 'en', boot = null, es = null, job = 0, rev = 1, lineNo = 0, evNo = 0;
  const lines = [], evs = [], timers = {}, tables = { A1: [1, 1, 1, 0, 0, 0, 0, 0, 0], A2: [1, 1, 0, 1, 0, 0, 1, 2, 0], B1: [1, 0, 1, 2, 2, 2, 2, 2, 2], B2: [0, 1, 0, 1, 1, 0, 0, 1, 1], C1: [1, 1, 1, 1, 1, 1, 1, 1, 1], C2: [0, 0, 0, 0, -1, 0, 0, 0, -1] };
  const WALK = { A1: [-1.65, 0, -90], B1: [1.65, 0, -90], C1: [1.65, 0, 90], A2: [-1.65, -3.3, -90], B2: [1.65, -3.3, -90], C2: [1.65, -3.3, 90], safe: [1.35, 2.35, 0] };
  const D = { mini: qs.get('mini') === '1', route: 'builtin:6', hidden: new Set(), extra: [], names: {}, maps: {}, cfg: null, keys: null, tier: 1, safe: [112, 46, 38], look: { sound: 0 }, tables: Object.fromEntries(Object.entries(tables).map(([k, [fan, pump, lamp, ...plants]]) => [k, { fan, pump, lamp, plants }])) };
  const S = { win: false, run: false, rec: false, status: '', act: '', at: null, n: [0, 0, 0], total: 27, time: 0, money: 0, dep: 0, earned: 1840000, tip: '', kind: '', step: 3, use: [.9, 182, 1.1, 181, 1.1], sure: [true, true, true], upd: ['', ''] };
  try { const t = localStorage.getItem('demoTheme'); if (t) D.look.theme = t; } catch (e) {}
  const X = (k, ...a) => { let i = 0; return (boot.sim[k] || k).replace(/%[sd]/g, () => a[i++]); }, clock = () => new Date().toTimeString().slice(0, 8);
  const say = (t, kind = '') => { lines.push([++lineNo, `[${clock()}] ${t}`, kind]); if (lines.length > 80) lines.shift(); }, ev = (k, d) => evs.push([++evNo, k, d]);
  const grow = (n) => { const t = D.tables[n]; return boot.grow[`${t.fan}${t.pump}${t.lamp}`] * 60; }, used = () => D.safe.reduce((s, n) => s + Math.ceil(n / 10), 0);
  const routes = () => [...boot.routes, ...D.extra].map((r) => Object.assign({}, r, { hidden: D.hidden.has(r.id), name: D.names[r.id] || r.name }, D.maps[r.id])), cur = () => routes().find((r) => r.id === D.route);
  // rosliny na wejsciu: kazdy stol w innym momencie
  const seed = () => ['A1', 'A2', 'B2', 'B1', 'C1', 'C2'].forEach((n, i) => { timers[n] = sec() - grow(n) * [1.1, .82, .66, .5, .34, .16][i]; });
  let sentLine = 0, sentEv = 0;
  const push = () => {
    if (!es || !es.onmessage || !boot) return; const m = Object.assign({}, S, { rev, at: S.at && [S.at[0], S.at[1], S.at[1] ? sec() - S.at[2] : 0, S.at[3]], safe: D.safe.slice(), used: used(), timers: Object.assign({}, timers), warn: '', log: lineNo, ev: evNo, now: sec(), status: S.status || X('Zatrzymane'), tip: S.rec ? S.tip : S.run ? '' : X(D.cfg.auto ? 'Wciśnij F8 - makro rozejrzy się po pokoju i zacznie pracę (drugi raz F8 = stop)' : 'Wciśnij F8 - makro zaczyna pracę (drugi raz F8 = stop)').replace(/F8/g, D.keys.start), step: S.run || S.rec ? 0 : 3, lines: lines.filter((l) => l[0] > sentLine).map((l) => l.slice(1)), evs: evs.filter((l) => l[0] > sentEv).map((l) => l.slice(1)), see: [X(S.act === 'harvest' ? 'STÓŁ GOTOWY' : 'nic'), S.act === 'deposit' ? X('otwarty') : X('zamknięty'), X('widoczny'), '1920 × 1080', X('%.0f / obrót').replace('%.0f', '2180'), D.cfg.auto ? X('niepotrzebna (tryb automatyczny)') : cur() ? cur().name : '—'] });
    sentLine = lineNo; sentEv = evNo; es.onmessage({ data: JSON.stringify(m) });
  };
  const tableName = (n) => X('stół %d', NO[n]);
  const put = (bag) => { const got = bag.map((n) => n * 3), n = got.reduce((a, b) => a + b, 0), v = got.reduce((s, x, j) => s + x * boot.price[j], 0);
          if (used() + Math.ceil(n / 10) > boot.caps[D.tier]) { D.safe = [0, 0, 0]; say(X('Sprzedane, sejf jest pusty')); }
          D.safe = D.safe.map((x, j) => x + got[j]); S.dep += n; S.n[2] += Math.ceil(n / 10); S.money += v; S.earned += v; if (n) ev('deposit', [n, v]); say(X('Sejf: przełożone %d, zostało w plecaku %d.', Math.ceil(n / 10), 0)); };
  async function run(test) {
    if (D.cfg.auto) return auto(test);
    const me = ++job, r = cur(), on = () => job === me; if (!r) return; let bag = [0, 0, 0]; S.run = true; S.t0 = Date.now(); S.n = [0, 0, 0]; S.money = S.dep = 0; say(test ? X('Test trasy') : 'Start', 'ok');
    const leg = (i) => Math.max(1.3, Math.min(3.2, r.secs / Math.max(1, r.keys.length - 1) * .75));
    for (let lap = 0; on() && lap < (test ? 2 : 1e9); lap++) {
      for (let i = 0; i < r.keys.length && on(); i++) {
        const key = r.keys[i], back = i === r.keys.length - 1 && i && key === r.keys[0];
        if (i) { S.at = [i, true, sec(), leg(i)]; S.act = ''; S.status = X('Idzie: ') + (key === 'safe' ? X('sejf') : tableName(key)); push(); await wait(leg(i)); if (!on()) return; }
        S.at = [i, false, sec(), 0]; if (back) break;
        if (key === 'safe') {
          S.status = X('Sejf: odkłada'); S.act = 'deposit'; push(); await wait(1.5); if (!on()) return; put(bag); bag = [0, 0, 0]; push(); await wait(1);
        } else {
          while (on() && !test && sec() - (timers[key] || 0) < grow(key)) { S.status = X('Czeka na ') + tableName(key); push(); await wait(.25); } if (!on()) return;
          S.status = X('Zbiera: ') + tableName(key); S.act = 'harvest'; say(X('Zbieram: %s', tableName(key))); push(); await wait(1.7); if (!on()) return;
          timers[key] = sec(); D.tables[key].plants.forEach((c) => { if (c >= 0) bag[c]++; }); S.n[1]++; S.total++; S.act = ''; ev('harvest', key); push(); await wait(.35);
        }
        S.act = '';
      }
      if (!on()) return; S.n[0]++; push(); S.status = X('Czeka na ') + tableName(r.keys[0]);
    }
    if (on()) stop();
  }
  // tryb automatyczny: rozglada sie, chodzi od stolu do stolu po przejsciach i odklada
  async function auto(test) {
    const me = ++job, on = () => job === me, all = ['B1', 'C1', 'B2', 'C2', 'A2', 'A1']; let bag = [0, 0, 0], at = WALK.safe.slice(); Object.assign(S, { run: true, t0: Date.now(), n: [0, 0, 0], money: 0, dep: 0, at: null, pos: [...at, 'safe'] });
    const step = async (x, y, h) => { const d = Math.hypot(x - at[0], y - at[1]), n = Math.max(1, Math.round(d / .22)), a = at.slice(); for (let i = 1; i <= n && on(); i++) { at = [a[0] + (x - a[0]) * i / n, a[1] + (y - a[1]) * i / n, h]; S.pos = [...at, null]; push(); await wait(.09); } };
    const go = async (key) => { const [x, y, h] = WALK[key]; S.act = ''; S.status = X('Idzie: ') + (key === 'safe' ? X('sejf') : tableName(key)); if (Math.sign(x) !== Math.sign(at[0])) { await step(at[0], 1.62, at[1] < 1.62 ? 0 : 180); await step(x > 0 ? 1.65 : -1.65, 1.62, x > 0 ? 90 : -90); } if (!on()) return; await step(x, y, y > at[1] ? 0 : 180); if (on()) { at[2] = h; S.pos = [...at, key]; push(); await wait(.35); } };
    say(X('Tryb automatyczny: rozglądam się po pokoju...'), 'ok'); S.status = X('Rozgląda się'); for (const h of [90, 180, 270, 0]) { S.pos = [at[0], at[1], h, 'safe']; push(); await wait(.45); if (!on()) return; }
    say(X('Widzę stoły: %s.', all.map((n) => NO[n]).sort().join(', '))); const seen = {};
    for (let lap = 0; on() && lap < (test ? 1 : 1e9); lap++) {
      const full = all.filter((n) => D.tables[n].plants.some((c) => c >= 0)), left = (n) => grow(n) - (sec() - (timers[n] || 0)), ripe = full.filter((n) => test || !seen[n] || left(n) < 150), todo = ripe.length ? ripe : full.slice().sort((a, b) => left(a) - left(b)).slice(0, 1); if (!todo.length) break;
      for (const key of todo) {
        await go(key); if (!on()) return;
        if (!seen[key]) { seen[key] = 1; S.status = X('Ogląda: ') + tableName(key); push(); await wait(.6); if (!on()) return; if (left(key) > 300) continue; }
        while (on() && !test && left(key) > 0) { S.status = X('Czeka na ') + tableName(key); push(); await wait(.25); } if (!on()) return; if (left(key) > 0) continue;
        S.status = X('Zbiera: ') + tableName(key); S.act = 'harvest'; say(X('Zbieram: %s', tableName(key))); push(); await wait(1.5); if (!on()) return;
        timers[key] = sec(); D.tables[key].plants.forEach((c) => { if (c >= 0) bag[c]++; }); S.n[1]++; S.total++; S.act = ''; ev('harvest', key); push(); await wait(.3); if (!on()) return;
      }
      if (bag.some((n) => n)) { await go('safe'); if (!on()) return; S.status = X('Sejf: odkłada'); S.act = 'deposit'; push(); await wait(1.5); if (!on()) return; put(bag); bag = [0, 0, 0]; push(); await wait(.8); if (!on()) return; }
      S.act = ''; S.n[0]++; push();
    }
    if (on()) stop();
  }
  const stop = () => { job++; Object.assign(S, { pos: null, run: false, rec: false, at: null, act: '', status: '', tip: '', t0: 0 }); say('Stop'); push(); };
  async function record() {
    const me = ++job, k = D.keys; S.rec = true; S.status = X('Nagrywanie');
    for (const t of [X('Podejdź albo obróć się do następnego stołu lub sejfu i wyceluj w niego, aż pokaże się ramka. Wtedy %s', k.record), X('Widzę STÓŁ nr %d. Puść klawisze i wciśnij %s, żeby go zapisać', 2, k.record), X('Widzę SEJF. Puść klawisze i wciśnij %s, żeby go zapisać', k.record), X('Widzę STÓŁ. Kolejny stół (nr %d)? Wciśnij %s. Wróciłeś pod stół 1? Wciśnij %s', 3, k.record, k.finish)]) { S.tip = t; S.kind = 'hit'; push(); await wait(2.6); if (job !== me) return; }
    const b = boot.routes.find((r) => r.id === 'builtin:2'), id = 'demo:' + Date.now(); D.extra.push(Object.assign({}, b, { id, builtin: false })); D.names[id] = X('Moja trasa') + ' ' + D.extra.length; D.route = id; rev++; stop();
  }
  const bump = () => { rev++; push(); };
  const cmd = {
    start: () => (S.run || S.rec ? stop() : run(false)), test: () => (S.run || S.rec ? stop() : run(true)), record: () => (S.run ? 0 : S.rec ? 0 : record()),
    update: () => { S.upd = ['check', '']; push(); setTimeout(() => { S.upd = ['none', boot.version]; push(); }, 1200); }, mini: (a) => { D.mini = !!a.on; parent !== window && parent.postMessage({ harvestDemo: 'mini', on: D.mini }, location.origin); bump(); }, look: (a) => { D.look = a.look; theme(); }, set: (a) => { if (a.key === 'auto' && S.run) return; D.cfg[a.key] = a.value; bump(); },
    lang: (a) => { if (!S.run) load(a.lang).then(bump); }, table: (a) => { const t = Object.assign({}, D.tables[a.slot]); for (const k of ['fan', 'pump', 'lamp', 'plants']) if (k in a) t[k] = a[k]; for (const s of a.all ? Object.keys(D.tables) : [a.slot]) D.tables[s] = Object.assign({}, t, { plants: t.plants.slice() }); bump(); },
    reset: (a) => { if (a.what === 'earned') S.earned = 0; else { S.n = [0, 0, 0]; S.money = S.dep = S.time = 0; S.t0 = Date.now(); } push(); },
    tier: (a) => { D.tier = a.tier; bump(); }, empty: () => { D.safe = [0, 0, 0]; bump(); }, timer: (a) => { if (a.start) timers[a.slot] = sec(); else delete timers[a.slot]; push(); }, keys: (a) => { D.keys = a.keys; bump(); },
    route: (a) => { if (!S.run) { D.route = a.id; D.cfg.auto = false; bump(); } }, hide: (a) => { if (S.run) stop(); for (const r of routes()) if (a.id ? r.id === a.id : r.builtin) D.hidden.add(r.id); if (D.hidden.has(D.route)) D.route = (routes().find((r) => !r.hidden) || { id: null }).id; bump(); }, unhide: (a) => { if (a.id) D.hidden.delete(a.id); else D.hidden.clear(); if (!D.route) D.route = a.id || (routes().find((r) => !r.hidden) || { id: null }).id; bump(); },
    rename: (a) => { if (a.id.startsWith('demo:')) { D.names[a.id] = String(a.name).slice(0, 40); bump(); } }, delete: (a) => { D.extra = D.extra.filter((r) => r.id !== a.id); if (D.route === a.id) D.route = 'builtin:6'; bump(); },
    calibrate: () => { say(X('Tryb demo - bez gry nic nie uruchamiam.')); push(); }, diagnose: () => cmd.calibrate(),
  };
  const theme = () => { try { localStorage.setItem('demoTheme', D.look.theme); } catch (e) {} if (parent !== window) parent.postMessage({ harvestDemo: 'theme', key: D.look.theme }, location.origin); };
  async function load(l) { const b = await (await (l === firstL ? first.then((r) => r.clone()) : real(`boot-${l}.json`))).json(); lang = l; boot = b; D.cfg = D.cfg || Object.assign({}, b.cfg); D.keys = D.keys || Object.assign({}, b.keys); }
  const json = (v) => new Response(JSON.stringify(v), { headers: { 'Content-Type': 'application/json' } }), real = window.fetch.bind(window), firstL = lang, first = real(`boot-${lang}.json`); first.catch(() => {});
  window.fetch = async (u, init) => {
    if (u === 'pics') { // postep dla paska ladowania na stronie
      const r = await real('pics.json'); if (parent === window || !r.body || !r.ok) return r;
      const rd = r.body.getReader(), all = 362977, got = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; got.push(value); n += value.length; parent.postMessage({ harvestDemo: 'load', p: Math.min(1, n / all) }, location.origin); }
      const d = new Date(), m = d.getMonth(), xm = D.look.theme === 'xmas' || m === 11 || (m === 0 && d.getDate() <= 6); new Image().src = `hero_${xm ? 's' : 'c'}${qs.get('mini') === '1' ? '_m' : ''}.webp`;
      return new Response(new Blob(got), { headers: { 'Content-Type': 'application/json' } });
    }
    if (u === 'boot') { if (!boot) { await load(lang).catch(() => load('en')); seed(); setInterval(tick, 250); } return json(Object.assign({}, boot, { rev, lang, routes: routes(), route: D.route, tables: D.tables, tier: D.tier, mini: D.mini, look: D.look, cfg: D.cfg, keys: D.keys, from: null, sim: undefined })); }
    if (u === 'do') { const a = JSON.parse(init.body), f = cmd[a.do]; if (f) f(a); return json({ out: true, err: null }); }
    return real(u, init);
  };
  let last = sec();
  function tick() { // rosliny rosna tu ~150 razy szybciej, zeby bylo co ogladac
    const d = sec() - last; last = sec(); for (const n in timers) timers[n] -= d * 150; if (S.run) S.time = Math.round((Date.now() - S.t0) / 1000);
    if (Math.random() < .06) { const c = +(.7 + (S.run ? .5 : 0) + Math.random() * .5).toFixed(2); S.use = [c, 178 + Math.round(Math.random() * 9), 1.1, 181, 1.1]; } push();
  }
  window.EventSource = class { constructor() { es = this; setTimeout(() => { this.onopen && this.onopen(); push(); if (parent !== window) setTimeout(() => parent.postMessage({ harvestDemo: 'ready' }, location.origin), 200); if (qs.get('auto') === '1') run(false); }, 60); } close() {} };
  window.close = () => {}; window.__watch = true; // na stronie zawsze plynnie, dopoki okno widac
  // strona wokol okna: "pokaz w programie", jezyk, liczby na zywo
  addEventListener('message', (e) => {
    if (e.origin !== location.origin || !e.data || !window.__ready) return; const m = e.data;
    if (m.watch != null) { window.__watch = m.watch; window.__off = !m.watch; tick(); }
    if (m.lang && m.lang !== lang && !S.run) load(m.lang).then(bump); else if (m.lang && S.run) { stop(); load(m.lang).then(bump); }
    if (m.look) { Object.assign(L, m.look); applyLook(); if (tab === 'look' || tab === 'settings') go(tab); } if (m.mini != null && m.mini !== D.mini) cmd.mini({ on: m.mini });
    if (m.tab) { if (m.settings) setTab_ = m.settings; go(m.tab); } if (m.pick) openPop(m.pick); if (m.news) showNews(); if (m.start && D.cfg.auto !== !!m.auto) { if (S.run) stop(); D.cfg.auto = !!m.auto; bump(); } if (m.start && !S.run) run(false); if (m.tier) cmd.tier({ tier: m.tier });
  });
  addEventListener('keydown', (e) => { if (!D.keys || document.querySelector('#modal:not([hidden])')) return; for (const k of ['start', 'test', 'record']) if (e.key === D.keys[k]) { e.preventDefault(); cmd[k](); } });
})();
