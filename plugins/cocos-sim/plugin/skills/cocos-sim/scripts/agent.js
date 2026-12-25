// cocos-sim in-game agent. Loaded by the generated entry.js before the game's main.js.
// ES5 only: the simulator's SpiderMonkey predates template strings and many ES6 forms.
// Transport: file drop in __COCOS_SIM__.ipc — the CLI writes req.json, the agent answers res.json.
(function () {
    var IPC = __COCOS_SIM__.ipc;
    var REQ = IPC + "req.json", RES = IPC + "res.json";
    var fu = jsb.fileUtils;
    var polls = [];                       // async answers still open: { id, poll() -> result | null }
    var keep = [];                        // RenderTextures held until their pixels are read back
    var sending = [];                     // screenshot uploads in flight, kept alive until done
    var raw = { seq: 0, log: [] };        // every touch the dispatcher saw, before anyone could swallow it
    var witness = { seq: 0, log: [] };    // game handlers that ran for a touch: { kind, path }
    var witnessOn = false;

    // ---------- describing nodes ----------
    function cls(n) {
        var d = "";
        try { d = n.getDescription ? String(n.getDescription()) : ""; } catch (e) {}
        if (d.charAt(0) === "<") d = d.slice(1).split(/[ |>]/)[0];
        return d || "Node";
    }
    function textOf(n) {
        try {
            if (n.getString) return String(n.getString());
            if (n.getTitleText) return String(n.getTitleText());
        } catch (e) {}
        return undefined;
    }
    function hiddenBy(n) {
        for (var p = n; p; p = p.getParent()) if (!p.isVisible()) return p;
        return null;
    }
    function center(n) {
        var cs = n.getContentSize();
        var w = n.convertToWorldSpace(cc.p(cs.width / 2, cs.height / 2));
        return { x: Math.round(w.x), y: Math.round(w.y) };
    }
    function box(n) {   // world-space bounding box of the node's content
        var cs = n.getContentSize();
        var a = n.convertToWorldSpace(cc.p(0, 0)), b = n.convertToWorldSpace(cc.p(cs.width, cs.height));
        var x = Math.min(a.x, b.x), y = Math.min(a.y, b.y);
        return { x: x, y: y, w: Math.abs(b.x - a.x), h: Math.abs(b.y - a.y) };
    }
    function indexName(n) {
        return "#" + (n.getParent() ? n.getParent().getChildren().indexOf(n) : 0);
    }
    function pathOf(n) {
        var parts = [];
        for (var p = n; p && p.getParent(); p = p.getParent()) parts.unshift(p.getName() || indexName(p));
        return "/" + parts.join("/");
    }
    function describe(n) {
        var o = { path: pathOf(n), name: n.getName() || undefined, cls: cls(n), visible: !hiddenBy(n), center: center(n) };
        var t = textOf(n);
        if (t !== undefined && t !== "") o.text = t;
        return o;
    }
    function summ(v, depth, seen) {
        if (v === null || v === undefined || typeof v === "number" || typeof v === "boolean") return v;
        if (typeof v === "string") return v.length > 2000 ? v.slice(0, 2000) + "…" : v;
        if (typeof v === "function") return "[Function " + (v.name || "anonymous") + "]";
        if (v instanceof cc.Node) return { node: describe(v) };
        if (depth <= 0) return Array.isArray(v) ? "[Array(" + v.length + ")]" : "[Object]";
        seen = seen || [];
        if (seen.indexOf(v) >= 0) return "[Circular]";
        seen.push(v);
        var out, i, k, n = 0;
        if (Array.isArray(v)) {
            out = [];
            for (i = 0; i < v.length && i < 50; i++) out.push(summ(v[i], depth - 1, seen));
            if (v.length > 50) out.push("… " + (v.length - 50) + " more");
            return out;
        }
        out = {};
        for (k in v) {
            if (n++ >= 50) { out["…"] = "more keys"; break; }
            try { out[k] = summ(v[k], depth - 1, seen); } catch (e) { out[k] = "[throws]"; }
        }
        return out;
    }

    // ---------- finding nodes ----------
    function walk(root, fn) {   // pre-order, children in draw order; fn returning false skips the subtree
        if (fn(root) === false) return;
        var ch = root.getChildren();
        for (var i = 0; i < ch.length; i++) walk(ch[i], fn);
    }
    function matches(n, sel) {
        if (sel.name !== undefined && n.getName() !== sel.name) return false;
        if (sel.cls !== undefined && cls(n) !== sel.cls) return false;
        if (sel.text !== undefined && textOf(n) !== sel.text) return false;
        if (sel.textContains !== undefined) {
            var t = textOf(n);
            if (t === undefined || t.indexOf(sel.textContains) < 0) return false;
        }
        if (sel.visible && hiddenBy(n)) return false;
        return true;
    }
    function find(sel) {
        var scene = cc.director.getRunningScene();
        if (!scene) return [];
        var root = scene;
        if (sel.under !== undefined) {
            var anc = find({ name: sel.under });
            if (!anc.length) return [];
            root = anc[0];
        }
        var found = [];
        walk(root, function (n) { if (n !== root && matches(n, sel)) found.push(n); });
        return found;
    }
    function noMatch(sel) {   // say why, and what is close, instead of a bare "not found"
        var msg = "nothing matches " + JSON.stringify(sel);
        if (sel.visible) {
            var any = find({ name: sel.name, cls: sel.cls, text: sel.text, textContains: sel.textContains, under: sel.under });
            if (any.length) return msg + "; it exists but '" + pathOf(any[0]) + "' is hidden by '" + pathOf(hiddenBy(any[0])) + "' (--force to aim anyway)";
        }
        var q = String(sel.name || sel.text || sel.textContains || "").toLowerCase(), close = [];
        if (q && cc.director.getRunningScene()) {
            walk(cc.director.getRunningScene(), function (n) {
                var nm = (n.getName() || "").toLowerCase(), t = (textOf(n) || "").toLowerCase();
                if ((nm && nm.indexOf(q) >= 0) || (t && t.indexOf(q) >= 0)) close.push(describe(n));
            });
        }
        return msg + (close.length ? ". Close: " + JSON.stringify(close.slice(0, 5)) : "");
    }
    function pick(sel, nth) {
        var hits = find(sel);
        if (!hits.length) throw new Error(noMatch(sel));
        if (hits.length > 1 && nth === undefined) {
            var ds = [];
            for (var j = 0; j < hits.length && j < 10; j++) ds.push(describe(hits[j]));
            throw new Error(hits.length + " nodes match; pass --nth. " + JSON.stringify(ds));
        }
        var n = hits[nth || 0];
        if (!n) throw new Error("--nth " + nth + " out of range, " + hits.length + " match");
        return n;
    }
    function tree(rootName, maxDepth, maxLines) {
        var scene = cc.director.getRunningScene();
        if (!scene) return "(no running scene)";
        var root = rootName ? pick({ name: rootName }, 0) : scene;
        var lines = [], cut = 0;
        (function rec(n, d) {
            if (lines.length >= maxLines) { cut++; return; }
            var c = center(n), t = textOf(n);
            lines.push(new Array(d + 1).join("  ") + (n.getName() || indexName(n)) + " [" + cls(n) + "]" +
                (t ? ' "' + t + '"' : "") + " @" + c.x + "," + c.y + (n.isVisible() ? "" : " hidden"));
            var ch = n.getChildren();
            if (d >= maxDepth) { if (ch.length) lines[lines.length - 1] += " (+" + ch.length + " children)"; return; }
            for (var i = 0; i < ch.length; i++) rec(ch[i], d + 1);
        })(root, 0);
        if (cut) lines.push("… " + cut + " more nodes cut (raise --max-lines or narrow with --root)");
        return lines.join("\n");
    }
    function above(x, y) {   // what is drawn over a point, topmost first
        var hits = [], scene = cc.director.getRunningScene();
        walk(scene, function (n) {
            if (!n.isVisible()) return false;
            if (n === scene) return;
            var b = box(n);
            if (b.w > 0 && b.h > 0 && x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h) {
                var o = { path: pathOf(n), cls: cls(n) };
                if (n.isTouchEnabled) o.touchEnabled = n.isTouchEnabled();
                hits.push(o);
            }
        });
        return hits.reverse().slice(0, 6);
    }

    // World (design) point -> GLFW client pixel, top-left origin. The window is frame size x zoom, so this
    // needs no window query and stays valid while the window is minimized.
    function toWindow(x, y) {
        var v = cc.view || cc.director.getOpenGLView();
        var vp = v.getViewPortRect(), fs = v.getFrameSize(), z = v.getFrameZoomFactor ? v.getFrameZoomFactor() : 1;
        return { x: Math.round((vp.x + x * v.getScaleX()) * z), y: Math.round((fs.height - vp.y - y * v.getScaleY()) * z),
                 w: Math.round(fs.width * z), h: Math.round(fs.height * z) };
    }

    // ---------- touch witness ----------
    function note(list, item) {
        item.seq = ++list.seq;
        list.log.push(item);
        if (list.log.length > 64) list.log.shift();
    }
    function safePath(n) { try { return pathOf(n); } catch (e) { return "(released node)"; } }
    function installWitness() {
        if (witnessOn) return;
        witnessOn = true;
        function rawNote(phase) {
            return function (t) {
                var p = t.getLocation();
                note(raw, { phase: phase, x: Math.round(p.x), y: Math.round(p.y) });
                return true;
            };
        }
        // First in line for every touch; never swallows, so the game sees exactly what it would have.
        cc.eventManager.addListener(cc.EventListener.create({
            event: cc.EventListener.TOUCH_ONE_BY_ONE, swallowTouches: false,
            onTouchBegan: rawNote("began"), onTouchEnded: rawNote("ended"), onTouchCancelled: rawNote("cancelled")
        }), -1000000000);

        // ccui widgets: the callbacks a game registers are what "handled the tap" means.
        function wrapRegistration(proto, key, kind, counts) {
            var orig = proto && proto[key];
            if (typeof orig !== "function") return;
            proto[key] = function (cb, target) {
                var owner = this;
                if (typeof cb === "function") {
                    var inner = cb;
                    cb = function () {
                        if (counts(arguments)) note(witness, { kind: kind, path: safePath(owner) });
                        return inner.apply(this, arguments);
                    };
                }
                return orig.apply(this, [cb].concat(Array.prototype.slice.call(arguments, 1)));
            };
        }
        if (typeof ccui !== "undefined" && ccui.Widget) {
            var ended = ccui.Widget.TOUCH_ENDED === undefined ? 2 : ccui.Widget.TOUCH_ENDED;
            wrapRegistration(ccui.Widget.prototype, "addClickEventListener", "click", function () { return true; });
            wrapRegistration(ccui.Widget.prototype, "addTouchEventListener", "touchEnded", function (a) { return a[1] === ended; });
        }
        // eventManager listeners: owner is the node a listener is attached to.
        function wrapListener(l, node) {
            if (!l || l.__cocosSim) return;
            l.__cocosSim = true;
            var owner = node ? function () { return safePath(node); } : function () { return "(fixed-priority listener)"; };
            [["onTouchBegan", "touchBegan", true], ["onTouchEnded", "touchEnded"], ["onTouchesEnded", "touchesEnded"]].forEach(function (k) {
                var f = l[k[0]];
                if (typeof f !== "function") return;
                l[k[0]] = function () {
                    var r = f.apply(this, arguments);
                    if (!k[2] || r === true) note(witness, { kind: k[1], path: owner() });
                    return r;
                };
            });
        }
        var em = cc.eventManager, sg = em.addEventListenerWithSceneGraphPriority, fp = em.addEventListenerWithFixedPriority;
        em.addEventListenerWithSceneGraphPriority = function (l, node) { wrapListener(l, node); return sg.call(this, l, node); };
        em.addEventListenerWithFixedPriority = function (l, prio) { wrapListener(l, null); return fp.call(this, l, prio); };
    }
    // After jsb.js and the game's jsList load, before onStart builds the first scene.
    var prepare = cc.game.prepare;
    cc.game.prepare = function (cb) {
        return prepare.call(this, function () { installWitness(); if (cb) cb.apply(this, arguments); });
    };

    function verdict(req) {   // what became of the touch the CLI just posted
        var t0 = Date.now();
        return function () {
            var mine = [], i, done = false;
            for (i = 0; i < raw.log.length; i++) if (raw.log[i].seq > req.rawMark) mine.push(raw.log[i]);
            for (i = 0; i < mine.length; i++) if (mine[i].phase !== "began") done = true;
            if (!done && Date.now() - t0 < (req.timeoutMs || 1500)) return null;
            var owners = [];
            for (i = 0; i < witness.log.length; i++) {
                var w = witness.log[i];
                if (w.seq > req.witnessMark && owners.indexOf(w.path) < 0) owners.push(w.path);
            }
            var r = { delivered: mine.length > 0, owners: owners };
            if (mine.length) r.landed = { x: mine[0].x, y: mine[0].y };
            if (req.target) {
                r.owned = false;
                for (i = 0; i < owners.length; i++) {
                    var o = owners[i], t = req.target;
                    if (o === t || t.indexOf(o + "/") === 0 || o.indexOf(t + "/") === 0) r.owned = true;
                }
            }
            if (!owners.length && r.landed) r.above = above(r.landed.x, r.landed.y);
            if (!witnessOn) r.note = "touch witness not installed (game never called cc.game.prepare); owners unknown";
            return r;
        };
    }

    // ---------- screenshots ----------
    function shot(req, done) {
        var scene = cc.director.getRunningScene();
        var size = cc.director.getWinSize(), px = cc.director.getWinSizeInPixels();
        var area = { x: 0, y: 0, w: size.width, h: size.height };
        if (req.sel) {
            var b = box(pick(req.sel, req.nth));
            var x0 = Math.max(0, Math.floor(b.x)), y0 = Math.max(0, Math.floor(b.y));
            area = { x: x0, y: y0, w: Math.min(size.width, Math.ceil(b.x + b.w)) - x0, h: Math.min(size.height, Math.ceil(b.y + b.h)) - y0 };
            if (area.w <= 0 || area.h <= 0) throw new Error("that node is off screen");
        }
        var rt = new cc.RenderTexture(area.w, area.h, cc.Texture2D.PIXEL_FORMAT_RGBA8888, gl.DEPTH24_STENCIL8_OES);
        if (req.sel) {
            rt.setKeepMatrix(true);
            rt.setVirtualViewport(cc.p(area.x, area.y), cc.rect(0, 0, size.width, size.height), cc.rect(0, 0, px.width, px.height));
        }
        rt.beginWithClear(0, 0, 0, 1);   // opaque, like the screen
        scene.visit();
        rt.end();
        scene.setVisible(false); scene.setVisible(true);   // re-dirty transforms after the off-screen pass
        keep.push(rt);
        // Read the pixels back here (~8 ms) and let the CLI encode the PNG. `rt.saveToFile` encodes on
        // this thread and froze the game for the whole encode (measured: worst frame 301-347 ms vs 33).
        // The RT is only drawn once the renderer runs, so read it right after the frame's draw.
        var l = cc.eventManager.addCustomListener(cc.Director.EVENT_AFTER_DRAW, function () {
            cc.eventManager.removeListener(l);
            keep.splice(keep.indexOf(rt), 1);
            try {
                var tex = rt.getSprite().getTexture();
                var w = tex.getPixelsWide(), h = tex.getPixelsHigh();
                // Raw ids on purpose: jsb's bindFramebuffer/deleteFramebuffer wrappers mishandle the
                // objects createFramebuffer returns (wrong field name, and a `bufer` typo).
                var fb = gl._createFramebuffer();
                gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
                gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex.getName(), 0);
                var pixels = new Uint8Array(w * h * 4);
                gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, pixels);  // rows bottom-up
                gl.bindFramebuffer(gl.FRAMEBUFFER, 0);
                gl._deleteFramebuffer(fb);
                // To the CLI's local HTTP receiver; the upload runs off this thread.
                var x = new XMLHttpRequest();
                sending.push(x);
                x.onreadystatechange = function () {
                    if (x.readyState === 4) sending.splice(sending.indexOf(x), 1);
                };
                x.open("POST", req.url);
                x.send(pixels);
                done({ w: w, h: h, area: area });
            } catch (e) {
                done({ error: "screenshot readback failed: " + e });
            }
        });
    }

    // ---------- request handling ----------
    function handle(req, done) {
        switch (req.op) {
            case "ping":
                var s = cc.director.getRunningScene();
                return done({ scene: !!s, frame: cc.director.getTotalFrames(), witness: witnessOn });
            case "eval":
                var fn;
                try { fn = new Function("return (" + req.src + "\n);"); }
                catch (e) { fn = new Function(req.src); }
                return done({ value: summ(fn.call(null), req.depth || 3) });
            case "tree":
                return done({ tree: tree(req.root, req.depth || 4, req.maxLines || 200) });
            case "find":
                var all = find(req.sel), list = [];
                for (var i = 0; i < all.length && i < 50; i++) list.push(describe(all[i]));
                return done({ count: all.length, nodes: list });
            case "target":   // where to touch, plus marks so the verdict counts only what follows
                var p, node;
                if (req.sel) { node = describe(pick(req.sel, req.nth)); p = node.center; } else p = req.at;
                var out = { at: p, win: toWindow(p.x, p.y), node: node, rawMark: raw.seq, witnessMark: witness.seq };
                if (req.to) out.toWin = toWindow(req.to.x, req.to.y);
                return done(out);
            case "verdict":
                return polls.push({ id: req.id, poll: verdict(req) });
            case "wait":
                var t0 = Date.now();
                return polls.push({ id: req.id, poll: function () {
                    var hit = find(req.sel);
                    if (req.gone ? !hit.length : hit.length) return { met: true, waitedMs: Date.now() - t0, match: hit.length ? describe(hit[0]) : undefined };
                    if (Date.now() - t0 >= req.timeoutMs) return { met: false, waitedMs: Date.now() - t0, found: hit.length };
                    return null;
                } });
            case "settext":  // straight into a TextField / EditBox / label, no keyboard involved
                var tn = pick(req.sel, req.nth);
                if (tn.setString) tn.setString(req.text);
                else if (tn.setText) tn.setText(req.text);
                else throw new Error(cls(tn) + " has no setString/setText");
                return done({ node: describe(tn) });
            case "shot":
                return shot(req, done);
        }
        throw new Error("unknown op " + req.op);
    }
    function reply(id, body) {
        body.id = id;
        var s;
        try { s = JSON.stringify(body); } catch (e) { s = JSON.stringify({ id: id, error: "unserializable result: " + e }); }
        fu.writeStringToFile(s, RES);
    }
    function fail(id, e) { reply(id, { error: String(e), stack: e && e.stack ? String(e.stack) : undefined }); }
    function tick() {
        for (var i = polls.length - 1; i >= 0; i--) {
            var r;
            try { r = polls[i].poll(); } catch (e) { r = { error: String(e) }; }
            if (r) { reply(polls[i].id, r); polls.splice(i, 1); }
        }
        if (!fu.isFileExist(REQ)) return;
        var rawReq = fu.getStringFromFile(REQ);
        fu.removeFile(REQ);
        var req;
        try { req = JSON.parse(rawReq); } catch (e) { return; }
        if (!witnessOn && cc.EventListener && cc.EventListener.create) installWitness();   // game skipped prepare
        try { handle(req, function (body) { reply(req.id, body); }); }
        catch (e) { fail(req.id, e); }
    }

    var holder = {};   // scheduler target, kept alive by this closure; interval 0 = every frame
    cc.director.getScheduler().schedule(tick, holder, 0, cc.REPEAT_FOREVER || 4294967294, 0, false, "cocos-sim-agent");
    fu.writeStringToFile(JSON.stringify({ ready: Date.now() }), IPC + "ready.json");
})();
