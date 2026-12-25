#!/usr/bin/env node
/**
 * Test cho art_intake.js — dựng gói art giả trong thư mục tạm của hệ điều hành rồi chạy đủ scan / lint / apply / diff.
 *   node test_art_intake.js
 */
"use strict";

const assert = require("assert");
const fs = require("fs");
const os = require("os");
const zlib = require("zlib");
const path = require("path");
const intake = require("./art_intake.js");

// #region Fixture
const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), "art-intake-test-"));
const artDir = path.join(tmpRoot, "art");
const uiDir = path.join(tmpRoot, "ui");
const texDir = path.join(uiDir, "textures");
const mapFile = path.join(tmpRoot, "docs", "art-map.json");

/** PNG tối thiểu: chữ ký + IHDR đủ để đọc kích thước; seed làm nội dung (mã băm) khác nhau */
const fakePng = (w, h, seed) => {
    const buf = Buffer.alloc(40);
    buf.writeUInt32BE(0x89504e47, 0);
    buf.writeUInt32BE(0x0d0a1a0a, 4);
    buf.writeUInt32BE(13, 8);
    buf.write("IHDR", 12, "ascii");
    buf.writeUInt32BE(w, 16);
    buf.writeUInt32BE(h, 20);
    buf.write(String(seed), 24, "ascii");
    return buf;
};

/** PNG RGBA thật (giải mã được): pixels = mảng hàng, mỗi hàng là mảng [r, g, b, a] */
const realPng = (pixels) => {
    const h = pixels.length;
    const w = pixels[0].length;
    const chunk = (type, data) => {
        const head = Buffer.alloc(8);
        head.writeUInt32BE(data.length, 0);
        head.write(type, 4, "ascii");
        return Buffer.concat([head, data, Buffer.alloc(4)]);      // CRC để 0 — bộ đọc không kiểm
    };
    const ihdr = Buffer.alloc(13);
    ihdr.writeUInt32BE(w, 0);
    ihdr.writeUInt32BE(h, 4);
    ihdr[8] = 8;
    ihdr[9] = 6;
    const raw = Buffer.concat(pixels.map((row) => Buffer.from([0].concat([].concat.apply([], row)))));
    const signature = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
    return Buffer.concat([signature, chunk("IHDR", ihdr), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
};

const put = (file, data) => {
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, typeof data === "string" || Buffer.isBuffer(data) ? data : JSON.stringify(data, null, 1));
};

const buildFixture = () => {
    put(path.join(artDir, "manifest.json"), { feature: "demo", prefix: "dm", date: "2026-01-01", guis: [{ gui: "GUI_01" }, { gui: "GUI_02" }] });
    put(path.join(artDir, "GUI_01_Main", "gui_manifest.json"), {
        gui: "GUI_01",
        assets: [
            { id: "dm_panel_th", files: ["dm_panel_th.png"], size: { w: 100, h: 50 }, states: ["default"], theme_layer: "themed", source: "new" },
            { id: "dm_card", files: ["dm_card_locked.png", "dm_card_claimed.png"], size: { w: 20, h: 20 }, states: ["locked", "claimed"], source: "new" },
            { id: "dm_fill", files: ["dm_fill_fill.png"], size: { w: 30, h: 8 }, nine_slice: { l: 4, r: 4, t: 0, b: 0 }, states: ["fill"], source: "new", shared_with: ["GUI_02"] },
            { id: "common_btn", files: [], size: { w: 60, h: 60 }, states: ["default"], source: "reuse:content_art/png/common/CommonContent/common_btn.png", reuse_path: "content_art/png/common/CommonContent/common_btn.png" },
            { id: "dm_gone", files: ["dm_gone.png"], size: { w: 5, h: 5 }, states: ["default"], source: "new" },
        ],
        texts: [{ text: "Tiêu đề" }],
        recompose: { layers: [] },
    });
    put(path.join(artDir, "GUI_02_Bar", "gui_manifest.json"), {
        gui: "GUI_02",
        assets: [{ id: "dm_fill", files: ["dm_fill_fill.png"], size: { w: 30, h: 8 }, states: ["fill"], source: "new" }],
    });
    put(path.join(artDir, "GUI_01_Main", "dm_panel_th.png"), fakePng(100, 50, "panel"));
    put(path.join(artDir, "GUI_01_Main", "dm_card_locked.png"), fakePng(20, 20, "locked"));
    put(path.join(artDir, "GUI_01_Main", "dm_card_claimed.png"), fakePng(22, 24, "claimed"));   // lệch kích thước manifest
    put(path.join(artDir, "GUI_01_Main", "dm_fill_fill.png"), fakePng(30, 8, "fill"));
    put(path.join(artDir, "GUI_02_Bar", "dm_fill_fill.png"), fakePng(30, 8, "fill"));          // bản sao y hệt
    put(path.join(artDir, "GUI_01_Main", "_preview_default.png"), fakePng(1280, 640, "preview"));
    put(path.join(artDir, "GUI_01_Main", "dm_stray.png"), fakePng(9, 9, "stray"));             // không có trong manifest
    // dm_gone.png cố ý không tạo → missing

    put(path.join(uiDir, "DemoMainGui.json"), {
        Content: { Content: { ObjectData: {
            Name: "Layer", ctype: "LayerObjectData", Size: { X: 1136, Y: 640 },
            Children: [
                { Name: "image_Bg", ctype: "ImageViewObjectData", Size: { X: 100, Y: 50 }, FileData: { Type: "Normal", Path: "textures/old_bg.png", Plist: "" },
                  Children: [
                      { Name: "image_Fill", ctype: "ImageViewObjectData", Size: { X: 30, Y: 8 }, Scale9Enable: true, Scale9OriginX: 4, Scale9OriginY: 0, Scale9Width: 22, Scale9Height: 8,
                        FileData: { Type: "Normal", Path: "textures/missing_file.png", Plist: "" } },
                      { Name: "btn_Close", ctype: "ButtonObjectData", Size: { X: 60, Y: 60 }, FontResource: { Type: "Normal", Path: "font.ttf", Plist: "" },
                        NormalFileData: { Type: "PlistSubImage", Path: "common_btn.png", Plist: "CommonContent.plist" } },
                  ] },
            ],
        } } },
    });
    put(path.join(uiDir, "not_ui.json"), { hello: 1 });
    put(path.join(texDir, "old_bg.png"), fakePng(100, 50, "old"));
};

const basePlan = (entries) => ({
    feature: "demo", prefix: "demo", artPrefix: "dm", artDir: artDir, texturesDir: texDir, mapFile: mapFile, entries: entries,
});

const writePlan = (plan) => {
    const file = path.join(tmpRoot, "plan.json");
    put(file, plan);
    return file;
};

const GOOD_ENTRIES = [
    { source: "GUI_01_Main/dm_panel_th.png", target: "bg/demo_bg_treasure.png", assetId: "dm_panel_th", kind: "bg", variant: "treasure" },
    { source: "GUI_01_Main/dm_card_locked.png", target: "demo_slot_bg_locked.png", assetId: "dm_card", state: "locked", nodes: ["DemoMainGui.image_Bg"] },
    { source: "GUI_01_Main/dm_card_claimed.png", target: "demo_slot_bg_claimed.png", assetId: "dm_card", state: "claimed" },
    { source: "GUI_01_Main/dm_fill_fill.png", target: "demo_progress_bar.png", assetId: "dm_fill", nineSlice: { l: 4, r: 4, t: 0, b: 0 } },
];
// #endregion

// #region Runner
let passed = 0;
const quiet = (fn) => {
    const log = console.log;
    const lines = [];
    console.log = (...args) => lines.push(args.join(" "));
    try {
        return { value: fn(), out: lines.join("\n") };
    } finally {
        console.log = log;
    }
};

const test = (name, fn) => {
    try {
        fn();
        passed++;
        console.log("ok   " + name);
    } catch (e) {
        console.log("FAIL " + name + "\n     " + e.message);
        process.exitCode = 1;
    }
};
// #endregion

// #region Tests
buildFixture();

test("scan-art: gộp bản sao, tách ảnh xem trước, báo thiếu / thừa / lệch kích thước", () => {
    const scan = intake.scanArt(artDir);
    assert.strictEqual(scan.artPrefix, "dm");
    assert.strictEqual(scan.guis.length, 2);
    assert.deepStrictEqual(scan.sprites.map((s) => s.name), ["dm_card_claimed.png", "dm_card_locked.png", "dm_fill_fill.png", "dm_panel_th.png", "dm_stray.png"]);
    const fill = scan.sprites.filter((s) => s.name === "dm_fill_fill.png")[0];
    assert.strictEqual(fill.copies.length, 2);
    assert.deepStrictEqual(fill.guis, ["GUI_01", "GUI_02"]);
    assert.deepStrictEqual(fill.hints, ["repeatTail"]);
    assert.deepStrictEqual(scan.sprites.filter((s) => s.name === "dm_panel_th.png")[0].hints, ["langTail:th"]);
    assert.strictEqual(scan.sprites.filter((s) => s.name === "dm_card_claimed.png")[0].state, "claimed");
    assert.deepStrictEqual(scan.previews, ["GUI_01_Main/_preview_default.png"]);
    assert.deepStrictEqual(scan.unlisted, ["GUI_01_Main/dm_stray.png"]);
    assert.deepStrictEqual(scan.missing.map((m) => m.rel), ["GUI_01_Main/dm_gone.png"]);
    assert.deepStrictEqual(scan.sizeMismatch.map((m) => m.rel), ["GUI_01_Main/dm_card_claimed.png"]);
    assert.deepStrictEqual(scan.reuse.map((r) => r.id), ["common_btn"]);
    assert.strictEqual(scan.conflicts.length, 0);
});

test("scan-art: nhận folder cha của gói, và gói không có manifest", () => {
    assert.strictEqual(intake.scanArt(tmpRoot).manifest, "art/manifest.json");
    const bare = path.join(tmpRoot, "bare");
    put(path.join(bare, "a_title_en.png"), fakePng(4, 4, "x"));
    const scan = intake.scanArt(bare);
    assert.strictEqual(scan.manifest, null);
    assert.deepStrictEqual(scan.sprites[0].hints, ["langTail:en", "textHint"]);
});

test("scan-art: cùng tên khác nội dung là xung đột, trừ khi chia theo folder ngôn ngữ", () => {
    const dir = path.join(tmpRoot, "conflict");
    put(path.join(dir, "A", "x_icon.png"), fakePng(4, 4, "1"));
    put(path.join(dir, "B", "x_icon.png"), fakePng(4, 4, "2"));
    put(path.join(dir, "vi", "x_title.png"), fakePng(4, 4, "3"));
    put(path.join(dir, "en", "x_title.png"), fakePng(4, 4, "4"));
    const scan = intake.scanArt(dir);
    assert.deepStrictEqual(scan.conflicts.map((c) => c.name), ["x_icon.png"]);
    assert.deepStrictEqual(scan.sprites.filter((s) => s.name === "x_title.png").map((s) => s.langDir).sort(), ["en", "vi"]);
});

test("alpha: điểm trong suốt còn màu không bị coi là dính nền; ảnh 4 góc đặc được đánh dấu", () => {
    const CLEAR = [200, 30, 30, 0];      // còn màu nhưng alpha 0 — công cụ xem ảnh có thể vẫn hiện
    const SOLID = [10, 200, 10, 255];
    const dir = path.join(tmpRoot, "alpha");
    put(path.join(dir, "x_frame.png"), realPng([[CLEAR, CLEAR, CLEAR], [CLEAR, SOLID, CLEAR], [CLEAR, CLEAR, CLEAR]]));
    put(path.join(dir, "x_block.png"), realPng([[SOLID, SOLID], [SOLID, SOLID]]));
    const frame = intake.alphaStats(path.join(dir, "x_frame.png"));
    assert.deepStrictEqual(frame, { w: 3, h: 3, clearPct: 89, solidPct: 11, corners: [0, 0, 0, 0] });
    const image = intake.decodePng(path.join(dir, "x_frame.png"));
    assert.deepStrictEqual(image.rgbAt(0, 0), [200, 30, 30]);
    assert.strictEqual(image.alphaAt(1, 1), 255);
    const scan = intake.scanArt(dir);
    assert.deepStrictEqual(scan.sprites.map((s) => s.name + ":" + s.hints.join(",")), ["x_block.png:opaqueCorners", "x_frame.png:"]);
    assert.strictEqual(intake.alphaStats(path.join(artDir, "GUI_01_Main", "dm_panel_th.png")), null, "PNG giả không giải mã được thì trả null, không ném lỗi");
});

test("scan-art: ảnh ở _shared/ gom đủ GUI; trạng thái gần trùng hình được báo", () => {
    const dir = path.join(tmpRoot, "shared");
    const CLEAR = [0, 0, 0, 0];
    const card = (c) => realPng([[CLEAR, c, c, CLEAR], [c, c, c, c], [CLEAR, c, c, CLEAR]]);
    put(path.join(dir, "_shared", "s_card_locked.png"), card([240, 190, 90, 255]));
    put(path.join(dir, "_shared", "s_card_claimable.png"), card([244, 193, 92, 255]));     // chỉ sáng hơn chút
    put(path.join(dir, "_shared", "s_card_claimed.png"), card([120, 90, 60, 255]));
    const asset = {
        id: "s_card", source: "new", states: ["locked", "claimable", "claimed"],
        files: ["../_shared/s_card_locked.png", "../_shared/s_card_claimable.png", "../_shared/s_card_claimed.png"],
    };
    put(path.join(dir, "GUI_01_A", "gui_manifest.json"), { gui: "GUI_01", assets: [asset] });
    put(path.join(dir, "GUI_02_B", "gui_manifest.json"), { gui: "GUI_02", assets: [asset] });
    const scan = intake.scanArt(dir);
    assert.deepStrictEqual(scan.sprites.map((s) => s.name + ":" + s.state + ":" + s.guis.join(",")), [
        "s_card_claimable.png:claimable:GUI_01,GUI_02", "s_card_claimed.png:claimed:GUI_01,GUI_02", "s_card_locked.png:locked:GUI_01,GUI_02",
    ]);
    assert.deepStrictEqual(scan.unlisted, []);
    assert.deepStrictEqual(scan.similar.map((p) => p.a + "~" + p.b), ["_shared/s_card_claimable.png~_shared/s_card_locked.png"]);
    assert.ok(scan.similar[0].meanDiff > 0 && scan.similar[0].meanDiff < 12);
});

test("scan-ui: node, ảnh đang dùng, 9-slice, bỏ FontResource và json không phải UI", () => {
    const scan = intake.scanUi(uiDir);
    assert.strictEqual(scan.uis.length, 1);
    const nodes = scan.uis[0].nodes;
    assert.deepStrictEqual(nodes.map((n) => n.name), ["Layer", "image_Bg", "image_Fill", "btn_Close"]);
    assert.deepStrictEqual(nodes[2].scale9, { x: 4, y: 0, w: 22, h: 8 });
    assert.deepStrictEqual(nodes[3].refs, [{ key: "NormalFileData", type: "PlistSubImage", path: "common_btn.png", plist: "CommonContent.plist" }]);
    assert.deepStrictEqual(scan.textures.map((t) => t.rel + "|" + t.usedBy.join(",")), ["old_bg.png|DemoMainGui.image_Bg"]);
    assert.deepStrictEqual(scan.missingRefs.map((m) => m.path), ["textures/missing_file.png"]);
});

test("lint: tiền tố, ký tự, lặp từ, trùng tên, đuôi ngôn ngữ", () => {
    const item = (rel, lang, kind) => ({ rel: rel, lang: lang || "", kind: kind || "", planned: true });
    const errorsOf = (items) => intake.lintNames(items, "demo").errors.join("\n");
    assert.ok(/thiếu tiền tố/.test(errorsOf([item("dm_bg.png")])));
    assert.ok(/a-z, 0-9/.test(errorsOf([item("demo_Bg.png")])));
    assert.ok(/lặp từ cuối/.test(errorsOf([item("demo_fill_fill.png")])));
    assert.ok(/trùng tên/.test(errorsOf([item("bg/demo_bg.png"), item("popup/demo_bg.png")])));
    assert.ok(/mã ngôn ngữ/.test(errorsOf([item("demo_bg_th.png")])), "theme th không được đứng cuối tên");
    assert.ok(/thiếu ảnh gốc/.test(errorsOf([item("demo_text_title_en.png", "en", "text")])));
    assert.ok(/không thêm đuôi _vi/.test(errorsOf([item("demo_text_title_vi.png", "vi", "text")])));
    const ok = intake.lintNames([item("demo_text_title.png", "", "text"), item("demo_text_title_en.png", "en", "text"), item("demo_bg_treasure.png")], "demo");
    assert.deepStrictEqual(ok.errors, []);
    assert.deepStrictEqual(ok.langGroups, [{ base: "demo_text_title.png", langs: ["en"], missing: ["th", "mm"] }]);
    assert.ok(/thiếu bản _th, _mm/.test(ok.warnings.join("\n")));
    const single = intake.lintNames([item("demo_text_title.png", "", "text")], "demo");
    assert.deepStrictEqual(single.langGroups[0].missing, ["en", "th", "mm"], "ảnh chữ chỉ có 1 ngôn ngữ vẫn phải báo thiếu");
});

test("lint: file có sẵn trên đĩa chỉ cảnh báo, và gom nhóm trạng thái", () => {
    const disk = (rel) => ({ rel: rel, lang: "", kind: "", planned: false });
    const result = intake.lintNames([disk("bp_title_rare_th.png"), disk("demo_slot_bg_locked.png"), disk("demo_slot_bg_claimed.png"), disk("demo_step_1.png"), disk("demo_step_2.png")], "demo");
    assert.deepStrictEqual(result.errors, []);
    assert.deepStrictEqual(result.foreign, ["bp_title_rare_th.png"]);
    assert.deepStrictEqual(result.stateGroups, [
        { stem: "demo_slot_bg_", suffixes: ["claimed", "locked"], numeric: false },
        { stem: "demo_step_", suffixes: ["1", "2"], numeric: true },
    ]);
});

test("apply: plan lỗi thì không copy file nào", () => {
    const plan = basePlan([
        { source: "GUI_01_Main/dm_panel_th.png", target: "demo_bg_th.png" },
        { source: "GUI_01_Main/khong_co.png", target: "demo_x.png" },
        { source: "GUI_01_Main/dm_card_locked.png", target: "demo_card.jpg" },
    ]);
    const run = quiet(() => intake.applyPlan(writePlan(plan), false));
    assert.strictEqual(run.value, 1);
    assert.ok(/mã ngôn ngữ/.test(run.out) && /không thấy nguồn/.test(run.out) && /đuôi file khác nguồn/.test(run.out));
    assert.deepStrictEqual(fs.readdirSync(texDir), ["old_bg.png"]);
    assert.ok(!fs.existsSync(mapFile));
});

test("apply: chạy thử không ghi gì; chạy thật copy nguyên byte và ghi art-map", () => {
    const planFile = writePlan(basePlan(GOOD_ENTRIES));
    assert.strictEqual(quiet(() => intake.applyPlan(planFile, true)).value, 0);
    assert.ok(!fs.existsSync(path.join(texDir, "demo_progress_bar.png")));
    assert.strictEqual(quiet(() => intake.applyPlan(planFile, false)).value, 0);
    assert.ok(fs.readFileSync(path.join(texDir, "bg", "demo_bg_treasure.png")).equals(fs.readFileSync(path.join(artDir, "GUI_01_Main", "dm_panel_th.png"))));
    assert.ok(fs.existsSync(path.join(texDir, "old_bg.png")), "không được xóa ảnh cũ");
    const map = JSON.parse(fs.readFileSync(mapFile, "utf8"));
    assert.deepStrictEqual(map.entries.map((e) => e.target), ["bg/demo_bg_treasure.png", "demo_progress_bar.png", "demo_slot_bg_claimed.png", "demo_slot_bg_locked.png"]);
    const claimed = map.entries.filter((e) => e.target === "demo_slot_bg_claimed.png")[0];
    assert.strictEqual(claimed.w + "x" + claimed.h, "22x24");
    assert.strictEqual(claimed.state, "claimed");
    const again = quiet(() => intake.applyPlan(planFile, false));
    assert.ok(/4 không đổi/.test(again.out));
});

test("apply: không ghi đè file không do skill tạo, trừ khi có overwrite", () => {
    const entry = { source: "GUI_01_Main/dm_card_locked.png", target: "old_bg.png" };
    const plan = basePlan([entry]);
    plan.prefix = "old";
    assert.strictEqual(quiet(() => intake.applyPlan(writePlan(plan), false)).value, 1);
    assert.ok(fs.readFileSync(path.join(texDir, "old_bg.png")).equals(fakePng(100, 50, "old")));
});

test("diff + apply: art đổi nội dung / thêm / bỏ ảnh", () => {
    put(path.join(artDir, "GUI_01_Main", "dm_card_locked.png"), fakePng(20, 20, "locked-v2"));
    put(path.join(artDir, "GUI_01_Main", "dm_new_icon.png"), fakePng(7, 7, "new"));
    fs.unlinkSync(path.join(artDir, "GUI_01_Main", "dm_card_claimed.png"));
    const diff = intake.diffArt(artDir, { map: mapFile });
    assert.deepStrictEqual(diff.changed.map((c) => c.source + ">" + c.targets.join(",")), ["GUI_01_Main/dm_card_locked.png>demo_slot_bg_locked.png"]);
    assert.deepStrictEqual(diff.changed[0].before.map((b) => b.target + "@" + b.w + "x" + b.h), ["demo_slot_bg_locked.png@20x20"], "diff mang theo cỡ cũ để báo đổi kích thước");
    assert.deepStrictEqual(diff.added.map((a) => a.source).sort(), ["GUI_01_Main/dm_new_icon.png", "GUI_01_Main/dm_stray.png"]);
    assert.deepStrictEqual(diff.removed.map((r) => r.target), ["demo_slot_bg_claimed.png"]);
    assert.strictEqual(diff.unchanged.length, 2);

    // Lần cập nhật chỉ đưa ảnh đổi + ảnh mới vào plan; entry cũ được giữ trong art-map
    const plan = basePlan([GOOD_ENTRIES[1], { source: "GUI_01_Main/dm_new_icon.png", target: "demo_icon_new.png" }]);
    const run = quiet(() => intake.applyPlan(writePlan(plan), false));
    assert.strictEqual(run.value, 0);
    assert.ok(/UPDATE {2}demo_slot_bg_locked\.png/.test(run.out) && /NEW {2}demo_icon_new\.png/.test(run.out));
    const map = JSON.parse(fs.readFileSync(mapFile, "utf8"));
    assert.strictEqual(map.entries.length, 5);
    assert.ok(fs.existsSync(path.join(texDir, "demo_slot_bg_claimed.png")), "ảnh art đã bỏ vẫn giữ, chỉ báo");
});

test("diff: mất art-map vẫn so được bằng mã băm với textures/", () => {
    const diff = intake.diffArt(artDir, { textures: texDir });
    assert.strictEqual(diff.hasMap, false);
    assert.strictEqual(diff.unchanged.length, 4);
    assert.deepStrictEqual(diff.added.map((a) => a.source), ["GUI_01_Main/dm_stray.png"]);
});

test("apply + diff: ảnh đã quyết không dùng được nhớ, lần sau không báo là mới", () => {
    const plan = basePlan([]);
    plan.notUsed = [{ source: "GUI_01_Main/dm_stray.png", reason: "trạng thái thừa" }];
    assert.strictEqual(quiet(() => intake.applyPlan(writePlan(plan), false)).value, 0);
    const map = JSON.parse(fs.readFileSync(mapFile, "utf8"));
    assert.strictEqual(map.entries.length, 5, "plan rỗng vẫn giữ nguyên các dòng cũ");
    assert.deepStrictEqual(map.notUsed.map((n) => n.source + "|" + n.reason), ["GUI_01_Main/dm_stray.png|trạng thái thừa"]);
    let diff = intake.diffArt(artDir, { map: mapFile });
    assert.deepStrictEqual(diff.added, []);
    assert.deepStrictEqual(diff.notUsed.map((n) => n.source + "|" + n.isChanged), ["GUI_01_Main/dm_stray.png|false"]);
    put(path.join(artDir, "GUI_01_Main", "dm_stray.png"), fakePng(9, 9, "stray-v2"));
    diff = intake.diffArt(artDir, { map: mapFile });
    assert.deepStrictEqual(diff.notUsed.map((n) => n.isChanged), [true], "art đổi ảnh đã bỏ thì báo để xem lại");
});

test("leftover: ảnh cũ chia theo file UI còn trỏ / chỉ code còn trỏ / không ai dùng", () => {
    put(path.join(texDir, "legacy_icon.png"), fakePng(4, 4, "legacy"));
    put(path.join(texDir, "orphan.png"), fakePng(4, 4, "orphan"));
    const srcDir = path.join(tmpRoot, "src");
    put(path.join(srcDir, "ui", "DemoUtil.js"), "var RES = { ICON: \"legacy_icon.png\" };");
    const result = intake.findLeftover(uiDir, "demo", srcDir);
    assert.deepStrictEqual(result.usedByUi.map((i) => i.rel + "<" + i.usedBy.join(",")), ["old_bg.png<DemoMainGui.image_Bg"]);
    assert.deepStrictEqual(result.usedByCode.map((i) => i.rel + "<" + i.code.join(",")), ["legacy_icon.png<ui/DemoUtil.js"]);
    assert.deepStrictEqual(result.unused.map((i) => i.rel), ["orphan.png"]);
    assert.ok(result.usedByUi.concat(result.usedByCode, result.unused).every((i) => i.rel.indexOf("demo_") < 0), "ảnh mang tiền tố feature không nằm trong danh sách");
});
// #endregion

fs.rmSync(tmpRoot, { recursive: true, force: true });
console.log("\n" + passed + " test đạt" + (process.exitCode ? " — CÓ TEST LỖI" : ""));
