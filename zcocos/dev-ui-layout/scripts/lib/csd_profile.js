"use strict";
/**
 * Học format của file nguồn .csd từ project Cocos Studio thật: thứ tự thuộc tính, thứ tự thẻ con, kiểu giá trị,
 * và những key bản publish luôn có dù file nguồn lược đi. Ghép cặp .csd ↔ .json theo tên file + cây node trùng khít.
 */

const fs = require("fs");
const path = require("path");
const L = require("./lossless.js");
const X = require("./xml.js");
const core = require("./core.js");
const profileLib = require("./profile.js");
const csd = require("./csd.js");

// #region Constants
const MAX_DEPTH = 6;
/** Key bản publish luôn ghi: phải có mặt ở ít nhất tỉ lệ này số node mà file nguồn lược nó */
const ALWAYS_RATIO = 0.98;
/**
 * Thành phần bằng 0 bị file nguồn lược: ngưỡng thấp hơn vì bản publish ghi 0.0 cho cả giá trị rất nhỏ khác 0
 * (file nguồn vẫn ghi "0.0000") — đo trên repo: PrePosition.Y lược 376, vẫn ghi 13; các thẻ không lược đều là 0 / N.
 */
const TRIM_RATIO = 0.9;
// #endregion

// #region Pairing
const listFiles = (root, extension, depth) => {
    const out = [];
    const walk = (dir, level) => {
        if (level > depth || !fs.existsSync(dir)) return;
        fs.readdirSync(dir, { withFileTypes: true }).forEach((entry) => {
            const full = path.join(dir, entry.name);
            if (entry.isDirectory()) {
                if (entry.name.charAt(0) !== ".") walk(full, level + 1);
            } else if (entry.name.toLowerCase().slice(-extension.length) === extension) {
                out.push(full);
            }
        });
    };
    walk(root, 0);
    return out.sort();
};

const csdNodes = (xmlRoot) => {
    const out = [];
    const objectData = X.child(X.child(X.child(xmlRoot, "Content"), "Content"), "ObjectData");
    const visit = (element, nodePath) => {
        const here = nodePath + "/" + X.attr(element, "Name");
        out.push({ path: here, element: element });
        const children = X.child(element, "Children");
        if (children) children.children.forEach((kid) => visit(kid, here));
    };
    if (objectData) visit(objectData, "");
    return out;
};

const jsonNodes = (tree) => {
    const out = [];
    L.walkNodes(tree, (node, parent, depth, nodePath) => out.push({ path: "/" + nodePath, node: node }));
    return out;
};

const readCsd = (file) => {
    try {
        const text = fs.readFileSync(file, "utf8").replace(/^﻿/, "");
        const root = X.parse(text);
        const group = X.child(root, "PropertyGroup");
        return group && X.attr(group, "Version") === csd.CSD_VERSION ? { file: file, text: text, root: root } : null;
    } catch (e) {
        return null;
    }
};

/**
 * Cặp file nguồn ↔ bản publish: cùng tên, cùng ID, cây node trùng tên theo đúng thứ tự.
 * @returns {Array} [{ csd, json, xml, tree, csdText, jsonText, csdNodes, jsonNodes }]
 */
const findPairs = (studioRoot, contentRoot, version) => {
    const jsonByName = {};
    listFiles(contentRoot, ".json", MAX_DEPTH).forEach((file) => {
        const name = path.basename(file).replace(/\.json$/i, "");
        (jsonByName[name] = jsonByName[name] || []).push(file);
    });
    const pairs = [];
    listFiles(studioRoot, ".csd", MAX_DEPTH).forEach((file) => {
        const source = readCsd(file);
        const candidates = jsonByName[path.basename(file).replace(/\.csd$/i, "")];
        if (!source || !candidates) return;
        const sourceNodes = csdNodes(source.root);
        const sourceId = X.attr(X.child(source.root, "PropertyGroup"), "ID");
        candidates.some((jsonFile) => {
            let text;
            let tree;
            try {
                text = fs.readFileSync(jsonFile, "utf8");
                tree = L.parse(text);
            } catch (e) {
                return false;
            }
            if (!L.objectData(tree) || core.str(tree, "Version") !== version || core.str(tree, "ID") !== sourceId) return false;
            const published = jsonNodes(tree);
            if (published.length !== sourceNodes.length || !published.every((n, i) => n.path === sourceNodes[i].path)) return false;
            pairs.push({ csd: file, json: jsonFile, xml: source.root, tree: tree, csdText: source.text, jsonText: text, csdNodes: sourceNodes, jsonNodes: published });
            return true;
        });
    });
    return pairs;
};
// #endregion

// #region Learn
const kindOf = (raw) => {
    if (raw === "True" || raw === "False") return "bool";
    if (/^-?\d+$/.test(raw)) return "int";
    if (/^-?\d+\.\d+([eE][-+]?\d+)?$/.test(raw)) return "float";
    return "string";
};

const mergeKind = (current, next) => {
    if (current == null || current === next) return next;
    if ((current === "int" && next === "float") || (current === "float" && next === "int")) return "float";
    return "string";
};

/**
 * @param {String} studioRoot thư mục chứa các project Cocos Studio (ui_studio)
 * @param {String} contentRoot res/content của client
 * @returns {Object} phần `csd` của hồ sơ format
 */
const buildCsdProfile = (studioRoot, contentRoot, version) => {
    const attrStore = {};
    const elementStore = {};
    const subStore = {};
    const kinds = {};
    let fileCount = 0;
    let nodeCount = 0;

    listFiles(studioRoot, ".csd", MAX_DEPTH).forEach((file) => {
        const source = readCsd(file);
        if (!source) return;
        fileCount++;
        csdNodes(source.root).forEach((entry) => {
            nodeCount++;
            const element = entry.element;
            const ctype = X.attr(element, "ctype");
            profileLib.recordOrder(attrStore[ctype] || (attrStore[ctype] = {}), element.attrs.map((a) => a[0]).filter((name) => name !== "ctype"));
            profileLib.recordOrder(elementStore[ctype] || (elementStore[ctype] = {}), element.children.map((c) => c.tag));
            element.attrs.forEach((a) => { kinds["@" + a[0]] = mergeKind(kinds["@" + a[0]], kindOf(a[1])); });
            element.children.forEach((childElement) => {
                if (childElement.tag === "Children") return;
                profileLib.recordOrder(subStore[childElement.tag] || (subStore[childElement.tag] = {}), childElement.attrs.map((a) => a[0]));
                childElement.attrs.forEach((a) => {
                    const name = "<" + childElement.tag + ">." + a[0];
                    kinds[name] = mergeKind(kinds[name], kindOf(a[1]));
                });
            });
        });
    });

    const toOrders = (store) => {
        const out = {};
        let conflicts = 0;
        Object.keys(store).sort().forEach((key) => {
            const sorted = profileLib.totalOrder(store[key]);
            out[key] = sorted.order;
            conflicts += sorted.conflicts;
        });
        return { orders: out, conflicts: conflicts };
    };
    const attrOrder = toOrders(attrStore);
    const elementOrder = toOrders(elementStore);
    const subAttrOrder = toOrders(subStore);

    // Học từ các cặp file nguồn ↔ bản publish:
    //  - key vô hướng bản publish luôn ghi dù file nguồn lược (vd ButtonText rỗng);
    //  - kiểu của từng key trong bản publish (chuỗi / số / bool / lẫn lộn);
    //  - thành phần của object con mà file nguồn ghi nhưng bản publish lược → giá trị mặc định.
    const pairs = findPairs(studioRoot, contentRoot, version);
    const missing = {};       // ctype → key → { count, values: {} }
    const jsonKinds = {};
    const dropped = {};       // "Tag.part" → { giá trị csd: số lần } khi bản publish không có thành phần đó
    const zeros = {};         // "Tag.part" → { absent, present } trong file nguồn khi bản publish ghi 0
    const noteKind = (name, valueNode) => {
        const kind = valueNode.type === "bool" ? "bool" : valueNode.type;
        if (kind !== "string" && kind !== "number" && kind !== "bool") return;
        jsonKinds[name] = jsonKinds[name] == null || jsonKinds[name] === kind ? kind : "mixed";
    };
    pairs.forEach((pair) => {
        pair.csdNodes.forEach((entry, index) => {
            const node = pair.jsonNodes[index].node;
            const ctype = core.ctypeOf(node);
            node.entries.forEach((item) => {
                const value = item[1];
                noteKind("@" + item[0], value);
                if (value.type === "object") value.entries.forEach((sub) => noteKind("<" + item[0] + ">." + sub[0], sub[1]));
                if (value.type !== "string" || item[0] === "ctype" || X.attr(entry.element, item[0]) !== undefined) return;
                const slot = (missing[ctype] = missing[ctype] || {})[item[0]] = missing[ctype][item[0]] || { count: 0, values: {} };
                slot.count++;
                slot.values[value.value] = true;
            });
            entry.element.children.forEach((childElement) => {
                const published = L.get(node, childElement.tag);
                if (childElement.tag === "Children" || !published || published.type !== "object") return;
                // thành phần bằng 0 trong bản publish: file nguồn có ghi "0.0000" không, hay lược đi
                published.entries.forEach((sub) => {
                    if (sub[1].type !== "number" || sub[1].value !== 0) return;
                    const name = childElement.tag + "." + sub[0];
                    const slot = zeros[name] || (zeros[name] = { absent: 0, present: 0 });
                    slot[X.attr(childElement, sub[0]) === undefined ? "absent" : "present"]++;
                });
                childElement.attrs.forEach((a) => {
                    if (L.get(published, a[0]) !== undefined || (csd.isColorTag(childElement.tag) && a[0] === "A")) return;
                    const name = childElement.tag + "." + a[0];
                    const slot = dropped[name] || (dropped[name] = {});
                    slot[a[1]] = (slot[a[1]] || 0) + 1;
                });
            });
        });
    });
    const subDefaults = {};
    Object.keys(dropped).sort().forEach((name) => {
        const values = Object.keys(dropped[name]);
        const total = values.reduce((sum, v) => sum + dropped[name][v], 0);
        const top = values.sort((a, b) => dropped[name][b] - dropped[name][a])[0];
        if (total >= 20 && dropped[name][top] / total >= ALWAYS_RATIO && /^-?\d+(\.\d+)?$/.test(top)) subDefaults[name] = Number(top);
    });
    const zeroTrimmed = {};
    Object.keys(zeros).sort().forEach((name) => {
        const slot = zeros[name];
        if (slot.absent + slot.present < 20 || slot.absent / (slot.absent + slot.present) < TRIM_RATIO) return;
        const parts = name.split(".");
        (zeroTrimmed[parts[0]] = zeroTrimmed[parts[0]] || []).push(parts[1]);
    });
    const jsonAlways = {};
    Object.keys(missing).forEach((ctype) => Object.keys(missing[ctype]).forEach((key) => {
        const slot = missing[ctype][key];
        const values = Object.keys(slot.values);
        if (values.length !== 1 || slot.count < 20) return;
        (jsonAlways[ctype] = jsonAlways[ctype] || {})[key] = { type: "string", value: values[0] };
    }));

    return {
        version: csd.CSD_VERSION,
        source: { files: fileCount, nodes: nodeCount, pairs: pairs.length, orderConflicts: attrOrder.conflicts + elementOrder.conflicts + subAttrOrder.conflicts, alwaysRatio: ALWAYS_RATIO },
        attrOrder: attrOrder.orders, elementOrder: elementOrder.orders, subAttrOrder: subAttrOrder.orders, kinds: kinds, jsonKinds: jsonKinds,
        jsonAlways: jsonAlways, subDefaults: subDefaults, zeroTrimmed: zeroTrimmed,
    };
};
// #endregion

module.exports = { buildCsdProfile: buildCsdProfile, findPairs: findPairs, csdNodes: csdNodes, jsonNodes: jsonNodes, listFiles: listFiles };
