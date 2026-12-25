#!/usr/bin/env node
/**
 * art_intake.js — phần cơ học của skill dev-art-intake (Node thuần, không cần cài thêm gì).
 *
 *   node art_intake.js scan-art <artDir> [--out file.json]
 *   node art_intake.js scan-ui  <uiDir>  [--out file.json]
 *   node art_intake.js lint     <texturesDir> --prefix <prefix> [--langs en,th,mm]
 *   node art_intake.js diff     <artDir> (--map art-map.json | --textures <texturesDir>) [--out file.json]
 *   node art_intake.js apply    <plan.json> [--dry-run]
 *   node art_intake.js probe    <ảnh.png> [x,y ...]
 *   node art_intake.js leftover <uiDir> --prefix <prefix> [--src src]
 *
 * Script chỉ đọc gói art và COPY nguyên byte sang textures/. Không sửa nội dung ảnh, không xóa file,
 * không đụng file UI .json. Đặt tên là việc của agent (xem references/naming-rules.md) — script chỉ kiểm tra tên.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const zlib = require("zlib");

// #region Constants
const IMAGE_EXTS = [".png", ".jpg", ".jpeg"];
/** Đuôi ngôn ngữ client đọc trong LanguageMgr.getResByLanguage (+ vi / es / cn / tr để chặn sớm) */
const LANG_CODES = ["vi", "en", "th", "thai", "mm", "id", "in", "ru", "es", "cn", "tr"];
const DEFAULT_REQUIRED_LANGS = ["en", "th", "mm"];
const TEXT_HINT_TOKENS = ["text", "title", "label", "logo", "name", "txt", "caption", "slogan"];
const MAX_WALK_DEPTH = 6;
/** Lệch trung bình (0–255, trên điểm ảnh có alpha) dưới ngưỡng này → 2 ảnh cùng cỡ coi là gần trùng hình */
const SIMILAR_MEAN_DIFF = 12;
/** Nhóm cùng kích thước lớn hơn thì bỏ qua so từng cặp (tránh chạy lâu) */
const SIMILAR_MAX_GROUP = 16;
// #endregion

// #region File helpers
const toPosix = (p) => p.split(path.sep).join("/");

const readJson = (file) => JSON.parse(fs.readFileSync(file, "utf8").replace(/^﻿/, ""));

const sha1File = (file) => crypto.createHash("sha1").update(fs.readFileSync(file)).digest("hex");

const isImage = (file) => IMAGE_EXTS.indexOf(path.extname(file).toLowerCase()) >= 0;

/** Kích thước PNG từ IHDR; định dạng khác trả null */
const readImageSize = (file) => {
    const fd = fs.openSync(file, "r");
    try {
        const buf = Buffer.alloc(24);
        const read = fs.readSync(fd, buf, 0, 24, 0);
        if (read === 24 && buf.readUInt32BE(0) === 0x89504e47 && buf.readUInt32BE(4) === 0x0d0a1a0a) {
            return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
        }
    } finally {
        fs.closeSync(fd);
    }
    return null;
};

/** Liệt kê file (đường dẫn tuyệt đối), bỏ folder bắt đầu bằng dấu chấm */
const walk = (dir, depth) => {
    const level = depth || 0;
    let out = [];
    if (level > MAX_WALK_DEPTH || !fs.existsSync(dir)) return out;
    const items = fs.readdirSync(dir, { withFileTypes: true });
    for (let i = 0; i < items.length; i++) {
        const item = items[i];
        const full = path.join(dir, item.name);
        if (item.isDirectory()) {
            if (item.name.charAt(0) === ".") continue;
            out = out.concat(walk(full, level + 1));
        } else if (item.isFile()) {
            out.push(full);
        }
    }
    return out;
};

const listTextures = (texDir) => {
    const root = path.resolve(texDir);
    return walk(root).filter(isImage).map((file) => {
        const size = readImageSize(file);
        return {
            rel: toPosix(path.relative(root, file)),
            sha1: sha1File(file),
            bytes: fs.statSync(file).size,
            w: size ? size.w : null,
            h: size ? size.h : null,
        };
    }).sort((a, b) => a.rel.localeCompare(b.rel));
};

const writeOut = (data, outFile) => {
    if (!outFile) return;
    fs.mkdirSync(path.dirname(path.resolve(outFile)), { recursive: true });
    fs.writeFileSync(outFile, JSON.stringify(data, null, 2) + "\n", "utf8");
    console.log("→ ghi " + outFile);
};
// #endregion

// #region PNG alpha
/**
 * Giải mã PNG 8-bit không interlace để đọc từng điểm ảnh; định dạng khác hoặc file hỏng trả null.
 * Dùng để phân biệt ảnh thật sự dính nền với ảnh chỉ còn màu trong các điểm trong suốt.
 */
const decodePng = (file) => {
    try {
        const buf = fs.readFileSync(file);
        if (buf.length < 24 || buf.readUInt32BE(0) !== 0x89504e47) return null;
        let pos = 8;
        let header = null;
        let trns = null;
        const idat = [];
        while (pos + 8 <= buf.length) {
            const len = buf.readUInt32BE(pos);
            const type = buf.toString("ascii", pos + 4, pos + 8);
            const data = buf.slice(pos + 8, pos + 8 + len);
            if (type === "IHDR") header = { w: data.readUInt32BE(0), h: data.readUInt32BE(4), depth: data[8], color: data[9], interlace: data[12] };
            else if (type === "IDAT") idat.push(data);
            else if (type === "tRNS") trns = data;
            pos += 12 + len;
        }
        const channels = header ? { 0: 1, 2: 3, 3: 1, 4: 2, 6: 4 }[header.color] : 0;
        if (!header || header.depth !== 8 || header.interlace !== 0 || !channels || idat.length === 0) return null;
        const raw = zlib.inflateSync(Buffer.concat(idat));
        const stride = header.w * channels;
        const out = Buffer.alloc(stride * header.h);
        for (let y = 0; y < header.h; y++) {
            const filter = raw[y * (stride + 1)];
            const src = y * (stride + 1) + 1;
            const dst = y * stride;
            for (let x = 0; x < stride; x++) {
                const left = x >= channels ? out[dst + x - channels] : 0;
                const up = y > 0 ? out[dst + x - stride] : 0;
                const upLeft = x >= channels && y > 0 ? out[dst + x - stride - channels] : 0;
                let value = raw[src + x];
                if (filter === 1) value += left;
                else if (filter === 2) value += up;
                else if (filter === 3) value += (left + up) >> 1;
                else if (filter === 4) {
                    const p = left + up - upLeft;
                    const pa = Math.abs(p - left);
                    const pb = Math.abs(p - up);
                    const pc = Math.abs(p - upLeft);
                    value += pa <= pb && pa <= pc ? left : (pb <= pc ? up : upLeft);
                }
                out[dst + x] = value & 255;
            }
        }
        const alphaAt = (x, y) => {
            const i = y * stride + x * channels;
            if (header.color === 6) return out[i + 3];
            if (header.color === 4) return out[i + 1];
            if (header.color === 3) return trns && out[i] < trns.length ? trns[out[i]] : 255;
            return 255;
        };
        const rgbAt = (x, y) => {
            const i = y * stride + x * channels;
            return header.color === 6 || header.color === 2 ? [out[i], out[i + 1], out[i + 2]] : null;
        };
        return { w: header.w, h: header.h, alphaAt: alphaAt, rgbAt: rgbAt };
    } catch (e) {
        return null;
    }
};

/** @returns {{w, h, clearPct, solidPct, corners: Number[]}|null} */
const alphaStats = (file) => {
    const image = decodePng(file);
    if (!image) return null;
    let clear = 0;
    let solid = 0;
    for (let y = 0; y < image.h; y++) {
        for (let x = 0; x < image.w; x++) {
            const alpha = image.alphaAt(x, y);
            if (alpha <= 5) clear++;
            else if (alpha >= 250) solid++;
        }
    }
    const total = image.w * image.h;
    return {
        w: image.w, h: image.h, clearPct: Math.round(clear * 100 / total), solidPct: Math.round(solid * 100 / total),
        corners: [[0, 0], [image.w - 1, 0], [0, image.h - 1], [image.w - 1, image.h - 1]].map((p) => image.alphaAt(p[0], p[1])),
    };
};

const probeImage = (file, points) => {
    const image = decodePng(file);
    if (!image) {
        console.log("Không đọc được alpha (chỉ hỗ trợ PNG 8-bit không interlace): " + file);
        return 1;
    }
    const stats = alphaStats(file);
    console.log(path.basename(file) + "  " + stats.w + "x" + stats.h + "  trong suốt " + stats.clearPct + "%  đặc " + stats.solidPct +
        "%  alpha 4 góc (trên-trái, trên-phải, dưới-trái, dưới-phải) = " + stats.corners.join(", "));
    points.forEach((point) => {
        const xy = point.split(",").map((n) => parseInt(n, 10));
        if (xy.length !== 2 || isNaN(xy[0]) || isNaN(xy[1]) || xy[0] < 0 || xy[1] < 0 || xy[0] >= image.w || xy[1] >= image.h) {
            console.log("  " + point + ": ngoài ảnh");
            return;
        }
        const alpha = image.alphaAt(xy[0], xy[1]);
        const rgb = image.rgbAt(xy[0], xy[1]);
        console.log("  (" + xy[0] + "," + xy[1] + ")  alpha=" + alpha + (rgb ? "  rgb=" + rgb.join(",") : "") +
            (alpha <= 5 ? "  → trong suốt, không hiện trong game" : (alpha >= 250 ? "  → đặc" : "  → bán trong suốt")));
    });
    return 0;
};
// #endregion

// #region Name helpers
const stemOf = (rel) => path.basename(rel, path.extname(rel));

const tokensOf = (rel) => stemOf(rel).split("_");

const langTailOf = (rel) => {
    const tokens = tokensOf(rel);
    const last = tokens[tokens.length - 1];
    return tokens.length > 1 && LANG_CODES.indexOf(last) >= 0 ? last : "";
};

const dropLastToken = (rel) => {
    const tokens = tokensOf(rel);
    const dir = path.posix.dirname(rel);
    const stem = tokens.slice(0, -1).join("_");
    return (dir === "." ? "" : dir + "/") + stem + path.extname(rel);
};

const nameHints = (name) => {
    const tokens = tokensOf(name);
    const hints = [];
    if (langTailOf(name) !== "") hints.push("langTail:" + tokens[tokens.length - 1]);
    if (tokens.length >= 2 && tokens[tokens.length - 1] === tokens[tokens.length - 2]) hints.push("repeatTail");
    if (tokens.some((t) => TEXT_HINT_TOKENS.indexOf(t.toLowerCase()) >= 0)) hints.push("textHint");
    if (name !== name.toLowerCase()) hints.push("upperCase");
    return hints;
};
// #endregion

// #region scan-art
const findTopManifest = (files) => {
    const candidates = files.filter((f) => path.basename(f) === "manifest.json")
        .sort((a, b) => a.split(path.sep).length - b.split(path.sep).length);
    for (let i = 0; i < candidates.length; i++) {
        try {
            const data = readJson(candidates[i]);
            if (data && Array.isArray(data.guis)) return { file: candidates[i], data: data };
        } catch (e) { /* không phải manifest của gói art */ }
    }
    return null;
};

/** Ghép file ↔ state của 1 asset: cùng số lượng thì theo thứ tự, lệch thì dò theo đuôi tên */
const stateOfFile = (asset, index, file) => {
    const states = Array.isArray(asset.states) ? asset.states : [];
    const files = Array.isArray(asset.files) ? asset.files : [];
    if (states.length === files.length) return states[index] || "";
    const stem = stemOf(file);
    for (let i = 0; i < states.length; i++) {
        if (stem.slice(-states[i].length - 1) === "_" + states[i]) return states[i];
    }
    return "";
};

const scanArt = (artDir) => {
    const root = path.resolve(artDir);
    if (!fs.existsSync(root)) throw new Error("Không thấy folder art: " + root);
    const files = walk(root);
    const top = findTopManifest(files);
    const guiManifestFiles = files.filter((f) => path.basename(f) === "gui_manifest.json").sort();

    const listed = {};          // rel → thông tin từ manifest
    const missing = [];
    const reuseByKey = {};
    const guis = [];

    guiManifestFiles.forEach((manifestFile) => {
        let data;
        try {
            data = readJson(manifestFile);
        } catch (e) {
            guis.push({ folder: toPosix(path.relative(root, path.dirname(manifestFile))), error: "gui_manifest.json lỗi: " + e.message });
            return;
        }
        const guiDir = path.dirname(manifestFile);
        const guiId = data.gui || path.basename(guiDir);
        const assets = Array.isArray(data.assets) ? data.assets : [];
        guis.push({
            gui: guiId,
            folder: toPosix(path.relative(root, guiDir)),
            slug: data.slug || "",
            assetCount: assets.length,
            texts: (Array.isArray(data.texts) ? data.texts : []).map((t) => t.text).filter((t, i, arr) => arr.indexOf(t) === i),
            hasRecompose: !!(data.recompose && Array.isArray(data.recompose.layers)),
        });

        assets.forEach((asset) => {
            const assetFiles = Array.isArray(asset.files) ? asset.files : [];
            const isReuse = assetFiles.length === 0 || String(asset.source || "").indexOf("reuse") === 0;
            if (isReuse) {
                const key = asset.id + "|" + (asset.reuse_path || "");
                if (!reuseByKey[key]) {
                    reuseByKey[key] = {
                        id: asset.id, reusePath: asset.reuse_path || "", size: asset.size || null,
                        nineSlice: asset.nine_slice || null, states: asset.states || [], notes: asset.notes || "", guis: [],
                    };
                }
                reuseByKey[key].guis.push(guiId);
            }
            assetFiles.forEach((file, index) => {
                const abs = path.join(guiDir, file);
                const rel = toPosix(path.relative(root, abs));
                if (!fs.existsSync(abs)) {
                    missing.push({ gui: guiId, assetId: asset.id, rel: rel });
                    return;
                }
                // Ảnh ở _shared/ được nhiều gui_manifest trỏ tới → gom đủ GUI, không ghi đè
                if (listed[rel]) {
                    if (listed[rel].guis.indexOf(guiId) < 0) listed[rel].guis.push(guiId);
                    return;
                }
                listed[rel] = {
                    gui: guiId, guis: [guiId], assetId: asset.id, state: stateOfFile(asset, index, file), states: asset.states || [],
                    size: asset.size || null, nineSlice: asset.nine_slice || null, themeLayer: asset.theme_layer || "",
                    source: asset.source || "", sharedWith: asset.shared_with || [], notes: asset.notes || "",
                };
            });
        });
    });

    const previews = [];
    const unlisted = [];
    const byName = {};
    const sizeMismatch = [];

    files.filter(isImage).forEach((file) => {
        const rel = toPosix(path.relative(root, file));
        const name = path.basename(file);
        if (name.charAt(0) === "_") {
            previews.push(rel);
            return;
        }
        const info = listed[rel] || null;
        if (!info) unlisted.push(rel);
        const real = readImageSize(file);
        if (info && info.size && real && (info.size.w !== real.w || info.size.h !== real.h)) {
            sizeMismatch.push({ rel: rel, manifest: info.size.w + "x" + info.size.h, real: real.w + "x" + real.h });
        }
        const dirName = path.basename(path.dirname(file)).toLowerCase();
        if (!byName[name]) byName[name] = [];
        byName[name].push({
            rel: rel, sha1: sha1File(file), bytes: fs.statSync(file).size, w: real ? real.w : null, h: real ? real.h : null,
            langDir: LANG_CODES.indexOf(dirName) >= 0 ? dirName : "", info: info,
        });
    });

    const sprites = [];
    const conflicts = [];
    Object.keys(byName).sort().forEach((name) => {
        const copies = byName[name];
        const hashes = copies.map((c) => c.sha1).filter((h, i, arr) => arr.indexOf(h) === i);
        // Ảnh nằm trong folder ngôn ngữ (vi/, en/…) trùng tên là chủ ý → không coi là xung đột
        const isLangSplit = copies.every((c) => c.langDir !== "");
        if (hashes.length > 1 && !isLangSplit) {
            conflicts.push({ name: name, copies: copies.map((c) => ({ rel: c.rel, sha1: c.sha1, w: c.w, h: c.h })) });
        }
        hashes.forEach((hash) => {
            const same = copies.filter((c) => c.sha1 === hash);
            const first = same.filter((c) => c.info)[0] || same[0];
            const info = first.info || {};
            const alpha = alphaStats(path.join(root, first.rel));
            const hints = nameHints(name);
            if (alpha && alpha.corners.every((a) => a >= 250)) hints.push("opaqueCorners");
            sprites.push({
                name: name, rel: first.rel, copies: same.map((c) => c.rel), sha1: hash, bytes: first.bytes, w: first.w, h: first.h,
                langDir: first.langDir, assetId: info.assetId || "", state: info.state || "", states: info.states || [],
                nineSlice: info.nineSlice || null, themeLayer: info.themeLayer || "", source: info.source || "",
                guis: [].concat.apply([], same.map((c) => (c.info ? c.info.guis : []))).filter((g, i, arr) => arr.indexOf(g) === i).sort(),
                notes: info.notes || "", hints: hints,
                alpha: alpha ? { clearPct: alpha.clearPct, solidPct: alpha.solidPct, corners: alpha.corners } : null,
            });
        });
    });

    const similar = findSimilar(root, sprites);
    const top2 = top ? top.data : {};
    return {
        artDir: toPosix(root),
        manifest: top ? toPosix(path.relative(root, top.file)) : null,
        feature: top2.feature || "", artPrefix: top2.prefix || "", date: top2.date || "", canvas: top2.canvas || null,
        guis: guis, sprites: sprites, reuse: Object.keys(reuseByKey).sort().map((k) => reuseByKey[k]),
        conflicts: conflicts, unlisted: unlisted.sort(), missing: missing, sizeMismatch: sizeMismatch, previews: previews.sort(), similar: similar,
        docs: files.filter((f) => /\.(md|txt)$/i.test(f)).map((f) => toPosix(path.relative(root, f))).sort(),
    };
};

/** Lệch trung bình RGBA (0–255) trên các điểm có alpha ở ít nhất một ảnh; khác cỡ / không giải mã được → null */
const meanPixelDiff = (imageA, imageB) => {
    if (!imageA || !imageB || imageA.w !== imageB.w || imageA.h !== imageB.h) return null;
    let sum = 0;
    let count = 0;
    for (let y = 0; y < imageA.h; y++) {
        for (let x = 0; x < imageA.w; x++) {
            const alphaA = imageA.alphaAt(x, y);
            const alphaB = imageB.alphaAt(x, y);
            if (alphaA <= 5 && alphaB <= 5) continue;
            const rgbA = imageA.rgbAt(x, y) || [0, 0, 0];
            const rgbB = imageB.rgbAt(x, y) || [0, 0, 0];
            sum += (Math.abs(rgbA[0] - rgbB[0]) + Math.abs(rgbA[1] - rgbB[1]) + Math.abs(rgbA[2] - rgbB[2]) + Math.abs(alphaA - alphaB)) / 4;
            count++;
        }
    }
    return count === 0 ? 0 : Math.round(sum * 10 / count) / 10;
};

/** Cặp ảnh cùng kích thước gần trùng hình — art xuất trùng, hoặc trạng thái chỉ khác rất ít */
const findSimilar = (root, sprites) => {
    const bySize = {};
    sprites.forEach((sprite) => {
        if (!sprite.w || !sprite.h) return;
        const key = sprite.w + "x" + sprite.h;
        if (!bySize[key]) bySize[key] = [];
        bySize[key].push(sprite);
    });
    const pairs = [];
    Object.keys(bySize).forEach((key) => {
        const group = bySize[key];
        if (group.length < 2 || group.length > SIMILAR_MAX_GROUP) return;
        const images = group.map((sprite) => decodePng(path.join(root, sprite.rel)));
        for (let i = 0; i < group.length; i++) {
            for (let j = i + 1; j < group.length; j++) {
                const diff = meanPixelDiff(images[i], images[j]);
                if (diff != null && diff < SIMILAR_MEAN_DIFF) pairs.push({ a: group[i].rel, b: group[j].rel, meanDiff: diff });
            }
        }
    });
    return pairs;
};

const printArtSummary = (scan) => {
    const copyCount = scan.sprites.reduce((sum, s) => sum + s.copies.length, 0);
    console.log("Gói art: " + scan.artDir);
    console.log("  manifest: " + (scan.manifest || "KHÔNG CÓ — dựa vào tên file + tài liệu kèm theo") +
        (scan.artPrefix ? " | prefix art: " + scan.artPrefix : "") + (scan.date ? " | ngày: " + scan.date : ""));
    console.log("  GUI: " + scan.guis.length + " | ảnh khác nhau: " + scan.sprites.length + " (" + copyCount + " file) | dùng lại sprite có sẵn: " +
        scan.reuse.length + " | ảnh xem trước: " + scan.previews.length);
    console.log("");
    scan.sprites.forEach((s) => {
        const extra = [];
        if (s.states.length > 1) extra.push("state=" + s.state + " /" + s.states.join(","));
        if (s.nineSlice) extra.push("9slice L" + s.nineSlice.l + " R" + s.nineSlice.r + " T" + s.nineSlice.t + " B" + s.nineSlice.b);
        if (s.themeLayer) extra.push(s.themeLayer);
        if (s.langDir) extra.push("folder-ngôn-ngữ=" + s.langDir);
        if (s.hints.length > 0) extra.push("⚠ " + s.hints.join(","));
        console.log("  " + s.name + "  " + s.w + "x" + s.h + "  [" + s.guis.join(",") + "]" + (extra.length > 0 ? "  " + extra.join(" · ") : ""));
    });
    const section = (title, list, format) => {
        if (list.length === 0) return;
        console.log("\n" + title + ":");
        list.forEach((item) => console.log("  " + format(item)));
    };
    section("Dùng lại sprite có sẵn (art không xuất file)", scan.reuse, (r) => r.id + "  ← " + (r.reusePath || "?") + "  [" + r.guis.join(",") + "]");
    section("⚠ Cùng tên khác nội dung", scan.conflicts, (c) => c.name + ": " + c.copies.map((x) => x.rel).join(" ≠ "));
    section("⚠ Ảnh không có trong manifest", scan.unlisted, (u) => u);
    section("⚠ Manifest ghi nhưng thiếu file", scan.missing, (m) => m.rel + " (" + m.assetId + ")");
    section("⚠ Kích thước khác manifest", scan.sizeMismatch, (m) => m.rel + ": manifest " + m.manifest + ", thật " + m.real);
    section("⚠ Gần trùng hình (lệch trung bình < " + SIMILAR_MEAN_DIFF + "/255 — kiểm tra có phải trạng thái thừa)", scan.similar,
        (p) => p.a + "  ≈  " + p.b + "  " + (p.meanDiff === 0 ? "TRÙNG HÌNH" : "lệch TB " + p.meanDiff));
};
// #endregion

// #region scan-ui
const isResRef = (value) => value != null && typeof value === "object" && typeof value.Path === "string" && typeof value.Type === "string";

const scanUi = (uiDir) => {
    const root = path.resolve(uiDir);
    if (!fs.existsSync(root)) throw new Error("Không thấy folder UI: " + root);
    const uiFiles = fs.readdirSync(root).filter((f) => /\.json$/i.test(f)).sort();
    const usedBy = {};          // "textures/x.png" → ["File.node", ...]
    const uis = [];

    uiFiles.forEach((fileName) => {
        let data;
        try {
            data = readJson(path.join(root, fileName));
        } catch (e) {
            uis.push({ file: fileName, error: e.message });
            return;
        }
        const objectData = data && data.Content && data.Content.Content ? data.Content.Content.ObjectData : null;
        if (!objectData) return;        // không phải file UI Cocos Studio
        const uiName = fileName.replace(/\.json$/i, "");
        const nodes = [];
        const visit = (node, parentPath) => {
            const name = node.Name || "?";
            const nodePath = parentPath === "" ? name : parentPath + "/" + name;
            const refs = [];
            Object.keys(node).forEach((key) => {
                if (key === "FontResource" || !isResRef(node[key])) return;
                const ref = node[key];
                refs.push({ key: key, type: ref.Type, path: ref.Path, plist: ref.Plist || "" });
                if (ref.Type === "Normal") {
                    if (!usedBy[ref.Path]) usedBy[ref.Path] = [];
                    usedBy[ref.Path].push(uiName + "." + name);
                }
            });
            const size = node.Size || {};
            nodes.push({
                path: nodePath, name: name, ctype: String(node.ctype || "").replace(/ObjectData$/, ""),
                w: Math.round(size.X || 0), h: Math.round(size.Y || 0),
                // Cocos Studio lưu vùng giữa của 9-slice (gốc + rộng/cao); mép trái = x, mép trên = y
                scale9: node.Scale9Enable ? { x: node.Scale9OriginX || 0, y: node.Scale9OriginY || 0, w: node.Scale9Width || 0, h: node.Scale9Height || 0 } : null,
                refs: refs,
            });
            (node.Children || []).forEach((child) => visit(child, nodePath));
        };
        visit(objectData, "");
        uis.push({ file: fileName, nodes: nodes });
    });

    const texDir = path.join(root, "textures");
    const textures = listTextures(texDir).map((tex) => {
        const key = "textures/" + tex.rel;
        return Object.assign({}, tex, { usedBy: usedBy[key] || [] });
    });
    const missingRefs = Object.keys(usedBy).filter((p) => !fs.existsSync(path.join(root, p)))
        .map((p) => ({ path: p, usedBy: usedBy[p] }));
    return { uiDir: toPosix(root), uis: uis, textures: textures, missingRefs: missingRefs };
};

const printUiSummary = (scan) => {
    console.log("Folder UI: " + scan.uiDir);
    scan.uis.forEach((ui) => {
        console.log("\n" + ui.file + (ui.error ? "  ⚠ " + ui.error : ""));
        (ui.nodes || []).forEach((node) => {
            const refs = node.refs.filter((r) => r.type !== "Default");
            const isPlaceholder = node.refs.length > 0 && refs.length === 0;
            const depth = node.path.split("/").length - 1;
            const desc = refs.map((r) => (r.type === "PlistSubImage" ? "plist:" : "") + r.path).join(" | ");
            console.log("  " + new Array(depth + 1).join("  ") + node.name + " <" + node.ctype + "> " + node.w + "x" + node.h +
                (node.scale9 ? " 9slice(giữa " + node.scale9.x + "," + node.scale9.y + " " + node.scale9.w + "x" + node.scale9.h + ")" : "") +
                (desc ? "  " + desc : (isPlaceholder ? "  (ảnh mặc định)" : "")));
        });
    });
    console.log("\ntextures/ hiện có: " + scan.textures.length + " ảnh");
    scan.textures.forEach((tex) => {
        console.log("  " + tex.rel + "  " + tex.w + "x" + tex.h + (tex.usedBy.length > 0 ? "  ← " + tex.usedBy.join(", ") : "  (file UI không dùng)"));
    });
    if (scan.missingRefs.length > 0) {
        console.log("\n⚠ File UI trỏ tới ảnh không tồn tại:");
        scan.missingRefs.forEach((m) => console.log("  " + m.path + "  ← " + m.usedBy.join(", ")));
    }
};
// #endregion

// #region leftover
/** Ảnh trong textures/ không mang tiền tố của feature: file UI còn trỏ / chỉ code còn trỏ / không ai dùng */
const findLeftover = (uiDir, prefix, srcDir) => {
    const scan = scanUi(uiDir);
    const srcRoot = srcDir ? path.resolve(srcDir) : "";
    const sources = srcRoot !== "" && fs.existsSync(srcRoot)
        ? walk(srcRoot).filter((f) => /\.js$/i.test(f)).map((f) => ({ rel: toPosix(path.relative(srcRoot, f)), text: fs.readFileSync(f, "utf8") }))
        : [];
    const result = { usedByUi: [], usedByCode: [], unused: [], missingRefs: scan.missingRefs, scannedSources: sources.length };
    scan.textures.forEach((tex) => {
        const name = path.posix.basename(tex.rel);
        if (name.indexOf(prefix + "_") === 0) return;
        const code = sources.filter((s) => s.text.indexOf(name) >= 0).map((s) => s.rel);
        const item = { rel: tex.rel, usedBy: tex.usedBy, code: code };
        if (tex.usedBy.length > 0) result.usedByUi.push(item);
        else if (code.length > 0) result.usedByCode.push(item);
        else result.unused.push(item);
    });
    return result;
};

const printLeftover = (result) => {
    console.log("File UI còn trỏ (" + result.usedByUi.length + ") — giữ tới khi gắn xong:");
    result.usedByUi.forEach((i) => console.log("  " + i.rel + "  ← " + i.usedBy.join(", ") + (i.code.length > 0 ? "  [code: " + i.code.join(", ") + "]" : "")));
    console.log("Chỉ code còn trỏ (" + result.usedByCode.length + "):");
    result.usedByCode.forEach((i) => console.log("  " + i.rel + "  ← " + i.code.join(", ")));
    console.log("Không ai dùng (" + result.unused.length + "):");
    result.unused.forEach((i) => console.log("  " + i.rel));
    if (result.missingRefs.length > 0) {
        console.log("⚠ File UI trỏ tới ảnh không tồn tại:");
        result.missingRefs.forEach((m) => console.log("  " + m.path + "  ← " + m.usedBy.join(", ")));
    }
    console.log(result.scannedSources > 0
        ? "(Đã dò " + result.scannedSources + " file .js theo tên file nguyên vẹn — tên ghép chuỗi trong code thì tự soát thêm)"
        : "(Chưa dò code: thêm --src <thư mục src>)");
};
// #endregion

// #region lint
/**
 * @param {Array} items [{ rel, lang, kind, planned }] — rel tính từ textures/
 * @returns {{errors: String[], warnings: String[], langGroups: Array, stateGroups: Array, foreign: String[]}}
 */
const lintNames = (items, prefix, requiredLangs) => {
    const errors = [];
    const warnings = [];
    const langs = requiredLangs || DEFAULT_REQUIRED_LANGS;
    const byRel = {};
    items.forEach((item) => { byRel[item.rel] = item; });
    const report = (item, message) => (item.planned ? errors : warnings).push(item.rel + ": " + message);

    // Tên file
    const foreign = [];
    const baseNames = {};
    items.forEach((item) => {
        const name = path.posix.basename(item.rel);
        if (!/^[a-z0-9_]+\.(png|jpg)$/.test(name)) report(item, "tên chỉ được gồm a-z, 0-9, dấu gạch dưới, đuôi .png / .jpg");
        if (/__|^_|_\./.test(name)) report(item, "dấu gạch dưới thừa");
        if (prefix && name.indexOf(prefix + "_") !== 0) {
            foreign.push(item.rel);
            if (item.planned) errors.push(item.rel + ": thiếu tiền tố " + prefix + "_");
        }
        const tokens = tokensOf(name);
        if (tokens.length >= 2 && tokens[tokens.length - 1] === tokens[tokens.length - 2]) report(item, "lặp từ cuối (" + tokens[tokens.length - 1] + ")");
        if (!baseNames[name]) baseNames[name] = [];
        baseNames[name].push(item);
    });
    Object.keys(baseNames).forEach((name) => {
        const group = baseNames[name];
        if (group.length < 2) return;
        const target = group.some((g) => g.planned) ? errors : warnings;
        target.push(name + ": trùng tên ở nhiều folder (" + group.map((g) => g.rel).join(", ") + ")");
    });

    // Nhóm ngôn ngữ
    const langGroups = {};
    items.forEach((item) => {
        const tail = langTailOf(item.rel);
        const declared = item.lang || "";
        if (tail === "") {
            if (declared !== "" && declared !== "vi") report(item, "khai lang=" + declared + " nhưng tên không có đuôi _" + declared);
            return;
        }
        if (item.planned && declared === "") {
            errors.push(item.rel + ": tên kết thúc bằng _" + tail + " (mã ngôn ngữ) nhưng không phải ảnh theo ngôn ngữ — đổi từ này");
            return;
        }
        if (item.planned && declared !== tail) {
            errors.push(item.rel + ": khai lang=" + declared + " nhưng đuôi là _" + tail);
            return;
        }
        if (tail === "vi") {
            report(item, "ảnh tiếng Việt là ảnh gốc, không thêm đuôi _vi");
            return;
        }
        const base = dropLastToken(item.rel);
        if (!byRel[base]) {
            report(item, "có đuôi ngôn ngữ _" + tail + " nhưng thiếu ảnh gốc " + base);
            return;
        }
        if (!langGroups[base]) langGroups[base] = [];
        langGroups[base].push(tail);
    });
    items.forEach((item) => {
        if (item.kind === "text" && langTailOf(item.rel) === "" && !langGroups[item.rel]) langGroups[item.rel] = [];
    });
    const langGroupList = Object.keys(langGroups).sort().map((base) => {
        const have = langGroups[base];
        const lacking = langs.filter((l) => have.indexOf(l) < 0);
        if (lacking.length > 0) warnings.push(base + ": ảnh chữ thiếu bản " + lacking.map((l) => "_" + l).join(", "));
        return { base: base, langs: have, missing: lacking };
    });

    // Nhóm trạng thái / biến thể (thông tin cho bảng gắn ảnh + dev-art)
    const stems = {};
    items.forEach((item) => {
        if (langTailOf(item.rel) !== "") return;
        const tokens = tokensOf(item.rel);
        if (tokens.length < 3) return;
        const key = dropLastToken(item.rel).replace(/\.(png|jpg)$/, "");
        if (!stems[key]) stems[key] = [];
        stems[key].push(tokens[tokens.length - 1]);
    });
    const stateGroups = Object.keys(stems).sort().filter((key) => stems[key].length >= 2).map((key) => ({
        stem: key + "_", suffixes: stems[key].sort(), numeric: stems[key].every((s) => /^\d+$/.test(s)),
    }));

    return { errors: errors, warnings: warnings, langGroups: langGroupList, stateGroups: stateGroups, foreign: foreign };
};

const printLint = (result) => {
    result.errors.forEach((e) => console.log("LỖI   " + e));
    result.warnings.forEach((w) => console.log("CẢNH BÁO  " + w));
    if (result.langGroups.length > 0) {
        console.log("\nNhóm ảnh theo ngôn ngữ:");
        result.langGroups.forEach((g) => console.log("  " + g.base + "  có: vi" + g.langs.map((l) => ", " + l).join("") +
            (g.missing.length > 0 ? "  thiếu: " + g.missing.join(", ") : "")));
    }
    if (result.stateGroups.length > 0) {
        console.log("\nNhóm cùng tên khác đuôi (trạng thái / biến thể):");
        result.stateGroups.forEach((g) => console.log("  " + g.stem + "{" + g.suffixes.join(", ") + "}" + (g.numeric ? "  (đánh số — có thể không phải trạng thái)" : "")));
    }
    if (result.foreign.length > 0) {
        console.log("\nẢnh ngoài tiền tố (mượn tạm / còn sót):");
        result.foreign.forEach((f) => console.log("  " + f));
    }
    console.log("\n" + result.errors.length + " lỗi, " + result.warnings.length + " cảnh báo");
};
// #endregion

// #region diff
/** So gói art mới với lần chuẩn hóa trước: unchanged / changed / new / removed */
const diffArt = (artDir, options) => {
    const scan = scanArt(artDir);
    let entries;
    let notUsed = [];
    let hasMap = false;
    if (options.map && fs.existsSync(options.map)) {
        const map = readJson(options.map);
        entries = map.entries || [];
        notUsed = map.notUsed || [];
        hasMap = true;
    } else if (options.textures) {
        // Không có art-map: ảnh được copy nguyên byte nên dựng lại quan hệ bằng mã băm
        entries = listTextures(options.textures).map((tex) => ({ target: tex.rel, sha1: tex.sha1, source: "" }));
    } else {
        throw new Error("diff cần --map <art-map.json> (có tồn tại) hoặc --textures <texturesDir>");
    }
    const byHash = {};
    const bySourceName = {};
    entries.forEach((entry) => {
        if (!byHash[entry.sha1]) byHash[entry.sha1] = [];
        byHash[entry.sha1].push(entry);
        if (entry.source && entry.source.indexOf("repo:") !== 0) {
            const name = path.posix.basename(toPosix(entry.source));
            if (!bySourceName[name]) bySourceName[name] = [];
            bySourceName[name].push(entry);
        }
    });

    const notUsedByName = {};
    notUsed.forEach((n) => { notUsedByName[path.posix.basename(toPosix(n.source))] = n; });
    const result = { hasMap: hasMap, unchanged: [], changed: [], added: [], removed: [], notUsed: [], conflicts: scan.conflicts };
    const artNames = {};
    const artHashes = {};
    scan.sprites.forEach((sprite) => {
        artNames[sprite.name] = true;
        artHashes[sprite.sha1] = true;
        if (byHash[sprite.sha1]) {
            result.unchanged.push({ source: sprite.rel, targets: byHash[sprite.sha1].map((e) => e.target) });
        } else if (bySourceName[sprite.name]) {
            const before = bySourceName[sprite.name];
            result.changed.push({
                source: sprite.rel, targets: before.map((e) => e.target), w: sprite.w, h: sprite.h, nineSlice: sprite.nineSlice,
                before: before.map((e) => ({ target: e.target, w: e.w, h: e.h, nineSlice: e.nineSlice || null })),
            });
        } else if (notUsedByName[sprite.name]) {
            const decided = notUsedByName[sprite.name];
            result.notUsed.push({ source: sprite.rel, reason: decided.reason, isChanged: decided.sha1 !== "" && decided.sha1 !== sprite.sha1 });
        } else {
            result.added.push({ source: sprite.rel, w: sprite.w, h: sprite.h, assetId: sprite.assetId, state: sprite.state, guis: sprite.guis });
        }
    });
    if (hasMap) {
        entries.forEach((entry) => {
            if (!entry.source || entry.source.indexOf("repo:") === 0) return;
            const name = path.posix.basename(toPosix(entry.source));
            if (!artNames[name] && !artHashes[entry.sha1]) result.removed.push({ target: entry.target, source: entry.source });
        });
    }
    return result;
};

const printDiff = (result) => {
    if (!result.hasMap) console.log("(Không có art-map — so bằng mã băm với textures/: ảnh art đổi nội dung sẽ nằm ở mục «mới», tự đối chiếu tên)\n");
    console.log("Không đổi: " + result.unchanged.length);
    console.log("Đổi nội dung (ghi đè, giữ tên): " + result.changed.length);
    const nineText = (n) => (n ? [n.l, n.r, n.t, n.b].join("/") : "—");
    result.changed.forEach((c) => {
        (c.before || c.targets.map((t) => ({ target: t }))).forEach((b) => {
            const sizeChanged = b.w != null && (b.w !== c.w || b.h !== c.h);
            const nineChanged = b.nineSlice !== undefined && nineText(b.nineSlice) !== nineText(c.nineSlice);
            console.log("  " + c.source + "  → " + b.target +
                (sizeChanged ? "  ⚠ cỡ " + b.w + "x" + b.h + " → " + c.w + "x" + c.h : "") +
                (nineChanged ? "  ⚠ 9-slice " + nineText(b.nineSlice) + " → " + nineText(c.nineSlice) : ""));
        });
    });
    console.log("Mới (cần đặt tên + gắn): " + result.added.length);
    result.added.forEach((a) => console.log("  " + a.source + "  " + a.w + "x" + a.h + (a.state ? "  state=" + a.state : "")));
    if (result.notUsed.length > 0) {
        console.log("Không dùng (đã quyết lần trước): " + result.notUsed.length);
        result.notUsed.forEach((n) => console.log("  " + n.source + (n.isChanged ? "  ⚠ art đổi nội dung — xem lại quyết định" : "") + (n.reason ? "  (" + n.reason + ")" : "")));
    }
    console.log("Art đã bỏ (chỉ báo, không xóa): " + result.removed.length);
    result.removed.forEach((r) => console.log("  " + r.target + "  (trước từ " + r.source + ")"));
    if (result.conflicts.length > 0) console.log("⚠ Cùng tên khác nội dung trong gói: " + result.conflicts.map((c) => c.name).join(", "));
    if (result.added.length > 0 && result.removed.length > 0) {
        console.log("\nCó cả ảnh mới lẫn ảnh bị bỏ: thường là art đổi cấu trúc / đổi tên — đối chiếu từng cặp, kiểm tra tên cũ đã có ai dùng chưa trước khi đặt tên mới.");
    }
};
// #endregion

// #region apply
const resolveSource = (source, artDir) => {
    if (source.indexOf("repo:") === 0) return path.resolve(process.cwd(), source.slice(5));
    return path.isAbsolute(source) ? source : path.join(artDir, source);
};

const applyPlan = (planFile, isDryRun) => {
    const plan = readJson(planFile);
    ["prefix", "artDir", "texturesDir", "entries"].forEach((key) => {
        if (plan[key] == null) throw new Error("plan thiếu trường " + key);
    });
    const artDir = path.resolve(plan.artDir);
    const texDir = path.resolve(plan.texturesDir);
    const mapFile = plan.mapFile ? path.resolve(plan.mapFile) : null;
    const prevMap = mapFile && fs.existsSync(mapFile) ? readJson(mapFile) : { entries: [] };
    const prevByTarget = {};
    (prevMap.entries || []).forEach((entry) => { prevByTarget[entry.target] = entry; });

    const errors = [];
    const actions = [];
    const targets = {};
    plan.entries.forEach((entry) => {
        if (!entry.source || !entry.target) {
            errors.push("entry thiếu source / target: " + JSON.stringify(entry));
            return;
        }
        if (targets[entry.target]) errors.push(entry.target + ": 2 nguồn cùng đích (" + targets[entry.target] + ", " + entry.source + ")");
        targets[entry.target] = entry.source;
        const src = resolveSource(entry.source, artDir);
        if (!fs.existsSync(src)) {
            errors.push(entry.target + ": không thấy nguồn " + src);
            return;
        }
        if (path.extname(src).toLowerCase() !== path.extname(entry.target).toLowerCase()) {
            errors.push(entry.target + ": đuôi file khác nguồn (" + path.basename(src) + ") — skill chỉ copy, không đổi định dạng");
            return;
        }
        const srcHash = sha1File(src);
        const dst = path.join(texDir, entry.target);
        let action = "new";
        if (fs.existsSync(dst)) {
            const dstHash = sha1File(dst);
            const prev = prevByTarget[entry.target];
            if (dstHash === srcHash) action = "unchanged";
            else if (prev && prev.sha1 === dstHash) action = "update";
            else if (entry.overwrite === true) action = "overwrite";
            else {
                errors.push(entry.target + ": đích đã có file khác nội dung và không do lần chuẩn hóa trước tạo ra — đổi tên đích, hoặc đặt \"overwrite\": true sau khi user đồng ý");
                return;
            }
        }
        actions.push({ entry: entry, src: src, dst: dst, sha1: srcHash, action: action });
    });

    // Kiểm tra tên trên toàn bộ textures/ sau khi áp dụng
    const existing = fs.existsSync(texDir) ? listTextures(texDir) : [];
    const items = existing.filter((tex) => !targets[tex.rel]).map((tex) => ({ rel: tex.rel, lang: "", kind: "", planned: false }))
        .concat(plan.entries.filter((e) => e.target).map((e) => ({ rel: e.target, lang: e.lang || "", kind: e.kind || "", planned: true })));
    const lint = lintNames(items, plan.prefix, plan.langs);
    lint.errors.forEach((e) => errors.push(e));

    if (errors.length > 0) {
        errors.forEach((e) => console.log("LỖI   " + e));
        console.log("\n" + errors.length + " lỗi — chưa copy file nào.");
        return 1;
    }
    actions.forEach((a) => console.log((isDryRun ? "[thử] " : "") + a.action.toUpperCase() + "  " + a.entry.target + "  ← " + a.entry.source));
    lint.warnings.forEach((w) => console.log("CẢNH BÁO  " + w));
    if (isDryRun) {
        console.log("\nChạy thử: chưa copy file nào.");
        return 0;
    }

    const today = new Date().toISOString().slice(0, 10);
    const newEntries = actions.map((a) => {
        if (a.action !== "unchanged") {
            fs.mkdirSync(path.dirname(a.dst), { recursive: true });
            fs.copyFileSync(a.src, a.dst);
            if (sha1File(a.dst) !== a.sha1) throw new Error("Copy lỗi (mã băm khác nguồn): " + a.dst);
        }
        const size = readImageSize(a.dst);
        const prev = prevByTarget[a.entry.target];
        const e = a.entry;
        return {
            target: e.target, source: toPosix(e.source), sha1: a.sha1, bytes: fs.statSync(a.dst).size,
            w: size ? size.w : null, h: size ? size.h : null,
            assetId: e.assetId || "", kind: e.kind || "sprite", variant: e.variant || "", state: e.state || "", lang: e.lang || "",
            nineSlice: e.nineSlice || null, nodes: e.nodes || [], note: e.note || "",
            since: prev && prev.since ? prev.since : today,
            updated: a.action === "unchanged" && prev ? (prev.updated || today) : today,
        };
    });
    // Ảnh của art đã quyết không dùng: nhớ mã băm để lần cập nhật sau không hỏi lại
    const notUsedNow = (plan.notUsed || []).map((n) => {
        const src = resolveSource(n.source, artDir);
        return { source: toPosix(n.source), reason: n.reason || "", sha1: fs.existsSync(src) ? sha1File(src) : "" };
    });
    const notUsedNames = notUsedNow.map((n) => path.posix.basename(n.source));
    const notUsed = (prevMap.notUsed || []).filter((n) => notUsedNames.indexOf(path.posix.basename(n.source)) < 0).concat(notUsedNow);
    if (mapFile) {
        // Giữ entry cũ không nằm trong plan lần này, miễn file còn trên đĩa
        const kept = (prevMap.entries || []).filter((entry) => !targets[entry.target] && fs.existsSync(path.join(texDir, entry.target)));
        const entries = kept.concat(newEntries).sort((a, b) => a.target.localeCompare(b.target));
        writeOut({
            feature: plan.feature || prevMap.feature || "", prefix: plan.prefix, artPrefix: plan.artPrefix || prevMap.artPrefix || "",
            artDir: toPosix(plan.artDir), texturesDir: toPosix(plan.texturesDir), updated: today, entries: entries, notUsed: notUsed,
        }, mapFile);
    }
    const count = (name) => actions.filter((a) => a.action === name).length;
    console.log("\nXong: " + count("new") + " mới, " + (count("update") + count("overwrite")) + " ghi đè, " + count("unchanged") + " không đổi.");
    return 0;
};
// #endregion

// #region CLI
const parseArgs = (argv) => {
    const args = { _: [] };
    for (let i = 0; i < argv.length; i++) {
        const arg = argv[i];
        if (arg === "--dry-run") args.dryRun = true;
        else if (arg.indexOf("--") === 0) args[arg.slice(2)] = argv[++i];
        else args._.push(arg);
    }
    return args;
};

const main = () => {
    const command = process.argv[2];
    const args = parseArgs(process.argv.slice(3));
    const target = args._[0];
    const usage = "Dùng: node art_intake.js <scan-art|scan-ui|lint|diff|apply|probe|leftover> <đường dẫn> [tùy chọn] — xem đầu file";
    if (!command || !target) {
        console.log(usage);
        return 1;
    }
    switch (command) {
        case "scan-art": {
            const scan = scanArt(target);
            printArtSummary(scan);
            writeOut(scan, args.out);
            return 0;
        }
        case "scan-ui": {
            const scan = scanUi(target);
            printUiSummary(scan);
            writeOut(scan, args.out);
            return 0;
        }
        case "lint": {
            if (!args.prefix) throw new Error("lint cần --prefix <tiền tố>");
            const items = listTextures(target).map((tex) => ({ rel: tex.rel, lang: langTailOf(tex.rel), kind: "", planned: false }));
            const result = lintNames(items, args.prefix, args.langs ? args.langs.split(",") : null);
            printLint(result);
            return result.errors.length > 0 ? 1 : 0;
        }
        case "diff": {
            const result = diffArt(target, { map: args.map, textures: args.textures });
            printDiff(result);
            writeOut(result, args.out);
            return 0;
        }
        case "apply":
            return applyPlan(target, !!args.dryRun);
        case "probe":
            return probeImage(target, args._.slice(1));
        case "leftover": {
            if (!args.prefix) throw new Error("leftover cần --prefix <tiền tố>");
            const result = findLeftover(target, args.prefix, args.src);
            printLeftover(result);
            writeOut(result, args.out);
            return 0;
        }
        default:
            console.log(usage);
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

module.exports = {
    scanArt: scanArt, scanUi: scanUi, lintNames: lintNames, diffArt: diffArt, applyPlan: applyPlan, listTextures: listTextures,
    decodePng: decodePng, alphaStats: alphaStats, findLeftover: findLeftover, meanPixelDiff: meanPixelDiff,
};
// #endregion
