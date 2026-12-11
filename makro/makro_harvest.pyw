# -*- coding: utf-8 -*-
"""
🌱  HARVEST MACRO  —  samo zbiera ze stołów i odkłada do sejfu

──────────────────────────────────────────────────────────────
 JAK URUCHOMIĆ
──────────────────────────────────────────────────────────────
  1. Kliknij dwa razy START.bat (za pierwszym razem sam doinstaluje Pythona, jeśli go nie masz).
  2. Wejdź do gry i stań przy pierwszym stole, tak żeby widać było ramkę „Harvest”.
  3. Wciśnij F8. Gotowe — makro działa.

  Gra działa jako administrator? Kliknij START.bat prawym → „Uruchom jako administrator”.

──────────────────────────────────────────────────────────────
 CO ROBI
──────────────────────────────────────────────────────────────
  • Czeka, aż roślina na stole urośnie.
  • Zbiera ją, idzie do kolejnego stołu, potem do sejfu i przekłada tam zebrane rzeczy.
  • Wraca pod pierwszy stół i zaczyna od nowa.
  • Co 3 minuty klika Z (zawsze w spokojnej chwili, nigdy w trakcie zbierania).

  Makro nie grzebie w grze. Tylko patrzy na ekran i naciska klawisze / rusza myszką,
  tak jak zrobiłbyś to Ty.

──────────────────────────────────────────────────────────────
 KLAWISZE
──────────────────────────────────────────────────────────────
  F8  start / stop
  F4  nagraj własną trasę (i zapisz kolejny stół / sejf)
  F3  zakończ nagrywanie trasy
  F5  test trasy (przejdzie ją kilka razy i powie, czy wszystko widzi)
  F7  kalibracja myszy
  F6  diagnoza (gdy coś nie działa)
  F9  wyjście

──────────────────────────────────────────────────────────────
 WŁASNA TRASA  (gdy stoły stoją u Ciebie inaczej)
──────────────────────────────────────────────────────────────
  1. Stań pod pierwszym stołem i wciśnij F4.
  2. Podchodź po kolei do każdego stołu i sejfu — przy każdym wciśnij F4.
  3. Wróć pod pierwszy stół i wciśnij F3.
  Makro zapamięta, jak chodziłeś, i będzie powtarzać to samo. Sprawdź trasę klawiszem F5.

──────────────────────────────────────────────────────────────
 GDY COŚ NIE DZIAŁA
──────────────────────────────────────────────────────────────
  • Gra musi być widoczna (okno albo pełny ekran bez ramki) i mieć proporcje 16:9,
    np. 1920×1080 albo 1600×900.
  • Nakładki (Discord, licznik FPS) nie mogą zasłaniać środka ekranu ani kompasu u góry.
  • Wciśnij F6 — makro napisze w okienku, co widzi.
  • Wszystko zapisuje się w makro_harvest_log.txt obok tego pliku.
"""
import collections
import ctypes
import json
import math
import os
import queue
import random
import re
import sys
import threading
import time

# =====================================================================================
#  USTAWIENIA  (wspolrzedne dla okna 1920x1080; inne rozmiary 16:9 skaluja sie same)
#  Rzeczy oznaczone [GUI] zmienia sie w okienku i zapisuja sie do pliku obok.
# =====================================================================================
KEY_START, KEY_CALIB, KEY_DIAG, KEY_QUIT = "F8", "F7", "F6", "F9"
KEY_TEST = "F5"             # test trasy: kilka okrazen od razu, bez czekania na gotowy zbior
KEY_RECORD = "F4"           # nagrywanie trasy: start, a potem "zapisz ten stol / sejf" przy kazdym punkcie
KEY_FINISH = "F3"           # nagrywanie trasy: "wrocilem pod stol 1 - koniec"

KEY_INTERACT = "E"          # klawisz interakcji
KEY_FORWARD = "W"           # chodzenie do przodu
KEY_LEFT, KEY_RIGHT = "A", "D"   # krok w bok - tylko do szukania ramki, gdy po dojsciu do celu jej nie widac
REC_KEYS = ("W", "A", "S", "D", "SHIFT", "SPACE", "CTRL", "C")   # klawisze ruchu zapisywane przy nagrywaniu trasy
USE_ROUTE = True            # [GUI] jesli jest nagrana trasa - chodz po niej zamiast po wyliczonych obrotach
KEEP_AWAKE = True           # [GUI] gdy makro dziala, popros Windows, zeby nie usypial komputera ani nie gasil ekranu
AWAKE_EVERY = (45.0, 75.0)  # co ile sekund (losowo z zakresu) przypominac Windowsowi podczas czekania, ze ktos jest
KEY_PERIODIC = "Z"          # klawisz klikany co jakis czas, gdy makro dziala
Z_EVERY_MIN = 3.0           # [GUI] co ile minut klikac KEY_PERIODIC (0 = wylaczone)
KEY_CLOSE = "ESC"           # zamkniecie ekwipunku
KEY_QUICK = "CTRL"          # szybkie przenoszenie (Ctrl + klik)

HARVEST_MODE = "hold"       # [GUI] "hold" = trzymaj E az pasek dojdzie do konca, "tap" = jedno klikniecie E
HARVEST_MAX = 12.0          # maks. sekund na jeden zbior

USE_TABLE2 = True           # [GUI] False = tryb jednego stolu: zbiera tylko stol 1 (inne stoly z nagrania mija)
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
HEADING_MIN, HEADING_MARGIN = 0.82, 0.08   # kompas: minimalna zgodnosc i przewaga nad dopasowaniem "o jedna liczbe obok"

BAG_ROWS = 3                # ile gornych rzedow plecaka sprawdzac (woreczki = sloty z kolorowym tlem)
UI_MOUSE = "abs"            # "abs" = kursor w ekwipunku ustawiany pozycja ekranu; "rel" = ruchem wzglednym

COUNTS_PER_360 = None       # czulosc: ile "krokow" myszy na pelny obrot. None = zmierz automatycznie z kompasu.
PX_PER_DEG = 3.5            # kompas u gory: 52.5 px na 15 stopni przy 1080p

SPEED = 1.0                 # [GUI] mnoznik pauz (1.3 = wolniej i spokojniej)
HERE = os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.path.join(HERE, "makro_harvest_ustawienia.json")
LOG_FILE = os.path.join(HERE, "makro_harvest_log.txt")
ROUTE_FILE = os.path.join(HERE, "makro_harvest_trasa.json")

APP_VERSION = "1.2.2"                       # wersja tego pliku; aktualizacje porownuja ja z wydaniami na GitHubie
GITHUB_REPO = "Yasaiek/HarvestMacro-RobRun"


# =====================================================================================
#  JEZYK / LANGUAGE  -  polski albo angielski, zmienia sie flagami w okienku
#  Teksty w kodzie sa po polsku; slownik EN na dole tego bloku ma ich angielskie wersje.
# =====================================================================================
def _pick_lang():
    try:
        with open(SAVE_FILE, encoding="utf-8") as f:
            v = json.load(f).get("lang")
        if v in ("pl", "en"):
            return v
    except Exception:
        pass
    try:            # pierwsze uruchomienie: jezyk Windowsa (polski -> pl, kazdy inny -> en)
        if os.name == "nt" and ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x15:
            return "pl"
    except Exception:
        pass
    return "en"


LANG = _pick_lang()


# ---- wlasne klawisze (okno "Klawisze" w programie) ------------------------------------
# (klucz w ustawieniach, zmienna, domyslny klawisz)
HOTKEY_ACTIONS = (("start", "KEY_START", "F8"), ("test", "KEY_TEST", "F5"), ("record", "KEY_RECORD", "F4"),
                  ("finish", "KEY_FINISH", "F3"), ("calib", "KEY_CALIB", "F7"), ("diag", "KEY_DIAG", "F6"),
                  ("quit", "KEY_QUIT", "F9"))
GAME_KEY_ACTIONS = (("interact", "KEY_INTERACT", "E"), ("periodic", "KEY_PERIODIC", "Z"))
HOTKEY_NAMES = tuple("F%d" % i for i in range(1, 13)) + ("INSERT", "HOME", "END", "PGUP", "PGDN", "PAUSE",
                                                          "SCROLL") + tuple("NUM%d" % i for i in range(10))
GAME_KEY_NAMES = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")


def _load_keys():
    """Wczytuje przypisane klawisze z ustawien. Zle albo powtorzone -> zostaja domyslne."""
    try:
        with open(SAVE_FILE, encoding="utf-8") as f:
            saved = json.load(f).get("keys") or {}
    except Exception:
        return
    for actions, allowed in ((HOTKEY_ACTIONS, HOTKEY_NAMES), (GAME_KEY_ACTIONS, GAME_KEY_NAMES)):
        chosen = {k: str(saved.get(k, d)).upper() for k, _var, d in actions}
        if all(v in allowed for v in chosen.values()) and len(set(chosen.values())) == len(chosen):
            for k, var, _d in actions:
                globals()[var] = chosen[k]


_load_keys()
_KEYMAP = {d: globals()[var] for _k, var, d in HOTKEY_ACTIONS}      # "F8" w tekstach -> klawisz, ktory to robi
_KEY_RE = re.compile(r"\bF(?:1[0-2]|[1-9])\b")


def _(text):
    """Tekst w wybranym jezyku, z klawiszami takimi, jakie sa przypisane (F8 -> np. F10)."""
    t = EN.get(text, text) if LANG == "en" else text
    if any(k != v for k, v in _KEYMAP.items()):
        t = _KEY_RE.sub(lambda m: _KEYMAP.get(m.group(0), m.group(0)), t)
    return t


EN = {
    "odbiornik myszy nie wystartowal": "mouse listener did not start",
    "CreateWindowExW: blad %d": "CreateWindowExW: error %d",
    "RegisterRawInputDevices: blad %d": "RegisterRawInputDevices: error %d",
    "Nie udalo sie zrobic zrzutu ekranu (GetDIBits).": "Could not take a screenshot (GetDIBits).",
    "zatrzymane klawiszem": "stopped with the hotkey",
    "okno gry straciło fokus (alt-tab)": "the game window lost focus (alt-tab)",
    "Kalibracja: mierze czulosc myszy na kompasie (kilka malych ruchow kamera)...": "Calibration: measuring mouse sensitivity on the compass (a few small camera moves)...",
    "nie widze kompasu u gory okna gry (zasloniety? zla rozdzielczosc okna?)": "can't see the compass at the top of the game window (covered? wrong window size?)",
    "kalibracja sie nie udala (kompas nie reaguje na ruch myszy) - ustaw COUNTS_PER_360 recznie": "calibration failed (the compass doesn't react to mouse movement) - set COUNTS_PER_360 by hand",
    "kalibracja niepewna (za malo dobrych pomiarow) - sprobuj F7 jeszcze raz, stojac w miejscu": "calibration uncertain (too few good measurements) - try F7 again while standing still",
    "Kalibracja OK: %.0f kroków myszy na pełny obrót (zapisane).": "Calibration OK: %.0f mouse steps per full turn (saved).",
    "Wraca: stół 1": "Returning: table 1",
    "Powrót: ostatnia prosta do stołu 1 %s (%.2f s + do ramki)": "Return: last stretch to table 1 %s (%.2f s + until the prompt)",
    "bez ramki": "without the prompt",
    "Powrót: po śladach %.2f s": "Return: retracing steps %.2f s",
    "nie znalazłem stołu 1 przy powrocie - wklej dziennik, poprawię trasę": "couldn't find table 1 on the way back - share the log so the route can be fixed",
    "Nie widzę ramki na wprost - szukam krokiem w bok...": "Can't see the prompt straight ahead - looking with a side step...",
    "Idzie: ": "Walking: ",
    "Nie widzę ramki (%s) - rozglądam się...": "Can't see the prompt (%s) - looking around...",
    "nie znalazłem: %s. Popraw kąty obrotu w ustawieniach albo stań jak na nagraniu i wystartuj ponownie": "couldn't find: %s. Fix the turn angles in the settings, or stand like in the recording and start again",
    "Zbieram: %s": "Harvesting: %s",
    "Zbiera: ": "Harvesting: ",
    "Harvest nie przechodzi (napis dalej jasny). Sprobuj HARVEST_MODE = 'tap' albo 'hold'": "Harvest doesn't go through (the text is still bright). Try HARVEST_MODE = 'tap' or 'hold'",
    "Klikam %s (co %g min).": "Pressing %s (every %g min).",
    "Nie widzę ramki stołu (stan: %s) - czekam; jeśli celownik zjechał, ustaw go na stole.": "Can't see the table prompt (state: %s) - waiting; if the crosshair slipped, aim it at the table.",
    "Sejf: odkłada": "Safe: storing",
    "sejf się nie otworzył": "the safe didn't open",
    "Sejf: przełożone %d, zostało w plecaku %d.": "Safe: moved %d, left in the bag %d.",
    "woreczki nie chcą wejść do sejfu (pełny sejf?)": "the bags won't go into the safe (safe full?)",
    "Ten sejf jest pełny - resztę zaniosę do następnego.": "This safe is full - taking the rest to the next one.",
    "stół %d": "table %d",
    "sejf %d": "safe %d",
    "stół 1": "table 1",
    "stół 2": "table 2",
    "sejf": "safe",
    "stół": "table",
    "SEJF": "SAFE",
    "Ustawia kamerę": "Setting the camera",
    "UWAGA: kamera patrzy w inną stronę niż przy nagrywaniu (albo nie widzę kompasu) - nie obracam jej na siłę. Stań i wyceluj jak na początku nagrywania.": "WARNING: the camera faces a different way than when recording (or I can't see the compass) - I won't force-turn it. Stand and aim like at the start of the recording.",
    "Punkty kontrolne w drodze do: %s - zapamiętane z tego przejścia (%d).": "Checkpoints on the way to: %s - remembered from this walk (%d).",
    "Korekta kroku w drodze do: %s: %s s (punkty kontrolne %d/%d).": "Step correction on the way to: %s: %s s (checkpoints %d/%d).",
    "Po odtworzeniu nie widzę ramki (%s) - poprawiam pozycję...": "After playback I can't see the prompt (%s) - fixing the position...",
    "po nagranej trasie nie znalazłem: %s. Nagraj trasę jeszcze raz (F4) albo wklej dziennik": "after the recorded route I couldn't find: %s. Record the route again (F4) or share the log",
    "nagrywanie zaczyna się pod stołem 1: wyceluj w stół, żeby było widać ramkę 'Harvest', i F4": "recording starts at table 1: aim at the table so the 'Harvest' prompt shows, then F4",
    "nie mogę odbierać ruchów myszy do nagrania: %s": "can't receive mouse movement for recording: %s",
    "NAGRYWANIE: teraz Ty (zapamiętaj, gdzie teraz stoisz - stąd makro będzie startować). Przy każdym kolejnym stole i przy sejfie wciśnij %s (stołów może być dowolnie dużo; do sąsiedniego wystarczy się obrócić). Na koniec wróć pod stół 1 i wciśnij %s.": "RECORDING: your turn (remember where you stand now - the macro will start from here). At every next table and at the safe press %s (any number of tables; for a neighbouring one just turning is enough). At the end go back to table 1 and press %s.",
    "Nagrywa: punkt %d": "Recording: point %d",
    "Zapisany punkt %d: %s (dojście %.1f s, punktów kontrolnych %d). Razem stołów: %d, sejfów: %d. Następny: %s, koniec pod stołem 1: %s.": "Saved point %d: %s (walk %.1f s, checkpoints %d). Total tables: %d, safes: %d. Next: %s, finish at table 1: %s.",
    "STÓŁ nr %d": "TABLE no. %d",
    "TRASA NAGRANA OK: stołów %d, sejfów %d. Stoisz pod stołem 1 - wciśnij %s, żeby zobaczyć odtwarzanie.": "ROUTE RECORDED OK: tables %d, safes %d. You're at table 1 - press %s to watch it played back.",
    "Uwaga: w tej trasie nie ma sejfu - makro będzie tylko zbierać.": "Note: this route has no safe - the macro will only harvest.",
    "UWAGA: w tej trasie jest tylko stół 1 - żadnego innego stołu nie zapisałeś klawiszem %s, więc makro będzie zbierać tylko stół 1. Jeśli ma zbierać kolejne: nagraj trasę jeszcze raz i przy KAŻDYM stole wciśnij %s, gdy widać ramkę 'Harvest'.": "WARNING: this route has only table 1 - you didn't save any other table with %s, so the macro will harvest only table 1. If it should harvest more: record the route again and press %s at EVERY table while the 'Harvest' prompt shows.",
    "To jeszcze ten sam punkt. Podejdź albo obróć się do następnego stołu / sejfu i dopiero wtedy wciśnij %s.": "This is still the same point. Walk or turn to the next table / safe and only then press %s.",
    "Nie widzę tu ramki stołu ani sejfu. Podejdź bliżej, wyceluj i wciśnij %s jeszcze raz.": "I can't see a table or safe prompt here. Move closer, aim and press %s again.",
    "%s kończy nagranie dopiero po powrocie pod stół 1. Najpierw zapisz stoły i sejf klawiszem %s.": "%s finishes the recording only once you're back at table 1. First save the tables and the safe with %s.",
    "Koniec nagrywa się pod stołem 1: wyceluj w stół (ramka 'Harvest') i wciśnij %s.": "The recording ends at table 1: aim at the table ('Harvest' prompt) and press %s.",
    "nagrywanie odcinka trwało ponad 5 minut - przerwane": "recording a leg took over 5 minutes - stopped",
    "stań przy stole 1 z celownikiem na stole (ma być widać ramkę 'Harvest'); teraz widzę: %s": "stand at table 1 with the crosshair on the table (the 'Harvest' prompt must show); now I see: %s",
    "Ta trasa jest nagrana bez punktów kontrolnych - za wzorzec biorę pierwsze okrążenie. Po nagraniu od nowa (%s) wzorcem będzie samo nagranie.": "This route was recorded without checkpoints - the first lap becomes the reference. After recording again (%s) the recording itself will be the reference.",
    "Chodzę po NAGRANEJ trasie (stołów %d, sejfów %d). Ustawiam kamerę jak na nagraniu...": "Walking the RECORDED route (tables %d, safes %d). Setting the camera like in the recording...",
    "TEST TRASY: %d okrążenia bez czekania (zbieram tylko to, co już gotowe).": "ROUTE TEST: %d laps without waiting (harvesting only what's already ready).",
    "Start. Czekam, aż stół 1 będzie gotowy...": "Start. Waiting until table 1 is ready...",
    "Czeka na stół 1": "Waiting for table 1",
    "Test: w drodze do: %s punkty kontrolne: widziane %d, we wzorcu %d, zgodne %d, poprawek kroku %d.": "Test: on the way to: %s checkpoints: seen %d, in the reference %d, matching %d, step corrections %d.",
    "Test: %s - mijam, NIE zbieram (włączone 'Tylko jeden stół')": "Test: %s - passing, NOT harvesting ('Only one table' is on)",
    "Test: %s - OK": "Test: %s - OK",
    "%s: nie mam nic do odłożenia - idę dalej.": "%s: nothing to store - moving on.",
    "Test: sejf - OK": "Test: safe - OK",
    "Test: okrążenie %d/%d OK - wróciłem pod stół 1.": "Test: lap %d/%d OK - back at table 1.",
    "TEST TRASY OK: cała trasa przeszła %d razy.": "ROUTE TEST OK: the whole route went through %d times.",
    "Cykl %d zrobiony. Czekam na stół 1...": "Cycle %d done. Waiting for table 1...",
    "PLAN (%s): %s.": "PLAN (%s): %s.",
    "nagrana trasa": "recorded route",
    "trasa wyliczana z obrotów": "route calculated from turns",
    "PLAN: stoły do zbierania (%d): %s.": "PLAN: tables to harvest (%d): %s.",
    "UWAGA: mijam bez zbierania, bo włączone jest 'Tylko jeden stół': %s.": "WARNING: passing without harvesting because 'Only one table' is on: %s.",
    "UWAGA: w nagranej trasie jest tylko stół 1 - innych stołów w niej nie ma, więc ich nie zbieram (przełącznik 'Tylko jeden stół' nic tu nie zmienia). Żeby je zbierać: nagraj trasę od nowa (%s) i przy KAŻDYM stole wciśnij %s.": "WARNING: the recorded route has only table 1 - no other tables in it, so I don't harvest them (the 'Only one table' switch changes nothing here). To harvest them: record the route again (%s) and press %s at EVERY table.",
    "widzę stół, Harvest gotowy - zbieram teraz": "I see the table, Harvest ready - harvesting now",
    "poczekam tu, aż urośnie, i zbiorę": "I'll wait here until it grows, then harvest",
    "poczekam do %d s i zbiorę, jeśli zdąży urosnąć": "I'll wait up to %d s and harvest if it grows in time",
    "widzę stół, jeszcze rośnie - teraz go nie zbieram; w normalnej pracy (%s) %s": "I see the table, still growing - not harvesting it now; in normal work (%s) %s",
    "UWAGA: nie widzę tu ramki stołu (%s) - tego stołu nie zbiorę": "WARNING: I can't see a table prompt here (%s) - I won't harvest this table",
    "Test: %s - %s%s": "Test: %s - %s%s",
    "doszedłem OK; ": "arrived OK; ",
    "Test: UWAGA - w drodze do: %s celownik trafił na stół %d× (ok. %s s od ruszenia). Trasa nie ma tam postoju, więc go mijam.": "Test: WARNING - on the way to: %s the crosshair hit a table %d× (about %s s after setting off). The route has no stop there, so I pass it.",
    "%s - ramka widoczna %d/%d, zebrany %d×": "%s - prompt seen %d/%d, harvested %d×",
    "PODSUMOWANIE TESTU: %s.": "TEST SUMMARY: %s.",
    "UWAGA: po drodze celownik trafiał na stół, przy którym trasa nie ma postoju (%s). Jeśli te stoły też mają być zbierane, nagraj trasę od nowa (%s) i przy KAŻDYM wciśnij %s.": "WARNING: on the way the crosshair hit a table where the route has no stop (%s). If these tables should be harvested too, record the route again (%s) and press %s at EVERY one.",
    "Po drodze celownik nie trafił na żaden stół bez postoju (widzę tylko to, w co celuje kamera).": "On the way the crosshair didn't hit any table without a stop (I only see what the camera aims at).",
    "Czeka na ": "Waiting for ",
    "%s jeszcze nie gotowy - %s": "%s not ready yet - %s",
    "czekam tu, aż będzie.": "waiting here until it is.",
    "czekam chwilę.": "waiting a moment.",
    "%s dalej nie gotowy - pomijam.": "%s still not ready - skipping.",
    "Zatrzymane": "Stopped",
    "Kalibracja": "Calibration",
    "Nagrywanie": "Recording",
    "--- DIAGNOZA --- okno gry %dx%d, czulosc: %s": "--- DIAGNOSIS --- game window %dx%d, sensitivity: %s",
    "%.0f krokow/360": "%.0f steps/360",
    "nie zmierzona": "not measured",
    "ramka: %s | ekwipunek otwarty: %s | kompas widoczny: %s": "prompt: %s | inventory open: %s | compass visible: %s",
    "sloty z woreczkami (rzad, kolumna): %s": "slots with bags (row, column): %s",
    "nie zapisalem %s: %s": "couldn't save %s: %s",
    "zapisane obok pliku: debug_ramka.bmp, debug_kompas.bmp (to, co makro widzi w tych miejscach)": "saved next to the file: debug_ramka.bmp, debug_kompas.bmp (what the macro sees in those places)",
    "Harvest gotowy": "Harvest ready",
    "stół rośnie": "table growing",
    "sejf (jedna opcja)": "safe (one option)",
    "ramka przygaszona": "prompt dimmed",
    "brak ramki": "no prompt",
    "Gotowe. Wejdź do gry, stań przy stole 1 i wciśnij F8 (albo F5 = test trasy).": "Ready. Go into the game, stand at table 1 and press F8 (or F5 = route test).",
    "czyta ekran  ·  zwykła klawiatura i mysz": "reads the screen  ·  plain keyboard and mouse",
    "CO ZROBIĆ PO KOLEI": "WHAT TO DO, STEP BY STEP",
    "Kliknij w okno gry (makro zapamięta, które to okno)": "Click the game window (the macro remembers which window it is)",
    "W grze stań przy stole 1 i wyceluj w stół, aż pokaże się ramka „Harvest”": "In the game, stand at table 1 and aim at it until the “Harvest” prompt shows",
    "F8 = start (drugi raz stop)  ·  F5 = próbne okrążenia  ·  F4 = nagraj własną trasę (ile chcesz stołów i sejfów)": "F8 = start (again = stop)  ·  F5 = test laps  ·  F4 = record your own route (any number of tables and safes)",
    "Start   F8": "Start   F8",
    "Stop   F8": "Stop   F8",
    "Test trasy   F5": "Test route   F5",
    "Nagraj trasę  F4": "Record route  F4",
    "Kalibracja  F7": "Calibrate  F7",
    "Diagnoza  F6": "Diagnose  F6",
    "CO WIDZĘ W GRZE": "WHAT I SEE IN THE GAME",
    "Ramka opcji": "Option prompt",
    "Ekwipunek": "Inventory",
    "Kompas": "Compass",
    "Okno gry": "Game window",
    "Czułość myszy": "Mouse sensitivity",
    "Trasa": "Route",
    "cykle": "cycles",
    "zbiory": "harvests",
    "do sejfu": "to safe",
    "czas pracy": "run time",
    "USTAWIENIA": "SETTINGS",
    "DZIENNIK": "LOG",
    "Tylko jeden stół": "Only one table",
    "zbiera sam stół 1; wyłącza się samo, gdy nagrasz więcej stołów": "only table 1; turns off when you record more tables",
    "Trzymaj %s przy zbiorze": "Hold %s to harvest",
    "wyłącz, jeśli wystarcza jedno kliknięcie %s": "turn off if a single %s press is enough",
    "Chodź po nagranej trasie": "Walk the recorded route",
    "F4 nagrywa (dowolna liczba stołów i sejfów)": "F4 records (any number of tables and safes)",
    "Czekaj przy każdym stole": "Wait at every table",
    "stoi przy stole, aż będzie gotowy, dopiero potem idzie dalej": "stays at a table until it's ready, then moves on",
    "Nie usypiaj komputera": "Keep the PC awake",
    "co minutę daje Windowsowi znak życia; postać stoi w miejscu": "pings Windows every minute; the character stands still",
    "Tryb mini": "Mini mode",
    "małe okienko zawsze na wierzchu": "small window, always on top",
    "Aktualizuj automatycznie": "Update automatically",
    "przy starcie pobiera nową wersję z GitHuba": "gets the new version from GitHub at start",
    "Klikaj %s co": "Press %s every",
    "w spokojnej chwili; 0 = wyłączone": "at a calm moment; 0 = off",
    "Obrót do stołu 2": "Turn to table 2",
    "stopnie, minus = w lewo": "degrees, minus = left",
    "Obrót do sejfu": "Turn to the safe",
    "liczony od stołu 2": "counted from table 2",
    "Tempo pauz": "Pause pace",
    "więcej = wolniej i spokojniej": "more = slower and calmer",
    "Okrążenia w teście": "Laps in the test",
    "ile razy F5 przechodzi całą trasę": "how many times F5 walks the whole route",
    "F8 start/stop  ·  F5 test  ·  F4 nagraj trasę / zapisz punkt  ·  F3 koniec nagrania  ·  F7 kalibracja  ·  F6 diagnoza  ·  F9 wyjście": "F8 start/stop  ·  F5 test  ·  F4 record route / save point  ·  F3 finish recording  ·  F7 calibrate  ·  F6 diagnose  ·  F9 quit",
    "Pełne okno": "Full window",
    "Pilnuję, żeby Windows nie uśpił komputera: prośba do systemu%s + co ok. minutę znak aktywności podczas czekania.": "Keeping Windows from sleeping: a request to the system%s + a sign of activity about every minute while waiting.",
    " (odrzucona)": " (refused)",
    "STOP: %s": "STOP: %s",
    "BŁĄD: %r": "ERROR: %r",
    "Tryb demo - bez gry nic nie uruchamiam.": "Demo mode - nothing to run without the game.",
    "Nie wiem, które okno to gra. Kliknij w grę i wciśnij tam F8.": "I don't know which window is the game. Click the game and press F8 there.",
    "Tryb demo - brak gry do diagnozy.": "Demo mode - no game to diagnose.",
    "diagnoza: %r": "diagnosis: %r",
    "ramkę opcji": "the option prompt",
    "kompas": "the compass",
    "ekwipunek": "the inventory",
    "To okienko zasłania %s w grze - przesuń je (np. w lewy dolny róg).": "This window covers %s in the game - move it (e.g. to the bottom-left corner).",
    "stół 1 (start)": "table 1 (start)",
    "Widzę SEJF. Puść klawisze i wciśnij %s, żeby go zapisać": "I see a SAFE. Release the keys and press %s to save it",
    "Widzę STÓŁ. Kolejny stół (nr %d)? Wciśnij %s. Wróciłeś pod stół 1? Wciśnij %s": "I see a TABLE. Next table (no. %d)? Press %s. Back at table 1? Press %s",
    "Widzę STÓŁ nr %d. Puść klawisze i wciśnij %s, żeby go zapisać": "I see TABLE no. %d. Release the keys and press %s to save it",
    "Podejdź albo obróć się do następnego stołu lub sejfu i wyceluj w niego, aż pokaże się ramka. Wtedy %s": "Walk or turn to the next table or safe and aim at it until the prompt shows. Then %s",
    "   (stołów: %d, sejfów: %d)": "   (tables: %d, safes: %d)",
    "Zapisane: ": "Saved: ",
    "Koniec trasy: wróć pod stół 1 (ramka „Harvest”) i wciśnij %s": "End of route: go back to table 1 (“Harvest” prompt) and press %s",
    "NAGRYWANIE TRWA: chodzisz Ty, makro tylko zapisuje ruch. Każdy stół zapisany %s będzie potem zbierany. %s przerywa bez zapisu.": "RECORDING IN PROGRESS: you walk, the macro only records the movement. Every table saved with %s will be harvested later. %s stops without saving.",
    "Okno gry ma %d × %d (nie 16:9). Makro dopasuje obraz, ale jeśli nie widzi ramki albo kompasu, ustaw w grze proporcje 16:9 (np. 1280×720, 1920×1080, 2560×1440).": "The game window is %d × %d (not 16:9). The macro adapts, but if it can't see the prompt or the compass, set the game to 16:9 (e.g. 1280×720, 1920×1080, 2560×1440).",
    "Nie widzę kompasu u góry gry. Gra musi być widoczna na ekranie (okno albo bez ramki), nic nie może jej zasłaniać.": "I can't see the compass at the top of the game. The game must be visible on screen (windowed or borderless), with nothing covering it.",
    "Teraz celujesz w sejf - makro startuje spod stołu 1.": "You're aiming at the safe now - the macro starts from table 1.",
    "otwarty": "open",
    "zamknięty": "closed",
    "widoczny": "visible",
    "nie widzę": "not visible",
    "  (nie 16:9)": "  (not 16:9)",
    "kliknij w grę": "click the game",
    "%.0f / obrót": "%.0f / turn",
    "zmierzę przy starcie": "measured at start",
    "nagrywam...": "recording...",
    "brak nagrania (wyliczana)": "not recorded (calculated)",
    "nagrana: stołów %d, sejfów %d%s": "recorded: tables %d, safes %d%s",
    " (wył.)": " (off)",
    "Kalibracja OK: 9085 kroków myszy na pełny obrót (zapisane).": "Calibration OK: 9085 mouse steps per full turn (saved).",
    "Zbieram: stół 1": "Harvesting: table 1",
    "Zbieram: stół 2": "Harvesting: table 2",
    "Sejf: przełożone 5, zostało w plecaku 0.": "Safe: moved 5, left in the bag 0.",
    "Cykl 12 zrobiony. Czekam na stół 1...": "Cycle 12 done. Waiting for table 1...",
    "Zbiera: stół 1": "Harvesting: table 1",
    "Nagrywa: punkt 4": "Recording: point 4",
    "Nagrana trasa ma więcej stołów - wyłączyłem 'Tylko jeden stół', będą zbierane wszystkie.": "The recorded route has more tables - I turned off 'Only one table', all of them will be harvested.",
    "Masz za stary Python (%d.%d). Potrzebny jest 3.8 albo nowszy.\n\nOdpal START.bat - sam zainstaluje nowy.": "Your Python is too old (%d.%d). You need 3.8 or newer.\n\nRun START.bat - it installs a new one.",
    "Brakuje części Pythona do wyświetlania okienek (tkinter).\n\nZainstaluj Pythona jeszcze raz z python.org i zostaw zaznaczone „tcl/tk and IDLE”,\nalbo odinstaluj obecnego i odpal START.bat - zainstaluje pełną wersję.": "Part of Python needed for windows (tkinter) is missing.\n\nInstall Python again from python.org and keep “tcl/tk and IDLE” ticked,\nor uninstall the current one and run START.bat - it installs the full version.",
    "Harvest Macro - czegoś brakuje": "Harvest Macro - something is missing",
    "Harvest Macro - błąd przy starcie": "Harvest Macro - startup error",
    "suma kontrolna się nie zgadza": "the checksum doesn't match",
    "wersja w pliku się nie zgadza": "the version in the file doesn't match",
    "Jest nowa wersja %s. Włącz „Aktualizuj automatycznie” albo pobierz ją z GitHuba.": "Version %s is out. Turn on “Update automatically” or download it from GitHub.",
    "Jest nowa wersja %s - pobieram...": "Version %s is out - downloading...",
    "UWAGA: aktualizacja się nie udała (%s). Działam dalej na starej wersji.": "WARNING: the update failed (%s). Carrying on with the old version.",
    "Zainstalowane. Uruchamiam nową wersję, gdy makro nie pracuje...": "Installed. Starting the new version as soon as the macro isn't running...",
    "BŁĄD: nie mogę uruchomić programu ponownie (%r). Zamknij go i otwórz jeszcze raz.": "ERROR: can't restart the program (%r). Close it and open it again.",
    "Zatrzymaj makro (F8), zanim zmienisz język.": "Stop the macro (F8) before changing the language.",
    "Zatrzymaj makro (F8), zanim zmienisz klawisze.": "Stop the macro (F8) before changing the keys.",
    "Klawisze": "Keys",
    "Start / stop": "Start / stop",
    "Test trasy": "Route test",
    "Nagraj trasę / zapisz punkt": "Record route / save point",
    "Koniec nagrywania": "Finish recording",
    "Kalibracja myszy": "Mouse calibration",
    "Diagnoza": "Diagnosis",
    "Wyjście z programu": "Quit the program",
    "Zbieranie / interakcja w grze": "Harvest / interact in the game",
    "Klikany co kilka minut": "Pressed every few minutes",
    "zaczyna pracę; drugi raz zatrzymuje wszystko (też test i nagrywanie)": "starts working; again stops everything (test and recording too)",
    "przechodzi trasę kilka razy bez czekania i pisze, co widzi": "walks the route a few times without waiting and says what it sees",
    "zaczyna nagrywanie; potem zapisuje każdy stół i sejf": "starts recording; then saves every table and safe",
    "kończy nagrywanie po powrocie pod pierwszy stół": "finishes recording once you're back at the first table",
    "mierzy czułość myszy na kompasie - stój w miejscu": "measures mouse sensitivity on the compass - stand still",
    "pisze w dzienniku i zapisuje obrazki: co makro widzi": "logs and saves pictures of what the macro sees",
    "zamyka program": "closes the program",
    "trzymany / klikany przy stole i sejfie": "held / pressed at the tables and the safe",
    "naciskany co kilka minut w spokojnej chwili": "pressed every few minutes at a calm moment",
    "Kliknij klawisz po prawej i naciśnij nowy. Esc = anuluj.": "Click a key on the right and press the new one. Esc = cancel.",
    "KLAWISZE MAKRA": "MACRO KEYS",
    "KLAWISZE W GRZE": "GAME KEYS",
    "naciśnij…": "press…",
    "Klawisz w grze musi być literą albo cyfrą.": "A game key must be a letter or a digit.",
    "Klawisz makra: F1–F12, Insert, Home, End, PgUp, PgDn, Pause, Scroll Lock albo Num 0–9 (nie litery - te są potrzebne w grze).": "Macro key: F1–F12, Insert, Home, End, PgUp, PgDn, Pause, Scroll Lock or Num 0–9 (no letters - the game needs those).",
    "Zamienione: „%s” ma teraz %s.": "Swapped: “%s” now has %s.",
    "Domyślne": "Defaults",
    "Zapisz": "Save",
    "Anuluj": "Cancel",
    "start %s · test %s · nagrywanie %s · w grze %s, %s": "start %s · test %s · record %s · in game %s, %s",
    "Zmień…": "Change…",
    "Nagrywanie (%s): tylko chodzisz i się obracasz. Nie zbierasz (%s) i nie otwierasz sejfu ani ekwipunku - to makro robi samo.": "Recording (%s): you only walk and turn. You don't harvest (%s) or open the safe or the inventory - the macro does that itself.",
    "Tylko chodź i obracaj się. Nie zbieraj (%s) i nie otwieraj sejfu ani ekwipunku - to makro zrobi samo.": "Just walk and turn. Don't harvest (%s) and don't open the safe or the inventory - the macro does that itself.",
    "UWAGA: przy nagrywaniu NIE zbieraj (%s), NIE otwieraj sejfu ani ekwipunku i nie przekładaj woreczków - zbieranie i sejf makro robi samo. Ruch kursora w ekwipunku zapisałby się jako obrót kamery i trasa by się rozjechała.": "WARNING: while recording, DON'T harvest (%s), DON'T open the safe or the inventory and don't move the bags - the macro does the harvesting and the safe itself. Moving the cursor in the inventory would be saved as camera turning and the route would drift.",
    "GOTOWE TRASY": "READY-MADE ROUTES",
    "Bez nagrywania": "No recording needed",
    "WKRÓTCE": "SOON",
    "Wybierzesz gotową trasę dla swojego ustawienia stołów i od razu wciśniesz %s. Trasy będą pobierane z GitHuba, tak jak aktualizacje.": "Pick a ready-made route for your table layout and just press %s. Routes will be downloaded from GitHub, like updates.",
    "Wkrótce…": "Coming soon…",
    "Gotowe trasy będą w jednej z następnych wersji - program sam się zaktualizuje.": "Ready-made routes are coming in one of the next versions - the program will update itself.",
}


# =====================================================================================
#  AKTUALIZACJE  -  nowa wersja z wydan (releases) na GitHubie
# =====================================================================================
def _ver(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3])


def _http_get(url, timeout=20):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "HarvestMacro/" + APP_VERSION,
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def check_update():
    """Najnowsze wydanie: (wersja, adres .pyw, adres SHA256SUMS.txt) albo None, gdy nie ma nowszego."""
    rel = json.loads(_http_get("https://api.github.com/repos/%s/releases/latest" % GITHUB_REPO, 10).decode("utf-8"))
    tag = str(rel.get("tag_name", ""))
    if not _ver(tag) or _ver(tag) <= _ver(APP_VERSION):
        return None
    assets = {a.get("name"): a.get("browser_download_url") for a in rel.get("assets", [])}
    if not assets.get("makro_harvest.pyw") or not assets.get("SHA256SUMS.txt"):
        return None
    return tag.lstrip("vV"), assets["makro_harvest.pyw"], assets["SHA256SUMS.txt"]


def install_update(info, target=None):
    """Pobiera nowa wersje, sprawdza sume SHA-256, wersje i skladnie, i dopiero wtedy podmienia ten plik.
    Poprzednia wersja zostaje obok jako makro_harvest.pyw.bak."""
    import hashlib
    import shutil
    ver, url, sums_url = info
    data = _http_get(url, 60)
    sums = _http_get(sums_url).decode("utf-8", "replace")
    want = next((ln.split()[0].lower() for ln in sums.splitlines()
                 if ln.strip().endswith("makro_harvest.pyw") and ln.split()), None)
    if not want or hashlib.sha256(data).hexdigest() != want:
        raise ValueError(_("suma kontrolna się nie zgadza"))
    src = data.decode("utf-8")
    compile(src, "makro_harvest.pyw", "exec")                       # nie podmieniaj na plik, ktory sie nie wczyta
    m = re.search(r'^APP_VERSION = "([^"]+)"', src, re.M)
    if not m or _ver(m.group(1)) != _ver(ver):
        raise ValueError(_("wersja w pliku się nie zgadza"))
    me = target or os.path.abspath(__file__)
    tmp = me + ".new"
    with open(tmp, "wb") as f:
        f.write(data)
    try:
        shutil.copyfile(me, me + ".bak")
    except Exception:
        pass
    os.replace(tmp, me)

# ---- geometria interfejsu gry (1920x1080) -------------------------------------------------------------------------
PROMPT_REGION = (980, 596, 290, 190)        # tu szukana jest limonkowa ramka opcji (x, y, szer, wys)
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


class Reader:
    """Laczy zrzut ekranu z funkcjami czytajacymi. screen.grab(x, y, w, h) -> bajty BGRA (wspolrzedne 1080p)."""

    def __init__(self, screen):
        self.s = screen

    def prompt(self):
        x, y, w, h = PROMPT_REGION
        return read_prompt(self.s.grab(x, y, w, h), w, h)

    def compass(self):
        x, y, w, h = COMPASS_REGION
        return compass_profile(self.s.grab(x, y, w, h), w, h)

    def _pt(self, x, y):
        r, g, b = _patch_mean(self.s.grab(x - 1, y - 1, 3, 3), 3, 0, 0, 3, 3)
        return r, g, b

    def inventory_open(self):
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
        found = []
        for r in range(BAG_ROWS):
            for c in range(BAG_COLS):
                cx = 40 + BAG_PITCH * c
                cy = 40 + BAG_PITCH * r
                m = _patch_mean(buf, w, cx - 32, cy + 22, cx - 22, cy + 31)   # lewy dolny rog slotu
                if max(m) - min(m) >= 18 and max(m) >= 55:
                    found.append((r, c))
        return found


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
            out = bytearray(w * h * 4)
            xs = [min(sw - 1, int(i * k)) * 4 for i in range(w)]
            for j in range(h):
                ro = min(sh - 1, int(j * k)) * sw * 4
                o = j * w * 4
                for i, xo in enumerate(xs):
                    out[o + i * 4:o + i * 4 + 4] = raw[ro + xo:ro + xo + 4]
            return bytes(out)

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
        self.route = None            # nagrana trasa (slownik) albo None
        self.recording = False
        self.rec_phase = ""          # "walk" = trwa nagrywanie, uzytkownik idzie
        self.rec_stops = []          # typy punktow zapisanych w trwajacym nagraniu ("table" / "safe")
        self.carrying = False        # czy w plecaku moze byc cos do odlozenia
        self.load_route()
        self.c360 = COUNTS_PER_360   # kroki myszy na 360 stopni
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
    def tap(self, name):
        self.inp.key_down(name)
        try:
            self.sleep(random.uniform(0.05, 0.12))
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
    def calibrate(self):
        self.status = _("Kalibracja")
        log(_("Kalibracja: mierze czulosc myszy na kompasie (kilka malych ruchow kamera)..."))
        p0 = self.rd.compass()
        if sum(p0) < 150:
            raise Stop(_("nie widze kompasu u gory okna gry (zasloniety? zla rozdzielczosc okna?)"))
        moved = 0
        n = 4
        ok = False
        for _try in range(16):
            p0 = self.rd.compass()
            self.inp.move_rel(n, 0)
            moved += n
            self.sleep(0.15)
            s, c = profile_shift(p0, self.rd.compass())
            if c >= 0.6 and abs(s) >= 13:
                ok = True
                break
            n = int(n * 1.6) + 1
            if n > 4000:
                break
        if not ok:
            self.inp.move_rel(-moved, 0)
            raise Stop(_("kalibracja sie nie udala (kompas nie reaguje na ruch myszy) - ustaw COUNTS_PER_360 recznie"))
        samples = []
        for direction in (-1, -1, -1, 1, 1, 1, 1, -1, -1, 1):
            p0 = self.rd.compass()
            self.inp.move_rel(direction * n, 0)
            moved += direction * n
            self.sleep(random.uniform(0.14, 0.2))
            s, c = profile_shift(p0, self.rd.compass())
            if c >= 0.6 and abs(s) >= 4 and (s < 0) == (direction > 0):
                samples.append(abs(s))
        self.inp.move_rel(-moved, 0)          # wracamy dokladnie tam, gdzie kamera byla
        self.sleep(0.15)
        if len(samples) < 4:
            raise Stop(_("kalibracja niepewna (za malo dobrych pomiarow) - sprobuj F7 jeszcze raz, stojac w miejscu"))
        med = sorted(samples)[len(samples) // 2]
        good = [v for v in samples if abs(v - med) <= 0.25 * med]      # odrzuc odstajace pomiary
        px_per_count = sum(good) / (n * len(good))
        self.c360 = 360.0 * PX_PER_DEG / px_per_count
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

    def side_search(self, want):
        """Stol nie jest na wprost: szukaj go krokiem w bok, coraz szerzej w obie strony."""
        log(_("Nie widzę ramki na wprost - szukam krokiem w bok..."))
        for key, t in ((KEY_RIGHT, 0.35), (KEY_LEFT, 0.7), (KEY_RIGHT, 1.05), (KEY_LEFT, 1.4)):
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

    def wait_ready(self, max_t=None):
        t0 = self.now()
        lost_since = None
        warned = False
        tries = 0
        while True:
            st = self.state()
            if st == "grow_ready":
                self.pause(0.15, 0.5)            # czlowiek nie reaguje w tej samej klatce
                if self.state() == "grow_ready":
                    return True
            elif st not in self.TABLE:
                lost_since = lost_since or self.now()
                if self.now() - lost_since > 2.5 and tries < 3:
                    tries += 1
                    lost_since = None
                    self.reacquire(self.TABLE)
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

    def deposit(self, must_fit=True):
        """Otworz sejf i przeloz woreczki. Zwraca, ile zostalo w plecaku.
        must_fit=False: to nie ostatni sejf na trasie - reszta pojdzie do nastepnego."""
        self.status = _("Sejf: odkłada")
        for attempt in range(2):
            self.tap(KEY_INTERACT)
            if self.wait_inventory(True, 2.5):
                break
        else:
            raise Stop(_("sejf się nie otworzył"))
        self.cur = self.s.to_screen(960, 540)         # po otwarciu kursor jest na srodku okna gry
        self.pause(0.25, 0.5)
        moved = 0
        for attempt in range(2):
            slots = sorted(self.rd.bag_slots(), reverse=True)        # od prawej, od dolu - jak na nagraniu
            if not slots:
                break
            self.inp.key_down(KEY_QUICK)
            try:
                self.pause(0.08, 0.2)
                for r, c in slots:
                    x = BAG_SLOT0[0] + BAG_PITCH * c + random.uniform(-13, 13)
                    y = BAG_SLOT0[1] + BAG_PITCH * r + random.uniform(-13, 13)
                    self.cursor_to(*self.s.to_screen(x, y))
                    self.pause(0.05, 0.14)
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
        log(_("Sejf: przełożone %d, zostało w plecaku %d.") % (moved, len(left)))
        self.tap(KEY_CLOSE)
        if not self.wait_inventory(False, 2.0):
            self.tap(KEY_CLOSE)
            self.wait_inventory(False, 2.0)
        self.pause(0.15, 0.35)
        self.carrying = bool(left)
        if left and must_fit:
            raise Stop(_("woreczki nie chcą wejść do sejfu (pełny sejf?)"))
        if left:
            log(_("Ten sejf jest pełny - resztę zaniosę do następnego."))
        return len(left)

    # ---- petla glowna ---------------------------------------------------------------
    # ---- nagrana trasa ---------------------------------------------------------------
    def load_route(self):
        try:
            with open(ROUTE_FILE, "r", encoding="utf-8") as f:
                r = json.load(f)
            if r.get("version") == 1 and r.get("segments"):          # stary format: stol 2 (opcjonalnie), sejf, dom
                kinds = (["table"] if r.get("use_table2") else []) + ["safe", "home"]
                r["stops"] = [dict(seg, type=k) for seg, k in zip(r["segments"], kinds)]
                r["version"] = 2
            if r.get("version") == 2 and r.get("stops") and r["stops"][-1].get("type") == "home":
                self.route = r
        except Exception:
            self.route = None

    @staticmethod
    def stop_names(stops):
        """Nazwy punktow trasy do dziennika: stol 2, stol 3, sejf 1, sejf 2, ..., stol 1 (powrot)."""
        names, t, sf = [], 1, 0
        for st in stops:
            if st["type"] == "table":
                t += 1
                names.append(_("stół %d") % t)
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
        for _try in range(3):
            self.sleep(0.12)
            s, c, margin = profile_match(ref, self.rd.compass(), 100)
            if c < HEADING_MIN or margin < HEADING_MARGIN:
                return False
            if abs(s) < 1.5:
                return True
            self.turn_counts(int(round(s / PX_PER_DEG * self.c360 / 360.0)), slow)
        return True

    def home_align(self, after_lap=False):
        """Pod stolem 1: ten sam kierunek kamery co przy nagrywaniu (wg kompasu). Bez krokow w bok / w tyl."""
        self.status = _("Ustawia kamerę")
        ref = self.route.get("start_compass")
        if not self.fix_heading(ref, 1.0 if after_lap else 2.2):
            if after_lap and self.yaw:
                self.turn_counts(-self.yaw)          # kompas nieczytelny: cofnij dokladnie tyle, ile obrocono
            else:
                log(_("UWAGA: kamera patrzy w inną stronę niż przy nagrywaniu (albo nie widzę kompasu) - nie obracam "
                    "jej na siłę. Stań i wyceluj jak na początku nagrywania."))
        if after_lap:                                # kamera gora/dol: cofnij sume ruchow z calej trasy
            dy = -sum(e[3] for seg in self.route["stops"] for e in seg["events"] if e[1] == "m")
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
        log(_("Po odtworzeniu nie widzę ramki (%s) - poprawiam pozycję...") % name)
        if self.walk_until(want, 0.7) or self.side_search(want) or self.seek(want):
            self.fix_heading(seg.get("compass"))
            if self.state() in want or self.walk_until(want, 0.5):
                return
        raise Stop(_("po nagranej trasie nie znalazłem: %s. Nagraj trasę jeszcze raz (F4) albo wklej dziennik") % name)

    def record_route(self):
        """Nagrywanie trasy z dowolna liczba stolow i sejfow. Uzytkownik sam chodzi; przy kazdym stole/sejfie
        wciska KEY_RECORD (typ punktu makro rozpoznaje po ramce), a po powrocie pod stol 1 - KEY_FINISH."""
        self.rec_stops = []
        self.rec_phase = "walk"
        self.status = _("Nagrywanie")
        if self.state() not in self.TABLE:
            raise Stop(_("nagrywanie zaczyna się pod stołem 1: wyceluj w stół, żeby było widać ramkę 'Harvest', i F4"))
        if self.c360 is None:
            self.calibrate()
        err = self.inp.raw_start()
        if err:
            raise Stop(_("nie mogę odbierać ruchów myszy do nagrania: %s") % err)
        self.recording = True
        try:
            self.pause(0.3, 0.4)
            route = {"version": 2, "start_compass": self.rd.compass(), "stops": []}
            beep(1200, 90)
            log(_("NAGRYWANIE: teraz Ty (zapamiętaj, gdzie teraz stoisz - stąd makro będzie startować). Przy każdym kolejnym stole i przy sejfie wciśnij %s (stołów może być "
                "dowolnie dużo; do sąsiedniego wystarczy się obrócić). Na koniec wróć pod stół 1 i wciśnij %s.")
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
                    "Następny: %s, koniec pod stołem 1: %s.")
                    % (len(route["stops"]), _("STÓŁ nr %d") % nt if kind == "table" else _("SEJF"), seg["dur"],
                       len(seg.get("gates") or ()), nt, self.rec_stops.count("safe"), KEY_RECORD, KEY_FINISH))
        finally:
            self.recording = False
            self.rec_phase = ""
        with open(ROUTE_FILE, "w", encoding="utf-8") as f:
            json.dump(route, f)
        self.route = route
        if self.on_recorded:
            self.on_recorded(route)
        beep(1500, 90)
        beep(1800, 140)
        nt = 1 + sum(1 for x in route["stops"] if x["type"] == "table")
        ns = sum(1 for x in route["stops"] if x["type"] == "safe")
        log(_("TRASA NAGRANA OK: stołów %d, sejfów %d. Stoisz pod stołem 1 - wciśnij %s, żeby zobaczyć odtwarzanie.")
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
                    log(_("%s kończy nagranie dopiero po powrocie pod stół 1. Najpierw zapisz stoły i sejf klawiszem %s.")
                        % (KEY_FINISH, KEY_RECORD))
                elif self.state() in self.TABLE:
                    kind = "home"
                else:
                    beep(400, 150)
                    log(_("Koniec nagrywa się pod stołem 1: wyceluj w stół (ramka 'Harvest') i wciśnij %s.")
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
        if self.c360 is None:
            self.calibrate()
        st = self.state()
        if st not in self.TABLE:
            raise Stop(_("stań przy stole 1 z celownikiem na stole (ma być widać ramkę 'Harvest'); teraz widzę: %s") % st)
        beep(1000, 80)
        self._z_last = self.now()        # pierwsze Z po pelnym odstepie od startu
        self.leg_time = {}
        self.carrying = False
        rec = self.route_ok()
        if rec:
            stops = list(self.route["stops"])
            names = self.stop_names(stops)
            safes = [i for i, x in enumerate(stops) if x["type"] == "safe"]
            self._gate_ref = {i: x["gates"] for i, x in enumerate(stops) if isinstance(x.get("gates"), dict)}
            if GATE_SYNC and len(self._gate_ref) < len(stops):
                log(_("Ta trasa jest nagrana bez punktów kontrolnych - za wzorzec biorę pierwsze okrążenie. Po nagraniu "
                    "od nowa (%s) wzorcem będzie samo nagranie.") % KEY_RECORD)
            log(_("Chodzę po NAGRANEJ trasie (stołów %d, sejfów %d). Ustawiam kamerę jak na nagraniu...")
                % (1 + sum(1 for x in stops if x["type"] == "table"), len(safes)))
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
            self.periodic_key_tick()
            if not test:
                self.status = _("Czeka na stół 1")
                self.wait_ready()
            if test:
                self.test_table(_("stół 1"))
            else:
                self.harvest(_("stół 1"))
            if rec:
                for i, stp in enumerate(stops):
                    name, kind = names[i], stp["type"]
                    self.periodic_key_tick()
                    watch = [] if test else None
                    self.play_segment(stp, name, watch, i)
                    if test:
                        self.test_passed(stp, watch, name)
                        gs = getattr(self, "_gate_stats", None)
                        if GATE_SYNC and gs:
                            log(_("Test: w drodze do: %s punkty kontrolne: widziane %d, we wzorcu %d, zgodne %d, "
                                "poprawek kroku %d.") % ((name,) + gs))
                    if kind == "table" and not USE_TABLE2:
                        # tryb jednego stolu: ten stol tylko mijamy - nie musi tam byc zadnej ramki
                        self.pause(0.1, 0.2)
                        self.fix_heading(stp.get("compass"))
                        if test:
                            log(_("Test: %s - mijam, NIE zbieram (włączone 'Tylko jeden stół')") % name)
                        continue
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
                if USE_TABLE2:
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
                log(_("Test: okrążenie %d/%d OK - wróciłem pod stół 1.") % (lap, TEST_LAPS))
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
        path, take, skip = [_("stół 1")], [_("stół 1")], []
        if rec:
            for name, stp in zip(names, stops):
                path.append(name)
                if stp["type"] == "table":
                    (take if USE_TABLE2 else skip).append(name)
        else:
            if USE_TABLE2:
                path.append(_("stół 2"))
                take.append(_("stół 2"))
            path += [_("sejf"), _("stół 1")]
        lines = [_("PLAN (%s): %s.") % (_("nagrana trasa") if rec else _("trasa wyliczana z obrotów"), " → ".join(path)),
                 _("PLAN: stoły do zbierania (%d): %s.") % (len(take), ", ".join(take))]
        if skip:
            lines.append(_("UWAGA: mijam bez zbierania, bo włączone jest 'Tylko jeden stół': %s.") % ", ".join(skip))
        elif rec and test and len(take) == 1:
            lines.append(_("UWAGA: w nagranej trasie jest tylko stół 1 - innych stołów w niej nie ma, więc ich nie "
                         "zbieram (przełącznik 'Tylko jeden stół' nic tu nie zmienia). Żeby je zbierać: nagraj "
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
#  OKIENKO  (tkinter - jest w standardowym Pythonie)
# =====================================================================================
BG, CARD, CTRL, CTRL_HOVER, BORDER = "#0A0A0A", "#141414", "#1E1E1E", "#272727", "#262626"
TEXT, SUB, FAINT = "#F3F3F3", "#A0A0A0", "#6A6A6A"
ACCENT, ACCENT_HOVER, ACCENT_TEXT = "#60CDFF", "#7DD7FF", "#000000"
GOOD, WARN, BAD = "#6CCB5F", "#F2C744", "#FF7B7B"

STATE_TEXT = {
    "grow_ready": (_("Harvest gotowy"), GOOD),
    "grow_wait": (_("stół rośnie"), WARN),
    "single": (_("sejf (jedna opcja)"), ACCENT),
    "dim": (_("ramka przygaszona"), SUB),
    "none": (_("brak ramki"), FAINT),
    None: ("—", FAINT),
}


def rrect(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


def pill(c, x1, y1, x2, y2, fill, outline):
    r = y2 - y1
    c.create_oval(x1, y1, x1 + r, y2, fill=fill, outline=outline)
    c.create_oval(x2 - r, y1, x2, y2, fill=fill, outline=outline)
    c.create_rectangle(x1 + r // 2, y1, x2 - r // 2, y2, fill=fill, outline=fill)
    if outline != fill:
        c.create_line(x1 + r // 2, y1, x2 - r // 2, y1, fill=outline)
        c.create_line(x1 + r // 2, y2, x2 - r // 2, y2, fill=outline)


# ikonka okienka (liść, PNG w base64 - żeby całe makro było jednym plikiem)
ICON_PNG_64 = (
    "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"
    "+ppsTj31659ZOjd57LKe7OPquIwXzk7QyJlpVB7bJzuXVmngyDhgBJ5iVfUa5afM7KWf3Pro0OD0sHjG0H49tAYB7njbE0Xl8vrV"
    "++qF6dP//Y5aWbjn7445ogBFtPXWXUz9zqMy/OxBKjwxQaWpAZyZW1h84eDZn5anBs23/+a7Z3/8L28ddlyt7VGmCCO6+EXWNNDl"
    "vZWX7fyfxcNIK0Q5IkapVJSdxfXipdrK/uVps/dIMPbJM/2HL3ttX+7Vq+OYKJEOCPWLq1KcGyLHh9wLasNn5uY/2b64Qpv9wYjq"
    "dzGtKmsQYFl2J9obDTW9ou88/vSptTfWr5wuGsWildr6wSfSPzcCvTBEfq2Do87EjV8fOP62aor/RuPamdf+7vsLW69eL/X1lUSM"
    "UAxw4NT0xSZZJfwB2wIyyR/JVlOIuiowAMhxNTrvroo3USjdXpDZ6+srk48OzNx6ZnThg2ajLdUxHms1O9S5uom++TExTR93zc74"
    "s3To/fdqdw87e8qYksE1EWCFahPech1f3vPYT77n3Hqy2WyV3L6CbP3wE8hkifqOjdN8MHLzNycfe7tfFdqvrX9w5uLg5sP3f3Cz"
    "VP/2h+L2FxALj4zwaf0xMX3JgqMuTw6+bOU+rfG3F8GUJEvswoQuampdXocyJDhcKV1urMzeqm3sebwyc/NzfXNXMDtAtxaXRttt"
    "jyr7hmWn0yy5jusF/7PerM45w3N6bJVAuO5tTO57u32bjgy7V3njYF+5xJvXVpXX9ujJZ09/8mulo2+PuP2N19c/ePzt5tJRz0W5"
    "9q83ZeefPoJT0CQMAnM61+MAQziNCzjLLImVosuTlZezae58mjmvhEzKFwqE+oUVQlHL0JFJ1P1O+XJj5cDtxtb4mdLMjeePnrp6"
    "751P9N17q6OlvRXsVMzQM+bg+xdvfXzg4OH9m+IQffz24tiXp06/8+bM5pnAC5zNd+7QzFZx6Q9+9VfeHpW+3fPrV069uXvzkTaC"
    "vlKhKFuv30D1H66QW3BJBNZoR14lEl5yFJm88BCARk5MSVoezPKBstwgiymiLMaXDtPdxjNwHx7B+AvHpDRVQaftkc8BppzK5rmD"
    "Jy41f3Q3+Ofb753ZPT0wcmrf3J3qazfM9HPzHYjQ/R/cdMa/NE8/Xbk+N3ShUf21A6d+NvTcHM7fvHhiyd+edJVGsVSU9souNr5z"
    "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"
    "+V8xnD7PfQPNRwAAAABJRU5ErkJggg=="
)
ICON_PNG_32 = (
    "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"
    "RU5ErkJggg=="
)


class App:
    def __init__(self, demo=False):
        import tkinter as tk
        import tkinter.font as tkfont
        self.tk = tk
        self.demo = demo
        self.screen = DemoScreen() if demo else WinScreen()
        self.inp = DemoInput() if demo else WinInput(self.screen)
        self.macro = Macro(self.screen, self.inp)
        self.reader = self.macro.rd
        self.worker = None
        self.target = None
        self.locked = False
        self.top = None
        self.keys = {}
        self.logq = queue.Queue()
        self.t0 = None
        self._live_t = 0.0
        self.cfg = {"use_table2": USE_TABLE2, "hold": HARVEST_MODE == "hold", "turn_table2": TURN_TABLE2,
                    "test_laps": TEST_LAPS, "use_route": USE_ROUTE,
                    "keep_awake": KEEP_AWAKE, "wait_tables": WAIT_TABLES, "z_every": Z_EVERY_MIN,
                    "turn_safe": TURN_SAFE, "speed": SPEED, "mini": False, "c360": None,
                    "lang": LANG, "auto_update": True}
        self._restart_pending = False
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                self.cfg.update(json.load(f))
        except Exception:
            pass
        self.apply_cfg()
        self.macro.on_calibrated = self.on_calibrated
        self.macro.on_recorded = self.on_recorded
        self._pending_one = None
        globals()["LOG_SINK"] = self.logq.put

        root = self.root = tk.Tk()
        root.withdraw()
        root.title("Harvest Macro")
        try:
            if IS_WIN:      # własna ikonka także na pasku zadań, a nie ikonka Pythona
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("HarvestMacro")
            self._icons = [tk.PhotoImage(data=ICON_PNG_64), tk.PhotoImage(data=ICON_PNG_32)]
            root.iconphoto(True, *self._icons)
        except Exception:
            pass                                  # stary Tk bez PNG - zostaje zwykła ikonka
        root.configure(bg=BG)
        root.resizable(False, False)
        self.sc = max(1.0, root.winfo_fpixels("1i") / 96.0)
        fams = set(tkfont.families())
        self.fam = next((f for f in ("Segoe UI Variable Text", "Segoe UI", "Inter", "DejaVu Sans") if f in fams),
                        "TkDefaultFont")
        self.fam_b = next((f for f in ("Segoe UI Variable Display Semib", "Segoe UI Semibold") if f in fams), None)
        self.mono = next((f for f in ("Cascadia Mono", "Consolas", "DejaVu Sans Mono") if f in fams), "TkFixedFont")
        self.fits = []
        self.build()
        root.update_idletasks()
        for fit in self.fits:
            fit()
        root.protocol("WM_DELETE_WINDOW", self.quit)
        root.update_idletasks()
        if IS_WIN:
            top = user32.GetAncestor(root.winfo_id(), 2) or root.winfo_id()
            self.dark_titlebar(top)                  # czarny pasek z X (takze w trybie demo)
            if not demo:
                self.top = top
        self.set_mini(self.cfg.get("mini", False), save=False)
        root.deiconify()
        log(_("Gotowe. Wejdź do gry, stań przy stole 1 i wciśnij F8 (albo F5 = test trasy)."))
        if demo:
            self.demo_fill()
        else:
            threading.Thread(target=self.update_worker, daemon=True).start()
        self.root.after(30, self.poll)

    # ---- jezyk i aktualizacje ---------------------------------------------------------
    def update_worker(self):
        """W tle, przy starcie: czy na GitHubie jest nowsza wersja? Jesli tak - instaluje (albo tylko mowi)."""
        try:
            info = check_update()
        except Exception:
            return                                   # brak internetu / GitHub nie odpowiada - nic nie szkodzi
        if not info:
            return
        if not self.cfg.get("auto_update", True):
            log(_("Jest nowa wersja %s. Włącz „Aktualizuj automatycznie” albo pobierz ją z GitHuba.") % info[0])
            return
        log(_("Jest nowa wersja %s - pobieram...") % info[0])
        try:
            install_update(info)
        except Exception as e:
            log(_("UWAGA: aktualizacja się nie udała (%s). Działam dalej na starej wersji.") % (e,))
            return
        log(_("Zainstalowane. Uruchamiam nową wersję, gdy makro nie pracuje..."))
        self._restart_pending = True

    def restart(self):
        import subprocess
        try:
            subprocess.Popen([sys.executable, os.path.abspath(__file__)] + sys.argv[1:], cwd=HERE)
        except Exception as e:
            log(_("BŁĄD: nie mogę uruchomić programu ponownie (%r). Zamknij go i otwórz jeszcze raz.") % (e,))
            return
        self.quit()

    def set_lang(self, lang):
        if lang == LANG:
            return
        if self.running():
            log(_("Zatrzymaj makro (F8), zanim zmienisz język."))
            return
        self.set_cfg("lang", lang)
        self.restart()                               # cale okno buduje sie od nowa w nowym jezyku

    # keysym z Tk -> nazwa klawisza w makrze
    TK_KEYS = {"Insert": "INSERT", "Home": "HOME", "End": "END", "Prior": "PGUP", "Next": "PGDN",
               "Pause": "PAUSE", "Scroll_Lock": "SCROLL"}

    def open_keys(self):
        """Okno do przypisania wlasnych klawiszy. Zapis = restart programu (wszystkie teksty od nowa)."""
        if self.running():
            log(_("Zatrzymaj makro (F8), zanim zmienisz klawisze."))
            return
        if getattr(self, "keys_win", None):
            self.keys_win.lift()
            return
        tk, S = self.tk, self.S
        win = self.keys_win = tk.Toplevel(self.root, bg=BG, padx=S(16), pady=S(14))
        win.withdraw()
        win.title(_("Klawisze"))
        win.resizable(False, False)
        win.transient(self.root)
        cur = {k: globals()[var] for k, var, _d in HOTKEY_ACTIONS + GAME_KEY_ACTIONS}
        state = {"wait": None}
        labels = {"start": _("Start / stop"), "test": _("Test trasy"), "record": _("Nagraj trasę / zapisz punkt"),
                  "finish": _("Koniec nagrywania"), "calib": _("Kalibracja myszy"), "diag": _("Diagnoza"),
                  "quit": _("Wyjście z programu"), "interact": _("Zbieranie / interakcja w grze"),
                  "periodic": _("Klikany co kilka minut")}
        about = {"start": _("zaczyna pracę; drugi raz zatrzymuje wszystko (też test i nagrywanie)"),
                 "test": _("przechodzi trasę kilka razy bez czekania i pisze, co widzi"),
                 "record": _("zaczyna nagrywanie; potem zapisuje każdy stół i sejf"),
                 "finish": _("kończy nagrywanie po powrocie pod pierwszy stół"),
                 "calib": _("mierzy czułość myszy na kompasie - stój w miejscu"),
                 "diag": _("pisze w dzienniku i zapisuje obrazki: co makro widzi"),
                 "quit": _("zamyka program"),
                 "interact": _("trzymany / klikany przy stole i sejfie"),
                 "periodic": _("naciskany co kilka minut w spokojnej chwili")}
        game = {k for k, _v, _d in GAME_KEY_ACTIONS}
        btn = {}

        tk.Frame(win, bg=BG, width=S(500), height=1).pack()
        tk.Label(win, text=_("Kliknij klawisz po prawej i naciśnij nowy. Esc = anuluj."), bg=BG, fg=SUB,
                 font=self.F(12), anchor="w", justify="left").pack(fill="x", pady=(0, S(8)))

        def section(title, actions):
            cv, box = self.card(win, title)
            for k, _var, _d in actions:
                row = tk.Frame(box, bg=CARD)
                row.pack(fill="x", pady=S(3))
                b = self.button(row, cur[k], lambda k=k: pick(k), width=96, height=30, bg=CARD)
                b.pack(side="right", padx=(S(12), 0))
                txt = tk.Frame(row, bg=CARD)
                txt.pack(side="left", fill="x", expand=True)
                tk.Label(txt, text=labels[k], bg=CARD, fg=TEXT, font=self.F(13), anchor="w").pack(fill="x")
                tk.Label(txt, text=about[k], bg=CARD, fg=FAINT, font=self.F(11), anchor="w", justify="left",
                         wraplength=S(340)).pack(fill="x")
                btn[k] = b

        section(_("KLAWISZE MAKRA"), HOTKEY_ACTIONS)
        section(_("KLAWISZE W GRZE"), GAME_KEY_ACTIONS)
        msg = tk.Label(win, text="", bg=BG, fg=WARN, font=self.F(11), anchor="w", justify="left",
                       wraplength=S(490))
        msg.pack(fill="x")

        def refresh():
            for k, b in btn.items():
                if state["wait"] == k:
                    b.restyle(text=_("naciśnij…"), fill=ACCENT, hover=ACCENT_HOVER, fg=ACCENT_TEXT)
                else:
                    b.restyle(text=cur[k], fill=CTRL, hover=CTRL_HOVER, fg=TEXT)

        def pick(k):
            state["wait"] = k
            msg.configure(text="")
            refresh()
            win.focus_force()

        def key(e):
            k = state["wait"]
            if not k:
                return "break"
            if e.keysym == "Escape":
                state["wait"] = None
                refresh()
                return "break"
            sym = e.keysym
            if k in game:
                name = sym.upper() if len(sym) == 1 and sym.isalnum() and sym.isascii() else None
                allowed, group = GAME_KEY_NAMES, game
                bad = _("Klawisz w grze musi być literą albo cyfrą.")
            else:
                name = sym.upper() if re.fullmatch(r"F(1[0-2]|[1-9])", sym) else self.TK_KEYS.get(sym)
                if not name and re.fullmatch(r"KP_[0-9]", sym):
                    name = "NUM" + sym[-1]
                allowed, group = HOTKEY_NAMES, {a for a, _v, _d in HOTKEY_ACTIONS}
                bad = _("Klawisz makra: F1–F12, Insert, Home, End, PgUp, PgDn, Pause, Scroll Lock albo Num 0–9 "
                        "(nie litery - te są potrzebne w grze).")
            if name not in allowed:
                msg.configure(text=bad)
                return "break"
            other = next((o for o in group if o != k and cur[o] == name), None)
            if other:                                # ten klawisz juz cos robi - zamien je miejscami
                cur[other] = cur[k]
                msg.configure(text=_("Zamienione: „%s” ma teraz %s.") % (labels[other], cur[other]), fg=SUB)
            cur[k] = name
            state["wait"] = None
            refresh()
            return "break"

        def close():
            self.keys_win = None
            win.destroy()

        def defaults():
            for k, _var, d in HOTKEY_ACTIONS + GAME_KEY_ACTIONS:
                cur[k] = d
            state["wait"] = None
            msg.configure(text="")
            refresh()

        def save():
            if self.running():
                msg.configure(text=_("Zatrzymaj makro (F8), zanim zmienisz klawisze."), fg=WARN)
                return
            self.set_cfg("keys", dict(cur))
            close()
            if any(cur[k] != globals()[var] for k, var, _d in HOTKEY_ACTIONS + GAME_KEY_ACTIONS):
                self.restart()                       # teksty w calym okienku od nowa, z nowymi klawiszami

        bar = tk.Frame(win, bg=BG)
        bar.pack(fill="x", pady=(S(10), 0))
        self.button(bar, _("Domyślne"), defaults, width=100, height=34).pack(side="left")
        self.button(bar, _("Zapisz"), save, primary=True, width=100, height=34).pack(side="right")
        self.button(bar, _("Anuluj"), close, width=90, height=34).pack(side="right", padx=(0, S(8)))
        win.bind("<KeyPress>", key)
        win.protocol("WM_DELETE_WINDOW", close)
        win.update_idletasks()
        for fit in self.fits:
            fit()
        win.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - win.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + S(60)
        win.geometry("+%d+%d" % (max(0, x), max(0, y)))
        if IS_WIN:
            self.dark_titlebar(user32.GetAncestor(win.winfo_id(), 2) or win.winfo_id())
        win.deiconify()
        win.focus_force()

    def flag(self, parent, lang):
        """Mala flaga (rysowana, bo Windows nie pokazuje emoji flag w okienkach). Klik = zmiana jezyka."""
        tk, S = self.tk, self.S
        w, h = S(30), S(20)
        pad = S(3)
        on = lang == LANG
        cv = tk.Canvas(parent, width=w + 2 * pad, height=h + 2 * pad, bg=BG, highlightthickness=0, bd=0,
                       cursor="arrow" if on else "hand2")
        x0, y0, x1, y1 = pad, pad, pad + w, pad + h

        def c(hex_):                                 # nieaktywna flaga: kolory przygaszone w strone tla
            if on:
                return hex_
            a, b = int(hex_[1:], 16), int(BG[1:], 16)
            return "#%02X%02X%02X" % tuple(int(((a >> s) & 255) * 0.45 + ((b >> s) & 255) * 0.55) for s in (16, 8, 0))

        if lang == "pl":
            cv.create_rectangle(x0, y0, x1, y0 + h // 2, fill=c("#FFFFFF"), width=0)
            cv.create_rectangle(x0, y0 + h // 2, x1, y1, fill=c("#DC143C"), width=0)
        else:                                        # Union Jack
            cv.create_rectangle(x0, y0, x1, y1, fill=c("#012169"), width=0)
            for a, b in (((x0, y0), (x1, y1)), ((x0, y1), (x1, y0))):
                cv.create_line(*a, *b, fill=c("#FFFFFF"), width=max(3, S(4)))
                cv.create_line(*a, *b, fill=c("#C8102E"), width=max(1, S(1.4)))
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            cv.create_rectangle(cx - S(3.5), y0, cx + S(3.5), y1, fill=c("#FFFFFF"), width=0)
            cv.create_rectangle(x0, cy - S(3.5), x1, cy + S(3.5), fill=c("#FFFFFF"), width=0)
            cv.create_rectangle(cx - S(2), y0, cx + S(2), y1, fill=c("#C8102E"), width=0)
            cv.create_rectangle(x0, cy - S(2), x1, cy + S(2), fill=c("#C8102E"), width=0)
            # to, co wyszlo poza flage (grube linie), zakryj tlem
            cv.create_rectangle(0, 0, w + 2 * pad, pad, fill=BG, width=0)
            cv.create_rectangle(0, y1, w + 2 * pad, h + 2 * pad, fill=BG, width=0)
            cv.create_rectangle(0, 0, pad, h + 2 * pad, fill=BG, width=0)
            cv.create_rectangle(x1, 0, w + 2 * pad, h + 2 * pad, fill=BG, width=0)
        frame = cv.create_rectangle(x0 - 2, y0 - 2, x1 + 1, y1 + 1, outline=ACCENT if on else BORDER,
                                    width=2 if on else 1)
        if not on:
            cv.bind("<Enter>", lambda _e: cv.itemconfigure(frame, outline=SUB))
            cv.bind("<Leave>", lambda _e: cv.itemconfigure(frame, outline=BORDER))
            cv.bind("<ButtonRelease-1>", lambda _e: self.set_lang(lang))
        return cv

    # ---- ustawienia -----------------------------------------------------------------
    def apply_cfg(self):
        g = globals()
        g["USE_TABLE2"] = bool(self.cfg["use_table2"])
        g["HARVEST_MODE"] = "hold" if self.cfg["hold"] else "tap"
        g["TURN_TABLE2"] = float(self.cfg["turn_table2"])
        g["TURN_SAFE"] = float(self.cfg["turn_safe"])
        g["SPEED"] = float(self.cfg["speed"])
        g["TEST_LAPS"] = int(round(float(self.cfg.get("test_laps", 3))))
        g["USE_ROUTE"] = bool(self.cfg.get("use_route", True))
        g["KEEP_AWAKE"] = bool(self.cfg.get("keep_awake", True))
        g["WAIT_TABLES"] = bool(self.cfg.get("wait_tables", True))
        g["Z_EVERY_MIN"] = max(0.0, float(self.cfg.get("z_every", 3)))
        if COUNTS_PER_360 is None and self.cfg.get("c360"):
            self.macro.c360 = float(self.cfg["c360"])

    def save_cfg(self):
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.cfg, f, indent=1)
        except Exception:
            pass

    def set_cfg(self, key, value):
        self.cfg[key] = value
        self.apply_cfg()
        self.save_cfg()

    def on_recorded(self, route):
        """Po nagraniu: jesli w trasie sa dodatkowe stoly, maja byc zbierane (wylacz 'Tylko jeden stol')."""
        if any(x["type"] == "table" for x in route["stops"]):
            self._pending_one = False            # przelacznik zmieni watek okna (patrz poll)

    def on_calibrated(self):
        self.cfg["c360"] = self.macro.c360
        self.save_cfg()

    # ---- male klocki interfejsu -----------------------------------------------------
    def S(self, v):
        return int(round(v * self.sc))

    def F(self, size, bold=False):
        if bold and self.fam_b:
            return (self.fam_b, -self.S(size))
        return (self.fam, -self.S(size), "bold" if bold else "normal")

    def card(self, parent, title=None):
        tk = self.tk
        pad = self.S(12)
        cv = tk.Canvas(parent, bg=BG, highlightthickness=0, bd=0, height=10)
        inner = tk.Frame(cv, bg=CARD)
        win = cv.create_window(pad, pad, window=inner, anchor="nw")

        def fit(_e=None):
            cv.configure(height=inner.winfo_reqheight() + 2 * pad)

        def draw(e):
            cv.delete("bg")
            rrect(cv, 1, 1, e.width - 2, e.height - 2, self.S(10), fill=CARD, outline=BORDER, tags="bg")
            cv.tag_lower("bg")
            cv.itemconfigure(win, width=e.width - 2 * pad)

        inner.bind("<Configure>", fit)
        cv.bind("<Configure>", draw)
        cv.pack(fill="x", pady=(0, self.S(8)))
        self.fits.append(fit)
        if title:
            tk.Label(inner, text=title, bg=CARD, fg=FAINT, font=self.F(10, True), anchor="w").pack(
                fill="x", pady=(0, self.S(6)))
        return cv, inner

    def button(self, parent, text, command, primary=False, width=110, height=36, bg=BG):
        tk = self.tk
        w, h = self.S(width), self.S(height)
        cv = tk.Canvas(parent, width=w, height=h, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        st = {"text": text, "fill": ACCENT if primary else CTRL, "hover": ACCENT_HOVER if primary else CTRL_HOVER,
              "fg": ACCENT_TEXT if primary else TEXT, "over": False, "down": False}

        def draw(_e=None):
            cw, ch = max(cv.winfo_width(), 4), max(cv.winfo_height(), 4)
            cv.delete("all")
            fill = st["hover"] if st["over"] else st["fill"]
            rrect(cv, 1, 1, cw - 2, ch - 2, self.S(7), fill=fill, outline=fill if primary else BORDER)
            cv.create_text(cw // 2, ch // 2 + (1 if st["down"] else 0), text=st["text"], fill=st["fg"],
                           font=self.F(13, primary))

        def enter(_e):
            st["over"] = True
            draw()

        def leave(_e):
            st["over"] = st["down"] = False
            draw()

        def press(_e):
            st["down"] = True
            draw()

        def release(e):
            was = st["down"]
            st["down"] = False
            draw()
            if was and 0 <= e.x <= cv.winfo_width() and 0 <= e.y <= cv.winfo_height():
                command()

        def restyle(text=None, fill=None, hover=None, fg=None):
            changed = False
            for k, v in (("text", text), ("fill", fill), ("hover", hover), ("fg", fg)):
                if v is not None and st[k] != v:
                    st[k] = v
                    changed = True
            if changed:
                draw()

        cv.bind("<Configure>", draw)
        cv.bind("<Enter>", enter)
        cv.bind("<Leave>", leave)
        cv.bind("<ButtonPress-1>", press)
        cv.bind("<ButtonRelease-1>", release)
        cv.restyle = restyle
        return cv

    def toggle(self, parent, value, command):
        tk = self.tk
        w, h = self.S(42), self.S(22)
        cv = tk.Canvas(parent, width=w, height=h, bg=CARD, highlightthickness=0, bd=0, cursor="hand2")
        st = {"on": bool(value)}

        def draw():
            cv.delete("all")
            if st["on"]:
                pill(cv, 1, 1, w - 2, h - 2, ACCENT, ACCENT)
                cx, col = w - h // 2 - 1, ACCENT_TEXT
            else:
                pill(cv, 1, 1, w - 2, h - 2, CTRL, FAINT)
                cx, col = h // 2, SUB
            k = self.S(5)
            cv.create_oval(cx - k, h // 2 - k, cx + k, h // 2 + k, fill=col, outline=col)

        def click(_e):
            st["on"] = not st["on"]
            draw()
            command(st["on"])

        def setv(v):
            st["on"] = bool(v)
            draw()

        cv.bind("<ButtonRelease-1>", click)
        cv.setv = setv
        draw()
        return cv

    def setting_row(self, parent, label, hint=None):
        tk = self.tk
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", pady=self.S(3))
        left = tk.Frame(row, bg=CARD)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=label, bg=CARD, fg=TEXT, font=self.F(13), anchor="w").pack(fill="x")
        if hint:
            tk.Label(left, text=hint, bg=CARD, fg=FAINT, font=self.F(11), anchor="w").pack(fill="x")
        return row

    def stepper(self, row, key, step, lo, hi, fmt):
        tk = self.tk
        box = tk.Frame(row, bg=CARD)
        box.pack(side="right")
        lab = tk.Label(box, text=fmt % self.cfg[key], bg=CARD, fg=TEXT, font=self.F(13, True), width=6)

        def bump(d):
            v = round(min(hi, max(lo, float(self.cfg[key]) + d)), 2)
            lab.configure(text=fmt % v)
            self.set_cfg(key, v)

        self.button(box, "−", lambda: bump(-step), width=30, height=28, bg=CARD).pack(side="left")
        lab.pack(side="left")
        self.button(box, "+", lambda: bump(step), width=30, height=28, bg=CARD).pack(side="left")

    def info_row(self, parent, label):
        tk = self.tk
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", pady=self.S(1))
        tk.Label(row, text=label, bg=CARD, fg=SUB, font=self.F(13), anchor="w").pack(side="left")
        val = tk.Label(row, text="—", bg=CARD, fg=FAINT, font=self.F(13, True), anchor="e")
        val.pack(side="right")
        return val

    # ---- budowa okna ----------------------------------------------------------------
    def build(self):
        tk = self.tk
        S = self.S
        main = self.main = tk.Frame(self.root, bg=BG, padx=S(16), pady=S(12))
        main.pack(fill="both", expand=True)

        # naglowek
        head = tk.Frame(main, bg=BG)
        head.pack(fill="x", pady=(0, S(10)))
        titles = tk.Frame(head, bg=BG)
        titles.pack(side="left")
        tk.Label(titles, text="Harvest Macro", bg=BG, fg=TEXT, font=self.F(19, True), anchor="w").pack(fill="x")
        self.sub = tk.Label(titles, text=_("czyta ekran  ·  zwykła klawiatura i mysz") + "  ·  v" + APP_VERSION,
                            bg=BG, fg=FAINT, font=self.F(11), anchor="w")
        self.sub.pack(fill="x")
        self.pill = tk.Canvas(head, width=S(150), height=S(28), bg=BG, highlightthickness=0, bd=0)
        self.pill.pack(side="right")
        self.pill_state = None
        flags = tk.Frame(head, bg=BG)
        flags.pack(side="right", padx=(0, S(10)))
        for lang in ("pl", "en"):
            self.flag(flags, lang).pack(side="left", padx=S(1))

        cols = tk.Frame(main, bg=BG)
        cols.pack(fill="both", expand=True)
        left = tk.Frame(cols, bg=BG)
        left.pack(side="left", anchor="n")
        tk.Frame(left, bg=BG, width=S(388), height=1).pack()
        right = self.right = tk.Frame(cols, bg=BG)
        tk.Frame(right, bg=BG, width=S(388), height=1).pack()

        # co kliknac - kroki po kolei
        self.c_guide, g = self.card(left, _("CO ZROBIĆ PO KOLEI"))
        self.steps = []
        self.step_texts = (_("Kliknij w okno gry (makro zapamięta, które to okno)"),
                           _("W grze stań przy stole 1 i wyceluj w stół, aż pokaże się ramka „Harvest”"),
                           _("F8 = start (drugi raz stop)  ·  F5 = próbne okrążenia  ·  F4 = nagraj własną trasę (ile chcesz stołów i sejfów)"))
        for txt in self.step_texts:
            row = tk.Frame(g, bg=CARD)
            row.pack(fill="x", pady=S(3))
            dot = tk.Canvas(row, width=S(24), height=S(24), bg=CARD, highlightthickness=0, bd=0)
            dot.pack(side="left", anchor="n", padx=(0, S(10)))
            lab = tk.Label(row, text=txt, bg=CARD, fg=FAINT, font=self.F(13), anchor="w", justify="left",
                           wraplength=S(310))
            lab.pack(side="left", fill="x")
            self.steps.append([dot, lab, None])
        # widoczne od razu: co sie nagrywa, a czego przy nagrywaniu nie robic (w trakcie nagrywania - podpowiedz nizej)
        self.rec_note = tk.Label(g, text=_("Nagrywanie (%s): tylko chodzisz i się obracasz. Nie zbierasz (%s) i nie "
                                           "otwierasz sejfu ani ekwipunku - to makro robi samo.")
                                 % (KEY_RECORD, KEY_INTERACT), bg=CARD, fg=SUB, font=self.F(11), anchor="w",
                                 justify="left", wraplength=S(350))
        self.rec_note.pack(fill="x", pady=(S(6), 0))
        self._rec_note_on = True
        self.hint = tk.Label(g, text="", bg=CARD, fg=WARN, font=self.F(12), anchor="w", justify="left",
                             wraplength=S(350))

        # przyciski
        btns = tk.Frame(left, bg=BG)
        btns.pack(fill="x", pady=(0, S(8)))
        self.b_start = self.button(btns, _("Start   F8"), lambda: self.toggle_run(False), primary=True, width=150,
                                   height=40)
        self.b_start.pack(side="left", fill="x", expand=True)
        self.b_test = self.button(btns, _("Test trasy   F5"), lambda: self.toggle_run(False, test=True), width=150,
                                  height=40)
        self.btns2 = tk.Frame(left, bg=BG)
        self.b_rec = self.button(self.btns2, _("Nagraj trasę  F4"), self.record, width=130, height=34)
        self.b_rec.pack(side="left", fill="x", expand=True)
        self.b_cal = self.button(self.btns2, _("Kalibracja  F7"), self.calibrate, width=116, height=34)
        self.b_cal.pack(side="left", fill="x", expand=True, padx=(S(8), 0))
        self.b_diag = self.button(self.btns2, _("Diagnoza  F6"), self.diagnose, width=110, height=34)
        self.b_diag.pack(side="left", fill="x", expand=True, padx=(S(8), 0))

        # podglad na zywo
        self.c_live, live = self.card(left, _("CO WIDZĘ W GRZE"))
        self.v_state = self.info_row(live, _("Ramka opcji"))
        self.v_inv = self.info_row(live, _("Ekwipunek"))
        self.v_comp = self.info_row(live, _("Kompas"))
        self.v_win = self.info_row(live, _("Okno gry"))
        self.v_sens = self.info_row(live, _("Czułość myszy"))
        self.v_route = self.info_row(live, _("Trasa"))
        self.warn = tk.Label(live, text="", bg=CARD, fg=WARN, font=self.F(11), anchor="w", justify="left",
                             wraplength=S(350))

        # liczniki
        self.c_stats, stats = self.card(left)
        self.stat = {}
        for i, (key, cap) in enumerate((("cycles", _("cykle")), ("harvests", _("zbiory")), ("deposited", _("do sejfu")),
                                        ("time", _("czas pracy")))):
            col = tk.Frame(stats, bg=CARD)
            col.grid(row=0, column=i, sticky="ew")
            stats.grid_columnconfigure(i, weight=1, uniform="s")
            self.stat[key] = tk.Label(col, text="0", bg=CARD, fg=TEXT, font=self.F(20, True))
            self.stat[key].pack()
            tk.Label(col, text=cap, bg=CARD, fg=FAINT, font=self.F(11)).pack()

        # gotowe trasy - zapowiedz
        self.c_soon, soon = self.card(left, _("GOTOWE TRASY"))
        top = tk.Frame(soon, bg=CARD)
        top.pack(fill="x")
        tk.Label(top, text=_("Bez nagrywania"), bg=CARD, fg=TEXT, font=self.F(14, True), anchor="w").pack(side="left")
        badge = tk.Canvas(top, width=S(78), height=S(22), bg=CARD, highlightthickness=0, bd=0)
        pill(badge, 1, 1, S(77), S(21), "#C8F560", "#C8F560")
        badge.create_text(S(39), S(11), text=_("WKRÓTCE"), fill="#0A1A05", font=self.F(10, True))
        badge.pack(side="right")
        tk.Label(soon, text=_("Wybierzesz gotową trasę dla swojego ustawienia stołów i od razu wciśniesz %s. "
                              "Trasy będą pobierane z GitHuba, tak jak aktualizacje.") % KEY_START,
                 bg=CARD, fg=SUB, font=self.F(12), anchor="w", justify="left", wraplength=S(350)).pack(
            fill="x", pady=(S(4), S(8)))
        self.button(soon, _("Wkrótce…"), lambda: log(_("Gotowe trasy będą w jednej z następnych wersji - "
                                                         "program sam się zaktualizuje.")),
                    width=120, height=32, bg=CARD).pack(anchor="w")

        # ustawienia
        self.c_set, st = self.card(right, _("USTAWIENIA"))
        row = self.setting_row(st, _("Tylko jeden stół"), _("zbiera sam stół 1; wyłącza się samo, gdy nagrasz więcej stołów"))
        self.t_one = self.toggle(row, not self.cfg["use_table2"], lambda v: self.set_cfg("use_table2", not v))
        self.t_one.pack(side="right")
        row = self.setting_row(st, _("Trzymaj %s przy zbiorze") % KEY_INTERACT, _("wyłącz, jeśli wystarcza jedno kliknięcie %s") % KEY_INTERACT)
        self.toggle(row, self.cfg["hold"], lambda v: self.set_cfg("hold", v)).pack(side="right")
        row = self.setting_row(st, _("Chodź po nagranej trasie"), _("F4 nagrywa (dowolna liczba stołów i sejfów)"))
        self.toggle(row, self.cfg["use_route"], lambda v: self.set_cfg("use_route", v)).pack(side="right")
        row = self.setting_row(st, _("Czekaj przy każdym stole"), _("stoi przy stole, aż będzie gotowy, dopiero potem idzie dalej"))
        self.toggle(row, self.cfg["wait_tables"], lambda v: self.set_cfg("wait_tables", v)).pack(side="right")
        row = self.setting_row(st, _("Nie usypiaj komputera"), _("co minutę daje Windowsowi znak życia; postać stoi w miejscu"))
        self.toggle(row, self.cfg["keep_awake"], lambda v: self.set_cfg("keep_awake", v)).pack(side="right")
        row = self.setting_row(st, _("Tryb mini"), _("małe okienko zawsze na wierzchu"))
        self.t_mini = self.toggle(row, self.cfg["mini"], self.set_mini)
        self.t_mini.pack(side="right")
        row = self.setting_row(st, _("Aktualizuj automatycznie"), _("przy starcie pobiera nową wersję z GitHuba"))
        self.toggle(row, self.cfg.get("auto_update", True), lambda v: self.set_cfg("auto_update", v)).pack(side="right")
        row = self.setting_row(st, _("Klawisze"), _("start %s · test %s · nagrywanie %s · w grze %s, %s")
                               % (KEY_START, KEY_TEST, KEY_RECORD, KEY_INTERACT, KEY_PERIODIC))
        self.button(row, _("Zmień…"), self.open_keys, width=78, height=28, bg=CARD).pack(side="right")
        tk.Frame(st, bg=BORDER, height=1).pack(fill="x", pady=S(5))
        self.stepper(self.setting_row(st, _("Klikaj %s co") % KEY_PERIODIC, _("w spokojnej chwili; 0 = wyłączone")),
                     "z_every", 1, 0, 60, "%.0f min")
        self.stepper(self.setting_row(st, _("Obrót do stołu 2"), _("stopnie, minus = w lewo")), "turn_table2", 2, -360,
                     360, "%.0f°")
        self.stepper(self.setting_row(st, _("Obrót do sejfu"), _("liczony od stołu 2")), "turn_safe", 2, -360, 360,
                     "%.0f°")
        self.stepper(self.setting_row(st, _("Tempo pauz"), _("więcej = wolniej i spokojniej")), "speed", 0.1, 0.6, 2.5,
                     "%.1f×")
        self.stepper(self.setting_row(st, _("Okrążenia w teście"), _("ile razy F5 przechodzi całą trasę")), "test_laps",
                     1, 1, 10, "%.0f")

        # dziennik
        self.c_log, lg = self.card(right, _("DZIENNIK"))
        self.logbox = tk.Text(lg, height=4, bg=CARD, fg=SUB, font=(self.mono, -S(11)), bd=0, highlightthickness=0,
                              wrap="word", state="disabled", cursor="arrow", padx=0, pady=0)
        self.logbox.pack(fill="x")
        self.logbox.tag_configure("bad", foreground=BAD)
        self.logbox.tag_configure("ok", foreground=TEXT)
        self.logbox.tag_configure("warn", foreground=WARN)

        self.foot = tk.Label(main, text=_("F8 start/stop  ·  F5 test  ·  F4 nagraj trasę / zapisz punkt  ·  F3 koniec nagrania  ·  F7 kalibracja  ·  F6 diagnoza  ·  F9 wyjście"),
                             bg=BG, fg=FAINT, font=self.F(11))
        self.draw_pill(_("Zatrzymane"), FAINT)

    def draw_pill(self, text, color):
        if self.pill_state == (text, color):
            return
        self.pill_state = (text, color)
        c, S = self.pill, self.S
        w, h = S(150), S(28)
        c.delete("all")
        pill(c, 1, 1, w - 2, h - 2, CARD, BORDER)
        c.create_oval(S(12), h // 2 - S(4), S(20), h // 2 + S(4), fill=color, outline=color)
        c.create_text(S(28), h // 2, text=text, fill=TEXT, font=self.F(12), anchor="w")

    def dark_titlebar(self, hwnd):
        """Czarny pasek tytulu: tryb ciemny (Windows 10 i 11) + kolor paska, napisu i ramki (Windows 11)."""
        try:
            dwm = ctypes.WinDLL("dwmapi")
            dwm.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
            v = ctypes.c_int(1)
            if dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(v), 4) != 0:     # starszy Windows 10: atrybut 19
                dwm.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(v), 4)
            for attr, val in ((35, 0x00000000), (36, 0x00F0F0F0), (34, 0x00262626)):   # pasek, napis, ramka
                v = ctypes.c_int(val)
                dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), 4)
        except Exception:
            pass

    def set_mini(self, on, save=True):
        on = bool(on)
        for cv in (self.btns2, self.c_live, self.c_stats, self.c_soon, self.right, self.foot):
            cv.pack_forget()
        if not on:
            self.btns2.pack(fill="x", pady=(0, self.S(8)))
            self.c_live.pack(fill="x", pady=(0, self.S(8)))
            self.c_stats.pack(fill="x", pady=(0, self.S(8)))
            self.c_soon.pack(fill="x", pady=(0, self.S(8)))
            self.right.pack(side="left", anchor="n", padx=(self.S(12), 0))
            self.foot.pack(pady=(self.S(2), 0))
        self.b_test.pack_forget()
        if on:
            self.b_mini = getattr(self, "b_mini", None) or self.button(
                self.b_start.master, _("Pełne okno"), lambda: (self.t_mini.setv(False), self.set_mini(False)),
                width=110, height=40)
            self.b_mini.pack(side="left", padx=(self.S(8), 0))
        else:
            if getattr(self, "b_mini", None):
                self.b_mini.pack_forget()
            self.b_test.pack(side="left", padx=(self.S(8), 0))
        try:
            self.root.attributes("-topmost", on)
        except Exception:
            pass
        if save:
            self.set_cfg("mini", on)

    # ---- sterowanie -----------------------------------------------------------------
    def running(self):
        return self.worker is not None and self.worker.is_alive()

    def start_job(self, fn, target):
        self.macro.stop_evt.clear()
        self.screen.set_window(target)

        def job():
            awake = False
            try:
                if KEEP_AWAKE:
                    # zwykla prosba do systemu (jak w odtwarzaczach filmow): nie usypiaj i nie gas ekranu,
                    # dopoki ten watek pracuje. Makro czyta ekran, wiec ekran musi zostac wlaczony.
                    awake = bool(kernel32.SetThreadExecutionState(
                        ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED))
                    log(_("Pilnuję, żeby Windows nie uśpił komputera: prośba do systemu%s + co ok. minutę znak "
                        "aktywności podczas czekania.") % ("" if awake else _(" (odrzucona)")))
                if user32.GetForegroundWindow() != target:
                    user32.SetForegroundWindow(target)
                    time.sleep(0.8)
                self.macro.hwnd = target
                fn()
            except Stop as e:
                log(_("STOP: %s") % e)
            except Exception as e:
                log(_("BŁĄD: %r") % (e,))
            finally:
                if awake:
                    kernel32.SetThreadExecutionState(ES_CONTINUOUS)      # oddaj systemowi normalne usypianie
                self.inp.release_all()
                self.macro.hwnd = None
                self.macro.status = _("Zatrzymane")
                beep(500, 160)

        self.worker = threading.Thread(target=job, daemon=True)
        self.worker.start()

    def pick_target(self, hotkey):
        if self.demo:
            log(_("Tryb demo - bez gry nic nie uruchamiam."))
            return None
        target = None
        if hotkey:
            fg = user32.GetForegroundWindow()
            if fg and fg != self.top:
                target = fg
        target = target or self.target
        if not target or not user32.IsWindow(target):
            log(_("Nie wiem, które okno to gra. Kliknij w grę i wciśnij tam F8."))
            return None
        self.target, self.locked = target, True
        return target

    def toggle_run(self, hotkey, test=False):
        if self.running():
            self.macro.stop_evt.set()
            return
        target = self.pick_target(hotkey)
        if target:
            self.t0 = time.time()
            self.start_job((lambda: self.macro.run(test=True)) if test else self.macro.run, target)

    def calibrate(self, hotkey=False):
        if self.running():
            return
        target = self.pick_target(hotkey)
        if target:
            self.start_job(self.macro.calibrate, target)

    def record(self, hotkey=False):
        if self.running():
            return                                   # w trakcie nagrywania F4 czyta sam rejestrator
        target = self.pick_target(hotkey)
        if target:
            self.start_job(self.macro.record_route, target)

    def diagnose(self):
        if self.demo:
            log(_("Tryb demo - brak gry do diagnozy."))
            return
        try:
            diagnose(self.screen, self.reader, self.macro)
        except Exception as e:
            log(_("diagnoza: %r") % (e,))

    def quit(self):
        self.macro.stop_evt.set()
        try:
            self.inp.release_all()
        except Exception:
            pass
        self.root.destroy()

    # ---- petla okna -----------------------------------------------------------------
    def pressed(self, name):
        down = bool(user32.GetAsyncKeyState(VK[name]) & 0x8000)
        was = self.keys.get(name, False)
        self.keys[name] = down
        return down and not was

    def track_target(self):
        if self.locked:
            if not user32.IsWindow(self.target):
                self.locked, self.target = False, None
            return
        fg = user32.GetForegroundWindow()
        if not fg or fg == self.top or fg == self.target:
            return
        rc = client_rect(fg)
        if rc and rc[2] >= 640 and rc[3] >= 360 and window_class(fg) not in (
                "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW", "ConsoleWindowClass",
                "CASCADIA_HOSTING_WINDOW_CLASS"):
            self.target = fg
            if not self.running():
                self.screen.set_window(fg)

    def flush_log(self):
        lines = []
        try:
            while True:
                lines.append(self.logq.get_nowait())
        except queue.Empty:
            pass
        if not lines:
            return
        box = self.logbox
        box.configure(state="normal")
        for ln in lines:
            tag = "bad" if any(w in ln for w in ("STOP", "BŁĄD", "BLAD", "ERROR")) else (
                "warn" if ("UWAGA" in ln or "WARNING" in ln) else ("ok" if "OK" in ln else ""))
            box.insert("end", ("\n" if box.index("end-1c") != "1.0" else "") + ln, tag)
        n = int(box.index("end-1c").split(".")[0])
        if n > 200:
            box.delete("1.0", "%d.0" % (n - 200))
        box.see("end")
        box.configure(state="disabled")

    def overlap_warning(self):
        """Czy to okienko zaslania miejsca, ktore makro czyta z ekranu?"""
        if not (IS_WIN and self.top and self.cfg.get("mini") and self.target):
            return ""
        rc = wintypes.RECT()
        if not user32.GetWindowRect(self.top, ctypes.byref(rc)):
            return ""
        for name, (x, y, w, h) in ((_("ramkę opcji"), PROMPT_REGION), (_("kompas"), COMPASS_REGION),
                                   (_("ekwipunek"), INV_REGION)):
            x1, y1 = self.screen.to_screen(x, y)
            x2, y2 = self.screen.to_screen(x + w, y + h)
            if rc.left < x2 and rc.right > x1 and rc.top < y2 and rc.bottom > y1:
                return _("To okienko zasłania %s w grze - przesuń je (np. w lewy dolny róg).") % name
        return ""

    def refresh_live(self):
        run = self.running()
        m = self.macro
        st = inv = comp = None
        if run and m.recording and not self.demo:
            try:
                st = self.reader.prompt()           # na zywo: czy widac stol / sejf, ktory mozna zapisac
            except Exception:
                st = m.last_state
        elif run:
            st = m.last_state
        elif self.target and not self.demo:
            try:
                st = self.reader.prompt()
                inv = self.reader.inventory_open()
                comp = sum(self.reader.compass()) >= 150
            except Exception:
                st = None
        self.show_live(run, st, inv, comp)

    def show_guide(self, run, st, comp):
        have = bool(self.target) or self.demo
        m = self.macro
        hit = False
        if m.recording:
            saved = " → ".join([_("stół 1 (start)")] + [_("stół") if k == "table" else _("sejf") for k in m.rec_stops])
            kind = "t" if st in ("grow_ready", "grow_wait") else ("s" if st == "single" else None)
            key = len(m.rec_stops)
            if getattr(self, "_rec_key", None) != key:
                self._rec_key, self._rec_base, self._rec_moved = key, kind, False   # nowy odcinek: stoi w starym miejscu
            if kind != self._rec_base:
                self._rec_moved = True
            nt = 1 + m.rec_stops.count("table")
            if kind == "s" and self._rec_moved:
                now, hit = _("Widzę SEJF. Puść klawisze i wciśnij %s, żeby go zapisać") % KEY_RECORD, True
            elif kind == "t" and m.rec_stops:
                now, hit = (_("Widzę STÓŁ. Kolejny stół (nr %d)? Wciśnij %s. Wróciłeś pod stół 1? Wciśnij %s")
                            % (nt + 1, KEY_RECORD, KEY_FINISH)), True
            elif kind == "t" and self._rec_moved:
                now, hit = _("Widzę STÓŁ nr %d. Puść klawisze i wciśnij %s, żeby go zapisać") % (nt + 1, KEY_RECORD), True
            else:
                now = (_("Podejdź albo obróć się do następnego stołu lub sejfu i wyceluj w niego, aż pokaże się ramka. "
                       "Wtedy %s") % KEY_RECORD)
            saved += _("   (stołów: %d, sejfów: %d)") % (nt, m.rec_stops.count("safe"))
            texts = [_("Zapisane: ") + saved, now,
                     _("Koniec trasy: wróć pod stół 1 (ramka „Harvest”) i wciśnij %s") % KEY_FINISH]
            done = [True, False, False]
            cur = 1
        else:
            texts = self.step_texts
            done = [have, run or st in ("grow_ready", "grow_wait"), run]
            cur = done.index(False) if False in done else 3
        S = self.S
        for i, item in enumerate(self.steps):
            mode = "done" if done[i] else ("cur" if i == cur else "todo")
            if mode == "cur" and hit:
                mode = "hit"
            if item[2] == (mode, texts[i]):
                continue
            item[2] = (mode, texts[i])
            dot, lab = item[0], item[1]
            lab.configure(text=texts[i])
            dot.delete("all")
            d = S(22)
            if mode == "done":
                dot.create_oval(1, 1, d, d, fill=GOOD, outline=GOOD)
                dot.create_text(d // 2 + 1, d // 2 + 1, text="✓", fill="#000000", font=self.F(13, True))
                lab.configure(fg=SUB, font=self.F(13))
            elif mode == "hit":                          # nagrywanie: widac stol/sejf - mozna zapisac punkt
                dot.create_oval(1, 1, d, d, fill=GOOD, outline=GOOD)
                dot.create_text(d // 2 + 1, d // 2 + 1, text="!", fill="#000000", font=self.F(13, True))
                lab.configure(fg=GOOD, font=self.F(14, True))
            elif mode == "cur":
                dot.create_oval(1, 1, d, d, fill=ACCENT, outline=ACCENT)
                dot.create_text(d // 2 + 1, d // 2 + 1, text=str(i + 1), fill="#000000", font=self.F(12, True))
                lab.configure(fg=TEXT, font=self.F(14 if m.recording else 13, True))
            else:
                dot.create_oval(1, 1, d, d, fill=CARD, outline=FAINT)
                dot.create_text(d // 2 + 1, d // 2 + 1, text=str(i + 1), fill=FAINT, font=self.F(12, True))
                lab.configure(fg=FAINT, font=self.F(13))
        if self._rec_note_on == bool(m.recording):          # przy nagrywaniu chowamy - mowi o tym podpowiedz
            self._rec_note_on = not m.recording
            if self._rec_note_on:
                if self.hint.winfo_manager():
                    self.rec_note.pack(fill="x", pady=(S(6), 0), before=self.hint)
                else:
                    self.rec_note.pack(fill="x", pady=(S(6), 0))
            else:
                self.rec_note.pack_forget()
        hint = ""
        if m.recording:
            hint = (_("NAGRYWANIE TRWA: chodzisz Ty, makro tylko zapisuje ruch. Każdy stół zapisany %s będzie potem "
                    "zbierany. %s przerywa bez zapisu.") % (KEY_RECORD, KEY_START)
                    + "\n" + _("Tylko chodź i obracaj się. Nie zbieraj (%s) i nie otwieraj sejfu ani ekwipunku - "
                                "to makro zrobi samo.") % KEY_INTERACT)
        elif have and not run:
            w, h = self.screen.W, self.screen.H
            if abs(w / float(h) - 16 / 9.0) >= 0.02:
                hint = _("Okno gry ma %d × %d (nie 16:9). Makro dopasuje obraz, ale jeśli nie widzi ramki albo kompasu, ustaw w grze proporcje 16:9 (np. 1280×720, 1920×1080, 2560×1440).") % (w, h)
            elif comp is False:
                hint = (_("Nie widzę kompasu u góry gry. Gra musi być widoczna na ekranie (okno albo bez ramki), "
                        "nic nie może jej zasłaniać."))
            elif st == "single":
                hint = _("Teraz celujesz w sejf - makro startuje spod stołu 1.")
        if hint != getattr(self, "_hint", None):
            self._hint = hint
            self.hint.configure(text=hint)
            if hint:
                self.hint.pack(fill="x", pady=(S(6), 0))
            else:
                self.hint.pack_forget()

    def show_live(self, run, st, inv, comp):
        m = self.macro
        self.show_guide(run, st, comp)
        txt, col = STATE_TEXT.get(st, STATE_TEXT[None])
        self.v_state.configure(text=txt, fg=col)
        self.v_inv.configure(text="—" if inv is None else (_("otwarty") if inv else _("zamknięty")),
                             fg=FAINT if inv is None else (ACCENT if inv else SUB))
        self.v_comp.configure(text="—" if comp is None else (_("widoczny") if comp else _("nie widzę")),
                              fg=FAINT if comp is None else (GOOD if comp else BAD))
        if self.target or self.demo:
            w, h = self.screen.W, self.screen.H
            ok = abs(w / float(h) - 16 / 9.0) < 0.02
            self.v_win.configure(text="%d × %d%s" % (w, h, "" if ok else _("  (nie 16:9)")), fg=TEXT if ok else WARN)
        else:
            self.v_win.configure(text=_("kliknij w grę"), fg=FAINT)
        self.v_sens.configure(text=(_("%.0f / obrót") % m.c360) if m.c360 else _("zmierzę przy starcie"),
                              fg=TEXT if m.c360 else FAINT)
        if m.recording:
            self.v_route.configure(text=_("nagrywam..."), fg=ACCENT)
        elif not m.route:
            self.v_route.configure(text=_("brak nagrania (wyliczana)"), fg=FAINT)
        else:
            nt = 1 + sum(1 for x in m.route["stops"] if x["type"] == "table")
            ns = sum(1 for x in m.route["stops"] if x["type"] == "safe")
            if not USE_TABLE2:
                nt = 1
            self.v_route.configure(text=_("nagrana: stołów %d, sejfów %d%s") % (nt, ns, "" if USE_ROUTE else _(" (wył.)")),
                                   fg=GOOD if USE_ROUTE else SUB)
        warn = self.overlap_warning()
        if warn:
            self.warn.configure(text=warn)
            self.warn.pack(fill="x", pady=(self.S(6), 0))
        else:
            self.warn.pack_forget()
        if run:
            self.draw_pill(m.status if len(m.status) <= 18 else m.status[:17] + "…",
                           GOOD if m.status.startswith(("Zbiera", "Sejf", "Harvesting", "Safe")) else
                           (BAD if m.status.startswith(("Nagryw", "Recording")) else ACCENT))
            self.b_start.restyle(text=_("Stop   F8"), fill=BAD, hover="#FF9A9A")
        else:
            self.draw_pill(_("Zatrzymane"), FAINT)
            self.b_start.restyle(text=_("Start   F8"), fill=ACCENT, hover=ACCENT_HOVER)
        self.stat["cycles"].configure(text=str(m.cycles))
        self.stat["harvests"].configure(text=str(m.harvests))
        self.stat["deposited"].configure(text=str(m.deposited))
        if run and self.t0:
            self.elapsed = int(time.time() - self.t0)
        e = getattr(self, "elapsed", 0)
        self.stat["time"].configure(text="%d:%02d:%02d" % (e // 3600, e // 60 % 60, e % 60) if e >= 3600
                                    else "%d:%02d" % (e // 60, e % 60))

    def demo_fill(self):
        m = self.macro
        m.cycles, m.harvests, m.deposited, m.c360 = 12, 24, 58, 9085.0
        self.elapsed = 47 * 60 + 12
        self.target = 1
        log(_("Kalibracja OK: 9085 kroków myszy na pełny obrót (zapisane)."))
        log(_("Start. Czekam, aż stół 1 będzie gotowy..."))
        log(_("Zbieram: stół 1"))
        log(_("Zbieram: stół 2"))
        log(_("Sejf: przełożone 5, zostało w plecaku 0."))
        log(_("Cykl 12 zrobiony. Czekam na stół 1..."))
        self.refresh_live = lambda: self.show_live("--run" in sys.argv, "grow_ready" if "--run" in sys.argv
                                                   else "grow_wait", False, True)
        if "--run" in sys.argv:
            m.status = _("Zbiera: stół 1")
        if "--rec" in sys.argv:
            m.recording, m.rec_phase, m.rec_stops, m.status = True, "walk", ["table", "table", "safe"], _("Nagrywa: punkt 4")
            self.refresh_live = lambda: self.show_live(True, "single", False, True)

    def poll(self):
        try:
            if IS_WIN and not self.demo:
                hit = {k: self.pressed(k) for k in (KEY_QUIT, KEY_START, KEY_TEST, KEY_RECORD, KEY_CALIB, KEY_DIAG)}
                if not getattr(self, "keys_win", None):  # w oknie "Klawisze" naciskanie klawiszy niczego nie odpala
                    if hit[KEY_QUIT]:
                        self.quit()
                        return
                    if hit[KEY_START]:
                        self.toggle_run(True)
                    if hit[KEY_TEST]:
                        self.toggle_run(True, test=True)
                    if hit[KEY_RECORD]:
                        self.record(True)
                    if hit[KEY_CALIB]:
                        self.calibrate(True)
                    if hit[KEY_DIAG]:
                        self.diagnose()
                self.track_target()
            if self._pending_one is not None:
                one, self._pending_one = self._pending_one, None
                if bool(self.cfg["use_table2"]) == one:
                    self.set_cfg("use_table2", not one)
                    self.t_one.setv(one)
                    log(_("Nagrana trasa ma więcej stołów - wyłączyłem 'Tylko jeden stół', będą zbierane wszystkie."))
            self.flush_log()
            if self._restart_pending and not self.running():
                self._restart_pending = False
                self.root.after(1500, self.restart)  # chwila, zeby bylo widac wpis w dzienniku
            now = time.time()
            if now - self._live_t > 0.3:
                self._live_t = now
                self.refresh_live()
        except Exception as e:
            try:
                with open(LOG_FILE, "a", encoding="utf-8") as f:
                    f.write("poll: %r\n" % (e,))
            except Exception:
                pass
        self.root.after(25, self.poll)

    def run(self):
        self.root.mainloop()


def check_requirements():
    """Sprawdza przy starcie, czy jest wszystko, czego makro potrzebuje. Zwraca opis problemu albo None."""
    if sys.version_info < (3, 8):
        return (_("Masz za stary Python (%d.%d). Potrzebny jest 3.8 albo nowszy.\n\n"
                "Odpal START.bat - sam zainstaluje nowy.") % sys.version_info[:2])
    try:
        import tkinter  # noqa: F401  (okienko makra)
    except Exception:
        return (_("Brakuje części Pythona do wyświetlania okienek (tkinter).\n\n"
                "Zainstaluj Pythona jeszcze raz z python.org i zostaw zaznaczone „tcl/tk and IDLE”,\n"
                "albo odinstaluj obecnego i odpal START.bat - zainstaluje pełną wersję."))
    return None


def main():
    demo = ("--demo" in sys.argv) or not IS_WIN
    problem = check_requirements()
    if problem:
        if IS_WIN:
            user32.MessageBoxW(None, problem, _("Harvest Macro - czegoś brakuje"), 0x30)
        else:
            print(problem)
        return 1
    try:
        App(demo).run()
    except Exception:
        import traceback
        err = traceback.format_exc()
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(err)
        except Exception:
            pass
        if IS_WIN:
            user32.MessageBoxW(None, err[-1500:], _("Harvest Macro - błąd przy starcie"), 0x10)
        else:
            print(err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
