"use strict";
/**
 * Đọc / ghi file UI .json của Cocos Studio KHÔNG làm mất định dạng:
 * giữ thứ tự key, giữ nguyên cách viết số (1 vs 1.0 vs 0.5000), giữ escape của chuỗi.
 * parse(text) → cây node; stringify(tree) → text giống hệt bản gốc nếu không sửa gì.
 */

// #region Parse
const parse = (text) => {
    let pos = 0;
    const fail = (msg) => { throw new Error(msg + " tại vị trí " + pos); };
    const skip = () => { while (pos < text.length && " \t\r\n".indexOf(text[pos]) >= 0) pos++; };

    const parseString = () => {
        const start = pos;
        pos++;                                  // dấu " mở
        while (pos < text.length && text[pos] !== "\"") pos += text[pos] === "\\" ? 2 : 1;
        if (pos >= text.length) fail("chuỗi không đóng");
        pos++;
        const raw = text.slice(start, pos);
        return { type: "string", raw: raw, value: JSON.parse(raw) };
    };

    const parseValue = () => {
        skip();
        const ch = text[pos];
        if (ch === "{") {
            pos++;
            const entries = [];
            skip();
            if (text[pos] === "}") { pos++; return { type: "object", entries: entries }; }
            for (;;) {
                skip();
                if (text[pos] !== "\"") fail("thiếu key");
                const key = parseString().value;
                skip();
                if (text[pos] !== ":") fail("thiếu dấu :");
                pos++;
                entries.push([key, parseValue()]);
                skip();
                if (text[pos] === ",") { pos++; continue; }
                if (text[pos] === "}") { pos++; break; }
                fail("object lỗi");
            }
            return { type: "object", entries: entries };
        }
        if (ch === "[") {
            pos++;
            const items = [];
            skip();
            if (text[pos] === "]") { pos++; return { type: "array", items: items }; }
            for (;;) {
                items.push(parseValue());
                skip();
                if (text[pos] === ",") { pos++; continue; }
                if (text[pos] === "]") { pos++; break; }
                fail("array lỗi");
            }
            return { type: "array", items: items };
        }
        if (ch === "\"") return parseString();
        const match = /^(-?\d+(\.\d+)?([eE][-+]?\d+)?|true|false|null)/.exec(text.slice(pos, pos + 40));
        if (!match) fail("giá trị lạ");
        pos += match[0].length;
        if (match[0] === "true" || match[0] === "false") return { type: "bool", value: match[0] === "true" };
        if (match[0] === "null") return { type: "null" };
        return { type: "number", raw: match[0], value: Number(match[0]) };
    };

    const root = parseValue();
    skip();
    if (pos !== text.length) fail("còn dư nội dung");
    return root;
};
// #endregion

// #region Stringify
/** Kiểu Json.NET Formatting.Indented: thụt 2 dấu cách, {} và [] rỗng viết liền, xuống dòng CRLF, không có dòng trống cuối */
const stringify = (node, newline) => {
    const NL = newline == null ? "\r\n" : newline;
    const write = (n, depth) => {
        const pad = new Array(depth + 2).join("  ");
        const padEnd = new Array(depth + 1).join("  ");
        switch (n.type) {
            case "object":
                if (n.entries.length === 0) return "{}";
                return "{" + NL + n.entries.map((e) => pad + JSON.stringify(e[0]) + ": " + write(e[1], depth + 1)).join("," + NL) + NL + padEnd + "}";
            case "array":
                if (n.items.length === 0) return "[]";
                return "[" + NL + n.items.map((item) => pad + write(item, depth + 1)).join("," + NL) + NL + padEnd + "]";
            case "string": return n.raw != null ? n.raw : JSON.stringify(n.value);
            case "number": return n.raw;
            case "bool": return n.value ? "true" : "false";
            default: return "null";
        }
    };
    return write(node, 0);
};
// #endregion

// #region Tree helpers
const get = (obj, key) => {
    if (!obj || obj.type !== "object") return undefined;
    for (let i = 0; i < obj.entries.length; i++) if (obj.entries[i][0] === key) return obj.entries[i][1];
    return undefined;
};

const keys = (obj) => obj.entries.map((e) => e[0]);

/** Cây lossless → giá trị JS thường (mất định dạng số) */
const toPlain = (n) => {
    switch (n.type) {
        case "object": { const o = {}; n.entries.forEach((e) => { o[e[0]] = toPlain(e[1]); }); return o; }
        case "array": return n.items.map(toPlain);
        case "string": case "number": case "bool": return n.value;
        default: return null;
    }
};

const objectData = (root) => get(get(get(root, "Content"), "Content"), "ObjectData");

/** Duyệt mọi node UI: callback(node, parent, depth, path) */
const walkNodes = (root, callback) => {
    const visit = (node, parent, depth, path) => {
        const nameNode = get(node, "Name");
        const name = nameNode ? nameNode.value : "?";
        const here = path === "" ? name : path + "/" + name;
        callback(node, parent, depth, here);
        const children = get(node, "Children");
        if (children && children.type === "array") children.items.forEach((child) => visit(child, node, depth + 1, here));
    };
    const od = objectData(root);
    if (od) visit(od, null, 0, "");
};
// #endregion

module.exports = { parse: parse, stringify: stringify, get: get, keys: keys, toPlain: toPlain, objectData: objectData, walkNodes: walkNodes };
