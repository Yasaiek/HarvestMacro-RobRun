// Roslina w oknie aktualizacji: rysowana na zywo (400 x 420), T = 0..1 jak bardzo urosla, t = czas w sekundach (kolysanie)
const Plant = (() => {
  const TAU = 6.2832, SX = 200, SY = 322, ez = (v) => { v = Math.max(0, Math.min(1, v)); return v * v * (3 - 2 * v); }, out = (v) => { v = Math.max(0, Math.min(1, v)); return 1 - Math.pow(1 - v, 3); };
  let seed = 5; const R = () => (seed = (seed * 16807) % 2147483647) / 2147483647, rr = (a, b) => a + R() * (b - a);
  // listek zabkowany: cala blaszka, jej jasniejsza polowa i nerwy
  const wide = (q) => .118 * Math.pow(Math.sin(Math.PI * Math.pow(q, .72)), .9), N = 11;
  const edge = (p, s) => { for (let i = 0; i < N; i++) { const a = .06 + .9 * i / N, b = a + .9 / N * .92; p.lineTo(a, s * wide(a) * .86); p.quadraticCurveTo((a + b) / 2, s * wide((a + b) / 2) * 1.06, b, s * wide(b) * 1.16); } };
  const blade = new Path2D(), half = new Path2D(), veins = new Path2D(), rib = new Path2D();
  blade.moveTo(0, 0); edge(blade, 1); blade.lineTo(1, 0); { const back = []; for (let i = N - 1; i >= 0; i--) { const a = .06 + .9 * i / N, b = a + .9 / N * .92; back.push([a, b]); } for (const [a, b] of back) { blade.lineTo(b, -wide(b) * 1.16); blade.quadraticCurveTo((a + b) / 2, -wide((a + b) / 2) * 1.06, a, -wide(a) * .86); } } blade.closePath();
  half.moveTo(0, 0); edge(half, -1); half.lineTo(1, 0); half.closePath(); rib.moveTo(0, 0); rib.lineTo(.95, 0);
  for (let i = 1; i < N; i++) { const a = .06 + .9 * i / N, b = a + .07; for (const s of [1, -1]) { veins.moveTo(a - .02, 0); veins.lineTo(b, s * wide(b) * .92); } }
  const drop = new Path2D(); drop.moveTo(0, -1.25); drop.bezierCurveTo(.42, -.62, .72, -.05, .5, .38); drop.bezierCurveTo(.3, .72, -.3, .72, -.5, .38); drop.bezierCurveTo(-.72, -.05, -.42, -.62, 0, -1.25);
  // [ciemna nasada, srodek, czubek, jasniejsza polowa, nerw] od tylu do przodu
  const TONE = [['#12351f', '#1b4a26', '#24592a', 'rgba(90,170,90,.10)', 'rgba(150,210,140,.16)'], ['#174422', '#25652b', '#32782f', 'rgba(130,210,100,.13)', 'rgba(170,225,140,.24)'], ['#1d5628', '#318034', '#479a3a', 'rgba(160,230,110,.17)', 'rgba(195,240,155,.34)'], ['#256a2c', '#419a3a', '#66b944', 'rgba(195,245,130,.20)', 'rgba(215,250,175,.46)'], ['#2f7d31', '#58b140', '#8dd052', 'rgba(220,255,150,.24)', 'rgba(232,255,195,.55)']];
  const FAN = [[2.02, .36], [-2.02, .36], [1.28, .68], [-1.28, .68], [.62, .9], [-.62, .9], [0, 1]];
  let c, grads, calyx, viol;
  const setup = (cx) => { if (c === cx) return; c = cx; grads = TONE.map((q) => { const g = c.createLinearGradient(0, 0, 1, 0); g.addColorStop(0, q[0]); g.addColorStop(.45, q[1]); g.addColorStop(1, q[2]); return g; });
    calyx = [['#cfe88c', '#84b34a', '#3f7034'], ['#bcdc80', '#6f9f43', '#33602e'], ['#def0a8', '#9cc258', '#54823a']].map((q) => { const g = c.createRadialGradient(-.15, -.45, .05, 0, 0, 1.15); q.forEach((x, i) => g.addColorStop([0, .45, 1][i], x)); return g; }); viol = c.createRadialGradient(-.15, -.45, .05, 0, 0, 1.15); viol.addColorStop(0, '#d3b2ee'); viol.addColorStop(.5, '#8d5cb8'); viol.addColorStop(1, '#4a2c6b'); };
  function leaf(x, y, ang, size, open, tone, squash, n = 7, curl = 0) {
    if (size < 1.2) return; c.save(); c.translate(x, y); c.rotate(ang); c.scale(size, size * squash);
    for (let i = 7 - n; i < 7; i++) { const [a, l] = FAN[i], q = i < 2 ? ez((open - .45) / .55) : i < 4 ? ez((open - .2) / .8) : ez(.25 + open), L = l * (.55 + .45 * open) * Math.max(.05, q); c.save(); c.rotate(a * (.10 + .90 * ez(open)) + curl * (.4 + Math.abs(a) * .3)); c.scale(L, L * (.62 + .38 * open));
      const k = Math.max(0, Math.min(4, tone + (i === 6 ? .4 : 0) - (i < 2 ? .5 : 0))), g = Math.round(k); c.fillStyle = grads[g]; c.fill(blade); c.fillStyle = TONE[g][3]; c.fill(half);
      if (size * L > 15) { c.strokeStyle = TONE[g][4]; c.lineWidth = .010; c.stroke(veins); } c.strokeStyle = TONE[g][4]; c.lineWidth = .020; c.stroke(rib); c.restore(); } c.restore();
  }
  // szyszka: luski ulozone spiralnie, od czubka do nasady, wloski i krysztalki
  const makeBud = (n) => { const a = []; for (let i = 0; i < n; i++) { const v = i / (n - 1); a.push({ v, p: i * 2.39996, s: rr(.85, 1.15), k: R() < .05 ? 3 : Math.floor(R() * 3), h: R() < .5, ha: rr(-.9, .9), hl: rr(.6, 1.1), hc: R() < .7 ? ['#f0913a', '#e06c28', '#f7b25a'][Math.floor(R() * 3)] : '#fbe6c0', d: R() }); } return a; };
  function bud(x, y, ang, w, h, g, spec, t, tone) {
    if (g < .02) return; c.save(); c.translate(x, y); c.rotate(ang); w *= .35 + .65 * g; h *= .22 + .78 * g; const r0 = w * (spec.length > 40 ? .185 : .235);
    for (let i = 0; i < 5; i++) { const s = i % 2 ? 1 : -1, v = .12 + i * .15; c.save(); c.translate(s * w * .16, -h * v); c.rotate(-Math.PI / 2 + s * (1.05 - v * .6)); c.scale(w * (.95 - v * .5) * g, w * (.95 - v * .5) * g); c.fillStyle = grads[Math.max(1, tone)]; c.fill(blade); c.strokeStyle = TONE[tone][4]; c.lineWidth = .02; c.stroke(rib); c.restore(); }
    for (const q of spec) { // v: 0 czubek, 1 nasada
      const grow = out((g - (1 - q.v) * .45) / .55); if (grow <= 0) continue; const prof = Math.pow(Math.sin(Math.PI * (.10 + .74 * q.v)), .8), side = Math.sin(q.p), front = Math.cos(q.p), px = side * w * .43 * prof, py = -h * (1 - q.v) * .94 + front * w * .10, r = r0 * q.s * (.7 + .35 * prof) * grow * (front < -.3 ? .85 : 1);
      if (q.h && g > .25) { const hl = r * 1.75 * q.hl * ez((g - .25) / .5), a = side * .9 + q.ha; c.strokeStyle = q.hc; c.lineWidth = Math.max(.6, r * .11); c.lineCap = 'round'; c.beginPath(); c.moveTo(px, py - r * .7); c.quadraticCurveTo(px + Math.sin(a) * hl * .7, py - r * .7 - Math.cos(a) * hl * .75, px + Math.sin(a + .7 * Math.sign(q.ha)) * hl, py - r * .7 - Math.cos(a + .7 * Math.sign(q.ha)) * hl); c.stroke(); }
      c.save(); c.translate(px, py); c.rotate(side * .75); c.scale(r * (.72 + .28 * Math.abs(front)), r); c.globalAlpha = 1; c.fillStyle = q.k === 3 ? viol : calyx[q.k]; c.fill(drop);  { const d = Math.max(0, .34 * Math.abs(side) - .05) + (front < 0 ? -front * .26 : 0); if (d > .03) { c.fillStyle = `rgba(14,44,24,${d.toFixed(2)})`; c.fill(drop); } } c.restore();
    }
    if (g > .7) for (const q of spec) { const tw = .5 + .5 * Math.sin(t * (1.6 + q.d * 2) + q.d * 40), prof = Math.pow(Math.sin(Math.PI * (.10 + .74 * q.v)), .8), a = (g - .7) / .3 * (.25 + .75 * tw * tw); c.globalAlpha = a; c.fillStyle = '#fff'; for (let j = 0; j < 2; j++) { const s = Math.sin(q.p * (1.7 + j) + j), r = w * (.012 + .012 * tw); c.beginPath(); c.arc(s * w * .42 * prof, -h * (1 - q.v) * .94 - w * .1 * j, r, 0, TAU); c.fill(); } } c.globalAlpha = 1; c.restore();
  }
  // ---- budowa: wezly na lodydze, przy kazdym para galezi co ok. 90 stopni dookola
  const NODES = []; for (let i = 0; i < 8; i++) NODES.push({ b: .10 + i * .068, gap: [24, 25, 27, 27, 26, 23, 19, 15][i], arms: [0, 1].map((k) => ({ phi: .32 + i * 1.72 + k * Math.PI + rr(-.22, .22), len: [58, 70, 72, 64, 54, 42, 31, 20][i] * rr(.93, 1.07), size: [50, 64, 70, 66, 58, 48, 38, 28][i] * rr(.94, 1.06), droop: rr(-.05, .16), w: rr(0, 6), late: k * .018,
    shoot: i > 0 && i < 6 ? { len: [0, 62, 60, 50, 38, 26][i] * rr(.92, 1.08), bud: makeBud(34), leaves: [0, 1, 2].map((j) => ({ at: .45 + j * .25, side: j % 2 ? 1 : -1, size: rr(24, 32) * (1 - i * .05) })) } : null })) });
  const COLA = makeBud(120), GRAIN = []; for (let i = 0; i < 150; i++) { const a = rr(0, TAU), q = Math.sqrt(R()); GRAIN.push([Math.cos(a) * q * 65, Math.sin(a) * q * 13.5, rr(.7, 2.3), ['#1f130d', '#4b3324', '#6a4a34', '#2a1a12', '#8a6a4e'][Math.floor(R() * 5)]]); }
  function pot() {
    const shade = (a, b, x) => { const g = c.createLinearGradient(SX - x, 0, SX + x, 0); a.forEach((q, i) => g.addColorStop(b[i], q)); return g; };
    let g = c.createRadialGradient(SX, 405, 10, SX, 405, 118); g.addColorStop(0, 'rgba(0,0,0,.55)'); g.addColorStop(1, 'rgba(0,0,0,0)'); c.save(); c.translate(0, 405); c.scale(1, .16); c.translate(0, -405); c.fillStyle = g; c.fillRect(SX - 120, 285, 240, 240); c.restore();
    const clay = ['#7d3a22', '#c9693f', '#e58a58', '#b9592f', '#6b2f1b'], st = [0, .26, .40, .72, 1];
    c.fillStyle = shade(clay, st, 66); c.beginPath(); c.moveTo(SX - 68, 338); c.lineTo(SX - 52, 397); c.quadraticCurveTo(SX, 413, SX + 52, 397); c.lineTo(SX + 68, 338); c.closePath(); c.fill();
    c.fillStyle = 'rgba(40,12,4,.34)'; c.beginPath(); c.moveTo(SX - 68, 338); c.quadraticCurveTo(SX, 364, SX + 68, 338); c.lineTo(SX + 65.5, 348); c.quadraticCurveTo(SX, 373, SX - 65.5, 348); c.closePath(); c.fill(); // cien pod rantem
    c.fillStyle = shade(clay, st, 78); c.beginPath(); c.moveTo(SX - 78, SY - 2); c.lineTo(SX - 75, 339); c.quadraticCurveTo(SX, 365, SX + 75, 339); c.lineTo(SX + 78, SY - 2); c.closePath(); c.fill();
    c.fillStyle = shade(['#a5522f', '#ef9d6c', '#ffb98a', '#d57a4c', '#8d4427'], st, 78); c.beginPath(); c.ellipse(SX, SY - 2, 78, 18, 0, 0, TAU); c.fill();
    c.fillStyle = '#3a190d'; c.beginPath(); c.ellipse(SX, SY - 1, 70, 14.6, 0, 0, TAU); c.fill();
    g = c.createRadialGradient(SX - 10, SY - 3, 4, SX, SY, 70); g.addColorStop(0, '#5a3d2a'); g.addColorStop(1, '#27170f'); c.fillStyle = g; c.beginPath(); c.ellipse(SX, SY + 1.5, 67.5, 13, 0, 0, TAU); c.fill();
    c.save(); c.beginPath(); c.ellipse(SX, SY + 1.5, 67.5, 13, 0, 0, TAU); c.clip(); for (const [x, y, r, col] of GRAIN) { c.fillStyle = col; c.beginPath(); c.ellipse(SX + x, SY + 1.5 + y, r, r * .6, 0, 0, TAU); c.fill(); } c.restore();
    c.strokeStyle = 'rgba(255,225,200,.45)'; c.lineWidth = 1.4; c.beginPath(); c.ellipse(SX, SY - 2, 77, 17.3, 0, Math.PI * .98, Math.PI * 1.55); c.stroke();
  }
  return function draw(cx, W, H, T, t, calm) {
    setup(cx); c.setTransform(W / 400, 0, 0, H / 420, 0, 0); c.clearRect(0, 0, 400, 420); c.lineCap = c.lineJoin = 'round'; pot();
    const wind = calm ? 0 : 1, sway = (y, p = 0) => wind * (Math.sin(t * 1.15 + p) * .65 + Math.sin(t * 2.3 + p * 1.7) * .35) * Math.max(0, (SY - y) / 300);
    // lodyga: wezly wedruja w gore, w miare jak wydluzaja sie odcinki miedzy nimi
    const P = []; let y = SY + 1; for (let i = 0; i < 8; i++) { y -= NODES[i].gap * 1.06 * out((T - NODES[i].b + .07) / .46); P.push([SX + 5 * Math.sin((SY - y) / 62) + sway(y) * 7, y]); }
    const top = P[7], girth = 1.4 + 5.6 * ez(T / .9), items = [], n1 = T < .10 ? ez(T / .10) : 1;
    // liscienie: dwa okragle listki, od nich sie zaczyna, potem zostaja na dole
    { const g = ez((T - .015) / .10), x = P[0][0], hy = Math.min(SY - 13 * out(T / .12), SY - 1), lift = 1 - .75 * ez((T - .12) / .3); if (T > .008) items.push([.05, () => { c.strokeStyle = '#8ecb5b'; c.lineWidth = 2.6; c.beginPath(); c.moveTo(SX, SY + 2); c.quadraticCurveTo(SX - 4 * (1 - g), (SY + hy) / 2, SX, hy); c.stroke(); for (const s of [-1, 1]) { c.save(); c.translate(SX, hy); c.rotate(s * (.35 + .95 * g) * 1 + 0); c.scale(1, lift * .4 + .6); const q = c.createLinearGradient(0, 0, 0, -17); q.addColorStop(0, '#4f9a3a'); q.addColorStop(1, '#a6dd6a'); c.fillStyle = q; c.beginPath(); c.ellipse(0, -8.5 * (.35 + .65 * g), 4.9 * (.4 + .6 * g), 9 * (.35 + .65 * g), 0, 0, TAU); c.fill(); c.strokeStyle = 'rgba(230,255,190,.5)'; c.lineWidth = .8; c.beginPath(); c.moveTo(0, -1); c.lineTo(0, -14 * g); c.stroke(); c.restore(); } }]); }
    NODES.forEach((nd, i) => { for (const a of nd.arms) {
      const g = ez(Math.pow(Math.max(0, T - nd.b - a.late) / .42, .72)); if (g <= .01) continue; const cs = Math.cos(a.phi), sn = Math.sin(a.phi), [x, y0] = P[i], sw = sway(y0, a.w), L = a.len * g, open = ez((T - nd.b - a.late) / .24), up = .62 * (1 - .45 * g) + (i > 4 ? .22 : 0);
      const ex = x + cs * L + sw * 5, ey = y0 - L * up + sn * L * .34, mx = x + cs * L * .48, my = y0 - L * up * .86 + sn * L * .10, tone = 2 + sn * 1.45 + (i - 3) * .16 + (1 - g) * .5, th = Math.max(.9, girth * .34 * (1 - i * .06));
      const dir = Math.atan2(sn * .80 + .10 + a.droop + g * .42 - .5 * (1 - open), cs * (1 - .18 * Math.abs(sn))) + sw * .13 * (cs > 0 ? 1 : -1);
      items.push([sn * 1.0 - .02 * i, () => { c.strokeStyle = sn > 0 ? '#6aa548' : '#37672f'; c.lineWidth = th; c.beginPath(); c.moveTo(x, y0); c.quadraticCurveTo(mx, my, ex, ey); c.stroke(); leaf(ex, ey, dir, a.size * Math.min(1, .10 + 1.05 * Math.pow(g, .72)), open, tone, .74 + .26 * Math.abs(cs), 7, sw * .05); }]);
      if (a.shoot) { const s = a.shoot, q = out((T - nd.b - .22) / .42); if (q > .02) { const l = s.len * q, cs2 = Math.cos(a.phi + .5), sn2 = Math.sin(a.phi + .5), sx = x + cs2 * l * .86 + sw * 6, sy = y0 - l * .80 + sn2 * l * .20, kx = x + cs2 * l * .70, ky = y0 - l * .22 + sn2 * l * .16, lean = cs2 * .34 + sw * .06, at = (v) => [(1 - v) * (1 - v) * x + 2 * v * (1 - v) * kx + v * v * sx, (1 - v) * (1 - v) * y0 + 2 * v * (1 - v) * ky + v * v * sy], tn = 2.3 + sn2 * 1.3 + (i - 3) * .14;
        items.push([sn2 * .8 + .06, () => { c.strokeStyle = sn2 > 0 ? '#76ad4d' : '#3f7234'; c.lineWidth = Math.max(1, girth * .42); c.beginPath(); c.moveTo(x, y0); c.quadraticCurveTo(kx, ky, sx, sy); c.stroke();
          for (const e of s.leaves) { const [px, py] = at(e.at), gg = ez((q - e.at * .6) / .5); leaf(px, py, -Math.PI / 2 + e.side * 1.05 + cs2 * .5 + sw * .1, e.size * gg, gg, tn, .9, 5); }
          bud(sx, sy + 2, lean, 25, 44, ez((T - .56 - i * .012) / .40), s.bud, t + a.w, Math.round(Math.max(1, Math.min(3, tn)))); }]); } }
    } });
    items.push([0, () => { // lodyga z przodu jasniejsza niz z tylu
      const line = (w, col, dx) => { c.strokeStyle = col; for (let i = 0; i < 8; i++) { const [x1, y1] = i ? P[i - 1] : [SX, SY + 3], [x2, y2] = P[i]; if (y1 - y2 < .3 && i) continue; c.lineWidth = Math.max(.8, w * (1 - i * .085)); c.beginPath(); c.moveTo(x1 + dx, y1); c.lineTo(x2 + dx, y2); c.stroke(); } }; line(girth, '#3f7a33', 0); line(girth * .5, '#7cb850', -girth * .14); line(girth * .16, 'rgba(225,250,180,.6)', -girth * .24); }]);
    items.sort((a, b) => a[0] - b[0]); for (const it of items) it[1]();
    // wierzcholek: mlode, jeszcze zlozone listki, a na koncu glowna szyszka
    const s = sway(top[1]) * .10, tip = ez((T - .06) / .16), cg = ez((T - .52) / .46); if (tip > 0) for (const [a, l] of [[-.62, .8], [.62, .8], [-.26, 1], [.26, 1]]) leaf(top[0], top[1] + 2, -Math.PI / 2 + a * (1 + .5 * cg) + s, (17 + 11 * ez((T - .3) / .5)) * l * tip, .25 + .55 * ez((T - .4) / .4), 3.4, .95, 5);
    bud(top[0], top[1] + 7, s, 47, 92, cg, COLA, t, 3);
  };
})();
