"use strict";
/**
 * Đồng bộ file UI của một feature sang project Cocos Studio (thư mục có file project .ccs + thư mục cocosstudio/):
 *   - mỗi file UI .json → cocosstudio/<tên>.csd, giữ lại trạng thái trình soạn của file nguồn cũ nếu có;
 *   - ảnh lẻ / font mà file UI dùng → chép vào cocosstudio/<Path>;
 *   - đăng ký file mới vào file project .ccs đúng thẻ, đúng thư mục, đúng thứ tự.
 * Quy tắc của file .ccs rút từ 106 project thật (xem references/csd.md).
 */

const fs = require("fs");
const path = require("path");
const L = require("./lossless.js");
const X = require("./xml.js");
const core = require("./core.js");
const csd = require("./csd.js");

// #region Constants
/** Trạng thái chỉ trình soạn biết (ẩn bằng nút con mắt, khóa node) — bản publish không có nên phải lấy từ file nguồn cũ */
const EDITOR_STATE_ATTRS = ["Visible", "CanEdit"];
const SCALE9_ATTRS = ["Scale9OriginX", "Scale9OriginY", "Scale9Width", "Scale9Height"];
const IMAGE_TAGS = ["FileData", "NormalFileData", "PressedFileData", "DisabledFileData", "ImageFileData"];
const TAG_BY_EXTENSION = { ".csd": "Project", ".png": "Image", ".jpg": "Image", ".jpeg": "Image", ".fnt": "Fnt", ".ttf": "TTF" };
/** Cocos Studio (.NET) sắp tên theo kiểu từ điển: ký hiệu < chữ số < chữ cái, không phân biệt hoa thường ở lượt so đầu */
const NAME_ORDER = new Intl.Collator("en", { sensitivity: "variant" });
// #endregion

// #region Editor state
const nodeElements = (xmlRoot) => {
    const out = [];
    const objectData = X.child(X.child(X.child(xmlRoot, "Content"), "Content"), "ObjectData");
    const visit = (element, parentPath) => {
        const seen = {};
        const here = parentPath + "/" + X.attr(element, "Name");
        out.push({ path: here, element: element });
        const children = X.child(element, "Children");
        if (!children) return;
        children.children.forEach((kid) => {
            // tên trùng trong cùng một cha: phân biệt theo thứ tự xuất hiện
            const name = X.attr(kid, "Name");
            seen[name] = (seen[name] || 0) + 1;
            visit(kid, here + (seen[name] > 1 ? "#" + seen[name] : ""));
        });
    };
    if (objectData) visit(objectData, "");
    return out;
};

const sameChild = (a, b, tag) => {
    const x = X.child(a, tag);
    const y = X.child(b, tag);
    if (!x || !y) return !x && !y;
    return x.attrs.map((pair) => pair.join("=")).join(" ") === y.attrs.map((pair) => pair.join("=")).join(" ");
};

/**
 * Mang trạng thái trình soạn từ file nguồn cũ sang file nguồn vừa dựng, ghép node theo đường dẫn tên:
 *   - Visible / CanEdit: lấy nguyên của file cũ;
 *   - 4 mép 9-slice: giữ của file cũ khi vùng giữa và ảnh của node không đổi (mép cũ có thể là trạng thái
 *     còn lưu từ ảnh trước đó — không suy lại được từ bản publish).
 * @returns {Number} số node ghép được
 */
const mergeEditorState = (profile, fresh, old) => {
    const oldGroup = X.child(old, "PropertyGroup");
    const freshGroup = X.child(fresh, "PropertyGroup");
    // File chép từ file khác rồi đổi tên vẫn giữ tên cũ bên trong; bản publish lấy tên theo tên file nên không ảnh hưởng
    if (oldGroup && freshGroup && X.attr(oldGroup, "ID") === X.attr(freshGroup, "ID")) {
        freshGroup.attrs.forEach((pair) => { if (pair[0] === "Name") pair[1] = X.attr(oldGroup, "Name"); });
    }
    const oldByPath = {};
    nodeElements(old).forEach((entry) => { if (!oldByPath[entry.path]) oldByPath[entry.path] = entry.element; });
    let matched = 0;
    nodeElements(fresh).forEach((entry) => {
        const before = oldByPath[entry.path];
        const element = entry.element;
        if (!before || X.attr(before, "ctype") !== X.attr(element, "ctype")) return;
        matched++;
        let attrs = element.attrs.slice();
        EDITOR_STATE_ATTRS.forEach((name) => {
            const value = X.attr(before, name);
            if (value !== undefined && X.attr(element, name) === undefined) attrs.push([name, value]);
        });
        const isSameSlice = SCALE9_ATTRS.every((name) => X.attr(before, name) === X.attr(element, name)) && IMAGE_TAGS.every((tag) => sameChild(before, element, tag));
        if (isSameSlice && X.attr(element, "Scale9Width") !== undefined) {
            attrs = attrs.filter((pair) => csd.EAGE_ATTRS.indexOf(pair[0]) < 0);
            csd.EAGE_ATTRS.forEach((name) => { if (X.attr(before, name) !== undefined) attrs.push([name, X.attr(before, name)]); });
        }
        element.attrs = csd.orderAttrs(profile, X.attr(element, "ctype"), attrs);
    });
    return matched;
};
// #endregion

// #region Project file (.ccs)
const stem = (name) => {
    const dot = name.lastIndexOf(".");
    return dot > 0 ? name.slice(0, dot) : name;
};

const isFolderEntry = (element) => element.tag === "Folder" || element.tag === "PlistImageFolder";

const fullName = (element) => X.decode(element.tag === "PlistImageFolder" ? X.attr(element, "PListFile") : X.attr(element, "Name"));

/**
 * So tên hai mục như Cocos Studio: theo tên bỏ đuôi (thư mục khung ảnh của atlas theo tên file plist), gạch nối và nháy đơn
 * không tính (kiểu sắp chữ của .NET); tên bỏ đuôi trùng nhau thì so cả tên — a.fnt đứng trước a.png, a.jpg trước a.png.
 */
const compareEntries = (a, b) => {
    const plain = (element) => stem(fullName(element)).split("-").join("").split("'").join("");
    return NAME_ORDER.compare(plain(a), plain(b)) || NAME_ORDER.compare(fullName(a), fullName(b));
};

const rootFolderOf = (ccsRoot) => {
    const solution = X.child(ccsRoot, "SolutionFolder");
    const group = solution ? X.child(solution, "Group") : null;
    const rootFolder = group ? X.child(group, "RootFolder") : null;
    if (!rootFolder) throw new Error("File project .ccs không có RootFolder");
    return rootFolder;
};

/** Thư mục đứng trước file; trong mỗi nhóm chèn trước mục đầu tiên có tên lớn hơn (danh sách thật gần như luôn đã sắp) */
const insertSorted = (folder, element) => {
    const firstFile = folder.children.findIndex((child) => !isFolderEntry(child));
    const filesFrom = firstFile < 0 ? folder.children.length : firstFile;
    const start = isFolderEntry(element) ? 0 : filesFrom;
    const end = isFolderEntry(element) ? filesFrom : folder.children.length;
    let position = end;
    for (let i = start; i < end; i++) {
        if (compareEntries(element, folder.children[i]) < 0) {
            position = i;
            break;
        }
    }
    folder.children.splice(position, 0, element);
};

const findEntry = (folder, name) => folder.children.find((child) => (X.attr(child, "Name") || "").toLowerCase() === name.toLowerCase());

/**
 * Đăng ký một file vào project. Ảnh đi kèm font bitmap / atlas không đăng ký riêng (Cocos Studio chỉ ghi file .fnt / .plist).
 * @param {String} relPath đường dẫn tính từ cocosstudio/, dùng dấu "/"
 * @param {String} [fileType] Scene | Layer | Node — bắt buộc với file .csd
 * @returns {Boolean} true nếu vừa thêm, false nếu đã có
 */
const registerFile = (ccsRoot, relPath, fileType) => {
    const parts = relPath.split("/").filter((part) => part !== "");
    const name = parts[parts.length - 1];
    const tag = TAG_BY_EXTENSION[path.extname(name).toLowerCase()];
    if (!tag) throw new Error("Chưa biết cách đăng ký loại file này vào project: " + relPath);
    let folder = rootFolderOf(ccsRoot);
    parts.slice(0, -1).forEach((dirName) => {
        let next = folder.children.find((child) => child.tag === "Folder" && X.attr(child, "Name").toLowerCase() === dirName.toLowerCase());
        if (!next) {
            next = { tag: "Folder", attrs: [["Name", X.encode(dirName)]], children: [] };
            insertSorted(folder, next);
        }
        folder = next;
    });
    if (findEntry(folder, name)) return false;
    const attrs = [["Name", X.encode(name)]];
    if (tag === "Project") attrs.push(["Type", fileType || "Layer"]);
    insertSorted(folder, { tag: tag, attrs: attrs, children: [] });
    return true;
};

const isRegistered = (ccsRoot, relPath) => {
    const parts = relPath.split("/").filter((part) => part !== "");
    let folder = rootFolderOf(ccsRoot);
    for (let i = 0; i < parts.length - 1; i++) {
        folder = folder.children.find((child) => child.tag === "Folder" && X.attr(child, "Name").toLowerCase() === parts[i].toLowerCase());
        if (!folder) return false;
    }
    return !!findEntry(folder, parts[parts.length - 1]);
};

const hasAtlas = (ccsRoot, plistPath) => {
    const parts = plistPath.split("/").filter((part) => part !== "");
    let folder = rootFolderOf(ccsRoot);
    for (let i = 0; i < parts.length - 1; i++) {
        folder = folder.children.find((child) => child.tag === "Folder" && X.attr(child, "Name").toLowerCase() === parts[i].toLowerCase());
        if (!folder) return false;
    }
    return folder.children.some((child) => child.tag === "PlistImageFolder" && X.attr(child, "PListFile").toLowerCase() === parts[parts.length - 1].toLowerCase());
};
// #endregion

// #region Sync
const findProject = (projectDir) => {
    if (!fs.existsSync(projectDir)) throw new Error("Không thấy project Cocos Studio: " + projectDir);
    const ccsFiles = fs.readdirSync(projectDir).filter((name) => /\.ccs$/i.test(name));
    const sourceDir = path.join(projectDir, "cocosstudio");
    if (ccsFiles.length !== 1 || !fs.existsSync(sourceDir)) {
        throw new Error("Thư mục project phải có đúng 1 file .ccs và thư mục cocosstudio/ (" + projectDir + "). Feature mới: chép một project có sẵn rồi đổi tên thư mục.");
    }
    return { ccsFile: path.join(projectDir, ccsFiles[0]), sourceDir: sourceDir };
};

const sameBytes = (fileA, fileB) => fs.existsSync(fileA) && fs.existsSync(fileB) && fs.readFileSync(fileA).equals(fs.readFileSync(fileB));

/**
 * @param {{featureDir, projectDir, resRoot, profile, only: String[], isDryRun: Boolean, isAllTextures: Boolean}} options
 *        isAllTextures: chép và đăng ký cả ảnh trong textures/ mà không file UI nào trỏ tới (ảnh đổi theo theme / trạng thái lúc chạy)
 * @returns {{sources: Array, copied: String[], registered: String[], warnings: String[], isChanged: Boolean}}
 */
const syncFeature = (options) => {
    const profile = options.profile;
    const featureDir = path.resolve(options.featureDir);
    const resRoot = path.resolve(options.resRoot || "res");
    const project = findProject(path.resolve(options.projectDir));
    const ccsText = fs.readFileSync(project.ccsFile, "utf8");
    const ccsRoot = X.parse(ccsText);
    const report = { sources: [], copied: [], registered: [], warnings: [], isChanged: false };
    const writes = [];
    const copies = [];
    const wanted = {};

    const uiFiles = fs.readdirSync(featureDir).filter((name) => /\.json$/i.test(name)).sort();
    uiFiles.forEach((name) => {
        const base = name.replace(/\.json$/i, "");
        if (options.only && options.only.length > 0 && options.only.indexOf(base) < 0) return;
        let ui;
        try {
            ui = core.readUi(path.join(featureDir, name));
        } catch (e) {
            return;
        }
        if (core.str(ui.tree, "Version") !== profile.version) {
            report.warnings.push(name + ": Version " + core.str(ui.tree, "Version") + " khác hồ sơ format (" + profile.version + ") — bỏ qua");
            return;
        }
        let xml;
        try {
            xml = csd.jsonToCsd({ profile: profile, assetDir: featureDir, resRoot: resRoot }, ui.tree);
        } catch (e) {
            report.warnings.push(name + ": " + e.message + " — bỏ qua");
            return;
        }
        const target = path.join(project.sourceDir, base + ".csd");
        let state = "mới";
        if (fs.existsSync(target)) {
            const oldText = fs.readFileSync(target, "utf8").replace(/^﻿/, "");
            let oldRoot = null;
            try {
                oldRoot = X.parse(oldText);
            } catch (e) {
                report.warnings.push(base + ".csd: file nguồn cũ không đọc được, ghi đè");
            }
            if (oldRoot) mergeEditorState(profile, xml, oldRoot);
            state = X.stringify(xml, "\r\n") === oldText ? "không đổi" : "đổi";
        }
        if (state !== "không đổi") writes.push({ file: target, text: X.stringify(xml, "\r\n") });
        report.sources.push({ name: base + ".csd", state: state, type: core.str(ui.tree, "Type") });
        if (registerFile(ccsRoot, base + ".csd", core.str(ui.tree, "Type"))) report.registered.push(base + ".csd");

        // tài nguyên file này dùng
        L.walkNodes(ui.tree, (node) => node.entries.forEach((entry) => {
            const value = entry[1];
            if (value.type !== "object" || !L.get(value, "Path") || !L.get(value, "Type")) return;
            const type = core.str(value, "Type");
            const resPath = core.str(value, "Path");
            const plist = core.str(value, "Plist");
            if (type === "PlistSubImage" || type === "MarkedSubImage") {
                if (plist !== "") wanted["atlas:" + plist] = true;
            } else if (type === "Normal" && resPath !== "") {
                wanted["file:" + resPath] = true;
            }
        }));
    });

    Object.keys(wanted).sort().forEach((key) => {
        const resPath = key.slice(key.indexOf(":") + 1);
        if (key.indexOf("atlas:") === 0) {
            if (!hasAtlas(ccsRoot, resPath)) report.warnings.push("Atlas " + resPath + " chưa có trong project — thêm bằng Cocos Studio (kéo file .plist + .png vào khung Resources)");
            return;
        }
        const extension = path.extname(resPath).toLowerCase();
        if (!TAG_BY_EXTENSION[extension] || extension === ".csd") {
            report.warnings.push("Không biết đăng ký tài nguyên " + resPath + " — thêm bằng Cocos Studio");
            return;
        }
        // font bitmap kéo theo ảnh của nó
        const group = extension === ".fnt" ? [resPath, resPath.replace(/\.fnt$/i, ".png")] : [resPath];
        group.forEach((item) => {
            const source = [path.join(featureDir, item), path.join(resRoot, item)].find((candidate) => fs.existsSync(candidate));
            const target = path.join(project.sourceDir, item);
            if (!source) {
                if (!fs.existsSync(target)) report.warnings.push("Không tìm thấy " + item + " trong feature lẫn " + path.relative(process.cwd(), resRoot));
                return;
            }
            if (!sameBytes(source, target)) {
                copies.push({ from: source, to: target });
                report.copied.push(item);
            }
        });
        if (registerFile(ccsRoot, resPath)) report.registered.push(resPath);
    });

    // Ảnh không được file UI nào trỏ tới (code đổi lúc chạy): ảnh đã có trong project thì giữ cho khớp nội dung;
    // ảnh chưa có thì chỉ đưa sang khi được yêu cầu (isAllTextures)
    const textureDir = path.join(featureDir, "textures");
    const listImages = (dir, prefix) => {
        if (!fs.existsSync(dir)) return [];
        let found = [];
        fs.readdirSync(dir, { withFileTypes: true }).forEach((entry) => {
            if (entry.isDirectory()) found = found.concat(listImages(path.join(dir, entry.name), prefix + entry.name + "/"));
            else if (/\.(png|jpg|jpeg)$/i.test(entry.name)) found.push(prefix + entry.name);
        });
        return found;
    };
    listImages(textureDir, "textures/").sort().forEach((item) => {
        if (wanted["file:" + item] || report.copied.indexOf(item) >= 0) return;
        const source = path.join(featureDir, item);
        const target = path.join(project.sourceDir, item);
        const isInProject = fs.existsSync(target);
        if (isInProject ? sameBytes(source, target) : !options.isAllTextures) return;
        copies.push({ from: source, to: target });
        report.copied.push(item);
        if (!isInProject && registerFile(ccsRoot, item)) report.registered.push(item);
    });

    const newCcsText = X.stringify(ccsRoot, "\r\n");
    report.isChanged = writes.length > 0 || copies.length > 0 || newCcsText !== ccsText;
    if (!options.isDryRun) {
        writes.forEach((item) => fs.writeFileSync(item.file, item.text, "utf8"));
        copies.forEach((item) => {
            fs.mkdirSync(path.dirname(item.to), { recursive: true });
            fs.copyFileSync(item.from, item.to);
        });
        if (newCcsText !== ccsText) fs.writeFileSync(project.ccsFile, newCcsText, "utf8");
    }
    report.ccsFile = project.ccsFile;
    return report;
};
// #endregion

module.exports = {
    syncFeature: syncFeature, mergeEditorState: mergeEditorState, registerFile: registerFile, isRegistered: isRegistered, hasAtlas: hasAtlas,
    rootFolderOf: rootFolderOf, isFolderEntry: isFolderEntry, nodeElements: nodeElements, EDITOR_STATE_ATTRS: EDITOR_STATE_ATTRS,
};
