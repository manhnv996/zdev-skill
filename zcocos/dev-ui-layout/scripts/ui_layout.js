#!/usr/bin/env node
/**
 * ui_layout.js — công cụ của skill dev-ui-layout (Node thuần). Chạy từ thư mục gốc repo.
 *
 *   node ui_layout.js show    <file.json | thư mục UI>
 *   node ui_layout.js check   <file.json | thư mục UI> [--res res]
 *   node ui_layout.js apply   <plan.json> [--dry-run]
 *   node ui_layout.js profile <res/content> --templates <dir,dir,...> [--studio <ui_studio>] [--version 2.3.4]
 *   node ui_layout.js to-csd  <file.json> [--out file.csd]      dựng file nguồn Cocos Studio từ bản publish
 *   node ui_layout.js publish <file.csd>  [--out file.json] [--edited]   mô phỏng lệnh Publish của Cocos Studio;
 *                                                               --edited: như publish ngay sau khi sửa + lưu file trong Cocos Studio
 *   node ui_layout.js extract-frame <atlas.plist> --frame <tên khung.png> --out <ảnh.png>
 *                                                               tách một khung của atlas thành ảnh lẻ (ảnh của feature khác cần dùng riêng)
 *   node ui_layout.js stretch-image <mẩu 9-slice.png> --scale9 l,r,t,b --size WxH --out <ảnh.png>
 *                                                               dựng sẵn ảnh dài từ mẩu 9-slice, cho node không kéo giãn được (LoadingBar)
 *   node ui_layout.js to-studio <thư mục UI của feature> --project <thư mục project Cocos Studio> [--only Tên1,Tên2] [--res res] [--all-textures] [--dry-run]
 *                                                               đồng bộ cả feature sang project Cocos Studio: file nguồn, ảnh, file project .ccs
 *
 * File UI là bản Cocos Studio xuất: công cụ đọc / ghi giữ nguyên từng byte phần không sửa,
 * và tự tính lại các trường trình soạn vẫn tự sinh ở node bị sửa.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const L = require("./lib/lossless.js");
const core = require("./lib/core.js");
const ops = require("./lib/ops.js");
const check = require("./lib/check.js");
const profileLib = require("./lib/profile.js");
const X = require("./lib/xml.js");
const csd = require("./lib/csd.js");
const studio = require("./lib/studio.js");
const stretch = require("./lib/stretch.js");

// #region show
const describeImage = (node) => {
    const parts = [];
    node.entries.forEach((entry) => {
        const value = entry[1];
        if (value.type !== "object" || !L.get(value, "Path") || !L.get(value, "Type") || entry[0] === "FontResource") return;
        const type = core.str(value, "Type");
        if (type === "Default") return;
        parts.push((entry[0] === "FileData" || entry[0] === "ImageFileData" ? "" : entry[0].replace("FileData", "") + "=") +
            (type === "PlistSubImage" ? core.str(value, "Plist") + "#" : "") + core.str(value, "Path"));
    });
    return parts.join(" | ");
};

const showFile = (file) => {
    const ui = core.readUi(file);
    console.log("\n" + path.basename(file) + "  [" + core.str(ui.tree, "Type") + ", v" + core.str(ui.tree, "Version") + "]");
    L.walkNodes(ui.tree, (node, parent, depth) => {
        const anchor = core.anchorOf(node);
        const bits = [core.ctypeOf(node).replace("ObjectData", "")];
        if (parent) bits.push("(" + core.num(node, "Position", "X") + "," + core.num(node, "Position", "Y") + ")");
        bits.push(core.num(node, "Size", "X") + "x" + core.num(node, "Size", "Y"));
        if (parent && (anchor.x !== 0.5 || anchor.y !== 0.5)) bits.push("neo " + anchor.x + "," + anchor.y);
        if (L.get(node, "Scale9Enable")) {
            bits.push("9slice giữa " + core.num(node, "Scale9OriginX") + "," + core.num(node, "Scale9OriginY") + " " + core.num(node, "Scale9Width") + "x" + core.num(node, "Scale9Height"));
        }
        if (L.get(node, "VisibleForFrame") && !L.get(node, "VisibleForFrame").value) bits.push("ẩn");
        const text = core.str(node, "LabelText");
        if (text !== "") bits.push(JSON.stringify(text.length > 24 ? text.slice(0, 24) + "…" : text) + " cỡ " + core.num(node, "FontSize"));
        const image = describeImage(node);
        console.log(new Array(depth + 1).join("  ") + "  " + core.nameOf(node) + "  " + bits.join("  ") + (image ? "  ← " + image : ""));
    });
};
// #endregion

// #region check
const runCheck = (target, resRoot) => {
    const profile = core.loadProfile();
    let errorCount = 0;
    let warningCount = 0;
    check.listTargets(target).forEach((file) => {
        const report = check.checkFile(file, profile, resRoot);
        if (report.errors.length === 1 && /Không phải file UI/.test(report.errors[0])) return;
        errorCount += report.errors.length;
        warningCount += report.warnings.length;
        const status = report.errors.length > 0 ? "LỖI" : (report.warnings.length > 0 ? "cảnh báo" : "ổn");
        console.log(path.basename(file) + ": " + status);
        report.errors.forEach((e) => console.log("  E  " + e));
        report.warnings.forEach((w) => console.log("  W  " + w));
        report.info.forEach((i) => console.log("  i  " + i));
    });
    console.log("\n" + errorCount + " lỗi, " + warningCount + " cảnh báo");
    return errorCount > 0 ? 1 : 0;
};
// #endregion

// #region apply
const runApply = (planFile, isDryRun) => {
    const plan = JSON.parse(fs.readFileSync(planFile, "utf8").replace(/^﻿/, ""));
    if (!plan.uiDir || !Array.isArray(plan.ops)) throw new Error("plan cần \"uiDir\" và \"ops\"");
    const profile = core.loadProfile();
    const result = ops.applyPlan(plan, profile);
    result.results.forEach((r) => {
        if (r.error) console.log("LỖI        " + r.label + "\n           " + r.error);
        else console.log((r.isChanged ? "ĐÃ SỬA     " : "không đổi  ") + r.label + (r.notes.length > 0 ? "\n           " + r.notes.join("; ") : ""));
    });
    result.files.forEach((f) => {
        if (f.resources.added.length + f.resources.removed.length === 0) return;
        console.log("UsedResources " + path.basename(f.file) + ":" + (f.resources.added.length ? " +" + f.resources.added.join(" +") : "") + (f.resources.removed.length ? " -" + f.resources.removed.join(" -") : ""));
    });
    if (result.errorCount > 0) {
        console.log("\n" + result.errorCount + " lỗi — chưa ghi file nào.");
        return 1;
    }
    const changed = result.files.filter((f) => f.isChanged);
    if (isDryRun) {
        console.log("\nChạy thử: sẽ sửa " + changed.length + " file, chưa ghi.");
        return 0;
    }
    ops.writePlanResult(result);
    // Soát lại ngay file vừa ghi
    let errorCount = 0;
    changed.forEach((f) => {
        const report = check.checkFile(f.file, profile, plan.resRoot);
        report.errors.forEach((e) => console.log("  E  " + path.basename(f.file) + ": " + e));
        errorCount += report.errors.length;
    });
    console.log("\nĐã ghi " + changed.length + " file" + (errorCount > 0 ? " — CÓ " + errorCount + " LỖI khi soát lại" : ", soát lại không lỗi") + ".");
    return errorCount > 0 ? 1 : 0;
};
// #endregion

// #region profile
const runProfile = (root, args) => {
    if (!args.templates) throw new Error("profile cần --templates <dir,dir,...> (các feature gần đây để lấy node mẫu)");
    const profile = profileLib.buildProfile([root], args.templates.split(","), args.version || "2.3.4");
    if (args.studio) {
        // nạp muộn để tránh vòng phụ thuộc giữa các module
        profile.csd = require("./lib/csd_profile.js").buildCsdProfile(args.studio, root, profile.version);
    } else if (fs.existsSync(path.join(__dirname, "format-profile.json"))) {
        // không truyền --studio: giữ phần .csd đã học lần trước
        const previous = JSON.parse(fs.readFileSync(path.join(__dirname, "format-profile.json"), "utf8"));
        if (previous.csd) profile.csd = previous.csd;
    }
    const out = args.out || path.join(__dirname, "format-profile.json");
    fs.writeFileSync(out, JSON.stringify(profile, null, 1) + "\n", "utf8");
    console.log("Hồ sơ format v" + profile.version + ": " + profile.source.files + " file, " + profile.source.nodes + " node, " +
        Object.keys(profile.keyOrder).length + " loại node, xung đột thứ tự key: " + profile.source.orderConflicts);
    console.log("Version gặp trong repo: " + JSON.stringify(profile.source.versionsSeen));
    console.log("Node mẫu: " + Object.keys(profile.templates).join(", "));
    if (profile.csd) {
        console.log("File nguồn .csd v" + profile.csd.version + ": " + profile.csd.source.files + " file, " + profile.csd.source.nodes + " node, " + profile.csd.source.pairs +
            " cặp với bản publish, xung đột thứ tự: " + profile.csd.source.orderConflicts);
    }
    console.log("→ ghi " + out);
    return profile.source.orderConflicts > 0 ? 1 : 0;
};
// #endregion

// #region to-studio
const runToStudio = (featureDir, args) => {
    if (!args.project) throw new Error("to-studio cần --project <thư mục project Cocos Studio (chứa file .ccs)>");
    const report = studio.syncFeature({
        featureDir: featureDir, projectDir: args.project, resRoot: args.res || "res", profile: core.loadProfile(),
        only: args.only ? args.only.split(",") : [], isDryRun: !!args.dryRun, isAllTextures: !!args.allTextures,
    });
    console.log((args.dryRun ? "[chạy thử — không ghi] " : "") + "Project: " + report.ccsFile);
    report.sources.forEach((source) => console.log("  " + source.state.padEnd(10) + source.name + " (" + source.type + ")"));
    if (report.copied.length > 0) console.log("  chép tài nguyên: " + report.copied.join(", "));
    if (report.registered.length > 0) console.log("  đăng ký vào file project: " + report.registered.join(", "));
    report.warnings.forEach((warning) => console.log("  CẦN XEM: " + warning));
    if (!report.isChanged) console.log("  project đã khớp với file UI, không có gì phải ghi");
    return 0;
};
// #endregion

// #region CLI
const parseArgs = (argv) => {
    const args = { _: [] };
    for (let i = 0; i < argv.length; i++) {
        if (argv[i] === "--dry-run") args.dryRun = true;
        else if (argv[i] === "--edited") args.edited = true;
        else if (argv[i] === "--all-textures") args.allTextures = true;
        else if (argv[i].indexOf("--") === 0) args[argv[i].slice(2)] = argv[++i];
        else args._.push(argv[i]);
    }
    return args;
};

const main = () => {
    const command = process.argv[2];
    const args = parseArgs(process.argv.slice(3));
    const target = args._[0];
    if (!command || !target) {
        console.log("Dùng: node ui_layout.js <show|check|apply|profile|to-csd|publish|to-studio|stretch-image|extract-frame> <đường dẫn> [tùy chọn] — xem đầu file");
        return 1;
    }
    switch (command) {
        case "show":
            check.listTargets(target).forEach((file) => {
                try {
                    showFile(file);
                } catch (e) {
                    if (!/Không phải file UI/.test(e.message)) throw e;
                }
            });
            return 0;
        case "check":
            return runCheck(target, args.res);
        case "apply":
            return runApply(target, !!args.dryRun);
        case "profile":
            return runProfile(target, args);
        case "to-csd": {
            const ui = core.readUi(target);
            const ctx = { profile: core.loadProfile(), assetDir: path.dirname(path.resolve(target)), resRoot: path.resolve(args.res || "res") };
            const out = args.out || target.replace(/\.json$/i, ".csd");
            fs.writeFileSync(out, X.stringify(csd.jsonToCsd(ctx, ui.tree), "\r\n"), "utf8");
            console.log("→ ghi " + out);
            return 0;
        }
        case "publish": {
            const xmlRoot = X.parse(fs.readFileSync(target, "utf8").replace(/^\uFEFF/, ""));
            const out = args.out || target.replace(/\.csd$/i, ".json");
            // Như Cocos Studio: file không bị sửa trong phiên thì chép nguyên số của file nguồn; --edited = publish ngay sau khi sửa + lưu
            fs.writeFileSync(out, L.stringify(csd.csdToJson({ profile: core.loadProfile(), isEditedInSession: !!args.edited, sourceDir: csd.sourceDirOf(target), fileName: path.basename(target).replace(/\.csd$/i, "") }, xmlRoot), "\r\n"), "utf8");
            console.log("→ ghi " + out);
            return 0;
        }
        case "to-studio":
            return runToStudio(target, args);
        case "extract-frame": {
            // extract-frame <atlas.plist> --frame <tên khung.png> --out <ảnh.png>: tách một khung của atlas thành ảnh lẻ
            if (!args.frame || !args.out) throw new Error("extract-frame cần --frame <tên khung.png> --out <ảnh.png>");
            const picked = require("./lib/frame.js").extractFrame(target, args.frame);
            fs.mkdirSync(path.dirname(path.resolve(args.out)), { recursive: true });
            fs.writeFileSync(args.out, picked.buffer);
            console.log("→ ghi " + args.out + " (" + picked.width + "x" + picked.height + ", khung " + args.frame + " của " + path.basename(target) + ")");
            return 0;
        }
        case "stretch-image": {
            const caps = String(args.scale9 || "").split(",").map(Number);
            const size = String(args.size || "").toLowerCase().split("x").map(Number);
            if (caps.length !== 4 || caps.some(isNaN) || size.length !== 2 || size.some(isNaN) || !args.out) throw new Error("stretch-image cần --scale9 l,r,t,b --size WxH --out <ảnh.png>");
            const result = stretch.stretchImage(target, { l: caps[0], r: caps[1], t: caps[2], b: caps[3] }, size[0], size[1]);
            fs.mkdirSync(path.dirname(path.resolve(args.out)), { recursive: true });
            fs.writeFileSync(args.out, result.buffer);
            console.log("→ ghi " + args.out + " (" + size[0] + "x" + size[1] + ", từ mẩu " + result.sourceSize.w + "x" + result.sourceSize.h + ", mép " + caps.join("/") + ")");
            result.notes.forEach((note) => console.log("  CẦN XEM: " + note));
            return 0;
        }
        default:
            console.log("Lệnh lạ: " + command);
            return 1;
    }
};

if (require.main === module) {
    try {
        process.exitCode = main();
    } catch (e) {
        console.error("LỖI: " + e.message);
        process.exitCode = 1;
    }
}
// #endregion
