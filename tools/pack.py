"""Makes pack/*.bin for the build: the files of the window and the Python that runs the macro, without anything it does not
use. Run it with the Python that should end up in the program (3.14, 64-bit): python tools/pack.py"""
import ctypes, hashlib, importlib.util, io, json, marshal, os, struct, subprocess, sys, zipfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(R, "pack")
PY = sys.base_prefix


def lzms(b):
    c = ctypes.WinDLL("cabinet", use_last_error=True)
    h, n = ctypes.c_void_p(), ctypes.c_size_t()
    assert c.CreateCompressor(5, None, ctypes.byref(h)), ctypes.get_last_error()
    size = ctypes.c_uint32(64 << 20)
    c.SetCompressorInformation(h, 1, ctypes.byref(size), 4)
    out = ctypes.create_string_buffer(len(b) + (1 << 20))
    c.Compress.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_void_p]
    assert c.Compress(h, b, len(b), out, len(out), ctypes.byref(n)), ctypes.get_last_error()
    c.CloseCompressor(h)
    return struct.pack("<Q", len(b)) + out.raw[:n.value]


def write(name, files):
    lst = [[n, len(b), hashlib.sha256(b).hexdigest()] for n, b in files]
    j = json.dumps(lst).encode()
    raw = struct.pack("<I", len(j)) + j + b"".join(b for _n, b in files)
    z = lzms(raw)
    open(os.path.join(OUT, name + ".bin"), "wb").write(z)
    print("%s: %d files, %d KB -> %d KB" % (name, len(files), len(raw) // 1024, len(z) // 1024))
    return j


def code(path):
    """A module as ready bytecode, so nothing has to be compiled at the start."""
    src = open(path, "rb").read()
    c = compile(src, os.path.basename(path), "exec", dont_inherit=True, optimize=0)
    return importlib.util.MAGIC_NUMBER + struct.pack("<I", 1) + importlib.util.source_hash(src) + marshal.dumps(c)


def stdlib():
    """Which parts of Python the macro really loads."""
    t = ("import sys,os;sys.path.insert(0,sys.argv[1]);import runpy,importlib.util,macro,auto,bridge,heapq,winsound,encodings.idna,traceback,encodings.cp1252,encodings.utf_8_sig;"
         "print('\\n'.join(f'{n}|{m.__spec__.origin}|{int(hasattr(m, \"__path__\"))}' for n,m in sys.modules.items() if getattr(m,'__spec__',None) and m.__spec__.origin))")
    o = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", t, os.path.join(R, "core")], capture_output=True, text=True, check=True).stdout
    lib = os.path.join(PY, "Lib").lower() + os.sep
    out = {}
    for ln in o.split():
        n, f, pkg = ln.split("|")
        # modules frozen into python314.dll need no file
        if f.lower().startswith(lib) and f.endswith(".py"):
            out[n.replace(".", "/") + ("/__init__" if pkg == "1" else "") + ".pyc"] = f
    return out


def main():
    assert sys.version_info[:2] == (3, 14) and sys.maxsize > 1 << 32, sys.version
    os.makedirs(OUT, exist_ok=True)
    rd = lambda *p: open(os.path.join(*p), "rb").read()
    ui = [("page.html", rd(R, "ui", "page.html")), ("pics.json", rd(R, "ui", "pics.json")), ("news.json", rd(R, "ui", "news.json")),
          ("texts.json", rd(R, "ui", "texts.json")), ("routes.json", rd(R, "routes", "builtin.json"))]
    ui += [("lang/" + f, rd(R, "lang", f)) for f in sorted(os.listdir(os.path.join(R, "lang")))]
    ui += [(f, rd(R, "assets", f)) for f in sorted(os.listdir(os.path.join(R, "assets"))) if f.endswith(".png")]
    write("ui", ui)
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_STORED) as z:
        for n, f in sorted(list(stdlib().items()) + [(m + ".pyc", os.path.join(R, "core", m + ".py")) for m in ("macro", "auto", "bridge")]):
            z.writestr(zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)), code(f))
    dll = [f for f in ("vcruntime140.dll", "vcruntime140_1.dll", "python314.dll")]
    core = [(f, rd(PY, f)) for f in dll] + [(f, rd(PY, "DLLs", f)) for f in ("_ctypes.pyd", "libffi-8.dll", "winsound.pyd")]
    core += [("LICENSE-Python.txt", rd(PY, "LICENSE.txt")), ("python314._pth", b"lib.zip\n.\n"), ("lib.zip", b.getvalue())]
    j = write("core", core)
    open(os.path.join(OUT, "core.json"), "wb").write(j)
    open(os.path.join(OUT, "core.id"), "w").write(hashlib.sha256(j).hexdigest()[:12])


main()
