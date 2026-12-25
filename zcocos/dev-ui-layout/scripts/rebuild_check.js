#!/usr/bin/env node
/**
 * rebuild_check.js — đo phần TẠO file: dựng lại từng file UI thật từ con số 0 rồi so với bản Cocos Studio xuất.
 *
 *   node rebuild_check.js <thư mục feature> [<thư mục feature> ...]
 *
 * Với mỗi file: sinh plan `create` + `add` cho từng node (chỉ đưa vào thông tin người dựng tự đặt: loại node, tên,
 * ảnh, 9-slice, vị trí, cỡ, chữ, màu…), chạy plan vào thư mục tạm, rồi so từng node với file gốc.
 * Phần công cụ phải tự làm đúng: khung file, thứ tự key, cách viết mọi con số, PrePosition, PreSize, 4 lề,
 * Scale9* theo ảnh, UsedResources. Không so ID, Tag, ActionTag (trình soạn sinh ngẫu nhiên).
 * Chạy từ gốc repo.
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const L = require("./lib/lossless.js");
const core = require("./lib/core.js");
const ops = require("./lib/ops.js");

// #region Constants
const DERIVED_KEYS = ["PrePosition", "PreSize", "LeftMargin", "RightMargin", "TopMargin", "BottomMargin"];
const IDENTITY_KEYS = ["Tag", "ActionTag", "Name", "ctype", "Children"];
/** Trường trạng thái trình soạn của ảnh không bật 9-slice: không ảnh hưởng lúc chạy, không so */
const EDITOR_STATE_KEYS = ["Scale9OriginX", "Scale9OriginY", "Scale9Width", "Scale9Height"];
const TEMPLATE_BY_CTYPE = {
    TextObjectData: "label", ButtonObjectData: "button", LoadingBarObjectData: "loadingbar", SpriteObjectData: "sprite",
    TextBMFontObjectData: "bmfont", PanelObjectData: "panel", PageViewObjectData: "pageview",
};
// #endregion

// #region Plan from a real file
const refToImage = (ref) => {
    if (ref.type === "Default") return "default";
    if (ref.type === "PlistSubImage" || ref.type === "MarkedSubImage") return { plist: ref.plist, frame: ref.path };
    return ref.path;
};

const isContainer = (node) => {
    const ref = core.readRef(node, "FileData");
    return !!ref && ref.type === "Default" && !L.get(node, "Scale9Enable");
};

/** op add cho 1 node thật: mẫu theo loại node + mọi key người dựng tự đặt */
const addOpFor = (fileBase, node, parent, profile, ctx) => {
    const ctype = core.ctypeOf(node);
    let template = TEMPLATE_BY_CTYPE[ctype];
    if (ctype === "ImageViewObjectData") template = isContainer(node) ? "container" : "image";
    if (!template) return { unsupported: ctype };
    const op = { file: fileBase, op: "add", parent: core.nameOf(parent), name: core.nameOf(node), template: template, props: {} };
    const templateNode = L.parse(profile.templates[template]);
    let imageKey = ctype === "ButtonObjectData" ? null : core.IMAGE_KEY[ctype];
    if (imageKey && !core.readRef(node, imageKey)) imageKey = null;

    if (imageKey) {
        const ref = core.readRef(node, imageKey);
        op.image = refToImage(ref);
        op.size = [core.num(node, "Size", "X"), core.num(node, "Size", "Y")];
        if (L.get(node, "Scale9Enable")) {
            const tex = core.textureSize(ref, ctx.assetDir, ctx.resRoot);
            if (!tex) return { unsupported: "không còn ảnh " + ref.path };
            const originX = core.num(node, "Scale9OriginX");
            const originY = core.num(node, "Scale9OriginY");
            op.scale9 = { l: originX, t: originY, r: tex.w - originX - core.num(node, "Scale9Width"), b: tex.h - originY - core.num(node, "Scale9Height") };
        } else if (!core.textureSize(ref, ctx.assetDir, ctx.resRoot)) {
            return { unsupported: "không còn ảnh " + ref.path };
        }
    }
    const skip = DERIVED_KEYS.concat(IDENTITY_KEYS);
    if (imageKey) skip.push(imageKey, "Scale9Enable", "Scale9OriginX", "Scale9OriginY", "Scale9Width", "Scale9Height", "Size");
    node.entries.forEach((entry) => {
        if (skip.indexOf(entry[0]) >= 0) return;
        op.props[entry[0]] = L.toPlain(entry[1]);
    });
    // key có trong node mẫu nhưng file gốc không có → gỡ
    L.keys(templateNode).forEach((key) => {
        if (skip.indexOf(key) >= 0 || L.get(node, key) !== undefined) return;
        op.props[key] = null;
    });
    return op;
};

const planFor = (file, profile, ctx) => {
    const source = core.readUi(file);
    const fileBase = path.basename(file).replace(/\.json$/i, "");
    const root = L.objectData(source.tree);
    const planOps = [{ file: fileBase, op: "create", type: core.str(source.tree, "Type"), size: [core.num(root, "Size", "X"), core.num(root, "Size", "Y")] }];
    let unsupported = "";
    L.walkNodes(source.tree, (node, parent) => {
        if (!parent || unsupported !== "") return;
        const op = addOpFor(fileBase, node, parent, profile, ctx);
        if (op.unsupported) unsupported = op.unsupported;
        else planOps.push(op);
    });
    return { source: source, fileBase: fileBase, ops: planOps, unsupported: unsupported };
};
// #endregion

// #region Compare
const comparable = (node) => {
    const isPlainImage = core.ctypeOf(node) === "ImageViewObjectData" && !L.get(node, "Scale9Enable");
    return L.stringify({
        type: "object",
        entries: node.entries.filter((e) => ["Tag", "ActionTag", "Children"].indexOf(e[0]) < 0 && !(isPlainImage && EDITOR_STATE_KEYS.indexOf(e[0]) >= 0)),
    }, "\n");
};

const entryText = (node, key) => {
    const value = L.get(node, key);
    return value ? L.stringify(value, "\n").replace(/\s+/g, " ") : "(không có)";
};
// #endregion

// #region Run
const main = () => {
    const dirs = process.argv.slice(2);
    if (dirs.length === 0) {
        console.log("Dùng: node rebuild_check.js <thư mục feature> [...]");
        return 1;
    }
    const profile = core.loadProfile();
    const work = fs.mkdtempSync(path.join(os.tmpdir(), "ui-layout-rebuild-"));
    const stats = { files: 0, filesSame: 0, nodes: 0, nodesSame: 0, usedSame: 0, frameSame: 0, editorStateSame: 0, plainImages: 0 };
    const skipped = {};
    const mismatchKeys = {};
    const samples = [];

    dirs.forEach((dir) => {
        const uiDir = path.join(work, path.basename(dir));
        const ctx = { assetDir: path.resolve(dir), resRoot: path.resolve("res") };
        fs.readdirSync(dir).filter((f) => /\.json$/i.test(f)).sort().forEach((fileName) => {
            const file = path.join(dir, fileName);
            let built;
            try {
                built = planFor(file, profile, ctx);
            } catch (e) {
                return;      // không phải file UI
            }
            if (core.str(built.source.tree, "Version") !== profile.version) return;
            if (built.unsupported !== "") {
                const reason = /ObjectData$/.test(built.unsupported) ? "có node " + built.unsupported.replace("ObjectData", "") + " (chưa có mẫu)" : built.unsupported;
                skipped[reason] = (skipped[reason] || 0) + 1;
                return;
            }
            // Kiểu làm tròn "đúng nửa" là trạng thái của phiên Cocos Studio đã xuất file, không suy được từ nội dung → dựng theo kiểu của bản gốc
            core.setUnknownTieMode(core.detectTieMode(built.source.tree) === true);
            const result = ops.applyPlan({ uiDir: uiDir, assetDir: ctx.assetDir, resRoot: "res", ops: built.ops }, profile);
            core.setUnknownTieMode(true);
            if (result.errorCount > 0) {
                const reason = "công cụ báo lỗi: " + result.results.filter((r) => r.error)[0].error.slice(0, 70);
                skipped[reason] = (skipped[reason] || 0) + 1;
                return;
            }
            const outTree = L.parse(result.files[0].text);
            stats.files++;
            const original = {};
            const rebuilt = {};
            L.walkNodes(built.source.tree, (node, parent, depth, nodePath) => { original[nodePath] = node; });
            L.walkNodes(outTree, (node, parent, depth, nodePath) => { rebuilt[nodePath] = node; });
            let isFileSame = Object.keys(original).join("|") === Object.keys(rebuilt).join("|");
            Object.keys(original).forEach((nodePath) => {
                const theirs = original[nodePath];
                const mine = rebuilt[nodePath];
                stats.nodes++;
                if (!mine) {
                    isFileSame = false;
                    return;
                }
                if (core.ctypeOf(theirs) === "ImageViewObjectData" && !L.get(theirs, "Scale9Enable")) {
                    stats.plainImages++;
                    if (EDITOR_STATE_KEYS.every((k) => entryText(theirs, k) === entryText(mine, k))) stats.editorStateSame++;
                }
                if (comparable(theirs) === comparable(mine)) {
                    stats.nodesSame++;
                    return;
                }
                isFileSame = false;
                const keys = L.keys(theirs).concat(L.keys(mine)).filter((k, i, arr) => arr.indexOf(k) === i && ["Tag", "ActionTag", "Children"].indexOf(k) < 0);
                const different = keys.filter((k) => entryText(theirs, k) !== entryText(mine, k));
                const orderOnly = different.length === 0;
                (orderOnly ? ["(thứ tự key)"] : different).forEach((k) => { mismatchKeys[k] = (mismatchKeys[k] || 0) + 1; });
                if (samples.length < 14) {
                    samples.push(built.fileBase + ":" + nodePath.split("/").pop() + "  " + (orderOnly ? "thứ tự key khác: " + L.keys(mine).join(",").slice(0, 120) :
                        different.slice(0, 3).map((k) => k + " studio=" + entryText(theirs, k).slice(0, 44) + " công cụ=" + entryText(mine, k).slice(0, 44)).join(" ; ")));
                }
            });
            if (isFileSame) stats.filesSame++;
            const frame = (tree) => L.keys(tree).join(",") + "|" + core.str(tree, "Version") + "|" + core.str(tree, "Name") + "|" + core.str(tree, "Type") + "|" +
                L.stringify(L.get(L.get(L.get(tree, "Content"), "Content"), "Animation"), "\n") + "|" + L.keys(L.get(L.get(tree, "Content"), "Content")).join(",");
            if (frame(outTree) === frame(built.source.tree) || frame(outTree).replace("1.0", "X") === frame(built.source.tree).replace(/0\.9167|1\.0/, "X")) stats.frameSame++;
            if (L.stringify(core.usedResourcesNode(outTree), "\n") === L.stringify(core.usedResourcesNode(built.source.tree), "\n")) stats.usedSame++;
        });
    });
    fs.rmSync(work, { recursive: true, force: true });

    console.log("File dựng lại từ con số 0: " + stats.files);
    console.log("  mọi node giống bản Cocos Studio xuất: " + stats.filesSame + "/" + stats.files + " file");
    console.log("  node giống từng ký tự: " + stats.nodesSame + "/" + stats.nodes);
    console.log("  khung file giống: " + stats.frameSame + "/" + stats.files + " | UsedResources giống hệt: " + stats.usedSame + "/" + stats.files);
    console.log("  (không so ID, Tag, ActionTag; trường Scale9* của ảnh không 9-slice tính riêng: trùng " + stats.editorStateSame + "/" + stats.plainImages + ")");
    console.log("Bỏ qua: " + JSON.stringify(skipped));
    console.log("Key còn lệch: " + JSON.stringify(mismatchKeys));
    samples.forEach((s) => console.log("  " + s));
    return 0;
};

if (require.main === module) process.exitCode = main();
// #endregion
