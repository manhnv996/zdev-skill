"use strict";
/**
 * Soát một file UI theo đúng những gì Cocos Studio vẫn xuất: khung file, thứ tự key, cách viết số,
 * trường dẫn xuất, ảnh có tồn tại, UsedResources, tên node. Lỗi (E) là thứ làm file sai format hoặc hỏng lúc chạy;
 * cảnh báo (W) là thứ nên xem lại.
 */

const fs = require("fs");
const path = require("path");
const L = require("./lossless.js");
const core = require("./core.js");
const ops = require("./ops.js");

// #region Constants
const ROOT_CTYPE_BY_TYPE = { Scene: "SingleNodeObjectData", Node: "SingleNodeObjectData", Layer: "LayerObjectData" };
const MAX_LISTED = 6;
// #endregion

// #region Rules
const checkFrame = (ui, profile, report) => {
    const tree = ui.tree;
    const version = core.str(tree, "Version");
    if (version !== profile.version) report.errors.push("Version " + version + " khác hồ sơ format (" + profile.version + ")");
    const baseName = path.basename(ui.file).replace(/\.json$/i, "");
    if (core.str(tree, "Name") !== baseName) report.errors.push("\"Name\" = " + core.str(tree, "Name") + " khác tên file " + baseName);
    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(core.str(tree, "ID"))) report.errors.push("\"ID\" không phải GUID");
    const type = core.str(tree, "Type");
    const rootType = core.ctypeOf(L.objectData(tree));
    if (ROOT_CTYPE_BY_TYPE[type] !== rootType) report.errors.push("\"Type\" " + type + " không đi với node gốc " + rootType);
    if (L.keys(tree).join(",") !== profile.frameKeyOrder.join(",")) report.errors.push("thứ tự key khung file: " + L.keys(tree).join(", "));
    if (ui.text.indexOf("\r\n") < 0) report.errors.push("xuống dòng không phải CRLF");
    if (ui.text.charCodeAt(0) === 0xfeff) report.errors.push("file có BOM");
    if (/\n$/.test(ui.text)) report.errors.push("thừa dòng trống cuối file");
    if (core.serialize(ui) !== ui.text) report.errors.push("định dạng (thụt lề / khoảng trắng) khác kiểu Cocos Studio ghi");
};

const checkKeyOrder = (node, profile, where, report) => {
    const order = profile.keyOrder[core.ctypeOf(node)];
    if (!order) {
        report.errors.push(where + ": loại node " + core.ctypeOf(node) + " chưa có trong hồ sơ format");
        return;
    }
    let last = -1;
    L.keys(node).forEach((key) => {
        const rank = order.indexOf(key);
        if (rank < 0) report.errors.push(where + ": key lạ \"" + key + "\"");
        else if (rank < last) report.errors.push(where + ": key \"" + key + "\" sai thứ tự");
        else last = rank;
    });
};

const checkNumbers = (node, profile, where, report) => {
    const visit = (name, valueNode) => {
        if (valueNode.type !== "number") return;
        const isInt = /^-?\d+$/.test(valueNode.raw);
        if (profile.intKeySet[name] && !isInt) report.errors.push(where + ": " + name + " phải là số nguyên (đang " + valueNode.raw + ")");
        else if (!profile.intKeySet[name] && !/^-?\d+\.\d{1,4}$/.test(valueNode.raw)) report.errors.push(where + ": " + name + " = " + valueNode.raw + " sai dạng số thực (cần 1–4 chữ số thập phân)");
    };
    node.entries.forEach((entry) => {
        visit(entry[0], entry[1]);
        if (entry[1].type === "object") entry[1].entries.forEach((sub) => visit(entry[0] + "." + sub[0], sub[1]));
    });
};

const checkImages = (node, ctx, where, report) => {
    node.entries.forEach((entry) => {
        const value = entry[1];
        if (value.type !== "object" || !L.get(value, "Path") || !L.get(value, "Type") || entry[0] === "FontResource") return;
        const ref = { type: core.str(value, "Type"), path: core.str(value, "Path"), plist: core.str(value, "Plist") };
        if (ref.type === "Default" || ref.path === "") return;
        const tex = core.textureSize(ref, ctx.uiDir, ctx.resRoot);
        if (!tex) {
            const label = (ref.plist ? ref.plist + "#" : "") + ref.path;
            if (/\.(png|jpg)$/i.test(ref.path)) report.warnings.push(where + ": không thấy ảnh " + label);
            return;
        }
        if (entry[0] !== "FileData" || core.ctypeOf(node) !== "ImageViewObjectData" || L.get(node, "Scale9Width") == null) return;
        const originX = core.num(node, "Scale9OriginX");
        const originY = core.num(node, "Scale9OriginY");
        if (L.get(node, "Scale9Enable")) {
            if (originX + core.num(node, "Scale9Width") > tex.w || originY + core.num(node, "Scale9Height") > tex.h) {
                report.errors.push(where + ": vùng 9-slice vượt ảnh " + tex.w + "x" + tex.h);
            }
        } else {
            if (core.num(node, "Scale9Width") !== tex.w - 2 * originX || core.num(node, "Scale9Height") !== tex.h - 2 * originY) {
                report.warnings.push(where + ": Scale9Width/Height không khớp ảnh " + tex.w + "x" + tex.h + " (ảnh đổi mà trường này chưa cập nhật)");
            }
            if (core.num(node, "Size", "X") !== tex.w || core.num(node, "Size", "Y") !== tex.h) {
                report.info.push(where + ": cỡ node " + core.num(node, "Size", "X") + "x" + core.num(node, "Size", "Y") + " khác cỡ ảnh " + tex.w + "x" + tex.h + " (ảnh bị kéo)");
            }
        }
    });
};

const checkDerived = (ui, profile, report) => {
    const copy = L.parse(ui.text);
    const drift = [];
    L.walkNodes(copy, (node, parent, depth, nodePath) => {
        if (!parent) return;
        const before = L.stringify(node, "\n");
        core.recomputeLayout(profile, node, parent);
        if (L.stringify(node, "\n") !== before) drift.push(nodePath.split("/").pop());
    });
    if (drift.length > 0) report.warnings.push("trường dẫn xuất (PrePosition / PreSize / lề) lệch công thức ở " + drift.length + " node: " + drift.slice(0, MAX_LISTED).join(", ") + (drift.length > MAX_LISTED ? "…" : ""));
};

const checkUsedResources = (ui, report) => {
    const listNode = core.usedResourcesNode(ui.tree);
    const actual = listNode ? listNode.items.map((item) => item.value) : [];
    const needed = core.collectResources(ui.tree);
    const missing = needed.filter((r) => actual.indexOf(r) < 0);
    const extra = actual.filter((r) => needed.indexOf(r) < 0);
    if (missing.length > 0) report.errors.push("UsedResources thiếu: " + missing.join(", "));
    if (extra.length > 0) report.warnings.push("UsedResources thừa: " + extra.join(", "));
    if (!actual.every((r, i) => i === 0 || core.compareResource(actual[i - 1], r) <= 0)) report.warnings.push("UsedResources chưa sắp thứ tự");
};

const checkNames = (ui, report) => {
    const seen = {};
    L.walkNodes(ui.tree, (node, parent) => {
        if (!parent) return;
        const name = core.nameOf(node);
        const allowed = ops.NAME_PREFIX_BY_CTYPE[core.ctypeOf(node)];
        if (allowed && !allowed.some((prefix) => name.indexOf(prefix) === 0)) {
            report.warnings.push("tên \"" + name + "\" không theo tiền tố của " + core.ctypeOf(node).replace("ObjectData", "") + " (" + allowed.join(" / ") + ")");
        }
        seen[name] = (seen[name] || 0) + 1;
    });
    const duplicated = Object.keys(seen).filter((name) => seen[name] > 1);
    if (duplicated.length > 0) report.warnings.push("tên node trùng trong file (code bind theo tên sẽ lẫn): " + duplicated.join(", "));
};

/** Quy ước cấu trúc (references/conventions.md): image_Bg ngoài cùng là ô chứa không ảnh 46×46; node chữ gom theo cụm */
/** LoadingBar không kéo giãn 9-slice được (Cocos Studio và bộ đọc file UI của game đều không hỗ trợ): ảnh khác cỡ node là bị kéo méo */
const checkLoadingBars = (ui, report, assetDir, resRoot) => {
    L.walkNodes(ui.tree, (node) => {
        if (core.ctypeOf(node) !== "LoadingBarObjectData") return;
        const ref = core.readRef(node, "ImageFileData");
        const texture = ref ? core.textureSize(ref, assetDir, resRoot) : null;
        if (!texture) return;
        const width = core.num(node, "Size", "X");
        const height = core.num(node, "Size", "Y");
        if (texture.w === width && texture.h === height) return;
        report.warnings.push(core.nameOf(node) + ": LoadingBar cỡ " + width + "x" + height + " nhưng ảnh " + texture.w + "x" + texture.h + " — LoadingBar không kéo 9-slice được nên ảnh bị kéo méo; dựng ảnh đúng cỡ bằng stretch-image");
    });
};

const checkStructure = (ui, report) => {
    const outer = core.childrenOf(L.objectData(ui.tree)).filter((child) => core.nameOf(child) === "image_Bg")[0];
    if (!outer) return;
    const ref = core.readRef(outer, "FileData");
    const width = core.num(outer, "Size", "X");
    const height = core.num(outer, "Size", "Y");
    if (ref && ref.type !== "Default") {
        report.warnings.push("image_Bg ngoài cùng đang mang ảnh " + (ref.path || ref.plist) + " — quy ước: image_Bg là ô chứa không ảnh, ảnh nền đặt ở node con image_Bg2");
    } else if (width !== 46 || height !== 46) {
        report.warnings.push("image_Bg ngoài cùng cỡ " + width + "x" + height + " — quy ước: giữ cỡ 46x46, cỡ thật đặt ở node con image_Bg2");
    }
    const loose = core.childrenOf(outer).filter((child) => /^Text(BMFont)?ObjectData$/.test(core.ctypeOf(child))).map((child) => core.nameOf(child));
    if (loose.length > 0) report.info.push("node chữ nằm trực tiếp dưới image_Bg: " + loose.join(", ") + " — file mới nên gom theo cụm dưới ô chứa riêng image_Bg{X}");
};
// #endregion

// #region Run
/** @returns {{file, errors: String[], warnings: String[], info: String[]}} */
const checkFile = (file, profile, resRoot) => {
    const report = { file: file, errors: [], warnings: [], info: [] };
    let ui;
    try {
        ui = core.readUi(file);
    } catch (e) {
        report.errors.push(e.message);
        return report;
    }
    const ctx = { uiDir: path.dirname(path.resolve(file)), resRoot: path.resolve(resRoot || "res") };
    checkFrame(ui, profile, report);
    L.walkNodes(ui.tree, (node, parent, depth, nodePath) => {
        const where = nodePath.split("/").pop();
        checkKeyOrder(node, profile, where, report);
        checkNumbers(node, profile, where, report);
        checkImages(node, ctx, where, report);
    });
    checkDerived(ui, profile, report);
    checkUsedResources(ui, report);
    checkNames(ui, report);
    checkStructure(ui, report);
    checkLoadingBars(ui, report, ctx.uiDir, ctx.resRoot);
    return report;
};

const listTargets = (target) => {
    if (fs.statSync(target).isDirectory()) return fs.readdirSync(target).filter((f) => /\.json$/i.test(f)).sort().map((f) => path.join(target, f));
    return [target];
};
// #endregion

module.exports = { checkFile: checkFile, listTargets: listTargets };
