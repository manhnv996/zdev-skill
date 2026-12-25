"use strict";
/**
 * Dựng sẵn một ảnh dài từ mẩu 9-slice của art: giữ nguyên các mép, lặp vùng giữa cho đủ cỡ.
 * Dùng cho node không kéo giãn 9-slice được — LoadingBar: cả Cocos Studio lẫn bộ đọc file UI của game
 * (parser.initLoadingBar) đều không đọc 9-slice, nên gắn thẳng mẩu ngắn vào là ảnh bị kéo méo.
 * Ảnh ra là ảnh dẫn xuất của client, không phải ảnh art giao: art đổi mẩu gốc hoặc node đổi cỡ thì dựng lại.
 */

const fs = require("fs");
const path = require("path");
const zlib = require("zlib");

// #region PNG
/** Bộ đọc PNG dùng chung với skill dev-art-intake (cùng repo) */
const loadDecoder = () => {
    const file = path.join(__dirname, "..", "..", "..", "dev-art-intake", "scripts", "art_intake.js");
    if (!fs.existsSync(file)) throw new Error("stretch-image cần bộ đọc PNG của skill dev-art-intake (" + file + ")");
    return require(file).decodePng;
};

const CRC_TABLE = (() => {
    const table = [];
    for (let n = 0; n < 256; n++) {
        let c = n;
        for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
        table.push(c >>> 0);
    }
    return table;
})();

const crc32 = (buffer) => {
    let c = 0xFFFFFFFF;
    for (let i = 0; i < buffer.length; i++) c = CRC_TABLE[(c ^ buffer[i]) & 0xFF] ^ (c >>> 8);
    return (c ^ 0xFFFFFFFF) >>> 0;
};

const chunk = (type, data) => {
    const head = Buffer.alloc(8);
    head.writeUInt32BE(data.length, 0);
    head.write(type, 4, "ascii");
    const tail = Buffer.alloc(4);
    tail.writeUInt32BE(crc32(Buffer.concat([head.slice(4), data])), 0);
    return Buffer.concat([head, data, tail]);
};

/** @param {Buffer} rgba điểm ảnh RGBA 8-bit, từ trái sang phải, trên xuống dưới */
const encodePng = (width, height, rgba) => {
    const header = Buffer.alloc(13);
    header.writeUInt32BE(width, 0);
    header.writeUInt32BE(height, 4);
    header[8] = 8;      // 8 bit mỗi kênh
    header[9] = 6;      // RGBA
    const raw = Buffer.alloc((width * 4 + 1) * height);
    for (let y = 0; y < height; y++) rgba.copy(raw, y * (width * 4 + 1) + 1, y * width * 4, (y + 1) * width * 4);
    return Buffer.concat([Buffer.from([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]), chunk("IHDR", header), chunk("IDAT", zlib.deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]);
};
// #endregion

// #region Stretch
/**
 * @param {String} sourceFile mẩu 9-slice của art
 * @param {{l, r, t, b}} caps 4 mép giữ nguyên
 * @param {Number} width  @param {Number} height cỡ ảnh cần dựng
 * @returns {{buffer: Buffer, notes: String[], sourceSize: {w, h}}}
 */
const stretchImage = (sourceFile, caps, width, height) => {
    const source = loadDecoder()(sourceFile);
    const notes = [];
    const pixel = (x, y) => {
        const color = source.rgbAt(x, y);
        const rgb = Array.isArray(color) ? color : [color.r, color.g, color.b];
        return [rgb[0], rgb[1], rgb[2], source.alphaAt(x, y)];
    };
    const axis = (sourceLength, targetLength, head, tail, name) => {
        const middle = sourceLength - head - tail;
        if (middle <= 0) throw new Error("mép " + name + " (" + head + " + " + tail + ") lớn hơn hoặc bằng cỡ ảnh gốc " + sourceLength);
        if (targetLength < head + tail) throw new Error("cỡ cần dựng " + targetLength + " nhỏ hơn tổng hai mép " + name + " (" + (head + tail) + ")");
        const map = [];
        for (let i = 0; i < targetLength; i++) {
            if (i < head) map.push(i);
            else if (i >= targetLength - tail) map.push(sourceLength - (targetLength - i));
            else map.push(head + Math.min(middle - 1, Math.floor((i - head) * middle / (targetLength - head - tail))));
        }
        return map;
    };
    const columns = axis(source.w, width, caps.l, caps.r, "trái / phải");
    const rows = axis(source.h, height, caps.t, caps.b, "trên / dưới");
    // vùng giữa phải đồng nhất thì ảnh dựng ra mới không lệch hoa văn
    const isSame = (a, b) => (a[3] === 0 && b[3] === 0) || (Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]) + Math.abs(a[3] - b[3]) <= 6);
    if (width !== source.w) {
        for (let x = caps.l + 1; x < source.w - caps.r; x++) {
            let isUniform = true;
            for (let y = 0; y < source.h && isUniform; y++) isUniform = isSame(pixel(x - 1, y), pixel(x, y));
            if (!isUniform) {
                notes.push("vùng giữa theo chiều ngang không đồng nhất (cột " + (x - 1) + " khác cột " + x + ") — nhìn lại ảnh dựng ra, hoặc chỉnh mép");
                break;
            }
        }
    }
    if (height !== source.h) {
        for (let y = caps.t + 1; y < source.h - caps.b; y++) {
            let isUniform = true;
            for (let x = 0; x < source.w && isUniform; x++) isUniform = isSame(pixel(x, y - 1), pixel(x, y));
            if (!isUniform) {
                notes.push("vùng giữa theo chiều dọc không đồng nhất (hàng " + (y - 1) + " khác hàng " + y + ") — nhìn lại ảnh dựng ra, hoặc chỉnh mép");
                break;
            }
        }
    }
    const rgba = Buffer.alloc(width * height * 4);
    for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
            const value = pixel(columns[x], rows[y]);
            const at = (y * width + x) * 4;
            rgba[at] = value[0];
            rgba[at + 1] = value[1];
            rgba[at + 2] = value[2];
            rgba[at + 3] = value[3];
        }
    }
    return { buffer: encodePng(width, height, rgba), notes: notes, sourceSize: { w: source.w, h: source.h } };
};
// #endregion

module.exports = { stretchImage: stretchImage, encodePng: encodePng, decodePng: (file) => loadDecoder()(file) };
