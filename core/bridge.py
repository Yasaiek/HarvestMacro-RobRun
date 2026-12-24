# -*- coding: utf-8 -*-
"""Laczy makro (macro.py) z programem w Ruscie. Polecenia przychodza na stdin, odpowiedzi ida na stdout: jedna linia = jeden JSON.
Gdy program zniknie (koniec stdin), makro samo sie zatrzymuje i puszcza klawisze."""
import json
import os
import sys
import threading
import time

import auto
import macro as M

OUT, LOCK = sys.stdout.buffer if sys.stdout else None, threading.Lock()


def send(t, **k):
    k["t"] = t
    b = json.dumps(k, ensure_ascii=False).encode("utf-8", "replace") + b"\n"
    with LOCK:
        try:
            OUT.write(b)
            OUT.flush()
        except (OSError, ValueError):
            pass


class Core:
    def __init__(self):
        self.screen = M.WinScreen()
        self.inp = M.WinInput(self.screen)
        self.m = auto.Auto(self.screen, self.inp)
        self.worker = self.want = None
        self.target = None
        self.leaving = False
        m = self.m
        m.on_harvest = lambda: send("harvest", at=m.at[0] if m.at is not None else None, slot=m.slot)
        m.on_table = lambda n, plants, boost: send("table", slot=n, plants=plants, boost=list(boost) if boost else None)
        m.on_deposit = lambda slots, read=(), inside=None, medium=False: send(
            "deposit", slots=slots, read=[list(x) for x in read], inside=list(inside) if inside is not None else None, medium=bool(medium))
        m.on_calibrated = lambda: send("calibrated", c360=m.c360, comp=m.rd.comp)
        m.on_recorded = lambda route: send("recorded", file=m.route_file)
        M.LOG_SINK = lambda line: send("log", s=line)

    # ---- polecenia programu
    def cfg(self, a):
        for k, v in a.get("set", {}).items():
            setattr(M, k, v)
        if "texts" in a:
            M.LANG, M.TEXTS = a["lang"], a["texts"]
        if "keymap" in a:
            M._KEYMAP.clear()
            M._KEYMAP.update(a["keymap"])
        M.STATE_TEXT = M.state_texts()
        if a.get("c360"):
            self.m.c360, self.m.rd.comp = float(a["c360"]), float(a.get("comp") or 1.0)

    def route(self, a):
        self.m.route = a.get("route")

    def look(self, a):
        self.want = (a["hwnd"], bool(a.get("rec"))) if a.get("hwnd") else None

    def window(self, a):
        self.target = a.get("hwnd")
        if self.target and not self.running():
            self.screen.set_window(self.target)

    def running(self):
        return self.worker is not None and self.worker.is_alive()

    def job(self, a):
        if self.running():
            return
        m = self.m
        fn = {"run": m.run, "test": lambda: m.run(test=True), "auto": m.run_auto, "autotest": lambda: m.run_auto(test=True), "calibrate": m.calibrate, "record": m.record_route}[a["kind"]]
        self.target = a["hwnd"]
        m.stop_evt.clear()
        self.screen.set_window(self.target)

        def work():
            try:
                m.hwnd = self.target
                fn()
            except M.Stop as e:
                M.log(M._("STOP: %s") % e)
            except Exception as e:
                M.log(M._("BŁĄD: %r") % (e,))
            finally:
                self.inp.release_all()
                m.hwnd = None
                m.at = None
                m.status = M._("Zatrzymane")
                self.push()
                send("done")
                M.beep(500, 160)

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def stop(self, _a):
        self.m.stop_evt.set()

    def diagnose(self, _a):
        try:
            M.diagnose(self.screen, self.m.rd, self.m)
        except Exception as e:
            M.log(M._("diagnoza: %r") % (e,))

    # ---- co sie dzieje: wysylane tylko wtedy, gdy cos sie zmienilo
    last = size = None

    def push(self):
        m = self.m
        at = m.at
        pos = m.live or m.pos                        # tylko tryb automatyczny: [x, y, kierunek, przy czym stoi]
        pos = [round(pos[0], 2), round(pos[1], 2), round(m.deg()) % 360, m.slot if m.live is None else None] if pos else None
        tabs = [n for n in auto.SLOTS if m.tab[n]["has"]] if pos and m.tab else []
        now = (pos, tabs, m.status, m.act, at, m.cycles, m.harvests, m.deposited, m.recording, tuple(m.rec_stops), m.last_state, m.c360)
        if now != self.last:
            self.last = now
            send("state", status=m.status, act=m.act, at=[at[0], bool(at[1]), max(0.0, m.now() - at[2]) if at[1] else 0.0, at[3]] if at is not None else None,
                 cycles=m.cycles, harvests=m.harvests, deposited=m.deposited, recording=bool(m.recording), stops=list(m.rec_stops),
                 last=m.last_state, c360=m.c360, pos=pos, tabs=tabs)

    def push_size(self):
        """Wielkosc gry i miejsca na ekranie, ktore makro czyta (do ostrzezenia o zaslanianiu)."""
        if not self.target:
            return
        s, r = self.screen, []
        for x, y, w, h in (M.PROMPT_REGION, M.COMPASS_REGION, M.INV_REGION):
            r.append([int(v) for v in s.to_screen(x, y) + s.to_screen(x + w, y + h)])
        now = (s.W, s.H, r)
        if now != self.size:
            self.size = now
            send("size", w=s.W, h=s.H, spots=r)

    def watch(self):
        n = 0
        while not self.leaving:
            time.sleep(0.04)
            try:
                self.push()
                n += 1
                if n % 5 == 0:
                    self.push_size()
            except Exception:
                pass

    def look_worker(self):
        """Podglad "co widze", gdy makro nie pracuje: osobny watek z wlasnym zrzutem ekranu."""
        scr = M.WinScreen()
        rd = M.Reader(scr)
        last = seen = None
        while not self.leaving:
            time.sleep(0.35)
            want = self.want
            if not want:
                last = seen = None
                continue
            try:
                if want[0] != last:
                    last = want[0]
                    scr.set_window(last)
                st = rd.prompt()
                now = (st, None, None) if want[1] else (st, rd.inventory_open(), sum(rd.compass()) >= 150)
            except Exception:
                now = (None, None, None)
            if now != seen:
                seen = now
                send("seen", v=list(now))


def main():
    sys.setswitchinterval(0.001)                 # watek makra ma dostawac procesor od razu
    if "--check" in sys.argv:                    # program pyta: czy to sie tu w ogole uruchamia
        Core()
        return 0
    c = Core()
    threading.Thread(target=c.watch, daemon=True).start()
    threading.Thread(target=c.look_worker, daemon=True).start()
    send("ready", python=sys.version.split()[0])
    do = {"cfg": c.cfg, "route": c.route, "look": c.look, "window": c.window, "job": c.job, "stop": c.stop, "diagnose": c.diagnose}
    for line in sys.stdin.buffer:
        try:
            a = json.loads(line.decode("utf-8"))
            if a["do"] == "quit":
                break
            do[a["do"]](a)
        except Exception as e:
            M.log("polecenie: %r" % (e,))
    c.leaving = True
    c.m.stop_evt.set()
    if c.worker:
        c.worker.join(3)
    try:
        c.inp.release_all()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)
