#!/usr/bin/env python3
"""godot-sim: drive a Godot 4 game window without touching the user's mouse or focus.

The game is launched through a small harness scene that puts agent.gd under the root Window, then
opens the game's own first scene. The agent answers JSON over TCP on 127.0.0.1 and injects input with
Input.parse_input_event, so the OS cursor never moves and the window never needs focus.
"""
import argparse
import ctypes
import json
import os
import re
import shlex
import socket
import struct
import sys
import time
import zlib
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
SW_SHOWNOACTIVATE = 4
SPI_GETWORKAREA = 0x30
WS_OVERLAPPEDWINDOW = 0x00CF0000  # the style of Godot's resizable main window
# Godot's own error lines in the --log-file (warnings left out: games print many harmless ones).
ERROR_LINE = re.compile(r"^\s*(USER )?(SCRIPT )?ERROR:")

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
# Godot sizes its window in physical pixels; without this a scaled display (125%, 150%) reports a smaller work area.
user32.SetProcessDPIAware()

HARNESS_TSCN = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://.godot-sim/harness.gd" id="1"]

[node name="GodotSimHarness" type="Node"]
script = ExtResource("1")
"""


class Fail(Exception):
    pass


# ---------------------------------------------------------------- session state

class Session:
    def __init__(self, project, name):
        self.project = Path(project).resolve()
        self.name = name
        self.root = self.project / ".godot-sim"
        # "default" keeps the one-session layout of older versions; any other session gets a dir of its own
        self.dir = self.root if name == "default" else self.root / "sessions" / name
        self.file = self.dir / "session.json"
        self.log = self.dir / "godot.log"
        self.log_seen = self.dir / "log.offset"

    def load(self):
        if not self.file.exists():
            others = self.others()
            raise Fail("session %r has no game in %s; run `launch` first%s" % (
                self.name, self.project, "" if not others else
                " (other sessions' games run here: %s; leave them alone. A game you started before godot-sim "
                "had sessions is session 'default')" % json.dumps(others)))
        data = json.loads(self.file.read_text(encoding="utf-8"))
        if not alive(data["pid"]):
            raise Fail("game pid %s has exited; last log lines:\n%s" % (data["pid"], tail(self.log, 15)))
        return data

    def others(self):
        """Live games of the other sessions in this project. Never reused, never killed."""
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
        """Error lines Godot logged since the last command looked."""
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
    """Write only when the bytes differ: another session's game may be loading this file right now."""
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def restore_if_minimized(pid):
    """A minimized Godot window stops drawing, so a screenshot would wait forever. Restore it without
    activating it: the user's focus and cursor stay where they are."""
    found, proc = [], wintypes.DWORD()

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc))
        if proc.value == pid and user32.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True

    user32.EnumWindows(visit, 0)
    for hwnd in found:
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
            time.sleep(0.3)
            return True
    return False


def fit_work_area(w, h):
    """Client size and position that keep the whole window, title bar and borders too, inside the primary
    monitor's work area, so it never covers the taskbar. Shrinks keeping the aspect (the stretch mode scales
    by it) and centres the window in the work area."""
    work, frame = wintypes.RECT(), wintypes.RECT()
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(work), 0)
    user32.AdjustWindowRectEx(ctypes.byref(frame), WS_OVERLAPPEDWINDOW, False, 0)
    work_w, work_h = work.right - work.left, work.bottom - work.top
    frame_w, frame_h = frame.right - frame.left, frame.bottom - frame.top
    k = min(1.0, (work_w - frame_w) / float(w), (work_h - frame_h) / float(h))
    w, h = int(w * k), int(h * k)
    # --position is where the client area starts; the frame sits around it
    x = work.left + (work_w - w - frame_w) // 2 - frame.left
    y = work.top + (work_h - h - frame_h) // 2 - frame.top
    return w, h, x, y, (work_w, work_h)


# ---------------------------------------------------------------- talking to agent.gd

def call(sess, op, timeout=10.0, **payload):
    data = sess.load()
    try:
        with socket.create_connection(("127.0.0.1", data["port"]), timeout=timeout) as s:
            s.sendall((json.dumps(dict(payload, op=op)) + "\n").encode("utf-8"))
            buf = bytearray()
            while b"\n" not in buf:
                chunk = s.recv(65536)
                if not chunk:
                    raise Fail("agent closed the connection during %s; see `logs --errors`" % op)
                buf += chunk
            head, _, rest = bytes(buf).partition(b"\n")
            body = json.loads(head.decode("utf-8"))
            n = body.get("rawBytes", 0) if isinstance(body, dict) else 0
            if n:  # a binary payload follows the JSON line (screenshot pixels)
                raw = bytearray(rest)
                while len(raw) < n:
                    chunk = s.recv(min(1 << 20, n - len(raw)))
                    if not chunk:
                        raise Fail("agent closed the connection mid-payload during %s" % op)
                    raw += chunk
                body["raw"] = bytes(raw)
    except socket.timeout:
        raise Fail("agent did not answer %s within %.0fs (game frozen, or minimized and not drawing?)" % (op, timeout))
    except ConnectionRefusedError:
        raise Fail("agent is not listening on port %s (still booting? see `logs`)" % data["port"])
    if isinstance(body, dict) and "error" in body:
        raise Fail("game: " + body["error"])
    return body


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

def find_exe(project):
    for d in (project, project.parent, project.parent.parent):
        found = [p for p in d.glob("godot*.exe") if "console" not in p.name.lower()]
        if len(found) == 1:
            return found[0]
    raise Fail("pass --exe (the Godot 4 editor/engine .exe this project runs on)")


def cmd_launch(sess, a):
    import subprocess
    if not (sess.project / "project.godot").exists():
        raise Fail("%s has no project.godot" % sess.project)
    old = json.loads(sess.file.read_text(encoding="utf-8")) if sess.file.exists() else None
    remembered = sess.root / "exe"  # the last --exe, for every session of this project
    exe = (Path(a.exe).resolve() if a.exe else Path(old["exe"]) if old
           else Path(remembered.read_text(encoding="utf-8")) if remembered.exists() else find_exe(sess.project))
    others = sess.others()
    seen = {"otherSessions": others} if others else {}
    if old and alive(old["pid"]):  # this session's own game; other sessions' games are never touched
        if not a.restart:
            ping = call(sess, "ping")
            return dict(ping, reused=True, session=sess.name, pid=old["pid"],
                        hint="already running; --restart for a fresh start", **seen)
        subprocess.run(["taskkill", "/PID", str(old["pid"]), "/F"], capture_output=True)
    sess.dir.mkdir(parents=True, exist_ok=True)
    (sess.root / ".gitignore").write_text("*\n", encoding="utf-8")
    (sess.root / ".gdignore").write_text("", encoding="utf-8")  # keep the editor from importing it
    for name in ("agent.gd", "harness.gd"):
        put(sess.root / name, (HERE / name).read_bytes())
    put(sess.root / "harness.tscn", HARNESS_TSCN.encode("utf-8"))
    remembered.write_text(str(exe), encoding="utf-8")
    t0 = time.time()
    if a.import_:
        r = subprocess.run([str(exe), "--headless", "--path", str(sess.project), "--import",
                            "--log-file", str(sess.dir / "import.log")], capture_output=True)
        if r.returncode != 0:
            raise Fail("import failed (exit %s); see %s" % (r.returncode, sess.dir / "import.log"))
    with socket.socket() as s:  # a free port for the agent
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    argv = [str(exe), "--path", str(sess.project), "--log-file", str(sess.log)]
    fit = {}
    if a.resolution:
        w, h = (int(v) for v in a.resolution.lower().split("x"))
        fw, fh, x, y, work = fit_work_area(w, h)
        argv += ["--resolution", "%dx%d" % (fw, fh)]
        if not a.position:
            argv += ["--position", "%d,%d" % (x, y)]
        fit["window"] = [fw, fh]
        if (fw, fh) != (w, h):
            fit["note"] = ("--resolution %dx%d shrunk to %dx%d to fit the work area %dx%d (taskbar left free); "
                           "for a bigger shot resize in the game: get_window().size" % (w, h, fw, fh, work[0], work[1]))
    if a.position:
        argv += ["--position", a.position]
    argv += ["res://.godot-sim/harness.tscn"] + a.extra + ["--", "--godot-sim-port=%d" % port]
    if a.scene:
        argv.append("--godot-sim-scene=" + a.scene)
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = SW_SHOWNOACTIVATE  # the game's first ShowWindow must not take focus
    t1 = time.time()
    proc = subprocess.Popen(argv, cwd=str(sess.project), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            startupinfo=si)
    sess.log_seen.write_text("0")
    sess.file.write_text(json.dumps({"pid": proc.pid, "port": port, "exe": str(exe), "argv": argv}), encoding="utf-8")
    while True:
        if proc.poll() is not None:
            raise Fail("game exited with %s before the agent answered; log:\n%s" % (proc.returncode, tail(sess.log, 20)))
        if time.time() - t1 > a.timeout:
            raise Fail("agent never answered on port %s; log:\n%s" % (port, tail(sess.log, 20)))
        try:
            ping = call(sess, "ping", timeout=2)
            if ping["scene"]:
                break
        except Fail:
            pass
        time.sleep(0.1)
    boot = sess.new_errors()  # environment noise at boot (audio device, platform SDKs) — said once, here
    r = dict(ping, session=sess.name, pid=proc.pid, port=port, exe=str(exe), readyMs=int((time.time() - t1) * 1000),
             log=str(sess.log), **seen, **fit)
    if a.import_:
        r["importMs"] = int((t1 - t0) * 1000)
    if boot:
        r["bootErrors"] = {"count": len(boot), "last": boot[-3:]}
    return r


def selector(a, visible):
    sel = {k: v for k, v in (("name", a.name), ("text", a.text), ("textContains", a.contains),
                             ("cls", a.cls), ("under", a.under), ("path", a.path)) if v is not None}
    if sel and visible:
        sel["visible"] = True
    return sel or None


def point(s):
    x, y = s.split(",")
    return [float(x), float(y)]


def cmd_touch(sess, a):
    if not a.at and not selector(a, False):
        raise Fail("give a selector (--name/--text/...) or --at x,y")
    payload = dict(sel=None if a.at else selector(a, not a.force), at=point(a.at) if a.at else None, nth=a.nth)
    if a.cmd == "drag":
        payload.update(to=point(a.to), ms=a.ms)
    return call(sess, a.cmd, timeout=10 + getattr(a, "ms", 0) / 1000.0, **payload)


def cmd_shot(sess, a):
    data = sess.load()
    out = Path(a.out) if a.out else sess.dir / "shots" / (time.strftime("%H%M%S") + (("-" + a.label) if a.label else "") + ".png")
    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    restored = restore_if_minimized(data["pid"])
    # The game sends raw RGB rows (top-down); the PNG is encoded here, outside the game's process.
    r = call(sess, "shot", sel=selector(a, False), nth=a.nth)
    raw = r.pop("raw", b"")
    w, h = r["size"]
    if len(raw) != w * h * 3:
        raise Fail("screenshot payload is %d bytes, expected %dx%dx3" % (len(raw), w, h))
    write_png(out, w, h, raw)
    r.pop("rawBytes", None)
    r["path"] = str(out)
    if restored:
        r["note"] = "window was minimized (Godot stops drawing then); restored without focus"
    return r


def cmd_diff(sess, a):
    for f in (a.a, a.b):
        if not Path(f).is_file():
            raise Fail("no such file: %s" % Path(f).resolve())
    if Path(a.a).read_bytes() == Path(a.b).read_bytes():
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
        raise Fail("give GDScript source or --file")
    return call(sess, "eval", timeout=a.timeout, src=src, depth=a.depth)


def cmd_kill(sess, a):
    import subprocess
    data = json.loads(sess.file.read_text(encoding="utf-8")) if sess.file.exists() else None
    if not data or not alive(data["pid"]):
        return {"killed": False}
    subprocess.run(["taskkill", "/PID", str(data["pid"]), "/F"], capture_output=True)  # our own pid only
    return {"killed": data["pid"]}


COMMANDS = {
    "launch": cmd_launch, "kill": cmd_kill, "shot": cmd_shot, "tap": cmd_touch, "drag": cmd_touch,
    "eval": cmd_eval, "diff": cmd_diff,
    "status": lambda s, a: dict(call(s, "ping"), session=s.name, pid=s.load()["pid"]),
    "tree": lambda s, a: {"text": call(s, "tree", root=a.root, depth=a.depth, maxLines=a.max_lines, all=a.all)["tree"]},
    "logs": lambda s, a: {"text": tail(s.log, a.tail, a.grep, a.errors)},
    "find": lambda s, a: call(s, "find", sel=selector(a, False) or {}),
    "wait": lambda s, a: call(s, "wait", timeout=a.timeout + 3, sel=selector(a, True) or {},
                              gone=a.gone, timeoutMs=int(a.timeout * 1000)),
    "settext": lambda s, a: call(s, "settext", sel=selector(a, False), nth=a.nth, text=a.value),
}


def build_parser():
    sel_args = argparse.ArgumentParser(add_help=False)
    for flag, hlp in (("--name", "node name, exact"), ("--text", "Label/Button/LineEdit text, exact"),
                      ("--contains", "text contains"), ("--cls", "Godot class or class_name, e.g. Button, TdDock"),
                      ("--under", "only below the first node with this name"),
                      ("--path", "exact node path, as printed by find")):
        sel_args.add_argument(flag, help=hlp)
    sel_args.add_argument("--nth", type=int, help="pick one when several match (0-based)")

    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--project", default=".", help="Godot project dir (holds project.godot); default cwd")
    p.add_argument("--session", type=session_name, default=os.environ.get("CLAUDE_CODE_SESSION_ID", "")[:8] or "default",
                   help="whose game: each session has its own; default: this Claude Code session's id, else 'default'")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("launch", help="start this session's game with the agent; reuses it when running")
    s.add_argument("--exe", help="Godot 4 exe; default: the only godot*.exe in the project or its parents")
    s.add_argument("--scene", help="open this res:// scene instead of the project's main scene")
    s.add_argument("--resolution", help="window size WxH (fixes screenshot size)")
    s.add_argument("--position", help="window position X,Y")
    s.add_argument("--import", dest="import_", action="store_true", help="run a headless --import first (assets changed)")
    s.add_argument("--restart", action="store_true", help="kill this session's game and start fresh")
    s.add_argument("--timeout", type=float, default=120)
    s.add_argument("extra", nargs="*", help="extra Godot flags after --, e.g. -- --fixed-fps 60")
    sub.add_parser("status")
    sub.add_parser("kill")
    s = sub.add_parser("shot", parents=[sel_args], help="PNG of what the game draws (or of one node)")
    s.add_argument("--out")
    s.add_argument("--label")
    s = sub.add_parser("diff", help="pixel-compare two PNGs")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--tolerance", type=int, default=0, help="per-channel difference to ignore (0-255)")
    s.add_argument("--out", help="write a diff image: differing pixels red, the rest dimmed")
    s = sub.add_parser("tree", help='scene tree: name [Class:class_name] "text" @x,y')
    s.add_argument("--root", help="start at the first node with this name")
    s.add_argument("--all", action="store_true", help="from the root Window (autoloads too), not the current scene")
    s.add_argument("--depth", type=int, default=4)
    s.add_argument("--max-lines", type=int, default=200)
    sub.add_parser("find", parents=[sel_args], help="list nodes matching a selector")
    s = sub.add_parser("tap", parents=[sel_args], help="tap a node's centre, or --at x,y (viewport coords)")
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
    s = sub.add_parser("settext", parents=[sel_args], help="put text straight into a LineEdit/TextEdit/Label")
    s.add_argument("value")
    s = sub.add_parser("eval", help="run GDScript in the game: an expression, or statements with return")
    s.add_argument("src", nargs="?")
    s.add_argument("--file")
    s.add_argument("--depth", type=int, default=3)
    s.add_argument("--timeout", type=float, default=10)
    s = sub.add_parser("logs", help="tail the game's log file")
    s.add_argument("--tail", type=int, default=40)
    s.add_argument("--grep")
    s.add_argument("--errors", action="store_true", help="only ERROR / SCRIPT ERROR lines")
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
