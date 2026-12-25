#!/usr/bin/env node
/**
 * studio_check.js — bài kiểm file do dev-ui-layout dựng bằng Cocos Studio thật. Chạy trên máy có Cocos Studio, từ gốc repo client.
 *
 *   node .claude/skills/dev-ui-layout/handoff/studio_check.js prepare --studio <thư mục ui_studio> [--force]
 *   node .claude/skills/dev-ui-layout/handoff/studio_check.js compare --label <tên lượt>
 *
 * prepare: dựng project thử ở docs/dev-ui-layout-test/project (bản sao project HeistEvent + 4 file của Quà Tích Lũy + 2 file
 *          công cụ dựng từ đầu), chụp lại các file nguồn vừa ghi.
 * compare: sau mỗi lần Publish trong Cocos Studio — so bản publish với file UI mong đợi, so file nguồn với bản đã chụp,
 *          ghi kết quả vào handoff/result/<tên lượt>.md.
 * Không ghi gì vào repo ui_studio và không sửa file UI nào của game: mọi thứ nằm trong docs/dev-ui-layout-test/ (bị gitignore).
 */
"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { spawnSync } = require("child_process");
const SCRIPTS = path.join(__dirname, "..", "scripts");
const L = require(path.join(SCRIPTS, "lib", "lossless.js"));
const X = require(path.join(SCRIPTS, "lib", "xml.js"));
const core = require(path.join(SCRIPTS, "lib", "core.js"));
const ops = require(path.join(SCRIPTS, "lib", "ops.js"));
const csd = require(path.join(SCRIPTS, "lib", "csd.js"));
const studio = require(path.join(SCRIPTS, "lib", "studio.js"));

// #region Constants
const TEST_ROOT = path.join("docs", "dev-ui-layout-test");
const PROJECT_DIR = path.join(TEST_ROOT, "project");
const DEMO_UI_DIR = path.join(TEST_ROOT, "ui");
const SNAPSHOT_DIR = path.join(TEST_ROOT, "snapshot");
const EXPECTED_FILE = path.join(TEST_ROOT, "expected.json");
const RESULT_DIR = path.join(__dirname, "result");
const BASE_PROJECT = "HeistEvent";
const DEMO_IMAGE = path.join("res", "content", "heistevent", "textures", "bg", "heistevent_bg_popup.png");
/** Ba nhóm file: đối chứng (file nguồn do chính Cocos Studio lưu), file nguồn dựng lại từ bản publish, file công cụ dựng từ đầu */
const GROUPS = [
    { key: "doi-chung", title: "Đối chứng — HeistEvent (file nguồn do Cocos Studio lưu)", uiDir: path.join("res", "content", "heistevent"), isControl: true },
    { key: "dung-lai", title: "Dựng lại từ bản publish — Quà Tích Lũy", uiDir: path.join("res", "content", "event", "accumulatetokenspendinevent") },
    { key: "dung-tu-dau", title: "Công cụ dựng từ đầu — DevUiLayoutDemo", uiDir: DEMO_UI_DIR },
];
const MAX_DIFF_LINES = 60;
const MAX_LINE = 260;
// #endregion

// #region Helpers
const hashOf = (file) => (fs.existsSync(file) ? crypto.createHash("md5").update(fs.readFileSync(file)).digest("hex") : null);

const uiNames = (dir) => fs.readdirSync(dir).filter((name) => /\.json$/i.test(name)).map((name) => name.replace(/\.json$/i, "")).filter((name) => {
    try {
        core.readUi(path.join(dir, name + ".json"));
        return true;
    } catch (e) {
        return false;
    }
}).sort();

const parseArgs = (argv) => {
    const args = {};
    for (let i = 0; i < argv.length; i++) {
        if (argv[i] === "--force") args.force = true;
        else if (argv[i].indexOf("--") === 0) args[argv[i].slice(2)] = argv[++i];
    }
    return args;
};

const requireRepoRoot = () => {
    if (!fs.existsSync("project.json") || !fs.existsSync(path.join("res", "content"))) throw new Error("Phải chạy từ thư mục gốc repo client (nơi có project.json và res/content)");
};

/** Khác biệt theo dòng giữa hai file bất kỳ, dùng git (không cần file nằm trong repo) */
const lineDiff = (fileA, fileB) => {
    const run = spawnSync("git", ["diff", "--no-index", "--no-color", "--unified=0", "--ignore-cr-at-eol", "--", fileA, fileB], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
    const lines = (run.stdout || "").split(/\r?\n/).filter((line) => /^[-+@]/.test(line) && !/^(---|\+\+\+) /.test(line));
    const shown = lines.slice(0, MAX_DIFF_LINES).map((line) => (line.length > MAX_LINE ? line.slice(0, MAX_LINE) + " …" : line));
    if (lines.length > MAX_DIFF_LINES) shown.push("… còn " + (lines.length - MAX_DIFF_LINES) + " dòng khác nữa");
    return shown;
};

const nodeMap = (tree) => {
    const map = {};
    const seen = {};
    L.walkNodes(tree, (node, parent, depth, nodePath) => {
        seen[nodePath] = (seen[nodePath] || 0) + 1;
        const key = nodePath + (seen[nodePath] > 1 ? "#" + seen[nodePath] : "");
        const own = {};
        node.entries.forEach((entry) => { if (entry[0] !== "Children") own[entry[0]] = L.stringify(entry[1], "\n").replace(/\s+/g, " "); });
        own["(thứ tự key)"] = L.keys(node).filter((k) => k !== "Children").join(",");
        map[key] = own;
    });
    return map;
};

/** Khác biệt theo từng node / key giữa bản publish mong đợi và bản Cocos Studio vừa publish */
const jsonDiff = (expectedText, publishedText) => {
    const out = [];
    let expected;
    let published;
    try {
        expected = L.parse(expectedText);
        published = L.parse(publishedText);
    } catch (e) {
        return ["không đọc được JSON: " + e.message];
    }
    ["ID", "Version", "Name", "Type"].forEach((key) => {
        if (core.str(expected, key) !== core.str(published, key)) out.push("khung file · " + key + ": mong đợi " + JSON.stringify(core.str(expected, key)) + " | Cocos Studio " + JSON.stringify(core.str(published, key)));
    });
    const used = (tree) => (core.usedResourcesNode(tree) ? core.usedResourcesNode(tree).items.map((item) => item.value).join(" | ") : "");
    if (used(expected) !== used(published)) out.push("UsedResources: mong đợi [" + used(expected) + "] | Cocos Studio [" + used(published) + "]");
    const a = nodeMap(expected);
    const b = nodeMap(published);
    Object.keys(a).filter((key) => !b[key]).forEach((key) => out.push("node chỉ có ở bản mong đợi: " + key));
    Object.keys(b).filter((key) => !a[key]).forEach((key) => out.push("node chỉ có ở bản Cocos Studio: " + key));
    Object.keys(a).filter((key) => b[key]).forEach((key) => {
        const keys = Object.keys(a[key]).concat(Object.keys(b[key])).filter((k, i, all) => all.indexOf(k) === i).filter((k) => a[key][k] !== b[key][k]);
        const valueKeys = keys.filter((k) => k.charAt(0) !== "(");
        (valueKeys.length > 0 ? valueKeys : keys).forEach((k) => out.push(key + " · " + k + ": mong đợi " + String(a[key][k]) + " | Cocos Studio " + String(b[key][k])));
    });
    if (out.length === 0) out.push("cây node và mọi giá trị giống nhau — chỉ khác cách viết (xuống dòng, khoảng trắng, dòng cuối file)");
    return out.slice(0, MAX_DIFF_LINES).map((line) => (line.length > MAX_LINE ? line.slice(0, MAX_LINE) + " …" : line)).concat(out.length > MAX_DIFF_LINES ? ["… còn " + (out.length - MAX_DIFF_LINES) + " khác biệt nữa"] : []);
};
// #endregion

// #region prepare
const prepare = (args) => {
    requireRepoRoot();
    if (!args.studio) throw new Error("prepare cần --studio <thư mục ui_studio (repo chứa các project Cocos Studio)>");
    const base = path.join(args.studio, BASE_PROJECT);
    if (!fs.existsSync(path.join(base, "cocosstudio")) || !fs.existsSync(path.join(base, "UI.ccs"))) throw new Error("Không thấy project nền " + base + " (cần UI.ccs và cocosstudio/). Kiểm lại đường dẫn --studio, hoặc pull repo ui_studio.");
    if (fs.existsSync(TEST_ROOT)) {
        if (!args.force) throw new Error("Đã có " + TEST_ROOT + " từ lần chạy trước. Thêm --force để xóa và dựng lại (chỉ xóa thư mục thử này).");
        fs.rmSync(TEST_ROOT, { recursive: true, force: true });
    }
    const profile = core.loadProfile();
    const log = [];
    const say = (line) => { log.push(line); console.log(line); };

    fs.mkdirSync(TEST_ROOT, { recursive: true });
    fs.cpSync(base, PROJECT_DIR, { recursive: true });
    // báo cáo được đưa lên git: chỉ ghi đường dẫn tương đối, không ghi đường dẫn riêng của máy chạy
    say("Project thử: " + PROJECT_DIR.split(path.sep).join("/") + " (bản sao của project " + BASE_PROJECT + ")");

    // file công cụ dựng từ đầu
    fs.mkdirSync(path.join(DEMO_UI_DIR, "textures"), { recursive: true });
    fs.copyFileSync(DEMO_IMAGE, path.join(DEMO_UI_DIR, "textures", "demo_bg.png"));
    const plan = JSON.parse(fs.readFileSync(path.join(__dirname, "demo-plan.json"), "utf8"));
    const planResult = ops.applyPlan(plan, profile);
    planResult.results.filter((r) => r.error).forEach((r) => say("  LỖI plan: " + r.label + " — " + r.error));
    if (planResult.errorCount > 0) throw new Error("Plan dựng file demo có lỗi — dừng");
    ops.writePlanResult(planResult);
    say("Dựng từ đầu: " + planResult.files.map((f) => path.basename(f.file)).join(", "));

    // đồng bộ sang project thử
    const expected = [];
    let isOk = true;
    GROUPS.forEach((group) => {
        if (!fs.existsSync(group.uiDir)) {
            say("BỎ QUA nhóm \"" + group.title + "\": không có thư mục " + group.uiDir);
            return;
        }
        const report = studio.syncFeature({ featureDir: group.uiDir, projectDir: PROJECT_DIR, resRoot: "res", profile: profile, isDryRun: !!group.isControl });
        say("\n" + group.title + (group.isControl ? " — chỉ chạy thử, không ghi" : ""));
        report.sources.forEach((source) => say("  " + source.state.padEnd(10) + source.name));
        if (report.copied.length > 0) say("  chép tài nguyên: " + report.copied.join(", "));
        if (report.registered.length > 0) say("  đăng ký vào file project: " + report.registered.join(", "));
        report.warnings.forEach((warning) => say("  CẦN XEM: " + warning));
        if (group.isControl && report.sources.some((source) => source.state !== "không đổi")) {
            say("  LƯU Ý: file nguồn đối chứng khác bản publish trong repo — hai repo đang lệch nhau, ghi lại trong báo cáo");
        }
        report.sources.forEach((source) => {
            const name = source.name.replace(/\.csd$/i, "");
            const sourceFile = path.join(PROJECT_DIR, "cocosstudio", name + ".csd");
            const expectedFile = path.join(group.uiDir, name + ".json");
            // tự kiểm: công cụ publish file nguồn vừa ghi phải ra đúng file UI
            let selfCheck = "";
            if (!group.isControl) {
                const back = L.stringify(csd.csdToJson({ profile: profile, fileName: name, isEditedInSession: core.detectTieMode(core.readUi(expectedFile).tree) === false }, X.parse(fs.readFileSync(sourceFile, "utf8"))), "\r\n");
                selfCheck = back === fs.readFileSync(expectedFile, "utf8") ? "khớp" : "LỆCH";
                if (selfCheck === "LỆCH") isOk = false;
            }
            const publishedFile = path.join(PROJECT_DIR, "res", name + ".json");
            expected.push({ name: name, group: group.key, expected: expectedFile, source: sourceFile, published: publishedFile, publishedHashAtPrepare: hashOf(publishedFile), selfCheck: selfCheck });
        });
    });
    say("\nTự kiểm (công cụ publish ngược file nguồn vừa ghi): " + expected.filter((e) => e.selfCheck).map((e) => e.name + " " + e.selfCheck).join(", "));

    // chụp lại file nguồn + file project để biết Cocos Studio có ghi lại gì không
    fs.mkdirSync(SNAPSHOT_DIR, { recursive: true });
    expected.forEach((entry) => fs.copyFileSync(entry.source, path.join(SNAPSHOT_DIR, entry.name + ".csd")));
    fs.copyFileSync(path.join(PROJECT_DIR, "UI.ccs"), path.join(SNAPSHOT_DIR, "UI.ccs"));
    fs.writeFileSync(EXPECTED_FILE, JSON.stringify(expected, null, 1), "utf8");

    fs.mkdirSync(RESULT_DIR, { recursive: true });
    fs.writeFileSync(path.join(RESULT_DIR, "0-prepare.md"), "# Kết quả prepare\n\nNode " + process.version + "\n\n```text\n" + log.join("\n") + "\n```\n", "utf8");
    say("\nĐã ghi " + path.join(RESULT_DIR, "0-prepare.md"));
    say("Tiếp theo: mở " + path.resolve(PROJECT_DIR, "UI.ccs") + " bằng Cocos Studio, làm theo cocos-studio-check.md.");
    return isOk ? 0 : 1;
};
// #endregion

// #region compare
const compare = (args) => {
    requireRepoRoot();
    if (!args.label || !/^[\w.-]+$/.test(args.label)) throw new Error("compare cần --label <tên lượt, chỉ gồm chữ, số, gạch nối> — vd 1-publish-chua-mo-file");
    if (!fs.existsSync(EXPECTED_FILE)) throw new Error("Chưa chạy prepare (không thấy " + EXPECTED_FILE + ")");
    const expected = JSON.parse(fs.readFileSync(EXPECTED_FILE, "utf8"));
    const out = ["# Lượt `" + args.label + "`", "", "Thời điểm: " + new Date().toISOString(), ""];
    const details = [];
    const counts = { same: 0, different: 0, missing: 0, stale: 0 };

    GROUPS.forEach((group) => {
        const entries = expected.filter((entry) => entry.group === group.key);
        if (entries.length === 0) return;
        out.push("## " + group.title, "", "| File | Bản publish | File nguồn so với lúc prepare |", "|---|---|---|");
        entries.forEach((entry) => {
            // bản publish
            let publishState;
            if (!fs.existsSync(entry.published)) {
                publishState = "CHƯA CÓ — Cocos Studio chưa publish file này";
                counts.missing++;
            } else {
                const isRewritten = hashOf(entry.published) !== entry.publishedHashAtPrepare || fs.statSync(entry.published).mtimeMs > fs.statSync(EXPECTED_FILE).mtimeMs;
                const publishedText = fs.readFileSync(entry.published, "utf8");
                const expectedText = fs.readFileSync(entry.expected, "utf8");
                if (publishedText === expectedText) {
                    publishState = "giống từng byte" + (isRewritten ? "" : " (file có từ trước, Cocos Studio chưa ghi lại)");
                    counts[isRewritten ? "same" : "stale"]++;
                } else {
                    publishState = "KHÁC — xem chi tiết";
                    counts.different++;
                    details.push("### Bản publish `" + entry.name + ".json` khác file mong đợi `" + entry.expected.split(path.sep).join("/") + "`", "", "```text");
                    jsonDiff(expectedText, publishedText).forEach((line) => details.push(line));
                    details.push("```", "");
                }
            }
            // file nguồn
            const snapshot = path.join(SNAPSHOT_DIR, entry.name + ".csd");
            let sourceState = "không đổi";
            if (!fs.existsSync(entry.source)) sourceState = "ĐÃ MẤT";
            else if (hashOf(entry.source) !== hashOf(snapshot)) {
                sourceState = "Cocos Studio đã ghi lại — xem chi tiết";
                details.push("### File nguồn `" + entry.name + ".csd`: dòng `-` là bản lúc prepare, dòng `+` là bản Cocos Studio ghi", "", "```diff");
                lineDiff(snapshot, entry.source).forEach((line) => details.push(line));
                details.push("```", "");
            }
            out.push("| " + entry.name + " | " + publishState + " | " + sourceState + " |");
        });
        out.push("");
    });

    const ccsNow = path.join(PROJECT_DIR, "UI.ccs");
    const ccsBefore = path.join(SNAPSHOT_DIR, "UI.ccs");
    if (hashOf(ccsNow) === hashOf(ccsBefore)) out.push("File project `UI.ccs`: không đổi so với lúc prepare.", "");
    else {
        out.push("File project `UI.ccs`: Cocos Studio đã ghi lại — xem chi tiết.", "");
        details.push("### File project `UI.ccs`: dòng `-` là bản lúc prepare, dòng `+` là bản Cocos Studio ghi", "", "```diff");
        lineDiff(ccsBefore, ccsNow).forEach((line) => details.push(line));
        details.push("```", "");
    }
    out.push("Tổng: bản publish giống từng byte " + counts.same + " · khác " + counts.different + " · chưa có " + counts.missing + " · chưa được ghi lại " + counts.stale, "");
    if (details.length > 0) out.push("## Chi tiết", "");
    const text = out.concat(details).join("\n") + "\n";
    fs.mkdirSync(RESULT_DIR, { recursive: true });
    const resultFile = path.join(RESULT_DIR, args.label + ".md");
    fs.writeFileSync(resultFile, text, "utf8");
    console.log(text);
    console.log("→ ghi " + resultFile);
    return 0;
};
// #endregion

// #region CLI
const main = () => {
    const command = process.argv[2];
    const args = parseArgs(process.argv.slice(3));
    if (command === "prepare") return prepare(args);
    if (command === "compare") return compare(args);
    console.log("Dùng: node studio_check.js prepare --studio <thư mục ui_studio> [--force] | compare --label <tên lượt>");
    return 1;
};

try {
    process.exitCode = main();
} catch (e) {
    console.error("LỖI: " + e.message);
    process.exitCode = 1;
}
// #endregion
