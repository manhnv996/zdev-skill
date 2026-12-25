"use strict";
/**
 * Trích "hồ sơ format" từ các file UI thật: thứ tự key của từng loại node, key nào là số nguyên,
 * và node mẫu để nhân bản khi thêm node mới. Cocos Studio đổi version → chạy lại là xong, không sửa tay.
 */

const fs = require("fs");
const path = require("path");
const L = require("./lossless.js");
const core = require("./core.js");

// #region Constants
/** Key phụ thuộc vị trí / trạng thái riêng của node gốc → gỡ khỏi node mẫu */
const TEMPLATE_STRIP = [
    "Children", "PositionPercentXEnabled", "PositionPercentYEnabled", "PercentWidthEnable", "PercentHeightEnable",
    "PercentWidthEnabled", "PercentHeightEnabled", "HorizontalEdge", "VerticalEdge", "StretchWidthEnable", "StretchHeightEnable",
    "RotationSkewX", "RotationSkewY", "VisibleForFrame", "Alpha", "LeftMargin", "RightMargin", "TopMargin", "BottomMargin",
];
const DEFAULT_FONT = "font_default_bold.ttf";
// #endregion

// #region Collect
const listUiFiles = (roots) => {
    const files = [];
    const walk = (dir) => {
        if (!fs.existsSync(dir)) return;
        fs.readdirSync(dir, { withFileTypes: true }).forEach((entry) => {
            const full = path.join(dir, entry.name);
            if (entry.isDirectory()) walk(full);
            else if (/\.json$/i.test(entry.name)) files.push(full);
        });
    };
    roots.forEach((root) => (fs.statSync(root).isDirectory() ? walk(root) : files.push(root)));
    return files.sort();
};

const readUiOrNull = (file) => {
    try {
        const tree = L.parse(fs.readFileSync(file, "utf8"));
        return L.objectData(tree) ? tree : null;
    } catch (e) {
        return null;
    }
};

/** Ghi nhận thứ tự: key a đứng trước key b bao nhiêu lần */
const recordOrder = (store, keys) => {
    keys.forEach((key, i) => {
        const slot = store[key] || (store[key] = { count: 0, rank: 0, before: {} });
        slot.count++;
        slot.rank += keys.length > 1 ? i / (keys.length - 1) : 0;
        for (let j = i + 1; j < keys.length; j++) slot.before[keys[j]] = (slot.before[keys[j]] || 0) + 1;
    });
};

/** Sắp tô-pô theo quan hệ "đứng trước" đã quan sát; hòa thì theo vị trí trung bình */
const totalOrder = (store) => {
    const keys = Object.keys(store);
    const incoming = {};
    keys.forEach((k) => { incoming[k] = 0; });
    let conflicts = 0;
    keys.forEach((a) => Object.keys(store[a].before).forEach((b) => {
        if (store[b] && store[b].before[a]) conflicts++;
        else incoming[b]++;
    }));
    const remaining = keys.slice();
    const order = [];
    const meanRank = (k) => store[k].rank / store[k].count;
    while (remaining.length > 0) {
        const ready = remaining.filter((k) => incoming[k] === 0).sort((a, b) => meanRank(a) - meanRank(b));
        const next = ready.length > 0 ? ready[0] : remaining.slice().sort((a, b) => meanRank(a) - meanRank(b))[0];
        order.push(next);
        remaining.splice(remaining.indexOf(next), 1);
        Object.keys(store[next].before).forEach((b) => { if (!(store[b] && store[b].before[next])) incoming[b]--; });
    }
    return { order: order, conflicts: conflicts / 2 };
};
// #endregion

// #region Templates
const TEMPLATE_PICKERS = {
    image: (node) => core.ctypeOf(node) === "ImageViewObjectData" && core.str(L.get(node, "FileData"), "Type") === "Normal" &&
        !L.get(node, "Scale9Enable") && core.childrenOf(node).length === 0,
    container: (node) => core.ctypeOf(node) === "ImageViewObjectData" && core.str(L.get(node, "FileData"), "Type") === "Default" &&
        !L.get(node, "Scale9Enable") && core.num(node, "Size", "X") === 46 && core.num(node, "Size", "Y") === 46,
    label: (node) => core.ctypeOf(node) === "TextObjectData" && L.get(node, "FontResource") &&
        core.str(L.get(node, "FontResource"), "Path") === DEFAULT_FONT && !L.get(node, "OutlineEnabled") && !L.get(node, "ShadowEnabled"),
    labelOutline: (node) => core.ctypeOf(node) === "TextObjectData" && L.get(node, "FontResource") &&
        core.str(L.get(node, "FontResource"), "Path") === DEFAULT_FONT && !!L.get(node, "OutlineEnabled") && !L.get(node, "ShadowEnabled"),
    button: (node) => core.ctypeOf(node) === "ButtonObjectData" && core.str(L.get(node, "NormalFileData"), "Type") === "Default" &&
        !!L.get(node, "Scale9Enable") && !!L.get(node, "TouchEnable"),
    loadingbar: (node) => core.ctypeOf(node) === "LoadingBarObjectData" && core.childrenOf(node).length === 0,
    sprite: (node) => core.ctypeOf(node) === "SpriteObjectData",
    bmfont: (node) => core.ctypeOf(node) === "TextBMFontObjectData",
    panel: (node) => core.ctypeOf(node) === "PanelObjectData" && !L.get(node, "FileData"),
    pageview: (node) => core.ctypeOf(node) === "PageViewObjectData",
};

/** Chọn node có bộ key phổ biến nhất trong các ứng viên → node mẫu "điển hình" */
const pickTemplates = (trees) => {
    const templates = {};
    Object.keys(TEMPLATE_PICKERS).forEach((kind) => {
        const bySignature = {};
        trees.forEach((tree) => L.walkNodes(tree, (node, parent) => {
            if (!parent || !TEMPLATE_PICKERS[kind](node)) return;
            const stripped = { type: "object", entries: node.entries.filter((e) => TEMPLATE_STRIP.indexOf(e[0]) < 0) };
            const signature = L.keys(stripped).join(",");
            const slot = bySignature[signature] || (bySignature[signature] = { count: 0, node: stripped });
            slot.count++;
        }));
        const best = Object.keys(bySignature).sort((a, b) => bySignature[b].count - bySignature[a].count)[0];
        if (best) templates[kind] = L.stringify(bySignature[best].node, "\n");
    });
    return templates;
};
// #endregion

// #region Build
/**
 * @param {String[]} roots        thư mục chứa file UI để học thứ tự key
 * @param {String[]} templateDirs thư mục feature gần đây để chọn node mẫu
 */
const buildProfile = (roots, templateDirs, version) => {
    const byType = {};
    const subOrders = {};
    const numberKinds = {};      // "Key" hoặc "Key.Sub" → { int, float }
    const subStats = {};         // "Key.Sub" → { present, zero, full } + số object cha
    const subParents = {};
    const frame = {};
    const content = {};
    const versions = {};
    let fileCount = 0;
    let nodeCount = 0;

    const noteNumber = (name, valueNode) => {
        if (valueNode.type !== "number") return;
        const slot = numberKinds[name] || (numberKinds[name] = { int: 0, float: 0 });
        slot[/^-?\d+$/.test(valueNode.raw) ? "int" : "float"]++;
    };

    listUiFiles(roots).forEach((file) => {
        const tree = readUiOrNull(file);
        if (!tree) return;
        const fileVersion = core.str(tree, "Version");
        versions[fileVersion] = (versions[fileVersion] || 0) + 1;
        if (fileVersion !== version) return;
        fileCount++;
        recordOrder(frame, L.keys(tree));
        recordOrder(content, L.keys(L.get(L.get(tree, "Content"), "Content")));
        L.walkNodes(tree, (node) => {
            nodeCount++;
            const store = byType[core.ctypeOf(node)] || (byType[core.ctypeOf(node)] = {});
            recordOrder(store, L.keys(node));
            node.entries.forEach((entry) => {
                noteNumber(entry[0], entry[1]);
                if (entry[1].type !== "object") return;
                recordOrder(subOrders[entry[0]] || (subOrders[entry[0]] = {}), L.keys(entry[1]));
                subParents[entry[0]] = (subParents[entry[0]] || 0) + 1;
                entry[1].entries.forEach((sub) => {
                    const name = entry[0] + "." + sub[0];
                    noteNumber(name, sub[1]);
                    const stat = subStats[name] || (subStats[name] = { present: 0, zero: 0, full: 0 });
                    stat.present++;
                    if (sub[1].type === "number" && sub[1].value === 0) stat.zero++;
                    if (sub[1].type === "number" && sub[1].value === 255) stat.full++;
                });
            });
        });
    });

    const keyOrder = {};
    let conflicts = 0;
    Object.keys(byType).sort().forEach((ctype) => {
        const sorted = totalOrder(byType[ctype]);
        keyOrder[ctype] = sorted.order;
        conflicts += sorted.conflicts;
    });
    const subKeyOrder = {};
    Object.keys(subOrders).sort().forEach((key) => { subKeyOrder[key] = totalOrder(subOrders[key]).order; });

    // Thành phần của object con cũng bị lược khi mang giá trị mặc định: neo = 0, màu = 255.
    // Suy ra: thành phần có lúc vắng mặt và giá trị ứng viên không bao giờ được ghi tường minh.
    const subDefaults = {};
    Object.keys(subStats).sort().forEach((name) => {
        const stat = subStats[name];
        if (stat.present >= subParents[name.split(".")[0]]) return;
        const isColor = /\.[RGBA]$/.test(name);
        // Chỉ kết luận khi có bằng chứng hai phía: màu phải từng được ghi 0 (nên 0 không phải mặc định) và chưa từng ghi 255
        if (isColor && stat.full === 0 && stat.zero > 0) subDefaults[name] = 255;
        else if (!isColor && stat.zero === 0) subDefaults[name] = 0;
    });

    const templateTrees = listUiFiles(templateDirs).map(readUiOrNull).filter((tree) => tree && core.str(tree, "Version") === version);
    return {
        version: version,
        source: { files: fileCount, nodes: nodeCount, versionsSeen: versions, orderConflicts: conflicts, templateFiles: templateTrees.length },
        frameKeyOrder: totalOrder(frame).order,
        contentKeyOrder: totalOrder(content).order,
        keyOrder: keyOrder,
        subKeyOrder: subKeyOrder,
        subDefaults: subDefaults,
        intKeys: Object.keys(numberKinds).filter((k) => numberKinds[k].float === 0).sort(),
        templates: pickTemplates(templateTrees),
    };
};
// #endregion

module.exports = {
    buildProfile: buildProfile, listUiFiles: listUiFiles, readUiOrNull: readUiOrNull, TEMPLATE_STRIP: TEMPLATE_STRIP,
    recordOrder: recordOrder, totalOrder: totalOrder,
};
