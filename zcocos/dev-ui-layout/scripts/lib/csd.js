"use strict";
/**
 * Chuyển giữa file nguồn Cocos Studio (.csd, XML) và bản publish (.json):
 *   csdToJson — mô phỏng lệnh Publish của Cocos Studio;
 *   jsonToCsd — dựng lại file nguồn để mở được bằng Cocos Studio.
 * Quy tắc rút từ 811 cặp .csd / .json thật của repo (xem references/csd.md). Thứ tự thuộc tính, thứ tự thẻ con
 * và kiểu số của .csd nằm trong hồ sơ format (profile.csd), học bằng lệnh `profile --studio`.
 */

const L = require("./lossless.js");
const X = require("./xml.js");
const core = require("./core.js");

// #region Constants
const CSD_VERSION = "3.10.0.0";
/** Chỉ node gốc đổi tên loại giữa hai định dạng */
const ROOT_CTYPE = {
    Scene: { csd: "GameNodeObjectData", json: "SingleNodeObjectData" },
    Node: { csd: "GameNodeObjectData", json: "SingleNodeObjectData" },
    Layer: { csd: "GameLayerObjectData", json: "LayerObjectData" },
};
/** Thuộc tính chỉ file nguồn có: trạng thái của trình soạn hoặc giá trị suy ra được */
const CSD_ONLY_ATTRS = ["LeftEage", "RightEage", "TopEage", "BottomEage", "Visible", "CanEdit", "ColorAngle", "CustomSizeEnabled"];
const EAGE_ATTRS = ["LeftEage", "RightEage", "TopEage", "BottomEage"];
const COLOR_PARTS = ["A", "R", "G", "B"];
/** Thẻ con mà .csd lược thành phần bằng 0 còn .json luôn ghi đủ — dùng khi hồ sơ chưa học được (profile.csd.zeroTrimmed) */
const ZERO_TRIMMED = { Position: ["X", "Y"], PrePosition: ["X", "Y"] };
const isColorTag = (tag) => /Color$/.test(tag);
// #endregion

// #region Formatting
/**
 * .csd ghi số thực cố định 4 chữ số thập phân, đúng nửa thì làm tròn ra xa 0.
 * Bản publish .json lại làm tròn về số chẵn — cùng giá trị 0.15625, .csd ghi 0.1563 còn .json ghi 0.1562.
 */
const csdFloat = (value) => {
    const text = core.formatFloatWith(value, true);
    const parts = text.split(".");
    return parts[0] + "." + (parts[1] + "0000").slice(0, 4);
};

const csdScalar = (profile, name, valueNode) => {
    if (valueNode.type === "bool") return valueNode.value ? "True" : "False";
    if (valueNode.type === "number") return profile.intKeySet[name] ? String(Math.round(valueNode.value)) : csdFloat(valueNode.value);
    return X.encode(valueNode.value);
};

/**
 * Giá trị thuộc tính của file nguồn → giá trị trong bản publish, theo kiểu mà bản publish dùng cho key đó.
 * @param {String} kindName "@Key" hoặc "<Thẻ>.thành phần" (tra kiểu)  @param {String} intName "Key" hoặc "Thẻ.thành phần" (tra số nguyên)
 */
const jsonScalar = (profile, kindName, intName, raw) => {
    const text = X.decode(raw);
    const kind = (profile.csd && profile.csd.jsonKinds && profile.csd.jsonKinds[kindName]) || "";
    const isBool = text === "True" || text === "False";
    const isNumeric = /^-?\d+(\.\d+)?([eE][-+]?\d+)?$/.test(text);
    if (kind === "string") return core.stringNode(text);
    if (kind === "bool" || (kind !== "number" && isBool)) return core.boolNode(text === "True");
    if (kind === "number" || isNumeric) return core.numberNode(Number(text), !!profile.intKeySet[intName]);
    return core.stringNode(text);
};

/**
 * Chuỗi của file nguồn cho một trường tự tính, khi biết giá trị đang ghi trong bản publish.
 * File nguồn luôn làm tròn ra xa 0. Bản publish hoặc chép đúng số đó (file không bị sửa trong phiên publish), hoặc về số chẵn
 * (file bị sửa + lưu trong phiên) — hai bên chỉ khác nhau ở giá trị "đúng nửa".
 * Chỉ áp cho PrePosition / PreSize; 4 lề chép nguyên số giữa hai định dạng (xem core.detectTieMode).
 */
const derivedToCsd = (node, parent, key, part, publishedValue) => {
    const value = core.derivedValue(node, parent, key, part);
    if (value != null && core.isTie(value) && core.formatFloatWith(value, false) === core.formatFloatWith(publishedValue, false)) return csdFloat(value);
    return csdFloat(publishedValue);
};

/**
 * Chiều ngược lại, cho file bị sửa + lưu trong phiên publish: Cocos Studio tính lại mọi node từ số gốc rồi làm tròn về số chẵn,
 * nên giá trị đúng nửa ra khác số file nguồn ghi. Các giá trị khác giữ nguyên số của file nguồn.
 */
const derivedToJson = (node, parent, key, part, sourceValue) => {
    const value = core.derivedValue(node, parent, key, part);
    if (value != null && core.isTie(value) && csdFloat(value) === csdFloat(sourceValue)) return core.numberNode(value, false);
    return core.numberNode(sourceValue, false);
};

/**
 * File nguồn lược thành phần của PrePosition khi giá trị trong bộ nhớ đúng bằng 0. Bản publish ghi 0.0 cho cả hai trường hợp:
 * bằng 0 thật (file nguồn lược) và rất nhỏ nhưng khác 0, vd vị trí 0.0001 trên cha cao 640 (file nguồn ghi "0.0000").
 */
const isTinyNotZero = (node, parent, key, part) => {
    const value = core.derivedValue(node, parent, key, part);
    return value != null && value !== 0 && core.formatFloatWith(value, false) === "0.0";
};

const sortBy = (list, order, keyOf) => {
    const rank = (item) => {
        const index = order ? order.indexOf(keyOf(item)) : -1;
        return index < 0 ? 1e6 : index;
    };
    return list.map((item, index) => ({ item: item, index: index })).sort((a, b) => (rank(a.item) - rank(b.item)) || (a.index - b.index)).map((entry) => entry.item);
};
// #endregion

/** Xếp thuộc tính của một node file nguồn theo thứ tự Cocos Studio ghi; ctype luôn đứng cuối */
const orderAttrs = (profile, ctype, attrs) => {
    const order = ((profile.csd || {}).attrOrder || {})[ctype];
    const body = sortBy(attrs.filter((pair) => pair[0] !== "ctype"), order, (pair) => pair[0]);
    body.push(["ctype", ctype]);
    return body;
};

/** Timeline animation chưa chuyển được — dừng hẳn thay vì lặng lẽ làm mất animation */
const TIMELINE_ERROR = "file có animation timeline — bộ chuyển chưa hỗ trợ, sửa file này bằng Cocos Studio";

// #region csd → json (Publish)
const csdNodeToJson = (ctx, element, isRoot, fileType) => {
    const profile = ctx.profile;
    const csdType = X.attr(element, "ctype");
    const ctype = isRoot && ROOT_CTYPE[fileType] && ROOT_CTYPE[fileType].csd === csdType ? ROOT_CTYPE[fileType].json : csdType;
    const entries = [];
    element.attrs.forEach((pair) => {
        const name = pair[0];
        if (name === "ctype" || CSD_ONLY_ATTRS.indexOf(name) >= 0) return;
        entries.push([name, jsonScalar(profile, "@" + name, name, pair[1])]);
    });
    element.children.forEach((childElement) => {
        const tag = childElement.tag;
        if (tag === "Children") {
            entries.push(["Children", { type: "array", items: childElement.children.map((kid) => csdNodeToJson(ctx, kid, false, fileType)) }]);
            return;
        }
        const subDefaults = profile.subDefaults || {};
        let subEntries = childElement.attrs.filter((pair) => !(isColorTag(tag) && pair[0] === "A"))
            .map((pair) => [pair[0], jsonScalar(profile, "<" + tag + ">." + pair[0], tag + "." + pair[0], pair[1])]);
        // Thành phần mang giá trị mặc định (màu 255, neo 0) không được publish
        subEntries = subEntries.filter((entry) => !(entry[1].type === "number" && subDefaults[tag + "." + entry[0]] === entry[1].value));
        const trimmed = ((profile.csd && profile.csd.zeroTrimmed) || ZERO_TRIMMED)[tag];
        if (trimmed) {
            trimmed.forEach((part) => {
                if (!subEntries.some((entry) => entry[0] === part)) subEntries.push([part, core.numberNode(0, false)]);
            });
        }
        subEntries = sortBy(subEntries, profile.subKeyOrder[tag], (entry) => entry[0]);
        entries.push([tag, { type: "object", entries: subEntries }]);
    });
    entries.push(["ctype", core.stringNode(ctype)]);

    // Các key bản publish luôn có dù file nguồn lược đi
    const has = (key) => entries.some((entry) => entry[0] === key);
    const always = (profile.csd && profile.csd.jsonAlways && profile.csd.jsonAlways[ctype]) || {};
    Object.keys(always).forEach((key) => {
        if (has(key)) return;
        const spec = always[key];
        if (spec.type === "string") entries.push([key, core.stringNode(spec.value)]);
        else if (spec.type === "object") entries.push([key, { type: "object", entries: spec.parts.map((part) => [part, core.numberNode(0, false)]) }]);
    });
    const order = profile.keyOrder[ctype];
    return { type: "object", entries: sortBy(entries, order, (entry) => entry[0]) };
};

/**
 * @param {{profile: Object, isEditedInSession: Boolean, sourceDir: String}} ctx isEditedInSession: file đã bị sửa + lưu trong phiên Cocos Studio
 *        đang publish → cả file được tính lại, giá trị đúng nửa về số chẵn. Mặc định false: file không bị sửa → chép nguyên số của file nguồn;
 *        sourceDir: thư mục chứa file nguồn tính từ gốc project, vd "content/update/" (mặc định "" = gốc) — xem sourceDirOf;
 *        fileName: tên file nguồn không đuôi — bản publish lấy Name theo tên file
 * @param {Object} xmlRoot cây XML của file .csd
 * @returns {Object} cây lossless của file .json publish
 */
const csdToJson = (ctx, xmlRoot) => {
    const profile = ctx.profile;
    const group = X.child(xmlRoot, "PropertyGroup");
    const content = X.child(X.child(xmlRoot, "Content"), "Content");
    const animation = X.child(content, "Animation");
    if (animation.children.length > 0 || X.child(content, "AnimationList")) throw new Error(X.decode(X.attr(group, "Name")) + ": " + TIMELINE_ERROR);
    const fileType = X.attr(group, "Type");
    const animationEntries = [
        ["Duration", core.numberNode(Number(X.attr(animation, "Duration") || 0), true)],
        ["Speed", core.numberNode(Number(X.attr(animation, "Speed") || 1), false)],
        ["Timelines", { type: "array", items: [] }],
        ["ctype", core.stringNode("TimelineActionData")],
    ];
    const tree = { type: "object", entries: [
        ["ID", core.stringNode(X.decode(X.attr(group, "ID")))],
        ["Version", core.stringNode(profile.version)],
        // Bản publish lấy tên theo tên file; tên ghi trong file nguồn có thể là tên cũ của file được chép ra
        ["Name", core.stringNode(ctx.fileName || X.decode(X.attr(group, "Name")))],
        ["Content", { type: "object", entries: [["Content", { type: "object", entries: [
            ["Animation", { type: "object", entries: animationEntries }],
            ["AnimationList", { type: "array", items: [] }],
            ["ObjectData", csdNodeToJson(ctx, X.child(content, "ObjectData"), true, fileType)],
            ["UsedResources", { type: "array", items: [] }],
            ["ctype", core.stringNode("GameFileData")],
        ] }]] }],
        ["Type", core.stringNode(fileType)],
    ] };
    // File không bị sửa trong phiên: trường tự tính giữ nguyên số của file nguồn (đã đọc ở trên).
    // File bị sửa + lưu trong phiên: tính lại từ số gốc, giá trị đúng nửa về số chẵn.
    const previousTieMode = core.getTieMode();
    core.setTieMode(false);
    if (ctx.isEditedInSession) L.walkNodes(tree, (node, parent) => {
        ["PrePosition", "PreSize"].forEach((tag) => {
            const object = L.get(node, tag);
            if (object) object.entries.forEach((entry) => { entry[1] = derivedToJson(node, parent, tag, entry[0], entry[1].value); });
        });
    });
    core.setTieMode(previousTieMode);
    const used = core.usedResourcesNode(tree);
    used.items = core.collectResources(tree, ctx.sourceDir || "").sort(core.compareResource).map((res) => core.stringNode(res));
    return tree;
};
// #endregion

// #region json → csd
/** Thư mục chứa file nguồn tính từ gốc project Cocos Studio (thư mục "cocosstudio"): "" hoặc dạng "content/update/" */
const sourceDirOf = (csdFile) => {
    const parts = require("path").dirname(require("path").resolve(csdFile)).split(require("path").sep);
    const at = parts.lastIndexOf("cocosstudio");
    return at < 0 || at === parts.length - 1 ? "" : parts.slice(at + 1).join("/") + "/";
};

/** 4 mép 9-slice của file nguồn, tính từ vùng giữa (Scale9Origin / Width / Height) và cỡ ảnh */
const eageAttrs = (ctx, node) => {
    if (L.get(node, "Scale9Width") == null) return [];
    const ctype = core.ctypeOf(node);
    const ref = core.readRef(node, core.IMAGE_KEY[ctype] || "FileData");
    const tex = ref ? core.textureSize(ref, ctx.assetDir, ctx.resRoot) : null;
    // Một trục: mép đầu = origin, mép cuối = cỡ ảnh − origin − vùng giữa. Ngoại lệ:
    //  - origin âm: mép cũ lớn hơn cả ảnh hiện tại (ảnh đã bị thay bằng ảnh nhỏ hơn), trình soạn ghi origin = cỡ ảnh − mép;
    //  - vùng giữa = 1 và ảnh = 2 × origin: hai mép ăn hết ảnh, vùng giữa bị kẹp lên 1 → hai mép vẫn bằng nhau;
    //  - không đọc được cỡ ảnh, hoặc ra mép âm (vùng giữa là trạng thái cũ không còn khớp ảnh): coi hai mép đối xứng.
    const caps = (origin, middle, size) => {
        if (size == null) return [origin, origin];
        if (origin < 0) return [size - origin, size - origin];
        if (middle === 1 && size === origin * 2) return [origin, origin];
        const tail = size - origin - middle;
        return [origin, tail < 0 ? origin : tail];
    };
    const horizontal = caps(core.num(node, "Scale9OriginX"), core.num(node, "Scale9Width"), tex ? tex.w : null);
    const vertical = caps(core.num(node, "Scale9OriginY"), core.num(node, "Scale9Height"), tex ? tex.h : null);
    return [["LeftEage", horizontal[0]], ["RightEage", horizontal[1]], ["TopEage", vertical[0]], ["BottomEage", vertical[1]]]
        .filter((pair) => pair[1] !== 0).map((pair) => [pair[0], String(pair[1])]);
};

/**
 * Góc đổ màu của panel. Bản publish chỉ giữ vector (cos, sin) đã làm tròn 4 chữ số → lấy góc gọn nhất cho ra đúng vector đó
 * (người dựng gõ góc chẵn: 0, 90, 122, 270…).
 */
const colorAngleOf = (node) => {
    const x = core.num(node, "ColorVector", "ScaleX");
    const y = core.num(node, "ColorVector", "ScaleY");
    let angle = Math.atan2(y, x) * 180 / Math.PI;
    if (angle < 0) angle += 360;
    for (let digits = 0; digits <= 3; digits++) {
        const scale = Math.pow(10, digits);
        const candidate = Math.round(angle * scale) / scale;
        const radians = candidate * Math.PI / 180;
        const isSameVector = core.formatFloatWith(Math.cos(radians), false) === core.formatFloatWith(x, false) && core.formatFloatWith(Math.sin(radians), false) === core.formatFloatWith(y, false);
        if (isSameVector) return candidate % 360;
    }
    return angle;
};

const jsonNodeToCsd = (ctx, node, isRoot, fileType, parent) => {
    const profile = ctx.profile;
    const jsonType = core.ctypeOf(node);
    const ctype = isRoot && ROOT_CTYPE[fileType] && ROOT_CTYPE[fileType].json === jsonType ? ROOT_CTYPE[fileType].csd : jsonType;
    const csdProfile = profile.csd || { attrOrder: {}, elementOrder: {}, subAttrOrder: {} };
    let attrs = [];
    let elements = [];
    const always = (csdProfile.jsonAlways && csdProfile.jsonAlways[jsonType]) || {};
    node.entries.forEach((entry) => {
        const key = entry[0];
        const value = entry[1];
        if (key === "ctype") return;
        if (key === "Children") {
            elements.push({ tag: "Children", attrs: [], children: value.items.map((kid) => jsonNodeToCsd(ctx, kid, false, fileType, node)) });
            return;
        }
        if (value.type === "object") {
            let subAttrs = value.entries.map((sub) => {
                if ((key === "PrePosition" || key === "PreSize") && sub[1].type === "number") return [sub[0], derivedToCsd(node, parent, key, sub[0], sub[1].value)];
                return [sub[0], csdScalar(profile, key + "." + sub[0], sub[1])];
            });
            if (isColorTag(key)) {
                COLOR_PARTS.forEach((part) => { if (!subAttrs.some((a) => a[0] === part)) subAttrs.push([part, "255"]); });
            }
            // Thành phần bản publish lược vì mang giá trị mặc định nhưng file nguồn luôn ghi (vd ColorVector.ScaleY = 0)
            Object.keys(csdProfile.subDefaults || {}).forEach((name) => {
                const parts = name.split(".");
                if (parts[0] !== key || subAttrs.some((a) => a[0] === parts[1])) return;
                const isInt = (csdProfile.kinds || {})["<" + key + ">." + parts[1]] === "int";
                subAttrs.push([parts[1], isInt ? String(csdProfile.subDefaults[name]) : csdFloat(csdProfile.subDefaults[name])]);
            });
            const trimmed = (csdProfile.zeroTrimmed || ZERO_TRIMMED)[key];
            if (trimmed) subAttrs = subAttrs.filter((a) => !(trimmed.indexOf(a[0]) >= 0 && Number(a[1]) === 0 && !(key === "PrePosition" && isTinyNotZero(node, parent, key, a[0]))));
            subAttrs = sortBy(subAttrs, csdProfile.subAttrOrder[key], (a) => a[0]);
            elements.push({ tag: key, attrs: subAttrs, children: [] });
            return;
        }
        if (value.type === "array") return;
        // Key bản publish luôn ghi nhưng file nguồn lược khi mang giá trị mặc định (vd ButtonText rỗng)
        if (always[key] && always[key].type === "string" && value.type === "string" && value.value === always[key].value) return;
        attrs.push([key, csdScalar(profile, key, value)]);
    });
    eageAttrs(ctx, node).forEach((pair) => attrs.push(pair));
    // Node nhúng file UI khác: file nguồn luôn ghi CustomSizeEnabled="False" (5/5 node trong repo)
    if (ctype === "ProjectNodeObjectData") attrs.push(["CustomSizeEnabled", "False"]);
    const vector = L.get(node, "ColorVector");
    if (vector) {
        attrs.push(["ColorAngle", csdFloat(colorAngleOf(node))]);
    }
    attrs = sortBy(attrs, csdProfile.attrOrder[ctype], (a) => a[0]);
    attrs.push(["ctype", ctype]);
    elements = sortBy(elements, csdProfile.elementOrder[ctype], (e) => e.tag);
    return { tag: isRoot ? "ObjectData" : "AbstractNodeData", attrs: attrs, children: elements };
};

/** @param {Object} tree cây lossless của file .json  @returns {Object} cây XML của file .csd */
const jsonToCsd = (ctx, tree) => {
    const fileType = core.str(tree, "Type");
    const content = L.get(L.get(tree, "Content"), "Content");
    const animation = L.get(content, "Animation");
    const timelines = L.get(animation, "Timelines");
    const animationList = L.get(content, "AnimationList");
    if ((timelines && timelines.items.length > 0) || (animationList && animationList.items.length > 0)) throw new Error(core.str(tree, "Name") + ": " + TIMELINE_ERROR);
    return { tag: "GameFile", attrs: [], children: [
        { tag: "PropertyGroup", attrs: [["Name", X.encode(core.str(tree, "Name"))], ["Type", fileType], ["ID", core.str(tree, "ID")], ["Version", CSD_VERSION]], children: [] },
        { tag: "Content", attrs: [["ctype", "GameProjectContent"]], children: [
            { tag: "Content", attrs: [], children: [
                { tag: "Animation", attrs: [["Duration", String(core.num(animation, "Duration"))], ["Speed", csdFloat(core.num(animation, "Speed"))]], children: [] },
                jsonNodeToCsd(ctx, L.objectData(tree), true, fileType),
            ] },
        ] },
    ] };
};
// #endregion

module.exports = {
    CSD_VERSION: CSD_VERSION, CSD_ONLY_ATTRS: CSD_ONLY_ATTRS, EAGE_ATTRS: EAGE_ATTRS, ROOT_CTYPE: ROOT_CTYPE, ZERO_TRIMMED: ZERO_TRIMMED,
    csdToJson: csdToJson, jsonToCsd: jsonToCsd, csdFloat: csdFloat, isColorTag: isColorTag, sourceDirOf: sourceDirOf, orderAttrs: orderAttrs,
};
