# -*- coding: utf-8 -*-
"""Samo makro: czyta ekran gry, naciska klawisze, rusza mysza, chodzi po trasie. Okno, ustawienia, trasy na liscie,
aktualizacje i cala reszta programu sa w Ruscie (src/); rozmawia z nimi bridge.py."""
import array
import collections
import ctypes
import json
import math
import operator
import os
import random
import re
import sys
import threading
import time
import zlib
import base64

# =====================================================================================
#  USTAWIENIA  (wspolrzedne dla okna 1920x1080; inne rozmiary 16:9 skaluja sie same)
#  Rzeczy oznaczone [GUI] zmienia sie w okienku; przysyla je program (bridge.py).
# =====================================================================================
KEY_START, KEY_CALIB, KEY_DIAG, KEY_QUIT = "F8", "F7", "F6", "F9"
KEY_TEST = "F5"             # test trasy: kilka okrazen od razu, bez czekania na gotowy zbior
KEY_RECORD = "F4"           # nagrywanie trasy: start, a potem "zapisz ten stol / sejf" przy kazdym punkcie
KEY_FINISH = "F3"           # nagrywanie trasy: "wrocilem pod stol 1 - koniec"

KEY_INTERACT = "E"          # klawisz interakcji
KEY_FORWARD = "W"           # chodzenie do przodu
KEY_BACK = "S"              # krok w tyl - tylko przy szukaniu sejfu
KEY_LEFT, KEY_RIGHT = "A", "D"   # krok w bok - tylko do szukania ramki, gdy po dojsciu do celu jej nie widac
REC_KEYS = ("W", "A", "S", "D", "SHIFT", "SPACE", "CTRL", "C")   # klawisze ruchu zapisywane przy nagrywaniu trasy
USE_ROUTE = True            # [GUI] jesli jest nagrana trasa - chodz po niej zamiast po wyliczonych obrotach
KEEP_AWAKE = True           # [GUI] gdy makro dziala, popros Windows, zeby nie usypial komputera ani nie gasil ekranu
AWAKE_EVERY = (45.0, 75.0)  # co ile sekund (losowo z zakresu) przypominac Windowsowi podczas czekania, ze ktos jest
KEY_PERIODIC = "Z"          # klawisz klikany co jakis czas, gdy makro dziala
Z_EVERY_MIN = 3.0           # [GUI] co ile minut klikac KEY_PERIODIC (0 = wylaczone)
STEPS = True                # [GUI] podczas czekania przy stole 1 co jakis czas krok i od razu krok z powrotem
STEPS_EVERY = (120.0, 420.0)   # co ile sekund (losowo z zakresu)
SWAP = False                # [GUI] pelny sejf: wyrzuc z niego tansze ziolo, zeby zmiescilo sie drozsze z plecaka
SWAP_BAG = False            # [GUI] a gdy w plecaku braknie miejsca na nastepne zbiory, wyrzuc tez z niego najtansze (nigdy zlote)
KEY_CLOSE = "ESC"           # zamkniecie ekwipunku
KEY_QUICK = "CTRL"          # szybkie przenoszenie (Ctrl + klik)

HARVEST_MODE = "hold"       # [GUI] "hold" = trzymaj E az pasek dojdzie do konca, "tap" = jedno klikniecie E
HARVEST_MAX = 12.0          # maks. sekund na jeden zbior

TURN_TABLE2 = -174.0        # [GUI] obrot od stolu 1 do stolu 2 w stopniach (minus = w lewo)
TURN_SAFE = -78.0           # [GUI] obrot od stolu 2 do sejfu
WAIT_TABLES = True          # [GUI] przy kazdym kolejnym stole czekaj, AZ bedzie gotowy (bez limitu), dopiero potem dalej
TABLE2_WAIT = 20.0          # gdy WAIT_TABLES = False: ile sekund czekac przy kolejnym stole, zanim go pominie
WALK_MAX = 2.4              # maks. sekund marszu do celu, zanim zacznie sie rozgladac
WALK_EXTRA = (0.08, 0.18)   # ile jeszcze podejsc po pojawieniu sie ramki (sekundy, losowo z zakresu)
RETURN_PART = 1.0           # powrot po sladach: jaka czesc czasu kazdego odcinka przejsc z powrotem (1.0 = caly)
TEST_LAPS = 3               # [GUI] ile okrazen robi test trasy (F5)
GATE_SYNC = True            # pilnuj punktow kontrolnych w marszu (ramka pojawia sie / znika), zeby trasa sie nie rozjezdzala
GATE_MIN, GATE_MAX = 0.03, 0.35   # poprawka kroku: mniejszych roznic (s) nie ruszaj, wiekszych nie ufaj
GATE_TOTAL = 0.8            # najwieksza suma poprawek w jednym odcinku (s)
MOVE_KEYS = ("W", "A", "S", "D")
HEADING_FAR = 75.0          # najwiekszy blad kierunku (stopnie), jaki makro poprawia na podstawie calego kompasu
HEADING_MIN, HEADING_MARGIN = 0.82, 0.08   # kompas: minimalna zgodnosc i przewaga nad dopasowaniem "o jedna liczbe obok"

BAG_ROWS = 3                # ile gornych rzedow plecaka sprawdzac (woreczki = sloty z kolorowym tlem)
UI_MOUSE = "abs"            # "abs" = kursor w ekwipunku ustawiany pozycja ekranu; "rel" = ruchem wzglednym

COUNTS_PER_360 = None       # czulosc: ile "krokow" myszy na pelny obrot. None = zmierz automatycznie z kompasu.
PX_PER_DEG = 3.5            # kompas u gory: 52.5 px na 15 stopni przy 1080p

SPEED = 1.0                 # [GUI] mnoznik pauz (1.3 = wolniej i spokojniej)
HERE = os.environ.get("HARVEST_HERE") or os.getcwd()               # folder programu: dziennik, trasy, zrzuty
LOG_FILE = os.path.join(HERE, "makro_harvest_log.txt")
ROUTES_DIR = os.path.join(HERE, "trasy")                          # wszystkie trasy: jedna = jeden plik

# Teksty w kodzie sa po polsku; tlumaczenia (lang/*.json) i przypisane klawisze przysyla program.
LANG = "pl"
TEXTS = {}
_KEYMAP = {}
_KEY_RE = re.compile(r"\bF(?:1[0-2]|[1-9])\b")


def _(text):
    """Tekst w wybranym jezyku, z klawiszami takimi, jakie sa przypisane (F8 -> np. F10)."""
    t = TEXTS.get(text, text)
    if any(k != v for k, v in _KEYMAP.items()):
        t = _KEY_RE.sub(lambda m: _KEYMAP.get(m.group(0), m.group(0)), t)
    return t


# ---- geometria interfejsu gry (1920x1080) -------------------------------------------------------------------------
PROMPT_REGION = (980, 596, 290, 190)        # tu szukana jest limonkowa ramka opcji (x, y, szer, wys)
SPOT_REGIONS = ((300, 230, 330, 288), (1180, 230, 440, 288))   # tlo po lewej i prawej: po nim widac, czy postac stoi tam, gdzie stala
SPOT_BAND = 96                              # kazde tlo dzieli sie na 3 pasy tej wysokosci
SPOT_NEAR = 5                               # tyle punktow roznicy to jeszcze to samo miejsce
LOST_MAX = 300.0                            # tyle sekund bez ramki stolu i makro sie zatrzymuje, zamiast czekac bez konca
COMPASS_REGION = (700, 51, 520, 18)         # pasek z liczbami kompasu
INV_HEADER_PTS = ((880, 165), (1250, 165))  # punkty na naglowkach paneli SMALL SAFE / BAG
INV_FOOTER_PTS = ((850, 915), (1450, 915))  # punkty na stopkach paneli
INV_REGION = (590, 135, 1295, 810)          # caly ekwipunek (do ostrzezenia o zaslanianiu)
BAG_SLOT0 = (1153, 229)                     # srodek pierwszego slotu plecaka
BAG_PITCH = 76                              # odstep miedzy slotami
BAG_COLS = 6
CURSOR_PARK = (1343, 700)                   # gdzie odstawic kursor na czas sprawdzania slotow

# =====================================================================================
#  CZYTANIE EKRANU  (czysty Python, operuje na bajtach BGRA zrzutu)
# =====================================================================================

def _lum(r, g, b):
    return (r * 299 + g * 587 + b * 114) // 1000


def _neutral_lums(buf, w, h, x0, y0, x1, y1):
    """Jasnosci pikseli bialych/szarych (czyli tekstu) w prostokacie."""
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    out = []
    if x1 <= x0 or y1 <= y0:
        return out
    for y in range(y0, y1):
        o = (y * w + x0) * 4
        row = buf[o:o + (x1 - x0) * 4]
        for b, g, r in zip(row[0::4], row[1::4], row[2::4]):
            mx = r if r > g else g
            if b > mx:
                mx = b
            if mx < 90:
                continue
            mn = r if r < g else g
            if b < mn:
                mn = b
            if mx - mn < 40:
                out.append(_lum(r, g, b))
    return out


def read_prompt(buf, w, h):
    """Stan ramki interakcji:
         'none'        - brak ramki
         'grow_ready'  - stol, napis Harvest jasny (gotowe)
         'grow_wait'   - stol, napis Harvest przygaszony (rosnie)
         'single'      - ramka z jedna opcja (sejf: Open)
         'dim'         - ramka jest, ale nic jasnego w srodku
    """
    # 1) limonkowa obwodka ramki - probkowanie w szachownice (co drugi piksel, zadna cienka linia nie ucieknie)
    rows = [0] * h
    cols = [0] * w
    total = 0
    for y in range(h):
        o = y * w * 4
        row = buf[o:o + w * 4]
        x = y & 1
        for b, g, r in zip(row[x * 4::8], row[x * 4 + 1::8], row[x * 4 + 2::8]):
            if g > 150 and r > 100 and b < 150 and g - b > 70 and g + 10 >= r:
                rows[y] += 1
                cols[x] += 1
                total += 1
            x += 2
    if total < 60:
        return "none"
    mr, mc = max(rows), max(cols)
    ys = [y for y in range(h) if rows[y] >= mr * 0.5]
    xs = [x for x in range(w) if cols[x] >= mc * 0.5]
    top, bottom, left, right = ys[0], ys[-1], xs[0], xs[-1]
    bw, bh = right - left, bottom - top
    if not (140 <= bw <= 240 and 26 <= bh <= 52):
        return "none"
    # 2) jasnosc tekstu: naglowek, wnetrze ramki (Harvest), wiersz nizej (Open)
    hdr = _neutral_lums(buf, w, h, left, top - 40, right, top - 6)
    inner = _neutral_lums(buf, w, h, left + 10, top + 8, right - 10, bottom - 7)
    row2 = _neutral_lums(buf, w, h, left + 10, bottom + 8, right - 10, bottom + 32)
    ref = max(max(hdr or [0]), max(inner or [0]), max(row2 or [0]))
    if ref < 110:
        return "dim"
    thr = ref * 0.8
    inner_bright = sum(1 for v in inner if v >= thr) >= 12
    row2_text = sum(1 for v in row2 if v >= thr) >= 12
    if row2_text:
        return "grow_ready" if inner_bright else "grow_wait"
    return "single" if inner_bright else "dim"


def compass_profile(buf, w, h):
    """Ile jasnych, bialych pikseli w kazdej kolumnie paska kompasu."""
    prof = [0] * w
    for y in range(h):
        o = y * w * 4
        row = buf[o:o + w * 4]
        x = 0
        for b, g, r in zip(row[0::4], row[1::4], row[2::4]):
            if r > 110 and g > 110 and b > 110:
                mx = max(r, g, b)
                if mx - min(r, g, b) < 45 and _lum(r, g, b) > 130:
                    prof[x] += 1
            x += 1
    return prof


def rescale_profile(p, n):
    """Pasek kompasu rozciagniety albo scisniety do n kolumn."""
    k, last, out = len(p) / float(n), len(p) - 1, []
    for i in range(n):
        x = (i + 0.5) * k - 0.5
        if k > 1.0:
            a, b = max(0, int(math.ceil(x - k / 2.0))), min(last, int(math.floor(x + k / 2.0)))
            out.append(int(round(sum(p[a:b + 1]) / float(max(1, b - a + 1)))))
        else:
            j = min(last, max(0, int(math.floor(x))))
            f = min(1.0, max(0.0, x - j))
            out.append(int(round(p[j] * (1.0 - f) + p[min(last, j + 1)] * f)))
    return out


def profile_shift(p, q, maxs=30):
    """O ile px przesunal sie kompas miedzy dwoma odczytami (q wzgledem p). Zwraca (przesuniecie, pewnosc 0..1)."""
    n = len(p)
    lo, hi = maxs + 30, n - maxs - 30
    a = q[lo:hi]
    na = math.sqrt(sum(v * v for v in a))
    if na == 0:
        return 0.0, 0.0
    scores = []
    for s in range(-maxs, maxs + 1):
        b = p[lo - s:hi - s]
        nb = math.sqrt(sum(v * v for v in b))
        scores.append(sum(x * y for x, y in zip(a, b)) / (na * nb) if nb else 0.0)
    i = max(range(len(scores)), key=scores.__getitem__)
    s = float(i - maxs)
    if 0 < i < len(scores) - 1:
        y0, y1, y2 = scores[i - 1], scores[i], scores[i + 1]
        d = y0 - 2 * y1 + y2
        if d < 0:
            s += 0.5 * (y0 - y2) / d
    return s, scores[i]


def profile_match(p, q, maxs=100):
    """Jak profile_shift, ale zwraca tez przewage najlepszego dopasowania nad drugim (>= 20 px dalej).
    Liczby na kompasie stoja co 15 stopni i sa do siebie podobne, wiec zle dopasowanie "o jedna liczbe obok"
    tez wyglada niezle (ok. 0.7). Prawdziwe ma ok. 0.95 i wyrazna przewage. Zwraca (px, zgodnosc, przewaga)."""
    n = len(p)
    lo, hi = maxs + 30, n - maxs - 30
    a = q[lo:hi]
    na = math.sqrt(sum(v * v for v in a))
    if na == 0 or len(q) != n:
        return 0.0, 0.0, 0.0
    scores = []
    for s in range(-maxs, maxs + 1):
        b = p[lo - s:hi - s]
        nb = math.sqrt(sum(v * v for v in b))
        scores.append(sum(x * y for x, y in zip(a, b)) / (na * nb) if nb else 0.0)
    i = max(range(len(scores)), key=scores.__getitem__)
    other = max([v for j, v in enumerate(scores) if abs(j - i) >= 20] or [0.0])
    sh = float(i - maxs)
    if 0 < i < len(scores) - 1:
        y0, y1, y2 = scores[i - 1], scores[i], scores[i + 1]
        d = y0 - 2 * y1 + y2
        if d < 0:
            sh += 0.5 * (y0 - y2) / d
    return sh, scores[i], scores[i] - other


# Caly kompas dookola (3.5 kolumny na stopien, kolumna 0 = N), zlozony z paskow z prawdziwych nagran.
COMPASS_DATA = "eNqV08mOxDAIBFAvLAW48/+f25XO3MNYiqwcUOClMPPrukb37BVVY3gEAqtXIx6eqRapGdYqqXNM7Zwz+Lh7r4ptWUAWUrofGmOJQ/fQMIO1HWhWwSNdtqocQoFKTOJl+FvNfKgNEYntWdTTjkEhTsqfnHYIFpsbbIt6i7+JeqPRHWuG3WzyXE09i3BDYY//2G24pzfpHrO5V9aYyDt30per4wcVeRoBVzPXOUUt11LIDrzXuIPTM6wOZyj42qHbfn1QhU/F52B21gEcg2bJY6S7t/a9OXBZxdJutCd1b3ZMmtlvW61vJ9zqBAF5xR0KVbx2J8buYi/RrFq/kZqx48L6F/UYC8E="
_RING = []


def compass_ring():
    if not _RING:
        _RING.extend(zlib.decompress(base64.b64decode(COMPASS_DATA)))
    return _RING


def compass_view(deg, w=520):
    """Jak wyglada pasek kompasu, gdy kamera patrzy w kierunku deg (0 = N, 90 = E)."""
    ring = compass_ring()
    n = len(ring)
    c = deg * PX_PER_DEG
    a = int(math.floor(c))
    f = c - a
    return [ring[(a + i - w // 2) % n] * (1.0 - f) + ring[(a + i + 1 - w // 2) % n] * f for i in range(w)]


def compass_deg(p):
    """W ktora strone patrzy kamera: kierunek w stopniach z paska kompasu albo None, gdy nie jest to pewne.
    Porownuje srodek paska (brzegi gra wygasza) z calym kompasem dookola."""
    ring, half = compass_ring(), 150
    n, m = len(ring), len(p) // 2
    q = [min(14, v) for v in p[m - half:m + half]]
    nq = math.sqrt(sum(v * v for v in q))
    if nq == 0:
        return None
    r2 = ring + ring + ring
    scores = []
    for c in range(n):
        b = r2[n + c - half:n + c + half]
        nb = math.sqrt(sum(v * v for v in b))
        scores.append(sum(x * y for x, y in zip(q, b)) / (nq * nb) if nb else 0.0)
    i = max(range(n), key=scores.__getitem__)
    other = max(v for j, v in enumerate(scores) if min(abs(j - i), n - abs(j - i)) >= 20)
    if scores[i] < HEADING_MIN or scores[i] - other < HEADING_MARGIN:
        return None
    y0, y1, y2 = scores[i - 1], scores[i], scores[(i + 1) % n]
    d = y0 - 2 * y1 + y2
    return ((i + (0.5 * (y0 - y2) / d if d < 0 else 0.0)) / PX_PER_DEG) % 360.0


def frame_class(st):
    """Stan ramki uproszczony do: T (stol), S (sejf), N (brak). Niepewny odczyt ('dim') -> None."""
    if st in ("grow_ready", "grow_wait"):
        return "T"
    return "S" if st == "single" else ("N" if st == "none" else None)


class GateTracker:
    """Wylapuje PUNKTY KONTROLNE trasy: chwile, gdy podczas marszu (trzymany klawisz ruchu, kamera prawie
    nieruchoma) ramka pojawia sie, znika albo zmienia rodzaj. Taka chwila wypada zawsze w tym samym miejscu
    wzgledem stolu / sejfu (jego krawedz albo granica zasiegu), wiec da sie nia zmierzyc, o ile postac jest
    przesunieta. Ten sam kod dziala przy nagrywaniu i przy odtwarzaniu, zeby punkty mialy te same numery."""

    def __init__(self, quiet_counts):
        self.quiet = quiet_counts        # ile krokow myszy w 0.25 s to jeszcze "kamera stoi"
        self.press = 0                   # numer wcisniecia klawisza ruchu w tym odcinku
        self.held = set()
        self.mouse = collections.deque() # (czas, |dx|)
        self.cls = None                  # ostatni potwierdzony rodzaj ramki
        self.pend = None                 # (rodzaj, czas, numer wcisniecia albo None) - czeka na drugi odczyt
        self.count = {}

    def key(self, name, down):
        if name in MOVE_KEYS:
            if down:
                self.press += 1
                self.held.add(name)
            else:
                self.held.discard(name)

    def moved(self, t, dx):
        if dx:
            self.mouse.append((t, abs(dx)))

    def sample(self, t, st):
        """Podaj odczyt ramki. Zwraca (identyfikator punktu, czas) albo None."""
        c = frame_class(st)
        if c is None:
            return None
        while self.mouse and self.mouse[0][0] < t - 0.25:
            self.mouse.popleft()
        if self.cls is None:
            self.cls = c
            return None
        if c == self.cls:
            self.pend = None
            return None
        ok = bool(self.held) and sum(m[1] for m in self.mouse) <= self.quiet
        if self.pend is None or self.pend[0] != c:
            self.pend = (c, t, self.press if ok else None)       # pierwszy odczyt nowego rodzaju
            return None
        _unused, pt, pp = self.pend                                    # drugi odczyt z rzedu: zmiana potwierdzona
        frm, self.cls, self.pend = self.cls, c, None
        if pp is None or not ok or pp != self.press:
            return None                                          # zmiana od obrotu kamery albo na postoju - nie liczy sie
        k = (pp, frm, c)
        n = self.count.get(k, 0)
        self.count[k] = n + 1
        return "%d|%s%s|%d" % (pp, frm, c, n), pt


def _patch_mean(buf, w, x0, y0, x1, y1):
    sr = sg = sb = n = 0
    for y in range(y0, y1):
        o = (y * w + x0) * 4
        row = buf[o:o + (x1 - x0) * 4]
        sb += sum(row[0::4])
        sg += sum(row[1::4])
        sr += sum(row[2::4])
        n += (x1 - x0)
    n = max(1, n)
    return sr / n, sg / n, sb / n


# =====================================================================================
#  EKWIPUNEK: roslina (kolor slotu), ile sztuk (liczba w rogu slotu) i wartosc plecaka
# =====================================================================================
TAG_PRICE = (4000, 6000, 8000)           # cena jednego woreczka: zielony, fioletowy, zloty
BAR_Y = (212, 272)                       # szary pasek z komunikatem gry zaslania pierwszy rzad slotow
SAFE_TOTAL_X = 1055                      # to samo dla sejfu
TOTAL_X, TOTAL_Y = 1537, 158             # ostatnia cyfra wartosci plecaka (pole 8x13)
TAG_DATA = "eNqdk/tTE1cUx/8YJXeXvBMSyNlNQtisBadpbUUqVRyovLQKIiIYUAGF8KxFM1F5WR6RFBFCJIBAiIlLYEetjLTTDhWLgNj7X/TuOtT+4E89Mzuf3XvueXzPvWuAPWsdHO7iAbzCVFjsB5gPHcufWcyHQC/AaPSUtCNnOpQl8aZ4U8KV+NhnBEXhmSKCLx8kGqXVfrG7vLz8BCyKQiwW64R22aogda9O/YhsrfVjxGbEa9Kaazx8RGKN0CPv6RdqJHw7O26T6PlQEAKxcxLOxkflT5/YIeHz8MJJicXt7RKM8NE6/YPS2l1xKrzSDcfnQ9n50/NQ2u4BeBghjkNVbdEhwsa4OJYjKWzsin7ITWqBe4Ro9wtwYn6mrj46RdItLifmrhPnaU/Td2D6t0z2sKSoHr6LPA4Gg/VwPu7NcDoBLsc7Co/J/QfmHnsBbkze6Qgv1ckxbaJPppsMu3fkLFwjDXaJPedGV+oh6/6SEO+VvJfbyCD0/1F04GqfNJgbITFA2LTgl1lz+kw0IPv/L/Ok4e0nL1+E5LMu7on1FwLkhoSx5eAhaCHddost0LnSCZ6AD9yJ0Bk57nZssTdPeqkeSgRzoYQEd5NjGZ07DddXfHBHvH1uRGyF3LFlYem+nfTfEHYDpJAAhvmgqG1EUgRfh0TpJOCGKA4Sz7GwNzFItnhnLy4RFsz6qpcGSbn5IolMJDzkF+d6mPGJiZAYG2BYlq1ODDEkKUMogSlpb2aYNJArkUTue35vDsFi5KEYYJge0eMYTVRC//IlGBBroEkYuDwdPAik4+XoWfI3CP1NM5NHIBAtBe9yM/Mwks90iZ3MPfHW+YmlOqZgMiEIfSRvToOniuTXfVR0fWioVfqf4uFHQgeQyNKCuWD6yQi5WCPRU2UxP8CAUFERl3l+j9/HRgCGY2W5s0Hyw80fh2HB0yiQtYqp5cRsFTCQ5/GQE9FRiNLpaERRapvTadcgxPAsw1uRmstQqRycWs/bEbLxBgNvQ8jKG/eo36PTThG/XpXBqaWHxFtZnkGUiuU4q4qiKaTRIIo2IkTrtBRCCkO602nTImU6DyxvUxg5q0IO1qoVGs6hRMjA2J1mBULmDJ4jYUhBG5wOZbJehxR2Xm9yWhVKh1OrdvCslcQjg53LYNVkH6VRkyiLpEhLvpCGKGKVFOmSsfEWpHM6VFIBI1GH7E6dgSijHVLnvMnE8zqUyvMcz2koZEw1culS57SFxFE0Y+ftRAltdzAaAkqrIou02WBQJpU1JukNyeXRjVdHdaq8F1gMuXRJ43jalaw2Jr146xsfOKiu2MCvMV5AV7ZxX8fG7tWr79YVaAH3X9paNdAzeND1aquWEfEP+0bxagS/yKa4R+tvVtwqrY4qvqBWmwyHMg/UXXHR+oMNz3Z2fmlIPrqKwxH8PKULC/tL1v+60BwYpHJ+2yxTK1VKL07sS0nRFK6++5HS69l5PEHmTz3ATxmdTnF759fKZDq5ch3PTk1N/dTxZmuTmD+zWjanCQqaJdOnDf+9u7v7e2lqEE+Hw+FC0yxuSTGbwfh0q3ey18Syz/BbjMMpZv9cw63NTbeDNbOmp/ju4ZZrZvMT3F29/keJ6zluMT3BwiJ+/pW96Mmfb4SL1qx0c3llqi0rhePS9c3NLjvHWXzvXteynN0qYjIFLrXn/fZWLdi+ebm0tlWblubf8a1t1VlOronHCdmfcV/j2lar6yXe3sZ4o3wiFAqtvw8Vg8VymPhTMzP57LX1uoysrMy0GjfL6yliiCbnRa5DWnoauRXA8bxEG2uRqUYyyYZPkaZpidQn6ZRJKbVa6h9l09R/"
SAFE_DATA = "eNqtVvtT01cW/2l32s5Od3Y6O7Pbbv1ht9VSKcpLzK0uFrEiSniFEAjkTUjIi4QkkAevJEAgIbxi8IlFKlgUH9QXWmVwooLCdwgioJRHVSLnv9h7b4DZH7Y7uzM9k/nem3vO9zw/59zvrl0bFBMdtf29dD4/h692WVUak4J7YCdbLFYYdhOK3RWdGBP99w/5LUeO8jk5GludUWWwm8qE+2OzxFQiJmHX7qgdnyU0t8rF2VmZHLnFYTOaa1zlOgUvOTY2Ni4uIfaruKjPP1Aq8guVYpU4PytXarZXGKu97Y12U1xcXHz8rpg9X335Z45SmXcsK08qN2oU/EyBwao3O33Hj2M+oZ1Rn++0GEyqQk5mToFKpjTpZBkcmami0tkRH5+Af3GJUb+rvugw62QGpUYlFIqkUqteIeQUKozO+ARMMXt2/O1w+8gPjRU8UZGxXMDLzeVX61QmvULAlVKJ2Jgv/ljk6jhptyu0GneVwWqW5VXbtCVqjaFMjhJ3JybE7fxkb77CUiysdOlLqkwajalFpanV1kt4lgpTbNLehNjoxPcPFB8R8eUag8viskpFjrJSi8HWqi2q0pXE7E3CCdn2/sHMY4WSxu8suiG7s9KgVsvLDA31apGzviSBFRsfH/PJtsKcQ1Jbb6fad7vDUdPc3tYqa6sNNNg8xtq9e+NZUR8lCtiHBErn2cBwv99e7qitc3j0Fn97i7i51ZOUmLT74y9YB7kFxTXV1h++bzYJeHVui/V8rdbvrqluu2LaExf/l8/S9qQXSxtcpQ2+do85hVei0jubWg5mqwxuT1d/Umz075OPcvRWS6C82K2UmrIbhIdzi2SuTm4Wz1tX39OcGPvpTiQzudqdthJZpceglPoaBLKivHKfQqK0dLZ0n4j98g/Jebkub/MJfpNLotPX8AVqh6PK0FVXyNN1dDqqzu36U3J6jUvX6VZXaoqPaT09Wut3J6rEtT86i/arzG6L98r2bWzj8eLCRpvVaKkQ57hbhd6zXb58j1/EM5VZS3UnG947LFf7Mzjlqg5zmzKDk1+ZpW5xWLXqxhyOSN59uCsoYXPyKo0Sk77WWyAQxmcK98s41SZZikqvyiio0ZvGbosK0sU2gVxyVqV0arNTlQf2HkvPE32VIBfarSUuwdVRHztfolSIdDpjmdOoSJPrSw/mydmZ+9iSus6uk/WBJwP6r3UmjVihLrB7jfyDcnNnrVoryDnC/idH5PArA9eDbbk8m1ultOXL6i+ONmXxbYHBBvVhrpCbKrfVuFWXR/qk6cc8FSVVgvx6c3vveT2H77IezxToZUeSsiTY6uO2ohz20RaBqSy5yGCqPd1WmV1oFMsPsQ8e1abqRdxka09uemrGt1XlCn5yqljK1RilJaViQZUkpdFRYahA2YdqK/m8fVkfy+T72Mkx3+QWHpFk1DXrZFZBrt1idbhKsosD2rxv2XveE/LTOPn/+DIrOkUmMjbaNE1ywSmlUaCuL2y5mLV9//4PdsQUpualJUUlbDP75FWZZpObm6JVSkRldvnguX070j78dE8SO5F/uoz11+1Cp9VTVlHkPlDGlmoaBeyey00oIf6j6EQWC/1WJM/8r+yIoWGGeYJQxhTD9CF0jSEUQAP4OXm/lfAZZhyhPoY5hYLMVAlCjxjmCkKNWMC1qWiQeRm6dozs7uFjP16vUz0taIIsUxtijwHGEPIDgA+hh3iBVSu6S1Z4bqGM2wjdgXBt/hw8RUi3CHARqwJYKN3QMEJk18/inWAe79x4EyRHrxB6RdanJCoWKnsJ8BOVXjEh9BxgdpZBaBLejf8M8D32lz6fwQtu3Rqx2YlfPY+ypiMKCHUBhLDmOyji71sb3swSPRPIsw6rs7Mj1BKrFTNvscRzWJyD0BsIysRihBZhIhPbuIzQfQAvKl2EIDpNTKDLWP4M8q5T/yiNwVpd8zrcQyT0W7CkwZu3MCYWF6HzAINicfZGjvGb11nd+BlE6CTAMDlsJSm7AIArx5AkuMk5Tlgz0QvgR8P4eWnD0hwwaSepV4fnoBfmDiF0CmCIsG4R2U0ahTvLl3Al5+EmQlcBesghNXIHAENimWSpl8QRhEUlEs7CIHg5odsAJyIKal5jH6+uruK/7fB8EKa/pXq6CW8cVqo2wVfwHAbDF+QLl1dIasYg3LBRYy96Cj/TsowQ38L1ubMwiVDTWrj3jaPtlzOw5oxYanwH07lVFksBQjfhwS0Ypwl9U014CzBN4Y+rhJxr0LnWc+rtaQq9EMzJCOcZLKoVLwHD8yJAP0ITMM+3rxGb38PCwFv7jdA1mJdHLFWuQJgGgHKew9kxAmQ0AzNcvLjfwehWQ/XCcvd6YHTiEiybEVqF+eHhPgKIZ0QMF/ke9eAVPEYnAC6Q/0+HliwLw8Et6JE2eZxDNj7cHwxxhwDL7bai7wDuDQ/XR8TuANMNXS8HRyGUi7ppF7UjL0nZedo3UySFjetwg+Tei45iTTcWOsAzS7FGCQuGac1uAFM4C9cQcQrCqy58gGlOGhGbggc9rwPLDdMQZKEhwvm5AvUR9zFu2kh0uDjnCFAewrIaWVfhwsjMTab+7Rb0kJQBeIRhgHN/pXyZuEf1zItJtDjeSN+qVuBSP4w9tqzAjyyMw3DAj2F5m6BuHJb0qA2I7zdh3ZX5HHBH43K2PliYv3p6C3qY+gHe4MHQgoN2hgl4cSfcvYu7fB5Cfr8vYgnny38JYAA393kWdmqeTpgJWCyXLRDNAzSFT2BBaH1DbA7DojYI4cZr8M6xZUkVwhrIgHqh6qINFIJZPmGsbQKCTEIM+OsQtv5Ae2cVntDTlzCZ3BiG+4jMvw4C1nEUoNrGYZI3AVOpD2FeFtHg9/sFuI+vo9QQrIYWAFqIniBh9Wz0L6VHMF1wGx59cx+WTWRq3SSHdLTgZh0kcF9CyPkOnw8REGpewUgaA0O8mS3orcAjOnRQ0zrFE9iJU9fpLfHvKV7A8d2HPvx2CCGcxl5y2Evcv0lAiAGBe+oMOR8jgOjA3XVoBlzVrzehh08oLE+iK3hyhsKwpCWj8UwkjNc1m4ZayfTq7y+vWIKHCD2Adx6xOI0aKX8Fc1zC/4l6EChZJpnFO6+wv5+Ud3AL4gO4jhg8UzApEjyG+QwMrDVaxBcwoyHjmtDFjQnYTjzDwxSP+hkCABh/RXVdoE88hCenqZ9jsKgj8kMbc43GzwQJQJ3rOGUpODdpaBpeCCOAeD07G9wcr6sWsg7QvK2QNE+SlBIaTSZ9DV0IeX+h/+m18yw58t7bjc6vW6RXpoGkzIeESzBBAPGIsM5SNcMRuWfMBJtOVIbxoS56I99DTWQJ0orhy5mGzixMX0mhVzqZNSj7KfNsswB9Uytzd8sRmmYmuaiCYcaQn2Go+sgN3/Ofvil+/QsmVfHrXyNfK5L/r48bYuW3+1T6383+1gr/Bbq963A="
SAFE_SLOT0 = (646, 229)                  # srodek pierwszego slotu sejfu; na ekranie widac 9 rzedow po 6
TITLE_DATA = "eNrdVmtTU2cQ/lXbGacdR9qpvVhrW2eUWiSCgi0iM1QpSMHKiIKKiGYQrIVhULnKcBczDBDul8BJQhJIDgwnZojk+Rfd3ZODfLCXT/3Q/XI279l3z+6zu8+G6K/l7IV91WcYm0v9P4laYBiG70vR6ua3zNmbaYs3EPGI+jsrPlGak3K2ckwNmvhwHtjIZ32Sj2f5eTEKa9xEvEwt+oA/ciMwc4nOm7sejPPZC6CNZpD6VS282K06uY6Q+IZvDsOsTMMqoRWYdhhBRLLL45hjdRwDYfSyEkLg8wtRrNgWcczTY2CQ6Iso3FG0E5UnMEWX3e56NeCXQ/QauEfkRrQyjiY9630HTC8wPJLCDKseTNWqKQffeKmwsDBDLSYVjeXzRJkbaG9GslKCj1esmGbE9uG3LXKIHmG34gWsnyX4YLGZxo7Igq9lCXhM9ArG4UHEjlNpHNN3BtMwc3QYoS4B6GgIQ6cmEDpGjUCfFOCFWvTIyyHATfeB9WBCXHPwTTQA1KnFBPZqaB7xazSiAWGJaAqJcprFth2GgWh+zib8dCyC7UAAmJDgQ9+dimDVttjhS63AKN0FOk5XJbks+Rz8oXpoCYkeAv7ZBKzrNIjkbxJLL+WZSIxvAp1q0aXf3n1OGX7OlZ5CyrKgHQW7KuOGEfBN3CW6bRhc9k7DaCaqXdr2tz1fpr+TC/SfS+6Z951+mHfkn6/6DJ9LFQ+PWSM/+/m5NtmgZ53Gdmj0LCurfGgspK981h+IGd2qLvBxlVRV3q/+ImNrGGl4Etz3It9vMKp3WJlRzCMVOioi3OF3UvtTzDInPxL3WbsaB6yr2g0sAfHG4nUGe0iVR1JCcbeO5DSX9hnREyDkBTjUdiAaDnfYjvnHqs8eKVZhntcu2g2Hp+SGGQ73qdlLoFWVMYxh57ImMSsN3EO0zBNTvA1ObpT72+U67HSrWcAB9bM6iz6EThA94DFxuU5SP9OLy/Wpmk0hWS3PIxG0YvOoJjFgj0vhNodbsSttvgirzClMicWk0iEGlLcT79Eh7dSfQkG7Dg1SAJuSDdUj3IXAUSWGpwxwqpaPeDKaNe0o/F87N+oF8HHLqiGeopUxLdO4jKUiGTnn2MVhV3wEU6OSt7JhhoHYjxJIC9W63dfo9ltM7jcTs9Y8lZaWqm3/tKREa4jlH2wHlkbhEZav1tHiVV4WFmVwlySQt1W2VdtBCqx9ix0NkAos1Pl49onUXj86fIAoFaB7TPE+bSth3+fASwlk08V8WSgJYWhoMMu+kmkzDEsLNq6Y8k3mC09NTZG0w+jQ0KU0wdoADSKQGRIy58/6vEmYxURbWLxumqY3zSCLTjRciZ1a+7L3kiUMw9tlL2kWcTuwrGakiTl60X72cyt0axIsyTZJA6PcnxK9DJFmrXIlbFNdrom2m3t4IntBPB7mdoDDgsqTLDW8L24kBRjeEkF7ihiStp4JJfskpt3u/XaSrt0qkUFKlDHfMxf6kPB4hgXJRbe71lkEr2zbjYIGdeLHZnVSPXuwV80s/6aM8UTfQaopjwHNsgF8WTyE/EXTXpFOO4h0KxHTR35YwajuOQsL1Xu6+nyI5XzsxzrJhmnad+t2u09MyPDnWIgFtxAvEdxeH2wHe/GkmMyJfalU6jbjVTpFEsgyFVuYFgZKVDo3bicZSBliqbWIlUfPlGXetYNDAXa1g4Fd7BTpWN9NCRrsf4walB4iWD/t3GiVNeRBqkbKFgjsIfRt+g+Arr+Ljt0OlvNdLk58LfuHOUSP6/as0wo+EXCHFYckZnJc2fvVa/4miPCpM5vwZuYGsCbMtVWYboc8l8tZkNvh8PiNFHfyIQPBL3Tr1isaTBjhyZSs5KdKjenh4mFYXpFM3ALBuZiMswnfB3Y7bIXDNol3KlJdvdI6Z7akwBZ3YYN6rrD4VWyD/00NqJXNtfRQuX0tiyHYK6cSGcfalL0TutWuw1nILA/5z+BpKlo1vMTqK3IbhvBPR3B74cY04zKrVrccPjB2QqPZdNIvS+mWYYxSu2GoO91YxoN/sVyzct57/En+Ifofyp/EhOBw"
SAFE_ROWS = 9                            # tyle rzedow sejfu widac naraz
SAFE_VIEW = (192, 682)                   # gorna krawedz pierwszego rzedu i wysokosc widocznej czesci
BAR_X, BAR_TOP = 1069, 195               # pasek przewijania sejfu
SCROLL_AT = ((1077, 520), (646, 533))    # nad czym krecic kolkiem: margines panelu (bez dymka), a jak nie dziala - slot
DROP_AT = ((545, 640), (560, 420), (500, 760), (540, 250))      # poza sejfem i plecakiem: tu upuszczony stos wypada
CONFIRM_AT = (1180, 621)                 # przycisk CONFIRM w pytaniu DISCARD ITEM
_TAG = []
_SAFE = []
_TITLES = []


def _unit(p):
    """Wzorzec bez sredniej i o dlugosci 1 - zgodnosc to potem zwykla suma iloczynow."""
    m = sum(p) / float(len(p))
    d = [x - m for x in p]
    n = math.sqrt(sum(x * x for x in d)) or 1.0
    return [x / n for x in d]


def _tag_glyphs():
    if not _TAG:
        raw = zlib.decompress(base64.b64decode(TAG_DATA))
        _TAG.extend((chr(raw[i]), _unit(raw[i + 1:i + 105])) for i in range(0, len(raw), 105))
    return _TAG


def tag_kind(r, g, b, least=18):
    """Kolor slotu: 0 zielony, 1 fioletowy, 2 zloty, None = pusty lub cos innego."""
    if g - max(r, b) >= least * 0.3 and g - min(r, b) >= least * 0.4:
        return 0
    if min(r, b) - g >= least * 0.5:
        return 1
    if min(r, g) - b >= least and r - g < 0.5 * (r - b):
        return 2
    return None


def read_glyph(green, w, h, x, y, only=None):
    """Najlepiej pasujacy znak w polu 8x13 (z luzem 1 px): (zgodnosc, przewaga nad drugim znakiem, znak, x)."""
    best = {}
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            xx, yy = x + dx, y + dy
            if xx < 0 or yy < 0 or xx + 8 > w or yy + 13 > h:
                continue
            p = b"".join(green[(yy + j) * w + xx:(yy + j) * w + xx + 8] for j in range(13))
            m = sum(p) / 104.0
            var = sum(v * v for v in p) - m * m * 104
            if var < 2500:                           # prawie jednolite tlo
                continue
            n = math.sqrt(var)
            for c, t in _tag_glyphs():
                if only is None or c in only:
                    s = sum(map(operator.mul, p, t)) / n
                    if s > best.get(c, (0, 0))[0]:
                        best[c] = (s, xx)
    if not best:
        return 0.0, 0.0, "", x
    top = sorted(((s, c, xx) for c, (s, xx) in best.items()), reverse=True)
    return top[0][0], top[0][0] - (top[1][0] if len(top) > 1 else 0.0), top[0][1], top[0][2]


def read_count(green, w, h, x, y):
    """Liczba sztuk w rogu slotu o srodku (x, y): 1-10, 0 = nic tam nie jest napisane, None = nieczytelne."""
    s, lead, c, xx = read_glyph(green, w, h, x + 25, y + 17, "0123456789")
    if not c:
        return 0
    if s < 0.84 or lead < 0.02:
        return None
    if c != "0":
        return int(c)
    s, lead, c, _x = read_glyph(green, w, h, xx - 8, y + 17, "0123456789")
    return 10 if c == "1" and s >= 0.8 else None


def read_total(green, w, h, x, y):
    """Kwota wyrownana do prawej, np. $115.372. None = nieczytelna."""
    out = ""
    for i in range(9):
        s, lead, c, xx = read_glyph(green, w, h, x, y)
        if s < 0.8 or lead < 0.015:
            return None
        if c == "$":
            return int(out) if out else None
        out = c + out
        x = xx - (12 if i % 3 == 2 else 8)
        if i % 3 == 2:                               # po trzech cyfrach moze byc kropka albo od razu znak $
            t = read_glyph(green, w, h, xx - 8, y)
            if t[2] == "$" and t[0] >= 0.8 and t[0] > read_glyph(green, w, h, x, y)[0]:
                return int(out)
    return None


def _safe_glyphs():
    if not _SAFE:
        raw = zlib.decompress(base64.b64decode(SAFE_DATA))
        _SAFE.extend((_unit(raw[:34 * 34]), _unit(raw[34 * 34:])))
    return _SAFE


def _titles():
    """Wzorce napisow BAG (34x24) i LARGE SAFE (90x24)."""
    if not _TITLES:
        raw = zlib.decompress(base64.b64decode(TITLE_DATA))
        _TITLES.extend((_unit(raw[:34 * 24]), _unit(raw[34 * 24:])))
    return _TITLES


def match_box(green, w, x, y, cw, ch, tpl):
    """Zgodnosc wycinka z wzorcem (z luzem 1 px)."""
    best = 0.0
    for dy in (0, -1, 1):
        for dx in (0, -1, 1):
            p = b"".join(green[(y + dy + j) * w + x + dx:(y + dy + j) * w + x + dx + cw] for j in range(ch))
            m = sum(p) / float(len(p))
            var = sum(map(operator.mul, p, p)) - m * m * len(p)
            if var > 2500:
                best = max(best, sum(map(operator.mul, p, tpl)) / math.sqrt(var))
        if best > 0.95 or best < 0.2:                # od razu pewne: tak albo nie
            break
    return best


def solve_stacks(kinds, money):
    """Ile sztuk jest w stosach, ktorych liczby nie widac, skoro razem sa warte `money`. None = nie da sie tak zlozyc."""
    if not kinds:
        return [] if money == 0 else None
    for n in range(10, 0, -1):
        rest = money - n * TAG_PRICE[kinds[0]]
        if rest >= 0:
            got = solve_stacks(kinds[1:], rest)
            if got is not None:
                return [n] + got
    return None


def spot_shift(a, b, far=130):
    """O ile punktow w prawo przesunal sie obraz `b` wzgledem `a` (profile z Reader.spot). Kazdy z 3 kawalkow szuka sie
    osobno, bo rzeczy blizsze przesuwaja sie bardziej. Zwraca liste (przesuniecie, zgodnosc)."""
    n = len(a)
    k = n // 3
    acc = [0.0]
    for v in b:
        acc.append(acc[-1] + v * v)
    out = []
    for i in range(3):
        x = a[i * k:(i + 1) * k]
        xx = sum(map(operator.mul, x, x))
        if xx / k < 4.0:                                       # gladka sciana nic nie mowi
            continue

        def fit(sh):
            p = i * k + sh
            if p < 0 or p + k > n:
                return -1.0
            yy = acc[p + k] - acc[p]
            return sum(map(operator.mul, x, b[p:p + k])) / math.sqrt(xx * yy) if yy > 1e-6 else -1.0
        top = max((fit(sh), sh) for sh in range(-far, far + 1, 3))[1]
        best = max((fit(sh), -abs(sh), sh) for sh in range(top - 2, top + 3))
        out.append((best[2], best[0]))
    return out


class Reader:
    """Laczy zrzut ekranu z funkcjami czytajacymi. screen.grab(x, y, w, h) -> bajty BGRA (wspolrzedne 1080p)."""

    def __init__(self, screen):
        self.s = screen
        self.comp = 1.0                  # skala kompasu w grze wzgledem nagran (mierzy ja kalibracja)

    def prompt(self):
        x, y, w, h = PROMPT_REGION
        return read_prompt(self.s.grab(x, y, w, h), w, h)

    def wide(self):
        """Szerszy pasek w miejscu kompasu: do sprawdzenia, czy kamera zrobila dokladnie pelny obrot."""
        return compass_profile(self.s.grab(510, COMPASS_REGION[1], 900, COMPASS_REGION[3]), 900, COMPASS_REGION[3])

    def spot(self):
        """Jak wyglada tlo po obu stronach postaci: dla kazdej strony 3 pasy, kazdy to jasnosc kolumn bez powolnych zmian."""
        out = []
        for x, y, w, h in SPOT_REGIONS:
            g = self.s.grab(x, y, w, h)[1::4]
            side = []
            for top in range(0, h, SPOT_BAND):
                col = [sum(c) for c in zip(*[g[i * w:(i + 1) * w] for i in range(top, top + SPOT_BAND, 4)])]
                acc = [0]
                for v in col:
                    acc.append(acc[-1] + v)
                prof = []
                for i, v in enumerate(col):
                    lo, hi = max(0, i - 24), min(w, i + 25)
                    prof.append((v - (acc[hi] - acc[lo]) / float(hi - lo)) / (SPOT_BAND / 4.0))
                side.append(prof if sum(v * v for v in prof) / w > 2.0 else None)      # gladka sciana nic nie mowi
            out.append(side)
        return out

    def spot_moved(self, ref, now=None):
        """(w bok, w glab) w punktach: o ile postac stoi inaczej niz przy `ref`. W bok > 0 = za bardzo w lewo,
        w glab > 0 = za bardzo z tylu. None = nie da sie tego pewnie stwierdzic."""
        now = now or self.spot()
        got = []
        for a, b in zip(ref, now):
            hit = [m for p, q in zip(a, b) if p and q for m in spot_shift(p, q) if m[1] >= 0.55]
            best, vote = None, 0.0                             # liczy sie to, na co zgadza sie najwiecej kawalkow
            for sh, _q in hit:
                near = [m for m in hit if abs(m[0] - sh) <= 3 + abs(sh) * 0.12]
                v = sum(m[1] - 0.4 for m in near)
                if v > vote:
                    best, vote = sum(m[0] * m[1] for m in near) / sum(m[1] for m in near), v
            if best is None or vote < 0.45:
                return None
            got.append(best)
        side, deep = (got[0] + got[1]) / 2.0, (got[0] - got[1]) / 2.0
        return (side, deep) if abs(deep) <= 25 + abs(side) * 0.3 else None      # strony nie zgadzaja sie ze soba: pomylka

    def compass(self):
        x, y, w, h = COMPASS_REGION
        k = self.comp
        if abs(k - 1.0) <= 0.04:
            return compass_profile(self.s.grab(x, y, w, h), w, h)
        wide = int(round(w * k))                     # gra rysuje kompas gesciej albo rzadziej: sprowadz do skali nagran
        return rescale_profile(compass_profile(self.s.grab(x + (w - wide) // 2, y, wide, h), wide, h), w)

    def _pt(self, x, y):
        r, g, b = _patch_mean(self.s.grab(x - 1, y - 1, 3, 3), 3, 0, 0, 3, 3)
        return r, g, b

    def inventory_open(self):
        return self._panels() or self.bag_title()

    def bag_title(self):
        """Czy widac napis BAG? Panele sa polprzezroczyste i przy jasnym tle ich kolor bywa inny niz zwykle."""
        return match_box(bytes(self.s.grab(1108, 150, 42, 32)[1::4]), 42, 4, 4, 34, 24, _titles()[0]) >= 0.8

    def _panels(self):
        hs = [self._pt(*p) for p in INV_HEADER_PTS]
        fs = [self._pt(*p) for p in INV_FOOTER_PTS]
        for c in hs + fs:
            if max(c) - min(c) > 9:           # panele sa szare; swiat gry jest fioletowy
                return False
        hl = [sum(c) / 3 for c in hs]
        fl = [sum(c) / 3 for c in fs]
        if abs(hl[0] - hl[1]) > 7 or abs(fl[0] - fl[1]) > 7:
            return False
        h, f = sum(hl) / 2, sum(fl) / 2
        return 38 <= h <= 80 and 26 <= f <= 62 and h - f >= 5

    def bag_slots(self):
        """Lista (rzad, kolumna) slotow plecaka z kolorowym tlem (woreczki)."""
        x0 = BAG_SLOT0[0] - 40
        y0 = BAG_SLOT0[1] - 40
        w = BAG_PITCH * BAG_COLS + 10
        h = BAG_PITCH * BAG_ROWS + 10
        buf = self.s.grab(x0, y0, w, h)
        bar = self.bar()
        found = []
        for r in range(BAG_ROWS):
            for c in range(BAG_COLS):
                cx = 40 + BAG_PITCH * c
                cy = 40 + BAG_PITCH * r
                if r == 0 and bar:                            # pod szarym paskiem widac tylko gore slotu
                    if tag_kind(*_patch_mean(buf, w, cx - 34, cy - 24, cx - 22, cy - 18), least=16) is not None:
                        found.append((r, c))
                    continue
                m = _patch_mean(buf, w, cx - 32, cy + 22, cx - 22, cy + 31)   # lewy dolny rog slotu
                if max(m) - min(m) >= 18 and max(m) >= 55:
                    found.append((r, c))
        return found


    def bar(self):
        """Czy przez pierwszy rzad slotow idzie teraz szary pasek z komunikatem (np. ktos zbiera podatek)?"""
        buf = self.s.grab(1101, 200, 10, 26)                  # margines panelu: nad paskiem i pod nim
        return sum(_patch_mean(buf, 10, 0, 0, 10, 8)) - sum(_patch_mean(buf, 10, 0, 16, 10, 26)) > 24

    def stacks(self, slots):
        """slot -> (roslina albo None, ile sztuk: 1-10, 0 = brak liczby, None = nieczytelna)."""
        x0, y0 = BAG_SLOT0[0] - 40, BAG_SLOT0[1] - 40
        w, h = BAG_PITCH * BAG_COLS + 10, BAG_PITCH * BAG_ROWS + 10
        buf = self.s.grab(x0, y0, w, h)
        green = bytes(buf[1::4])
        bar = self.bar()
        out = {}
        for r, c in slots:
            cx, cy = 40 + BAG_PITCH * c, 40 + BAG_PITCH * r
            if r == 0 and bar:
                kind = tag_kind(*_patch_mean(buf, w, cx - 34, cy - 24, cx - 22, cy - 18), least=16)
            else:
                kind = tag_kind(*_patch_mean(buf, w, cx - 32, cy + 22, cx - 22, cy + 31))
            out[(r, c)] = (kind, read_count(green, w, h, cx, cy))
        return out

    def bag_total(self):
        """Wartosc calego plecaka, ktora pokazuje gra (albo None)."""
        x0, y0, w, h = TOTAL_X - 100, TOTAL_Y - 4, 114, 22
        return read_total(bytes(self.s.grab(x0, y0, w, h)[1::4]), w, h, TOTAL_X - x0, TOTAL_Y - y0)

    def safe_medium(self):
        """Czy otwarty jest sejf T2 (gra podpisuje go MEDIUM SAFE)?"""
        return match_box(bytes(self.s.grab(602, 150, 114, 32)[1::4]), 114, 4, 4, 106, 24, _safe_glyphs()[1]) >= 0.88

    def safe_tier(self):
        """2 = MEDIUM SAFE, 3 = LARGE SAFE, 0 = nie wiadomo."""
        if self.safe_medium():
            return 2
        return 3 if match_box(bytes(self.s.grab(602, 150, 98, 32)[1::4]), 98, 4, 4, 90, 24, _titles()[1]) >= 0.88 else 0

    def safe_total(self):
        """Wartosc sejfu, ktora pokazuje gra (albo None)."""
        x0, y0, w, h = SAFE_TOTAL_X - 100, TOTAL_Y - 4, 114, 22
        return read_total(bytes(self.s.grab(x0, y0, w, h)[1::4]), w, h, SAFE_TOTAL_X - x0, TOTAL_Y - y0)

    def safe_scroll(self):
        """(ile rzedow ma sejf, o ile punktow jest przewiniety). None = nie da sie teraz odczytac."""
        top, view = SAFE_VIEW
        col = self.s.grab(BAR_X, BAR_TOP - 2, 1, 682)[1::4]
        lit = [i for i, v in enumerate(col) if v >= 110]
        if len(lit) < 40:                                      # bez paska przewijania: wszystko widac od razu
            rows, near = SAFE_ROWS, 0.0
        else:
            size = lit[-1] - lit[0] + 1
            if size > len(lit) + 3:
                return None
            rows = int(round(SAFE_ROWS * 674.0 / size))
            if rows > 60:
                return None
            near = max(0.0, (lit[0] - 2.0) / size * view)
        # dokladnie: odstepy miedzy rzedami maja ten sam kolor co margines panelu obok
        x0, w = 598, 463
        raw = self.s.grab(x0, top, w, view)
        diff = [0.0] * view
        for ch in (0, 1):                                      # niebieski i zielony: zloty slot ma miejscami zielen jak margines
            buf = raw[ch::4]
            for y in range(view):
                row = buf[y * w:(y + 1) * w]
                edge = sum(row[1:8]) / 7.0
                diff[y] += sum(min(40.0, abs(v - edge)) for v in row[14::3]) / 150.0
        def best(vals, most, gap, near_by):
            score = []
            for p in range(BAG_PITCH):                         # p = o ile przesuniety jest pierwszy rzad
                ys = [y for k in range(SAFE_ROWS + 1) for y in (74 + BAG_PITCH * k - p, 75 + BAG_PITCH * k - p) if 0 <= y < view]
                score.append((sum(vals[y] for y in ys) / len(ys), sum(diff[y] for y in ys), p))
            score.sort()
            top_p = score[0][2]
            far = [v for v, _d, p in score if min(abs(p - top_p), BAG_PITCH - abs(p - top_p)) > near_by]
            return top_p if score[0][0] <= most and far[0] - score[0][0] >= gap else None
        slip, p = 0, best(diff, 9, 3, 2)
        if p is None:                                          # inna rozdzielczosc: odstep jest rozmyty albo o punkt obok
            slip, p = 2, best([min(diff[max(0, y - 1):y + 2]) for y in range(view)], 12, 7, 4)
        if p is None:
            return None
        raw_off = int(round((near - p) / BAG_PITCH)) * BAG_PITCH + p
        off = max(0, min((rows - SAFE_ROWS) * BAG_PITCH, raw_off))
        return (rows, off) if abs(off - near) < 30 and abs(off - raw_off) <= slip else None

    def safe_view(self, off=0):
        """Calkowicie widoczne sloty sejfu przewinietego o `off`: (rzad, kolumna) -> (roslina, ile), "free" albo "other"."""
        top, view = SAFE_VIEW
        x0, w, h = SAFE_SLOT0[0] - 40, BAG_PITCH * 6 + 10, view + 4
        buf = self.s.grab(x0, top - 2, w, h)
        green = bytes(buf[1::4])
        out = {}
        for r in range((off + BAG_PITCH - 1) // BAG_PITCH, (off + view + 2) // BAG_PITCH):
            for c in range(6):
                out[(r, c)] = self._slot(buf, green, w, h, 40 + BAG_PITCH * c, 2 + 37 + BAG_PITCH * r - off)
        return out

    @staticmethod
    def _slot(buf, green, w, h, cx, cy):
        kind = tag_kind(*_patch_mean(buf, w, cx - 32, cy + 22, cx - 22, cy + 31))
        if kind is not None and match_box(green, w, cx - 18, cy - 22, 34, 34, _safe_glyphs()[0]) >= 0.85:
            n = read_count(green, w, h, cx, cy)
            return "other" if n is None else (kind, n or 1)
        if kind is None:
            step = [abs(green[y * w + x + 3] - green[y * w + x]) for y in range(cy - 26, cy + 27, 3) for x in range(cx - 26, cx + 24, 2)]
            if sum(step) < 4 * len(step):                      # nic nie narysowane, najwyzej rozmyte tlo
                return "free"
        return "other"

    def bag_view(self):
        """To samo dla gornych rzedow plecaka. None = pierwszy rzad zaslania pasek z komunikatem."""
        if self.bar():
            return None
        x0, y0 = BAG_SLOT0[0] - 40, BAG_SLOT0[1] - 40
        w, h = BAG_PITCH * BAG_COLS + 10, BAG_PITCH * BAG_ROWS + 10
        buf = self.s.grab(x0, y0, w, h)
        green = bytes(buf[1::4])
        return {(r, c): self._slot(buf, green, w, h, 40 + BAG_PITCH * c, 40 + BAG_PITCH * r) for r in range(BAG_ROWS) for c in range(BAG_COLS)}

    def discard_ask(self):
        """Czy gra pyta DISCARD ITEM (jasny pas przez caly ekran i zolto-zielony przycisk CONFIRM)?"""
        for x, y in ((300, 450), (300, 560), (1700, 560)):
            if min(self._pt(x, y)) < 200:
                return False
        if max(max(self._pt(x, 636)) for x in (300, 500)) > 60:
            return False
        return all(g > 200 and b < 110 and g > r + 20 for r, g, b in (self._pt(990, 606), self._pt(1290, 636)))

    def safe_bags(self):
        """Ile woreczkow kazdego rodzaju lezy w sejfie. None = nie widac wszystkiego (pasek, nieczytelna liczba, pelna strona)."""
        if self.bar():
            return None
        x0, y0 = SAFE_SLOT0[0] - 40, SAFE_SLOT0[1] - 40
        w, h = BAG_PITCH * 6 + 10, BAG_PITCH * 9 + 10
        buf = self.s.grab(x0, y0, w, h)
        green = bytes(buf[1::4])
        out, free = [0, 0, 0], False
        for r in range(9):
            for c in range(6):
                cx, cy = 40 + BAG_PITCH * c, 40 + BAG_PITCH * r
                kind = tag_kind(*_patch_mean(buf, w, cx - 32, cy + 22, cx - 22, cy + 31))
                if kind is None:                              # szare tlo maja tez np. naboje: to nie jest wolne miejsce
                    free = free or self._slot(buf, green, w, h, cx, cy) == "free"
                elif match_box(green, w, cx - 18, cy - 22, 34, 34, _safe_glyphs()[0]) >= 0.85:
                    n = read_count(green, w, h, cx, cy)
                    if n is None:
                        return None
                    out[kind] += n or 1
        return out if free else None


# =====================================================================================
#  WINDOWS: zrzut ekranu + wejscie
# =====================================================================================
IS_WIN = (os.name == "nt")

SCAN = {"ESC": 0x01, "1": 0x02, "2": 0x03, "3": 0x04, "4": 0x05, "5": 0x06, "6": 0x07, "Q": 0x10, "W": 0x11,
        "E": 0x12, "R": 0x13, "T": 0x14, "A": 0x1E, "S": 0x1F, "D": 0x20, "F": 0x21, "G": 0x22, "H": 0x23,
        "CTRL": 0x1D, "SHIFT": 0x2A, "ALT": 0x38, "SPACE": 0x39, "TAB": 0x0F, "Z": 0x2C, "X": 0x2D, "C": 0x2E,
        "V": 0x2F}
# reszta liter i cyfr (scancody = fizyczne miejsce klawisza, niezaleznie od ukladu klawiatury)
SCAN.update({"7": 0x08, "8": 0x09, "9": 0x0A, "0": 0x0B, "Y": 0x15, "U": 0x16, "I": 0x17, "O": 0x18, "P": 0x19,
             "J": 0x24, "K": 0x25, "L": 0x26, "B": 0x30, "N": 0x31, "M": 0x32})
VK = {"F1": 0x70, "F2": 0x71, "F3": 0x72, "F4": 0x73, "F5": 0x74, "F6": 0x75, "F7": 0x76, "F8": 0x77,
      "F9": 0x78, "F10": 0x79, "F11": 0x7A, "F12": 0x7B, "END": 0x23, "HOME": 0x24, "INSERT": 0x2D,
      "PAUSE": 0x13, "PGUP": 0x21, "PGDN": 0x22, "SCROLL": 0x91}
VK.update({"NUM%d" % i: 0x60 + i for i in range(10)})

if IS_WIN:
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass

    ULONG_PTR = ctypes.c_size_t

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]

    class _INPUTUNION(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _anonymous_ = ("u",)
        _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                    ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                    ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                    ("biClrImportant", wintypes.DWORD)]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

    def _proto(func, restype, *argtypes):
        func.argtypes = list(argtypes)
        func.restype = restype

    _proto(user32.SendInput, wintypes.UINT, wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
    _proto(user32.GetAsyncKeyState, ctypes.c_short, ctypes.c_int)
    _proto(user32.GetSystemMetrics, ctypes.c_int, ctypes.c_int)
    _proto(user32.GetForegroundWindow, wintypes.HWND)
    _proto(user32.SetForegroundWindow, wintypes.BOOL, wintypes.HWND)
    _proto(user32.IsWindow, wintypes.BOOL, wintypes.HWND)
    _proto(user32.IsIconic, wintypes.BOOL, wintypes.HWND)
    _proto(user32.WindowFromPoint, wintypes.HWND, wintypes.POINT)
    _proto(user32.GetAncestor, wintypes.HWND, wintypes.HWND, wintypes.UINT)
    _proto(user32.GetClientRect, wintypes.BOOL, wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    _proto(user32.GetWindowRect, wintypes.BOOL, wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    _proto(user32.ClientToScreen, wintypes.BOOL, wintypes.HWND, ctypes.POINTER(wintypes.POINT))
    _proto(user32.GetClassNameW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
    _proto(user32.GetCursorPos, wintypes.BOOL, ctypes.POINTER(wintypes.POINT))
    _proto(user32.GetDC, wintypes.HDC, wintypes.HWND)
    _proto(user32.MessageBoxW, ctypes.c_int, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT)
    _proto(gdi32.CreateCompatibleDC, wintypes.HDC, wintypes.HDC)
    _proto(gdi32.CreateCompatibleBitmap, wintypes.HBITMAP, wintypes.HDC, ctypes.c_int, ctypes.c_int)
    _proto(gdi32.SelectObject, wintypes.HGDIOBJ, wintypes.HDC, wintypes.HGDIOBJ)
    _proto(gdi32.BitBlt, wintypes.BOOL, wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
           wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD)
    _proto(gdi32.GetDIBits, ctypes.c_int, wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
           ctypes.c_void_p, ctypes.POINTER(BITMAPINFO), wintypes.UINT)

    INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
    KEYEVENTF_KEYUP, KEYEVENTF_SCANCODE = 0x0002, 0x0008
    MOUSEEVENTF_MOVE, MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0001, 0x0002, 0x0004
    MOUSEEVENTF_VIRTUALDESK, MOUSEEVENTF_ABSOLUTE = 0x4000, 0x8000
    MOUSEEVENTF_WHEEL = 0x0800
    SRCCOPY = 0x00CC0020

    REC_VK = {"W": 0x57, "A": 0x41, "S": 0x53, "D": 0x44, "SHIFT": 0xA0, "SPACE": 0x20, "CTRL": 0xA2, "C": 0x43}
    try:
        ctypes.WinDLL("winmm").timeBeginPeriod(1)        # dokladniejsze krotkie pauzy (odtwarzanie trasy)
    except Exception:
        pass

    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HANDLE),
                    ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HANDLE),
                    ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]

    class RAWINPUTDEVICE(ctypes.Structure):
        _fields_ = [("usUsagePage", ctypes.c_uint16), ("usUsage", ctypes.c_uint16), ("dwFlags", ctypes.c_uint32),
                    ("hwndTarget", wintypes.HWND)]

    class RAWINPUTHEADER(ctypes.Structure):
        _fields_ = [("dwType", ctypes.c_uint32), ("dwSize", ctypes.c_uint32), ("hDevice", ctypes.c_void_p),
                    ("wParam", ctypes.c_size_t)]

    class RAWMOUSE(ctypes.Structure):
        _fields_ = [("usFlags", ctypes.c_uint16), ("ulButtons", ctypes.c_uint32), ("ulRawButtons", ctypes.c_uint32),
                    ("lLastX", ctypes.c_int32), ("lLastY", ctypes.c_int32), ("ulExtraInformation", ctypes.c_uint32)]

    class RAWINPUT_MOUSE(ctypes.Structure):
        _fields_ = [("header", RAWINPUTHEADER), ("mouse", RAWMOUSE)]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _proto(kernel32.GetModuleHandleW, wintypes.HMODULE, wintypes.LPCWSTR)
    _proto(kernel32.SetThreadExecutionState, ctypes.c_uint32, ctypes.c_uint32)
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x00000001, 0x00000002
    _proto(user32.RegisterClassW, wintypes.ATOM, ctypes.POINTER(WNDCLASSW))
    _proto(user32.CreateWindowExW, wintypes.HWND, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
           ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HANDLE,
           wintypes.HINSTANCE, ctypes.c_void_p)
    _proto(user32.DefWindowProcW, LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    _proto(user32.GetMessageW, ctypes.c_int, ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT,
           wintypes.UINT)
    _proto(user32.DispatchMessageW, LRESULT, ctypes.POINTER(wintypes.MSG))
    _proto(user32.RegisterRawInputDevices, wintypes.BOOL, ctypes.POINTER(RAWINPUTDEVICE), wintypes.UINT,
           wintypes.UINT)
    _proto(user32.GetRawInputData, wintypes.UINT, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p,
           ctypes.POINTER(wintypes.UINT), wintypes.UINT)

    class RawMouse:
        """Odbiera od systemu surowe ruchy myszy (Raw Input) do nagrywania trasy.
        To zwykly odbiornik zdarzen wejscia w naszym wlasnym, ukrytym okienku - z gra nie ma nic wspolnego."""

        def __init__(self):
            self.lock = threading.Lock()
            self.dx = self.dy = 0
            self.err = None
            self.ready = threading.Event()
            threading.Thread(target=self._run, daemon=True).start()
            if not self.ready.wait(3.0) and not self.err:
                self.err = _("odbiornik myszy nie wystartowal")

        def take(self):
            with self.lock:
                d = (self.dx, self.dy)
                self.dx = self.dy = 0
            return d

        def _wndproc(self, hwnd, msg, wparam, lparam):
            if msg == 0x00FF:                                    # WM_INPUT
                try:
                    buf = (ctypes.c_byte * 128)()
                    size = wintypes.UINT(128)
                    got = user32.GetRawInputData(lparam, 0x10000003, buf, ctypes.byref(size),
                                                 ctypes.sizeof(RAWINPUTHEADER))
                    if got not in (0, 0xFFFFFFFF) and got >= ctypes.sizeof(RAWINPUT_MOUSE):
                        ri = ctypes.cast(buf, ctypes.POINTER(RAWINPUT_MOUSE)).contents
                        if ri.header.dwType == 0 and not (ri.mouse.usFlags & 1):     # mysz, ruch wzgledny
                            with self.lock:
                                self.dx += ri.mouse.lLastX
                                self.dy += ri.mouse.lLastY
                except Exception:
                    pass
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        def _run(self):
            try:
                self._proc = WNDPROC(self._wndproc)              # trzymamy referencje, zeby nie znikla
                hinst = kernel32.GetModuleHandleW(None)
                wc = WNDCLASSW()
                wc.lpfnWndProc = self._proc
                wc.hInstance = hinst
                wc.lpszClassName = "HarvestMacroRawInput%d" % id(self)
                user32.RegisterClassW(ctypes.byref(wc))
                hwnd = user32.CreateWindowExW(0, wc.lpszClassName, "raw", 0, 0, 0, 0, 0, wintypes.HWND(-3), None,
                                              hinst, None)       # HWND_MESSAGE: okno tylko na komunikaty
                if not hwnd:
                    raise OSError(_("CreateWindowExW: blad %d") % ctypes.get_last_error())
                rid = RAWINPUTDEVICE(1, 2, 0x00000100, hwnd)     # mysz, RIDEV_INPUTSINK
                if not user32.RegisterRawInputDevices(ctypes.byref(rid), 1, ctypes.sizeof(RAWINPUTDEVICE)):
                    raise OSError(_("RegisterRawInputDevices: blad %d") % ctypes.get_last_error())
            except Exception as e:
                self.err = repr(e)
                self.ready.set()
                return
            self.ready.set()
            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.DispatchMessageW(ctypes.byref(msg))

    def client_rect(hwnd):
        """Obszar klienta okna we wspolrzednych ekranu: (x, y, szer, wys) albo None."""
        if not hwnd or not user32.IsWindow(hwnd) or user32.IsIconic(hwnd):
            return None
        rc = wintypes.RECT()
        pt = wintypes.POINT(0, 0)
        if not user32.GetClientRect(hwnd, ctypes.byref(rc)) or not user32.ClientToScreen(hwnd, ctypes.byref(pt)):
            return None
        return pt.x, pt.y, rc.right - rc.left, rc.bottom - rc.top

    def window_class(hwnd):
        buf = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, buf, 128)
        return buf.value

    class WinScreen:
        """Zrzuty ekranu we wspolrzednych 1920x1080 liczonych wzgledem okna gry."""

        def __init__(self):
            self.SW = user32.GetSystemMetrics(0)
            self.SH = user32.GetSystemMetrics(1)
            self.vx = user32.GetSystemMetrics(76)
            self.vy = user32.GetSystemMetrics(77)
            self.vw = user32.GetSystemMetrics(78) or self.SW
            self.vh = user32.GetSystemMetrics(79) or self.SH
            self.sdc = user32.GetDC(None)
            self.mdc = gdi32.CreateCompatibleDC(self.sdc)
            self.bmps = {}
            self.lock = threading.Lock()
            self.hwnd = None
            self._t = 0.0
            self._set(0, 0, self.SW, self.SH)

        def _set(self, cx, cy, cw, ch):
            # Dowolna rozdzielczosc: obraz gry przeliczany z 1920x1080. Okno 16:9 (720p, 900p, 1440p, 4K...)
            # skaluje sie dokladnie. Szersze (21:9) - interfejs wg wysokosci, wysrodkowany w poziomie;
            # wezsze (16:10, 4:3) - wg szerokosci, wysrodkowany w pionie.
            self.cx, self.cy, self.W, self.H = cx, cy, cw, ch
            self.k = min(cw / 1920.0, ch / 1080.0)
            self.ox = cx + (cw - 1920 * self.k) / 2.0
            self.oy = cy + (ch - 1080 * self.k) / 2.0
            self.native = (abs(self.k - 1.0) < 1e-6 and float(self.ox).is_integer() and float(self.oy).is_integer())

        def set_window(self, hwnd):
            self.hwnd = hwnd
            self.update(force=True)

        def update(self, force=False):
            now = time.perf_counter()
            if not force and now - self._t < 0.25:
                return
            self._t = now
            rc = client_rect(self.hwnd) if self.hwnd else None
            if rc and rc[2] >= 320 and rc[3] >= 180:
                self._set(*rc)
            else:
                self._set(0, 0, self.SW, self.SH)

        def to_screen(self, x, y):
            return int(round(self.ox + x * self.k)), int(round(self.oy + y * self.k))

        def _grab_native(self, x, y, w, h):
            with self.lock:
                bmp = self.bmps.get((w, h))
                if bmp is None:
                    bmp = gdi32.CreateCompatibleBitmap(self.sdc, w, h)
                    self.bmps[(w, h)] = bmp
                old = gdi32.SelectObject(self.mdc, bmp)
                gdi32.BitBlt(self.mdc, 0, 0, w, h, self.sdc, x, y, SRCCOPY)
                gdi32.SelectObject(self.mdc, old)
                bmi = BITMAPINFO()
                bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                bmi.bmiHeader.biWidth = w
                bmi.bmiHeader.biHeight = -h          # od gory do dolu
                bmi.bmiHeader.biPlanes = 1
                bmi.bmiHeader.biBitCount = 32
                bmi.bmiHeader.biCompression = 0
                buf = ctypes.create_string_buffer(w * h * 4)
                got = gdi32.GetDIBits(self.sdc, bmp, 0, h, buf, ctypes.byref(bmi), 0)
                if got != h:
                    raise RuntimeError(_("Nie udalo sie zrobic zrzutu ekranu (GetDIBits)."))
                return buf.raw

        def grab(self, x, y, w, h):
            self.update()
            if self.native:
                return self._grab_native(int(self.ox) + x, int(self.oy) + y, w, h)
            k = self.k
            sx, sy = self.to_screen(x, y)
            sw, sh = int(math.ceil(w * k)) + 1, int(math.ceil(h * k)) + 1
            raw = self._grab_native(sx, sy, sw, sh)
            px = memoryview(raw).cast("I")
            pick = operator.itemgetter(*[min(sw - 1, int(i * k)) for i in range(w)])
            out, last, row = [], None, b""
            for j in range(h):
                y = min(sh - 1, int(j * k))
                if y != last:
                    last, row = y, array.array("I", pick(px[y * sw:(y + 1) * sw].tolist())).tobytes()
                out.append(row)
            return b"".join(out)

    class WinInput:
        def __init__(self, screen):
            self.s = screen
            self.held = set()
            self.mdown = False

        def _send(self, inp):
            user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

        def _key(self, name, up):
            inp = INPUT()
            inp.type = INPUT_KEYBOARD
            inp.ki = KEYBDINPUT(0, SCAN[name], KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0), 0, 0)
            self._send(inp)

        def key_down(self, name):
            self._key(name, False)
            self.held.add(name)

        def key_up(self, name):
            self._key(name, True)
            self.held.discard(name)

        def release_all(self):
            for name in list(self.held):
                self.key_up(name)
            self.mouse_up()

        def _mouse(self, dx, dy, flags):
            inp = INPUT()
            inp.type = INPUT_MOUSE
            inp.mi = MOUSEINPUT(int(dx), int(dy), 0, flags, 0, 0)
            self._send(inp)

        def move_rel(self, dx, dy):
            if dx or dy:
                self._mouse(dx, dy, MOUSEEVENTF_MOVE)

        def wheel(self, n):
            """Kolko myszy o n zabkow (+ w gore)."""
            inp = INPUT()
            inp.type = INPUT_MOUSE
            inp.mi = MOUSEINPUT(0, 0, (120 * n) & 0xFFFFFFFF, MOUSEEVENTF_WHEEL, 0, 0)
            self._send(inp)

        def move_abs(self, x, y):
            s = self.s
            nx = int((x - s.vx) * 65535 / max(1, s.vw - 1))
            ny = int((y - s.vy) * 65535 / max(1, s.vh - 1))
            self._mouse(nx, ny, MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK)

        def cursor_pos(self):
            pt = wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            return pt.x, pt.y

        # ---- podsluch wlasnego wejscia przy nagrywaniu trasy (tylko odczyt z systemu) ----
        def raw_start(self):
            """Uruchom odbior ruchow myszy. Zwraca opis bledu albo None."""
            if getattr(self, "raw", None) is None or self.raw.err:
                self.raw = RawMouse()
            return self.raw.err

        def raw_take(self):
            return self.raw.take()

        def keys_down(self, names):
            return set(n for n in names if user32.GetAsyncKeyState(REC_VK[n]) & 0x8000)

        def hotkey_down(self, name):
            return bool(user32.GetAsyncKeyState(VK[name]) & 0x8000)

        def nudge_awake(self):
            """Wyzeruj licznik bezczynnosci Windows: ponowna prosba 'nie usypiaj' + mysz o 1 punkt i z powrotem.
            Dla systemu to zwykla aktywnosc uzytkownika, wiec dziala tez tam, gdzie sama prosba jest ignorowana.
            Kamera wraca dokladnie tam, gdzie byla; postac sie nie rusza."""
            try:
                kernel32.SetThreadExecutionState(ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)
            except Exception:
                pass
            self.move_rel(1, 0)
            time.sleep(0.03)
            self.move_rel(-1, 0)

        def over_game(self, x, y):
            """Czy w tym punkcie ekranu jest okno gry, a nie np. okienko programu, ktore na nim lezy?"""
            if not self.s.hwnd:
                return True
            return user32.GetAncestor(user32.WindowFromPoint(wintypes.POINT(int(x), int(y))), 2) == self.s.hwnd

        def mouse_down(self):
            self._mouse(0, 0, MOUSEEVENTF_LEFTDOWN)
            self.mdown = True

        def mouse_up(self):
            if self.mdown:
                self._mouse(0, 0, MOUSEEVENTF_LEFTUP)
                self.mdown = False


class DemoScreen:
    """Atrapa do podgladu okienka poza Windowsem / bez gry (uruchomienie z --demo)."""
    W, H, SW, SH = 1920, 1080, 1920, 1080
    hwnd = None

    def set_window(self, hwnd):
        pass

    def to_screen(self, x, y):
        return int(x), int(y)

    def grab(self, x, y, w, h):
        return bytes(w * h * 4)


class DemoInput:
    held = set()

    def release_all(self):
        pass


# =====================================================================================
#  LOGIKA MAKRA
# =====================================================================================
class Stop(Exception):
    pass


class CalError(Stop):
    """Kalibracja sie nie udala."""


LOG_SINK = None


def log(msg):
    line = time.strftime("[%H:%M:%S] ") + msg
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    if LOG_SINK:
        LOG_SINK(line)
    else:
        try:
            print(line, flush=True)
        except Exception:
            pass


def beep(freq=880, ms=120):
    try:
        import winsound
        winsound.Beep(freq, ms)
    except Exception:
        pass


# =====================================================================================
#  TRASY  -  kazda trasa to osobny plik w folderze "trasy" obok makra (mozna je wysylac i wrzucac na GitHuba)
# =====================================================================================
def _num(v, lo, hi):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi


def check_route(r):
    """Sprawdza trase (takze cudza): zwraca gotowy slownik albo None. Przepuszcza TYLKO ruch myszy i klawisze
    chodzenia z REC_KEYS, w rozsadnych ilosciach - plik z trasa nie moze wcisnac niczego innego."""
    try:
        if r.get("version") == 1 and r.get("segments"):              # stary format: stol 2 (opcjonalnie), sejf, dom
            kinds = (["table"] if r.get("use_table2") else []) + ["safe", "home"]
            r = dict(r, stops=[dict(seg, type=k) for seg, k in zip(r["segments"], kinds)], version=2)
            r.pop("segments", None)
        stops = r.get("stops")
        if r.get("version") != 2 or not isinstance(stops, list) or not 1 <= len(stops) <= 60:
            return None
        if stops[-1].get("type") != "home" or any(s.get("type") not in ("table", "safe") for s in stops[:-1]):
            return None
        for s in stops:
            last = 0.0
            if not _num(s.get("dur", 0), 0, 400) or len(s["events"]) > 200000:
                return None
            for e in s["events"]:
                if not _num(e[0], last - 0.01, 400):
                    return None
                last = e[0]
                if e[1] == "m":
                    if not (len(e) == 4 and type(e[2]) is int and type(e[3]) is int
                            and abs(e[2]) < 100000 and abs(e[3]) < 100000):
                        return None
                elif e[1] not in ("d", "u") or e[2] not in REC_KEYS:
                    return None
            comp = s.get("compass")
            if comp is not None and not (isinstance(comp, list) and all(_num(v, 0, 1000) for v in comp)):
                return None
            if not isinstance(s.get("gates", {}), dict) or not all(_num(v, -1, 400) for v in s.get("gates", {}).values()):
                return None
        if not _num(r.get("c360", 8000), 200, 200000):
            r = dict(r)
            r.pop("c360")
        m = r.get("map")
        if m is not None and not (isinstance(m, list) and all(isinstance(x, str) and x[:2] in SLOTS and x[2:] in ("", "<", ">") for x in m)):
            r = dict(r)
            r.pop("map")
        return r
    except Exception:
        return None


def read_route(path):
    try:
        if os.path.getsize(path) > 8 * 1024 * 1024:
            return None
        with open(path, "r", encoding="utf-8-sig") as f:
            return check_route(json.load(f))
    except Exception:
        return None


def route_counts(route):
    """(ile stolow, ile sejfow) - ze stolem 1, przy ktorym trasa sie zaczyna."""
    return (1 + sum(1 for x in route["stops"] if x["type"] == "table"),
            sum(1 for x in route["stops"] if x["type"] == "safe"))


def list_routes():
    """[(nazwa pliku, trasa)] z folderu tras, od najstarszej."""
    out = []
    try:
        names = sorted(os.listdir(ROUTES_DIR))
    except OSError:
        return out
    for n in names:
        if n.lower().endswith(".json"):
            r = read_route(os.path.join(ROUTES_DIR, n))
            if r:
                r["name"] = str(r.get("name") or os.path.splitext(n)[0]).strip()[:40] or "?"
                out.append((n, r))
    out.sort(key=lambda x: (x[1].get("created") if _num(x[1].get("created"), 0, 1e11) else 0, x[0]))
    return out


def save_route(route, fname=None):
    """Zapisuje trase w folderze tras. Bez fname dobiera wolna nazwe pliku. Zwraca nazwe pliku."""
    os.makedirs(ROUTES_DIR, exist_ok=True)
    if not fname:
        base = re.sub(r"[^\w\- ]+", "", str(route.get("name") or ""), flags=re.UNICODE).strip()[:40] or "trasa"
        fname, i = base + ".json", 2
        while os.path.exists(os.path.join(ROUTES_DIR, fname)):
            fname = "%s (%d).json" % (base, i)
            i += 1
    path = os.path.join(ROUTES_DIR, fname)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(route, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)
    return fname


def free_name(route=None):
    """Nazwa dla nowej trasy: 'Trasa 2 - 6 stołów'."""
    used = {r["name"] for _f, r in list_routes()}
    tail = " - " + tables_text(route_counts(route)[0]) if route else ""
    i = len(used) + 1
    while any(u == _("Trasa %d") % i or u.startswith(_("Trasa %d") % i + " ") for u in used):
        i += 1
    return _("Trasa %d") % i + tail


def tables_text(n):
    if LANG == "en":
        return "%d table%s" % (n, "" if n == 1 else "s")
    one = {"de": ("Tisch", "Tische"), "es": ("mesa", "mesas"), "fr": ("table", "tables"), "pt": ("mesa", "mesas")}.get(LANG)
    if one:
        return "%d %s" % (n, one[n != 1])
    few = n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14)
    if LANG in ("ru", "uk"):
        w = ("стол", "стола", "столов") if LANG == "ru" else ("стіл", "столи", "столів")
        return "%d %s" % (n, w[0] if n % 10 == 1 and n % 100 != 11 else (w[1] if few else w[2]))
    if n == 1:
        return "1 stół"
    return "%d %s" % (n, "stoły" if few else "stołów")


def same_sens(route, c360):
    """Starsze nagrania maja czasem dopisana zla czulosc. Stoly stoja naprzeciwko siebie, wiec obrot miedzy nimi
    to pol obrotu: jesli w nagraniu ma tyle krokow, co dzis pol obrotu, to czulosc jest ta sama i nic nie przeliczaj."""
    turns = [abs(sum(e[2] for e in s["events"] if e[1] == "m")) for s in route["stops"] if s["type"] == "table"]
    turns = [n for n in turns if n > c360 / 6.0]
    return bool(turns) and all(abs(n / (c360 / 2.0) - 1.0) <= 0.08 for n in turns)


def scale_route(route, c360):
    """Trasa nagrana przy innej czulosci myszy (np. pobrana): przelicza ruchy kamery na te czulosc.
    Roznice do 3% to tylko niedokladnosc kalibracji - wtedy zostaje 1:1 jak w nagraniu."""
    k = (c360 / route["c360"]) if c360 and route.get("c360") else 1.0
    if abs(k - 1.0) <= 0.03 or (abs(k - 1.0) > 0.1 and same_sens(route, c360)):
        return route
    stops = []
    for s in route["stops"]:
        ax = ay = 0.0
        ox = oy = 0
        ev = []
        for e in s["events"]:
            if e[1] == "m":
                ax += e[2] * k
                ay += e[3] * k
                dx, dy = int(round(ax)) - ox, int(round(ay)) - oy
                ox += dx
                oy += dy
                if dx or dy:
                    ev.append([e[0], "m", dx, dy])
            else:
                ev.append(e)
        stops.append(dict(s, events=ev))
    return dict(route, stops=stops, c360=c360)


# ---- gdzie w pokoju stoja stoly z trasy (do mapki) ------------------------------------
# Gra stawia stoly po kolei: prawa kolumna od gory do dolu (A1, B1, C1), potem lewa od gory (A2, B2, C2).
# Metry: y rosnie w strone sciany z sejfem (na mapce w prawo), x rosnie w dol mapki.
SLOTS = {"A1": (-3.3, 0.0), "B1": (0.0, 0.0), "C1": (3.3, 0.0), "A2": (-3.3, -3.5), "B2": (0.0, -3.5), "C2": (3.3, -3.5)}
TABLE_NO = {"A1": 1, "B1": 2, "C1": 3, "A2": 4, "B2": 5, "C2": 6}      # numery w oknie i w dzienniku
SAFE_POS = (1.35, 3.52)
SAFE_STAND = (1.35, 2.6)
LANE = 1.65                 # przejscie jest tyle na bok od srodka stolu


def guess_map(route, c360):
    """Zgaduje, przy ktorych miejscach stoja stoly trasy: sklada nagrane kroki i obroty i szuka ustawienia,
    ktore najlepiej pasuje do pokoju (stoly, przejscia, sejf). Zwraca liste miejsc: stol 1, stol 2, ...
    Znak na koncu mowi, z ktorej strony stolu sie stoi: "A1>" = z prawej, "B1<" = z lewej."""
    c360 = route.get("c360") or c360 or 8000.0
    legs, yaw = [], 0.0
    for s in route["stops"]:                             # przesuniecie kazdego odcinka w ukladzie startu
        held, last, x, y = set(), 0.0, 0.0, 0.0
        for e in list(s["events"]) + [[s.get("dur", 0), "", ""]]:
            f, r = ("W" in held) - ("S" in held), ("D" in held) - ("A" in held)
            if f or r:
                v = max(0.0, e[0] - last) * (1.5 if "SHIFT" in held else 1.0) / math.hypot(f, r)
                a = math.radians(yaw)
                x += (f * math.sin(a) + r * math.cos(a)) * v
                y += (f * math.cos(a) - r * math.sin(a)) * v
            last = e[0]
            if e[1] == "m":
                yaw += e[2] * 360.0 / c360
            elif e[1] == "d":
                held.add(e[2])
            elif e[1] == "u":
                held.discard(e[2])
        legs.append((s["type"], x, y, yaw))
    spots = [(n, cx + sd * LANE, cy, 270.0 if sd > 0 else 90.0, ">" if sd > 0 else "<") for n, (cx, cy) in SLOTS.items() for sd in (-1, 1)]

    def off(a, b):
        return abs((a - b + 180.0) % 360.0 - 180.0)

    n_tab = route_counts(route)[0]
    late = {n: 0.0 if i < n_tab else 1.5 for i, n in enumerate(SLOTS)}      # n stolow = zwykle n pierwszych miejsc

    best = None
    for base in (270.0, 90.0):
        for tilt in range(-45, 46, 15):
            h0 = base + tilt
            co, si = math.cos(math.radians(h0)), math.sin(math.radians(h0))
            for speed in (3.0, 3.7):
                beam = [(off(h0, s[3]) / 90.0 + late[s[0]], [s[0] + s[4]], s[1], s[2], s[1], s[2]) for s in spots if off(h0, s[3]) <= 60]
                for kind, dx, dy, yw in legs:
                    wx, wy = (dx * co + dy * si) * speed, (dy * co - dx * si) * speed
                    nxt = []
                    for cost, used, px, py, hx, hy in beam:
                        if kind == "table":
                            taken = {u[:2] for u in used}
                            opts = [(s[0] + s[4], s[1], s[2], s[3]) for s in spots if s[0] not in taken or len(used) >= 6]
                        elif kind == "safe":
                            opts = [(None, SAFE_STAND[0], SAFE_STAND[1], 0.0)]
                        else:
                            opts = [(None, hx, hy, h0)]
                        for n, qx, qy, face in opts:
                            c = math.hypot(qx - px - wx, qy - py - wy) * (0.5 if kind == "home" else 1.0)
                            c += max(0.0, off(h0 + yw, face) - 50.0) / 20.0
                            c += late[n[:2]] if n else 0.0
                            nxt.append((cost + c, used + [n] if n else used, qx, qy, hx, hy))
                    nxt.sort(key=lambda t: t[0])
                    beam = nxt[:80]
                if beam and (best is None or beam[0][0] < best[0]):
                    best = (beam[0][0], beam[0][1])
    return best[1] if best else list(SLOTS)[:1]


def route_map(route):
    """Miejsca stolow trasy: zapisane w pliku (np. poprawione recznie) albo zgadniete z nagrania."""
    n = route_counts(route)[0]
    m = route.get("map")
    if not m or len(m) != n:
        try:
            m = guess_map(route, None)
        except Exception:
            m = [list(SLOTS)[i % 6] for i in range(n)]
        route["map"] = m
    return m


# siatka przejsc: 4 alejki (x) i 4 poprzeczne przejscia (y); mapka prowadzi po niej linie trasy
_LANES = (-4.75, -1.65, 1.65, 4.75)
_ROWS = (2.05, 0.0, -1.75, -3.5, -5.2)


def _walk(a, b):
    """Najkrotsza droga po przejsciach miedzy dwoma punktami (alejka, rzad). Zwraca (dlugosc, punkty)."""
    if a == b:
        return 0.0, [a]
    import heapq
    dist, prev, q = {a: 0.0}, {}, [(0.0, a)]
    while q:
        d, u = heapq.heappop(q)
        if u == b:
            path = [b]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return d, path[::-1]
        if d > dist[u]:
            continue
        i, j = u
        near = [((i, j + k), abs(_ROWS[j + k] - _ROWS[j])) for k in (-1, 1) if 0 <= j + k < len(_ROWS)]
        if j in (0, 2, 4):                               # poprzecznie tylko nad, miedzy i pod stolami
            near += [((i + k, j), abs(_LANES[i + k] - _LANES[i]) * (1.5 if j == 2 else 1.0))
                     for k in (-1, 1) if 0 <= i + k < len(_LANES)]
        for v, w in near:
            if d + w < dist.get(v, 1e9):
                dist[v], prev[v] = d + w, u
                heapq.heappush(q, (d + w, v))
    return 1e9, [a, b]


def route_path(slots, kinds):
    """Linia trasy do narysowania. slots: miejsca kolejnych stolow, kinds: typy punktow po stole 1.
    Zwraca liste odcinkow (kazdy to lista punktow x, y w metrach) - tyle, ile punktow w kinds."""
    order = [slots[0]]
    k = 1
    for kind in kinds:
        if kind == "table":
            order.append(slots[k])
            k += 1
        else:
            order.append("safe" if kind == "safe" else "home")

    def nodes(o):
        if o == "safe":
            return [(1, 0), (2, 0)]
        cx, cy = SLOTS[o[:2]]
        return [(_LANES.index(min(_LANES, key=lambda v: abs(v - (cx + sd * LANE)))), _ROWS.index(cy))
                for sd in {"<": (-1,), ">": (1,)}.get(o[2:], (-1, 1))]

    def cost(a, b, o):
        return _walk(a, b)[0] + (abs(_LANES[b[0]] - SAFE_STAND[0]) if o == "safe" else 0.0)

    best = None
    for start in nodes(order[0]):
        layer = {start: (0.0 if start[0] in (1, 2) else 0.4, [start])}       # srodkowe alejki sa wygodniejsze
        for o in order[1:]:
            opts = [start] if o == "home" else nodes(o)
            layer = {b: min(((c + cost(a, b, o), p + [b]) for a, (c, p) in layer.items()), key=lambda t: t[0])
                     for b in opts}
        c, p = min(layer.values(), key=lambda t: t[0])
        if best is None or c < best[0]:
            best = (c, p)
    legs = []
    for i in range(1, len(order)):
        pts = [(_LANES[a], _ROWS[b]) for a, b in _walk(best[1][i - 1], best[1][i])[1]]
        if order[i] == "safe":
            pts.append(SAFE_STAND)
        if order[i - 1] == "safe":
            pts.insert(0, SAFE_STAND)
        legs.append(pts)
    return legs




class Macro:
    TABLE = ("grow_ready", "grow_wait")

    def __init__(self, screen, inp, reader=None):
        self.s = screen
        self.inp = inp
        self.rd = reader or Reader(screen)
        self.stop_evt = threading.Event()
        self.hwnd = None
        self.yaw = 0                 # obrot wzgledem pozycji startowej, w krokach myszy
        self.legs = []               # przebyte odcinki marszu w tym cyklu: (kierunek w stopniach, sekundy)
        self.leg_time = {}           # ile trwalo dojscie do kazdego celu w poprzednich cyklach
        self.route = None            # wybrana trasa (slownik) albo None - ustawia ja okno programu
        self.at = None               # gdzie jest na trasie (dla mapki)
        self.act = ""                # co robi: harvest / deposit / "" (dla mapki)
        self.on_harvest = None
        self.on_deposit = None
        self.play = None             # ta sama trasa przeliczona na te czulosc myszy (w trakcie pracy)
        self.at = None               # do mapki: (nr punktu, czy idzie, kiedy ruszyl, ile s trwa odcinek)
        self.recording = False
        self.rec_phase = ""          # "walk" = trwa nagrywanie, uzytkownik idzie
        self.rec_stops = []          # typy punktow zapisanych w trwajacym nagraniu ("table" / "safe")
        self.carrying = False        # czy w plecaku moze byc cos do odlozenia
        self.c360 = COUNTS_PER_360   # kroki myszy na 360 stopni
        self.cal_done = False        # czy po wlaczeniu programu byla juz kalibracja
        self.cur = None              # pozycja kursora w trybie UI_MOUSE = "rel"
        self.cycles = self.harvests = self.deposited = 0
        self.status = _("Zatrzymane")
        self.last_state = None
        self.on_calibrated = None    # wywolywane po udanej kalibracji (zapis ustawien)
        self.on_recorded = None      # wywolywane po zapisaniu nagranej trasy

    # ---- czas / przerwy -------------------------------------------------------------
    def now(self):
        return time.perf_counter()

    def foreground(self):
        return user32.GetForegroundWindow() if IS_WIN else None

    def sleep(self, t):
        end = self.now() + max(0.0, t)
        while True:
            if self.stop_evt.is_set():
                raise Stop(_("zatrzymane klawiszem"))
            if self.hwnd is not None and self.foreground() != self.hwnd:
                raise Stop(_("okno gry straciło fokus (alt-tab)"))
            left = end - self.now()
            if left <= 0:
                return
            self._wait(min(left, 0.02))

    def _wait(self, t):
        time.sleep(t)

    def pause(self, a, b=None):
        """Losowa, 'ludzka' pauza."""
        t = random.uniform(a, b) if b is not None else a * random.uniform(0.8, 1.3)
        self.sleep(t * SPEED)

    # ---- klawisze -------------------------------------------------------------------
    def tap(self, name, a=0.05, b=0.12):
        self.inp.key_down(name)
        try:
            self.sleep(random.uniform(a, b))
        finally:
            self.inp.key_up(name)

    # ---- obracanie kamery -----------------------------------------------------------
    def deg2c(self, deg):
        return int(round(deg * self.c360 / 360.0))

    def turn_counts(self, n, slow=1.0):
        """Plynny obrot o n krokow myszy (+ w prawo), z lekkim falowaniem w pionie, ktore sie zeruje.
        slow > 1 = spokojniejszy ruch (ustawianie kamery na starcie)."""
        if n == 0:
            return
        frac = min(1.0, abs(n) / (self.c360 / 2.0)) if self.c360 else 0.3
        dur = (0.16 + 0.55 * frac) * random.uniform(0.85, 1.25) * SPEED * slow
        t0 = self.now()
        sent = pitch = 0
        while True:
            u = (self.now() - t0) / dur
            if u >= 1.0:
                break
            e = u * u * (3 - 2 * u)
            d = int(round(e * n)) - sent
            dy = 0
            if d and random.random() < 0.2:
                dy = random.choice((-1, 1))
                pitch += dy
            self.inp.move_rel(d, dy)
            sent += d
            self.sleep(random.uniform(0.004, 0.011))
        self.inp.move_rel(n - sent, -pitch)
        self.yaw += n

    def turn_to(self, deg):
        """Obrot do kata liczonego od pozycji startowej (stol 1 = 0)."""
        self.turn_counts(self.deg2c(deg) - self.yaw)

    # ---- kalibracja czulosci z kompasu ----------------------------------------------
    def settle(self, before=None, most=0.7):
        """Poczekaj, az gra pokaze skutek ruchu mysza: najpierw obraz ma sie zmienic (wzgledem 'before'), potem stanac.
        Przy przycieciu gry staly odstep czasu to za malo. Zwraca szeroki pasek kompasu."""
        t0 = self.now()
        self.sleep(0.12)
        last, moving = self.rd.wide(), before is None
        while self.now() - t0 < most:
            self.sleep(0.05)
            cur = self.rd.wide()
            if not moving:
                s, c = profile_shift(before, cur)
                moving = c < 0.97 or abs(s) >= 0.7
            elif cur == last:
                break
            else:
                s, c = profile_shift(last, cur)
                if c >= 0.97 and abs(s) < 0.3:
                    break
            last = cur
        return self.rd.wide()

    def check_turn(self, turn, depth=0):
        """Czy 'turn' krokow myszy to dokladnie JEDEN pelny obrot? Po drodze zatrzymuje sie w 1/7, 1/5, 1/3 i 1/2:
        jesli kompas juz tam pokazuje to samo co na poczatku, to 'turn' jest kilkoma obrotami naraz i prawdziwa
        liczba jest mniejsza. Zwraca poprawiona liczbe krokow albo None (kamera wraca wtedy na miejsce)."""
        if depth > 3 or turn < 300:
            return None
        self.sleep(0.4)                              # poprzedni ruch ma byc juz na ekranie
        yaw, moved, w0 = self.yaw, 0, self.settle()
        if sum(w0) < 150:
            return None
        per, was = 360.0 * PX_PER_DEG * getattr(self.rd, "comp", 1.0) / turn, w0
        for part in (7, 5, 3, 2):
            at = int(round(turn / float(part)))
            self.turn_counts(at - moved)
            moved = at
            was = self.settle(was)
            if profile_shift(w0, was)[1] >= 0.9:
                self.turn_counts(-moved)
                self.yaw = yaw
                self.settle(was)
                return self.check_turn(turn / float(part), depth + 1)
        at = int(round(turn))
        for _try in range(4):
            self.turn_counts(at - moved)
            moved = at
            was = self.settle(was, 0.7 if _try == 0 else 0.5)
            s, c = profile_shift(w0, was)
            if c < 0.8 or abs(at + s / per - turn) > 0.05 * turn:
                break
            if abs(s) < 1.0:
                if c < 0.93:
                    break
                self.yaw = yaw                       # pelny obrot: kamera stoi tak jak przedtem
                return float(moved)
            at = moved + int(round(s / per))
        self.turn_counts(-moved)
        self.yaw = yaw
        self.settle(was)
        return None

    def sure_turn(self, turn):
        """check_turn, ale wynik inny niz oczekiwany mierzy jeszcze raz: gra mogla zgubic czesc ruchu w polowie obrotu."""
        for _try in range(3):
            got = self.check_turn(turn)
            if not got or abs(got - turn) <= 0.004 * turn:
                return got
            turn = got
        return got

    def compass_scale(self, turn):
        """Jak gesto gra rysuje kompas wzgledem nagran (1.0 = tak samo), zmierzone malymi ruchami przy znanej czulosci."""
        n, got, was = int(round(turn / 90.0)), [], self.settle()           # 4 stopnie = 14 px
        for d in (1, -1, -1, 1, 1, -1):
            self.inp.move_rel(d * n, 0)
            cur = self.settle(was)
            s, c = profile_shift(was, cur)
            if c >= 0.6 and s * d < 0:
                got.append(abs(s) / (n * 360.0 * PX_PER_DEG / turn))
            was = cur
        if len(got) < 4:
            return None
        k = sorted(got)[len(got) // 2]
        return None if not 0.5 <= k <= 2.0 else 1.0 if abs(k - 1.0) <= 0.04 else k

    def accept(self, turn):
        """Potwierdzona czulosc: zapisz ja razem ze skala kompasu."""
        self.c360, self.rd.comp = turn, 1.0
        k = self.compass_scale(turn)
        if k is not None and k != 1.0:
            self.rd.comp = k
            log(_("Kompas w grze ma teraz inną skalę niż w nagraniach (x%.2f) - uwzględniam to.") % k)
        self.cal_done = True
        if self.on_calibrated:
            self.on_calibrated()
        log(_("Kalibracja OK: %.0f kroków myszy na pełny obrót (zapisane).") % self.c360)

    def full_turn(self):
        """Sprawdza czulosc pelnym obrotem: kreci kamera, az kompas pokaze to samo co na poczatku. To jest dokladnie
        360 stopni, niezaleznie od tego, jak gesto gra rysuje kompas. Zwraca liczbe krokow myszy albo None."""
        est, yaw, p0, w0 = self.c360, self.yaw, self.rd.compass(), self.rd.wide()
        per = 360.0 * PX_PER_DEG / est                   # px kompasu na krok myszy
        moved = 0
        for part in (0.3, 0.3):
            self.turn_counts(int(est * part))
            moved += int(est * part)
        step, seen = int(est * 0.05), []

        def look(at):
            """Stan w miejscu 'at' (kroki od poczatku), dosun sie do najlepszego dopasowania, zwroc (zgodnosc, miejsce)."""
            nonlocal moved
            c = 0.0
            for _try in range(2):
                self.turn_counts(at - moved)
                moved = at
                self.sleep(0.15)
                s, c = profile_shift(w0, self.rd.wide())
                if abs(s) < 1.0:
                    break
                at = moved + int(round(s / per))
            return c, moved

        for _i in range(24):                             # najwyzej 1.8 obrotu, nigdy bez konca
            self.sleep(0.15)
            s, c, _unused = profile_match(p0, self.rd.compass(), 100)
            at = moved + int(round(s / per))
            seen.append((c, at))
            if c >= 0.93:                                # moze to juz: porownaj szerszy pasek
                back = moved
                c, at = look(at)
                if c >= 0.97:
                    self.yaw = yaw
                    return at
                self.turn_counts(back - moved)
                moved = back
            self.turn_counts(step)
            moved += step
        best = []                                        # nic od razu pewnego: porownaj najlepsze miejsca z calego obrotu
        for c, at in sorted(seen, reverse=True):
            if all(abs(at - b) > est * 0.025 for b in best):
                best.append(at)
            if len(best) == 4:
                break
        got = sorted((look(at) for at in best), reverse=True)
        found = None
        if got[0][0] >= 0.8 and got[0][0] - got[1][0] >= 0.04:
            found = got[0][1]
        self.turn_counts((found or 0) - moved)           # nic pewnego: wroc tam, gdzie kamera byla
        self.yaw = yaw
        return found

    def aim_back(self, aim):
        """Ustaw kamere tam, gdzie celowal gracz (aim = pasek kompasu sprzed kalibracji). Gra potrafi zgubic czesc ruchu
        myszy, wiec samo odjecie tych samych krokow nie wystarcza: szukaj na kompasie, w razie czego po calym kole."""
        if sum(aim) < 150 or not self.c360:
            return True                              # kompasu nie bylo widac: nie ma z czym porownac
        yaw, moved = self.yaw, 0
        for deg in [0] + [40] * 9 + [25] * 15:       # drugie kolo gesciej
            self.turn_counts(self.deg2c(deg))
            moved += self.deg2c(deg)
            self.settle()
            s, c, margin = profile_match(aim, self.rd.compass(), 100)
            if c >= 0.9 and margin >= HEADING_MARGIN and self.fix_heading(aim):
                self.yaw = yaw
                return True
        self.turn_counts(-moved)
        self.yaw = yaw
        return False

    def keep_aim(self, fn):
        """Kalibracja kreci kamera; po niej ma patrzec dokladnie tam, gdzie patrzyla przedtem."""
        self.room = None
        aim, comp = self.rd.compass(), getattr(self.rd, "comp", 1.0)

        def back():
            now, self.rd.comp = getattr(self.rd, "comp", 1.0), comp      # ta sama skala paska co w 'aim'
            try:
                return self.aim_back(aim)
            finally:
                self.rd.comp = now
        try:
            fn(back)
        except CalError:
            back()
            raise
        if not back():
            raise Stop(_("po kalibracji nie umiem ustawić kamery z powrotem - wyceluj w stół 1 i wciśnij F8 jeszcze raz"))

    def prepare(self):
        """Pierwszy start po wlaczeniu programu: zmierz czulosc od nowa (gracz mogl ja zmienic w grze).
        Gdy pomiar sie nie uda, a jest zapisany wczesniejszy, pracuj na nim."""
        if self.cal_done or COUNTS_PER_360 is not None:
            return
        self.keep_aim(self._prepare)

    def _prepare(self, back):
        old, comp = self.c360, getattr(self.rd, "comp", 1.0)
        try:
            if old:                                  # zwykle nic sie nie zmienilo: wystarczy jeden obrot
                self.status = _("Kalibracja")
                log(_("Kalibracja: sprawdzam zapisaną czułość jednym obrotem kamery..."))
                turn = self.sure_turn(old)
                if not turn and back():              # gra sie przyciela? ustaw kamere z powrotem i sprawdz jeszcze raz
                    turn = self.sure_turn(old)
                if turn:
                    return self.accept(turn)
                log(_("Zapisana czułość się nie zgadza - mierzę od nowa."))
            self._calibrate()
        except Stop as e:
            if old is None or not self.cal_failed(e):
                raise
            self.c360, self.rd.comp = old, comp
            log(_("Kalibracja się nie udała - używam poprzedniej: %.0f.") % old)

    @staticmethod
    def cal_failed(e):
        return isinstance(e, CalError)

    def calibrate(self):
        self.keep_aim(lambda _back: self._calibrate())

    def _calibrate(self):
        self.status = _("Kalibracja")
        self.rd.comp = 1.0
        log(_("Kalibracja: mierze czulosc myszy na kompasie (kilka malych ruchow kamera)..."))
        p0 = self.rd.compass()
        if sum(p0) < 150:
            raise CalError(_("nie widze kompasu u gory okna gry (zasloniety? zla rozdzielczosc okna?)"))
        moved = 0
        ok = False
        for _again in range(4):
            n = 4
            for _try in range(16):
                w0 = self.rd.wide()
                self.inp.move_rel(n, 0)
                moved += n
                s, c = profile_shift(w0, self.settle(w0, 0.3))
                if c >= 0.6 and abs(s) >= 13:
                    ok = True
                    break
                n = int(n * 1.6) + 1
                if n > 4000:
                    break
            if ok:                                   # polowa ruchu = polowa przesuniecia? jesli nie, to pomylone cyfry
                half = []
                for d in (-1, 1, -1):
                    w0 = self.rd.wide()
                    self.inp.move_rel(d * (n // 2), 0)
                    moved += d * (n // 2)
                    h, c = profile_shift(w0, self.settle(w0))
                    half.append(c >= 0.6 and h * d < 0 and abs(abs(h) * n / (n // 2) - abs(s)) <= 0.25 * abs(s))
                ok = sum(half) >= 2 and s < 0
            if ok:
                break
            self.inp.move_rel(-moved, 0)             # gra sie przyciela: wroc, odczekaj i zacznij od malych ruchow
            moved = 0
            self.sleep(0.6)
            self.settle()
        if not ok:
            self.inp.move_rel(-moved, 0)
            raise CalError(_("kalibracja sie nie udala (kompas nie reaguje na ruch myszy) - ustaw COUNTS_PER_360 recznie"))
        samples = []
        for direction in (-1, -1, -1, 1, 1, 1, 1, -1, -1, 1):
            w0 = self.rd.wide()
            self.inp.move_rel(direction * n, 0)
            moved += direction * n
            s, c = profile_shift(w0, self.settle(w0))
            if c >= 0.6 and abs(s) >= 4 and (s < 0) == (direction > 0):
                samples.append(abs(s))
        self.inp.move_rel(-moved, 0)          # wracamy dokladnie tam, gdzie kamera byla
        self.sleep(0.15)
        if len(samples) < 4:
            raise CalError(_("kalibracja niepewna (za malo dobrych pomiarow) - sprobuj F7 jeszcze raz, stojac w miejscu"))
        med = sorted(samples)[len(samples) // 2]
        good = [v for v in samples if abs(v - med) <= 0.25 * med]      # odrzuc odstajace pomiary
        px_per_count = sum(good) / (n * len(good))
        old, self.c360 = self.c360, 360.0 * PX_PER_DEG / px_per_count
        log(_("Sprawdzam czułość pełnym obrotem kamery..."))
        self.sleep(0.4)
        full = self.full_turn()
        turn = full and self.sure_turn(full)
        if turn:
            left = int(round(turn * round(full / turn) - full))
            self.inp.move_rel(left, 0)               # niedokladnosc pierwszego obrotu: kamera ma stac jak na poczatku
            return self.accept(turn)
        if old:                                      # bez potwierdzenia nie zmieniaj czulosci, ktora dzialala
            self.c360 = old
            raise CalError(_("pełny obrót kamery nie potwierdził pomiaru"))
        log(_("UWAGA: pełny obrót nie potwierdził czułości. Jeśli makro źle skręca, stań w miejscu i wciśnij F7."))
        self.cal_done = True
        if self.on_calibrated:
            self.on_calibrated()
        log(_("Kalibracja OK: %.0f kroków myszy na pełny obrót (zapisane).") % self.c360)

    # ---- dochodzenie do celu --------------------------------------------------------
    def state(self):
        self.last_state = self.rd.prompt()
        return self.last_state

    def walk_until(self, want, max_t):
        t0 = self.now()
        self.inp.key_down(KEY_FORWARD)
        try:
            while self.now() - t0 < max_t:
                self.sleep(0.03)
                if self.state() in want:
                    self.sleep(random.uniform(*WALK_EXTRA))
                    return True
            return False
        finally:
            self.inp.key_up(KEY_FORWARD)
            self.legs.append((self.yaw * 360.0 / self.c360, self.now() - t0))   # zapamietaj odcinek marszu

    def walk_for(self, t):
        t0 = self.now()
        self.inp.key_down(KEY_FORWARD)
        try:
            self.sleep(t)
        finally:
            self.inp.key_up(KEY_FORWARD)
            self.legs.append((self.yaw * 360.0 / self.c360, self.now() - t0))

    def go_home(self):
        """Powrot pod stol 1 PO WLASNYCH SLADACH: kazdy odcinek, ktorym makro przyszlo, przechodzi z powrotem
        w odwrotnej kolejnosci i przez tyle samo czasu (ta sama droga, wiec na pewno wolna i tej samej dlugosci).
        Ostatni odcinek - ten w strone stolu 1 - konczy ramka stolu, a nie zegar, wiec nie da sie stolu minac."""
        self.status = _("Wraca: stół 1")
        legs = [(d, t) for d, t in self.legs if t > 0.05]
        found = False
        for i, (d, t) in enumerate(reversed(legs)):
            back = ((d + 180.0 + 180.0) % 360.0) - 180.0          # kierunek przeciwny do tamtego odcinka
            self.turn_to(back)
            self.pause(0.08, 0.18)
            if i == len(legs) - 1 and abs(back) <= 35:            # to juz prosta do stolu 1
                self.walk_for(t * 0.55)                           # pierwsza polowa na pewno (tu stolu jeszcze nie ma)
                found = self.walk_until(self.TABLE, t * 0.45 + 0.4)   # reszta: az pojawi sie ramka
                log(_("Powrót: ostatnia prosta do stołu 1 %s (%.2f s + do ramki)") % ("OK" if found else _("bez ramki"),
                                                                                 t * 0.55))
            else:
                self.walk_for(t * RETURN_PART)
                log(_("Powrót: po śladach %.2f s") % (t * RETURN_PART))
            self.pause(0.05, 0.15)
        self.turn_to(0.0)
        self.pause(0.1, 0.2)
        if self.state() in self.TABLE:
            if not found:
                self.walk_for(random.uniform(*WALK_EXTRA))        # zeby nie stac na samej granicy zasiegu
        elif not (self.walk_until(self.TABLE, 0.8) or self.side_search(self.TABLE) or self.seek(self.TABLE)):
            raise Stop(_("nie znalazłem stołu 1 przy powrocie - wklej dziennik, poprawię trasę"))
        self.legs = []

    def side_search(self, want, times=(0.35, 0.7, 1.05, 1.4)):
        """Stol nie jest na wprost: szukaj go krokiem w bok, coraz szerzej w obie strony."""
        log(_("Nie widzę ramki na wprost - szukam krokiem w bok..."))
        for key, t in zip((KEY_RIGHT, KEY_LEFT, KEY_RIGHT, KEY_LEFT, KEY_RIGHT), times):
            t0 = self.now()
            self.inp.key_down(key)
            try:
                while self.now() - t0 < t:
                    self.sleep(0.03)
                    if self.state() in want:
                        self.sleep(random.uniform(0.05, 0.12))
                        return True
            finally:
                self.inp.key_up(key)
            self.pause(0.05, 0.12)
        return False

    def reacquire(self, want):
        """Ramka zniknela, choc powinna byc: krok do przodu, a jak nie pomoze - rozejrzyj sie."""
        return self.walk_until(want, 0.7) or self.seek(want)

    def seek(self, want):
        """Rozejrzyj sie lekko na boki, jesli ramka sie nie pojawila."""
        start = self.yaw
        for d in (7, -14, 21, -28, 35, -42):
            self.turn_counts(self.deg2c(d))
            self.pause(0.12, 0.2)
            if self.state() in want:
                return True
        self.turn_counts(start - self.yaw)
        return False

    def goto(self, deg, want, name):
        self.status = _("Idzie: ") + name
        self.turn_to(deg)
        self.pause(0.12, 0.25)
        if self.state() in want:
            return
        cap = WALK_MAX
        if name in self.leg_time:                    # wiemy z poprzednich cykli, ile trwa ten odcinek
            cap = min(WALK_MAX, self.leg_time[name] * 1.5 + 0.4)
        t0 = self.now()
        if self.walk_until(want, cap):
            self.leg_time[name] = self.now() - t0
            return
        log(_("Nie widzę ramki (%s) - rozglądam się...") % name)
        if self.seek(want) or self.walk_until(want, 1.2):
            return
        raise Stop(_("nie znalazłem: %s. Popraw kąty obrotu w ustawieniach albo stań jak na nagraniu i wystartuj ponownie") % name)

    # ---- zbior ----------------------------------------------------------------------
    def harvest(self, name):
        self.act = "harvest"
        try:
            got = self._harvest(name)
        finally:
            self.act = ""
        if got and self.on_harvest:
            self.on_harvest()                # licznik na mapce (makro z niego nie korzysta)
        return got

    def _harvest(self, name):
        for attempt in range(3):
            if self.state() != "grow_ready":
                return attempt > 0
            log(_("Zbieram: %s") % name)
            self.status = _("Zbiera: ") + name
            self.harvests += 1
            self.carrying = True
            t0 = self.now()
            if HARVEST_MODE == "tap":
                self.tap(KEY_INTERACT)
            else:
                self.inp.key_down(KEY_INTERACT)
            try:
                off = 0
                while self.now() - t0 < HARVEST_MAX:
                    self.sleep(random.uniform(0.08, 0.14))
                    if self.state() != "grow_ready":
                        off += 1
                        if off >= 2 and self.now() - t0 > 0.35:
                            break
                    else:
                        off = 0
            finally:
                if HARVEST_MODE != "tap":
                    self.inp.key_up(KEY_INTERACT)
            self.pause(0.3, 0.65)
            if self.state() != "grow_ready":
                return True
        raise Stop(_("Harvest nie przechodzi (napis dalej jasny). Sprobuj HARVEST_MODE = 'tap' albo 'hold'"))

    def keep_awake_tick(self):
        """Podczas dlugiego czekania: co ok. minute daj Windowsowi znak zycia, zeby nie uspil komputera."""
        if not KEEP_AWAKE:
            return
        if self.now() >= getattr(self, "_awake_next", 0.0):
            if getattr(self, "_awake_next", 0.0):
                nudge = getattr(self.inp, "nudge_awake", None)
                if nudge:
                    nudge()
            self._awake_next = self.now() + random.uniform(*AWAKE_EVERY)

    def periodic_key_tick(self):
        """Co Z_EVERY_MIN minut kliknij KEY_PERIODIC. Wolane tylko w spokojnych chwilach (czekanie przy stole,
        miedzy odcinkami trasy), wiec nie wchodzi w trzymanie E, otwarty sejf ani odtwarzanie marszu."""
        if Z_EVERY_MIN <= 0:
            return
        last = getattr(self, "_z_last", None)
        if last is None:
            self._z_last = self.now()
            return
        if self.now() - last < Z_EVERY_MIN * 60.0:
            return
        self._z_last = self.now()
        self.pause(0.1, 0.25)
        self.tap(KEY_PERIODIC)
        log(_("Klikam %s (co %g min).") % (KEY_PERIODIC, Z_EVERY_MIN))
        self.pause(0.15, 0.3)

    spot_ref = None                  # jak wyglada otoczenie z miejsca, w ktorym postac czeka przy stole 1
    still = False                    # podczas tego czekania juz sie nie rusza
    blind = None                     # od kiedy nie widac ramki stolu
    at_home = False                  # czeka przy stole 1 (tylko wtedy wolno robic kroki)

    def step_tick(self):
        """Podczas czekania przy stole 1: co 2-7 minut krotki krok i od razu powrot. Postac w grze rozpedza sie i hamuje,
        wiec "tyle samo z powrotem" nie wystarcza: o tym, czy wrocila, decyduje obraz po obu stronach ekranu."""
        if not STEPS or not self.at_home:
            return
        due = getattr(self, "_step_next", None)
        if due is None:
            self._step_next = self.now() + random.uniform(*STEPS_EVERY)
            return
        if self.now() < due or self.still or self.state() != "grow_wait":      # gotowe do zbioru albo cos nie tak: nie teraz
            return
        self._step_next = self.now() + random.uniform(*STEPS_EVERY)
        if not self.know_spot():                               # nie bedzie jak sprawdzic powrotu: lepiej stac
            self.still = True
            log(_("Nie widzę wyraźnie otoczenia, więc podczas tego czekania nie robię kroków."))
            return
        there, back = random.choice(((KEY_LEFT, KEY_RIGHT), (KEY_RIGHT, KEY_LEFT), (KEY_BACK, KEY_FORWARD)))   # do przodu stoi stol
        went = self.hold(there, random.uniform(0.06, 0.1))
        self.pause(0.06, 0.2)                                  # po F8 albo alt-tab nie wciska juz niczego
        self.hold(back, went)
        log(_("Krok %s i z powrotem %s, żeby postać nie stała cały czas bez ruchu.") % (there, back))
        if not self.back_to_spot() or self.state() not in self.TABLE:
            self.still = True
            log(_("Po kroku nie udało się wrócić dokładnie na miejsce, więc do końca tego czekania stoję."))

    def look(self):
        """Obraz tla bez kawalkow, ktore zaslania inne okno (np. miniokno programu): one stoja, choc postac idzie."""
        img = self.rd.spot()
        free = getattr(self.inp, "over_game", None)
        if free is None:
            return img
        for (x, y, w, _h), side in zip(SPOT_REGIONS, img):
            k = w // 3
            for b, prof in enumerate(side):
                for i in range(3):
                    if prof and not all(free(*self.s.to_screen(x + i * k + dx, y + b * SPOT_BAND + dy))
                                        for dx in (2, k // 2, k - 3) for dy in (2, SPOT_BAND // 2, SPOT_BAND - 3)):
                        prof[i * k:(i + 1) * k] = [0.0] * k
        return img

    def still_view(self):
        """Poczekaj, az postac i kamera stana. Zwraca obraz tla albo None, gdy ciagle sie zmienia."""
        last = self.look()
        for _i in range(8):
            self.pause(0.18, 0.28)
            now = self.look()
            m = self.rd.spot_moved(last, now)
            if m and abs(m[0]) <= 1 and abs(m[1]) <= 1:
                return now
            last = now
        return None

    def know_spot(self):
        """Wzor miejsca przy stole 1: ten z poczatku czekania, a gdy juz nie pasuje (urosly rosliny) - nowy."""
        now = self.still_view()
        if now is None:
            return False
        if self.spot_ref is None or self.rd.spot_moved(self.spot_ref, now) is None:
            self.spot_ref = now
        return True

    def back_to_spot(self):
        """Krotkimi krokami wroc dokladnie tam, gdzie postac stala. Zwraca, czy na pewno stoi na miejscu."""
        t, last, dead, feel = 0.05, None, set(), [KEY_LEFT, KEY_RIGHT, KEY_RIGHT, KEY_LEFT, KEY_FORWARD]
        for _i in range(18):
            now = self.still_view()
            m = self.rd.spot_moved(self.spot_ref, now) if now else None
            if m is None:                                      # nie poznaje: maly krok obok i jeszcze raz
                if not feel:
                    return False
                self.hold(feel.pop(0), 0.06)
                last = None
                continue
            if last:                                           # ile dal ostatni krok: droga rosnie z kwadratem czasu
                key, axis, was = last
                gone = abs(was - m[axis])
                if gone < 1.5:
                    if t >= 0.1:
                        dead.add(axis)                         # sciana albo stol: dalej sie nie da
                    t = min(0.12, t * 1.6)
                else:
                    t = max(0.02, min(0.12, t * math.sqrt(max(abs(m[axis]), 1.0) / gone)))
            near = SPOT_NEAR if _i < 8 else 3 * SPOT_NEAR             # najkrotszy krok bywa dluzszy niz ta roznica
            todo = [(abs(m[k]), k) for k in (0, 1) if abs(m[k]) > near and k not in dead]
            if not todo:
                return abs(m[0]) <= 3 * SPOT_NEAR and abs(m[1]) <= 6 * SPOT_NEAR
            axis = max(todo)[1]
            if last and last[1] != axis:
                t = 0.05
            key = ((KEY_RIGHT, KEY_LEFT), (KEY_FORWARD, KEY_BACK))[axis][0 if m[axis] > 0 else 1]
            last = (key, axis, m[axis])
            self.hold(key, t)
        return False

    def find_home(self):
        """Przy stole 1 zniknela ramka: wroc na miejsce wedlug obrazu, a jak to nie pomoze, poszukaj tuz obok.
        Nie idzie do przodu - tak mozna minac stol i skonczyc w innym miejscu pokoju."""
        log(_("Zniknęła ramka stołu 1 - wracam na miejsce..."))
        if self.spot_ref is not None:
            self.back_to_spot()
            if self.state() in self.TABLE:
                return True
        if self.seek(self.TABLE):
            return True
        for key, n in ((KEY_LEFT, 1), (KEY_RIGHT, 2), (KEY_LEFT, 1)):      # na koncu znow tu, gdzie zaczal
            for _i in range(n):
                self.hold(key, 0.09)
                self.pause(0.3, 0.45)
                if self.state() in self.TABLE:
                    return True
        if self.side_search(self.TABLE, (0.22, 0.44, 0.6, 0.76, 0.38)):          # gra sie przyciela i postac odjechala dalej
            if self.spot_ref is not None:
                self.back_to_spot()
            return True
        return False

    def hold(self, key, t):
        """Przytrzymaj klawisz ruchu przez t sekund. Zwraca, ile naprawde byl wcisniety."""
        t0 = self.now()
        self.inp.key_down(key)
        try:
            self._wait(t)
        finally:
            self.inp.key_up(key)
        return self.now() - t0

    def wait_ready(self, max_t=None):
        t0 = self.now()
        lost_since = None
        warned = False
        tries = 0
        if self.at_home and self.now() - getattr(self, "_home_last", -99.0) > 5:      # dopiero przyszedl pod stol 1
            self.spot_ref, self.still = None, False
        while True:
            st = self.state()
            if self.at_home:
                self._home_last = self.now()
            if st in self.TABLE:
                self.blind = None
                if self.at_home and self.spot_ref is None and self.now() - t0 > 1.5:
                    try:
                        self.spot_ref = self.look()
                    except Exception:                          # czekanie na zbiory jest wazniejsze niz kroki
                        self.spot_ref, self.still = [[], []], True
            else:
                self.blind = self.blind or self.now()
                if self.now() - self.blind > LOST_MAX:
                    raise Stop(_("od 5 minut nie widzę ramki stołu i nie umiem sam do niego wrócić. Stań przy stole 1 i wystartuj ponownie"))
            if st == "grow_ready":
                self.pause(0.15, 0.5)            # czlowiek nie reaguje w tej samej klatce
                if self.state() == "grow_ready":
                    return True
            elif st not in self.TABLE:
                lost_since = lost_since or self.now()
                if self.now() - lost_since > 2.5 and tries < 3:
                    tries += 1
                    lost_since = None
                    if self.at_home:
                        self.find_home()
                    elif tries == 1:
                        self.reacquire(self.TABLE)             # do przodu najwyzej raz, zeby nie minac stolu
                    else:
                        self.seek(self.TABLE)
                    continue
                if lost_since and self.now() - lost_since > 4 and not warned:
                    warned = True
                    log(_("Nie widzę ramki stołu (stan: %s) - czekam; jeśli celownik zjechał, ustaw go na stole.") % st)
            else:
                lost_since = None
            if max_t is not None and self.now() - t0 > max_t:
                return False
            self.keep_awake_tick()
            self.periodic_key_tick()
            self.step_tick()
            self.pause(0.3, 0.75)

    # ---- sejf -----------------------------------------------------------------------
    def cursor_to(self, x, y):
        """Ruch kursora do punktu ekranu po lekko wygietej sciezce."""
        if UI_MOUSE == "rel":
            sx, sy = self.cur
        else:
            sx, sy = self.inp.cursor_pos()
        dist = math.hypot(x - sx, y - sy)
        dur = (0.1 + min(0.25, dist / 2500.0)) * random.uniform(0.85, 1.3) * SPEED
        bow = dist * random.uniform(-0.08, 0.08)
        nx, ny = (-(y - sy) / dist, (x - sx) / dist) if dist > 1 else (0.0, 0.0)
        t0 = self.now()
        px, py = sx, sy
        while True:
            u = (self.now() - t0) / dur
            if u >= 1.0:
                break
            e = u * u * (3 - 2 * u)
            w = math.sin(math.pi * u) * bow
            tx = int(round(sx + (x - sx) * e + nx * w))
            ty = int(round(sy + (y - sy) * e + ny * w))
            self._cursor_step(px, py, tx, ty)
            px, py = tx, ty
            self.sleep(random.uniform(0.005, 0.012))
        self._cursor_step(px, py, int(x), int(y))
        self.cur = (int(x), int(y))

    def _cursor_step(self, px, py, tx, ty):
        if UI_MOUSE == "rel":
            self.inp.move_rel(tx - px, ty - py)
        else:
            self.inp.move_abs(tx, ty)

    def click(self):
        self.inp.mouse_down()
        try:
            self.sleep(random.uniform(0.04, 0.1))
        finally:
            self.inp.mouse_up()

    def wait_inventory(self, opened, max_t):
        t0 = self.now()
        while self.now() - t0 < max_t:
            if self.rd.inventory_open() == opened:
                return True
            self.sleep(0.05)
        return False

    def look_bag(self, slots, tags):
        """Zapisz, co lezy w slotach: roslina i ile sztuk. Tylko czyta ekran; blad nie moze zatrzymac odkladania."""
        try:
            for k, (kind, n) in self.rd.stacks(slots).items():
                old = tags.get(k, (None, None))
                tags[k] = (old[0] if kind is None else kind, n or old[1] or (0 if n == 0 else None))
        except Exception:
            pass

    def look_total(self):
        try:
            return self.rd.bag_total()
        except Exception:
            return None

    @staticmethod
    def count_bags(tags, gone, before, after):
        """Co trafilo do sejfu: [(roslina, ile, cena)]. Czego nie widac na slotach, wynika z tego, o ile
        spadla wartosc plecaka. None = nie da sie policzyc dokladnie."""
        known = [tags[k] for k in gone if tags.get(k, (None, None))[0] is not None and tags[k][1]]
        blind = [tags.get(k, (None, None)) for k in gone if not (tags.get(k, (None, None))[0] is not None and tags[k][1])]
        if blind:
            diff = before - after if before is not None and after is not None else None
            kinds = [t[0] for t in blind]
            got = None
            if diff is not None and None not in kinds:
                got = solve_stacks(kinds, diff - sum(n * TAG_PRICE[i] for i, n in known))
            if got is None and all(t[0] is not None and t[1] == 0 for t in blind):
                got = [1] * len(blind)                         # jedna sztuka: gra nie pisze liczby
            if got is None:
                return None
            known += list(zip(kinds, got))
        return [(i, n, n * TAG_PRICE[i]) for i, n in known]

    def save_bag(self):
        """Plecak, ktorego nie udalo sie policzyc, zapisz obok programu - na tej podstawie mozna poprawic czytanie."""
        try:
            w, h = 490, 340
            self.bag_shot = (w, h, self.s.grab(1090, 130, w, h))
        except Exception:
            self.bag_shot = None

    def write_shot(self, name="makro_harvest_plecak.png"):
        if not self.bag_shot:
            return
        try:
            w, h, buf = self.bag_shot
            raw = bytearray(w * h * 3)
            raw[0::3], raw[1::3], raw[2::3] = buf[2::4], buf[1::4], buf[0::4]
            rows = b"".join(b"\0" + bytes(raw[y * w * 3:(y + 1) * w * 3]) for y in range(h))
            out = b"\x89PNG\r\n\x1a\n"
            for tag, data in ((b"IHDR", w.to_bytes(4, "big") + h.to_bytes(4, "big") + b"\x08\x02\0\0\0"),
                               (b"IDAT", zlib.compress(rows, 6)), (b"IEND", b"")):
                out += len(data).to_bytes(4, "big") + tag + data + zlib.crc32(tag + data).to_bytes(4, "big")
            with open(os.path.join(HERE, name), "wb") as f:
                f.write(out)
        except Exception:
            pass

    def deposit(self, must_fit=True):
        self.act = "deposit"
        try:
            got = self._deposit(must_fit)
        finally:
            self.act = ""
        return got

    def open_safe(self):
        '''E przy sejfie az do skutku. Ponawia tylko wtedy, gdy dalej widac ramke 'Open': przy otwartym oknie
        ramki nie ma, wiec kolejne E nie zamknie sejfu, ktory dopiero sie rysuje.'''
        for attempt in range(5):
            if attempt:
                if self.state() != "single":
                    if self.wait_inventory(True, 1.5):
                        return
                    if self.state() != "single" and not self.seek(("single",)):
                        continue
                log(_("Sejf się nie otworzył - naciskam %s jeszcze raz.") % KEY_INTERACT)
                self.pause(0.2, 0.4)
                self.tap(KEY_INTERACT, 0.18, 0.32)             # dluzej: przy przycieciu gra gubi krotkie nacisniecie
            else:
                self.tap(KEY_INTERACT)
            if self.wait_inventory(True, 2.5):
                return
        try:
            self.bag_shot = (1920, 1080, self.s.grab(0, 0, 1920, 1080))
        except Exception:
            self.bag_shot = None
        self.write_shot("makro_harvest_sejf.png")
        log(_("Zrzut z tej chwili jest obok programu: %s.") % "makro_harvest_sejf.png")
        raise Stop(_("sejf się nie otworzył"))

    # ---- pelny sejf: tansze ziolo wylatuje, drozsze wchodzi na jego miejsce
    full = False                     # czy przy tym odkladaniu widzial, ze sejf nie ma wolnych miejsc
    dropped = 0                      # ile stosow wyrzucil teraz z plecaka
    kept = 0                         # ile stosow zostalo w plecaku po poprzednim sejfie
    scroll_at = 0                    # nad ktorym miejscem dziala kolko (SCROLL_AT)

    def park(self):
        px, py = CURSOR_PARK
        self.cursor_to(*self.s.to_screen(px + random.uniform(-40, 40), py + random.uniform(-25, 25)))
        self.pause(0.12, 0.25)

    def scrolled(self):
        """Polozenie sejfu, gdy obraz juz sie nie rusza: (ile rzedow, o ile przewiniety) albo None."""
        last = self.rd.safe_scroll()
        for _i in range(12):
            self.sleep(0.05)
            now = self.rd.safe_scroll()
            if now is not None and now == last:
                return now
            last = now
        return None

    def wheel_safe(self, n):
        """Kolko nad sejfem (n > 0 = w dol). Zwraca nowe polozenie; jak nad marginesem nic nie daje, probuje nad slotem."""
        was = self.scrolled()
        for i in range(self.scroll_at, len(SCROLL_AT)):
            x, y = SCROLL_AT[i]
            self.cursor_to(*self.s.to_screen(x + random.uniform(-2, 2), y + random.uniform(-15, 15)))
            for _k in range(abs(n)):
                self.inp.wheel(-1 if n > 0 else 1)
                self.pause(0.04, 0.09)
            if i:
                self.park()                                    # dymek przedmiotu zaslania sloty
            self.pause(0.1, 0.15)
            now = self.scrolled()
            if now is not None and now != was:
                self.scroll_at = i
                if was is not None and 0 < now[1] < (now[0] - SAFE_ROWS) * BAG_PITCH:      # na koncach przewija mniej
                    self.notch = max(self.notch or 0.0, abs(now[1] - was[1]) / float(abs(n)))
                return now
        return was if now is None else now

    notch = None                     # o ile punktow przewija jeden zabek kolka (mierzone)

    def notches(self, px):
        """Ile zabkow na raz, zeby nie przejechac za daleko (px > 0 = w dol)."""
        n = max(1, min(12, int(abs(px) / self.notch))) if self.notch else 1
        return n if px > 0 else -n

    def scroll_to(self, want):
        """Przewin sejf tak, zeby `want(rows, off)` dalo 0 (inaczej: ile punktow brakuje, + = w dol). Zwraca polozenie albo None."""
        at = self.scrolled()
        for _i in range(80):
            if at is None:
                return None
            d = want(*at)
            if not d:
                return at
            now = self.wheel_safe(self.notches(d))
            if now is None or now == at:
                return None                                    # nie da sie dalej
            at = now
        return None

    def show_row(self, r):
        """Przewin tak, zeby rzad r bylo widac w calosci."""
        high = SAFE_ROWS * BAG_PITCH
        return self.scroll_to(lambda rows, off: min(0, r * BAG_PITCH - off) or max(0, (r + 1) * BAG_PITCH - high - off))

    def scan_safe(self):
        """Obejrzyj caly sejf, przewijajac go od gory do dolu: ((rzad, kolumna) -> co tam lezy, czy widzial wszystko)."""
        self.park()
        at = self.scrolled()
        if at is None:
            return {}, False
        if at[1]:
            at = self.scroll_to(lambda rows, off: -off) or self.scrolled()
            if at is None or at[1]:
                return {}, False
        rows = at[0]
        seen = self.rd.safe_view(0)
        while True:
            done = max(k[0] for k in seen) + 1                 # rzedy 0..done-1 juz znane
            if done >= rows:
                return seen, True
            before = at
            at = self.wheel_safe(self.notches(done * BAG_PITCH - at[1]))
            if at is None or at == before or at[0] != rows or at[1] > done * BAG_PITCH:
                if at is not None and at != before and at[0] == rows:      # przeskoczyl za daleko: wroc do pominietego rzedu
                    at = self.show_row(done)
                    if at is None:
                        return seen, False
                else:
                    return seen, False
            for k, v in self.rd.safe_view(at[1]).items():
                seen.setdefault(k, v)

    def drag_out(self, x, y):
        """Przeciagnij to, co lezy w punkcie (x, y), poza okna i potwierdz, jesli gra pyta. Zwraca, czy sie udalo tak zrobic."""
        free = getattr(self.inp, "over_game", None)
        spots = [p for p in DROP_AT if free is None or free(*self.s.to_screen(*p))]
        if not spots:
            log(_("Okna innych programów zasłaniają grę obok sejfu - nie mam gdzie wyrzucić zioła."))
            return False
        self.cursor_to(*self.s.to_screen(x, y))
        self.pause(0.08, 0.18)
        self.inp.mouse_down()
        try:
            self.pause(0.1, 0.18)
            self.cursor_to(*self.s.to_screen(spots[0][0] + random.uniform(-12, 12), spots[0][1] + random.uniform(-20, 20)))
            self.pause(0.1, 0.2)
        finally:
            self.inp.mouse_up()
        t0 = self.now()
        while self.now() - t0 < 1.0:
            self.sleep(0.05)
            if self.rd.discard_ask():                          # gra czasem pyta, czy na pewno
                self.pause(0.2, 0.4)
                self.cursor_to(*self.s.to_screen(CONFIRM_AT[0] + random.uniform(-60, 60), CONFIRM_AT[1] + random.uniform(-8, 8)))
                self.pause(0.08, 0.16)
                self.click()
                t1 = self.now()
                while self.rd.discard_ask():
                    if self.now() - t1 > 2.0:
                        self.tap(KEY_CLOSE)                    # nie przyjal: odwolaj
                        self.pause(0.3, 0.5)
                        return False
                    self.sleep(0.05)
                break
        self.park()
        self.pause(0.15, 0.25)
        return True

    def toss_bag(self, k, what):
        """Wyrzuc stos `what` ze slotu plecaka `k`. Zwraca, czy na pewno zniknal."""
        self.park()
        if (self.rd.bag_view() or {}).get(k) != what:
            return False
        worth = self.rd.bag_total()
        if not self.drag_out(BAG_SLOT0[0] + BAG_PITCH * k[1] + random.uniform(-13, 13), BAG_SLOT0[1] + BAG_PITCH * k[0] + random.uniform(-13, 13)):
            return False
        for _i in range(20):
            now = self.rd.bag_total()
            if now is not None and worth is not None:
                if worth - now == what[1] * TAG_PRICE[what[0]]:
                    return True
            elif (self.rd.bag_view() or {}).get(k) == "free":
                return True
            self.sleep(0.05)
        return False

    def make_room(self, need):
        """Sejf jest pelny, a w plecaku nie zmieszcza sie nastepne zbiory: wyrzuc z plecaka `need` najtanszych stosow.
        Zlotych nie rusza. Nic nie robi, dopoki nie widzi na wlasne oczy, ze sejf naprawde jest pelny."""
        self.status = _("Sejf: robi miejsce w plecaku")
        if not self.full:
            seen, _whole = self.scan_safe()
            self.full = bool(seen) and "free" not in seen.values()
        if not self.full:
            return
        while self.dropped < need:
            bag = self.rd.bag_view() or {}
            cheap = sorted((v[0], v[1], k) for k, v in bag.items() if isinstance(v, tuple) and v[0] < 2)
            if len(cheap) < need - self.dropped:               # i tak braknie miejsca: nie wyrzucaj na darmo
                break
            kind, n, k = cheap[0]
            if not self.toss_bag(k, (kind, n)):
                log(_("Nie udało się wyrzucić zioła z plecaka."))
                break
            self.dropped += 1
        if self.dropped:
            log(_("Wyrzucone z plecaka najtańsze stosy: %d. Jest miejsce na następne zbiory.") % self.dropped)

    def toss(self, key, what):
        """Wyrzuc z sejfu stos `what` ze slotu `key`: przeciagnij go poza okna. Zwraca, czy na pewno zniknal."""
        at = self.show_row(key[0])
        if at is None:
            return False
        self.park()
        if self.rd.safe_view(at[1]).get(key) != what or self.rd.bar():      # w slocie musi lezec dokladnie to, co ma wyleciec
            return False
        worth = self.rd.safe_total()
        x = SAFE_SLOT0[0] + BAG_PITCH * key[1] + random.uniform(-13, 13)
        y = SAFE_SLOT0[1] + BAG_PITCH * key[0] - at[1] + random.uniform(-13, 13)
        if not self.drag_out(x, y):
            return False
        for _i in range(20):
            now, at = self.rd.safe_total(), self.rd.safe_scroll()
            if now is not None and worth is not None:          # najpewniej: o ile spadla wartosc sejfu, ktora pokazuje gra
                if worth - now == what[1] * TAG_PRICE[what[0]]:
                    return True
            elif at is not None and self.rd.safe_view(at[1]).get(key) == "free":
                return True
            self.sleep(0.05)
        return False

    def swap(self):
        """Sejf jest pelny, a w plecaku zostaly woreczki: dopoki sie oplaca, wyrzuc z sejfu najtanszy stos i wloz w jego miejsce
        drozszy z plecaka. Wylatuje tylko tansza roslina i tylko wtedy, gdy caly stos jest wart mniej niz ten, ktory wchodzi.
        Zwraca (co wlozyl: [(roslina, ile, cena)], co wyrzucil: [(roslina, ile)], ile czego jest teraz w sejfie albo None)."""
        worth = lambda v: v[1] * TAG_PRICE[v[0]]
        t0 = self.now()
        self.park()
        while self.rd.bar() and self.now() - t0 < 15:          # pasek z komunikatem gry zaslania pierwszy rzad
            self.sleep(0.2)
        bag = self.rd.bag_view()
        if not bag:
            return [], [], None
        mine = sorted(((worth(v), k) for k, v in bag.items() if isinstance(v, tuple) and v[0] > 0), reverse=True)
        if not mine:
            return [], [], None
        self.status = _("Sejf: wymienia na droższe")
        seen, whole = self.scan_safe()
        put, tossed = [], []
        if not seen:
            log(_("Nie widzę dobrze zawartości sejfu - nic nie wyrzucam."))
        elif "free" in seen.values():
            log(_("W sejfie jest jeszcze wolne miejsce - nic nie wyrzucam."))
        else:
            self.full = True
            for value, k in mine:
                what = bag[k]
                weak = [(worth(v), -s[0], s) for s, v in seen.items() if isinstance(v, tuple) and v[0] < what[0] and worth(v) < value]
                if not weak:
                    continue
                _w, _r, spot = min(weak)
                old = seen[spot]
                self.full = False                              # dopoki wymiana nie dojdzie do konca
                if not self.toss(spot, old):
                    log(_("Nie udało się wyrzucić zioła z sejfu - zostawiam resztę tak, jak jest."))
                    whole = False
                    break
                tossed.append(old)
                at = self.scrolled()
                if at is None or self.rd.safe_view(at[1]).get(spot) != "free":      # gra przesunela reszte: obejrzyj sejf od nowa
                    seen, whole = self.scan_safe()
                    spot = next((k2 for k2, v in seen.items() if v == "free"), None)
                    if spot is None:
                        whole = False
                        break
                seen[spot] = "free"
                if not self.quick_move(k, what):
                    log(_("Woreczek nie chce wejść do sejfu - kończę wymianę."))
                    whole = False
                    break
                seen[spot], self.full = what, True
                put.append((what[0], what[1], value))
                self.deposited += 1
            if tossed:
                gain = sum(p[2] for p in put) - sum(worth(v) for v in tossed)
                log(_("Wymiana w sejfie: wyrzucone %d, włożone droższe %d, sejf wart więcej o $%s.") % (len(tossed), len(put), "{:,}".format(gain).replace(",", ".")))
        inside = None
        if whole and seen:
            inside = [sum(v[1] for v in seen.values() if isinstance(v, tuple) and v[0] == i) for i in range(3)]
        return put, [list(v) for v in tossed], inside

    def quick_move(self, k, what):
        """Ctrl + klik na slocie plecaka. Zwraca, czy stos zniknal z plecaka."""
        for _try in range(2):
            now = self.rd.bag_view()
            if now is not None and now.get(k) != what:
                return now.get(k) == "free"
            self.inp.key_down(KEY_QUICK)
            try:
                self.pause(0.08, 0.18)
                self.cursor_to(*self.s.to_screen(BAG_SLOT0[0] + BAG_PITCH * k[1] + random.uniform(-13, 13), BAG_SLOT0[1] + BAG_PITCH * k[0] + random.uniform(-13, 13)))
                self.pause(0.06, 0.14)
                self.click()
                self.pause(0.14, 0.3)
            finally:
                self.inp.key_up(KEY_QUICK)
            self.park()
            t0 = self.now()
            while self.now() - t0 < 1.2:
                now = self.rd.bag_view()
                if now is not None and now.get(k) == "free":
                    return True
                self.sleep(0.05)
        return False

    def _deposit(self, must_fit):
        """Otworz sejf i przeloz woreczki. Zwraca, ile zostalo w plecaku.
        must_fit=False: to nie ostatni sejf na trasie - reszta pojdzie do nastepnego."""
        self.status = _("Sejf: odkłada")
        back = self.yaw
        self.open_safe()
        self.cur = self.s.to_screen(960, 540)         # po otwarciu kursor jest na srodku okna gry
        self.pause(0.25, 0.5)
        moved = had = 0
        tags = {}                                     # slot -> (roslina, ile sztuk) z ekranu gry
        before = self.look_total()
        self.save_bag()
        for attempt in range(1 if self.kept else 2):  # self.kept: sejf byl juz pelny, starczy sprobowac raz
            slots = sorted(self.rd.bag_slots(), reverse=True)        # od prawej, od dolu - jak na nagraniu
            had = max(had, len(slots))
            if not slots:
                break
            self.look_bag(slots, tags)
            self.inp.key_down(KEY_QUICK)
            try:
                self.pause(0.08, 0.2)
                for r, c in slots:
                    x = BAG_SLOT0[0] + BAG_PITCH * c + random.uniform(-13, 13)
                    y = BAG_SLOT0[1] + BAG_PITCH * r + random.uniform(-13, 13)
                    self.cursor_to(*self.s.to_screen(x, y))
                    self.pause(0.05, 0.14)
                    if not tags.get((r, c), (None, None))[1]:      # przedtem cos zaslanialo liczbe: moze juz ja widac
                        self.look_bag([(r, c)], tags)
                    self.click()
                    moved += 1
                    self.deposited += 1
                    self.pause(0.14, 0.34)
            finally:
                self.inp.key_up(KEY_QUICK)
            px, py = CURSOR_PARK
            self.cursor_to(*self.s.to_screen(px + random.uniform(-40, 40), py + random.uniform(-25, 25)))
            self.pause(0.25, 0.45)
        left = self.rd.bag_slots()
        log(_("Sejf: przełożone %d, zostało w plecaku %d.") % (max(0, had - len(left)), len(left)))
        self.deposited += max(0, had - len(left)) - moved      # tylko to, co naprawde zniknelo z plecaka
        gone = [k for k in tags if k not in left]
        read = self.count_bags(tags, gone, before, self.look_total()) if gone else []
        if read:
            log(_("Ceny z gry: odczytane %d z %d, razem $%s.") % (len(read), len(gone), "{:,}".format(sum(t[2] for t in read)).replace(",", ".")))
        elif gone:
            log(_("Nie widzę liczby sztuk w plecaku - liczę woreczki w przybliżeniu."))
            self.write_shot()
        put, tossed, whole = [], [], None
        fresh, self.full, self.dropped = max(1, had - self.kept), False, 0      # tyle stosow przyniosly ostatnie zbiory
        if left and must_fit and SWAP:
            try:
                put, tossed, whole = self.swap()
                need = len(self.rd.bag_slots()) + fresh - BAG_ROWS * BAG_COLS
                if SWAP_BAG and need > 0:
                    self.make_room(need)
            except Stop:
                raise
            except Exception as e:
                log(_("BŁĄD: %r") % (e,))
            finally:
                self.inp.mouse_up()
            left = self.rd.bag_slots()
        if self.on_deposit:
            try:
                tier, inside = self.rd.safe_tier(), whole or self.rd.safe_bags()
            except Exception:
                tier, inside = 0, None
            moved_in = max(0, had - len(left) - self.dropped)
            self.on_deposit(moved_in, (list(read or ()) + put)[:max(moved_in, len(read or ()))], inside, tier, tossed)      # do podsumowania w oknie
        self.tap(KEY_CLOSE)
        if not self.wait_inventory(False, 2.0):
            self.tap(KEY_CLOSE)
            self.wait_inventory(False, 2.0)
        self.pause(0.15, 0.35)
        if self.yaw != back:
            self.turn_counts(back - self.yaw)                  # rozgladal sie za sejfem: wroc na kierunek trasy
        self.carrying = bool(left)
        self.kept = len(left)
        if left and must_fit and SWAP and len(left) + fresh <= BAG_ROWS * BAG_COLS:
            self.carrying = False                              # sejf jest pelny, a w plecaku zostalo tansze: zbieraj dalej
            log(_("Sejf jest pełny, a w plecaku zostało tylko to, czego nie opłaca się wymieniać (%d). Zbieram dalej.") % len(left))
            return len(left)
        if left and must_fit and SWAP:
            raise Stop(_("sejf jest pełny, a w plecaku nie ma już miejsca na następne zbiory"))
        if left and must_fit:
            raise Stop(_("woreczki nie chcą wejść do sejfu (pełny sejf?)"))
        if left:
            log(_("Ten sejf jest pełny - resztę zaniosę do następnego."))
        return len(left)

    # ---- petla glowna ---------------------------------------------------------------
    # ---- nagrana trasa ---------------------------------------------------------------
    @staticmethod
    def stop_names(stops, spots=None):
        """Nazwy punktow trasy do dziennika: stol 2, stol 3, sejf 1, sejf 2, ..., stol 1 (powrot).
        spots = miejsca stolow w pokoju: wtedy numery sa takie jak w oknie programu (TABLE_NO)."""
        nos = [TABLE_NO.get(str(x)[:2]) for x in spots or ()]
        if not nos or nos[0] != 1 or len(nos) != 1 + sum(1 for x in stops if x["type"] == "table") or len(set(nos)) != len(nos):
            nos = None                               # nie wiadomo, gdzie co stoi: numery po kolei
        names, t, sf = [], 1, 0
        for st in stops:
            if st["type"] == "table":
                t += 1
                names.append(_("stół %d") % (nos[t - 1] if nos else t))
            elif st["type"] == "safe":
                sf += 1
                names.append(_("sejf %d") % sf if sum(1 for x in stops if x["type"] == "safe") > 1 else _("sejf"))
            else:
                names.append(_("stół 1"))
        return names

    def route_ok(self):
        """Czy jest nagrana trasa i czy ma byc uzywana."""
        return bool(USE_ROUTE and self.route)

    def fix_heading(self, ref, slow=1.0):
        """Ustaw kamere dokladnie w kierunku zapamietanym przy nagrywaniu - porownuje pasek kompasu.
        Obraca TYLKO przy pewnym dopasowaniu. Przy niepewnym (kierunek rozni sie o ponad ok. 28 stopni albo
        kompas pasuje podobnie w dwoch miejscach) nie rusza kamery - wczesniej potrafil wtedy obrocic ja
        w przypadkowa strone, bo pomylil sasiednie liczby na kompasie."""
        if not ref or not self.c360:
            return False
        want = None
        if self.room is not None:                    # wiadomo, jak stoi pokoj: licz na kierunkach z calego kompasu
            want = self.route_deg(ref)
            if want is not None and self.room:
                want = (want + self.room) % 360.0
                ref = compass_view(want)
            elif self.room:
                return False
        for _try in range(3):
            self.sleep(0.12)
            now = self.rd.compass()
            s, c, margin = profile_match(ref, now, 100)
            if c < HEADING_MIN or margin < HEADING_MARGIN:
                deg = compass_deg(now) if want is not None else None
                if deg is None:
                    return False
                off = (want - deg + 180.0) % 360.0 - 180.0
                if abs(off) > HEADING_FAR:
                    return False
                if abs(off) < 0.5:
                    return True
                self.turn_counts(self.deg2c(off), slow)
                continue
            if abs(s) < 1.5:
                return True
            self.turn_counts(int(round(s / PX_PER_DEG * self.c360 / 360.0)), slow)
        return True

    home_ref = None
    room = None                      # o ile stopni pokoj jest obrocony wzgledem nagrania (None = nie wiadomo)
    _degs = {}

    def route_deg(self, ref):
        """Kierunek zapisany na trasie, w stopniach kompasu (albo None)."""
        k = tuple(ref)
        if k not in self._degs:
            self._degs[k] = compass_deg(ref)
        return self._degs[k]

    def learn_room(self):
        """Porownaj kompas pod stolem 1 z nagraniem. Jesli da sie go odczytac, zapamietaj, o ile pokoj jest obrocony,
        i od tej pory licz wszystkie kierunki trasy z ta poprawka. Zwraca, czy sie udalo."""
        self.sleep(0.12)
        now, ref = self.rd.compass(), self.play.get("start_compass")
        now = compass_deg(now) if sum(now) >= 150 else None
        ref = self.route_deg(ref) if ref else None
        if now is None or ref is None:
            return False
        off = (now - ref + 180.0) % 360.0 - 180.0
        if abs(off) <= 28.0:                         # ten sam pokoj, tylko krzywo wycelowane
            self.turn_counts(-self.deg2c(off), 2.2)
            off = 0.0
        self.room = off
        if off:
            log(_("Pokój jest obrócony inaczej niż na nagraniu (kompas %d°, na nagraniu %d°) - uwzględniam to.") % (round(now) % 360, round(ref) % 360))
        return True

    def home_align(self, after_lap=False):
        """Pod stolem 1: ten sam kierunek kamery co przy nagrywaniu (wg kompasu). Bez krokow w bok / w tyl."""
        self.status = _("Ustawia kamerę")
        ref = self.home_ref if after_lap and self.home_ref else self.play.get("start_compass")
        if self.room is None and not after_lap:      # najpierw caly kompas: napisy co 90 stopni bywaja mylaco podobne
            self.learn_room()
        if not self.fix_heading(ref, 1.0 if after_lap else 2.2):
            if after_lap and self.yaw:
                self.turn_counts(-self.yaw)          # kompas nieczytelny: cofnij dokladnie tyle, ile obrocono
            elif self.room is None:
                log(_("UWAGA: kamera patrzy w inną stronę niż przy nagrywaniu (albo nie widzę kompasu) - nie obracam "
                    "jej na siłę. Stań i wyceluj jak na początku nagrywania."))
                own = self.rd.compass()              # pokoj obrocony inaczej niz na nagraniu: po kazdym okrazeniu
                self.home_ref = own if sum(own) >= 150 else None      # wracaj do kierunku z tego startu
        if after_lap:                                # kamera gora/dol: cofnij sume ruchow z calej trasy
            dy = -sum(e[3] for seg in self.play["stops"] for e in seg["events"] if e[1] == "m")
            steps = max(1, min(12, abs(dy) // 40))
            for i in range(steps):
                self.inp.move_rel(0, dy * (i + 1) // steps - dy * i // steps)
                self.sleep(random.uniform(0.008, 0.016))
            self.fix_heading(ref)
        self.yaw = 0

    def play_segment(self, seg, name, watch=None, idx=None):
        """Odtworz nagrany odcinek - te same ruchy myszy i klawisze, w tych samych chwilach.
        W marszu czyta ramke (tylko wtedy, gdy do nastepnego klawisza jest zapas czasu, wiec klawisze sie nie
        spozniaja) i pilnuje punktow kontrolnych: jesli ramka pojawila sie / znikla wczesniej albo pozniej niz
        na wzorcu, reszta odcinka przesuwa sie o te roznice - trzymany klawisz trwa odrobine krocej albo dluzej
        i postac staje w tym samym miejscu wzgledem stolu / sejfu. Wzorzec = nagranie, a dla starych nagran bez
        punktow - pierwsze okrazenie po starcie.
        watch (lista, test trasy): dopisywane sa pary (czas, stan ramki)."""
        self.status = _("Idzie: ") + name
        if self.aside is not None:                   # przy sejfie patrzyl w bok: najpierw wroc na kierunek trasy
            self.turn_counts(self.aside - self.yaw)
            self.aside = None
        ev = seg["events"]
        i, n = 0, len(ev)
        turned = 0
        nk = [float("inf")] * (n + 1)                # nk[i] = czas najblizszego zdarzenia klawisza od i wlacznie
        for j in range(n - 1, -1, -1):
            nk[j] = ev[j][0] if ev[j][1] != "m" else nk[j + 1]
        refs = getattr(self, "_gate_ref", None)
        tr = None
        if GATE_SYNC and idx is not None and refs is not None:
            tr = GateTracker((self.c360 or 8000) / 120.0)
        ref = refs.get(idx) if tr else None
        seen, fixes = {}, []
        shift = 0.0                                  # o ile reszta odcinka jest przesunieta wzgledem nagrania
        last_s, slack = -1.0, 0.03
        done = False
        t0 = self.now()
        try:
            while i < n:
                tau = self.now() - t0
                t = tau - shift                      # czas na osi nagrania
                dx = dy = 0
                while i < n and ev[i][0] <= t:
                    e = ev[i]
                    i += 1
                    if e[1] == "m":
                        dx += e[2]
                        dy += e[3]
                    else:
                        if dx or dy:
                            self.inp.move_rel(dx, dy)
                            turned += dx
                            if tr:
                                tr.moved(tau, dx)
                            dx = dy = 0
                        if e[1] == "d":
                            self.inp.key_down(e[2])
                        else:
                            self.inp.key_up(e[2])
                        if tr:
                            tr.key(e[2], e[1] == "d")
                if dx or dy:
                    self.inp.move_rel(dx, dy)
                    turned += dx
                    if tr:
                        tr.moved(tau, dx)
                if (tr or watch is not None) and i < n and tau - last_s >= 0.012:
                    tau = self.now() - t0
                    if nk[i] - (tau - shift) >= slack:
                        st = self.state()
                        slack = max(0.03, 2.5 * (self.now() - t0 - tau))     # zapas = 2,5x czas odczytu ekranu
                        last_s = tau
                        if watch is not None:
                            watch.append((tau - shift, st))
                        g = tr.sample(tau, st) if tr else None
                        if g:
                            gid, gt = g[0], g[1] - shift
                            seen[gid] = round(gt, 4)
                            if ref and gid in ref:
                                d = gt - ref[gid]
                                if GATE_MIN <= abs(d) <= GATE_MAX and abs(shift + d) <= GATE_TOTAL:
                                    shift += d
                                    fixes.append(d)
                self.sleep(0.002)
            done = True
        finally:
            for k in REC_KEYS:
                if k in self.inp.held:
                    self.inp.key_up(k)
            self.yaw += turned
        if tr:
            if ref is None and done:
                refs[idx] = seen                     # stare nagranie bez punktow: wzorcem jest to przejscie
                if seen:
                    log(_("Punkty kontrolne w drodze do: %s - zapamiętane z tego przejścia (%d).") % (name, len(seen)))
            elif fixes:
                log(_("Korekta kroku w drodze do: %s: %s s (punkty kontrolne %d/%d).")
                    % (name, ", ".join("%+.2f" % d for d in fixes), sum(1 for g in seen if g in ref), len(ref)))
            self._gate_stats = (len(seen), len(ref) if ref else 0, sum(1 for g in seen if ref and g in ref), len(fixes))

    def arrive(self, seg, want, name):
        """Po odtworzeniu odcinka: popraw kierunek wg kompasu, sprawdz ramke, w razie czego dojdz do celu."""
        self.pause(0.1, 0.2)
        self.fix_heading(seg.get("compass"))
        if self.state() in want:
            return
        safe = "single" in want
        at = [0.0, 0.0]
        if safe and self.hint and self.hunt(want, [self.hint], at):
            return                                   # tam, gdzie znalazl go poprzednio
        log(_("Po odtworzeniu nie widzę ramki (%s) - poprawiam pozycję...") % name)
        base, t0 = self.yaw, self.now()
        seen = self.walk_until(want, 0.7)
        at[0] += self.now() - t0
        if not seen:
            seen = self.side_search(want)
            at[1] -= 0.0 if seen else 0.7            # tyle zostaje w lewo po calym szukaniu w bok
        if seen or self.seek(want):
            if safe and self.yaw != base and self.state() in want:
                self.aside = base                    # sejf jest z boku: odloz stad, a na kierunek trasy wroc potem
                return
            self.fix_heading(seg.get("compass"))
            if self.state() in want or self.walk_until(want, 0.5):
                return
        if safe:
            log(_("Dalej nie widzę sejfu - szukam szerzej..."))
            if self.hunt(want, self.HUNT, at):
                return
            self.screen_shot("makro_harvest_sejf.png")
        raise Stop(_("po nagranej trasie nie znalazłem: %s. Nagraj trasę jeszcze raz (F4) albo wklej dziennik") % name)

    aside = None                     # kierunek trasy, do ktorego trzeba wrocic po sejfie znalezionym z boku
    hint = None                      # gdzie ostatnio znalazl sejf: (do przodu, w prawo) w sekundach marszu i kat
    HUNT = ((0.3, 0.0, 0), (0.3, 0.8, 0), (0.3, -1.4, 0), (-0.5, 0.0, 0), (1.1, 0.0, 0))

    def slip(self, key, t, want):
        """Idz w jedna strone, az minie czas albo pojawi sie ramka. Zwraca (czy widac, ile szedl)."""
        t0 = self.now()
        seen = False
        self.inp.key_down(key)
        try:
            while self.now() - t0 < t:
                self.sleep(0.03)
                if self.state() in want:
                    seen = True
                    self.sleep(random.uniform(0.04, 0.09))
                    break
        finally:
            self.inp.key_up(key)
        return seen, self.now() - t0

    def hunt(self, want, spots, at):
        """Szukaj sejfu z kilku miejsc dookola: w kazdym rozejrzyj sie na boki. at = gdzie teraz stoi wzgledem konca odcinka."""
        base = self.yaw
        for f, r, first in spots:
            for axis, goal, plus, minus in ((0, f, KEY_FORWARD, KEY_BACK), (1, r, KEY_RIGHT, KEY_LEFT)):
                left = goal - at[axis]
                if abs(left) >= 0.05:
                    seen, t = self.slip(plus if left > 0 else minus, abs(left), want)
                    at[axis] += t if left > 0 else -t
                    self.pause(0.05, 0.1)
                    if seen and self.state() in want:
                        return self.found_aside(base, at)
            for d in sorted((0, 18, -18, 36, -36, 54, -54), key=lambda d: abs(d - first)):
                self.turn_counts(base + self.deg2c(d) - self.yaw)
                self.pause(0.1, 0.16)
                if self.state() in want:
                    return self.found_aside(base, at)
            self.turn_counts(base - self.yaw)
        return False

    def found_aside(self, base, at):
        self.aside = base
        self.hint = (at[0], at[1], round((self.yaw - base) * 360.0 / self.c360))
        return True

    def screen_shot(self, name):
        """Zapisz obok programu, co widac w grze, zeby dalo sie sprawdzic, na czym stanelo."""
        try:
            self.bag_shot = (1920, 1080, self.s.grab(0, 0, 1920, 1080))
        except Exception:
            return
        self.write_shot(name)
        log(_("Zrzut z tej chwili jest obok programu: %s.") % name)

    def record_route(self):
        """Nagrywanie trasy z dowolna liczba stolow i sejfow. Uzytkownik sam chodzi; przy kazdym stole/sejfie
        wciska KEY_RECORD (typ punktu makro rozpoznaje po ramce), a po powrocie pod stol 1 - KEY_FINISH."""
        self.rec_stops = []
        self.rec_phase = "walk"
        self.status = _("Nagrywanie")
        if self.state() not in self.TABLE:
            raise Stop(_("nagrywanie zaczyna się przy stole 1: wyceluj w stół, żeby było widać ramkę 'Harvest', i F4"))
        self.prepare()
        err = self.inp.raw_start()
        if err:
            raise Stop(_("nie mogę odbierać ruchów myszy do nagrania: %s") % err)
        self.recording = True
        try:
            self.pause(0.3, 0.4)
            route = {"version": 2, "start_compass": self.rd.compass(), "stops": []}
            beep(1200, 90)
            log(_("NAGRYWANIE: teraz Ty (zapamiętaj, gdzie teraz stoisz - stąd makro będzie startować). Przy każdym kolejnym stole i przy sejfie wciśnij %s (stołów może być "
                "dowolnie dużo; do sąsiedniego wystarczy się obrócić). Na koniec wróć do stołu 1 i wciśnij %s.")
                % (KEY_RECORD, KEY_FINISH))
            log(_("UWAGA: przy nagrywaniu NIE zbieraj (%s), NIE otwieraj sejfu ani ekwipunku i nie przekładaj "
                  "woreczków - zbieranie i sejf makro robi samo. Ruch kursora w ekwipunku zapisałby się jako "
                  "obrót kamery i trasa by się rozjechała.") % KEY_INTERACT)
            while True:
                self.status = _("Nagrywa: punkt %d") % (len(route["stops"]) + 1)
                seg, kind = self._record_segment()
                self.pause(0.15, 0.2)
                seg["compass"] = self.rd.compass()
                seg["type"] = kind
                route["stops"].append(seg)
                if kind == "home":
                    break
                self.rec_stops.append(kind)
                beep(1200, 90)
                nt = 1 + self.rec_stops.count("table")
                log(_("Zapisany punkt %d: %s (dojście %.1f s, punktów kontrolnych %d). Razem stołów: %d, sejfów: %d. "
                    "Następny: %s, koniec przy stole 1: %s.")
                    % (len(route["stops"]), _("STÓŁ nr %d") % nt if kind == "table" else _("SEJF"), seg["dur"],
                       len(seg.get("gates") or ()), nt, self.rec_stops.count("safe"), KEY_RECORD, KEY_FINISH))
        finally:
            self.recording = False
            self.rec_phase = ""
        if self.c360:
            route["c360"] = round(self.c360, 1)          # zeby trasa dzialala tez przy innej czulosci myszy
        route["name"] = free_name(route)
        route["created"] = int(time.time())
        route_map(route)
        self.route_file = save_route(route)
        self.route = route
        if self.on_recorded:
            self.on_recorded(route)
        beep(1500, 90)
        beep(1800, 140)
        nt = 1 + sum(1 for x in route["stops"] if x["type"] == "table")
        ns = sum(1 for x in route["stops"] if x["type"] == "safe")
        log(_("TRASA NAGRANA OK: stołów %d, sejfów %d. Stoisz przy stole 1 - wciśnij %s, żeby zobaczyć odtwarzanie.")
            % (nt, ns, KEY_TEST))
        if not ns:
            log(_("Uwaga: w tej trasie nie ma sejfu - makro będzie tylko zbierać."))
        if nt == 1:
            log(_("UWAGA: w tej trasie jest tylko stół 1 - żadnego innego stołu nie zapisałeś klawiszem %s, więc makro "
                "będzie zbierać tylko stół 1. Jeśli ma zbierać kolejne: nagraj trasę jeszcze raz i przy KAŻDYM stole "
                "wciśnij %s, gdy widać ramkę 'Harvest'.") % (KEY_RECORD, KEY_RECORD))

    def _record_segment(self):
        """Zapisuj ruch, az uzytkownik oznaczy punkt. Zwraca (odcinek, typ): 'table', 'safe' albo 'home'."""
        self.inp.raw_take()
        ev = []
        tr = GateTracker((self.c360 or 8000) / 120.0) if GATE_SYNC else None
        gates = {}
        last_s = -1.0
        down = set()
        mark_was = fin_was = True            # klawisze musza byc najpierw puszczone
        t0 = self.now()
        kind = None
        while kind is None:
            self.sleep(0.003)
            t = round(self.now() - t0, 4)
            dx, dy = self.inp.raw_take()
            if dx or dy:
                ev.append([t, "m", dx, dy])
                if tr:
                    tr.moved(t, dx)
            now_down = self.inp.keys_down(REC_KEYS)
            for k in REC_KEYS:
                if (k in now_down) != (k in down):
                    ev.append([t, "d" if k in now_down else "u", k])
                    if tr:
                        tr.key(k, k in now_down)
            down = now_down
            if tr and t - last_s >= (0.012 if tr.held else 0.1):     # punkty kontrolne: czytaj ramke w marszu
                last_s = t
                g = tr.sample(t, self.state())
                if g:
                    gates[g[0]] = round(g[1], 4)
            mark = self.inp.hotkey_down(KEY_RECORD)
            fin = self.inp.hotkey_down(KEY_FINISH)
            turned = sum(abs(e[2]) for e in ev if e[1] == "m")
            walked = any(e[1] == "d" for e in ev) or turned >= (self.c360 or 8000) * 8.0 / 360.0   # krok albo obrot >= 8 st.
            if mark and not mark_was:
                st = self.state()
                if not walked:
                    beep(400, 150)
                    log(_("To jeszcze ten sam punkt. Podejdź albo obróć się do następnego stołu / sejfu "
                        "i dopiero wtedy wciśnij %s.") % KEY_RECORD)
                elif st in self.TABLE:
                    kind = "table"
                elif st == "single":
                    kind = "safe"
                else:
                    beep(400, 150)
                    log(_("Nie widzę tu ramki stołu ani sejfu. Podejdź bliżej, wyceluj i wciśnij %s jeszcze raz.")
                        % KEY_RECORD)
            elif fin and not fin_was:
                if not self.rec_stops or not walked:
                    beep(400, 150)
                    log(_("%s kończy nagranie dopiero po powrocie do stołu 1. Najpierw zapisz stoły i sejf klawiszem %s.")
                        % (KEY_FINISH, KEY_RECORD))
                elif self.state() in self.TABLE:
                    kind = "home"
                else:
                    beep(400, 150)
                    log(_("Koniec nagrywa się przy stole 1: wyceluj w stół (ramka 'Harvest') i wciśnij %s.")
                        % KEY_FINISH)
            mark_was, fin_was = mark, fin
            if t > 300:
                raise Stop(_("nagrywanie odcinka trwało ponad 5 minut - przerwane"))
        for k in REC_KEYS:
            if k in down:
                ev.append([t, "u", k])
        seg = {"dur": t, "events": ev}
        if tr:
            seg["gates"] = gates
        return seg, kind

    # ---- petla glowna ---------------------------------------------------------------
    def run(self, test=False):
        """test=True: TEST_LAPS okrazen calej trasy od razu (zbiera tylko to, co akurat gotowe) i stop.
        Test pisze tez w dzienniku, co widzi przy kazdym stole i po drodze, a na koniec podsumowanie."""
        self.yaw = 0
        self.legs = []
        self.room = self.aside = self.hint = None
        self.prepare()
        st = self.state()
        if st not in self.TABLE:
            raise Stop(_("stań przy stole 1 z celownikiem na stole (ma być widać ramkę 'Harvest'); teraz widzę: %s") % st)
        beep(1000, 80)
        self._z_last = self.now()        # pierwsze Z po pelnym odstepie od startu
        self._step_next, self.blind, self._home_last, self.kept = None, None, -99.0, 0
        self.leg_time = {}
        self.carrying = False
        rec = self.route_ok()
        if rec:
            self.play = scale_route(self.route, self.c360)
            if self.play is not self.route:
                log(_("Ta trasa była nagrana przy innej czułości myszy - przeliczam ją na Twoją."))
            stops = list(self.play["stops"])
            self.at = (0, False, 0.0, 0.0)
            names = self.stop_names(stops, self.play.get("map"))
            safes = [i for i, x in enumerate(stops) if x["type"] == "safe"]
            self._gate_ref = {i: x["gates"] for i, x in enumerate(stops) if isinstance(x.get("gates"), dict)}
            if GATE_SYNC and len(self._gate_ref) < len(stops):
                log(_("Ta trasa jest nagrana bez punktów kontrolnych - za wzorzec biorę pierwsze okrążenie. Po nagraniu "
                    "od nowa (%s) wzorcem będzie samo nagranie.") % KEY_RECORD)
            log(_("Chodzę po NAGRANEJ trasie (stołów %d, sejfów %d). Ustawiam kamerę jak na nagraniu...")
                % (1 + sum(1 for x in stops if x["type"] == "table"), len(safes)))
            self.home_ref = None
            self.home_align()
        self.legs = []
        lap = 0
        plan = self.plan_lines(rec, stops if rec else None, names if rec else None, test)
        for ln in plan:
            log(ln)
        self._test = {"seen": {}, "got": {}, "passed": {}}
        if test:
            log(_("TEST TRASY: %d okrążenia bez czekania (zbieram tylko to, co już gotowe).") % TEST_LAPS)
        else:
            log(_("Start. Czekam, aż stół 1 będzie gotowy..."))
        while True:
            if rec:
                self.at = (0, False, 0.0, 0.0)
            self.periodic_key_tick()
            if not test:
                self.status = _("Czeka na stół 1")
                self.at_home = True
                try:
                    self.wait_ready()
                finally:
                    self.at_home = False
            if test:
                self.test_table(_("stół 1"))
            else:
                self.harvest(_("stół 1"))
            if rec:
                for i, stp in enumerate(stops):
                    name, kind = names[i], stp["type"]
                    self.periodic_key_tick()
                    watch = [] if test else None
                    self.at = (i + 1, True, self.now(), float(stp.get("dur") or 1.0))
                    self.play_segment(stp, name, watch, i)
                    if test:
                        self.test_passed(stp, watch, name)
                        gs = getattr(self, "_gate_stats", None)
                        if GATE_SYNC and gs:
                            log(_("Test: w drodze do: %s punkty kontrolne: widziane %d, we wzorcu %d, zgodne %d, "
                                "poprawek kroku %d.") % ((name,) + gs))
                    self.at = (i + 1, False, 0.0, 0.0)
                    self.arrive(stp, ("single",) if kind == "safe" else self.TABLE, name)
                    if kind == "table":
                        self.visit_table(name, test)
                    elif kind == "safe":
                        if test:
                            log(_("Test: %s - OK") % name)
                        if self.carrying or test:
                            self.deposit(must_fit=(i == safes[-1]))
                        else:
                            log(_("%s: nie mam nic do odłożenia - idę dalej.") % name.capitalize())
                    else:
                        self.home_align(after_lap=True)
                        self.legs = []
            else:
                self.goto(TURN_TABLE2, self.TABLE, _("stół 2"))
                self.visit_table(_("stół 2"), test)
                self.periodic_key_tick()
                self.goto(TURN_TABLE2 + TURN_SAFE, ("single",), _("sejf"))
                if test:
                    log(_("Test: sejf - OK"))
                self.deposit()
                self.periodic_key_tick()
                self.go_home()
            if test:
                lap += 1
                log(_("Test: okrążenie %d/%d OK - wróciłem do stołu 1.") % (lap, TEST_LAPS))
                if lap >= TEST_LAPS:
                    log(_("TEST TRASY OK: cała trasa przeszła %d razy.") % lap)
                    self.test_summary(plan, rec)
                    return
                self.pause(0.6, 1.0)
                continue
            self.cycles += 1
            log(_("Cykl %d zrobiony. Czekam na stół 1...") % self.cycles)

    # ---- test trasy: co makro zbiera, a co mija ---------------------------------------
    def plan_lines(self, rec, stops=None, names=None, test=False):
        """Opis trasy do dziennika: kolejnosc punktow oraz ktore stoly beda zbierane, a ktore mijane."""
        path, take = [_("stół 1")], [_("stół 1")]
        if rec:
            for name, stp in zip(names, stops):
                path.append(name)
                if stp["type"] == "table":
                    take.append(name)
        else:
            path.append(_("stół 2"))
            take.append(_("stół 2"))
            path += [_("sejf"), _("stół 1")]
        lines = [_("PLAN (%s): %s.") % (_("nagrana trasa") if rec else _("trasa wyliczana z obrotów"), " → ".join(path)),
                 _("PLAN: stoły do zbierania (%d): %s.") % (len(take), ", ".join(take))]
        if rec and test and len(take) == 1:
            lines.append(_("UWAGA: w nagranej trasie jest tylko stół 1 - innych stołów w niej nie ma, więc ich nie "
                         "zbieram. Żeby je zbierać: nagraj "
                         "trasę od nowa (%s) i przy KAŻDYM stole wciśnij %s.") % (KEY_RECORD, KEY_RECORD))
        return lines

    def test_table(self, name, arrived=False):
        """Test trasy: zapisz, co widac przy stole i co makro z tym zrobi; zbierz, jesli gotowy."""
        st = self.state()
        if st == "grow_ready":
            what = _("widzę stół, Harvest gotowy - zbieram teraz")
        elif st == "grow_wait":
            if WAIT_TABLES or name == _("stół 1"):
                later = _("poczekam tu, aż urośnie, i zbiorę")
            else:
                later = _("poczekam do %d s i zbiorę, jeśli zdąży urosnąć") % TABLE2_WAIT
            what = _("widzę stół, jeszcze rośnie - teraz go nie zbieram; w normalnej pracy (%s) %s") % (KEY_START, later)
        else:
            what = _("UWAGA: nie widzę tu ramki stołu (%s) - tego stołu nie zbiorę") % STATE_TEXT.get(st, STATE_TEXT[None])[0]
        log(_("Test: %s - %s%s") % (name, _("doszedłem OK; ") if arrived else "", what))
        got = self.harvest(name)
        self._test["seen"].setdefault(name, []).append(st)
        if got:
            self._test["got"][name] = self._test["got"].get(name, 0) + 1
        return got

    def test_passed(self, seg, watch, name):
        """Test trasy: czy w marszu do punktu celownik trafil na stol, przy ktorym trasa nie ma postoju."""
        ev = seg["events"]
        first = next((e[0] for e in ev if e[1] == "d"), 0.0)      # pierwszy krok; wczesniej to jeszcze stol startowy
        runs, left = [], False                                    # [poczatek, koniec, ile odczytow]
        for t, st in watch:
            if st not in self.TABLE:
                left = True
            elif left and t >= first + 0.25:
                if runs and t - runs[-1][1] < 0.7:
                    runs[-1][1] = t
                    runs[-1][2] += 1
                else:
                    runs.append([t, t, 1])
        if seg.get("type") != "safe" and runs and watch:          # cel odcinka to stol: ostatnia ramka to on sam
            end = ev[-1][0] if ev else seg.get("dur", 0.0)
            if watch[-1][0] - runs[-1][1] < 0.6 or end - runs[-1][1] < 1.2:
                runs.pop()
        times = [r[0] for r in runs if r[2] >= 2 and r[1] - r[0] >= 0.15]
        p = self._test["passed"]
        p[name] = max(p.get(name, 0), len(times))
        if times:
            log(_("Test: UWAGA - w drodze do: %s celownik trafił na stół %d× (ok. %s s od ruszenia). Trasa nie ma tam "
                "postoju, więc go mijam.") % (name, len(times), ", ".join("%.1f" % t for t in times)))
        return times

    def test_summary(self, plan, rec):
        """Koniec testu: przy ktorych stolach makro bylo, co zebralo, co bedzie zbierac i co mija."""
        t = self._test
        parts = []
        for name, sts in t["seen"].items():
            vis = sum(1 for s in sts if s in self.TABLE)
            parts.append(_("%s - ramka widoczna %d/%d, zebrany %d×") % (name, vis, len(sts), t["got"].get(name, 0)))
        log(_("PODSUMOWANIE TESTU: %s.") % "; ".join(parts))
        for ln in plan[1:]:
            log(ln)
        if not rec:
            return
        passed = ["do: %s %d×" % (n, c) for n, c in t["passed"].items() if c]
        if passed:
            log(_("UWAGA: po drodze celownik trafiał na stół, przy którym trasa nie ma postoju (%s). Jeśli te stoły też "
                "mają być zbierane, nagraj trasę od nowa (%s) i przy KAŻDYM wciśnij %s.")
                % (", ".join(passed), KEY_RECORD, KEY_RECORD))
        else:
            log(_("Po drodze celownik nie trafił na żaden stół bez postoju (widzę tylko to, w co celuje kamera)."))

    def visit_table(self, name, test):
        """Przy kolejnym stole: zbierz, jesli gotowy (w tescie od razu, normalnie poczekaj chwile)."""
        if test:
            self.pause(0.4, 0.7)
            self.test_table(name, arrived=True)
            return
        self.status = _("Czeka na ") + name
        if self.state() != "grow_ready":
            log(_("%s jeszcze nie gotowy - %s") % (name.capitalize(), _("czekam tu, aż będzie.") if WAIT_TABLES else
                                                _("czekam chwilę.")))
        if self.wait_ready(None if WAIT_TABLES else TABLE2_WAIT):
            self.harvest(name)
        else:
            log(_("%s dalej nie gotowy - pomijam.") % name.capitalize())


# =====================================================================================
#  DIAGNOZA
# =====================================================================================
def save_bmp(path, buf, w, h):
    hdr = b"BM" + (54 + len(buf)).to_bytes(4, "little") + b"\0\0\0\0" + (54).to_bytes(4, "little")
    info = ((40).to_bytes(4, "little") + w.to_bytes(4, "little") + (-h).to_bytes(4, "little", signed=True)
            + (1).to_bytes(2, "little") + (32).to_bytes(2, "little") + bytes(24))
    with open(path, "wb") as f:
        f.write(hdr + info + buf)


def diagnose(screen, reader, macro):
    log(_("--- DIAGNOZA --- okno gry %dx%d, czulosc: %s") % (
        screen.W, screen.H, (_("%.0f krokow/360") % macro.c360) if macro.c360 else _("nie zmierzona")))
    log(_("ramka: %s | ekwipunek otwarty: %s | kompas widoczny: %s") % (
        reader.prompt(), reader.inventory_open(), sum(reader.compass()) >= 150))
    if reader.inventory_open():
        log(_("sloty z woreczkami (rzad, kolumna): %s") % reader.bag_slots())
    for name, (x, y, w, h) in (("debug_ramka.bmp", PROMPT_REGION), ("debug_kompas.bmp", COMPASS_REGION)):
        try:
            save_bmp(os.path.join(HERE, name), screen.grab(x, y, w, h), w, h)
        except Exception as e:
            log(_("nie zapisalem %s: %s") % (name, e))
    log(_("zapisane obok pliku: debug_ramka.bmp, debug_kompas.bmp (to, co makro widzi w tych miejscach)"))


# =====================================================================================
#  OKNO PROGRAMU
# =====================================================================================
def state_texts():
    """Co widac w ramce gry -> tekst w wybranym jezyku."""
    return {"grow_ready": (_("Harvest gotowy"),), "grow_wait": (_("stół rośnie"),), "single": (_("sejf (jedna opcja)"),),
            "dim": (_("ramka przygaszona"),), "none": (_("brak ramki"),), None: ("—",)}


STATE_TEXT = state_texts()
