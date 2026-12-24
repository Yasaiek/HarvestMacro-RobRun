"""Starts a built HarvestMacro.exe in a temporary folder and checks it: the version, the macro's Python, the window, the page's
data, a few settings, closing, and (with a third argument) taking over from the previous release the way an update does it.
Usage: python tools/check.py HarvestMacro.exe 1.6.0 [the previous HarvestMacro.exe]"""
import ctypes, http.client, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse
from ctypes import wintypes as w

exe, version, old = os.path.abspath(sys.argv[1]), sys.argv[2], (sys.argv + [""])[3]
u = ctypes.WinDLL("user32")
u.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
u.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
root = tempfile.mkdtemp(prefix="hcheck")
mine = os.path.join(root, "HarvestMacro.exe")
env = dict(os.environ, HARVEST_PROFILE=os.path.join(root, "profile"))


def windows():
    out = []

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def each(h, _):
        b = ctypes.create_unicode_buffer(200)
        u.GetWindowTextW(h, b, 200)
        if u.IsWindowVisible(h) and b.value.startswith("Harvest Macro"):
            out.append(h)
        return True
    u.EnumWindows(each, 0)
    return out


def processes():
    q = "Get-CimInstance Win32_Process | ? { $_.CommandLine -like '*%s*' -and $_.ProcessId -ne $PID } | %% { $_.CommandLine }" % os.path.basename(root)
    return [x for x in subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True).stdout.splitlines() if x.strip()]


def wait(what, f, t=40):
    end = time.time() + t
    while time.time() < end:
        r = f()
        if r:
            return r
        time.sleep(.2)
    log = os.path.join(root, "makro_harvest_log.txt")
    raise SystemExit("%s: no\n%s" % (what, open(log, encoding="utf-8").read() if os.path.exists(log) else "no log"))


def address():
    """The page's address, with its password, is in the command line of the window."""
    return next((m[1] for p in processes() for m in [re.search(r"--app=(http://127\.0\.0\.1:\d+/\w+/)", p)] if m), None)


def ask(url, path, body=None):
    x = urllib.parse.urlparse(url)
    c = http.client.HTTPConnection(x.hostname, x.port, timeout=15)
    c.request("POST" if body else "GET", x.path + path, body and json.dumps(body), {"Origin": "http://" + x.netloc})
    r = c.getresponse()
    assert r.status == 200, (path, r.status)
    return json.loads(r.read())


def settings():
    return json.load(open(os.path.join(root, "makro_harvest_ustawienia.json"), encoding="utf-8"))


data = open(exe, "rb").read().lower()
assert data.count(b"vcruntime140.dll") <= 1, "the C library would have to be installed"
for v, code in ((version, 0), ("9.9.9", 3)):
    assert subprocess.run([exe, "--check", v], timeout=60).returncode == code, "--check " + v
json.dump({"lang": "en", "stats": False, "auto_update": False, "seen": "1.5.13", "speed": 1.25, "c360": 5722.5, "total": 41},
          open(os.path.join(root, "makro_harvest_ustawienia.json"), "w"))
p = None
try:
    if old:
        shutil.copy(old, mine)
        p = subprocess.Popen([mine], env=env, cwd=root)
        first = wait("the window of the previous version", windows)[0]
        time.sleep(4)
        os.rename(mine, mine + ".bak")
        shutil.copy(exe, mine)
        n = subprocess.Popen([mine], env=dict(env, HARVEST_OLD=str(first), PYINSTALLER_RESET_ENVIRONMENT="1"), cwd=root)
        wait("the previous version closes", lambda: p.poll() is not None)
        p = n
        wait("the old file goes away", lambda: not os.path.exists(mine + ".bak"))
        assert windows() and first not in windows()
    else:
        shutil.copy(exe, mine)
        p = subprocess.Popen([mine], env=env, cwd=root)
        wait("the window", windows)
    if not old:  # after an update the window belongs to the browser started before, so its address is not to be seen
        url = wait("the address", address)
        b = ask(url, "boot")
        assert b["version"] == version and len(b["routes"]) == 6 and b["cfg"]["speed"] == 1.25, b["version"]
        assert ask(url, "do", {"do": "set", "key": "speed", "value": 1.5}) == {"out": None, "err": None}
        ask(url, "do", {"do": "table", "slot": "B2", "fan": 0})
        ask(url, "do", {"do": "diagnose"})  # asks the macro's process
        s = settings()
        assert s["speed"] == 1.5 and s["total"] == 41 and s["c360"] == 5722.5 and s["tables"]["B2"]["fan"] == 0, s
    wait("the macro's process", lambda: any("--core" in x for x in processes()))
    time.sleep(2)
    u.PostMessageW(windows()[0], 16, 0, 0)
    assert p.wait(20) == 0
    s = settings()
    assert s["total"] == 41 and s["c360"] == 5722.5, s
    wait("everything closes", lambda: not processes())
    print("OK", version, "after " + os.path.basename(old) if old else "")
finally:
    if p and p.poll() is None:
        p.kill()
    shutil.rmtree(root, ignore_errors=True)
