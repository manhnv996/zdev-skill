"use strict";
/**
 * Đọc / ghi file .csd của Cocos Studio (XML) không làm mất định dạng: giữ thứ tự thuộc tính và nguyên văn giá trị.
 * parse(text) → { tag, attrs: [[tên, giá trị thô]], children: [] }; stringify(root) → text giống hệt nếu không sửa gì.
 * File .csd không có phần tử chữ, không có khai báo <?xml?>.
 */

// #region Parse
const TAG = /<(\/?)([A-Za-z_][\w.:-]*)((?:\s+[\w.:-]+="[^"]*")*)\s*(\/?)>/g;
const ATTR = /([\w.:-]+)="([^"]*)"/g;

const parse = (text) => {
    const stack = [];
    let root = null;
    let match;
    TAG.lastIndex = 0;
    let last = 0;
    while ((match = TAG.exec(text)) !== null) {
        if (text.slice(last, match.index).trim() !== "") throw new Error("XML có nội dung ngoài thẻ tại vị trí " + last);
        last = TAG.lastIndex;
        const isClose = match[1] === "/";
        const tag = match[2];
        if (isClose) {
            const open = stack.pop();
            if (!open || open.tag !== tag) throw new Error("Thẻ đóng </" + tag + "> không khớp");
            continue;
        }
        const node = { tag: tag, attrs: [], children: [] };
        let attr;
        ATTR.lastIndex = 0;
        while ((attr = ATTR.exec(match[3])) !== null) node.attrs.push([attr[1], attr[2]]);
        if (stack.length > 0) stack[stack.length - 1].children.push(node);
        else if (root) throw new Error("XML có hơn một thẻ gốc");
        else root = node;
        if (match[4] !== "/") stack.push(node);
    }
    if (text.slice(last).trim() !== "") throw new Error("XML còn dư nội dung ở cuối");
    if (stack.length > 0) throw new Error("Thẻ <" + stack[stack.length - 1].tag + "> chưa đóng");
    if (!root) throw new Error("XML rỗng");
    return root;
};
// #endregion

// #region Stringify
/** Kiểu Cocos Studio ghi: thụt 2 dấu cách, thẻ không con viết `<X a="1" />`, xuống dòng CRLF, không dòng trống cuối */
const stringify = (root, newline) => {
    const NL = newline == null ? "\r\n" : newline;
    const lines = [];
    const write = (node, depth) => {
        const pad = new Array(depth + 1).join("  ");
        const attrs = node.attrs.map((a) => " " + a[0] + "=\"" + a[1] + "\"").join("");
        if (node.children.length === 0) {
            lines.push(pad + "<" + node.tag + attrs + " />");
            return;
        }
        lines.push(pad + "<" + node.tag + attrs + ">");
        node.children.forEach((child) => write(child, depth + 1));
        lines.push(pad + "</" + node.tag + ">");
    };
    write(root, 0);
    return lines.join(NL);
};
// #endregion

// #region Helpers
const ENTITIES = [["&amp;", "&"], ["&lt;", "<"], ["&gt;", ">"], ["&quot;", "\""], ["&apos;", "'"]];

/** Giá trị thô trong XML → chuỗi thật */
const decode = (raw) => {
    let out = raw.replace(/&#x([0-9a-fA-F]+);/g, (m, hex) => String.fromCharCode(parseInt(hex, 16))).replace(/&#(\d+);/g, (m, dec) => String.fromCharCode(Number(dec)));
    ENTITIES.slice(1).forEach((pair) => { out = out.split(pair[0]).join(pair[1]); });
    return out.split("&amp;").join("&");
};

/** Chuỗi thật → giá trị thô trong XML, theo cách Cocos Studio (.NET XmlWriter) ghi thuộc tính */
const encode = (value) => String(value).split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;").split("\"").join("&quot;")
    .split("\r").join("&#xD;").split("\n").join("&#xA;").split("\t").join("&#x9;");

const attr = (node, name) => {
    for (let i = 0; i < node.attrs.length; i++) if (node.attrs[i][0] === name) return node.attrs[i][1];
    return undefined;
};

const child = (node, tag) => {
    for (let i = 0; i < node.children.length; i++) if (node.children[i].tag === tag) return node.children[i];
    return undefined;
};
// #endregion

module.exports = { parse: parse, stringify: stringify, decode: decode, encode: encode, attr: attr, child: child };
