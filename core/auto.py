# -*- coding: utf-8 -*-
"""Tryb automatyczny (eksperymentalny): bez nagranej trasy. Makro patrzy na ikony, ktore gra rysuje nad stolami (rosnie /
gotowe / pusty), z ich miejsca i wielkosci na ekranie oraz z kompasu liczy, gdzie stoi, i samo chodzi, zbiera i odklada.
Tak jak przy trasach tylko patrzy na ekran i naciska klawisze. Zbieranie, sejf i kalibracja sa z macro.py."""
import ctypes
import math
import os
import random

import macro as M
from macro import _, log, Stop

# Pokoj w metrach: x w prawo, y w strone sejfu; kierunek 0 = twarza do sejfu, dodatni w prawo. Zmierzone na nagraniach z gry.
SLOTS = {"A1": (-3.3, 0.0), "B1": (0.0, 0.0), "C1": (3.3, 0.0), "A2": (-3.3, -3.3), "B2": (0.0, -3.3), "C2": (3.3, -3.3)}
LANE = 1.65                              # przejscie miedzy stolami = miejsce, z ktorego widac ramke stolu
CROSS = (1.62, -1.65)                    # przejscia w poprzek: przed sejfem i miedzy rzedami stolow
SAFE = (1.35, 2.5)
WALL = 4.2                               # sciana za sejfem: blizej niej gra przysuwa kamere do postaci
# kamera: ogniskowa w px, wielkosc ikony (px) razy odleglosc (m), ile metrow za postacia i ile w bok
CAM_F, CAM_K, CAM_BACK, CAM_SIDE = 1200.0, 242.0, 2.5, 0.31
ICONS = (0, 85, 1920, 615)               # gdzie szukac ikon na ekranie
KINDS = ("grow", "ready", "empty")
ROW0, ROW_H = 648, 38                    # ramka opcji: gorna krawedz pierwszego wiersza, odstep wierszy
PLANT0, PLANT_STEP = (614, 340), 152     # lewy dolny rog pierwszej rosliny w oknie "Open"
BOOST_Y = 352
GROW = {(0, 0, 0): 60, (1, 0, 0): 54, (0, 1, 0): 53, (0, 0, 1): 48, (1, 1, 0): 48, (1, 0, 1): 44, (0, 1, 1): 43, (1, 1, 1): 40}


def norm(a):
    return (a + 180.0) % 360.0 - 180.0


class Eyes:
    """To, czego trasy nie potrzebuja: ikony nad stolami, wiersz ramki, okna stolu."""

    def __init__(self, screen, rd):
        self.s, self.rd = screen, rd
        self.fn = None
        at = int(os.environ.get("HARVEST_EYES") or 0)       # funkcja z programu (src/eyes.rs)
        if at:
            f = ctypes.c_float
            self.fn = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_int, f, f, f, ctypes.POINTER(f), ctypes.c_int)(at)

    def icons(self):
        """[(rodzaj, x srodka, szerokosc)] we wspolrzednych 1080p."""
        x, y, w, h = ICONS
        out = (ctypes.c_float * 60)()
        n = self.fn(self.s.grab(x, y, w, h), w, h, 36.0, 120.0, 0.86, out, 12)
        return [(int(out[i * 5 + 3]), out[i * 5] + x, out[i * 5 + 2]) for i in range(n)]

    def row(self):
        """Ktory wiersz ramki jest wybrany: 0 Harvest, 1 Open, 2 Modification (None = nie widac)."""
        x, y, w, h = M.PROMPT_REGION
        buf = self.s.grab(x, y, w, h)
        for j in range(h):
            row = buf[j * w * 4:(j + 1) * w * 4]
            n = sum(1 for b, g, r in zip(row[0::4], row[1::4], row[2::4]) if g > 150 and r > 100 and b < 150 and g - b > 70 and g + 10 >= r)
            if n >= 90:
                k = int(round((y + j - ROW0) / float(ROW_H)))
                return k if 0 <= k <= 2 else None
        return None

    def _white(self, x0, y0, x1, y1, least):
        w, h = x1 - x0, y1 - y0
        return sum(1 for v in M._neutral_lums(self.s.grab(x0, y0, w, h), w, h, 0, 0, w, h) if v >= least)

    def panel(self):
        """Otwarte okno stolu: "plants", "boost" albo None."""
        for p in M.INV_FOOTER_PTS:
            c = self.rd._pt(*p)
            if max(c) - min(c) > 9 or not 30 <= sum(c) / 3.0 <= 56:
                return None
        if self._white(605, 152, 712, 180, 150) < 500 or self._white(1112, 152, 1150, 180, 150) < 200:
            return None
        return "boost" if self._white(612, 194, 745, 210, 110) >= 250 else "plants"

    def plants(self):
        """Szesc miejsc na stole: 0 zielona, 1 fioletowa, 2 zlota, -1 puste."""
        out = []
        for r in (0, 1):
            for c in (0, 1, 2):
                k = M.tag_kind(*M._patch_mean(self.s.grab(PLANT0[0] + PLANT_STEP * c, PLANT0[1] + PLANT_STEP * r, 6, 3), 6, 0, 0, 6, 3))
                out.append(-1 if k is None else k)
        return out

    def boosts(self):
        """(wiatrak, pompa, lampa) - zamontowane maja kolorowe tlo. W grze stoja w kolejnosci: lampa, pompa, wiatrak."""
        got = []
        for c in (0, 1, 2):
            v = M._patch_mean(self.s.grab(PLANT0[0] + PLANT_STEP * c, BOOST_Y, 140, 10), 140, 0, 0, 140, 10)
            got.append(int(max(v) - min(v) >= 12))
        return got[2], got[1], got[0]


# =====================================================================================
#  GDZIE JESTEM
# =====================================================================================
def back_of(p, fw):
    """Ile metrow za postacia jest kamera (przy scianie za sejfem blizej)."""
    if fw[1] < -0.2:
        return max(0.6, min(CAM_BACK, (WALL - p[1]) / -fw[1]))
    return CAM_BACK


def spot(deg, x, size, p):
    """Ikona na ekranie -> (gdzie w pokoju stoi ten stol, wektory przod i prawo), gdy postac jest w p i patrzy w kierunku deg."""
    a = math.radians(deg)
    fw, rt = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
    z = CAM_K / size
    u, v = z - back_of(p, fw), (x - 960.0) * z / CAM_F + CAM_SIDE
    return (p[0] + u * fw[0] + v * rt[0], p[1] + u * fw[1] + v * rt[1]), fw, rt


def locate(deg, icons, p, reach=1.6):
    """Poprawia polozenie p wedlug ikon widzianych w kierunku deg. Zwraca (polozenie, {stol: rodzaj}) albo None."""
    hits, used = [], {}
    for kind, x, size in icons:
        q, _fw, _rt = spot(deg, x, size, p)
        n = min(SLOTS, key=lambda s: math.hypot(SLOTS[s][0] - q[0], SLOTS[s][1] - q[1]))
        d = (SLOTS[n][0] - q[0], SLOTS[n][1] - q[1])
        if math.hypot(*d) <= reach and n not in used:
            used[n] = kind
            hits.append(d)
    if not hits:
        return None
    k = len(hits) / (len(hits) + 0.12)
    mx, my = sum(d[0] for d in hits) / len(hits), sum(d[1] for d in hits) / len(hits)
    if len(hits) > 1 and max(math.hypot(d[0] - mx, d[1] - my) for d in hits) > 0.9:
        return None                                  # ikony mowia co innego: ktoras to zly stol
    return (p[0] + mx * k, p[1] + my * k), used


def fit(looks, starts, turns, near=None):
    """Szuka polozenia i kierunku, przy ktorych wszystkie ikony z rozgladania sie wypadaja na stolach.
    looks = [(stopnie obrotu, ikony)]. Zwraca (blad, polozenie, poprawka kierunku, ile roznych stolow)."""
    best = None
    obs = [(d, x, s) for d, ic in looks for _k, x, s in ic]
    for turn in turns:
        for p0 in starts:
            p = p0
            for _i in range(4):
                cost, dx, dy, got = 0.0, 0.0, 0.0, set()
                for d, x, s in obs:
                    q, fw, rt = spot(d + turn, x, s, p)
                    n = min(SLOTS, key=lambda t: math.hypot(SLOTS[t][0] - q[0], SLOTS[t][1] - q[1]))
                    ex, ey = SLOTS[n][0] - q[0], SLOTS[n][1] - q[1]
                    along, side = ex * fw[0] + ey * fw[1], ex * rt[0] + ey * rt[1]
                    cost += min(1.0, side * side + 0.4 * along * along)
                    got.add(n)
                    k = 1.0 / max(1.0, math.hypot(ex, ey))
                    dx += ex * k
                    dy += ey * k
                cost /= len(obs)
                c = cost if near is None else cost + 0.12 * ((p[0] - near[0]) ** 2 + (p[1] - near[1]) ** 2) + (turn / 60.0) ** 2 * 0.3
                if best is None or c < best[0]:
                    best = (c, p, turn, len(got), cost)
                p = (p[0] + dx / len(obs), p[1] + dy / len(obs))
    return best


def way(p, goal):
    """Droga miedzy stolami: przejsciem wzdluz, najblizszym przejsciem w poprzek i znowu wzdluz."""
    here, there = (LANE if p[0] > 0 else -LANE), (LANE if goal[0] > 0 else -LANE)
    out = []
    if here != there:
        y = min(CROSS, key=lambda c: abs(p[1] - c) + abs(goal[1] - c))
        out = [(here, y), (there, y)]
    elif (p[1] > CROSS[0] + 0.3) != (goal[1] > CROSS[0] + 0.3):
        out = [(here, CROSS[0])]
    out.append(goal)
    return [q for i, q in enumerate(out) if i == len(out) - 1 or math.hypot(q[0] - p[0], q[1] - p[1]) > 0.35]


def length(p, goal):
    n = 0.0
    for q in way(p, goal):
        n += math.hypot(q[0] - p[0], q[1] - p[1])
        p = q
    return n


class Feet:
    """Klawiatura i mysz, ktore przy okazji licza kroki: po puszczeniu klawisza chodzenia polozenie sie przesuwa."""
    WAY = {M.KEY_FORWARD: 0.0, M.KEY_RIGHT: 90.0, M.KEY_LEFT: -90.0}

    def __init__(self, inp, who):
        self._inp, self._who, self._t = inp, who, {}

    def __getattr__(self, k):
        return getattr(self._inp, k)

    def key_down(self, name):
        self._inp.key_down(name)
        if name in self.WAY:
            self._t[name] = self._who.now()

    def key_up(self, name):
        self._inp.key_up(name)
        t, w = self._t.pop(name, None), self._who
        if t is not None and w.pos is not None:
            a, d = math.radians(w.deg() + self.WAY[name]), w.v * (w.now() - t)
            w.pos = (w.pos[0] + math.sin(a) * d, w.pos[1] + math.cos(a) * d)


class Auto(M.Macro):
    """Makro z trybem automatycznym. Wszystko, co dotyczy tras, jest bez zmian w M.Macro."""
    pos = None                       # gdzie stoi (x, y) w pokoju; None = nie w trybie automatycznym
    on_table = None                  # wywolywane po obejrzeniu stolu: (stol, rosliny, wiatrak, pompa, lampa)
    slot = None                      # przy ktorym stole jest
    live = None                      # w marszu: gdzie mniej wiecej jest w tej chwili (do mapki)
    lost = 0                         # ile razy z rzedu nie doszlo do stolu

    def __init__(self, screen, inp, reader=None, eyes=None):
        super().__init__(screen, inp, reader)
        self.eyes = eyes or Eyes(screen, self.rd)
        self.h0 = 0.0                # kierunek w pokoju, gdy yaw = 0
        self.v = 3.4                 # predkosc chodu w m/s, poprawiana po drodze
        self.refs = []               # paski kompasu z rozgladania sie: (stopnie, pasek)
        self.tab = {}                # stol -> {"has": czy stoi, "kind", "plants", "boost", "at": kiedy zebrany}

    # ---- kierunek i polozenie ------------------------------------------------------------
    def deg(self):
        return self.h0 + self.yaw * 360.0 / self.c360

    def turn_counts(self, n, slow=1.0):
        """W trybie automatycznym obrot jest plynny jak reka gracza: lagodnie rusza i hamuje, za kazdym razem w innym tempie,
        po lekkim luku w pionie, a przy wiekszym obrocie dojezdza do celu osobnym, malym ruchem. Trasy krec sie po staremu."""
        if self.pos is None:
            return super().turn_counts(n, slow)
        deg = abs(n) * 360.0 / self.c360
        rest = 0
        if deg > 25:
            rest = int(round(n * random.uniform(-0.012, 0.03)))
        self._glide(n - rest, (0.17 + 0.052 * math.sqrt(deg) + 0.0016 * deg) * slow, deg)
        if rest:
            self.sleep(random.uniform(0.02, 0.07))
            self._glide(rest, 0.16 + 0.07 * math.sqrt(abs(rest) * 360.0 / self.c360), 0.0)

    def _glide(self, n, dur, deg):
        if n == 0:
            return
        dur *= random.uniform(0.85, 1.25) * M.SPEED
        skew = random.uniform(0.85, 1.2)                         # szczyt predkosci raz wczesniej, raz pozniej
        bow = random.uniform(-0.012, 0.012) * min(deg, 60.0) * self.c360 / 360.0
        wave, phase = random.uniform(0.0, 0.012), random.uniform(0.0, 6.28)
        t0 = self.now()
        sx = sy = 0
        while True:
            u = (self.now() - t0) / dur
            if u >= 1.0:
                break
            w = u ** skew
            e = w * w * w * (10.0 - 15.0 * w + 6.0 * w * w)
            e += wave * math.sin(math.pi * u) * math.sin(5.0 * u + phase)
            x, y = int(round(n * e)), int(round(bow * math.sin(math.pi * u)))
            self.inp.move_rel(x - sx, y - sy)
            sx, sy = x, y
            self.sleep(random.uniform(0.004, 0.009))
        self.inp.move_rel(n - sx, -sy)
        self.yaw += n

    def face(self, deg):
        """Obroc sie w kierunku deg (w pokoju) krotsza droga i sprawdz to na kompasie."""
        self.turn_counts(self.deg2c(norm(deg - self.deg())))
        self.sleep(0.12)
        if self.sync() and abs(norm(deg - self.deg())) > 1.5:
            self.turn_counts(self.deg2c(norm(deg - self.deg())))
            self.sleep(0.08)

    def sync(self):
        """Gra gubi czasem ruch myszy: prawdziwy kierunek odczytaj z kompasu."""
        if not self.refs:
            return False
        now = self.deg()
        for d, prof in sorted(self.refs, key=lambda r: abs(norm(r[0] - now)))[:2]:
            s, c, margin = M.profile_match(prof, self.rd.compass(), 100)
            if c >= M.HEADING_MIN and margin >= M.HEADING_MARGIN:
                off = norm(d - s / M.PX_PER_DEG - now)
                if abs(off) < 25:
                    self.yaw += self.deg2c(off)
                    return True
        return False

    def note(self, used):
        for n, kind in used.items():
            t = self.tab[n]
            t["seen"] = t.get("seen", 0) + 1
            if t["seen"] > 1:                        # jedno spojrzenie moze sie pomylic
                t["has"] = True
            t["kind"] = kind

    def look(self, reach=1.6):
        """Stoj i popatrz: popraw polozenie. Zwraca {stol: rodzaj ikony}."""
        got = locate(self.deg(), self.eyes.icons(), self.pos, reach)
        if not got:
            return {}
        self.pos = got[0]
        self.note(got[1])
        return got[1]

    def scan(self):
        """Pelny obrot z nierownymi przystankami: [(stopnie, ikony)]; po drodze zapamietuje kompas."""
        looks, self.refs, yaw = [], [], self.yaw
        parts = [random.uniform(0.8, 1.15) for _i in range(13)]
        side, turn, done, gone = random.choice((-1, 1)), 0.0, 0, sum(parts)
        for part in parts:
            self.sleep(random.uniform(0.13, 0.24))
            looks.append((self.deg(), self.eyes.icons()))
            self.refs.append((self.deg(), self.rd.compass()))
            turn += part
            n = int(round(side * self.c360 * turn / gone))
            self.turn_counts(n - done)
            done = n
        self.yaw = yaw
        self.sleep(0.15)
        self.sync()
        return looks

    def orient(self):
        """Na starcie stoi przy sejfie: rozejrzyj sie i ustal, gdzie sa stoly i jak jest obrocony pokoj."""
        self.status = _("Rozgląda się")
        log(_("Tryb automatyczny: rozglądam się po pokoju..."))
        self.h0, self.yaw, self.pos = 0.0, 0, SAFE
        looks, near = self.scan(), SAFE
        if not any(ic for _d, ic in looks):          # stoly sa daleko: podejdz na srodek i popatrz jeszcze raz
            near = (0.0, CROSS[0])
            self.leg(near)
            looks = self.scan()
        if not any(ic for _d, ic in looks):
            raise Stop(_("nie widzę żadnej ikony nad stołami. Stań przy sejfie, wyceluj w niego i ustaw kamerę poziomo"))
        starts = [(near[0] + a, near[1] + b) for a in (-0.4, 0.0, 0.4) for b in (-0.3, 0.2)]
        best = fit(looks, starts, range(-36, 37, 3), near)
        best = fit(looks, [best[1]], [best[2] + d * 0.5 for d in range(-6, 7)], near)
        if best[4] > 0.35:
            raise Stop(_("ten pokój wygląda inaczej, niż znam (stoły stoją gdzie indziej). Użyj trybu tras"))
        self.pos, self.h0 = best[1], best[2]
        self.refs = [(d + best[2], p) for d, p in self.refs]
        for d, ic in looks:
            got = locate(d + self.h0, ic, self.pos)
            if got:
                self.note(got[1])
        log(_("Widzę stoły: %s.") % ", ".join(str(M.TABLE_NO[n]) for n in self.order() if self.tab[n]["has"]))

    def relocate(self):
        """Zgubilem sie: rozejrzyj sie i policz polozenie od nowa."""
        log(_("Nie jestem pewien, gdzie stoję - rozglądam się..."))
        h0, refs = self.h0, self.refs
        looks = [x for x in self.scan() if x[1]]
        self.h0, self.refs = h0, refs
        if not looks:
            return False
        ways = []
        for x in range(-3, 4):
            for y in range(-6, 4):
                f = fit(looks, [(x * LANE, y * 0.8)], (0,), None)
                ways.append((f[4] + self.odd(looks, f[1]) + 0.05 * math.hypot(f[1][0] - self.pos[0], f[1][1] - self.pos[1]), f[1], f[4]))
        best = min(ways)
        if best[2] > 0.3:
            return False
        self.pos = best[1]
        return True

    def odd(self, looks, p):
        """Jak bardzo to, co widac po pelnym obrocie, nie pasuje do znanych stolow, gdyby postac stala w p."""
        bad, seen = 0.0, {}
        for d, ic in looks:
            got = locate(d, ic, p, 1.2)
            if got:
                seen.update(got[1])
        for n, t in self.tab.items():
            far = math.hypot(SLOTS[n][0] - p[0], SLOTS[n][1] - p[1])
            if t["has"] and n not in seen and 1.0 < far < 3.2:
                bad += 0.25
            if not t["has"] and n in seen:
                bad += 0.25 if t["has"] is False else 0.08
            if t["has"] and n in seen and (t["kind"] == 2) != (seen[n] == 2):
                bad += 0.15
        return bad

    # ---- chodzenie -------------------------------------------------------------------------
    def leg(self, goal, tol=0.3):
        """Idz prosto do punktu. W marszu co chwile patrzy na ikony, wiec wie, ile naprawde przeszlo i czy cos nie blokuje."""
        blocked = 0
        for _try in range(12):
            dx, dy = goal[0] - self.pos[0], goal[1] - self.pos[1]
            dist = math.hypot(dx, dy)
            if dist <= tol:
                return True
            self.face(math.degrees(math.atan2(dx, dy)))
            a = math.radians(self.deg())
            ux, uy = math.sin(a), math.cos(a)
            p0, at, side = self.pos, 0.0, 0.0        # at = ile metrow przeszlo do chwili t1, side = ile zeszlo w bok
            t0 = t1 = looked = last = self.now()
            slow, fixed, stuck, last_at = 0, 0, False, 0.0
            eye = self.close((ux, uy))               # czy w tym kierunku powinno byc widac jakis stol
            self.inp.key_down(M.KEY_FORWARD)
            try:
                while True:
                    self.sleep(0.015)
                    t = self.now()
                    left = dist - at - self.v * (t - t1)
                    gone = dist - left
                    self.live = (p0[0] + ux * gone + uy * side, p0[1] + uy * gone - ux * side)
                    if left <= self.v * 0.06 or t - t0 > 4.0:
                        break
                    if left > self.v * 0.3 and t - looked > 0.09 and t - t0 > 0.15:
                        gone = at + self.v * (t - t1)
                        here = (p0[0] + ux * gone + uy * side, p0[1] + uy * gone - ux * side)
                        got = locate(self.deg(), self.eyes.icons(), here, 1.45)
                        looked = self.now()
                        if not got:                  # bez ikon nie idz daleko na pamiec: przejscia sa do siebie podobne
                            if self.v * (looked - t1) > 1.1 and (fixed or eye):
                                break
                            continue
                        self.note(got[1])
                        ex, ey = got[0][0] - p0[0], got[0][1] - p0[1]
                        at, side, t1 = ex * ux + ey * uy, ex * uy - ey * ux, t
                        slow = slow + 1 if t - last > 0.15 and at - last_at < 0.3 * self.v * (t - last) else 0
                        last, last_at, fixed = t, at, fixed + 1
                        if slow > 1:                 # nogi ida, postac stoi: cos zagradza droge
                            stuck = True
                            break
                        if abs(side) > 0.4:          # schodzi na bok: stan i wyceluj od nowa
                            break
            finally:
                self.inp.key_up(M.KEY_FORWARD)
            t = self.now()
            gone = self.v * (t - t1)
            half = min(0.7, gone / 2) if gone > 0.8 and eye else 0.0          # nie wiadomo, czy nogi szly: szukaj od polowy
            gone = max(0.0, at + gone - half)
            self.pos = (p0[0] + ux * gone + uy * side, p0[1] + uy * gone - ux * side)
            self.sleep(0.18)
            seen = self.look(1.45) or self.look(1.45)
            self.live = None
            if not seen:
                self.pos = (self.pos[0] + ux * half, self.pos[1] + uy * half)
            real = (self.pos[0] - p0[0]) * ux + (self.pos[1] - p0[1]) * uy
            if seen and t - t0 > 0.6 and real > 0.7 and not stuck:
                self.v = max(2.0, min(6.5, 0.5 * self.v + 0.5 * real / (t - t0)))
            if stuck or (seen and self.v * (t - t0) > 0.5 and real < 0.35 * self.v * (t - t0)):
                blocked += 1
                if blocked > 5:
                    return False
                self.dodge(blocked)
            elif not seen and not fixed and dist > 1.0:
                self.glance()
        return False

    def close(self, way):
        """Czy patrzac w te strone powinno sie widziec znany stol?"""
        for n in SLOTS:
            dx, dy = SLOTS[n][0] - self.pos[0], SLOTS[n][1] - self.pos[1]
            z = dx * way[0] + dy * way[1] + CAM_BACK
            if self.tab[n]["has"] and 1.0 < z < 5.6 and abs(dx * way[1] - dy * way[0] - CAM_SIDE) < z * 0.7:
                return True
        return False

    def glance(self):
        """Szedl, nie widzac zadnej ikony: spojrz na najblizszy znany stol, zeby poprawic policzone kroki."""
        near = [n for n in SLOTS if self.tab[n]["has"] and 1.2 < math.hypot(SLOTS[n][0] - self.pos[0], SLOTS[n][1] - self.pos[1]) < 3.6]
        if near:
            turn = lambda n: norm(math.degrees(math.atan2(SLOTS[n][0] - self.pos[0], SLOTS[n][1] - self.pos[1])) - self.deg())
            self.face(self.deg() + turn(min(near, key=lambda n: abs(turn(n)))))
            self.look(1.6)

    def dodge(self, n):
        """Obejdz przeszkode: krok w bok (za kazdym razem w druga strone i troche dalej), potem kawalek do przodu."""
        for key, dist in ((M.KEY_RIGHT if n % 2 else M.KEY_LEFT, 0.35 + 0.3 * n), (M.KEY_FORWARD, 0.9)):
            self.inp.key_down(key)
            try:
                self.sleep(dist / self.v)
            finally:
                self.inp.key_up(key)
            self.sleep(random.uniform(0.1, 0.16))
            self.look(1.3)

    def go(self, goal):
        for again in range(3):
            if all(self.leg(q, 0.3 if q == goal else 0.35) for q in way(self.pos, goal)):
                return True
            if again == 2 or not self.relocate():
                break
        return False

    def stands(self, n):
        """Miejsca, z ktorych widac ramke stolu: [(punkt, w ktora strone patrzec)]."""
        x, y = SLOTS[n]
        return [((x + s * LANE, y), -90.0 * s) for s in (1, -1) if abs(x + s * LANE) < 2.0]

    def to_table(self, n):
        """Dojdz do stolu. Zwraca True, gdy widac jego ramke."""
        name, t = self.name(n), self.tab[n]
        self.status = _("Idzie: ") + name
        for again in (0, 1, 2):
            stand, deg = min(self.stands(n), key=lambda s: length(self.pos, s[0]))
            if not self.go(stand):
                continue
            self.face(deg)
            self.pause(0.1, 0.2)
            self.slot = n
            if self.state() in self.TABLE:
                self.lost = 0
                return True
            seen = self.look()
            if math.hypot(stand[0] - self.pos[0], stand[1] - self.pos[1]) > 0.45:
                continue
            if n not in seen and (not t["has"] or t.get("seen", 0) < 8 or again):
                if not t["has"] or again:
                    if t["has"] is None or t.get("seen", 0) < 8:
                        t["has"] = False             # nie ma tu stolu
                        return False
                    break
                continue
            if self.walk_until(self.TABLE, 0.3) or self.side_search(self.TABLE) or self.seek(self.TABLE):
                self.sync()
                self.look()
                self.lost = 0
                return True
            self.look()
        self.lost += 1
        if self.lost > 2 or not self.relocate():
            raise Stop(_("nie doszedłem do: %s. Stań przy sejfie i włącz jeszcze raz albo użyj trybu tras") % name)
        log(_("%s: nie doszedłem tym razem - idę dalej.") % name.capitalize())
        return False

    def twin(self):
        """Czy z drugiego przejscia widok bylby taki sam? (stol B1 stoi miedzy nimi)"""
        return bool(self.tab["B1"]["has"] and (self.tab["C1"]["has"] or self.tab["A1"]["has"]))

    def to_safe(self):
        self.status = _("Idzie: ") + _("sejf")
        self.slot = "safe"
        want = ("single",)
        for again in range(4):
            if self.go(SAFE):
                self.face(0.0)
                self.pause(0.1, 0.2)
                if self.state() in want or self.walk_until(want, 0.35) or (again != 0 or not self.twin()) and (self.side_search(want) or self.seek(want)):
                    self.pos, self.lost = (self.pos[0], min(self.pos[1], 3.0)), 0
                    return
            if again == 0 and self.twin():           # przejscia wygladaja tak samo: moze to to drugie
                self.pos = (self.pos[0] - 2 * LANE, self.pos[1])
            elif again and not self.relocate():
                break
        raise Stop(_("nie znalazłem sejfu. Stań przy nim i włącz jeszcze raz albo użyj trybu tras"))

    # ---- stol ------------------------------------------------------------------------------
    @staticmethod
    def name(n):
        return _("stół %d") % M.TABLE_NO[n]

    @staticmethod
    def order():
        return sorted(SLOTS, key=lambda n: M.TABLE_NO[n])

    def pick_row(self, want):
        """Wybierz kolkiem wiersz ramki. Zwraca, czy jest wybrany."""
        for _try in range(5):
            r = self.eyes.row()
            if r is None or r == want:
                return r == want
            self.inp.wheel(-1 if want > r else 1)
            self.pause(0.12, 0.22)
        return False

    def open_panel(self, row, kind):
        """Otworz okno stolu z danego wiersza, przeczytaj je i zamknij. ESC tylko wtedy, gdy okno naprawde jest otwarte."""
        if not self.pick_row(row):
            return None
        self.tap(M.KEY_INTERACT)
        got = None
        end = self.now() + 1.8
        while self.now() < end:
            self.sleep(0.08)
            if self.eyes.panel():
                self.pause(0.25, 0.4)
                if self.eyes.panel() == kind:
                    got = self.eyes.plants() if kind == "plants" else self.eyes.boosts()
                break
        for _try in range(3):
            if not self.eyes.panel():
                break
            self.tap(M.KEY_CLOSE)
            self.pause(0.3, 0.45)
        end = self.now() + 1.2
        while self.state() not in self.TABLE and self.now() < end:
            self.sleep(0.06)
        return got

    def survey(self, n):
        """Pierwszy raz przy stole: jakie sa rosliny i co jest zamontowane."""
        self.status = _("Ogląda: ") + self.name(n)
        t = self.tab[n]
        plants = self.open_panel(1, "plants")
        self.pause(0.15, 0.3)
        boost = self.open_panel(2, "boost")
        self.pick_row(0)
        t["tries"] = t.get("tries", 0) + 1
        if plants is None or boost is None:
            log(_("%s: nie udało się przeczytać okna stołu.") % self.name(n).capitalize())
        t["plants"], t["boost"] = plants or t.get("plants"), boost or t.get("boost")
        if plants:
            count = [plants.count(k) for k in (0, 1, 2)]
            log(_("%s: zielone %d, fioletowe %d, złote %d.") % ((self.name(n).capitalize(),) + tuple(count)))
        if self.on_table and (plants or boost):
            self.on_table(n, plants, boost)

    def due(self, n):
        """Za ile sekund stol bedzie gotowy (None = nie wiadomo)."""
        t = self.tab[n]
        if t["at"] is None:
            return None
        return t["at"] + GROW[tuple(t.get("boost") or (0, 0, 0))] * 60.0 - self.now()

    def bare(self, n):
        t = self.tab[n]
        return t["has"] is False or t.get("plants") == [-1] * 6

    def visit(self, n, test):
        name = self.name(n)
        t = self.tab[n]
        if t.get("plants") is None and t.get("tries", 0) < 2:
            self.survey(n)
        self.pick_row(0)
        if self.bare(n):
            log(_("%s jest pusty - pomijam.") % name.capitalize())
            return
        due = self.due(n)
        if self.state() != "grow_ready" and not test and due is not None and due < 90:
            self.status = _("Czeka na ") + name
            self.wait_ready(max(20.0, due + 60.0))
        if self.state() == "grow_ready" and self.harvest(name):
            t["at"], t["kind"] = self.now(), 0
            self.got += 1
        else:
            log(_("%s jeszcze nie gotowy - %s") % (name.capitalize(), _("idę dalej.")))

    # ---- petla -----------------------------------------------------------------------------
    def lap(self, test=False):
        """Obejdz stoly, przy ktorych jest co robic, najkrotsza droga; potem sejf."""
        todo = [n for n in self.order() if not self.bare(n) and (self.due(n) is None or self.due(n) < 90)]
        self.got = 0
        while todo:
            n = min(todo, key=lambda s: min(length(self.pos, st[0]) for st in self.stands(s)))
            todo.remove(n)
            self.periodic_key_tick()
            if self.to_table(n):
                self.visit(n, test)
        if self.carrying:
            self.to_safe()
            self.deposit()
        return self.got

    def wait_next(self):
        """Stan przy stole, ktory bedzie gotowy pierwszy, i czekaj na niego."""
        left = [n for n in self.order() if not self.bare(n)]
        if not left:
            raise Stop(_("wszystkie stoły są puste - nie ma czego zbierać"))
        blind = [n for n in left if self.due(n) is None]
        self.turn_no = getattr(self, "turn_no", -1) + 1
        n = blind[self.turn_no % len(blind)] if blind else min(left, key=self.due)
        if not self.to_table(n):
            return
        self.pick_row(0)
        self.status = _("Czeka na ") + self.name(n)
        due = self.due(n)
        log(_("Czekam przy: %s.") % self.name(n) if due is None else _("Czekam przy: %s (jeszcze ok. %d min).") % (self.name(n), max(1, round(due / 60.0))))
        if not self.wait_ready(180.0 if blind else max(30.0, due + 120.0)) and not blind:
            self.tab[n]["at"] = None                 # rosnie dluzej, niz wychodzi z ulepszen: dalej sprawdzaj co jakis czas

    def run_auto(self, test=False):
        self.yaw, self.legs, self.leg_time, self.carrying = 0, [], {}, False
        self.tab = {n: {"has": None, "kind": None, "at": None} for n in SLOTS}
        self.pos = self.slot = None
        if self.eyes.fn is None:
            raise Stop(_("tryb automatyczny nie działa w tej wersji programu"))
        self.prepare()
        st = self.state()
        if st != "single":
            raise Stop(_("w trybie automatycznym stań przy sejfie i wyceluj w niego, aż pokaże się „Open”; teraz widzę: %s") % M.STATE_TEXT.get(st, M.STATE_TEXT[None])[0])
        M.beep(1000, 80)
        self._z_last = self.now()
        self.lost, keys = 0, self.inp
        self.inp = Feet(keys, self)
        try:
            self.open_safe()                         # czy to na pewno sejf
            self.pause(0.3, 0.5)
            self.tap(M.KEY_CLOSE)
            if not self.wait_inventory(False, 2.0):
                self.tap(M.KEY_CLOSE)
                self.wait_inventory(False, 2.0)
            self.pause(0.3, 0.5)
            self.orient()
            while True:
                n = self.lap(test)
                if test:
                    self.to_safe()
                    log(_("TEST OK: obszedłem stoły i wróciłem do sejfu (zebrane: %d).") % n)
                    return
                if n:
                    self.cycles += 1
                    log(_("Cykl %d zrobiony.") % self.cycles)
                self.wait_next()
        finally:
            self.inp = keys
            self.pos = self.slot = self.live = None
