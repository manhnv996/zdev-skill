#!/usr/bin/env python3
"""dev-mock screens: shoot the screens a feature lists in docs/modules/<feature>/screens/screens.json.

Each shot is reached through its own setup (a mock flow or a real opener), photographed in the simulator through the
cocos-sim skill, compared with the image already there and written over it: the folder always holds the latest image of
every screen state. screens.md (the gallery) and .screens-state.json (date / commit / result per image) are regenerated.

    py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa                  # every automatic shot
    py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --only "rw4*"    # by file name (glob, comma list)
    py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --update v3      # by update tag
    py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --list           # the catalog, nothing shot
    py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --md-only        # regenerate screens.md only
    py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --restart        # after editing src/ (the simulator loads it once)
    py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --only "video/*" # only the effect GIFs (catalog "videos")
    py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --no-video       # screenshots only

Effect GIFs (catalog "videos"): the game runs timeScale times slower, the script takes one render shot after another and
builds a GIF whose frame times are game time (real speed), plus a slow copy. Screenshots are Python 3 stdlib only;
the GIFs need Pillow (videos are skipped with a message when it is missing).
Never touches the user's own simulator: cocos-sim drives this agent session's simulator.
"""
import argparse
import datetime
import fnmatch
import glob
import json
import os
import shlex
import struct
import shutil
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

STATE_FILE = ".screens-state.json"
LOGIN_TIMEOUT_SEC = 120
DEFAULT_DELAY_MS = 800  # popups zoom in (ActionGame.doZoomIn) after the node appears
DEFAULT_WAIT_SEC = 8
# Effect GIFs. A render shot takes ~450-650 ms of real time (game + PNG POST): at timeScale 0.2 that is ~90-130 ms of game
# time per frame (~8-11 fps). 34 frames ~ 3-4 s of game time, ~20-25 s to record (measured 11/12 on the dev machine).
DEFAULT_VIDEO_FRAMES = 34
DEFAULT_TIME_SCALE = 0.2
DEFAULT_VIDEO_SCALE = 0.75
DEFAULT_SLOW = 3


class SimError(Exception):
    pass


# #region Simulator
class Sim:
    def __init__(self, sim_path, root, session):
        self.sim_path = sim_path
        self.root = root
        self.session = session
        self.tmp = Path(tempfile.gettempdir()) / "dev-mock-screens"
        self.tmp.mkdir(parents=True, exist_ok=True)

    def run(self, *args, timeout=180):
        cmd = [sys.executable, "-S", self.sim_path, "--project", str(self.root)]
        if self.session:
            cmd += ["--session", self.session]
        cmd += [str(a) for a in args]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    def json(self, *args, timeout=180):
        code, out = self.run(*args, timeout=timeout)
        if code != 0:
            first = next((line for line in out.splitlines() if line.startswith("ERROR")), out.strip()[:300])
            raise SimError(first)
        start = out.find("{")
        if start < 0:
            raise SimError("no JSON in: " + out.strip()[:200])
        return json.JSONDecoder().raw_decode(out[start:])[0]

    def eval_js(self, js, timeout_sec=45):
        # Opening a heavy GUI the first time (textures, tables) can hold the game loop well past cocos-sim's 10s default.
        path = self.tmp / "step.js"
        path.write_text(js, encoding="utf-8")
        return self.json("eval", "--file", str(path), "--timeout", timeout_sec, timeout=timeout_sec + 60).get("value")

    def wait(self, selector, timeout_sec):
        code, out = self.run("wait", *shlex.split(selector), "--timeout", timeout_sec, timeout=timeout_sec + 60)
        return code == 0 and '"met": true' in out
# #endregion


# #region Session preparation
STATE_JS = """var p = PoolFunction.doFunc(PoolFunction.LOBBY_PLAYER_INFO);
return {user: p ? p.userId : 0, screen: ScreenMgr.getCurScreenId(), lobby: gc.SCREEN_ID.LOBBY, server: gc.SERVER_ID};"""

LOGIN_JS = """if (gc.SERVER_ID !== 0 && gc.SERVER_ID !== 1) return "refused: SERVER_ID " + gc.SERVER_ID;
new Billiard();
gc.SESSION = "%s";
PoolFunction.doFunc(PoolFunction.SHOW_DISABLE_SCREEN);
gc.SOCIAL_TYPE = SOCIAL_TYPE.ZINGME;
return "ok";"""

FAKE_TIME_JS = "PoolFunction.doFunc(PoolFunction.SYSTEM_SET_SERVER_TIME, Date.now()); return true;"


def game_state(sim):
    try:
        return sim.eval_js(STATE_JS)
    except SimError:
        return None


def prepare_session(sim, exe, need_login, user_id, restart=False, reset=None, settle_sec=12):
    sim.run("launch", "--exe", exe, *(["--restart"] if restart else []), timeout=400)  # "did not answer ping" is common on a slow load; the polls below decide
    deadline = time.time() + 240
    state = None
    while time.time() < deadline:
        state = game_state(sim)
        if state and state.get("user"):
            break
        if state is not None and sim.wait("--name btn_Reg", 5):
            break  # the login screen, with its resources loaded
        time.sleep(2)
    if state is None:
        raise SimError("the simulator never answered (see `cocos_sim.py logs --errors`)")
    if need_login and not state.get("user"):
        if not user_id:
            raise SimError("shots need a logged-in Lobby: set login.userId in screens.json (server local / private only)")
        result = sim.eval_js(LOGIN_JS % int(user_id))
        if result != "ok":
            raise SimError("login " + str(result))
        deadline = time.time() + LOGIN_TIMEOUT_SEC
        while time.time() < deadline:
            state = game_state(sim) or {}
            if state.get("user") == int(user_id) and state.get("screen") == state.get("lobby"):
                break
            time.sleep(2)
        else:
            raise SimError("login as %s did not reach the Lobby in %ss" % (user_id, LOGIN_TIMEOUT_SEC))
        # After login the game opens its own popups for a while (daily quest...): let them come, then close them once.
        time.sleep(settle_sec)
        if reset:
            try:
                sim.eval_js(reset)
            except SimError:
                pass
    elif not state.get("user"):
        sim.eval_js(FAKE_TIME_JS)  # pre-login: mocks need a server time
    sim.eval_js("cc.director.setDisplayStats(false); return true;")  # no FPS overlay on window shots
    return state
# #endregion


# #region Catalog
def find_root(start):
    p = Path(start).resolve()
    for candidate in [p] + list(p.parents):
        if (candidate / "project.json").exists():
            return candidate
    raise SystemExit("project.json not found above " + str(start))


def find_sim(arg):
    if arg:
        return arg
    if os.environ.get("COCOS_SIM"):
        return os.environ["COCOS_SIM"]
    hits = []
    # Installed as a personal skill, or as a plugin (plugins/cache/..., plugins/synced/...).
    for base in ("skills", "plugins"):
        hits += glob.glob(str(Path.home() / ".claude" / base / "**" / "cocos-sim" / "scripts" / "cocos_sim.py"), recursive=True)
    if not hits:
        raise SystemExit("cocos_sim.py not found: pass --sim or set COCOS_SIM")
    return hits[0]


def load_catalog(root, feature):
    path = Path(feature)
    if path.suffix != ".json":
        path = root / "docs" / "modules" / feature / "screens" / "screens.json"
    if not path.exists():
        raise SystemExit("no catalog: " + str(path) + " (see .claude/skills/dev-mock/references/screens.md)")
    return path, json.loads(path.read_text(encoding="utf-8"))


def select(shots, only, update):
    picked = []
    for shot in shots:
        name = Path(shot["file"]).stem
        if only and not any(fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(shot["file"], pat) for pat in only):
            continue
        if update and shot.get("update") != update:
            continue
        picked.append(shot)
    return picked


def git_commit(root):
    def git(*a):
        p = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return p.stdout.strip()
    head = git("rev-parse", "--short", "HEAD")
    # what changes a screen; res/config holds files people keep modified locally (FeatureControlConfig.json)
    dirty = git("status", "--porcelain", "--", "src", "res/content", "res/localize")
    return head + ("+local" if dirty else "")
# #endregion


# #region Diff box
def read_png(path):
    """8-bit RGB / RGBA, non-interlaced (what cocos-sim writes). Returns width, height, bytes per pixel, rows."""
    data = Path(path).read_bytes()
    pos, idat, width, height, bpp = 8, b"", 0, 0, 0
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            if depth != 8 or ctype not in (2, 6) or interlace:
                raise ValueError("unsupported PNG layout")
            bpp = 4 if ctype == 6 else 3
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    raw = zlib.decompress(idat)
    stride = width * bpp
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(height):
        f = raw[i]
        i += 1
        line = bytearray(raw[i:i + stride])
        i += stride
        if f == 1:
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                line[x] = (line[x] + ((line[x - bpp] if x >= bpp else 0) + prev[x]) // 2) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b = prev[x]
                c = prev[x - bpp] if x >= bpp else 0
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    return width, height, bpp, rows


def red_in_box(diff_png, box):
    """Pixels of the box the cocos-sim diff image marks red (the ones that changed), and the box area. box = [x, y, w, h]."""
    width, height, bpp, rows = read_png(diff_png)
    x0, y0 = max(0, int(box[0])), max(0, int(box[1]))
    x1, y1 = min(width, int(box[0] + box[2])), min(height, int(box[1] + box[3]))
    red = 0
    for y in range(y0, y1):
        row = rows[y]
        for x in range(x0, x1):
            k = x * bpp
            if row[k] >= 250 and row[k + 1] <= 10 and row[k + 2] <= 10:
                red += 1
    return red, max(1, (x1 - x0) * (y1 - y0))
# #endregion


# #region Shooting
def capture(sim, shot, reset=None):
    """Builds the screen state, shoots it and restores the game. Needs the game, so shots go one by one.
    reset: the catalog's JS run first (closes what the game opened by itself meanwhile, e.g. a daily popup)."""
    out = {"new": None, "error": None, "steps": {}}
    mark = [time.time()]

    def lap(name):
        now = time.time()
        out["steps"][name] = round(now - mark[0], 2)
        mark[0] = now

    try:
        if reset:
            try:
                sim.eval_js(reset)
            except SimError:
                pass  # a reset that cannot run leaves the screen as it is; the shot still goes on
        if shot.get("setup"):
            sim.eval_js(shot["setup"])
        lap("setup")
        if shot.get("wait") and not sim.wait(shot["wait"], int(shot.get("waitSec", DEFAULT_WAIT_SEC))):
            raise SimError("wait " + shot["wait"] + " not met")
        lap("wait")
        time.sleep(int(shot.get("delayMs", DEFAULT_DELAY_MS)) / 1000.0)
        lap("delay")
        target = shot.get("shot", "window")
        args = ["shot", "--window"] if target == "window" else ["shot", *shlex.split(target)]
        out["new"] = sim.json(*args, "--label", Path(shot["file"]).stem)["path"]
        lap("shot")
    except SimError as error:
        out["error"] = str(error)
    finally:
        if shot.get("cleanup"):
            try:
                sim.eval_js(shot["cleanup"])
            except SimError as error:
                out["cleanupError"] = str(error)
        lap("cleanup")
    return out


def compare(sim, shot, new, screens_dir, tolerance, threshold, min_pixels):
    """Diffs the new shot against the image in place, then writes it over. File work only (no game)."""
    dest = screens_dir / shot["file"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    if not dest.exists():
        shutil.copyfile(new, dest)
        return {"status": "new", "diffSec": 0.0}
    diff_png = sim.tmp / ("diff-" + Path(shot["file"]).stem + ".png")
    try:
        d = sim.json("diff", str(dest), new, "--tolerance", tolerance, "--out", str(diff_png))
    except SimError as error:
        shutil.copyfile(new, dest)
        return {"status": "changed", "error": "diff: " + str(error), "diffSec": round(time.time() - started, 2)}
    ratio = float(d.get("ratio", 1.0))
    same = d.get("same") or ratio <= threshold
    # diffBox: only the screen part under test counts (the Lobby behind a popup, coins and tab icons animate). Inside it
    # the noise is ~0, so a count decides: a badge font change is a few dozen pixels, far under any ratio of a big box.
    if shot.get("diffBox") and not d.get("same"):
        try:
            red, area = red_in_box(diff_png, shot["diffBox"])
            ratio = red / float(area)
            same = red <= min_pixels
        except (OSError, ValueError, zlib.error):
            pass  # keep the whole-screen ratio
    result = {"ratio": ratio, "diffSec": round(time.time() - started, 2)}
    if same:
        result["status"] = "same"
        if not d.get("same"):
            shutil.copyfile(new, dest)
    else:
        result.update(status="changed", diff=str(diff_png), box=d.get("box"))
        shutil.copyfile(new, dest)
    return result
# #endregion


# #region Video
def record(sim, video, reset=None):
    """Effect GIF: builds the state before the effect (reset / setup / wait / delay, as a shot), slows the game down to
    timeScale, fires the trigger and takes `frames` render shots in one cocos-sim `do`. Always puts timeScale back to 1."""
    out = {"frames": [], "ms": [], "error": None, "steps": {}}
    mark = [time.time()]

    def lap(name):
        now = time.time()
        out["steps"][name] = round(now - mark[0], 2)
        mark[0] = now

    time_scale = float(video.get("timeScale", DEFAULT_TIME_SCALE))
    count = int(video.get("frames", DEFAULT_VIDEO_FRAMES))
    stem = Path(video["file"]).stem
    try:
        if reset:
            try:
                sim.eval_js(reset)
            except SimError:
                pass
        if video.get("setup"):
            sim.eval_js(video["setup"])
        lap("setup")
        if video.get("wait") and not sim.wait(video["wait"], int(video.get("waitSec", DEFAULT_WAIT_SEC))):
            raise SimError("wait " + video["wait"] + " not met")
        time.sleep(int(video.get("delayMs", DEFAULT_DELAY_MS)) / 1000.0)
        lap("wait")
        trigger = sim.tmp / "video-trigger.js"
        trigger.write_text("cc.director.getScheduler().setTimeScale(%s);\n(function () {\n%s\n})();\nreturn true;"
                           % (time_scale, video["trigger"]), encoding="utf-8")
        shot = "shot --window" if video.get("shot") == "window" else "shot"
        steps = ["eval --file %s" % shlex.quote(trigger.as_posix())]
        steps += ["%s --label %s-f%02d" % (shot, stem, i) for i in range(count)]
        code, text = sim.run("do", *steps, timeout=60 + count * 10)
        start = text.find("[")
        if start < 0:
            raise SimError("do: " + text.strip()[:300])
        for step in json.JSONDecoder().raw_decode(text[start:])[0]:
            if str(step.get("step", "")).startswith("shot"):
                if step.get("path"):
                    out["frames"].append(step["path"])
                    out["ms"].append(int(step.get("ms", 500)))
            elif step.get("error"):
                raise SimError("trigger: " + str(step["error"])[:300])
        if code != 0 or len(out["frames"]) < 2:
            tail = text.strip().splitlines()[-3:]
            raise SimError("recorded %d of %d frames (%s)" % (len(out["frames"]), count, " | ".join(tail)[:300]))
        lap("record")
    except SimError as error:
        out["error"] = str(error)
    finally:
        try:
            sim.eval_js("cc.director.getScheduler().setTimeScale(1); return true;")
        except SimError:
            pass
        if video.get("cleanup"):
            try:
                sim.eval_js(video["cleanup"])
            except SimError as error:
                out["cleanupError"] = str(error)
        lap("cleanup")
    return out


def write_gif(video, rec, screens_dir):
    """Frames -> GIF at game speed (frame time = real ms between shots x timeScale) + a `-slow{N}x` copy."""
    from PIL import Image  # only effect GIFs need Pillow
    time_scale = float(video.get("timeScale", DEFAULT_TIME_SCALE))
    scale = float(video.get("scale", DEFAULT_VIDEO_SCALE))
    crop = video.get("crop")  # [x, y, w, h], image pixels, top-left origin (as diffBox)
    frames = []
    for path in rec["frames"]:
        im = Image.open(path).convert("RGB")
        if crop:
            im = im.crop((int(crop[0]), int(crop[1]), int(crop[0] + crop[2]), int(crop[1] + crop[3])))
        if scale != 1.0:
            im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
        frames.append(im)
    durations = [max(20, int(ms * time_scale)) for ms in rec["ms"]]
    dest = screens_dir / video["file"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    slow = int(video.get("slow", DEFAULT_SLOW))
    slow_path = None
    if slow > 1:
        slow_path = dest.with_name("%s-slow%dx%s" % (dest.stem, slow, dest.suffix))
        frames[0].save(slow_path, save_all=True, append_images=frames[1:], duration=[d * slow for d in durations],
                       loop=0, optimize=True)
    return {"frames": len(frames), "gameSec": round(sum(durations) / 1000.0, 2),
            "slow": slow_path.name if slow_path else None}
# #endregion


# #region Gallery
def write_gallery(catalog, screens_dir, state, feature):
    lines = ["# %s — ảnh màn hình" % catalog.get("title", feature), "",
             "> Sinh bởi skill `dev-mock` (mục Ảnh màn hình), đừng sửa tay: sửa `screens.json` rồi chụp lại.",
             "> Chụp lại: `py -3 .claude/skills/dev-mock/scripts/shoot_screens.py %s` (thêm `--only \"rw4*\"` hoặc"
             " `--update v3` để chụp một phần). Mỗi trạng thái 1 ảnh, chụp lại là ghi đè." % feature, ""]
    groups = catalog.get("groups", {})
    order = list(groups.keys())
    for shot in catalog["shots"]:
        group = Path(shot["file"]).parent.as_posix()
        if group not in order:
            order.append(group)
    for group in order:
        shots = [s for s in catalog["shots"] if Path(s["file"]).parent.as_posix() == group]
        if not shots:
            continue
        lines += ["## " + groups.get(group, group if group != "." else "Chung"), ""]
        for shot in shots:
            st = state.get(shot["file"], {})
            meta = ["`%s`" % shot["file"]]
            if shot.get("update"):
                meta.append("update " + shot["update"])
            if shot.get("manual"):
                meta.append("**chụp tay**")
            if st:
                meta.append("chụp %s · %s · %s" % (st.get("date", "?"), st.get("commit", "?"), st.get("status", "?")))
            else:
                meta.append("chưa chụp")
            lines += ["### " + shot.get("title", Path(shot["file"]).stem), "", " · ".join(meta) + "  ",
                      "Dựng lại: " + shot.get("how", "xem `setup` trong screens.json"), ""]
            if (screens_dir / shot["file"]).exists():
                lines += ["![%s](%s)" % (Path(shot["file"]).stem, Path(shot["file"]).as_posix()), ""]
    videos = catalog.get("videos", [])
    if videos:
        lines += ["## " + groups.get("video", "Video hiệu ứng (GIF)"), "",
                  "> GIF chạy đúng tốc độ trong game; bản `-slow%dx` chậm hơn để xem từng bước." % DEFAULT_SLOW, ""]
        for video in videos:
            st = state.get(video["file"], {})
            meta = ["`%s`" % video["file"]]
            if video.get("update"):
                meta.append("update " + video["update"])
            if st:
                meta.append("quay %s · %s · %s" % (st.get("date", "?"), st.get("commit", "?"), st.get("status", "?")))
                if st.get("gameSec"):
                    meta.append("%s khung, %ss" % (st.get("frames", "?"), st["gameSec"]))
            else:
                meta.append("chưa quay")
            lines += ["### " + video.get("title", Path(video["file"]).stem), "", " · ".join(meta) + "  ",
                      "Dựng lại: " + video.get("how", "xem `setup` / `trigger` trong screens.json"), ""]
            if (screens_dir / video["file"]).exists():
                lines += ["![%s](%s)" % (Path(video["file"]).stem, Path(video["file"]).as_posix()), ""]
                if st.get("slow"):
                    lines += ["Bản chậm: [%s](%s)" % (st["slow"], (Path(video["file"]).parent / st["slow"]).as_posix()), ""]
    (screens_dir / "screens.md").write_text("\n".join(lines), encoding="utf-8")
# #endregion


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Vietnamese titles on a cp1252 console
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("feature", help="docs/modules/<feature> name, or the path of a screens.json")
    ap.add_argument("--only", help="comma list of globs on the image name or path, e.g. \"rw4*,event/*\"")
    ap.add_argument("--update", help="only shots with this update tag, e.g. v3")
    ap.add_argument("--list", action="store_true", help="print the catalog and exit")
    ap.add_argument("--no-video", action="store_true", help="skip the effect GIFs (catalog \"videos\")")
    ap.add_argument("--md-only", action="store_true", help="regenerate screens.md from the images and state, shoot nothing")
    ap.add_argument("--min-pixels", type=int, default=20, help="with a diffBox: changed pixels in the box still reported as same")
    ap.add_argument("--timing", action="store_true", help="print the seconds of each step of every shot")
    ap.add_argument("--restart", action="store_true", help="start a fresh simulator: needed after editing files under src/")
    ap.add_argument("--exe", default="simulator/win32/GameClientJS.exe")
    ap.add_argument("--sim", help="path of cocos_sim.py (default: found under ~/.claude/skills)")
    ap.add_argument("--session", help="cocos-sim session (default: this Claude Code session)")
    ap.add_argument("--tolerance", type=int, default=24, help="per-channel noise ignored by the diff")
    ap.add_argument("--threshold", type=float, default=0.0005,
                    help="changed pixel ratio still reported as same (a moved button is ~0.3%%: keep it small, read the diff)")
    args = ap.parse_args()

    root = find_root(os.getcwd())
    cat_path, catalog = load_catalog(root, args.feature)
    screens_dir = cat_path.parent
    feature = catalog.get("feature", args.feature)
    state_path = screens_dir / STATE_FILE
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    only = [p.strip() for p in args.only.split(",")] if args.only else None
    picked = select(catalog["shots"], only, args.update)
    videos = [] if args.no_video else select(catalog.get("videos", []), only, args.update)
    if videos:
        try:
            import PIL  # noqa: F401
        except ImportError:
            print("Pillow not installed: effect GIFs skipped (py -3 -m pip install pillow)")
            videos = []

    if args.list:
        for shot in picked + videos:
            st = state.get(shot["file"], {})
            kind = "video" if shot in videos else ("manual" if shot.get("manual") else "auto")
            print("%-44s %-4s %-7s %s" % (shot["file"], shot.get("update", ""), kind, st.get("date", "not shot")))
        return 0
    if args.md_only:
        write_gallery(catalog, screens_dir, state, feature)
        print("screens.md regenerated")
        return 0

    auto = [s for s in picked if not s.get("manual")]
    manual = [s for s in picked if s.get("manual")]
    results = {}
    if auto or videos:
        sim = Sim(find_sim(args.sim), root, args.session)
        need_login = any(s.get("needs", "login") == "login" for s in auto + videos)
        started = time.time()
        try:
            prepare_session(sim, args.exe, need_login, (catalog.get("login") or {}).get("userId"), args.restart,
                            catalog.get("reset"), int(catalog.get("settleSec", 12)))
        except SimError as error:
            print("FAILED before shooting: " + str(error))
            return 2
        print("session ready in %.1fs (launch / reuse the simulator, wait for the game, login)" % (time.time() - started))
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        commit = git_commit(root)
        # Diffs run after every capture, not beside them: on a slow machine the PNG decoding (pure Python in cocos-sim)
        # takes the CPU from the game and every capture step gets slower (measured 08/12: 135s parallel vs ~100s).
        pending = []
        for shot in auto:
            cap = capture(sim, shot, catalog.get("reset"))
            if cap["error"] and ("not met" in cap["error"] or "did not answer" in cap["error"]):
                cap = capture(sim, shot, catalog.get("reset"))  # once more: the first screen after login can come before the game settles
                cap["retried"] = True
            timing = ("  [%s]" % " ".join("%s %.1f" % kv for kv in cap["steps"].items())) if args.timing else ""
            print("%-8s %s  %.1fs%s%s%s" % ("shot" if cap["new"] else "failed", shot["file"], sum(cap["steps"].values()), timing,
                                          "  (retried)" if cap.get("retried") else "",
                                          ("  " + cap["error"]) if cap["error"] else ""))
            pending.append((shot, cap))
        print("")
        for shot, cap in pending:
            r = {"date": stamp, "commit": commit}
            if not cap["new"]:
                r.update(status="failed", error=cap["error"])
            else:
                r.update(compare(sim, shot, cap["new"], screens_dir, args.tolerance, args.threshold, args.min_pixels))
            if cap.get("cleanupError"):
                r.setdefault("error", "cleanup: " + cap["cleanupError"])
            results[shot["file"]] = r
            extra = (" %.2f%%" % (r["ratio"] * 100)) if "ratio" in r else ""
            diff_time = ("  diff %.1fs" % r["diffSec"]) if args.timing and "diffSec" in r else ""
            print("%-8s %s%s%s%s" % (r["status"], shot["file"], extra, diff_time, ("  " + r["error"]) if r.get("error") else ""))
        for video in videos:
            rec = record(sim, video, catalog.get("reset"))
            # once more: a long `do` of shots now and then stops midway (shot receiver / agent hiccup, measured 2 of 6 on 11/12)
            if rec["error"] and ("not met" in rec["error"] or "did not answer" in rec["error"] or rec["error"].startswith("recorded")):
                rec = record(sim, video, catalog.get("reset"))
                rec["retried"] = True
            r = {"date": stamp, "commit": commit}
            if rec["error"]:
                r.update(status="failed", error=rec["error"])
            else:
                try:
                    r.update(status="recorded", **write_gif(video, rec, screens_dir))
                except (OSError, ValueError) as error:
                    r.update(status="failed", error="gif: " + str(error))
            results[video["file"]] = r
            timing = ("  [%s]" % " ".join("%s %.1f" % kv for kv in rec["steps"].items())) if args.timing else ""
            info = ("  %d frames, %.2fs game time" % (r["frames"], r["gameSec"])) if r["status"] == "recorded" else ""
            print("%-8s %s%s%s%s%s" % (r["status"], video["file"], info, timing, "  (retried)" if rec.get("retried") else "",
                                         ("  " + r["error"]) if r.get("error") else ""))
        print("total %.1fs (session + shots)" % (time.time() - started))
        for r in results.values():
            r.pop("diffSec", None)
        state.update(results)
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    write_gallery(catalog, screens_dir, state, feature)

    print("\nSummary:", ", ".join("%s %d" % (k, sum(1 for r in results.values() if r["status"] == k))
                                   for k in ("new", "changed", "same", "recorded", "failed")))
    for file, r in results.items():
        if r["status"] == "changed":
            print("  changed %s: diff %s box %s" % (file, r["diff"], r.get("box")))
    for shot in manual:
        print("  manual  %s: %s" % (shot["file"], shot.get("how", "")))
    print("Gallery: " + str(screens_dir / "screens.md"))
    return 1 if any(r["status"] == "failed" for r in results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
