#!/usr/bin/env node
/**
 * csd_check.js — đo bộ chuyển .csd ↔ .json trên các cặp file thật.
 *
 *   node csd_check.js <ui_studio> <res/content> [--only <chuỗi trong đường dẫn>]
 *
 * Với mỗi cặp (file nguồn Cocos Studio, bản publish) trùng khít cây node:
 *   A. Publish:  csdToJson(file nguồn)  so với  bản publish thật.
 *   B. Dựng nguồn: jsonToCsd(bản publish)  so với  file nguồn thật.
 *   C. Khứ hồi:  csdToJson(jsonToCsd(bản publish))  phải ra đúng bản publish — điều kiện để "export lại không sinh diff".
 *   D. Đồng bộ:  jsonToCsd(bản publish) + trạng thái trình soạn lấy từ file nguồn cũ  so với  file nguồn thật — việc lệnh to-studio làm.
 *   E. Làm tròn: trường tự tính của bản publish so với số ghi trong file nguồn, theo kiểu của từng file — kiểm quy tắc
 *      "không sửa trong phiên → chép số file nguồn; sửa + lưu → tính lại, đúng nửa về số chẵn".
 * Và với mỗi file project .ccs: gỡ 1/3 số file đã đăng ký rồi đăng ký lại, phải ra đúng file gốc.
 * Chạy từ gốc repo. Chạy lại sau mỗi lần đổi quy tắc chuyển hoặc học lại hồ sơ.
 */
"use strict";

const path = require("path");
const L = require("./lib/lossless.js");
const X = require("./lib/xml.js");
const core = require("./lib/core.js");
const csd = require("./lib/csd.js");
const csdProfile = require("./lib/csd_profile.js");
const studio = require("./lib/studio.js");

// #region Helpers
/** Trạng thái riêng của trình soạn, không có trong bản publish nên không dựng lại được */
const EDITOR_ONLY = ["Visible", "CanEdit", "CustomSizeEnabled"];

const ownJson = (node) => L.stringify({ type: "object", entries: node.entries.filter((e) => e[0] !== "Children") }, "\n");

const ownCsd = (element, isDropEditorState) => {
    const attrs = element.attrs.filter((a) => !(isDropEditorState && EDITOR_ONLY.indexOf(a[0]) >= 0));
    const kids = element.children.filter((c) => c.tag !== "Children");
    return X.stringify({ tag: element.tag, attrs: attrs, children: kids }, "\n");
};

const diffKeys = (mapA, mapB) => Object.keys(mapA).concat(Object.keys(mapB)).filter((k, i, arr) => arr.indexOf(k) === i).filter((k) => mapA[k] !== mapB[k]);

const jsonMap = (node) => {
    const map = {};
    node.entries.forEach((e) => { if (e[0] !== "Children") map[e[0]] = L.stringify(e[1], "\n").replace(/\s+/g, " "); });
    map["(thứ tự key)"] = L.keys(node).filter((k) => k !== "Children").join(",");
    return map;
};

const csdMap = (element) => {
    const map = {};
    element.attrs.forEach((a) => { map["@" + a[0]] = a[1]; });
    element.children.forEach((c) => { if (c.tag !== "Children") map["<" + c.tag + ">"] = c.attrs.map((a) => a.join("=")).join(" "); });
    map["(thứ tự thuộc tính)"] = element.attrs.map((a) => a[0]).filter((n) => EDITOR_ONLY.indexOf(n) < 0).join(",");
    map["(thứ tự thẻ con)"] = element.children.map((c) => c.tag).join(",");
    return map;
};
// #endregion

// #region Project files
/** Gỡ 1/3 số file đã đăng ký khỏi từng file project .ccs rồi đăng ký lại bằng registerFile — phải ra đúng file gốc */
const checkProjects = (studioRoot) => {
    const fs = require("fs");
    const stat = { files: 0, same: 0, entries: 0, samples: [] };
    fs.readdirSync(studioRoot).forEach((dirName) => {
        const projectDir = path.join(studioRoot, dirName);
        if (!fs.statSync(projectDir).isDirectory()) return;
        fs.readdirSync(projectDir).filter((name) => /\.ccs$/i.test(name)).forEach((name) => {
            const text = fs.readFileSync(path.join(projectDir, name), "utf8");
            const root = X.parse(text);
            const removed = [];
            let counter = 0;
            const visit = (folder, prefix) => {
                folder.children = folder.children.filter((child) => {
                    if (child.tag === "Folder") {
                        visit(child, prefix + X.decode(X.attr(child, "Name")) + "/");
                        return child.children.length > 0;
                    }
                    if (["Project", "Image", "Fnt", "TTF"].indexOf(child.tag) < 0 || counter++ % 3 !== 0) return true;
                    removed.push({ path: prefix + X.decode(X.attr(child, "Name")), type: X.attr(child, "Type") });
                    return false;
                });
            };
            visit(studio.rootFolderOf(root), "");
            removed.forEach((item) => studio.registerFile(root, item.path, item.type));
            stat.files++;
            stat.entries += removed.length;
            const back = X.stringify(root, "\r\n");
            if (back === text) stat.same++;
            else if (stat.samples.length < 5) {
                const a = text.split("\r\n");
                const b = back.split("\r\n");
                let i = 0;
                while (i < a.length && a[i] === b[i]) i++;
                stat.samples.push(dirName + "/" + name + " dòng " + (i + 1) + ": thật[" + (a[i] || "").trim().slice(0, 70) + "] đăng ký lại[" + (b[i] || "").trim().slice(0, 70) + "]");
            }
        });
    });
    console.log("\nFile project .ccs: gỡ rồi đăng ký lại " + stat.entries + " file — ra đúng file gốc: " + stat.same + "/" + stat.files);
    stat.samples.forEach((s) => console.log("     " + s));
};
// #endregion

// #region Run
const main = () => {
    const args = process.argv.slice(2);
    const onlyIndex = args.indexOf("--only");
    const only = onlyIndex >= 0 ? args[onlyIndex + 1] : "";
    const dirs = args.filter((a, i) => a.indexOf("--") !== 0 && (onlyIndex < 0 || i !== onlyIndex + 1));
    if (dirs.length < 2) {
        console.log("Dùng: node csd_check.js <ui_studio> <res/content> [--only <chuỗi>]");
        return 1;
    }
    const profile = core.loadProfile();
    if (!profile.csd) throw new Error("Hồ sơ format chưa có phần .csd — chạy `ui_layout.js profile … --studio <ui_studio>`");
    let pairs = csdProfile.findPairs(dirs[0], dirs[1], profile.version);
    if (only) pairs = pairs.filter((p) => p.csd.split(path.sep).join("/").indexOf(only) >= 0 || p.json.split(path.sep).join("/").indexOf(only) >= 0);

    // Chỉ đo trên cặp còn đồng bộ: nhiều file nguồn trong repo đã bị sửa sau lần publish cuối (hoặc ngược lại),
    // khi đó khác biệt là của dữ liệu chứ không phải của bộ chuyển. Đồng bộ = mọi giá trị người dựng tự đặt đều trùng.
    const USER_KEYS = ["Position", "Size", "Scale", "AnchorPoint", "FileData", "NormalFileData", "ImageFileData", "FontResource"];
    const USER_ATTRS = ["Tag", "ActionTag", "LabelText", "FontSize", "Scale9Enable", "Scale9OriginX", "Scale9OriginY", "Scale9Width", "Scale9Height", "RotationSkewX", "RotationSkewY", "VisibleForFrame"];
    const numberOrText = (raw) => (/^-?\d+(\.\d+)?$/.test(raw) ? Number(raw) : (raw === "True" ? true : (raw === "False" ? false : X.decode(raw))));
    const isSameValue = (raw, jsonNode) => {
        const a = numberOrText(raw);
        const b = jsonNode.value;
        return typeof a === "number" && typeof b === "number" ? Math.abs(a - b) < 0.00006 : a === b;
    };
    const isInSync = (pair) => pair.csdNodes.every((entry, index) => {
        const node = pair.jsonNodes[index].node;
        const attrsOk = USER_ATTRS.every((name) => {
            const raw = X.attr(entry.element, name);
            const published = L.get(node, name);
            if (raw === undefined || published === undefined) return raw === undefined && published === undefined;
            return isSameValue(raw, published);
        });
        return attrsOk && USER_KEYS.every((tag) => {
            const element = X.child(entry.element, tag);
            const published = L.get(node, tag);
            if (!element || !published) return !element && !published;
            return element.attrs.every((a) => {
                const value = L.get(published, a[0]);
                return value === undefined || isSameValue(a[1], value);
            });
        });
    });
    const hasTimeline = (pair) => X.child(X.child(X.child(pair.xml, "Content"), "Content"), "Animation").children.length > 0;
    const allCount = pairs.length;
    const animated = pairs.filter(hasTimeline).length;
    pairs = pairs.filter((pair) => !hasTimeline(pair));
    const outOfSync = pairs.filter((pair) => !isInSync(pair)).length;
    pairs = pairs.filter(isInSync);
    console.log("Cặp trùng khít cây node: " + allCount + " | có animation timeline (chưa hỗ trợ): " + animated + " | lệch dữ liệu giữa nguồn và bản publish: " + outOfSync + " | dùng để đo: " + pairs.length);

    const A = { files: 0, same: 0, nodes: 0, nodesSame: 0, keys: {}, samples: [] };
    const B = { files: 0, same: 0, sameNoEditor: 0, nodes: 0, nodesSame: 0, nodesSameNoEditor: 0, keys: {}, samples: [] };
    const C = { files: 0, same: 0, samples: [] };
    const D = { files: 0, same: 0, samples: [] };
    const E = { copied: { files: 0, values: 0, differ: 0 }, recomputed: { files: 0, values: 0, differ: 0, ties: 0 }, unknown: { files: 0, values: 0, differ: 0 } };
    const bump = (store, key) => { store[key] = (store[key] || 0) + 1; };

    pairs.forEach((pair) => {
        const name = path.basename(pair.csd);
        const jsonCtx = { profile: profile, assetDir: path.dirname(pair.json), resRoot: path.resolve("res") };
        // A. Publish
        const tieMode = core.detectTieMode(pair.tree);
        const isEditedInSession = tieMode === false;
        // E. Làm tròn: so từng trường tự tính của bản publish với số file nguồn ghi
        const slot = E[tieMode === true ? "copied" : (tieMode === false ? "recomputed" : "unknown")];
        slot.files++;
        const parents = [];
        L.walkNodes(pair.tree, (node, parent) => parents.push(parent));
        const pad4 = (text) => { const parts = String(text).split("."); return parts[0] + "." + ((parts[1] || "") + "0000").slice(0, 4); };
        pair.csdNodes.forEach((entry, index) => {
            const node = pair.jsonNodes[index].node;
            const look = (key, part, published, source) => {
                slot.values++;
                if (pad4(published) === source) return;
                slot.differ++;
                const value = core.derivedValue(node, parents[index], key, part);
                if (value != null && core.isTie(value) && core.formatFloatWith(value, false) === published && csd.csdFloat(value) === source) slot.ties = (slot.ties || 0) + 1;
            };
            ["PrePosition", "PreSize"].forEach((tag) => ["X", "Y"].forEach((part) => {
                const published = L.get(node, tag);
                const source = X.child(entry.element, tag);
                if (!published || !source) return;
                look(tag, part, L.get(published, part) ? L.get(published, part).raw : "0.0", X.attr(source, part) === undefined ? "0.0000" : X.attr(source, part));
            }));
            core.MARGIN_KEYS.forEach((key) => {
                const published = L.get(node, key);
                const source = X.attr(entry.element, key);
                if (published === undefined && source === undefined) return;
                look(key, "", published ? published.raw : "0.0", source === undefined ? "0.0000" : source);
            });
        });
        const sourceDir = csd.sourceDirOf(pair.csd);
        const fileName = path.basename(pair.csd).replace(/\.csd$/i, "");
        const published = csd.csdToJson({ profile: profile, isEditedInSession: isEditedInSession, sourceDir: sourceDir, fileName: fileName }, pair.xml);
        A.files++;
        if (L.stringify(published, "\r\n") === pair.jsonText) A.same++;
        const publishedNodes = csdProfile.jsonNodes(published);
        pair.jsonNodes.forEach((entry, index) => {
            A.nodes++;
            const mine = publishedNodes[index].node;
            if (ownJson(mine) === ownJson(entry.node)) {
                A.nodesSame++;
                return;
            }
            const different = diffKeys(jsonMap(entry.node), jsonMap(mine));
            const real = jsonMap(entry.node);
            const made = jsonMap(mine);
            const meaningful = different.filter((k) => k !== "(thứ tự key)" || different.length === 1);
            meaningful.forEach((k) => bump(A.keys, k));
            if (A.samples.length < 8) A.samples.push(name + ":" + entry.path.split("/").pop() + "  " + meaningful.slice(0, 2).map((k) => k + " thật=" + String(real[k]).slice(0, 46) + " | mô phỏng=" + String(made[k]).slice(0, 46)).join(" ; "));
        });
        // B. Dựng nguồn
        const source = csd.jsonToCsd(jsonCtx, pair.tree);
        B.files++;
        const sourceText = X.stringify(source, "\r\n");
        if (sourceText === pair.csdText) B.same++;
        const sourceNodes = csdProfile.csdNodes(source);
        let isAllSame = true;
        pair.csdNodes.forEach((entry, index) => {
            B.nodes++;
            const mine = sourceNodes[index].element;
            if (ownCsd(mine, false) === ownCsd(entry.element, false)) B.nodesSame++;
            if (ownCsd(mine, true) === ownCsd(entry.element, true)) {
                B.nodesSameNoEditor++;
                return;
            }
            isAllSame = false;
            const real = csdMap(entry.element);
            const made = csdMap(mine);
            let different = diffKeys(real, made).filter((k) => EDITOR_ONLY.indexOf(k.slice(1)) < 0);
            const valueDiffs = different.filter((k) => k.charAt(0) !== "(");
            if (valueDiffs.length > 0) different = valueDiffs;
            different.forEach((k) => bump(B.keys, k));
            if (B.samples.length < 8) B.samples.push(name + ":" + entry.path.split("/").pop() + "  " + different.slice(0, 2).map((k) => k + " thật=" + String(real[k]).slice(0, 50) + " | dựng=" + String(made[k]).slice(0, 50)).join(" ; "));
        });
        if (isAllSame) B.sameNoEditor++;
        // D. Đồng bộ: có file nguồn cũ để lấy lại trạng thái trình soạn
        const merged = csd.jsonToCsd(jsonCtx, pair.tree);
        studio.mergeEditorState(profile, merged, pair.xml);
        D.files++;
        const mergedText = X.stringify(merged, "\r\n");
        if (mergedText === pair.csdText) D.same++;
        else if (D.samples.length < 6) {
            const a = pair.csdText.split("\r\n");
            const b = mergedText.split("\r\n");
            let i = 0;
            while (i < a.length && a[i] === b[i]) i++;
            D.samples.push(name + " dòng " + (i + 1) + ": thật[" + (a[i] || "").trim().slice(0, 80) + "] dựng[" + (b[i] || "").trim().slice(0, 80) + "]");
        }
        // C. Khứ hồi
        const back = csd.csdToJson({ profile: profile, isEditedInSession: isEditedInSession, sourceDir: sourceDir, fileName: fileName }, X.parse(sourceText));
        C.files++;
        const backText = L.stringify(back, "\r\n");
        if (backText === pair.jsonText) C.same++;
        else if (C.samples.length < 6) {
            const a = pair.jsonText.split("\r\n");
            const b = backText.split("\r\n");
            let i = 0;
            while (i < a.length && a[i] === b[i]) i++;
            C.samples.push(path.basename(pair.json) + " dòng " + (i + 1) + ": gốc[" + (a[i] || "").trim().slice(0, 60) + "] khứ hồi[" + (b[i] || "").trim().slice(0, 60) + "]");
        }
    });

    const top = (store) => Object.keys(store).sort((x, y) => store[y] - store[x]).slice(0, 14).map((k) => k + "×" + store[k]).join("  ");
    console.log("\nA. Publish (csd → json), so với bản publish thật");
    console.log("   file giống từng byte: " + A.same + "/" + A.files + " | node giống từng ký tự: " + A.nodesSame + "/" + A.nodes);
    console.log("   key còn lệch: " + top(A.keys));
    A.samples.forEach((s) => console.log("     " + s));
    console.log("\nB. Dựng nguồn (json → csd), so với file nguồn thật");
    console.log("   file giống từng byte: " + B.same + "/" + B.files + " | không kể trạng thái trình soạn (" + EDITOR_ONLY.join(", ") + "): " + B.sameNoEditor + "/" + B.files);
    console.log("   node giống từng ký tự: " + B.nodesSame + "/" + B.nodes + " | không kể trạng thái trình soạn: " + B.nodesSameNoEditor + "/" + B.nodes);
    console.log("   thuộc tính còn lệch: " + top(B.keys));
    B.samples.forEach((s) => console.log("     " + s));
    console.log("\nC. Khứ hồi (json → csd → json) ra đúng bản gốc: " + C.same + "/" + C.files);
    C.samples.forEach((s) => console.log("     " + s));
    console.log("\nD. Đồng bộ (json → csd, giữ trạng thái trình soạn của file nguồn cũ) giống file nguồn thật từng byte: " + D.same + "/" + D.files);
    D.samples.forEach((s) => console.log("     " + s));
    console.log("\nE. Làm tròn — trường tự tính (PrePosition, PreSize, 4 lề) của bản publish so với số file nguồn ghi");
    console.log("   file chép số file nguồn (publish khi không sửa file): " + E.copied.files + " file, " + E.copied.values + " giá trị, lệch " + E.copied.differ);
    console.log("   file được tính lại (publish sau khi sửa + lưu): " + E.recomputed.files + " file, " + E.recomputed.values + " giá trị, lệch " + E.recomputed.differ +
        " — trong đó " + E.recomputed.ties + " là giá trị đúng nửa (bản publish về số chẵn, file nguồn ra xa 0)");
    console.log("   file không có giá trị đúng nửa (không phân biệt được hai kiểu): " + E.unknown.files + " file, " + E.unknown.values + " giá trị, lệch " + E.unknown.differ);
    checkProjects(dirs[0]);
    return 0;
};

if (require.main === module) process.exitCode = main();
// #endregion
