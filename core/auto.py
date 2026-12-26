# -*- coding: utf-8 -*-
"""Tryb automatyczny (eksperymentalny): bez nagranej trasy. Miedzy stolami chodzi
przejsciami z gotowych tras (te same odcinki, kompas i punkty kontrolne), ale samo sprawdza, ktore stoly stoja, co na nich
rosnie i kiedy bedzie gotowe, i samo wybiera, jak daleko isc. Zbieranie, sejf i kalibracja sa z macro.py."""
import ctypes
import math
import os
import random

import macro as M
from macro import _, log, Stop

SLOTS = ("A1", "B1", "C1", "A2", "B2", "C2")          # stoly 1-6: gotowa trasa na n stolow obchodzi pierwsze n
ICONS = (0, 85, 1920, 615)               # gdzie szukac ikon na ekranie
NEAR = (890, 420, 46, 100)              # ikona stolu, przed ktorym sie stoi: srodek x, ile w bok, szerokosc od - do
KINDS = ("grow", "ready", "empty")
ROW0, ROW_H = 648, 38                    # ramka opcji: gorna krawedz pierwszego wiersza, odstep wierszy
PLANT0, PLANT_STEP = (614, 340), 152     # lewy dolny rog pierwszej rosliny w oknie "Open"
BOOST_Y = 352
GROW = {(0, 0, 0): 60, (1, 0, 0): 54, (0, 1, 0): 53, (0, 0, 1): 48, (1, 1, 0): 48, (1, 0, 1): 44, (0, 1, 1): 43, (1, 1, 1): 40}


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


class Auto(M.Macro):
    """Makro z trybem automatycznym. Wszystko, co dotyczy tras, jest bez zmian w M.Macro."""
    ways = ()                        # szesc gotowych tras: na 1, 2, ... 6 stolow
    way = 0                          # ktora teraz idzie (0 = nie w trybie automatycznym)
    on_table = None                  # wywolywane po obejrzeniu stolu: (stol, rosliny, wiatrak, pompa, lampa)
    slot = None                      # przy ktorym stole jest
    soft = False                     # plynne obroty
    shot = False                     # czy byl juz zrzut okna stolu, ktorego nie zna
    lost = 0                         # ile razy z rzedu nie doszlo do stolu
    memo = {}                        # co pamieta program: "known" stoly z ostatniego sprawdzenia, "boost" ulepszenia, "age" sekundy od zbioru, "bare" puste
    known = False                    # czy pierwsze okrazenie wlasnie ustalilo, ktore stoly stoja
    LOOK = (240.0, 420.0)            # co ile zagladac do stolu, o ktorym nie wiadomo, kiedy bedzie gotowy

    def __init__(self, screen, inp, reader=None, eyes=None):
        super().__init__(screen, inp, reader)
        self.eyes = eyes or Eyes(screen, self.rd)
        self.tab = {}                # stol -> {"has": czy stoi, "plants", "boost", "at": kiedy zebrany, "look": kiedy zajrzec}

    # ---- obroty --------------------------------------------------------------------------
    def turn_counts(self, n, slow=1.0):
        """W trybie automatycznym obrot jest plynny jak reka gracza: lagodnie rusza i hamuje, za kazdym razem w innym tempie,
        po lekkim luku w pionie, a przy wiekszym obrocie dojezdza do celu osobnym, malym ruchem. Trasy krec sie po staremu."""
        if not self.soft:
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

    @property
    def check(self):
        """Czy zagladac w okna stolow (przelacznik na glownym ekranie, dziala od razu)."""
        return bool(getattr(M, "AUTO_CHECK", True))

    def mine(self):
        """Stoly do pokazania w programie: znalezione, a bez sprawdzania takze te z pamieci, do ktorych jeszcze nie doszlo."""
        return [n for n in SLOTS if self.tab[n]["has"] or (self.tab[n]["has"] is None and self.tab[n].get("sure"))]

    def recall(self):
        """Zacznij od tego, co pamieta program. Zwraca, na ile stolow ma byc pierwsze okrazenie."""
        known = [] if self.check else [n for n in SLOTS if n in (self.memo.get("known") or ())]
        for n in SLOTS:
            t, age = self.tab[n], (self.memo.get("age") or {}).get(n)
            t["boost"] = (self.memo.get("boost") or {}).get(n)
            if age is not None:
                t["at"] = self.now() - age
            if known:
                t["has"], t["sure"] = None if n in known else False, n in known
            t["poor"] = not self.check and n in (self.memo.get("bare") or ())
        self.fresh = not known                       # z pamieci sie tylko korzysta, a nowa lista powstaje przy sprawdzaniu
        return max([SLOTS.index(n) + 1 for n in known] or [len(SLOTS)])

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

    def open_panel(self, row):
        """Otworz okno stolu z danego wiersza, przeczytaj je i zamknij. Zwraca (ktore okno, co w nim jest) albo None.
        Ramka znika tylko wtedy, gdy cos sie otworzylo, wiec okno, ktorego makro nie zna, tez zostanie zamkniete:
        z otwartym oknem kamera sie nie obraca i cala dalsza droga jest zla."""
        if not self.pick_row(row):
            return None
        self.tap(M.KEY_INTERACT)
        got = kind = None
        end = self.now() + 1.8
        while self.now() < end:
            self.sleep(0.08)
            kind = self.eyes.panel()
            if kind:
                self.pause(0.25, 0.4)
                if self.eyes.panel() == kind:
                    got = kind, self.eyes.plants() if kind == "plants" else self.eyes.boosts()
                break
        blind = 0 if kind else 2                     # najwyzej dwa razy: gdyby okna nie bylo, drugie ESC zamknie menu gry
        for _try in range(4):
            if not self.eyes.panel():
                if self.state() in self.TABLE or not blind:
                    break
                blind -= 1
                if not self.shot:
                    self.shot = True
                    self.screen_shot("makro_harvest_stol.png")
            self.tap(M.KEY_CLOSE)
            self.pause(0.3, 0.45)
            end = self.now() + 0.9
            while self.state() not in self.TABLE and self.now() < end:
                self.sleep(0.06)
        return got

    def over(self):
        """Jaka ikona wisi nad stolem, przed ktorym stoi: "grow", "ready", "empty" albo None."""
        x0, side, least, most = NEAR
        near = [(abs(x - x0), k) for k, x, size in self.eyes.icons() if abs(x - x0) < side and least <= size <= most]
        return KINDS[min(near)[1]] if near else None

    def survey(self, n):
        """Pierwszy raz przy stole: jakie sa rosliny i co jest zamontowane."""
        self.status = _("Ogląda: ") + self.name(n)
        t = self.tab[n]
        empty = self.over() == "empty" and self.over() == "empty"
        seen = {}
        for row in (1, 2):
            got = self.open_panel(row)
            if got:
                seen[got[0]] = got[1]
            self.pause(0.15, 0.3)
        self.pick_row(0)
        plants, boost = seen.get("plants"), seen.get("boost")
        if plants is None and empty:
            plants = [-1] * 6                        # gra pokazuje nad stolem, ze nic na nim nie rosnie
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

    # ---- chodzenie: odcinki z gotowych tras ----------------------------------------------
    def take(self, n):
        """Wez gotowa trase na n stolow (kazda zaczyna sie przy stole 1) i ustaw kamere tak, jak na jej poczatku."""
        n = max(1, min(len(self.ways), n))
        if n == self.way:
            return
        self.way = n
        self.play = M.scale_route(self.ways[n - 1], self.c360)
        stops, spots = self.play["stops"], [x[:2] for x in self.play["map"]][1:]
        self.where = [spots.pop(0) if x["type"] == "table" else x["type"] for x in stops]
        self._gate_ref = {i: x["gates"] for i, x in enumerate(stops) if isinstance(x.get("gates"), dict)}
        self.home_ref = None
        self.at = (0, False, 0.0, 0.0)
        self.home_align()

    def in_front(self):
        """Czy na wprost widac ikone stolu? Wtedy stol jest, tylko celownik na niego nie trafil."""
        x0, side, least, most = NEAR
        return any(abs(x - x0) < side and least <= size <= most for _k, x, size in self.eyes.icons())

    def reach(self, seg, n):
        """Koniec odcinka przy stole: popraw kierunek i sprawdz ramke. Inaczej niz przy trasach brak stolu to nie blad."""
        t, name = self.tab[n], self.name(n)
        self.pause(0.1, 0.2)
        self.fix_heading(seg.get("compass"))
        if self.state() in self.TABLE:
            t["has"], self.lost = True, 0
            return True
        if t["has"] is False:
            return False                             # juz wiadomo, ze nic tu nie stoi
        if t["has"] is None and not self.in_front():
            self.pause(0.15, 0.25)
            if not self.in_front() and not self.seek(self.TABLE):
                t["has"] = False
                log(_("Tu nie ma stołu: %s - idę dalej.") % name)
                return False
        if self.state() in self.TABLE or self.walk_until(self.TABLE, 0.7) or self.side_search(self.TABLE) or self.seek(self.TABLE):
            self.fix_heading(seg.get("compass"))
            if self.state() in self.TABLE or self.walk_until(self.TABLE, 0.5):
                t["has"], self.lost = True, 0
                return True
        self.lost += 1
        if self.lost > 1:
            raise Stop(_("nie doszedłem do: %s. Stań przy stole 1 i włącz jeszcze raz albo użyj trybu tras") % name)
        log(_("%s: nie doszedłem tym razem - idę dalej.") % name.capitalize())
        return False

    def lap(self, test=False):
        """Jedno okrazenie: stoly na trasie, sejf, z powrotem do stolu 1. Zbiera to, co gotowe."""
        for i, seg in enumerate(self.play["stops"]):
            n = self.where[i]
            self.slot = None
            self.periodic_key_tick()
            self.at = (i + 1, True, self.now(), float(seg.get("dur") or 1.0))
            self.play_segment(seg, _("sejf") if n == "safe" else self.name("A1" if n == "home" else n), None, i)
            self.at = (i + 1, False, 0.0, 0.0)
            if n == "safe":
                if self.carrying:
                    self.arrive(seg, ("single",), _("sejf"))
                    self.deposit()
                else:                                # nie ma czego odlozyc: sejf nie jest potrzebny, tylko dobry kierunek
                    self.pause(0.1, 0.2)
                    self.fix_heading(seg.get("compass"))
            elif n == "home":
                self.arrive(seg, self.TABLE, self.name("A1"))
                self.home_align(after_lap=True)
                self.legs = []
            elif self.reach(seg, n):
                self.slot = n
                self.visit(n, test)
            elif n == "A2" and self.tab[n]["has"] is False and i == 0:
                for k in SLOTS[3:]:                  # gra stawia stoly po kolei: bez stolu 4 nie ma tez 5 i 6
                    self.tab[k]["has"] = False
                return self.step_back(seg)
        self.at = (0, False, 0.0, 0.0)
        self.slot = "A1"
        return True

    def step_back(self, seg):
        """Zaraz za stolem 1 nic nie stoi: wroc do niego krokiem w bok, zanim droga sie rozjedzie."""
        held, down, dy = {M.KEY_LEFT: 0.0, M.KEY_RIGHT: 0.0}, {}, 0
        for e in seg["events"]:
            if e[1] == "m":
                dy += e[3]
            elif e[1] == "d":
                down[e[2]] = e[0]
            elif e[2] in held:
                held[e[2]] += e[0] - down.pop(e[2], e[0])
        left = held[M.KEY_LEFT] > held[M.KEY_RIGHT]
        key, most = (M.KEY_RIGHT if left else M.KEY_LEFT), max(held.values()) * 1.4 + 0.3
        self.inp.move_rel(0, -dy)
        t0 = self.now()
        self.inp.key_down(key)
        try:
            while self.state() not in self.TABLE and self.now() - t0 < most:
                self.sleep(0.03)
            self.sleep(random.uniform(0.12, 0.2))
        finally:
            self.inp.key_up(key)
        if self.state() not in self.TABLE and not (self.walk_until(self.TABLE, 0.5) or self.side_search(self.TABLE) or self.seek(self.TABLE)):
            raise Stop(_("nie doszedłem do: %s. Stań przy stole 1 i włącz jeszcze raz albo użyj trybu tras") % self.name("A1"))
        self.at, self.slot, self.way = (0, False, 0.0, 0.0), "A1", 0
        return False

    # ---- petla -----------------------------------------------------------------------------
    def visit(self, n, test=False):
        """Przy stole: pierwszy raz go obejrzyj, zbierz, jesli gotowy, a jak brakuje chwili, poczekaj."""
        name, t = self.name(n), self.tab[n]
        ready = self.state() == "grow_ready"
        if self.check and t.get("plants") is None and t.get("tries", 0) < 2:
            self.survey(n)
            ready = self.state() == "grow_ready"
        due = self.due(n)
        if not ready and not test and due is not None and due < 90:
            self.status = _("Czeka na ") + name
            ready = self.wait_ready(max(20.0, due + 60.0))
        if ready and self.cut(n):
            return
        if self.bare(n):
            if not t.get("told"):
                t["told"] = True
                log(_("%s jest pusty - pomijam.") % name.capitalize())
            return
        if due is None or due < 90:                  # nie wiadomo, ile zostalo (albo rosnie dluzej, niz wychodzi z ulepszen)
            t["at"], t["look"] = None, self.now() + random.uniform(*self.LOOK) * (3 if t.get("poor") else 1)
        log(_("%s jeszcze nie gotowy - %s") % (name.capitalize(), _("idę dalej.")))

    def cut(self, n):
        """Zbierz stol i zapamietaj, kiedy to bylo."""
        t = self.tab[n]
        if not self.harvest(self.name(n)):
            return False
        t["at"], t["look"], t["poor"] = self.now(), None, False
        if t.get("plants") == [-1] * 6:              # byl pusty, a jednak cos uroslo: obejrzyj go jeszcze raz
            t["plants"], t["tries"] = None, 0
        self.got += 1
        return True

    def when(self, n):
        """Za ile sekund warto zajrzec do stolu."""
        due = self.due(n)
        return due if due is not None else (self.tab[n].get("look") or 0.0) - self.now()

    def wait_next(self):
        """Czekaj przy stole 1, az bedzie po co isc. Zwraca, na ile stolow ma byc nastepne okrazenie."""
        mine = [n for n in self.order() if self.tab[n]["has"] and not self.bare(n)]
        if not mine:
            raise Stop(_("wszystkie stoły są puste - nie ma czego zbierać"))
        others = [n for n in mine if n != "A1"]
        told, since = False, None
        while True:
            now = [n for n in others if self.when(n) <= 0]
            soon = [n for n in others if 0 < self.when(n) <= 240]
            if now or self.carrying:
                since = since or self.now()
                if not soon or self.now() - since > 300:     # za chwile bedzie gotowy nastepny: idz raz, a nie dwa razy
                    break
            if not told and not self.carrying:
                told = True
                left = [self.due(n) for n in mine if self.due(n) is not None]
                log(_("Czekam przy: %s (jeszcze ok. %d min).") % (self.name("A1"), max(1, round(min(left) / 60.0))) if left else _("Czekam przy: %s.") % self.name("A1"))
            self.status = _("Czeka na ") + self.name(min([n for n in mine if self.due(n) is not None] or ["A1"], key=lambda n: self.due(n) or 0.0))
            left = min([self.when(n) for n in others if self.when(n) > 0] or [60.0])
            self.at_home = True
            try:
                ready = self.wait_ready(max(1.0, min(left, 60.0)))
            finally:
                self.at_home = False
            if ready:
                self.cut("A1")
        far = [n for n in others if self.when(n) <= 90]
        return max([1] + [SLOTS.index(n) + 1 for n in far])

    def run_auto(self, test=False):
        self.yaw, self.legs, self.leg_time, self.carrying = 0, [], {}, False
        self.tab = {n: {"has": None, "at": None} for n in SLOTS}
        self.way, self.slot, self.lost, self.known, self.shot = 0, None, 0, False, False
        self.room = self.aside = self.hint = None
        if self.eyes.fn is None or len(self.ways) != len(SLOTS):
            raise Stop(_("tryb automatyczny nie działa w tej wersji programu"))
        self.prepare()
        st = self.state()
        if st not in self.TABLE:
            raise Stop(_("stań przy stole 1 z celownikiem na stole (ma być widać ramkę 'Harvest'); teraz widzę: %s") % st)
        M.beep(1000, 80)
        self._z_last = self.now()
        self._step_next, self.blind, self._home_last, self.kept = None, None, -99.0, 0
        self.soft = True
        try:
            log(_("Tryb automatyczny: pierwsze okrążenie, sprawdzam, które stoły masz.") if self.check else _("Tryb automatyczny: bez sprawdzania stołów, od razu zbieram."))
            self.take(self.recall())
            self.tab["A1"]["has"], self.slot = True, "A1"
            first, self.got = True, 0
            self.visit("A1", test)
            while True:
                if not self.lap(test):
                    self.take(3)
                    continue
                if first:
                    first, self.known = False, self.fresh
                    log(_("Widzę stoły: %s.") % ", ".join(str(M.TABLE_NO[n]) for n in self.order() if self.tab[n]["has"]))
                if test:
                    log(_("TEST OK: obszedłem stoły i wróciłem do stołu 1 (zebrane: %d).") % self.got)
                    return
                if self.got:
                    self.cycles += 1
                    log(_("Cykl %d zrobiony.") % self.cycles)
                self.got = 0
                self.take(self.wait_next())
        finally:
            self.soft, self.way, self.slot = False, 0, None
