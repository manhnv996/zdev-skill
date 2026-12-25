#!/usr/bin/env node
/**
 * Test cho ui_layout — dùng 1 file slot thật (tests/DemoNodeSlot.json, do Cocos Studio xuất) làm mẫu,
 * dựng ảnh giả trong thư mục tạm rồi chạy đủ đổi ảnh / chỉnh thuộc tính / thêm / bỏ node / soát.
 *   node test_ui_layout.js
 */
"use strict";

const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const L = require("./lib/lossless.js");
const core = require("./lib/core.js");
const ops = require("./lib/ops.js");
const check = require("./lib/check.js");
const X = require("./lib/xml.js");
const csd = require("./lib/csd.js");
const studio = require("./lib/studio.js");

// #region Fixture
const FIXTURE = path.join(__dirname, "tests", "DemoNodeSlot.json");
/** File UI luôn là CRLF; chuẩn hóa ở đây để test không phụ thuộc thiết lập autocrlf của git */
const FIXTURE_TEXT = fs.readFileSync(FIXTURE, "utf8").replace(/\r?\n/g, "\r\n");
const profile = core.loadProfile();
const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), "ui-layout-test-"));

/** PNG tối thiểu: đủ chữ ký + IHDR để đọc cỡ ảnh */
const fakePng = (w, h) => {
    const buf = Buffer.alloc(33);
    buf.writeUInt32BE(0x89504e47, 0);
    buf.writeUInt32BE(0x0d0a1a0a, 4);
    buf.writeUInt32BE(13, 8);
    buf.write("IHDR", 12, "ascii");
    buf.writeUInt32BE(w, 16);
    buf.writeUInt32BE(h, 20);
    return buf;
};

const fakePlist = (frames) => "<plist><dict><key>frames</key><dict>" + Object.keys(frames).map((name) =>
    "<key>" + name + "</key><dict><key>sourceSize</key><string>{" + frames[name][0] + "," + frames[name][1] + "}</string></dict>").join("") + "</dict></dict></plist>";

/** Mỗi test một thư mục UI riêng: file mẫu + ảnh giả; resRoot riêng chứa plist giả */
const makeCase = (name) => {
    const uiDir = path.join(tmpRoot, name, "ui");
    const resRoot = path.join(tmpRoot, name, "res");
    fs.mkdirSync(path.join(uiDir, "textures"), { recursive: true });
    fs.mkdirSync(resRoot, { recursive: true });
    fs.writeFileSync(path.join(uiDir, "DemoNodeSlot.json"), FIXTURE_TEXT, "utf8");
    fs.writeFileSync(path.join(uiDir, "textures", "demo_icon.png"), fakePng(30, 40));
    fs.writeFileSync(path.join(uiDir, "textures", "demo_frame.png"), fakePng(100, 50));
    fs.writeFileSync(path.join(uiDir, "textures", "demo_star.png"), fakePng(28, 28));
    fs.writeFileSync(path.join(resRoot, "CommonContent.plist"), fakePlist({ "common_bgr_gui2.png": [54, 47], "common_bgr_round.png": [56, 37], "common_dot.png": [12, 14] }));
    fs.writeFileSync(path.join(resRoot, "NewStorageContent.plist"), fakePlist({ "newstorage_stat_icon_power.png": [20, 28] }));
    const file = path.join(uiDir, "DemoNodeSlot.json");
    return {
        uiDir: uiDir, resRoot: resRoot, file: file,
        apply: (opList) => {
            const result = ops.applyPlan({ uiDir: uiDir, resRoot: resRoot, ops: opList.map((op) => Object.assign({ file: "DemoNodeSlot" }, op)) }, profile);
            if (result.errorCount === 0) ops.writePlanResult(result);
            return result;
        },
        node: (name2) => core.findNode(core.readUi(file).tree, name2).node,
        tree: () => core.readUi(file).tree,
        text: () => fs.readFileSync(file, "utf8"),
        check: () => check.checkFile(file, profile, resRoot),
    };
};

const raw = (node, key, sub) => {
    let value = L.get(node, key);
    if (value && sub) value = L.get(value, sub);
    return value ? (value.raw != null ? value.raw : String(value.value)) : null;
};

const usedList = (tree) => core.usedResourcesNode(tree).items.map((item) => item.value);
// #endregion

// #region Runner
let passed = 0;
const test = (name, fn) => {
    try {
        fn();
        passed++;
        console.log("ok   " + name);
    } catch (e) {
        console.log("FAIL " + name + "\n     " + e.message.split("\n").slice(0, 6).join("\n     "));
        process.exitCode = 1;
    }
};
// #endregion

// #region Tests
test("đọc rồi ghi lại giữ nguyên từng byte, kể cả cách viết số", () => {
    const text = FIXTURE_TEXT;
    assert.strictEqual(L.stringify(L.parse(text), "\r\n"), text);
    assert.strictEqual(L.stringify(L.parse("{\"A\": 1.0, \"B\": 1, \"C\": {}, \"D\": []}"), "\n"), "{\n  \"A\": 1.0,\n  \"B\": 1,\n  \"C\": {},\n  \"D\": []\n}");
});

test("số thực: 32-bit, tối đa 4 chữ số thập phân, đúng nửa làm tròn về số chẵn, luôn có phần thập phân", () => {
    const cases = { 23: "23.0", 0.5: "0.5", 0.15625: "0.1562", 0.78125: "0.7812", "-23": "-23.0", "-7.25": "-7.25", 0.00001: "0.0", "-0.00001": "0.0" };
    Object.keys(cases).forEach((value) => assert.strictEqual(core.formatFloat(Number(value)), cases[value], "giá trị " + value));
    assert.strictEqual(core.formatFloat(1162 / 3), "387.3333");
    assert.strictEqual(core.formatFloat(30 / 46), "0.6522");
    assert.strictEqual(core.numberNode(12.6, true).raw, "13");
});

test("file mẫu do Cocos Studio xuất: công cụ soát không báo lỗi", () => {
    const report = makeCase("clean").check();
    assert.deepStrictEqual(report.errors, []);
});

test("đổi ảnh không 9-slice: Size theo ảnh, Scale9Width/Height = cỡ ảnh - 2 x Origin, tính lại lề và UsedResources", () => {
    const c = makeCase("image");
    const result = c.apply([{ op: "setImage", node: "image_Icon", image: "textures/demo_icon.png" }]);
    assert.strictEqual(result.errorCount, 0);
    const node = c.node("image_Icon");
    assert.strictEqual(L.stringify(L.get(node, "FileData"), "\n").replace(/\s+/g, " "), "{ \"Type\": \"Normal\", \"Path\": \"textures/demo_icon.png\", \"Plist\": \"\" }");
    assert.strictEqual(raw(node, "Size", "X") + "x" + raw(node, "Size", "Y"), "30.0x40.0");
    assert.strictEqual(raw(node, "Scale9OriginX") + "," + raw(node, "Scale9OriginY"), "6,9", "Origin giữ nguyên như trình soạn");
    assert.strictEqual(raw(node, "Scale9Width") + "x" + raw(node, "Scale9Height"), "18x22");
    assert.strictEqual(L.get(node, "Scale9Enable"), undefined);
    assert.strictEqual(raw(node, "PreSize", "X") + "," + raw(node, "PreSize", "Y"), "0.6522,0.8696");
    assert.strictEqual(raw(node, "LeftMargin") + "," + raw(node, "RightMargin"), "8.0,8.0");
    assert.strictEqual(raw(node, "Position", "X") + "," + raw(node, "Position", "Y"), "23.0,32.2", "vị trí không đổi");
    assert.deepStrictEqual(usedList(c.tree()), [
        "CommonContent.plist", "CommonContent.png", "Default/Button_Disable.png", "Default/Button_Normal.png", "Default/Button_Press.png",
        "Default/ImageFile.png", "font_default_bold.ttf", "textures/demo_icon.png",
    ], "bỏ plist không còn dùng, chèn ảnh mới đúng chỗ");
    assert.deepStrictEqual(c.check().errors, []);
});

test("đổi ảnh 9-slice: Origin = mép trái / trên, Width/Height = vùng giữa; thiếu 9-slice thì báo lỗi và không ghi", () => {
    const c = makeCase("scale9");
    const before = c.text();
    const bad = c.apply([{ op: "setImage", node: "image_BgSpecialInfo", image: "textures/demo_frame.png" }]);
    assert.strictEqual(bad.errorCount, 1);
    assert.ok(/đang bật 9-slice/.test(bad.results[0].error));
    assert.strictEqual(c.text(), before, "có lỗi thì không ghi file");

    c.apply([{ op: "setImage", node: "image_BgSpecialInfo", image: "textures/demo_frame.png", scale9: { l: 30, r: 20, t: 5, b: 15 }, size: [120, 50] }]);
    const node = c.node("image_BgSpecialInfo");
    assert.strictEqual([raw(node, "Scale9Enable"), raw(node, "Scale9OriginX"), raw(node, "Scale9OriginY"), raw(node, "Scale9Width"), raw(node, "Scale9Height")].join(","), "true,30,5,50,30");
    assert.strictEqual(raw(node, "Size", "X") + "x" + raw(node, "Size", "Y"), "120.0x50.0");

    const tooBig = c.apply([{ op: "setImage", node: "image_BgSpecialInfo", image: "textures/demo_frame.png", scale9: { l: 60, r: 60, t: 0, b: 0 } }]);
    assert.ok(/lớn hơn ảnh/.test(tooBig.results[0].error));
    const off = c.apply([{ op: "setImage", node: "image_BgSpecialInfo", image: "textures/demo_frame.png", scale9: false }]);
    assert.strictEqual(off.errorCount, 0);
    assert.strictEqual(L.get(c.node("image_BgSpecialInfo"), "Scale9Enable"), undefined);
    assert.strictEqual(raw(c.node("image_BgSpecialInfo"), "Size", "X"), "100.0", "tắt 9-slice thì cỡ node về cỡ ảnh");
});

test("cha đổi cỡ: node con đặt vị trí theo % được dời theo, PreSize / lề của con tính lại", () => {
    const c = makeCase("percent");
    const before = c.node("text_SpecialInfoName");
    assert.strictEqual(raw(before, "PositionPercentXEnabled"), "true");
    assert.strictEqual(raw(before, "Position", "X"), "39.0");
    const result = c.apply([{ op: "set", node: "image_BgSpecialInfo", size: [100, 38] }]);
    assert.ok(result.results[0].notes.some((n) => /text_SpecialInfoName: vị trí theo % của cha/.test(n)));
    const after = c.node("text_SpecialInfoName");
    assert.strictEqual(raw(after, "Position", "X"), "50.0");
    assert.strictEqual(raw(after, "PrePosition", "X"), "0.5", "phần trăm giữ nguyên");
    assert.strictEqual(raw(after, "PreSize", "X"), "1.5");
    assert.strictEqual(raw(after, "Position", "Y"), raw(before, "Position", "Y"), "chiều không đổi cỡ thì không dời");
});

test("object con: thành phần mang giá trị mặc định bị lược (neo = 0), ảnh mặc định theo loại node", () => {
    const c = makeCase("subdefault");
    c.apply([{ op: "set", node: "image_Icon", anchor: [0, 0.5] }, { op: "setImage", node: "image_Bg2", image: "default" }]);
    const node = c.node("image_Icon");
    assert.strictEqual(L.stringify(L.get(node, "AnchorPoint"), "\n").replace(/\s+/g, " "), "{ \"ScaleY\": 0.5 }");
    assert.strictEqual(raw(node, "LeftMargin"), "23.0", "lề tính theo neo mới: x - 0 x w");
    assert.strictEqual(raw(L.get(c.node("image_Bg2"), "FileData"), "Path"), "\"Default/ImageFile.png\"");
    assert.strictEqual(raw(c.node("image_Bg2"), "Size", "X"), "46.0");
    assert.deepStrictEqual(c.check().errors, []);
});

test("ảnh trong plist: lấy cỡ frame; ảnh không tồn tại báo lỗi rõ", () => {
    const c = makeCase("plist");
    c.apply([{ op: "setImage", node: "image_Icon", image: { plist: "CommonContent.plist", frame: "common_dot.png" } }]);
    const node = c.node("image_Icon");
    assert.strictEqual(raw(node, "Size", "X") + "x" + raw(node, "Size", "Y"), "12.0x14.0");
    assert.strictEqual(raw(L.get(node, "FileData"), "Type"), "\"PlistSubImage\"");
    assert.strictEqual(raw(node, "Scale9OriginX") + "," + raw(node, "Scale9OriginY") + " " + raw(node, "Scale9Width") + "x" + raw(node, "Scale9Height"), "3,4 6x6", "Origin cũ (6,9) quá lớn so với ảnh 12x14 thì đặt lại theo floor(0.33 x cỡ ảnh)");
    assert.ok(usedList(c.tree()).indexOf("NewStorageContent.plist") < 0);
    const missing = c.apply([{ op: "setImage", node: "image_Icon", image: "textures/khong_co.png" }]);
    assert.ok(/Không đọc được cỡ ảnh/.test(missing.results[0].error));
});

test("thêm node từ mẫu: đúng thứ tự key, Tag mới, ẩn được, chèn đúng vị trí; chạy lại không đổi gì", () => {
    const c = makeCase("add");
    const opList = [
        { op: "add", parent: "image_Bg", name: "image_Star", template: "image", image: "textures/demo_star.png", position: [40, 60], visible: false, after: "image_Icon" },
        { op: "add", parent: "image_Bg", name: "label_Count", template: "label", position: [23, -40], text: "x1", fontSize: 20 },
    ];
    const first = c.apply(opList);
    assert.strictEqual(first.errorCount, 0);
    const order = core.childrenOf(c.node("image_Bg")).map((n) => core.nameOf(n));
    assert.deepStrictEqual(order, ["btn_Info", "image_Bg2", "image_Icon", "image_Star", "label_Name", "label_Num", "image_BgSpecialInfo", "label_Count"]);
    const star = c.node("image_Star");
    assert.strictEqual(raw(star, "Tag"), "120", "Tag = lớn nhất trong file + 1");
    assert.strictEqual(raw(star, "VisibleForFrame"), "false");
    assert.strictEqual(raw(star, "Size", "X") + "x" + raw(star, "Size", "Y"), "28.0x28.0");
    assert.strictEqual(raw(star, "Scale9OriginX") + "," + raw(star, "Scale9Width"), "9,10", "node mới: Origin = floor(0.33 x cỡ ảnh)");
    assert.strictEqual(raw(star, "PrePosition", "X") + "," + raw(star, "PrePosition", "Y"), "0.8696,1.3043");
    assert.strictEqual(L.get(star, "PositionPercentXEnabled"), undefined, "node mẫu không mang cờ bố cục của node gốc");
    const label = c.node("label_Count");
    assert.strictEqual(raw(label, "LabelText"), "\"x1\"");
    assert.strictEqual(raw(label, "FontSize"), "20");
    assert.strictEqual(raw(label, "Tag"), "121");
    assert.notStrictEqual(raw(label, "ActionTag"), raw(star, "ActionTag"));
    assert.deepStrictEqual(c.check().errors, [], "file sau khi thêm node vẫn đúng format");

    const textAfterFirst = c.text();
    const second = c.apply(opList);
    assert.ok(second.results.every((r) => !r.isChanged));
    assert.strictEqual(c.text(), textAfterFirst);
});

test("thêm node bằng cách nhân bản node có sẵn (like), tên sai tiền tố thì nhắc", () => {
    const c = makeCase("like");
    const result = c.apply([{ op: "add", parent: "image_BgSpecialInfo", name: "SpecialInfoName3", like: "text_SpecialInfoName", position: [39, 4] }]);
    assert.ok(result.results[0].notes.some((n) => /không theo tiền tố/.test(n)));
    const clone = c.node("SpecialInfoName3");
    assert.strictEqual(core.ctypeOf(clone), "TextObjectData");
    assert.strictEqual(raw(clone, "FontSize"), raw(c.node("text_SpecialInfoName"), "FontSize"));
    assert.strictEqual(raw(clone, "Position", "Y"), "4.0");
    assert.ok(c.check().warnings.some((w) => /không theo tiền tố/.test(w)));
});

test("bỏ node: gỡ cả node con, cha hết con thì mất key Children; bỏ node không còn thì không sao", () => {
    const c = makeCase("remove");
    const result = c.apply([{ op: "remove", node: "text_SpecialInfoName" }, { op: "remove", node: "text_SpecialInfoName2" }, { op: "remove", node: "image_Icon" }]);
    assert.strictEqual(result.errorCount, 0);
    assert.strictEqual(L.get(c.node("image_BgSpecialInfo"), "Children"), undefined);
    assert.ok(usedList(c.tree()).indexOf("NewStorageContent.plist") < 0, "ảnh của node bị bỏ ra khỏi UsedResources");
    assert.deepStrictEqual(c.check().errors, []);
    const again = c.apply([{ op: "remove", node: "image_Icon" }]);
    assert.strictEqual(again.errorCount, 0);
    assert.ok(/không còn node này/.test(again.results[0].notes.join()));
    const root = c.apply([{ op: "remove", node: "Node" }]);
    assert.ok(/node gốc/.test(root.results[0].error));
});

test("tìm node: tên trùng phải ghi đường dẫn; key lạ bị chặn", () => {
    const c = makeCase("find");
    c.apply([{ op: "add", parent: "image_BgSpecialInfo", name: "image_Icon", template: "image", image: "textures/demo_star.png" }]);
    const ambiguous = c.apply([{ op: "set", node: "image_Icon", position: [1, 1] }]);
    assert.ok(/Có 2 node khớp/.test(ambiguous.results[0].error));
    assert.strictEqual(c.apply([{ op: "set", node: "image_BgSpecialInfo/image_Icon", position: [1, 1] }]).errorCount, 0);
    const unknown = c.apply([{ op: "set", node: "label_Name", props: { KhongCoKeyNay: 1 } }]);
    assert.ok(/không có trong hồ sơ format/.test(unknown.results[0].error));
});

test("soát: bắt sai Name, sai thứ tự key, số nguyên viết thành số thực, UsedResources thiếu, tên node trùng", () => {
    const c = makeCase("lint");
    let text = c.text();
    text = text.replace("\"Name\": \"DemoNodeSlot\"", "\"Name\": \"TenKhac\"");
    text = text.replace("\"Tag\": 117,", "\"Tag\": 117.0,");
    text = text.replace("        \"NewStorageContent.plist\",\r\n", "");
    text = text.replace("\"Name\": \"label_Num\"", "\"Name\": \"label_Name\"");
    text = text.replace(/("FontSize": 16,\r\n\s+)("LabelText": "Gold",\r\n\s+)/, "$2$1".replace("$2", "__B__").replace("$1", "__A__")).replace("__B__", "\"LabelText\": \"Gold\",\r\n                ").replace("__A__", "\"FontSize\": 16,\r\n                ");
    fs.writeFileSync(c.file, text, "utf8");
    const report = c.check();
    const errors = report.errors.join("\n");
    assert.ok(/khác tên file/.test(errors), errors);
    assert.ok(/Tag phải là số nguyên/.test(errors), errors);
    assert.ok(/UsedResources thiếu: NewStorageContent\.plist/.test(errors), errors);
    assert.ok(/sai thứ tự/.test(errors), errors);
    assert.ok(report.warnings.some((w) => /tên node trùng/.test(w)));
});
test("tạo file mới: khung đúng theo loại, dựng cây node từ mẫu, soát không lỗi, chạy lại không đổi", () => {
    const c = makeCase("create");
    const plan = [
        { file: "DemoLayerList", op: "create", type: "Layer", size: [400, 300] },
        { file: "DemoLayerList", op: "add", parent: "Layer", name: "image_Bg", template: "container", position: [200, 150] },
        { file: "DemoLayerList", op: "add", parent: "image_Bg", name: "image_Bg2", template: "image", image: "textures/demo_frame.png", scale9: { l: 30, r: 30, t: 10, b: 10 }, size: [400, 300], position: [23, 23] },
        { file: "DemoLayerList", op: "add", parent: "image_Bg", name: "btn_Ok", template: "button", position: [23, -100], size: [120, 45] },
        { file: "DemoLayerList", op: "add", parent: "btn_Ok", name: "image_BtnOk", template: "image", image: "textures/demo_icon.png", position: [60, 22.5] },
        { file: "DemoLayerList", op: "add", parent: "btn_Ok", name: "label_Ok", template: "labelOutline", position: [60, 22.5], text: "OK", fontSize: 22 },
    ];
    const first = ops.applyPlan({ uiDir: c.uiDir, resRoot: c.resRoot, ops: plan }, profile);
    assert.strictEqual(first.errorCount, 0, JSON.stringify(first.results.filter((r) => r.error)));
    assert.strictEqual(first.files[0].isNew, true);
    ops.writePlanResult(first);
    const file = path.join(c.uiDir, "DemoLayerList.json");
    const ui = core.readUi(file);
    assert.strictEqual(core.str(ui.tree, "Name"), "DemoLayerList");
    assert.strictEqual(core.str(ui.tree, "Type"), "Layer");
    assert.strictEqual(core.str(ui.tree, "Version"), profile.version);
    assert.ok(/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(core.str(ui.tree, "ID")));
    assert.strictEqual(core.str(ui.tree, "ID"), ops.guidFor("DemoLayerList"), "ID băm từ tên file → tạo lại ra đúng ID cũ");
    const root = L.objectData(ui.tree);
    assert.strictEqual(core.ctypeOf(root) + " " + L.keys(root).join(","), "LayerObjectData Tag,Children,Size,Name,ctype");
    assert.ok(ui.text.indexOf("\r\n") > 0 && !/\n$/.test(ui.text), "CRLF, không dòng trống cuối");
    assert.strictEqual(raw(core.findNode(ui.tree, "image_Bg2").node, "Scale9Width") + "x" + raw(core.findNode(ui.tree, "image_Bg2").node, "Scale9Height"), "40x30");
    assert.strictEqual(raw(core.findNode(ui.tree, "label_Ok").node, "OutlineEnabled"), "true");
    assert.strictEqual(raw(core.findNode(ui.tree, "image_Bg").node, "PrePosition", "X"), "0.5");
    assert.deepStrictEqual(usedList(ui.tree), [
        "Default/Button_Disable.png", "Default/Button_Normal.png", "Default/Button_Press.png", "Default/ImageFile.png",
        "font_default_bold.ttf", "textures/demo_frame.png", "textures/demo_icon.png",
    ]);
    const tags = [];
    L.walkNodes(ui.tree, (node) => tags.push(core.num(node, "Tag")));
    assert.strictEqual(tags.filter((t, i) => tags.indexOf(t) === i).length, tags.length, "Tag không trùng");
    assert.deepStrictEqual(check.checkFile(file, profile, c.resRoot).errors, []);

    const second = ops.applyPlan({ uiDir: c.uiDir, resRoot: c.resRoot, ops: plan }, profile);
    assert.ok(second.results.every((r) => !r.isChanged) && second.files.every((f) => !f.isChanged), "chạy lại không đổi gì");
    assert.ok(/file đã có/.test(second.results[0].notes.join()));
});

test("tạo file: Scene mặc định 1136x640, Node 0x0, Layer thiếu cỡ thì báo lỗi; sửa file chưa tạo thì báo lỗi", () => {
    const c = makeCase("create2");
    const result = ops.applyPlan({ uiDir: c.uiDir, resRoot: c.resRoot, ops: [
        { file: "DemoMainGui", op: "create", type: "Scene" },
        { file: "DemoNodeItem", op: "create", type: "Node" },
        { file: "DemoLayerBad", op: "create", type: "Layer" },
        { file: "DemoChuaCo", op: "add", parent: "Node", name: "image_Bg", template: "container" },
    ] }, profile);
    assert.strictEqual(result.errorCount, 2);
    assert.ok(/Layer cần "size"/.test(result.results[2].error));
    assert.ok(/Chưa có file/.test(result.results[3].error));
    const scene = result.files.filter((f) => /DemoMainGui/.test(f.file))[0];
    const sceneRoot = L.objectData(L.parse(scene.text));
    assert.strictEqual(core.ctypeOf(sceneRoot) + " " + core.nameOf(sceneRoot) + " " + raw(sceneRoot, "Size", "X") + "x" + raw(sceneRoot, "Size", "Y"), "SingleNodeObjectData Scene 1136.0x640.0");
    const nodeRoot = L.objectData(L.parse(result.files.filter((f) => /DemoNodeItem/.test(f.file))[0].text));
    assert.strictEqual(core.nameOf(nodeRoot) + " " + raw(nodeRoot, "Size", "X") + "x" + raw(nodeRoot, "Size", "Y"), "Node 0.0x0.0");
    assert.ok(!fs.existsSync(path.join(c.uiDir, "DemoMainGui.json")), "plan có lỗi thì chưa ghi file nào");
});

test("chép từ file mẫu: đổi Name + ID, giữ nguyên cây node; nhân bản cả cụm từ file khác có đổi tên con và Tag mới", () => {
    const c = makeCase("copy");
    const result = ops.applyPlan({ uiDir: c.uiDir, resRoot: c.resRoot, ops: [
        { file: "DemoNodeSlot2", op: "copy", from: FIXTURE },
        { file: "DemoNodeSlot2", op: "add", parent: "image_Bg", name: "image_BgExtra", like: "DemoNodeSlot#image_BgSpecialInfo", withChildren: true,
          names: { text_SpecialInfoName: "text_ExtraName", text_SpecialInfoName2: "text_ExtraName2" }, position: [23, -70] },
        { file: "DemoNodeSlot2", op: "add", parent: "image_Bg", name: "label_Other", like: FIXTURE.replace(/\.json$/, "") + "#label_Num", position: [23, -95] },
    ] }, profile);
    assert.strictEqual(result.errorCount, 0, JSON.stringify(result.results.filter((r) => r.error)));
    ops.writePlanResult(result);
    const file = path.join(c.uiDir, "DemoNodeSlot2.json");
    const ui = core.readUi(file);
    assert.strictEqual(core.str(ui.tree, "Name"), "DemoNodeSlot2");
    assert.notStrictEqual(core.str(ui.tree, "ID"), core.str(L.parse(FIXTURE_TEXT), "ID"));
    assert.strictEqual(L.stringify(core.findNode(ui.tree, "label_Name").node, "\n"), L.stringify(core.findNode(L.parse(FIXTURE_TEXT), "label_Name").node, "\n"), "node chép sang giữ nguyên");
    const extra = core.findNode(ui.tree, "image_BgExtra").node;
    assert.deepStrictEqual(core.childrenOf(extra).map((n) => core.nameOf(n)), ["text_ExtraName", "text_ExtraName2"]);
    const tags = [];
    const actions = [];
    L.walkNodes(ui.tree, (node, parent) => { tags.push(core.num(node, "Tag")); if (parent) actions.push(core.num(node, "ActionTag")); });
    assert.strictEqual(tags.filter((t, i) => tags.indexOf(t) === i).length, tags.length, "cụm nhân bản được cấp Tag mới");
    assert.strictEqual(actions.filter((t, i) => actions.indexOf(t) === i).length, actions.length, "ActionTag không trùng");
    assert.strictEqual(raw(core.findNode(ui.tree, "label_Other").node, "FontSize"), raw(core.findNode(ui.tree, "label_Num").node, "FontSize"));
    const report = check.checkFile(file, profile, c.resRoot);
    assert.deepStrictEqual(report.errors, []);
    assert.ok(!report.warnings.some((w) => /tên node trùng/.test(w)), "đổi tên con nên không trùng tên");
});

test("PageView: thêm trang thì mọi trang được tính lại theo số trang", () => {
    const c = makeCase("pages");
    const result = ops.applyPlan({ uiDir: c.uiDir, resRoot: c.resRoot, ops: [
        { file: "DemoGuideGui", op: "create", type: "Scene" },
        { file: "DemoGuideGui", op: "add", parent: "Scene", name: "page_View", template: "pageview", position: [568, 320], size: [1136, 640], anchor: [0.5, 0.5] },
        { file: "DemoGuideGui", op: "add", parent: "page_View", name: "panel_Page1", template: "panel", position: [0, 0], size: [1136, 640], anchor: [0, 0] },
        { file: "DemoGuideGui", op: "add", parent: "page_View", name: "panel_Page2", template: "panel", position: [1136, 0], size: [1136, 640], anchor: [0, 0] },
    ] }, profile);
    assert.strictEqual(result.errorCount, 0, JSON.stringify(result.results.filter((r) => r.error)));
    const tree = L.parse(result.files[0].text);
    const page1 = core.findNode(tree, "panel_Page1").node;
    const page2 = core.findNode(tree, "panel_Page2").node;
    assert.strictEqual(raw(page1, "PreSize", "X") + " " + raw(page2, "PreSize", "X") + " " + raw(page2, "PrePosition", "X"), "0.5 0.5 0.5");
    assert.strictEqual(raw(page1, "RightMargin") + " " + raw(page2, "LeftMargin"), "1136.0 1136.0");
});
// #endregion

// #region Tests: csd
/** Cặp file thật (file nguồn Cocos Studio + bản publish của nó), chỉ đổi tên — chuẩn để so từng byte */
const PAIR_JSON = fs.readFileSync(path.join(__dirname, "tests", "DemoGiftGui.json"), "utf8").replace(/\r?\n/g, "\r\n");
const PAIR_CSD = fs.readFileSync(path.join(__dirname, "tests", "DemoGiftGui.csd"), "utf8").replace(/\r?\n/g, "\r\n");

/** Cỡ các khung ảnh mà cặp file mẫu dùng — cần để tính 4 mép 9-slice của file nguồn */
const makePairContext = (name) => {
    const uiDir = path.join(tmpRoot, name, "ui");
    const resRoot = path.join(tmpRoot, name, "res");
    fs.mkdirSync(uiDir, { recursive: true });
    fs.mkdirSync(resRoot, { recursive: true });
    fs.writeFileSync(path.join(resRoot, "CommonContent.plist"), fakePlist({ "main_gui.png": [191, 205], "common_blue_btn.png": [184, 65] }));
    fs.writeFileSync(path.join(resRoot, "SystemContent.plist"), fakePlist({ "support_gold.png": [369, 223] }));
    return { profile: profile, assetDir: uiDir, resRoot: resRoot };
};

const csdNode = (xmlRoot, name) => {
    let found = null;
    const visit = (element) => {
        if (X.attr(element, "Name") === name && (element.tag === "AbstractNodeData" || element.tag === "ObjectData")) found = element;
        element.children.forEach(visit);
    };
    visit(xmlRoot);
    return found;
};

const planFiles = (c, opList) => {
    const result = ops.applyPlan({ uiDir: c.uiDir, resRoot: c.resRoot, ops: opList }, profile);
    assert.strictEqual(result.errorCount, 0, JSON.stringify(result.results.filter((r) => r.error)));
    return result.files;
};

test("file nguồn .csd: đọc rồi ghi lại giống từng byte; ký tự đặc biệt trong thuộc tính", () => {
    assert.strictEqual(X.stringify(X.parse(PAIR_CSD), "\r\n"), PAIR_CSD);
    const tricky = "a<b>&\"c\"\nd";
    assert.strictEqual(X.decode(X.encode(tricky)), tricky);
    assert.strictEqual(X.encode("x\ny"), "x&#xA;y");
    assert.throws(() => X.parse("<A><B></A>"), /không khớp/);
});

test("publish: file nguồn mẫu ra đúng bản publish thật từng byte", () => {
    const tree = csd.csdToJson({ profile: profile }, X.parse(PAIR_CSD));
    assert.strictEqual(L.stringify(tree, "\r\n"), PAIR_JSON);
});

test("dựng file nguồn: bản publish mẫu ra đúng file nguồn thật từng byte, publish lại ra đúng bản gốc", () => {
    const ctx = makePairContext("pair");
    const source = X.stringify(csd.jsonToCsd(ctx, L.parse(PAIR_JSON)), "\r\n");
    assert.strictEqual(source, PAIR_CSD);
    assert.strictEqual(L.stringify(csd.csdToJson({ profile: profile }, X.parse(source)), "\r\n"), PAIR_JSON);
    // 4 mép 9-slice suy từ vùng giữa + cỡ ảnh
    const bgr = csdNode(X.parse(source), "sprite_Bgr");
    assert.deepStrictEqual(csd.EAGE_ATTRS.map((n) => X.attr(bgr, n)), ["66", "66", "90", "66"]);
});

test("giá trị đúng nửa: file công cụ dựng ghi như Cocos Studio publish khi không sửa file — trùng số của file nguồn", () => {
    const c = makeCase("tie");
    const text = planFiles(c, [
        { file: "DemoTieGui", op: "create", type: "Scene" },
        { file: "DemoTieGui", op: "add", parent: "Scene", name: "image_Box", template: "image", image: "default", position: [100, 100], size: [100, 100], anchor: [0.5, 0.5] },
    ])[0].text;
    const tree = L.parse(text);
    // 100 / 640 = 0.15625: đúng nửa ở chữ số thứ 5
    assert.strictEqual(raw(core.findNode(tree, "image_Box").node, "PreSize", "Y"), "0.1563", "file mới dựng: ra xa 0, như file nguồn");
    assert.strictEqual(core.detectTieMode(tree), true);
    const xml = csd.jsonToCsd({ profile: profile, assetDir: c.uiDir, resRoot: c.resRoot }, tree);
    assert.strictEqual(X.attr(X.child(csdNode(xml, "image_Box"), "PreSize"), "Y"), "0.1563", "file nguồn: ra xa 0");
    assert.strictEqual(L.stringify(csd.csdToJson({ profile: profile }, xml), "\r\n"), text, "publish không sửa gì ra đúng file công cụ đã dựng");
    assert.strictEqual(core.getTieMode(), false, "chuyển xong trả cách làm tròn về mặc định");
});

test("sửa file có sẵn: số mới theo kiểu làm tròn của chính file đó, số cũ giữ nguyên", () => {
    const build = (name, isEditedInSession) => {
        const c = makeCase(name);
        const created = planFiles(c, [
            { file: "DemoTieGui", op: "create", type: "Scene" },
            { file: "DemoTieGui", op: "add", parent: "Scene", name: "image_Box", template: "image", image: "default", position: [100, 100], size: [100, 100], anchor: [0.5, 0.5] },
        ])[0];
        // bản publish do Cocos Studio xuất: khi không sửa file (chép số file nguồn) hoặc sau khi sửa + lưu (tính lại, về số chẵn)
        const xml = csd.jsonToCsd({ profile: profile, assetDir: c.uiDir, resRoot: c.resRoot }, L.parse(created.text));
        fs.mkdirSync(path.dirname(created.file), { recursive: true });
        fs.writeFileSync(created.file, L.stringify(csd.csdToJson({ profile: profile, isEditedInSession: isEditedInSession }, xml), "\r\n"), "utf8");
        const edited = planFiles(c, [
            { file: "DemoTieGui", op: "add", parent: "Scene", name: "image_Box2", template: "image", image: "default", position: [20, 20], size: [20, 20], anchor: [0.5, 0.5] },
        ])[0].text;
        return L.parse(edited);
    };
    // 20 / 640 = 0.03125: ra xa 0 là 0.0313, về chẵn là 0.0312
    const copied = build("tie-copied", false);
    assert.strictEqual(raw(core.findNode(copied, "image_Box").node, "PreSize", "Y"), "0.1563", "số cũ giữ nguyên");
    assert.strictEqual(raw(core.findNode(copied, "image_Box2").node, "PreSize", "Y"), "0.0313", "số mới theo kiểu của file");
    assert.strictEqual(raw(core.findNode(copied, "image_Box2").node, "PrePosition", "Y"), "0.0313");
    assert.strictEqual(core.detectTieMode(copied), true);
    const recomputed = build("tie-recomputed", true);
    assert.strictEqual(raw(core.findNode(recomputed, "image_Box").node, "PreSize", "Y"), "0.1562", "số cũ giữ nguyên");
    assert.strictEqual(raw(core.findNode(recomputed, "image_Box2").node, "PreSize", "Y"), "0.0312", "số mới theo kiểu của file");
    assert.strictEqual(core.detectTieMode(recomputed), false, "file không bị lẫn hai kiểu");
    assert.strictEqual(core.getTieMode(), false);
});

test("ba lượt đo bằng Cocos Studio 3.10 (2026-11-20): publish khi chưa sửa chép số của file nguồn; sau khi sửa + lưu, cả file được tính lại về số chẵn", () => {
    const c = makeCase("studio-rounds");
    const text = planFiles(c, [
        { file: "DemoRoundGui", op: "create", type: "Scene" },
        // vùng 600×400 như node cha của panel_Box trong lần đo thật (tên trung tính: đây không phải mẫu dựng UI)
        { file: "DemoRoundGui", op: "add", parent: "Scene", name: "image_Area", template: "container", position: [568, 320], size: [600, 400] },
        { file: "DemoRoundGui", op: "add", parent: "image_Area", name: "panel_Box", template: "panel", position: [40, 40], size: [120, 80] },
        { file: "DemoRoundGui", op: "add", parent: "Scene", name: "image_Tie", template: "container", position: [100, 100], size: [100, 100] },
    ])[0].text;
    const xml = csd.jsonToCsd({ profile: profile, assetDir: c.uiDir, resRoot: c.resRoot }, L.parse(text));
    const tieOf = (tree) => raw(core.findNode(tree, "image_Tie").node, "PrePosition", "Y") + " " + raw(core.findNode(tree, "image_Tie").node, "PreSize", "Y");

    // lượt 1 (chưa mở file) và lượt 2 (đang mở file, không sửa): bản publish = số ghi trong file nguồn
    const untouched = csd.csdToJson({ profile: profile }, xml);
    assert.strictEqual(tieOf(untouched), "0.1563 0.1563");
    assert.strictEqual(L.stringify(untouched, "\r\n"), text, "file công cụ dựng trùng bản Cocos Studio publish khi không sửa gì");

    // lượt 3: đổi X của panel_Box từ 40 thành 50 rồi lưu — Cocos Studio ghi lại đúng 3 dòng của node đó
    const box = csdNode(xml, "panel_Box");
    const setAttr = (element, name, value) => element.attrs.forEach((pair) => { if (pair[0] === name) pair[1] = value; });
    assert.strictEqual(X.attr(box, "LeftMargin") + " " + X.attr(box, "RightMargin") + " " + X.attr(X.child(box, "PrePosition"), "X"), "40.0000 440.0000 0.0667");
    setAttr(box, "LeftMargin", "50.0000");
    setAttr(box, "RightMargin", "430.0000");
    setAttr(X.child(box, "Position"), "X", "50.0000");
    setAttr(X.child(box, "PrePosition"), "X", "0.0833");
    const edited = csd.csdToJson({ profile: profile, isEditedInSession: true }, xml);
    const panel = core.findNode(edited, "panel_Box").node;
    assert.strictEqual([raw(panel, "Position", "X"), raw(panel, "PrePosition", "X"), raw(panel, "LeftMargin"), raw(panel, "RightMargin")].join(" "), "50.0 0.0833 50.0 430.0");
    assert.strictEqual(tieOf(edited), "0.1562 0.1562", "node không bị đụng tới cũng được tính lại");
    assert.strictEqual(X.attr(X.child(csdNode(xml, "image_Tie"), "PreSize"), "Y"), "0.1563", "file nguồn vẫn ghi ra xa 0");
    assert.strictEqual(core.detectTieMode(edited), false);
    assert.strictEqual(core.getTieMode(), false);
});

test("file nguồn lược thành phần bằng 0 của Position / PrePosition, vẫn ghi 0.0000 khi giá trị rất nhỏ khác 0", () => {
    const c = makeCase("zero");
    const text = planFiles(c, [
        { file: "DemoZeroGui", op: "create", type: "Scene" },
        { file: "DemoZeroGui", op: "add", parent: "Scene", name: "image_Corner", template: "image", image: "default", position: [0, 0], size: [50, 50], anchor: [0, 0] },
        { file: "DemoZeroGui", op: "add", parent: "Scene", name: "image_Tiny", template: "image", image: "default", position: [0, 0.0001], size: [50, 50], anchor: [0, 0] },
    ])[0].text;
    const xml = csd.jsonToCsd({ profile: profile, assetDir: c.uiDir, resRoot: c.resRoot }, L.parse(text));
    const corner = csdNode(xml, "image_Corner");
    assert.deepStrictEqual(X.child(corner, "Position").attrs, []);
    assert.deepStrictEqual(X.child(corner, "PrePosition").attrs, []);
    assert.deepStrictEqual(X.child(corner, "AnchorPoint").attrs, [], "neo 0 cũng không ghi");
    const tiny = csdNode(xml, "image_Tiny");
    assert.deepStrictEqual(X.child(tiny, "Position").attrs, [["Y", "0.0001"]]);
    assert.deepStrictEqual(X.child(tiny, "PrePosition").attrs, [["Y", "0.0000"]]);
    assert.strictEqual(L.stringify(csd.csdToJson({ profile: profile }, xml), "\r\n"), text);
});

test("màu: file nguồn ghi đủ 4 thành phần, bản publish lược thành phần 255", () => {
    const c = makeCase("color");
    const text = planFiles(c, [
        { file: "DemoColorGui", op: "create", type: "Scene" },
        { file: "DemoColorGui", op: "add", parent: "Scene", name: "label_Info", template: "label", position: [100, 100],
          props: { CColor: { R: 255, G: 214, B: 64 } } },
    ])[0].text;
    const label = core.findNode(L.parse(text), "label_Info").node;
    assert.deepStrictEqual(L.keys(L.get(label, "CColor")), ["G", "B"]);
    const xml = csd.jsonToCsd({ profile: profile, assetDir: c.uiDir, resRoot: c.resRoot }, L.parse(text));
    assert.deepStrictEqual(X.child(csdNode(xml, "label_Info"), "CColor").attrs, [["A", "255"], ["R", "255"], ["G", "214"], ["B", "64"]]);
    assert.strictEqual(L.stringify(csd.csdToJson({ profile: profile }, xml), "\r\n"), text);
});

test("UsedResources tính theo thư mục chứa file nguồn; sửa file nằm sâu trong project không làm hỏng danh sách", () => {
    const tree = L.parse(PAIR_JSON);
    assert.deepStrictEqual(core.collectResources(tree, "").sort(core.compareResource), usedList(tree));
    // file nguồn nằm ở content/update/: font của nó nằm cùng thư mục, atlas nằm ở gốc project
    L.walkNodes(tree, (node) => node.entries.forEach((entry) => {
        if (entry[1].type === "object" && core.str(entry[1], "Path") === "font_gold_win.fnt") {
            entry[1].entries.forEach((sub) => { if (sub[0] === "Path") sub[1] = core.stringNode("content/update/font_gold_win.fnt"); });
        }
    }));
    const nested = core.collectResources(tree, "content/update/").sort(core.compareResource);
    assert.deepStrictEqual(nested, ["../../CommonContent.plist", "../../CommonContent.png", "../../SystemContent.plist", "../../SystemContent.png", "font_gold_win.fnt", "font_gold_win.png"]);
    core.usedResourcesNode(tree).items = nested.map((res) => core.stringNode(res));
    assert.deepStrictEqual(core.refreshUsedResources(tree), { added: [], removed: [] }, "suy được thư mục từ danh sách đang có");
    assert.strictEqual(csd.sourceDirOf(path.join("x", "cocosstudio", "content", "update", "A.csd")), "content/update/");
    assert.strictEqual(csd.sourceDirOf(path.join("x", "cocosstudio", "A.csd")), "");
});
// #endregion

// #region Tests: project Cocos Studio
const CCS_LINES = [
    "<Solution>",
    "  <PropertyGroup Name=\"UI\" Version=\"3.10.0.0\" Type=\"CocosStudio\" />",
    "  <SolutionFolder>",
    "    <Group ctype=\"ResourceGroup\">",
    "      <RootFolder Name=\".\">",
    "        <PlistImageFolder Image=\"CommonContent.png\" PListFile=\"CommonContent.plist\" Name=\".CommonContent_PList.Dir\">",
    "          <PlistImageFile Name=\"common_dot.png\" Key=\"common_dot.png\" />",
    "        </PlistImageFolder>",
    "        <Project Name=\"DemoMainGui.csd\" Type=\"Scene\" />",
    "        <Fnt Name=\"font_gold.fnt\" />",
    "      </RootFolder>",
    "    </Group>",
    "  </SolutionFolder>",
    "</Solution>",
];
const CCS_TEXT = CCS_LINES.join("\r\n");

const entryNames = (folder) => folder.children.map((child) => child.tag + ":" + X.attr(child, "Name"));

test("file project .ccs: đăng ký đúng thẻ, đúng thư mục, thư mục trước file, theo tên; đã có thì thôi", () => {
    const ccs = X.parse(CCS_TEXT);
    assert.strictEqual(X.stringify(ccs, "\r\n"), CCS_TEXT);
    assert.strictEqual(studio.registerFile(ccs, "textures/bg/demo_bg.png"), true);
    assert.strictEqual(studio.registerFile(ccs, "textures/demo_icon.png"), true);
    assert.strictEqual(studio.registerFile(ccs, "DemoLobbyIcon.csd", "Layer"), true);
    assert.strictEqual(studio.registerFile(ccs, "demo_a.png"), true);
    assert.strictEqual(studio.registerFile(ccs, "demo_a.jpg"), true);
    assert.strictEqual(studio.registerFile(ccs, "font_default_bold.ttf"), true);
    assert.strictEqual(studio.registerFile(ccs, "textures/demo_icon.png"), false, "đã có thì không thêm lần nữa");
    const rootFolder = studio.rootFolderOf(ccs);
    assert.deepStrictEqual(entryNames(rootFolder), [
        "PlistImageFolder:.CommonContent_PList.Dir", "Folder:textures",
        "Image:demo_a.jpg", "Image:demo_a.png", "Project:DemoLobbyIcon.csd", "Project:DemoMainGui.csd", "TTF:font_default_bold.ttf", "Fnt:font_gold.fnt",
    ]);
    const textures = rootFolder.children[1];
    assert.deepStrictEqual(entryNames(textures), ["Folder:bg", "Image:demo_icon.png"]);
    assert.strictEqual(X.attr(rootFolder.children[4], "Type"), "Layer");
    assert.strictEqual(studio.isRegistered(ccs, "textures/bg/demo_bg.png"), true);
    assert.strictEqual(studio.hasAtlas(ccs, "CommonContent.plist"), true);
    assert.strictEqual(studio.hasAtlas(ccs, "NewStorageContent.plist"), false);
    assert.throws(() => studio.registerFile(ccs, "notes.txt"), /Chưa biết cách đăng ký/);
});

const makeProject = (c) => {
    const projectDir = path.join(path.dirname(c.uiDir), "project");
    fs.mkdirSync(path.join(projectDir, "cocosstudio"), { recursive: true });
    fs.writeFileSync(path.join(projectDir, "UI.ccs"), CCS_TEXT, "utf8");
    return projectDir;
};

test("đồng bộ sang project Cocos Studio: ghi file nguồn, chép ảnh, đăng ký; chạy thử không ghi; chạy lại không đổi", () => {
    const c = makeCase("studio");
    const projectDir = makeProject(c);
    const options = { featureDir: c.uiDir, projectDir: projectDir, resRoot: c.resRoot, profile: profile };
    const dry = studio.syncFeature(Object.assign({ isDryRun: true }, options));
    assert.strictEqual(dry.isChanged, true);
    assert.ok(!fs.existsSync(path.join(projectDir, "cocosstudio", "DemoNodeSlot.csd")), "chạy thử không ghi gì");
    assert.strictEqual(fs.readFileSync(path.join(projectDir, "UI.ccs"), "utf8"), CCS_TEXT);

    const first = studio.syncFeature(options);
    assert.deepStrictEqual(first.sources.map((s) => s.name + " " + s.state), ["DemoNodeSlot.csd mới"]);
    const source = fs.readFileSync(path.join(projectDir, "cocosstudio", "DemoNodeSlot.csd"), "utf8");
    assert.strictEqual(L.stringify(csd.csdToJson({ profile: profile, fileName: "DemoNodeSlot" }, X.parse(source)), "\r\n"), FIXTURE_TEXT, "publish file nguồn vừa ghi ra đúng file UI");
    const ccs = X.parse(fs.readFileSync(path.join(projectDir, "UI.ccs"), "utf8"));
    assert.strictEqual(studio.isRegistered(ccs, "DemoNodeSlot.csd"), true);
    first.copied.forEach((item) => {
        assert.ok(fs.existsSync(path.join(projectDir, "cocosstudio", item)), "đã chép " + item);
        if (!/\.png$/i.test(item) || !first.copied.some((other) => other === item.replace(/\.png$/i, ".fnt"))) assert.strictEqual(studio.isRegistered(ccs, item), true, "đã đăng ký " + item);
    });
    assert.ok(first.warnings.some((w) => /NewStorageContent\.plist/.test(w)), "atlas chưa có trong project thì nhắc thêm bằng Cocos Studio");
    assert.ok(!first.warnings.some((w) => /Atlas CommonContent\.plist/.test(w)));

    const second = studio.syncFeature(options);
    assert.strictEqual(second.isChanged, false, "chạy lại không còn gì để ghi");
    assert.deepStrictEqual(second.sources.map((s) => s.state), ["không đổi"]);
});

test("đồng bộ lại sau khi sửa file UI: giữ trạng thái trình soạn (khóa / ẩn node) của file nguồn cũ", () => {
    const c = makeCase("studio-merge");
    const projectDir = makeProject(c);
    const options = { featureDir: c.uiDir, projectDir: projectDir, resRoot: c.resRoot, profile: profile };
    studio.syncFeature(options);
    // người dựng khóa một node và ẩn một node trong Cocos Studio
    const sourceFile = path.join(projectDir, "cocosstudio", "DemoNodeSlot.csd");
    const xml = X.parse(fs.readFileSync(sourceFile, "utf8"));
    const locked = csdNode(xml, "label_Name");
    locked.attrs = csd.orderAttrs(profile, X.attr(locked, "ctype"), locked.attrs.concat([["CanEdit", "False"], ["Visible", "False"]]));
    fs.writeFileSync(sourceFile, X.stringify(xml, "\r\n"), "utf8");
    assert.strictEqual(studio.syncFeature(options).isChanged, false, "trạng thái trình soạn không bị coi là khác biệt");

    assert.strictEqual(c.apply([{ op: "set", node: "label_Name", props: { FontSize: 31 } }]).errorCount, 0);
    const report = studio.syncFeature(options);
    assert.deepStrictEqual(report.sources.map((s) => s.state), ["đổi"]);
    const after = csdNode(X.parse(fs.readFileSync(sourceFile, "utf8")), "label_Name");
    assert.strictEqual(X.attr(after, "FontSize"), "31");
    assert.strictEqual(X.attr(after, "CanEdit"), "False");
    assert.strictEqual(X.attr(after, "Visible"), "False");
});

test("file có animation timeline: bộ chuyển dừng với thông báo rõ thay vì làm mất animation", () => {
    const tree = L.parse(FIXTURE_TEXT);
    const timelines = L.get(L.get(L.get(L.get(tree, "Content"), "Content"), "Animation"), "Timelines");
    timelines.items.push({ type: "object", entries: [["ActionTag", core.numberNode(1, true)]] });
    assert.throws(() => csd.jsonToCsd({ profile: profile, assetDir: tmpRoot, resRoot: tmpRoot }, tree), /animation timeline/);
});
// #endregion

// #region Tests: quy ước cấu trúc
test("soát quy ước cấu trúc: image_Bg ngoài cùng là ô chứa không ảnh 46x46, nền ở image_Bg2, chữ gom theo cụm", () => {
    const build = (name, opList) => {
        const c = makeCase(name);
        const result = ops.applyPlan({ uiDir: c.uiDir, resRoot: c.resRoot, ops: [{ file: "DemoRuleGui", op: "create", type: "Scene" }].concat(opList.map((op) => Object.assign({ file: "DemoRuleGui", op: "add" }, op))) }, profile);
        assert.strictEqual(result.errorCount, 0, JSON.stringify(result.results.filter((r) => r.error)));
        ops.writePlanResult(result);
        const report = check.checkFile(path.join(c.uiDir, "DemoRuleGui.json"), profile, c.resRoot);
        assert.deepStrictEqual(report.errors, []);
        return report;
    };
    const hasNote = (list, pattern) => list.some((line) => pattern.test(line));

    // đúng quy ước: ô chứa gốc không ảnh, nền ở image_Bg2, cụm điểm có ô chứa riêng
    const good = build("rule-good", [
        { parent: "Scene", name: "image_Bg", template: "container", position: [568, 320] },
        { parent: "image_Bg", name: "image_Bg2", template: "image", image: "textures/demo_frame.png", position: [23, 23] },
        { parent: "image_Bg", name: "image_BgScore", template: "container", position: [23, 60] },
        { parent: "image_BgScore", name: "label_ScoreName", template: "label", position: [-20, 23], text: "Diem" },
        { parent: "image_BgScore", name: "label_Score", template: "label", position: [60, 23], text: "100" },
    ]);
    assert.ok(!hasNote(good.warnings, /image_Bg ngoài cùng/), "không cảnh báo khi đúng quy ước");
    assert.ok(!hasNote(good.info, /nằm trực tiếp dưới image_Bg/));

    // ảnh nền đặt thẳng lên image_Bg
    const textured = build("rule-textured", [
        { parent: "Scene", name: "image_Bg", template: "image", image: "textures/demo_frame.png", position: [568, 320] },
    ]);
    assert.ok(hasNote(textured.warnings, /image_Bg ngoài cùng đang mang ảnh textures\/demo_frame\.png/));

    // ô chứa gốc bị đổi cỡ, nhãn rải trực tiếp dưới nó
    const loose = build("rule-loose", [
        { parent: "Scene", name: "image_Bg", template: "container", position: [568, 320], size: [600, 400] },
        { parent: "image_Bg", name: "label_Score", template: "label", position: [300, 200], text: "100" },
    ]);
    assert.ok(hasNote(loose.warnings, /image_Bg ngoài cùng cỡ 600x400/));
    assert.ok(hasNote(loose.info, /node chữ nằm trực tiếp dưới image_Bg: label_Score/));
});

test("thanh tiến độ: mẩu 9-slice gắn thẳng vào LoadingBar bị cảnh báo; stretch-image dựng ảnh đúng cỡ, giữ mép, lặp vùng giữa", () => {
    const stretch = require("./lib/stretch.js");
    const c = makeCase("loadingbar");
    // mẩu 6x2: cột 0-1 đỏ (mép trái), cột 2-3 xanh lá (giữa), cột 4-5 xanh dương (mép phải)
    const colorAt = (x) => (x < 2 ? [255, 0, 0, 255] : (x < 4 ? [0, 255, 0, 255] : [0, 0, 255, 255]));
    const base = Buffer.alloc(6 * 2 * 4);
    for (let y = 0; y < 2; y++) for (let x = 0; x < 6; x++) Buffer.from(colorAt(x)).copy(base, (y * 6 + x) * 4);
    const baseFile = path.join(c.uiDir, "textures", "demo_bar.png");
    fs.writeFileSync(baseFile, stretch.encodePng(6, 2, base));

    const built = stretch.stretchImage(baseFile, { l: 2, r: 2, t: 0, b: 0 }, 20, 2);
    assert.deepStrictEqual(built.notes, []);
    const longFile = path.join(c.uiDir, "textures", "demo_bar_long.png");
    fs.writeFileSync(longFile, built.buffer);
    assert.deepStrictEqual(core.textureSize({ type: "Normal", path: "textures/demo_bar_long.png", plist: "" }, c.uiDir, c.resRoot), { w: 20, h: 2 });
    const again = stretch.stretchImage(longFile, { l: 2, r: 2, t: 0, b: 0 }, 20, 2);
    assert.ok(again.buffer.equals(built.buffer), "đọc lại ảnh vừa dựng ra đúng các điểm ảnh đã ghi");
    assert.throws(() => stretch.stretchImage(baseFile, { l: 2, r: 2, t: 0, b: 0 }, 3, 2), /nhỏ hơn tổng hai mép/);

    const report = (image) => {
        const result = ops.applyPlan({ uiDir: c.uiDir, resRoot: c.resRoot, ops: [
            { file: "DemoBarGui", op: "create", type: "Scene" },
            { file: "DemoBarGui", op: "add", parent: "Scene", name: "image_Bg", template: "container", position: [568, 320] },
            { file: "DemoBarGui", op: "add", parent: "image_Bg", name: "image_Progress", template: "loadingbar", image: "textures/demo_bar.png", size: [20, 2], position: [23, 23] },
            { file: "DemoBarGui", op: "setImage", node: "image_Progress", image: image, size: [20, 2] },
        ] }, profile);
        assert.strictEqual(result.errorCount, 0, JSON.stringify(result.results.filter((r) => r.error)));
        ops.writePlanResult(result);
        return check.checkFile(path.join(c.uiDir, "DemoBarGui.json"), profile, c.resRoot);
    };
    assert.ok(report("textures/demo_bar.png").warnings.some((w) => /image_Progress: LoadingBar cỡ 20x2 nhưng ảnh 6x2/.test(w)));
    assert.ok(!report("textures/demo_bar_long.png").warnings.some((w) => /LoadingBar/.test(w)));
});

test("đồng bộ ảnh không được file UI trỏ tới: ảnh đã có trong project được làm mới, --all-textures chép cả ảnh chưa có", () => {
    const c = makeCase("studio-textures");
    const projectDir = makeProject(c);
    const options = { featureDir: c.uiDir, projectDir: projectDir, resRoot: c.resRoot, profile: profile };
    fs.writeFileSync(path.join(c.uiDir, "textures", "demo_theme_b.png"), fakePng(10, 10));
    fs.writeFileSync(path.join(c.uiDir, "textures", "demo_theme_c.png"), fakePng(12, 12));
    // project đang giữ bản cũ của một ảnh đổi theo theme lúc chạy
    const studioTextures = path.join(projectDir, "cocosstudio", "textures");
    fs.mkdirSync(studioTextures, { recursive: true });
    fs.writeFileSync(path.join(studioTextures, "demo_theme_b.png"), fakePng(9, 9));

    const first = studio.syncFeature(options);
    assert.ok(first.copied.indexOf("textures/demo_theme_b.png") >= 0, "ảnh đã có trong project nhưng khác nội dung được làm mới");
    assert.ok(first.copied.indexOf("textures/demo_theme_c.png") < 0, "ảnh chưa có trong project và không ai trỏ tới thì để yên");
    assert.ok(fs.readFileSync(path.join(studioTextures, "demo_theme_b.png")).equals(fakePng(10, 10)));

    const all = studio.syncFeature(Object.assign({ isAllTextures: true }, options));
    assert.ok(all.copied.indexOf("textures/demo_theme_c.png") >= 0 && all.registered.indexOf("textures/demo_theme_c.png") >= 0);
    assert.strictEqual(studio.syncFeature(Object.assign({ isAllTextures: true }, options)).isChanged, false);
});
// #endregion

fs.rmSync(tmpRoot, { recursive: true, force: true });
console.log("\n" + passed + " test đạt" + (process.exitCode ? " — CÓ TEST LỖI" : ""));
