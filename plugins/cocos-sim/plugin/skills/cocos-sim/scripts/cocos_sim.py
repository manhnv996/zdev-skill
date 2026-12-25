#!/usr/bin/env python3
"""cocos-sim: drive a cocos2d-x JS simulator on Windows without touching the user's mouse or focus.

Input goes to the simulator's GLFW window with PostMessage (the OS cursor never moves, the window
never activates). Everything that needs the game's own state - scene tree, screenshots, which
handler took a touch - goes through agent.js, loaded by a generated entry script before main.js.
"""
import argparse
import ctypes
import json
import os
import re
import shlex
import struct
import sys
import time
import zlib
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLFW_CLASS = "GLFW30"
WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_LBUTTONUP, MK_LBUTTON = 0x0200, 0x0201, 0x0202, 0x0001
SW_SHOWNOACTIVATE = 4
PW_CLIENTONLY_FULLCONTENT = 1 | 2  # client area only, rendered by DWM so GL content is included
# What the JS runtime and cocos print when something went wrong (simulator stdout).
ERROR_LINE = re.compile(r"\b(?:[A-Z]\w*)?Error\b|JavaScript error|\buncaught\b|\[ERROR\]|Assert(?:ion)? failed")

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
H, HDC, HBM = wintypes.HWND, wintypes.HDC, wintypes.HBITMAP
user32.GetDC.restype, user32.GetDC.argtypes = HDC, [H]
user32.ReleaseDC.argtypes = [H, HDC]
user32.PrintWindow.argtypes = [H, HDC, wintypes.UINT]
user32.GetClientRect.argtypes = [H, ctypes.POINTER(wintypes.RECT)]
user32.IsIconic.argtypes = [H]
user32.ShowWindow.argtypes = [H, ctypes.c_int]
user32.PostMessageW.argtypes = [H, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [H, ctypes.POINTER(wintypes.DWORD)]
user32.GetClassNameW.argtypes = [H, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowDpiAwarenessContext.restype, user32.GetWindowDpiAwarenessContext.argtypes = ctypes.c_void_p, [H]
user32.SetThreadDpiAwarenessContext.restype, user32.SetThreadDpiAwarenessContext.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
gdi32.CreateCompatibleDC.restype, gdi32.CreateCompatibleDC.argtypes = HDC, [HDC]
gdi32.CreateCompatibleBitmap.restype, gdi32.CreateCompatibleBitmap.argtypes = HBM, [HDC, ctypes.c_int, ctypes.c_int]
gdi32.SelectObject.restype, gdi32.SelectObject.argtypes = ctypes.c_void_p, [HDC, ctypes.c_void_p]
gdi32.GetDIBits.argtypes = [HDC, HBM, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
gdi32.DeleteDC.argtypes = [HDC]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


class Fail(Exception):
    pass


# ---------------------------------------------------------------- session state

class Session:
    def __init__(self, project, name):
        self.project = Path(project).resolve()
        self.name = name
        self.root = self.project / ".cocos-sim"
        # "default" keeps the one-session layout of older versions; any other session gets a dir of its own
        self.dir = self.root if name == "default" else self.root / "sessions" / name
        self.ipc = self.dir / "ipc"
        self.file = self.dir / "session.json"
        self.log = self.dir / "simulator.log"
        self.log_seen = self.dir / "log.offset"

    def load(self):
        if not self.file.exists():
            others = self.others()
            raise Fail("session %r has no simulator in %s; run `launch` first%s" % (
                self.name, self.project, "" if not others else
                " (other sessions' simulators run here: %s; leave them alone. A simulator you started before "
                "cocos-sim had sessions is session 'default')" % json.dumps(others)))
        data = json.loads(self.file.read_text(encoding="utf-8"))
        if not alive(data["pid"]):
            raise Fail("simulator pid %s has exited; last log lines:\n%s" % (data["pid"], tail(self.log, 15)))
        return data

    def others(self):
        """Live simulators of the other sessions in this project. Never reused, never killed."""
        found = []
        for f in [self.root / "session.json"] + sorted(self.root.glob("sessions/*/session.json")):
            if f != self.file and f.exists():
                try:
                    pid = json.loads(f.read_text(encoding="utf-8"))["pid"]
                except (ValueError, KeyError, OSError):
                    continue  # its owner is writing it right now
                if alive(pid):
                    found.append({"session": "default" if f.parent == self.root else f.parent.name, "pid": pid})
        return found

    def new_errors(self):
        """Error lines the simulator printed since the last command looked."""
        if not self.log.exists():
            return []
        start = int(self.log_seen.read_text()) if self.log_seen.exists() else 0
        with open(self.log, "rb") as f:
            f.seek(start)
            chunk = f.read()
        end = start + chunk.rfind(b"\n") + 1  # leave a half-written last line for next time
        self.log_seen.write_text(str(end))
        lines = chunk[:end - start].decode("utf-8", "replace").splitlines()
        return [l for l in lines if ERROR_LINE.search(l)]


def alive(pid):
    h = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = wintypes.DWORD()
    kernel32.GetExitCodeProcess(h, ctypes.byref(code))
    kernel32.CloseHandle(h)
    return code.value == 259  # STILL_ACTIVE


def tail(path, n, contains=None, errors=False):
    if not path.exists():
        return ""
    lines = path.read_bytes().decode("utf-8", "replace").splitlines()
    if contains:
        lines = [l for l in lines if contains in l]
    if errors:
        lines = [l for l in lines if ERROR_LINE.search(l)]
    return "\n".join(lines[-n:])


def put(path, data):
    """Write only when the bytes differ: another session's simulator may be loading this file right now."""
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


# ---------------------------------------------------------------- talking to agent.js

def call(sess, op, timeout=10.0, **payload):
    sess.load()
    lock = sess.ipc / "lock"
    deadline = time.time() + timeout
    while True:
        try:
            os.close(os.open(str(lock), os.O_CREAT | os.O_EXCL))
            break
        except FileExistsError:
            if time.time() - lock.stat().st_mtime > 60:
                lock.unlink(missing_ok=True)
            elif time.time() > deadline:
                raise Fail("another cocos-sim command holds %s" % lock)
            time.sleep(0.005)
    req, res = sess.ipc / "req.json", sess.ipc / "res.json"
    rid = str(time.time_ns())
    try:
        tmp = sess.ipc / "req.tmp"
        tmp.write_text(json.dumps(dict(payload, op=op, id=rid)), encoding="utf-8")
        os.replace(tmp, req)
        while time.time() < deadline:
            if res.exists():
                try:
                    body = json.loads(res.read_text(encoding="utf-8"))
                except (ValueError, OSError):
                    time.sleep(0.003)  # caught mid-write
                    continue
                res.unlink(missing_ok=True)
                if body.get("id") == rid:
                    body.pop("id")
                    if "error" in body:
                        raise Fail("game: " + body["error"])
                    return body
            time.sleep(0.003)
        req.unlink(missing_ok=True)
        raise Fail("agent did not answer %s within %.0fs (game frozen, or its loop stopped?)" % (op, timeout))
    finally:
        lock.unlink(missing_ok=True)


# ---------------------------------------------------------------- window

def find_hwnd(pid, restore=False):
    found, proc, buf = [], wintypes.DWORD(), ctypes.create_unicode_buffer(64)

    @ctypes.WINFUNCTYPE(wintypes.BOOL, H, wintypes.LPARAM)
    def visit(hwnd, _):
        user32.GetClassNameW(hwnd, buf, 64)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc))
        if buf.value == GLFW_CLASS and proc.value == pid:
            found.append(hwnd)
        return True

    user32.EnumWindows(visit, 0)
    if not found:
        raise Fail("no %s window for pid %s" % (GLFW_CLASS, pid))
    hwnd = found[0]
    # Work in the window's own DPI space, so the client size PrintWindow copies is the real one.
    user32.SetThreadDpiAwarenessContext(user32.GetWindowDpiAwarenessContext(hwnd))
    if restore and user32.IsIconic(hwnd):  # only a window capture needs pixels on screen; never activate
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
        time.sleep(0.3)
    return hwnd


def client_size(hwnd):
    r = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    return r.right, r.bottom


def post_mouse(hwnd, points, hold_s=0.06):
    """Press at points[0], move through the rest, release at points[-1]. Never moves the OS cursor."""
    lp = lambda p: (p[1] << 16) | (p[0] & 0xFFFF)
    user32.PostMessageW(hwnd, WM_MOUSEMOVE, 0, lp(points[0]))
    user32.PostMessageW(hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lp(points[0]))
    step = hold_s / max(1, len(points) - 1)
    for p in points[1:]:
        time.sleep(step)
        user32.PostMessageW(hwnd, WM_MOUSEMOVE, MK_LBUTTON, lp(p))
    if len(points) == 1:
        time.sleep(hold_s)
    user32.PostMessageW(hwnd, WM_LBUTTONUP, 0, lp(points[-1]))


def to_client(win):
    if not (0 <= win["x"] < win["w"] and 0 <= win["y"] < win["h"]):
        raise Fail("point (%s,%s) is outside the %sx%s window" % (win["x"], win["y"], win["w"], win["h"]))
    return win["x"], win["y"]


def capture_window(hwnd):
    """Client area as top-down RGB rows via PrintWindow — what the window shows, overlays included."""
    w, h = client_size(hwnd)
    if w <= 0 or h <= 0:
        raise Fail("window has no client area")
    wdc = user32.GetDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(wdc)
    bmp = gdi32.CreateCompatibleBitmap(wdc, w, h)
    try:
        gdi32.SelectObject(mdc, bmp)
        if not user32.PrintWindow(hwnd, mdc, PW_CLIENTONLY_FULLCONTENT):
            raise Fail("PrintWindow failed")
        info = ctypes.create_string_buffer(struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0) + b"\0" * 12)
        raw = ctypes.create_string_buffer(w * h * 4)
        if gdi32.GetDIBits(mdc, bmp, 0, h, raw, info, 0) != h:
            raise Fail("GetDIBits failed")
    finally:
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mdc)
        user32.ReleaseDC(hwnd, wdc)
    bgra = raw.raw
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
    return w, h, rgb


# ---------------------------------------------------------------- PNG (stdlib only)

def write_png(path, w, h, rgb):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    stride = w * 3
    rows = b"".join(b"\0" + bytes(rgb[i * stride:(i + 1) * stride]) for i in range(h))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def read_png(path):
    """8-bit RGB/RGBA PNG -> (w, h, RGB bytearray). Alpha is dropped: screens have none."""
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise Fail("%s is not a PNG" % path)
    pos, idat = 8, []
    while pos < len(data):
        n, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if tag == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif tag == b"IDAT":
            idat.append(body)
    if depth != 8 or ctype not in (2, 6) or interlace:
        raise Fail("%s: only 8-bit RGB/RGBA non-interlaced PNGs are supported" % path)
    bpp = 3 if ctype == 2 else 4
    raw, stride = zlib.decompress(b"".join(idat)), w * bpp
    out, prev = bytearray(h * stride), bytearray(stride)
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            line = bytearray((a + b) & 255 for a, b in zip(line, prev))
        elif f == 3:
            for i in range(stride):
                line[i] = (line[i] + ((line[i - bpp] if i >= bpp else 0) + prev[i]) // 2) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b, c = prev[i], (prev[i - bpp] if i >= bpp else 0)
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    if bpp == 4:
        rgb = bytearray(w * h * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = out[0::4], out[1::4], out[2::4]
        out = rgb
    return w, h, out


# ---------------------------------------------------------------- commands

def cmd_launch(sess, a):
    import subprocess
    if not (sess.project / "project.json").exists():
        raise Fail("%s has no project.json" % sess.project)
    old = json.loads(sess.file.read_text(encoding="utf-8")) if sess.file.exists() else None
    remembered = sess.root / "exe"  # the last --exe, for every session of this project
    exe = (Path(a.exe).resolve() if a.exe else Path(old["exe"]) if old
           else Path(remembered.read_text(encoding="utf-8")) if remembered.exists() else None)
    if exe is None:
        found = sorted((sess.project / "simulator" / "win32").glob("*.exe"))
        if len(found) != 1:
            raise Fail("pass --exe; candidates under simulator/win32: %s" % [p.name for p in found])
        exe = found[0]
    others = sess.others()
    seen = {"otherSessions": others} if others else {}
    if old and alive(old["pid"]):  # this session's own simulator; other sessions' are never touched
        if not a.restart:
            ping = call(sess, "ping")
            if ping["scene"]:
                return dict({"reused": True, "session": sess.name, "pid": old["pid"], "frame": ping["frame"],
                             "hint": "already running; --restart for a fresh start"}, **seen)
        subprocess.run(["taskkill", "/PID", str(old["pid"]), "/F"], capture_output=True)
    sess.ipc.mkdir(parents=True, exist_ok=True)
    (sess.root / ".gitignore").write_text("*\n", encoding="utf-8")
    for f in sess.ipc.iterdir():
        f.unlink()
    writable = Path(a.writable).resolve() if a.writable else sess.dir / "writable"
    writable.mkdir(parents=True, exist_ok=True)
    put(sess.root / "agent.js", (HERE / "agent.js").read_bytes())  # shared; the IPC dir comes from entry.js
    remembered.write_text(str(exe), encoding="utf-8")
    entry = sess.dir / "entry.js"
    entry.write_text(
        "// Written by cocos-sim launch. Loads the agent, then the game's own entry.\n"
        "var __COCOS_SIM__ = { ipc: %s };\nrequire(\".cocos-sim/agent.js\");\nrequire(%s);\n"
        % (json.dumps(sess.ipc.as_posix() + "/"), json.dumps(a.entry)), encoding="utf-8")
    argv = [str(exe), "-workdir", str(sess.project), "-writable-path", writable.as_posix() + "/",
            "-entry", entry.as_posix(), "-console", "disable"] + a.extra
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = SW_SHOWNOACTIVATE  # first ShowWindow of the game must not take focus
    t0 = time.time()
    with open(sess.log, "wb") as log:
        proc = subprocess.Popen(argv, cwd=str(sess.project), stdout=log, stderr=subprocess.STDOUT, startupinfo=si)
    sess.log_seen.write_text("0")
    sess.file.write_text(json.dumps({"pid": proc.pid, "exe": str(exe), "argv": argv}), encoding="utf-8")
    ready = sess.ipc / "ready.json"
    while not ready.exists():
        if proc.poll() is not None:
            raise Fail("simulator exited with %s before the agent loaded; log:\n%s" % (proc.returncode, tail(sess.log, 20)))
        if time.time() - t0 > a.timeout:
            raise Fail("agent never reported ready; is -entry honoured by this exe? log:\n%s" % tail(sess.log, 20))
        time.sleep(0.05)
    agent_ms = int((time.time() - t0) * 1000)
    while True:  # the game's loop stalls while main.js loads its jsList, so allow the whole budget
        ping = call(sess, "ping", timeout=max(1.0, a.timeout - (time.time() - t0)))
        if ping["scene"]:
            break
        if time.time() - t0 > a.timeout:
            raise Fail("no running scene after %ss" % a.timeout)
        time.sleep(0.1)
    return dict({"session": sess.name, "pid": proc.pid, "exe": str(exe), "agentMs": agent_ms,
                 "sceneMs": int((time.time() - t0) * 1000), "witness": ping["witness"], "log": str(sess.log),
                 "writable": str(writable)}, **seen)


def selector(a, visible):
    sel = {k: v for k, v in (("name", a.name), ("text", a.text), ("textContains", a.contains),
                             ("cls", a.cls), ("under", a.under)) if v is not None}
    if sel and visible:
        sel["visible"] = True
    return sel or None


def point(s):
    x, y = s.split(",")
    return {"x": float(x), "y": float(y)}


def touch(sess, a, path_of):
    """Aim, post the gesture, then ask the game what it did with it."""
    sel = None if a.at else selector(a, not a.force)
    if not a.at and not sel:
        raise Fail("give a selector (--name/--text/...) or --at x,y")
    target = call(sess, "target", sel=sel, at=point(a.at) if a.at else None, nth=a.nth,
                  to=point(a.to) if getattr(a, "to", None) else None)
    hwnd = find_hwnd(sess.load()["pid"])
    post_mouse(hwnd, path_of(target), getattr(a, "ms", 60) / 1000.0)
    node = target.get("node")
    v = call(sess, "verdict", timeout=5, rawMark=target["rawMark"], witnessMark=target["witnessMark"],
             target=node["path"] if node else None)
    return dict({"aimed": node or target["at"]}, **v)


def cmd_tap(sess, a):
    return touch(sess, a, lambda t: [to_client(t["win"])])


def cmd_drag(sess, a):
    def path(t):
        (x0, y0), (x1, y1) = to_client(t["win"]), to_client(t["toWin"])
        steps = max(2, a.ms // 16)
        return [(round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps)) for i in range(steps + 1)]
    return touch(sess, a, path)


def cmd_shot(sess, a):
    out = Path(a.out) if a.out else sess.dir / "shots" / (time.strftime("%H%M%S") + (("-" + a.label) if a.label else "") + ".png")
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.window:
        w, h, rgb = capture_window(find_hwnd(sess.load()["pid"], restore=True))
        write_png(out, w, h, rgb)
        return {"path": str(out.resolve()), "size": [w, h], "source": "window"}
    # The game reads the pixels back and POSTs them raw to this one-shot receiver; the PNG is encoded
    # here, off the game's thread (encoding in the game froze it ~0.3 s per shot).
    import http.server
    import threading
    got = {}

    class Receive(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"  # answers curl's Expect: 100-continue at once (1.0 made it wait 1 s)

        def do_POST(self):
            got["raw"] = self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True

        def log_message(self, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Receive)
    srv.timeout = 10
    t = threading.Thread(target=srv.handle_request, daemon=True)
    t.start()
    try:
        r = call(sess, "shot", url="http://127.0.0.1:%d/shot" % srv.server_port, sel=selector(a, False), nth=a.nth)
        t.join(10)
    finally:
        srv.server_close()
    w, h, raw = r["w"], r["h"], got.get("raw")
    if raw is None or len(raw) != w * h * 4:
        raise Fail("the game's pixels did not arrive (%s bytes for %sx%s)" % (None if raw is None else len(raw), w, h))
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = raw[0::4], raw[1::4], raw[2::4]  # the screen has no alpha
    stride = w * 3
    rows = bytearray().join(rgb[(h - 1 - y) * stride:(h - y) * stride] for y in range(h))  # GL rows are bottom-up
    write_png(out, w, h, rows)
    return {"path": str(out.resolve()), "size": [w, h], "area": r["area"]}


def cmd_diff(sess, a):
    if Path(a.a).read_bytes() == Path(a.b).read_bytes():  # the engine's PNG writer is deterministic
        w, h = struct.unpack(">II", Path(a.a).read_bytes()[16:24])
        return {"same": True, "diffPixels": 0, "ratio": 0.0, "size": [w, h]}
    (w1, h1, p1), (w2, h2, p2) = read_png(a.a), read_png(a.b)
    if (w1, h1) != (w2, h2):
        return {"same": False, "reason": "sizes differ: %sx%s vs %sx%s" % (w1, h1, w2, h2)}
    stride, tol, n = w1 * 3, a.tolerance, 0
    x0, y0, x1, y1 = w1, h1, -1, -1
    mark = bytearray(p1) if a.out else None
    for y in range(h1):
        r1, r2 = p1[y * stride:(y + 1) * stride], p2[y * stride:(y + 1) * stride]
        if r1 == r2:
            continue
        for x in range(w1):
            i = x * 3
            if max(abs(r1[i] - r2[i]), abs(r1[i + 1] - r2[i + 1]), abs(r1[i + 2] - r2[i + 2])) > tol:
                n += 1
                x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
                if mark is not None:
                    mark[y * stride + i:y * stride + i + 3] = b"\xff\x00\x00"
    r = {"same": n == 0, "diffPixels": n, "ratio": round(n / float(w1 * h1), 6), "size": [w1, h1]}
    if n:
        r["box"] = {"x": x0, "y": y0, "w": x1 - x0 + 1, "h": y1 - y0 + 1}  # top-left image coordinates
        if a.out:
            for i in range(0, len(mark), 3):  # dim everything that is not marked red
                if mark[i:i + 3] != b"\xff\x00\x00":
                    mark[i], mark[i + 1], mark[i + 2] = mark[i] // 3, mark[i + 1] // 3, mark[i + 2] // 3
            write_png(Path(a.out), w1, h1, mark)
            r["diffImage"] = str(Path(a.out).resolve())
    return r


def cmd_eval(sess, a):
    src = Path(a.file).read_text(encoding="utf-8") if a.file else a.src
    if not src:
        raise Fail("give JS source or --file")
    return call(sess, "eval", timeout=a.timeout, src=src, depth=a.depth)


def cmd_status(sess, a):
    data = sess.load()
    return dict(call(sess, "ping"), session=sess.name, pid=data["pid"])


def cmd_kill(sess, a):
    import subprocess
    data = json.loads(sess.file.read_text(encoding="utf-8")) if sess.file.exists() else None
    if not data or not alive(data["pid"]):
        return {"killed": False}
    subprocess.run(["taskkill", "/PID", str(data["pid"]), "/F"], capture_output=True)
    return {"killed": data["pid"]}


COMMANDS = {
    "launch": cmd_launch, "status": cmd_status, "kill": cmd_kill, "shot": cmd_shot, "tap": cmd_tap,
    "drag": cmd_drag, "eval": cmd_eval, "diff": cmd_diff,
    "tree": lambda s, a: {"text": call(s, "tree", root=a.root, depth=a.depth, maxLines=a.max_lines)["tree"]},
    "logs": lambda s, a: {"text": tail(s.log, a.tail, a.grep, a.errors)},
    "find": lambda s, a: call(s, "find", sel=selector(a, False) or {}),
    "wait": lambda s, a: call(s, "wait", timeout=a.timeout + 3, sel=selector(a, True) or {},
                              gone=a.gone, timeoutMs=int(a.timeout * 1000)),
    "settext": lambda s, a: call(s, "settext", sel=selector(a, False), nth=a.nth, text=a.value),
}


def build_parser():
    sel_args = argparse.ArgumentParser(add_help=False)
    for flag, hlp in (("--name", "node name, exact"), ("--text", "label/button text, exact"),
                      ("--contains", "label/button text contains"), ("--cls", "class, e.g. Button, TextField"),
                      ("--under", "only below the first node with this name")):
        sel_args.add_argument(flag, help=hlp)
    sel_args.add_argument("--nth", type=int, help="pick one when several match (0-based)")

    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--project", default=".", help="game project dir (holds project.json); default cwd")
    p.add_argument("--session", type=session_name, default=os.environ.get("CLAUDE_CODE_SESSION_ID", "")[:8] or "default",
                   help="whose simulator: each session has its own; default: this Claude Code session's id, else 'default'")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("launch", help="start this session's simulator with the agent loaded; reuses it when running")
    s.add_argument("--exe", help="simulator exe; default: the last one this project used, else the only one under simulator/win32")
    s.add_argument("--entry", default="main.js", help="the game's own entry script")
    s.add_argument("--writable", help="writable path; default the session's own writable/ dir (kept across launches)")
    s.add_argument("--restart", action="store_true", help="kill this session's simulator and start fresh")
    s.add_argument("--timeout", type=float, default=90)
    s.add_argument("extra", nargs="*", help="extra simulator flags after --, e.g. -- -resolution 1280x720")
    sub.add_parser("status")
    sub.add_parser("kill")
    s = sub.add_parser("shot", parents=[sel_args], help="PNG of the game (or of one node with a selector)")
    s.add_argument("--out")
    s.add_argument("--label")
    s.add_argument("--window", action="store_true", help="capture the window instead (includes FPS overlay)")
    s = sub.add_parser("diff", help="pixel-compare two PNGs")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--tolerance", type=int, default=0, help="per-channel difference to ignore (0-255)")
    s.add_argument("--out", help="write a diff image: differing pixels red, the rest dimmed")
    s = sub.add_parser("tree", help="scene tree: name [Class] \"text\" @worldX,worldY")
    s.add_argument("--root", help="start at the first node with this name")
    s.add_argument("--depth", type=int, default=4)
    s.add_argument("--max-lines", type=int, default=200)
    sub.add_parser("find", parents=[sel_args], help="list nodes matching a selector")
    s = sub.add_parser("tap", parents=[sel_args], help="tap a node's center, or --at x,y in world coords")
    s.add_argument("--at")
    s.add_argument("--force", action="store_true", help="allow aiming at a hidden node")
    s = sub.add_parser("drag", parents=[sel_args], help="drag from a node/--at to --to x,y")
    s.add_argument("--at")
    s.add_argument("--to", required=True)
    s.add_argument("--ms", type=int, default=300)
    s.add_argument("--force", action="store_true")
    s = sub.add_parser("wait", parents=[sel_args], help="wait until a node shows (or --gone)")
    s.add_argument("--gone", action="store_true")
    s.add_argument("--timeout", type=float, default=5)
    s = sub.add_parser("settext", parents=[sel_args], help="put text straight into a TextField/EditBox")
    s.add_argument("value")
    s = sub.add_parser("eval", help="run JS in the game; an expression or statements with return")
    s.add_argument("src", nargs="?")
    s.add_argument("--file")
    s.add_argument("--depth", type=int, default=3)
    s.add_argument("--timeout", type=float, default=10)
    s = sub.add_parser("logs", help="tail the simulator's stdout (cc.log, JS errors)")
    s.add_argument("--tail", type=int, default=40)
    s.add_argument("--grep")
    s.add_argument("--errors", action="store_true", help="only lines that look like errors")
    s = sub.add_parser("do", help='several steps in one call: do "tap --name a" "wait --name b" "shot"')
    s.add_argument("steps", nargs="+")
    return p


def session_name(s):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", s):
        raise argparse.ArgumentTypeError("use letters, digits, '-' and '_'")
    return s


def run(a):
    sess = Session(a.project, a.session)
    t0 = time.time()
    r = COMMANDS[a.cmd](sess, a)
    r["ms"] = int((time.time() - t0) * 1000)
    if a.cmd not in ("logs", "launch", "diff", "kill") and sess.log.exists():
        errs = sess.new_errors()
        if errs:
            r["newErrors"] = {"count": len(errs), "last": errs[-5:]}
    return r


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = build_parser()
    a = parser.parse_args()
    try:
        if a.cmd == "do":
            results = []
            for step in a.steps:
                try:
                    argv = ["--project", a.project, "--session", a.session] + shlex.split(step)
                    results.append(dict({"step": step}, **run(parser.parse_args(argv))))
                except Fail as e:
                    results.append({"step": step, "error": str(e)})
                    print(json.dumps(results, ensure_ascii=False, indent=1))
                    return 1
            print(json.dumps(results, ensure_ascii=False, indent=1))
            return 0
        r = run(a)
        if "text" in r:
            print(r.pop("text"))
            if "newErrors" in r:
                print(json.dumps({"newErrors": r["newErrors"]}, ensure_ascii=False))
        else:
            print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    except Fail as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
