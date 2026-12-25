"use strict";
/**
 * Các thao tác trên file UI: tạo file mới, chép từ file mẫu, đổi ảnh, chỉnh thuộc tính, thêm node, bỏ node.
 * Mỗi thao tác tự cập nhật các trường Cocos Studio vẫn tự sinh (Size theo ảnh, Scale9*, PrePosition, PreSize, 4 lề).
 * Chạy lại cùng một plan lần hai không đổi gì.
 */

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const L = require("./lossless.js");
const core = require("./core.js");

// #region Constants
const NAME_PREFIX_BY_CTYPE = {
    ImageViewObjectData: ["image_"], LoadingBarObjectData: ["image_"], SpriteObjectData: ["image_", "sprite_"],
    TextObjectData: ["label_", "text_"], TextBMFontObjectData: ["label_"], ButtonObjectData: ["btn_"],
    PanelObjectData: ["panel_"], PageViewObjectData: ["page_"],
};
/** Tỉ lệ Cocos Studio dùng để đặt Scale9Origin lúc node mới nhận ảnh */
const FRESH_ORIGIN_RATIO = 0.33;
/** Loại file → node gốc và cỡ mặc định */
const ROOT_BY_TYPE = {
    Scene: { ctype: "SingleNodeObjectData", size: [1136, 640] },
    Layer: { ctype: "LayerObjectData", size: null },
    Node: { ctype: "SingleNodeObjectData", size: [0, 0] },
};
const FILE_OPS = ["create", "copy"];
// #endregion

// #region Helpers
const pair = (value, label) => {
    if (!Array.isArray(value) || value.length !== 2 || typeof value[0] !== "number" || typeof value[1] !== "number") {
        throw new Error(label + " phải là [số, số]");
    }
    return value;
};

/** "textures/a.png" | "default" | { plist, frame } → { type, path, plist } */
const parseImage = (image) => {
    if (image === "default") return { type: "Default", path: "Default/ImageFile.png", plist: "" };
    if (typeof image === "string") return { type: "Normal", path: image, plist: "" };
    if (image && image.plist && image.frame) return { type: "PlistSubImage", path: image.frame, plist: image.plist };
    throw new Error("image phải là đường dẫn ảnh, \"default\", hoặc { plist, frame }");
};

const hashInt = (seed) => {
    let hash = 0x811c9dc5;
    for (let i = 0; i < seed.length; i++) {
        hash ^= seed.charCodeAt(i);
        hash = Math.imul(hash, 0x01000193);
    }
    return hash | 0;
};

const maxTag = (tree) => {
    let max = 0;
    L.walkNodes(tree, (node) => { max = Math.max(max, core.num(node, "Tag")); });
    return max;
};

/** ActionTag: Cocos Studio dùng số ngẫu nhiên; ở đây băm từ tên để chạy lại ra đúng số cũ */
const actionTagFor = (tree, seed, extraUsed) => {
    const used = Object.assign({}, extraUsed || {});
    L.walkNodes(tree, (node) => { used[core.num(node, "ActionTag")] = true; });
    let tag = hashInt(seed);
    while (tag === 0 || used[tag]) tag = (tag + 1) | 0;
    return tag;
};

/** GUID của file: Cocos Studio sinh ngẫu nhiên; ở đây băm từ tên file để tạo lại ra đúng ID cũ */
const guidFor = (name) => {
    const hex = crypto.createHash("md5").update("dev-ui-layout/" + name).digest("hex");
    return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20, 32)].join("-");
};

const recomputeWithChildren = (ctx, node, parent, notes, isResized) => {
    const skipped = core.recomputeLayout(ctx.profile, node, parent);
    if (skipped !== "") notes.push(core.nameOf(node) + ": " + skipped);
    core.childrenOf(node).forEach((child) => {
        const childSkipped = core.recomputeLayout(ctx.profile, child, node, { isParentResized: !!isResized, notes: notes });
        if (childSkipped !== "") notes.push(core.nameOf(child) + ": " + childSkipped);
    });
};

/** PageView xếp các trang nối nhau: thêm / bớt một trang là vùng đặt con đổi → tính lại mọi trang */
const recomputePages = (ctx, parent) => {
    if (core.ctypeOf(parent) !== "PageViewObjectData") return;
    core.childrenOf(parent).forEach((page) => core.recomputeLayout(ctx.profile, page, parent));
};

const sizeText = (node) => core.num(node, "Size", "X") + "x" + core.num(node, "Size", "Y");

const checkName = (node, notes) => {
    const allowed = NAME_PREFIX_BY_CTYPE[core.ctypeOf(node)];
    const name = core.nameOf(node);
    if (allowed && !allowed.some((prefix) => name.indexOf(prefix) === 0)) {
        notes.push("tên \"" + name + "\" không theo tiền tố quen dùng cho " + core.ctypeOf(node).replace("ObjectData", "") + " (" + allowed.join(" / ") + ")");
    }
};
// #endregion

// #region File
/** File UI mới chỉ có node gốc — đúng khung Cocos Studio xuất */
const newUiTree = (profile, name, type, size) => {
    const root = ROOT_BY_TYPE[type];
    if (!root) throw new Error("type phải là Scene / Layer / Node");
    const rootSize = size || root.size;
    if (!rootSize) throw new Error("file Layer cần \"size\": [rộng, cao]");
    pair(rootSize, "size");
    const head = JSON.stringify({ ID: guidFor(name), Version: profile.version, Name: name });
    return L.parse("{" + head.slice(1, -1) + ",\"Content\":{\"Content\":{\"Animation\":{\"Duration\":0,\"Speed\":1.0,\"Timelines\":[],\"ctype\":\"TimelineActionData\"}," +
        "\"AnimationList\":[],\"ObjectData\":{\"Tag\":" + (100 + Math.abs(hashInt(name)) % 800) + ",\"Size\":{\"X\":" + core.formatFloat(rootSize[0]) + ",\"Y\":" + core.formatFloat(rootSize[1]) + "}," +
        "\"Name\":" + JSON.stringify(type) + ",\"ctype\":\"" + root.ctype + "\"},\"UsedResources\":[],\"ctype\":\"GameFileData\"}},\"Type\":" + JSON.stringify(type) + "}");
};

/** Tạo file trong bộ nhớ; ghi ra đĩa cùng lúc với các file khác ở cuối plan */
const applyFileOp = (ctx, uis, file, op, notes) => {
    if (uis[file] || fs.existsSync(file)) {
        notes.push("file đã có — giữ nguyên");
        return;
    }
    const name = path.basename(file).replace(/\.json$/i, "");
    let tree;
    if (op.op === "create") {
        tree = newUiTree(ctx.profile, name, op.type, op.size);
    } else {
        if (!op.from) throw new Error("copy cần \"from\": đường dẫn file mẫu (tính từ gốc repo)");
        const source = core.readUi(path.resolve(op.from));
        if (core.str(source.tree, "Version") !== ctx.profile.version) throw new Error("File mẫu là Version " + core.str(source.tree, "Version") + ", hồ sơ format là " + ctx.profile.version);
        tree = source.tree;
        core.setKey(tree, "ID", core.stringNode(guidFor(name)), ctx.profile.frameKeyOrder);
        core.setKey(tree, "Name", core.stringNode(name), ctx.profile.frameKeyOrder);
        const dangling = [];
        L.walkNodes(tree, (node) => node.entries.forEach((entry) => {
            const ref = core.readRef(node, entry[0]);
            if (!ref || ref.type !== "Normal" || !/\.(png|jpg)$/i.test(ref.path)) return;
            if (!core.textureSize(ref, ctx.assetDir, ctx.resRoot) && dangling.indexOf(ref.path) < 0) dangling.push(ref.path);
        }));
        if (dangling.length > 0) notes.push("ảnh của file mẫu chưa có ở thư mục mới (" + dangling.length + "): " + dangling.join(", "));
    }
    uis[file] = { file: file, text: "", tree: tree, newline: "\r\n" };
};
// #endregion

// #region Image
/**
 * Đổi ảnh của node và cập nhật các trường đi kèm như Cocos Studio:
 *  - ảnh không 9-slice: Size = cỡ ảnh; Scale9Width/Height = cỡ ảnh - 2 x Scale9Origin (Origin giữ nguyên)
 *  - ảnh 9-slice: Origin = mép trái / trên, Width/Height = vùng giữa; Size giữ nguyên trừ khi chỉ định
 */
const applyImage = (ctx, target, op, notes) => {
    const node = target.node;
    const ctype = core.ctypeOf(node);
    const key = op.key || core.IMAGE_KEY[ctype];
    if (!key) throw new Error(core.nameOf(node) + " (" + ctype + ") không có trường ảnh");
    const ref = parseImage(op.image);
    if (ref.type === "Default") ref.path = core.DEFAULT_IMAGE_PATH[ctype + "." + key] || ref.path;
    const tex = core.textureSize(ref, ctx.assetDir, ctx.resRoot);
    if (!tex) throw new Error("Không đọc được cỡ ảnh " + (ref.plist ? ref.plist + "#" : "") + ref.path + " (ảnh chưa có, hoặc frame không nằm trong plist)");
    core.setObject(ctx.profile, node, key, { Type: ref.type, Path: ref.path, Plist: ref.plist });

    const order = core.nodeOrder(ctx.profile, node);
    const hasScale9Fields = ctype !== "ButtonObjectData" && order.indexOf("Scale9Width") >= 0 && L.get(node, "Scale9Width") != null;
    const wasScale9 = !!L.get(node, "Scale9Enable");
    const before = sizeText(node);
    let isScale9 = false;

    if (hasScale9Fields) {
        if (op.scale9 && typeof op.scale9 === "object") {
            const s = op.scale9;
            const width = tex.w - s.l - s.r;
            const height = tex.h - s.t - s.b;
            if (width <= 0 || height <= 0) throw new Error("9-slice " + [s.l, s.r, s.t, s.b].join("/") + " lớn hơn ảnh " + tex.w + "x" + tex.h);
            core.setScalar(ctx.profile, node, "Scale9Enable", true);
            core.setScalar(ctx.profile, node, "Scale9OriginX", s.l);
            core.setScalar(ctx.profile, node, "Scale9OriginY", s.t);
            core.setScalar(ctx.profile, node, "Scale9Width", width);
            core.setScalar(ctx.profile, node, "Scale9Height", height);
            isScale9 = true;
        } else if (wasScale9 && op.scale9 !== false) {
            throw new Error(core.nameOf(node) + " đang bật 9-slice: ghi \"scale9\": { l, r, t, b } theo ảnh mới, hoặc \"scale9\": false để tắt");
        } else {
            core.setScalar(ctx.profile, node, "Scale9Enable", false);
            let originX = core.num(node, "Scale9OriginX");
            let originY = core.num(node, "Scale9OriginY");
            if (tex.w - 2 * originX <= 0 || tex.h - 2 * originY <= 0) {
                originX = Math.floor(tex.w * FRESH_ORIGIN_RATIO);
                originY = Math.floor(tex.h * FRESH_ORIGIN_RATIO);
                core.setScalar(ctx.profile, node, "Scale9OriginX", originX);
                core.setScalar(ctx.profile, node, "Scale9OriginY", originY);
            }
            core.setScalar(ctx.profile, node, "Scale9Width", tex.w - 2 * originX);
            core.setScalar(ctx.profile, node, "Scale9Height", tex.h - 2 * originY);
        }
    }

    if (Array.isArray(op.size)) {
        core.setObject(ctx.profile, node, "Size", { X: pair(op.size, "size")[0], Y: op.size[1] });
    } else if (op.size !== "keep" && !isScale9 && ctype !== "ButtonObjectData") {
        core.setObject(ctx.profile, node, "Size", { X: tex.w, Y: tex.h });
    }
    const after = sizeText(node);
    if (before !== after) notes.push("cỡ node " + before + " → " + after);
    else if (isScale9 && (core.num(node, "Size", "X") !== tex.w || core.num(node, "Size", "Y") !== tex.h)) notes.push("9-slice: giữ cỡ node " + after + " (ảnh " + tex.w + "x" + tex.h + ")");
    recomputeWithChildren(ctx, node, target.parent, notes, before !== after);
};
// #endregion

// #region Properties
const applyProps = (ctx, target, op, notes) => {
    const node = target.node;
    const profile = ctx.profile;
    let isGeometryChanged = false;
    let isResized = false;
    if (op.position) {
        core.setObject(profile, node, "Position", { X: pair(op.position, "position")[0], Y: op.position[1] });
        isGeometryChanged = true;
    }
    if (op.size && Array.isArray(op.size) && op.image == null) {
        const before = sizeText(node);
        core.setObject(profile, node, "Size", { X: pair(op.size, "size")[0], Y: op.size[1] });
        if (before !== sizeText(node)) {
            notes.push("cỡ node " + before + " → " + sizeText(node));
            isResized = true;
        }
        isGeometryChanged = true;
    }
    if (op.anchor) {
        core.setObject(profile, node, "AnchorPoint", { ScaleX: pair(op.anchor, "anchor")[0], ScaleY: op.anchor[1] });
        isGeometryChanged = true;
    }
    if (op.scale) core.setObject(profile, node, "Scale", { ScaleX: pair(op.scale, "scale")[0], ScaleY: op.scale[1] });
    if (op.visible != null) core.setScalar(profile, node, "VisibleForFrame", !!op.visible);
    if (op.alpha != null) core.setScalar(profile, node, "Alpha", op.alpha);
    if (op.text != null) core.setScalar(profile, node, core.ctypeOf(node) === "ButtonObjectData" ? "ButtonText" : "LabelText", op.text);
    if (op.fontSize != null) core.setScalar(profile, node, "FontSize", op.fontSize);
    if (op.props) {
        Object.keys(op.props).forEach((key) => {
            const value = op.props[key];
            if (value === null) core.removeKey(node, key);
            else if (typeof value === "object") core.setObject(profile, node, key, value);
            else core.setScalar(profile, node, key, value);
        });
        isGeometryChanged = true;
    }
    if (op.rename) core.setScalar(profile, node, "Name", op.rename);
    if (isGeometryChanged) recomputeWithChildren(ctx, node, target.parent, notes, isResized);
};
// #endregion

// #region Add / remove
const cloneNode = (node) => L.parse(L.stringify(node, "\n"));

/** "label_Name" (cùng file) · "FileKhac#label_Name" (cùng thư mục UI) · "res/content/x/File#node" (feature khác, tính từ gốc repo) */
const findLikeSource = (ctx, ui, like) => {
    const parts = like.split("#");
    if (parts.length === 1) return core.findNode(ui.tree, parts[0]).node;
    const fileName = parts[0].replace(/\.json$/i, "") + ".json";
    const file = /[\\/]/.test(parts[0]) ? path.resolve(fileName) : path.join(ctx.uiDir, fileName);
    return core.findNode(core.readUi(file).tree, parts[1]).node;
};

const newNodeFrom = (ctx, ui, op) => {
    if (op.template) {
        const text = ctx.profile.templates[op.template];
        if (!text) throw new Error("Không có node mẫu \"" + op.template + "\" — có: " + Object.keys(ctx.profile.templates).join(", "));
        const fresh = L.parse(text);
        // Node mẫu lấy từ một feature thật nên có thể đang trỏ vào ảnh riêng của feature đó — không để lọt sang file mới
        const sampleImage = core.readRef(fresh, core.IMAGE_KEY[core.ctypeOf(fresh)] || "FileData");
        if (sampleImage && sampleImage.type !== "Default" && op.image === undefined) {
            throw new Error("node mẫu \"" + op.template + "\" đang mang ảnh " + (sampleImage.path || sampleImage.plist) + " của feature mẫu — ghi \"image\" (đường dẫn ảnh, khung trong plist, hoặc \"default\")");
        }
        return fresh;
    }
    if (op.like) {
        const source = cloneNode(findLikeSource(ctx, ui, op.like));
        if (!op.withChildren) core.removeKey(source, "Children");
        return source;
    }
    throw new Error("add cần \"template\" (" + Object.keys(ctx.profile.templates).join(" / ") + ") hoặc \"like\" (node để nhân bản)");
};

/** Cấp Tag / ActionTag mới cho node và mọi node con được nhân bản theo; đổi tên con theo bảng names */
const stampSubtree = (ctx, ui, node, op) => {
    let tag = maxTag(ui.tree);
    const usedAction = {};
    const names = op.names || {};
    const visit = (current, isTop) => {
        if (!isTop && names[core.nameOf(current)]) core.setScalar(ctx.profile, current, "Name", names[core.nameOf(current)]);
        tag++;
        core.setScalar(ctx.profile, current, "Tag", tag);
        const action = actionTagFor(ui.tree, path.basename(ui.file) + "/" + op.name + (isTop ? "" : "/" + core.nameOf(current)), usedAction);
        usedAction[action] = true;
        core.setScalar(ctx.profile, current, "ActionTag", action);
        core.childrenOf(current).forEach((child) => visit(child, false));
    };
    visit(node, true);
};

const applyAdd = (ctx, ui, op, notes) => {
    if (!op.name) throw new Error("add cần \"name\"");
    const parentTarget = core.findNode(ui.tree, op.parent);
    const parent = parentTarget.node;
    const siblings = core.childrenOf(parent);
    let node = siblings.filter((child) => core.nameOf(child) === op.name)[0];
    let isNew = false;
    if (node) {
        notes.push("đã có sẵn — chỉ áp thuộc tính");
    } else {
        node = newNodeFrom(ctx, ui, op);
        if (op.template && op.text === undefined && L.get(node, "LabelText")) notes.push("chưa ghi \"text\" — đang mang chữ của node mẫu: " + core.str(node, "LabelText").slice(0, 30));
        core.setScalar(ctx.profile, node, "Name", op.name);
        stampSubtree(ctx, ui, node, op);
        if (!op.position) core.setObject(ctx.profile, node, "Position", { X: 0, Y: 0 });
        if (!L.get(parent, "Children")) core.setKey(parent, "Children", { type: "array", items: [] }, core.nodeOrder(ctx.profile, parent));
        const list = L.get(parent, "Children").items;
        let index = list.length;
        const anchorName = op.before || op.after;
        if (anchorName) {
            const at = list.findIndex((child) => core.nameOf(child) === anchorName);
            if (at < 0) throw new Error("Không thấy node anh em \"" + anchorName + "\" dưới " + op.parent);
            index = op.before ? at : at + 1;
        }
        list.splice(index, 0, node);
        checkName(node, notes);
        core.childrenOf(node).forEach((child) => checkName(child, notes));
        isNew = true;
    }
    const target = { node: node, parent: parent };
    const own = [];
    if (op.image != null) {
        if (isNew && L.get(node, "Scale9Width") != null && !L.get(node, "Scale9Enable")) {
            // ép đặt lại Origin theo ảnh mới: applyImage sẽ tính floor(0.33 x cỡ ảnh) khi Origin hiện tại không hợp lệ
            core.setScalar(ctx.profile, node, "Scale9OriginX", 1e6);
            core.setScalar(ctx.profile, node, "Scale9OriginY", 1e6);
        }
        applyImage(ctx, target, op, own);
    }
    applyProps(ctx, target, op, own);
    recomputeWithChildren(ctx, node, parent, own);
    recomputePages(ctx, parent);
    own.filter((note) => !(isNew && note.indexOf("cỡ node ") === 0)).forEach((note) => notes.push(note));
};

const applyRemove = (ctx, ui, op, notes) => {
    let target;
    try {
        target = core.findNode(ui.tree, op.node);
    } catch (e) {
        if (/Không thấy node/.test(e.message)) {
            notes.push("không còn node này");
            return;
        }
        throw e;
    }
    if (!target.parent) throw new Error("Không bỏ được node gốc");
    const count = core.childrenOf(target.node).length;
    if (count > 0) notes.push("bỏ cả " + count + " node con trực tiếp");
    const list = L.get(target.parent, "Children").items;
    list.splice(list.indexOf(target.node), 1);
    if (list.length === 0) core.removeKey(target.parent, "Children");
    recomputePages(ctx, target.parent);
};
// #endregion

// #region Plan
const applyOp = (ctx, ui, op) => {
    const notes = [];
    switch (op.op) {
        case "setImage":
            if (op.image == null) throw new Error("setImage cần \"image\"");
            applyImage(ctx, core.findNode(ui.tree, op.node), op, notes);
            applyProps(ctx, core.findNode(ui.tree, op.node), op, notes);
            break;
        case "set":
            applyProps(ctx, core.findNode(ui.tree, op.node), op, notes);
            if (op.rename) checkName(core.findNode(ui.tree, op.rename).node, notes);
            break;
        case "add":
            applyAdd(ctx, ui, op, notes);
            break;
        case "remove":
            applyRemove(ctx, ui, op, notes);
            break;
        default:
            throw new Error("op lạ: " + op.op + " (có: create, copy, setImage, set, add, remove)");
    }
    return notes;
};

/**
 * @param {{uiDir, assetDir, resRoot, ops}} plan assetDir: nơi tìm ảnh "textures/…" (mặc định = uiDir)
 * @returns {{results: Array, files: Array, errorCount: Number}} files: [{ file, text, isChanged, isNew, resources }]
 */
const applyPlan = (plan, profile) => {
    const uiDir = path.resolve(plan.uiDir);
    const ctx = { profile: profile, uiDir: uiDir, assetDir: plan.assetDir ? path.resolve(plan.assetDir) : uiDir, resRoot: path.resolve(plan.resRoot || "res") };
    const uis = {};
    const results = [];
    let errorCount = 0;
    (plan.ops || []).forEach((op, index) => {
        const isFileOp = FILE_OPS.indexOf(op.op) >= 0;
        const label = "#" + (index + 1) + " " + op.op + " " + (op.file || "?") + (isFileOp ? "" : ":" + (op.node || op.name || "?"));
        try {
            if (!op.file) throw new Error("thiếu \"file\"");
            const file = path.join(ctx.uiDir, op.file.replace(/\.json$/i, "") + ".json");
            if (isFileOp) {
                const notes = [];
                const had = !!uis[file] || fs.existsSync(file);
                applyFileOp(ctx, uis, file, op, notes);
                results.push({ label: label, isChanged: !had, notes: notes });
                return;
            }
            if (!uis[file] && !fs.existsSync(file)) throw new Error("Chưa có file " + op.file + ".json — thêm thao tác create / copy trước");
            const ui = uis[file] || (uis[file] = core.readUi(file));
            if (ui.isTieAway === undefined) {
                // File chưa có giá trị đúng nửa nào (kể cả file vừa tạo): theo dạng Cocos Studio publish khi không sửa file
                const tieMode = core.detectTieMode(ui.tree);
                ui.isTieAway = tieMode === null ? core.getUnknownTieMode() : tieMode;
            }
            core.setTieMode(ui.isTieAway);
            const before = core.serialize(ui);
            const notes = applyOp(ctx, ui, op);
            results.push({ label: label, isChanged: core.serialize(ui) !== before, notes: notes });
        } catch (e) {
            errorCount++;
            results.push({ label: label, error: e.message });
        } finally {
            core.setTieMode(false);
        }
    });
    const files = Object.keys(uis).map((file) => {
        const ui = uis[file];
        const resources = core.refreshUsedResources(ui.tree);
        const text = core.serialize(ui);
        return { file: file, text: text, isChanged: text !== ui.text, isNew: ui.text === "", resources: resources };
    });
    return { results: results, files: files, errorCount: errorCount };
};

const writePlanResult = (result) => {
    result.files.filter((f) => f.isChanged).forEach((f) => {
        fs.mkdirSync(path.dirname(f.file), { recursive: true });
        fs.writeFileSync(f.file, f.text, "utf8");
    });
};
// #endregion

module.exports = {
    applyPlan: applyPlan, writePlanResult: writePlanResult, parseImage: parseImage, actionTagFor: actionTagFor, guidFor: guidFor,
    NAME_PREFIX_BY_CTYPE: NAME_PREFIX_BY_CTYPE, ROOT_BY_TYPE: ROOT_BY_TYPE,
};
