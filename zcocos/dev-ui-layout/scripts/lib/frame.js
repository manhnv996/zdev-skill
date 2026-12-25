"use strict";
/**
 * Tách một khung ảnh của atlas (.plist + .png) thành ảnh lẻ, đúng từng điểm ảnh.
 * Dùng khi file UI của feature cần một ảnh đang nằm trong atlas của feature khác: trỏ thẳng sang atlas đó thì
 * project Cocos Studio phải có atlas và lúc chạy atlas phải được nạp sẵn; ảnh lẻ mang tiền tố của feature thì không phụ thuộc.
 */

const fs = require("fs");
const path = require("path");
const stretch = require("./stretch.js");

const numbersOf = (text) => (text.match(/-?\d+/g) || []).map(Number);

/** @returns {{x, y, w, h, isRotated, offsetX, offsetY, sourceW, sourceH}} thông tin khung trong plist kiểu cocos2d (format 2) */
const readFrame = (plistFile, frameName) => {
    const text = fs.readFileSync(plistFile, "utf8");
    const at = text.indexOf("<key>" + frameName + "</key>");
    if (at < 0) throw new Error("Không có khung " + frameName + " trong " + path.basename(plistFile));
    const end = text.indexOf("</dict>", at);
    const block = text.slice(at, end < 0 ? undefined : end);
    const valueOf = (key) => {
        const match = new RegExp("<key>" + key + "</key>\\s*<(string|true|false)\\s*/?>([^<]*)").exec(block);
        if (!match) return null;
        return match[1] === "string" ? match[2] : match[1];
    };
    const frame = numbersOf(valueOf("frame") || "");
    if (frame.length !== 4) throw new Error("Khung " + frameName + ": không đọc được vị trí trong atlas (plist không phải kiểu cocos2d format 2)");
    const offset = numbersOf(valueOf("offset") || "{0,0}");
    const sourceSize = numbersOf(valueOf("sourceSize") || "");
    return {
        x: frame[0], y: frame[1], w: frame[2], h: frame[3], isRotated: valueOf("rotated") === "true",
        offsetX: offset[0] || 0, offsetY: offset[1] || 0, sourceW: sourceSize[0] || frame[2], sourceH: sourceSize[1] || frame[3],
    };
};

/**
 * @returns {{buffer: Buffer, width: Number, height: Number}} ảnh lẻ đúng cỡ gốc của khung (kể cả viền trong suốt đã bị cắt khi đóng atlas)
 */
const extractFrame = (plistFile, frameName) => {
    const info = readFrame(plistFile, frameName);
    const atlasFile = plistFile.replace(/\.plist$/i, ".png");
    if (!fs.existsSync(atlasFile)) throw new Error("Không thấy ảnh atlas " + atlasFile);
    const atlas = stretch.decodePng(atlasFile);
    const width = info.sourceW;
    const height = info.sourceH;
    const rgba = Buffer.alloc(width * height * 4);
    // vị trí vùng đã cắt trong ảnh gốc: offset tính từ tâm, trục y hướng lên
    const left = Math.round((width - info.w) / 2 + info.offsetX);
    const top = Math.round((height - info.h) / 2 - info.offsetY);
    for (let v = 0; v < info.h; v++) {
        for (let u = 0; u < info.w; u++) {
            // khung bị xoay khi đóng atlas: quay 90 độ theo chiều kim đồng hồ
            const ax = info.isRotated ? info.x + (info.h - 1 - v) : info.x + u;
            const ay = info.isRotated ? info.y + u : info.y + v;
            const color = atlas.rgbAt(ax, ay);
            const rgb = Array.isArray(color) ? color : [color.r, color.g, color.b];
            const targetX = left + u;
            const targetY = top + v;
            if (targetX < 0 || targetY < 0 || targetX >= width || targetY >= height) continue;
            const at = (targetY * width + targetX) * 4;
            rgba[at] = rgb[0];
            rgba[at + 1] = rgb[1];
            rgba[at + 2] = rgb[2];
            rgba[at + 3] = atlas.alphaAt(ax, ay);
        }
    }
    return { buffer: stretch.encodePng(width, height, rgba), width: width, height: height };
};

module.exports = { extractFrame: extractFrame, readFrame: readFrame };
