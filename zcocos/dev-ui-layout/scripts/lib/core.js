"use strict";
/**
 * Lõi của dev-ui-layout: ghi số đúng kiểu Cocos Studio, chèn key đúng thứ tự, tính lại các trường
 * trình soạn tự sinh (PrePosition, PreSize, 4 lề, Scale9*), đọc cỡ ảnh, và danh sách UsedResources.
 * Mọi quy tắc ở đây đều đã đo trên file thật của repo — xem references/format.md.
 */

const fs = require("fs");
const path = require("path");
const L = require("./lossless.js");

// #region Constants
/** Key bị lược khỏi file khi mang giá trị mặc định */
const OMIT_WHEN = {
    VisibleForFrame: true, Alpha: 255, Scale9Enable: false, Scale9OriginX: 0, Scale9OriginY: 0,
    LeftMargin: 0, RightMargin: 0, TopMargin: 0, BottomMargin: 0, RotationSkewX: 0, RotationSkewY: 0,
    PositionPercentXEnabled: false, PositionPercentYEnabled: false, TouchEnable: false, IsCustomSize: false,
};
/** Node cha tự sắp con theo vùng cuộn / trang → công thức lề theo Size của cha không áp dụng */
const SELF_LAYOUT_PARENTS = ["PageViewObjectData", "ListViewObjectData", "ScrollViewObjectData"];
/** Key chứa tham chiếu ảnh chính của từng loại node */
const IMAGE_KEY = {
    ImageViewObjectData: "FileData", SpriteObjectData: "FileData", LoadingBarObjectData: "ImageFileData",
    ButtonObjectData: "NormalFileData", PanelObjectData: "FileData",
};
const DEFAULT_IMAGE_SIZE = { w: 46, h: 46 };
/** Cỡ các ảnh giữ chỗ của Cocos Studio (suy từ 4 mép 9-slice trong file nguồn: 1978 node 46x46, 896 nút 46x36) */
const DEFAULT_IMAGE_SIZES = {
    "Default/Button_Normal.png": { w: 46, h: 36 }, "Default/Button_Press.png": { w: 46, h: 36 }, "Default/Button_Disable.png": { w: 46, h: 36 },
};
/** Ảnh giữ chỗ Cocos Studio đặt cho node chưa có ảnh, theo key */
const DEFAULT_IMAGE_PATH = {
    "ImageViewObjectData.FileData": "Default/ImageFile.png", "SpriteObjectData.FileData": "Default/Sprite.png",
    "LoadingBarObjectData.ImageFileData": "Default/LoadingBarFile.png", "ButtonObjectData.NormalFileData": "Default/Button_Normal.png",
    "ButtonObjectData.PressedFileData": "Default/Button_Press.png", "ButtonObjectData.DisabledFileData": "Default/Button_Disable.png",
};
const MAX_INDEX_DEPTH = 5;
// #endregion

// #region Profile
let profileCache = null;

const loadProfile = (file) => {
    if (profileCache && !file) return profileCache;
    const target = file || path.join(__dirname, "..", "format-profile.json");
    if (!fs.existsSync(target)) throw new Error("Chưa có hồ sơ format: " + target + " — chạy lệnh `profile` trước");
    const profile = JSON.parse(fs.readFileSync(target, "utf8"));
    profile.intKeySet = {};
    profile.subDefaults = Object.assign({}, profile.subDefaults || {}, (profile.csd && profile.csd.subDefaults) || {});
    // Màu: thành phần bằng 255 không được publish, ở mọi thẻ màu — đo trên cặp file nguồn / bản publish: 44957 lần lược, 0 lần ghi
    Object.keys(profile.subKeyOrder || {}).filter((key) => /Color$/.test(key)).forEach((key) => {
        ["R", "G", "B"].forEach((part) => { profile.subDefaults[key + "." + part] = 255; });
    });
    (profile.intKeys || []).forEach((k) => { profile.intKeySet[k] = true; });
    if (!file) profileCache = profile;
    return profile;
};
// #endregion

// #region Numbers
/**
 * Đúng nửa (…5) ở chữ số thứ 5: true = làm tròn ra xa 0, false = về số chẵn.
 * Đây là đặc tính của từng file (xem detectTieMode) — đặt trước khi sửa / dựng một file, trả về false khi xong.
 */
let isTieAwayFromZero = false;

const setTieMode = (isAway) => { isTieAwayFromZero = !!isAway; };

const getTieMode = () => isTieAwayFromZero;

/**
 * Kiểu làm tròn cho file chưa có giá trị đúng nửa nào (không nhận biết được): mặc định ra xa 0 — là dạng Cocos Studio publish
 * khi file không bị sửa trong phiên (chép số của file nguồn), tức đúng tình huống của file công cụ vừa dựng / vừa đồng bộ.
 * Script đo đổi sang về số chẵn khi so với bản Cocos Studio xuất ngay sau một phiên sửa.
 */
let isUnknownTieAway = true;

const setUnknownTieMode = (isAway) => { isUnknownTieAway = !!isAway; };

const getUnknownTieMode = () => isUnknownTieAway;

/** Cocos Studio giữ số thực 32-bit, ghi tối đa 4 chữ số thập phân, đúng nửa thì làm tròn về số chẵn, luôn có ít nhất 1 chữ số thập phân */
/**
 * @param {Boolean} isTieAway đúng nửa ở chữ số thứ 5: true = làm tròn ra xa 0 (file nguồn .csd), false = về số chẵn (bản publish .json)
 */
const formatFloatWith = (value, isTieAway) => {
    const magnitude = Math.abs(Math.fround(value)) * 10000;
    const floor = Math.floor(magnitude);
    const diff = magnitude - floor;
    let rounded;
    if (diff > 0.5) rounded = floor + 1;
    else if (diff < 0.5) rounded = floor;
    else rounded = isTieAway || floor % 2 !== 0 ? floor + 1 : floor;
    if (Math.fround(value) < 0) rounded = -rounded;
    if (rounded === 0) return "0.0";
    const sign = rounded < 0 ? "-" : "";
    const digits = String(Math.abs(rounded));
    const padded = digits.length <= 4 ? new Array(5 - digits.length + 1).join("0") + digits : digits;
    const whole = padded.slice(0, -4);
    const frac = padded.slice(-4).replace(/0+$/, "");
    return sign + whole + "." + (frac === "" ? "0" : frac);
};

const formatFloat = (value) => formatFloatWith(value, isTieAwayFromZero);

const numberNode = (value, isInt) => {
    const raw = isInt ? String(Math.round(value)) : formatFloat(value);
    return { type: "number", raw: raw, value: Number(raw) };
};

const stringNode = (value) => ({ type: "string", value: value, raw: JSON.stringify(value) });

const boolNode = (value) => ({ type: "bool", value: !!value });
// #endregion

// #region Tree access
const num = (obj, key, sub) => {
    let node = L.get(obj, key);
    if (node && sub != null) node = L.get(node, sub);
    return node && node.type === "number" ? node.value : 0;
};

const str = (obj, key) => {
    const node = L.get(obj, key);
    return node && node.type === "string" ? node.value : "";
};

const ctypeOf = (node) => str(node, "ctype");

const nameOf = (node) => str(node, "Name");

const childrenOf = (node) => {
    const children = L.get(node, "Children");
    return children && children.type === "array" ? children.items : [];
};

const removeKey = (obj, key) => {
    const index = obj.entries.findIndex((e) => e[0] === key);
    if (index < 0) return false;
    obj.entries.splice(index, 1);
    return true;
};

/**
 * Đặt key vào object theo đúng thứ tự Cocos Studio ghi (order = danh sách key của loại node / object con).
 * Key đã có → thay giá trị tại chỗ.
 */
const setKey = (obj, key, valueNode, order) => {
    const existing = obj.entries.findIndex((e) => e[0] === key);
    if (existing >= 0) {
        obj.entries[existing][1] = valueNode;
        return;
    }
    const rank = order ? order.indexOf(key) : -1;
    if (rank < 0) throw new Error("Key \"" + key + "\" không có trong hồ sơ format của loại node này — kiểm tra tên key, hoặc chạy lại lệnh `profile`");
    let position = 0;
    obj.entries.forEach((entry, index) => {
        const otherRank = order.indexOf(entry[0]);
        if (otherRank >= 0 && otherRank < rank) position = index + 1;
    });
    obj.entries.splice(position, 0, [key, valueNode]);
};

const nodeOrder = (profile, node) => {
    const order = profile.keyOrder[ctypeOf(node)];
    if (!order) throw new Error("Hồ sơ format chưa có loại node " + ctypeOf(node));
    return order;
};

/** Đặt giá trị vô hướng cho 1 key của node; trùng giá trị mặc định thì lược key */
const setScalar = (profile, node, key, value) => {
    if (Object.prototype.hasOwnProperty.call(OMIT_WHEN, key) && OMIT_WHEN[key] === value) {
        removeKey(node, key);
        return;
    }
    let valueNode;
    if (typeof value === "boolean") valueNode = boolNode(value);
    else if (typeof value === "number") valueNode = numberNode(value, !!profile.intKeySet[key]);
    else valueNode = stringNode(String(value));
    setKey(node, key, valueNode, nodeOrder(profile, node));
};

/** Đặt object con dạng { X, Y } / { ScaleX, ScaleY } / { Type, Path, Plist } */
const setObject = (profile, node, key, values) => {
    const subOrder = profile.subKeyOrder[key] || Object.keys(values);
    const defaults = profile.subDefaults || {};
    // Thành phần mang giá trị mặc định (neo = 0, màu = 255) không được ghi ra
    const entries = subOrder.filter((k) => values[k] !== undefined && defaults[key + "." + k] !== values[k]).map((k) => {
        const v = values[k];
        if (typeof v === "number") return [k, numberNode(v, !!profile.intKeySet[key + "." + k])];
        if (typeof v === "boolean") return [k, boolNode(v)];
        return [k, stringNode(String(v))];
    });
    setKey(node, key, { type: "object", entries: entries }, nodeOrder(profile, node));
};
// #endregion

// #region Derived layout fields
/** Trình soạn giữ số gốc chính xác hơn bản ghi ra file → giá trị tính lại có thể lệch 1 đơn vị ở chữ số thứ 4. Lệch cỡ đó thì giữ nguyên bản cũ. */
const SAME_VALUE_TOLERANCE = 0.00016;

let isStrictRecompute = false;

const setStrictRecompute = (isStrict) => { isStrictRecompute = !!isStrict; };

const isSameValue = (existingNode, value) => !isStrictRecompute && existingNode != null && existingNode.type === "number" &&
    Math.abs(existingNode.value - value) <= SAME_VALUE_TOLERANCE;

/** Đặt cặp { X, Y } của PrePosition / PreSize, giữ nguyên thành phần nào không đổi thật */
const setPair = (profile, node, key, x, y) => {
    const current = L.get(node, key);
    const keepX = isSameValue(L.get(current, "X"), x);
    const keepY = isSameValue(L.get(current, "Y"), y);
    if (keepX && keepY) return;
    setObject(profile, node, key, { X: keepX ? L.get(current, "X").value : x, Y: keepY ? L.get(current, "Y").value : y });
    const fresh = L.get(node, key);
    if (keepX) fresh.entries[0][1] = L.get(current, "X");
    if (keepY) fresh.entries[1][1] = L.get(current, "Y");
};

const anchorOf = (node) => (L.get(node, "AnchorPoint") ? { x: num(node, "AnchorPoint", "ScaleX"), y: num(node, "AnchorPoint", "ScaleY") } : { x: 0, y: 0 });

const hasRotation = (node) => num(node, "RotationSkewX") !== 0 || num(node, "RotationSkewY") !== 0;

/**
 * Vùng mà node con được đặt vào. Thường là Size của cha; PageView xếp các trang nối nhau theo chiều ngang;
 * ScrollView dùng vùng cuộn InnerNodeSize; ListView tự sắp con nên không có công thức.
 */
const layoutAreaOf = (parent) => {
    const type = ctypeOf(parent);
    const width = num(parent, "Size", "X");
    const height = num(parent, "Size", "Y");
    if (type === "ListViewObjectData") return null;
    if (type === "PageViewObjectData") return { w: width * Math.max(1, childrenOf(parent).length), h: height };
    if (type === "ScrollViewObjectData" && L.get(parent, "InnerNodeSize")) return { w: num(parent, "InnerNodeSize", "Width"), h: num(parent, "InnerNodeSize", "Height") };
    return { w: width, h: height };
};

const MARGIN_KEYS = ["LeftMargin", "RightMargin", "TopMargin", "BottomMargin"];

/**
 * Giá trị gốc (số thực 32-bit, chưa làm tròn) của một trường trình soạn tự tính: PrePosition / PreSize (part = X | Y)
 * hoặc 4 lề (part bỏ trống). Tính từ Position / Size / AnchorPoint và vùng đặt con của cha.
 * @returns {Number|null} null khi không áp dụng được công thức
 */
const derivedValue = (node, parent, key, part) => {
    if (!parent) return null;
    const area = layoutAreaOf(parent);
    if (!area) return null;
    const F = Math.fround;
    if (key === "PrePosition" || key === "PreSize") {
        const whole = F(part === "X" ? area.w : area.h);
        const own = F(num(node, key === "PrePosition" ? "Position" : "Size", part));
        return whole ? F(own / whole) : 0;
    }
    if (MARGIN_KEYS.indexOf(key) < 0) return null;
    const anchor = anchorOf(node);
    const width = F(num(node, "Size", "X"));
    const height = F(num(node, "Size", "Y"));
    const left = F(F(num(node, "Position", "X")) - F(F(anchor.x) * width));
    const bottom = F(F(num(node, "Position", "Y")) - F(F(anchor.y) * height));
    if (key === "LeftMargin") return left;
    if (key === "BottomMargin") return bottom;
    if (key === "RightMargin") return F(F(F(area.w) - left) - width);
    return F(F(F(area.h) - bottom) - height);
};

/** Giá trị nằm đúng nửa ở chữ số thập phân thứ 5 — chỗ duy nhất hai cách làm tròn cho hai kết quả khác nhau */
const isTie = (value) => formatFloatWith(value, true) !== formatFloatWith(value, false);

/**
 * Cách làm tròn "đúng nửa" của một file UI — đặc tính của cả file, do phiên Cocos Studio đã publish nó quyết định
 * (đo bằng Cocos Studio 3.10 ngày 2026-11-20, khớp với mọi cặp file thật — xem references/csd.md mục Làm tròn):
 *   - file không bị sửa trong phiên: bản publish chép nguyên số của file nguồn → ra xa 0;
 *   - file bị sửa + lưu trong phiên: mọi node được tính lại từ số gốc → về số chẵn.
 * Trên các cặp file thật: 82/82 file có giá trị đúng nửa đều thuần một kiểu, không file nào lẫn cả hai.
 * Chỉ xét PrePosition / PreSize: đầu vào của chúng thường là số nguyên nên giá trị gốc tính lại được chính xác (84/86 ca khớp quy tắc).
 * 4 lề không dùng làm bằng chứng: cả repo chỉ có 2 ca lề đúng nửa và chúng trái nhau (số gốc trong trình soạn lẻ hơn số ghi ra file).
 * @returns {Boolean|null} true = ra xa 0, false = về số chẵn, null = file không có giá trị đúng nửa nào để biết
 */
const detectTieMode = (tree) => {
    let away = 0;
    let even = 0;
    L.walkNodes(tree, (node, parent) => {
        ["PrePosition", "PreSize"].forEach((key) => {
            const object = L.get(node, key);
            if (!object || object.type !== "object") return;
            object.entries.forEach((entry) => {
                if (entry[1].type !== "number") return;
                const value = derivedValue(node, parent, key, entry[0]);
                if (value == null || !isTie(value)) return;
                if (entry[1].raw === formatFloatWith(value, true)) away++;
                else if (entry[1].raw === formatFloatWith(value, false)) even++;
            });
        });
    });
    if (away === even) return null;
    return away > even;
};

/**
 * Tính lại PrePosition, PreSize và 4 lề của node theo Position / Size / AnchorPoint và vùng đặt con của cha.
 * @param {{isParentResized: Boolean, notes: String[]}} [options] cha vừa đổi cỡ → node đặt vị trí theo % được dời theo, như trình soạn
 * @returns {String} "" nếu đã tính; lý do bỏ qua nếu không áp dụng được công thức
 */
const recomputeLayout = (profile, node, parent, options) => {
    if (!parent) return "";
    const area = layoutAreaOf(parent);
    if (!area) return "cha là ListView (tự sắp con)";
    const F = Math.fround;
    const parentW = F(area.w);
    const parentH = F(area.h);
    let x = F(num(node, "Position", "X"));
    let y = F(num(node, "Position", "Y"));
    if (options && options.isParentResized) {
        const isPercentX = !!L.get(node, "PositionPercentXEnabled");
        const isPercentY = !!L.get(node, "PositionPercentYEnabled");
        const movedX = isPercentX ? F(F(num(node, "PrePosition", "X")) * parentW) : x;
        const movedY = isPercentY ? F(F(num(node, "PrePosition", "Y")) * parentH) : y;
        if (formatFloat(movedX) !== formatFloat(x) || formatFloat(movedY) !== formatFloat(y)) {
            if (options.notes) options.notes.push(nameOf(node) + ": vị trí theo % của cha, dời (" + formatFloat(x) + ", " + formatFloat(y) + ") → (" + formatFloat(movedX) + ", " + formatFloat(movedY) + ")");
            setObject(profile, node, "Position", { X: movedX, Y: movedY });
            x = movedX;
            y = movedY;
        }
        if (options.notes && (L.get(node, "PercentWidthEnable") || L.get(node, "PercentHeightEnable") || L.get(node, "HorizontalEdge") || L.get(node, "VerticalEdge"))) {
            options.notes.push(nameOf(node) + ": có ghim mép / cỡ theo % của cha — xem lại vị trí và cỡ");
        }
    }
    const w = F(num(node, "Size", "X"));
    const h = F(num(node, "Size", "Y"));
    const anchor = anchorOf(node);

    if (L.get(node, "PrePosition")) setPair(profile, node, "PrePosition", parentW ? F(x / parentW) : 0, parentH ? F(y / parentH) : 0);
    if (L.get(node, "PreSize")) setPair(profile, node, "PreSize", parentW ? F(w / parentW) : 0, parentH ? F(h / parentH) : 0);

    // 4 lề tính theo khung chưa xoay, chưa scale — đo trên repo: khớp 580/581 node có xoay, 94/94 node xoay + scale
    const left = F(x - F(F(anchor.x) * w));
    const bottom = F(y - F(F(anchor.y) * h));
    const margins = { LeftMargin: left, RightMargin: F(F(parentW - left) - w), TopMargin: F(F(parentH - bottom) - h), BottomMargin: bottom };
    Object.keys(margins).forEach((key) => {
        const existing = L.get(node, key);
        if (isSameValue(existing, margins[key])) return;
        if (existing == null && !isStrictRecompute && Math.abs(margins[key]) <= SAME_VALUE_TOLERANCE) return;
        if (formatFloat(margins[key]) === "0.0") removeKey(node, key);
        else setScalar(profile, node, key, margins[key]);
    });
    return "";
};
// #endregion

// #region Textures
const pngSize = (file) => {
    let fd;
    try {
        fd = fs.openSync(file, "r");
        const buf = Buffer.alloc(24);
        const read = fs.readSync(fd, buf, 0, 24, 0);
        if (read === 24 && buf.readUInt32BE(0) === 0x89504e47) return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
    } catch (e) {
        return null;
    } finally {
        if (fd != null) fs.closeSync(fd);
    }
    return null;
};

const plistIndexCache = {};
const plistTextCache = {};

/** Chỉ mục tên file .plist → đường dẫn, dò dưới thư mục res */
const plistIndex = (resRoot) => {
    const root = path.resolve(resRoot);
    if (plistIndexCache[root]) return plistIndexCache[root];
    const index = {};
    const walk = (dir, depth) => {
        if (depth > MAX_INDEX_DEPTH || !fs.existsSync(dir)) return;
        fs.readdirSync(dir, { withFileTypes: true }).forEach((entry) => {
            const full = path.join(dir, entry.name);
            if (entry.isDirectory()) walk(full, depth + 1);
            else if (/\.plist$/i.test(entry.name) && !index[entry.name]) index[entry.name] = full;
        });
    };
    walk(root, 0);
    plistIndexCache[root] = index;
    return index;
};

/** Cỡ gốc (chưa cắt viền trong suốt) của 1 frame trong plist */
const frameSize = (resRoot, plist, frame) => {
    const file = plistIndex(resRoot)[path.basename(plist)];
    if (!file) return null;
    const text = plistTextCache[file] || (plistTextCache[file] = fs.readFileSync(file, "utf8"));
    const start = text.indexOf("<key>" + frame + "</key>");
    if (start < 0) return null;
    const block = text.slice(start, text.indexOf("</dict>", start));
    const match = /<key>(?:sourceSize|spriteSourceSize)<\/key>\s*<string>\{(\d+),\s*(\d+)\}<\/string>/.exec(block);
    return match ? { w: Number(match[1]), h: Number(match[2]) } : null;
};

/** @param {{type, path, plist}} ref  @returns {{w, h}|null} */
const textureSize = (ref, uiDir, resRoot) => {
    if (ref.type === "Default") return DEFAULT_IMAGE_SIZES[ref.path] || DEFAULT_IMAGE_SIZE;
    if (ref.type === "PlistSubImage" || ref.type === "MarkedSubImage") return frameSize(resRoot, ref.plist, ref.path);
    return pngSize(path.join(uiDir, ref.path)) || pngSize(path.join(resRoot, ref.path));
};

const readRef = (node, key) => {
    const data = L.get(node, key);
    if (!data || data.type !== "object") return null;
    return { type: str(data, "Type"), path: str(data, "Path"), plist: str(data, "Plist") };
};
// #endregion

// #region UsedResources
/** Đường dẫn tài nguyên (tính từ gốc project Cocos Studio) viết lại theo thư mục chứa file nguồn */
const relativeResource = (baseDir, resPath) => {
    if (!baseDir) return resPath;
    const from = baseDir.split("/").filter((segment) => segment !== "");
    const to = resPath.split("/");
    let common = 0;
    while (common < from.length && common < to.length - 1 && from[common] === to[common]) common++;
    return new Array(from.length - common + 1).join("../") + to.slice(common).join("/");
};

/**
 * Thư mục chứa file nguồn .csd trong project Cocos Studio, suy từ UsedResources đang có. Hầu hết file nguồn nằm ngay gốc project ("");
 * 4 file màn hình update nằm ở content/update/ nên UsedResources của chúng có dạng "../../Default/ImageFile.png", "font_default_bold.ttf".
 */
const resourceBaseOf = (tree) => {
    const listNode = usedResourcesNode(tree);
    const current = listNode ? listNode.items.map((item) => item.value) : [];
    if (!current.some((res) => res.indexOf("../") === 0)) return "";
    const paths = collectResources(tree, "");
    let base = "";
    current.filter((res) => res.indexOf("../") !== 0).some((res) => paths.some((full) => {
        if (full === res || full.slice(-res.length - 1) !== "/" + res) return false;
        base = full.slice(0, full.length - res.length);
        return true;
    }));
    return base;
};

/**
 * Tập tài nguyên file UI dùng: ảnh lẻ, plist kèm ảnh atlas, font bitmap kèm ảnh.
 * UsedResources ghi đường dẫn tương đối so với thư mục chứa file nguồn, còn Path của node tính từ gốc project.
 * @param {String} [baseDir] thư mục chứa file nguồn ("" = gốc project); bỏ trống thì suy từ UsedResources đang có
 */
const collectResources = (tree, baseDir) => {
    const base = baseDir == null ? resourceBaseOf(tree) : baseDir;
    const used = {};
    L.walkNodes(tree, (node) => {
        node.entries.forEach((entry) => {
            const value = entry[1];
            if (value.type !== "object" || !L.get(value, "Path") || !L.get(value, "Type")) return;
            const type = str(value, "Type");
            const resPath = str(value, "Path");
            const plist = str(value, "Plist");
            if (type === "PlistSubImage" || type === "MarkedSubImage") {
                if (plist !== "") {
                    used[plist] = true;
                    used[plist.replace(/\.plist$/i, ".png")] = true;
                }
            } else if (resPath !== "") {
                used[resPath] = true;
                if (/\.fnt$/i.test(resPath)) used[resPath.replace(/\.fnt$/i, ".png")] = true;
            }
        });
    });
    return Object.keys(used).map((res) => relativeResource(base, res)).filter((res, index, all) => all.indexOf(res) === index);
};

/** Cocos Studio sắp UsedResources không phân biệt hoa thường */
const compareResource = (a, b) => {
    const x = a.toLowerCase();
    const y = b.toLowerCase();
    return x < y ? -1 : (x > y ? 1 : 0);
};

const usedResourcesNode = (tree) => L.get(L.get(L.get(tree, "Content"), "Content"), "UsedResources");

/**
 * Cập nhật UsedResources theo cây hiện tại. Giữ nguyên thứ tự các mục còn dùng, chèn mục mới vào đúng chỗ.
 * @returns {{added: String[], removed: String[]}}
 */
const refreshUsedResources = (tree) => {
    const listNode = usedResourcesNode(tree);
    if (!listNode) return { added: [], removed: [] };
    const needed = collectResources(tree);
    const current = listNode.items.map((item) => item.value);
    const removed = current.filter((r) => needed.indexOf(r) < 0);
    const added = needed.filter((r) => current.indexOf(r) < 0);
    if (removed.length === 0 && added.length === 0) return { added: [], removed: [] };
    listNode.items = listNode.items.filter((item) => needed.indexOf(item.value) >= 0);
    added.sort(compareResource).forEach((res) => {
        let position = listNode.items.length;
        for (let i = 0; i < listNode.items.length; i++) {
            if (compareResource(res, listNode.items[i].value) < 0) {
                position = i;
                break;
            }
        }
        listNode.items.splice(position, 0, stringNode(res));
    });
    return { added: added, removed: removed };
};
// #endregion

// #region Files
const readUi = (file) => {
    const text = fs.readFileSync(file, "utf8");
    const tree = L.parse(text);
    if (!L.objectData(tree)) throw new Error("Không phải file UI Cocos Studio: " + file);
    return { file: file, text: text, tree: tree, newline: text.indexOf("\r\n") >= 0 ? "\r\n" : "\n" };
};

const serialize = (ui) => L.stringify(ui.tree, ui.newline);

/** Tìm node theo tên (duy nhất trong file) hoặc theo đuôi đường dẫn "cha/con" */
const findNode = (tree, query) => {
    const matches = [];
    const wanted = "/" + query;
    const visit = (node, parent, index, nodePath) => {
        const here = nodePath + "/" + nameOf(node);
        if (here.slice(-wanted.length) === wanted) matches.push({ node: node, parent: parent, index: index, path: here.slice(1) });
        childrenOf(node).forEach((child, i) => visit(child, node, i, here));
    };
    visit(L.objectData(tree), null, 0, "");
    if (matches.length === 0) throw new Error("Không thấy node \"" + query + "\"");
    if (matches.length > 1) throw new Error("Có " + matches.length + " node khớp \"" + query + "\": " + matches.map((m) => m.path).join(", ") + " — ghi đường dẫn dài hơn");
    return matches[0];
};
// #endregion

module.exports = {
    OMIT_WHEN: OMIT_WHEN, SELF_LAYOUT_PARENTS: SELF_LAYOUT_PARENTS, IMAGE_KEY: IMAGE_KEY, DEFAULT_IMAGE_PATH: DEFAULT_IMAGE_PATH,
    loadProfile: loadProfile, setTieMode: setTieMode, getTieMode: getTieMode, setUnknownTieMode: setUnknownTieMode, getUnknownTieMode: getUnknownTieMode, detectTieMode: detectTieMode, derivedValue: derivedValue, isTie: isTie, MARGIN_KEYS: MARGIN_KEYS,
    setStrictRecompute: setStrictRecompute, formatFloat: formatFloat, formatFloatWith: formatFloatWith, numberNode: numberNode, stringNode: stringNode, boolNode: boolNode,
    num: num, str: str, ctypeOf: ctypeOf, nameOf: nameOf, childrenOf: childrenOf, removeKey: removeKey, setKey: setKey,
    nodeOrder: nodeOrder, setScalar: setScalar, setObject: setObject, anchorOf: anchorOf, hasRotation: hasRotation,
    recomputeLayout: recomputeLayout, layoutAreaOf: layoutAreaOf, pngSize: pngSize, frameSize: frameSize, textureSize: textureSize, readRef: readRef,
    collectResources: collectResources, compareResource: compareResource, usedResourcesNode: usedResourcesNode,
    refreshUsedResources: refreshUsedResources, readUi: readUi, serialize: serialize, findNode: findNode,
};
