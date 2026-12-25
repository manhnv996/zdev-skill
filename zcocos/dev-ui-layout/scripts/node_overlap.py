"""List the nodes of an open GUI that meet a screen region, hidden ones included, in the running simulator.

Before placing a node in an existing screen (an ad button in an event screen, a badge next to a logo), check what
else sits there: nodes hidden now may show at run time (offer icon, embedded event icons, first-time tips layer).

  py -3 node_overlap.py --gui CrackShellMainGui --rect 395,545,615,632
  py -3 node_overlap.py --gui ColorfulPathMainGui --node btn_Watch        # region = that node (+ its badge if any)

--gui   regexp matched against the _currId of the GUIs shown on the current screen (first match is used)
--rect  x0,y0,x1,y1 in screen px, y from the top (as in a screenshot)
--node  name of a node inside that GUI; its box is the region and its own subtree is left out
Prints "name [x0,y0,x1,y1] HIDDEN dN" per node (HIDDEN = itself or a parent is not visible, dN = depth).
Nodes bigger than a quarter of the screen (backgrounds) are left out. Needs the cocos-sim skill (simulator running).
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

JS = r"""
var GUI_RE = new RegExp(__GUI__);
var RECT = __RECT__;
var NODE_NAME = __NODE__;
function wbox(n) {
    var p = n.getParent();
    if (!p) return null;
    var b = n.getBoundingBox();
    if (b.width <= 0 || b.height <= 0) return null;
    var a = p.convertToWorldSpace(cc.p(b.x, b.y));
    var c = p.convertToWorldSpace(cc.p(b.x + b.width, b.y + b.height));
    var h = cc.winSize.height;
    return [Math.round(Math.min(a.x, c.x)), Math.round(h - Math.max(a.y, c.y)), Math.round(Math.max(a.x, c.x)), Math.round(h - Math.min(a.y, c.y))];
}
function shown(n) {
    for (var q = n; q; q = q.getParent()) if (!q.isVisible()) return false;
    return true;
}
function find(n, name) {
    if (n.getName && n.getName() === name) return n;
    var kids = n.getChildren();
    for (var i = 0; i < kids.length; i++) {
        var r = find(kids[i], name);
        if (r) return r;
    }
    return null;
}
var gui = null;
var ch = ScreenMgr.getCurrScreen().getChildren();
for (var i = 0; i < ch.length; i++) if (ch[i]._isShowing && GUI_RE.test(ch[i]._currId || "")) { gui = ch[i]; break; }
if (!gui) return "no shown GUI matches " + GUI_RE;
var skip = null;
if (NODE_NAME) {
    skip = find(gui, NODE_NAME);
    if (!skip) return "node " + NODE_NAME + " not found";
    RECT = wbox(skip);
    var badge = find(skip.getParent() || skip, "image_Badge");
    var bb = badge ? wbox(badge) : null;
    if (bb) RECT = [Math.min(RECT[0], bb[0]), Math.min(RECT[1], bb[1]), Math.max(RECT[2], bb[2]), Math.max(RECT[3], bb[3])];
}
var area = cc.winSize.width * cc.winSize.height * 0.25;
var out = ["region " + JSON.stringify(RECT)];
// The containers holding the target node are not "other nodes" in its way.
var ancestors = [];
if (skip) for (var q = skip.getParent(); q && q !== gui; q = q.getParent()) ancestors.push(q);
function walk(n, depth) {
    if (n === skip) return;
    var box = wbox(n);
    if (box && ancestors.indexOf(n) < 0 && (box[2] - box[0]) * (box[3] - box[1]) < area
        && box[0] < RECT[2] && box[2] > RECT[0] && box[1] < RECT[3] && box[3] > RECT[1]) {
        out.push((n.getName() || "?") + " " + JSON.stringify(box) + (shown(n) ? "" : " HIDDEN") + " d" + depth);
    }
    var kids = n.getChildren();
    for (var k = 0; k < kids.length; k++) walk(kids[k], depth + 1);
}
walk(gui, 0);
return out.join("\n");
"""


def find_sim(arg):
    if arg:
        return arg
    if os.environ.get("COCOS_SIM"):
        return os.environ["COCOS_SIM"]
    hits = []
    for base in ("skills", "plugins"):
        hits += glob.glob(str(Path.home() / ".claude" / base / "**" / "cocos-sim" / "scripts" / "cocos_sim.py"), recursive=True)
    if not hits:
        raise SystemExit("cocos_sim.py not found: pass --sim or set COCOS_SIM")
    return hits[0]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gui", required=True)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--rect")
    group.add_argument("--node")
    ap.add_argument("--sim")
    args = ap.parse_args()
    rect = "null"
    if args.rect:
        rect = json.dumps([float(v) for v in args.rect.split(",")])
    js = (JS.replace("__GUI__", json.dumps(args.gui)).replace("__RECT__", rect)
          .replace("__NODE__", json.dumps(args.node) if args.node else "null"))
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(js)
        path = f.name
    try:
        res = subprocess.run([sys.executable, find_sim(args.sim), "eval", "--file", path],
                             capture_output=True, text=True, encoding="utf-8")
    finally:
        os.unlink(path)
    if res.returncode != 0:
        raise SystemExit(res.stderr.strip() or res.stdout.strip())
    try:
        print(json.loads(res.stdout)["value"])
    except (ValueError, KeyError):
        print(res.stdout.strip())


if __name__ == "__main__":
    main()
