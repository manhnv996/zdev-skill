#!/usr/bin/env node
/**
 * replay_history.js — đo độ giống Cocos Studio bằng lịch sử git.
 *
 *   node replay_history.js <thư mục feature> [<thư mục feature> ...] [--max 300]
 *
 * Với mỗi lần một file UI bị sửa trong git mà không thêm / bớt node: lấy bản TRƯỚC, đọc "ý định" của người sửa
 * (ảnh mới, 9-slice, cỡ tự đặt, vị trí…) từ bản SAU, cho công cụ áp ý định đó lên bản trước, rồi so từng node
 * với bản SAU do Cocos Studio xuất. Phần công cụ phải tự suy ra đúng: Size theo ảnh, Scale9*, PrePosition,
 * PreSize, 4 lề, node con, UsedResources.
 * Chạy lại sau mỗi lần đổi quy tắc tính hoặc đổi hồ sơ format. Chạy từ gốc repo; chậm vì gọi git nhiều lần.
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const { execSync } = require("child_process");
const L = require("./lib/lossless.js");
const core = require("./lib/core.js");
const ops = require("./lib/ops.js");

// #region Constants
/** Key công cụ phải tự tính — không lấy từ bản sau */
const DERIVED_KEYS = ["PrePosition", "PreSize", "LeftMargin", "RightMargin", "TopMargin", "BottomMargin", "Scale9Width", "Scale9Height", "Scale9OriginX", "Scale9OriginY", "Scale9Enable", "Size"];
const IMAGE_KEYS = ["FileData", "ImageFileData", "NormalFileData", "PressedFileData", "DisabledFileData"];
const SKIP_KEYS = ["Children", "Tag", "ActionTag", "Name", "ctype"];
// #endregion

// #region Helpers
const git = (command) => execSync("git " + command, { encoding: "utf8", maxBuffer: 1 << 28, stdio: ["ignore", "pipe", "ignore"] });

const parseAt = (revision, file) => {
    try {
        const text = git("show " + revision + ":\"" + file + "\"");
        const tree = L.parse(text);
        return L.objectData(tree) && core.str(tree, "Version") === core.loadProfile().version ? { tree: tree, text: text } : null;
    } catch (e) {
        return null;
    }
};

const flatten = (tree) => {
    const out = {};
    L.walkNodes(tree, (node, parent, depth, nodePath) => { out[nodePath] = { node: node, parent: parent }; });
    return out;
};

const ownText = (node) => L.stringify({ type: "object", entries: node.entries.filter((e) => e[0] !== "Children") }, "\n");

const entryText = (node, key) => {
    const value = L.get(node, key);
    return value ? L.stringify(value, "\n") : "";
};

const refToImage = (ref) => {
    if (ref.type === "Default") return "default";
    if (ref.type === "PlistSubImage" || ref.type === "MarkedSubImage") return { plist: ref.plist, frame: ref.path };
    return ref.path;
};

/** Bản do Cocos Studio xuất: mọi số thực có 1–4 chữ số thập phân. Bản dựng tay / công cụ khác thường có số dài hơn. */
const isStudioExport = (tree) => {
    let isClean = true;
    const visit = (valueNode) => {
        if (valueNode.type === "number" && !/^-?\d+(\.\d{1,4})?$/.test(valueNode.raw)) isClean = false;
        else if (valueNode.type === "object") valueNode.entries.forEach((entry) => visit(entry[1]));
    };
    L.walkNodes(tree, (node) => node.entries.forEach((entry) => { if (entry[0] !== "Children") visit(entry[1]); }));
    return isClean;
};

/** Chép ảnh đúng bản tại commit vào thư mục thử, để cỡ ảnh khớp thời điểm sửa */
const materializeImage = (commit, dir, relPath, sandbox) => {
    try {
        const data = execSync("git show " + commit + ":\"" + dir.split(path.sep).join("/") + "/" + relPath + "\"", { maxBuffer: 1 << 28, stdio: ["ignore", "pipe", "ignore"] });
        const target = path.join(sandbox, relPath);
        fs.mkdirSync(path.dirname(target), { recursive: true });
        fs.writeFileSync(target, data);
    } catch (e) { /* ảnh nằm ngoài thư mục feature hoặc không có ở commit đó → dùng bản hiện tại */ }
};

const copyDir = (from, to) => {
    fs.mkdirSync(to, { recursive: true });
    fs.readdirSync(from, { withFileTypes: true }).forEach((entry) => {
        const source = path.join(from, entry.name);
        if (entry.isDirectory()) copyDir(source, path.join(to, entry.name));
        else if (!/\.json$/i.test(entry.name)) fs.copyFileSync(source, path.join(to, entry.name));
    });
};
// #endregion

// #region Intent
/** Đọc ý định sửa của 1 node từ bản sau → op cho công cụ; null nếu node chỉ đổi các trường dẫn xuất */
const intentOf = (fileBase, nodePath, before, after, ctx) => {
    const changedKeys = [];
    const allKeys = L.keys(before).concat(L.keys(after)).filter((k, i, arr) => arr.indexOf(k) === i && SKIP_KEYS.indexOf(k) < 0);
    allKeys.forEach((key) => { if (entryText(before, key) !== entryText(after, key)) changedKeys.push(key); });
    const imageKey = changedKeys.filter((k) => IMAGE_KEYS.indexOf(k) >= 0)[0];
    const intentKeys = changedKeys.filter((k) => DERIVED_KEYS.indexOf(k) < 0 && IMAGE_KEYS.indexOf(k) < 0);
    const isScale9Toggled = !!L.get(before, "Scale9Enable") !== !!L.get(after, "Scale9Enable");
    const isSizeChanged = changedKeys.indexOf("Size") >= 0;
    if (!imageKey && intentKeys.length === 0 && !isScale9Toggled && !isSizeChanged) return null;

    const op = { file: fileBase, node: nodePath.split("/").slice(1).join("/") || nodePath, op: imageKey ? "setImage" : "set" };
    if (imageKey) {
        const ref = core.readRef(after, imageKey);
        if (!ref) return { skip: "gỡ ảnh khỏi node" };
        op.image = refToImage(ref);
        if (imageKey !== core.IMAGE_KEY[core.ctypeOf(after)]) op.key = imageKey;
        const tex = core.textureSize(ref, ctx.uiDir, ctx.resRoot);
        if (!tex) return { skip: "không còn ảnh " + ref.path };
        if (L.get(after, "Scale9Enable")) {
            const originX = core.num(after, "Scale9OriginX");
            const originY = core.num(after, "Scale9OriginY");
            op.scale9 = { l: originX, t: originY, r: tex.w - originX - core.num(after, "Scale9Width"), b: tex.h - originY - core.num(after, "Scale9Height") };
            op.size = [core.num(after, "Size", "X"), core.num(after, "Size", "Y")];
        } else {
            if (L.get(before, "Scale9Enable")) op.scale9 = false;
            if (core.num(after, "Size", "X") !== tex.w || core.num(after, "Size", "Y") !== tex.h) op.size = [core.num(after, "Size", "X"), core.num(after, "Size", "Y")];
        }
    } else if (isSizeChanged || isScale9Toggled) {
        if (isScale9Toggled) return { skip: "bật / tắt 9-slice không kèm đổi ảnh" };
        op.size = [core.num(after, "Size", "X"), core.num(after, "Size", "Y")];
    }
    const props = {};
    intentKeys.forEach((key) => {
        const value = L.get(after, key);
        if (key === "Position") op.position = [core.num(after, "Position", "X"), core.num(after, "Position", "Y")];
        else if (key === "AnchorPoint") op.anchor = [core.num(after, "AnchorPoint", "ScaleX"), core.num(after, "AnchorPoint", "ScaleY")];
        else if (key === "Scale") op.scale = [core.num(after, "Scale", "ScaleX"), core.num(after, "Scale", "ScaleY")];
        else props[key] = value ? L.toPlain(value) : null;
    });
    if (Object.keys(props).length > 0) op.props = props;
    return op;
};
// #endregion

// #region Replay
const main = () => {
    const args = process.argv.slice(2);
    const maxIndex = args.indexOf("--max");
    const maxEdits = maxIndex >= 0 ? Number(args[maxIndex + 1]) : 300;
    const dirs = args.filter((a, i) => a.indexOf("--") !== 0 && (maxIndex < 0 || i !== maxIndex + 1));
    if (dirs.length === 0) {
        console.log("Dùng: node replay_history.js <thư mục feature> [...] [--max 300]");
        return 1;
    }
    const profile = core.loadProfile();
    const work = fs.mkdtempSync(path.join(os.tmpdir(), "ui-layout-replay-"));
    const stats = { edits: 0, skipped: {}, nodesChanged: 0, nodesSame: 0, filesSame: 0, usedSame: 0, usedTotal: 0 };
    const mismatchKeys = {};
    const samples = [];

    dirs.forEach((dir) => {
        const sandbox = path.join(work, path.basename(dir));
        copyDir(dir, sandbox);
        const ctx = { uiDir: sandbox, resRoot: path.resolve("res") };
        const lines = git("log --format=%H --name-status -n " + maxEdits + " -- \"" + dir + "/*.json\"").split("\n");
        let commit = null;
        lines.forEach((line) => {
            if (/^[0-9a-f]{40}$/.test(line)) {
                commit = line;
                return;
            }
            const match = /^M\t(.+\.json)$/.exec(line);
            if (!match || !commit) return;
            const file = match[1];
            const before = parseAt(commit + "~1", file);
            const after = parseAt(commit, file);
            if (!before || !after) return;
            const flatBefore = flatten(before.tree);
            const flatAfter = flatten(after.tree);
            const skip = (reason) => { stats.skipped[reason] = (stats.skipped[reason] || 0) + 1; };
            if (Object.keys(flatBefore).join("|") !== Object.keys(flatAfter).join("|")) return skip("thêm / bớt / đổi tên node");
            if (!isStudioExport(before.tree) || !isStudioExport(after.tree)) return skip("bản trước hoặc sau không phải Cocos Studio xuất");
            if (Object.keys(flatBefore).some((p) => entryText(flatBefore[p].node, "Tag") !== entryText(flatAfter[p].node, "Tag"))) return skip("node bị xóa rồi tạo lại (Tag đổi)");

            const fileBase = path.basename(file, ".json");
            const planOps = [];
            let skipReason = "";
            const changedPaths = Object.keys(flatBefore).filter((p) => ownText(flatBefore[p].node) !== ownText(flatAfter[p].node));
            changedPaths.forEach((p) => {
                IMAGE_KEYS.forEach((imageKey) => {
                    const ref = core.readRef(flatAfter[p].node, imageKey);
                    if (ref && ref.type === "Normal" && ref.path !== "") materializeImage(commit, dir, ref.path, sandbox);
                });
                let intent;
                try {
                    intent = intentOf(fileBase, p, flatBefore[p].node, flatAfter[p].node, ctx);
                } catch (e) {
                    intent = { skip: "không đọc được ý định sửa" };
                }
                if (intent && intent.skip) skipReason = intent.skip;
                else if (intent) planOps.push(intent);
            });
            if (skipReason !== "") return skip(skipReason);
            if (planOps.length === 0) return skip("không có ý định sửa nào đọc được");

            fs.writeFileSync(path.join(sandbox, fileBase + ".json"), before.text, "utf8");
            // File trước khi sửa chưa có giá trị đúng nửa → theo kiểu của bản Cocos Studio xuất sau khi sửa (trạng thái của phiên, không suy được)
            core.setUnknownTieMode(core.detectTieMode(after.tree) === true);
            const result = ops.applyPlan({ uiDir: sandbox, resRoot: "res", ops: planOps }, profile);
            core.setUnknownTieMode(true);
            if (result.errorCount > 0) return skip("công cụ báo lỗi: " + result.results.filter((r) => r.error)[0].error.slice(0, 60));
            const outText = result.files[0].text;
            const flatOut = flatten(L.parse(outText));
            stats.edits++;
            if (outText === after.text) stats.filesSame++;
            const usedOut = core.usedResourcesNode(L.parse(outText));
            const usedAfter = core.usedResourcesNode(after.tree);
            stats.usedTotal++;
            if (L.stringify(usedOut, "\n") === L.stringify(usedAfter, "\n")) stats.usedSame++;
            changedPaths.forEach((p) => {
                stats.nodesChanged++;
                const mine = flatOut[p].node;
                const theirs = flatAfter[p].node;
                if (ownText(mine) === ownText(theirs)) {
                    stats.nodesSame++;
                    return;
                }
                const keys = L.keys(mine).concat(L.keys(theirs)).filter((k, i, arr) => arr.indexOf(k) === i && k !== "Children");
                const different = keys.filter((k) => entryText(mine, k) !== entryText(theirs, k));
                different.forEach((k) => { mismatchKeys[k] = (mismatchKeys[k] || 0) + 1; });
                if (samples.length < 16) {
                    samples.push(commit.slice(0, 9) + " " + fileBase + ":" + p.split("/").pop() + "  " + different.slice(0, 3).map((k) =>
                        k + " studio=" + entryText(theirs, k).replace(/\s+/g, " ").slice(0, 40) + " công cụ=" + entryText(mine, k).replace(/\s+/g, " ").slice(0, 40)).join(" ; "));
                }
            });
        });
    });
    fs.rmSync(work, { recursive: true, force: true });

    console.log("Lần sửa chạy lại được: " + stats.edits);
    console.log("  file giống từng byte với bản Cocos Studio xuất: " + stats.filesSame + "/" + stats.edits);
    console.log("  node bị đổi tái tạo đúng từng ký tự: " + stats.nodesSame + "/" + stats.nodesChanged);
    console.log("  UsedResources giống hệt: " + stats.usedSame + "/" + stats.usedTotal);
    console.log("Bỏ qua: " + JSON.stringify(stats.skipped));
    console.log("Key còn lệch: " + JSON.stringify(mismatchKeys));
    samples.forEach((s) => console.log("  " + s));
    return 0;
};

if (require.main === module) process.exitCode = main();
// #endregion
