"""Đo art trong ảnh chụp màn game so với vị trí art đã bàn giao (gui-art-gen: gui_manifest.json -> recompose).

    python -B <skill>/scripts/art_check.py --gui <$ART_OUTPUT_DIR/<Feature>/GUI_xx_Tên> --shot <png> [--shot <png> ...]
        [--lib <ART_REPO_DIR>] [--skip <asset.png>=<lý do> ...]

Ảnh chụp phải ở trạng thái `recompose.state` (trạng thái của `_preview_recomposed.png`, ảnh ghép lại từ đúng các asset
đã bàn giao). Script đặt cả ảnh ghép lại lên ảnh chụp bằng một phép quy đổi (tỉ lệ, dời), rồi dò từng layer quanh chỗ
mong đợi, bỏ phần bị layer trên hoặc chữ che (chữ game dùng font khác nên không so):
    ART <ảnh>: #<i> <asset>: không khớp (thiếu, khác màu hoặc bị thay) | sai cỡ xN | lệch dx, dy px
    ART OK <ảnh>: <n> layer khớp, <k> không đo (<asset>: <lý do>)
    ART CHƯA KIỂM <gui hoặc ảnh>: <lý do>
Ghi <ảnh>_art.png cạnh ảnh chụp: ảnh chụp có khung xanh (khớp) và đỏ (lỗi, đặt ở chỗ mong đợi), cạnh ảnh ghép lại có số
layer. Thoát 0 khi mọi ảnh OK, 1 khi có lỗi hoặc chưa kiểm được. Không bắt được thành phần art không xuất sprite (layer
không có trong ảnh ghép lại): phần đó là việc đọc `_recompose_compare.png` của gui-art-gen.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

## Sai số màu (0..1) của layer ở chỗ tìm thấy, lấy trung bình 80 % điểm khớp nhất để chữ, số đè lên không làm hỏng.
ERR_MAX = 0.08
KEEP = 0.8
## Lệch tối đa, theo phần chiều cao ảnh chụp (khoảng 9 px ở 720).
SHIFT_MAX = 0.012
## Bán kính dò quanh chỗ mong đợi, theo phần chiều cao ảnh chụp.
SEARCH = 0.06
## Tỉ lệ ảnh ghép lại -> ảnh chụp được thử khi đặt cả màn; cỡ riêng từng layer thử quanh tỉ lệ chung.
SCALES = np.arange(0.5, 1.61, 0.02)
LAYER_SCALES = (0.9, 0.95, 1.0, 1.05, 1.1)
## Báo sai cỡ khi sai số đầy đủ ở cỡ đúng lớn hơn SIZE_RATIO lần cỡ khớp nhất cộng SIZE_MARGIN.
SIZE_RATIO = 1.5
SIZE_MARGIN = 0.01
## Dải mép khung art (phần bề rộng) mà layer trong đó được dò thêm theo mép trái, phải của màn.
EDGE_BAND = 0.15
## Layer còn lộ ít hơn số px này trên ảnh chụp (bị che gần hết) thì không đo.
MIN_PIXELS = 64
## Giá trị điền phần ngoài ảnh chụp: layer nằm ngoài màn thành không khớp.
OUT = -255.0
COARSE_H = 180


def nine(im, size, n):
    """Như package.nine của gui-art-gen: góc giữ nguyên, cạnh và giữa giãn."""
    W, H = size; l, r, t, b = n["l"], n["r"], n["t"], n["b"]; w, h = im.size
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    for sx0, sx1, dx0, dx1 in ((0, l, 0, l), (l, w - r, l, W - r), (w - r, w, W - r, W)):
        for sy0, sy1, dy0, dy1 in ((0, t, 0, t), (t, h - b, t, H - b), (h - b, h, H - b, H)):
            if sx1 > sx0 and sy1 > sy0 and dx1 > dx0 and dy1 > dy0:
                out.paste(im.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS), (dx0, dy0))
    return out


def render(L, path, nines):
    """Ảnh layer và góc trên trái trên ảnh ghép lại, như package.recompose."""
    im = Image.open(path).convert("RGBA"); x0, y0, x1, y1 = L["box"]; bw, bh = x1 - x0, y1 - y0
    n = nines.get(L["asset"])
    if L.get("nine") and n:
        im = nine(im, (bw, bh), n)
    else:
        sc = min(bw / im.width, bh / im.height)
        im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS)
    return im, (x0 + (bw - im.width) // 2, y0 + (bh - im.height) // 2)


def text_box(t):
    """Hộp gần đúng của dòng chữ (tâm x, y) trong ảnh ghép lại."""
    w = 0.62 * t["size"] * len(t["text"]) + 2 * t.get("sw", 0); h = 1.35 * t["size"] + 2 * t.get("sw", 0)
    return round(t["x"] - w / 2), round(t["y"] - h / 2), round(t["x"] + w / 2), round(t["y"] + h / 2)


def arr(im):
    return np.asarray(im, dtype=np.float32)


def scaled(mask, size):
    return arr(Image.fromarray(mask.astype(np.float32)).resize(size, Image.BILINEAR))


def _corr(A, K):
    H, W = A.shape; h, w = K.shape
    F = np.fft.irfft2(np.fft.rfft2(A) * np.conj(np.fft.rfft2(K, (H, W))), (H, W))
    return F[:H - h + 1, :W - w + 1]


def mse_map(I, T, M):
    """Sai số bình phương trung bình có mặt nạ của T đặt ở mọi góc trên trái trong I (FFT, chỉ numpy)."""
    out = _corr((I * I).sum(2), M) + float((M[..., None] * T * T).sum())
    for c in range(3):
        out -= 2 * _corr(I[..., c], M * T[..., c])
    return np.maximum(out, 0) / (3 * max(float(M.sum()), 1e-6))


def window(I, x, y, w, h):
    """I[y:y+h, x:x+w], phần ngoài ảnh điền OUT."""
    out = np.full((h, w, 3), OUT, np.float32)
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, I.shape[1]), min(y + h, I.shape[0])
    if X1 > X0 and Y1 > Y0:
        out[Y0 - y:Y1 - y, X0 - x:X1 - x] = I[Y0:Y1, X0:X1]
    return out


def trimmed_err(W, T, M):
    """Sai số màu 0..1 tại một vị trí: trung bình KEEP điểm (theo trọng số mặt nạ) khớp nhất."""
    d = np.abs(W - T).mean(2).ravel() / 255.0; m = M.ravel()
    keep = m > 0.5
    if not keep.any():
        return 1.0
    d = np.sort(d[keep])
    return float(d[:max(1, int(len(d) * KEEP))].mean())


def load(gui, lib):
    man = json.loads((gui / "gui_manifest.json").read_text(encoding="utf-8"))
    rec = man.get("recompose")
    if not rec or not rec.get("layers"):
        return None, "gui_manifest.json chưa có recompose.layers (đóng gói lại bằng gui-art-gen 0.4.1 trở lên)"
    if not (gui / "_preview_recomposed.png").exists():
        return None, "thiếu _preview_recomposed.png"
    C = Image.open(gui / "_preview_recomposed.png").convert("RGB")
    nines = {f: a.get("nine_slice") for a in man.get("assets", []) for f in a.get("files", [])}
    cover = np.zeros((C.height, C.width), np.float32)
    for t in rec.get("texts") or man.get("texts") or []:
        x0, y0, x1, y1 = text_box(t)
        cover[max(y0, 0):max(y1, 0), max(x0, 0):max(x1, 0)] = 1
    layers = []
    for i, L in enumerate(rec["layers"]):
        p = gui / L["asset"]
        if not p.exists() and lib and L.get("reuse_path"):
            p = lib / L["reuse_path"]
        layers.append({"i": i + 1, "asset": L["asset"], "path": p if p.exists() else None, "L": L})
    # Phần lộ của mỗi layer: alpha trừ phần layer vẽ sau (và chữ) che, đi từ layer trên cùng xuống.
    union = np.zeros_like(cover)
    for lay in reversed(layers):
        if lay["path"] is None:
            continue
        im, (x, y) = render(lay["L"], lay["path"], nines)
        a = arr(im.getchannel("A")) / 255.0
        X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + im.width, C.width), min(y + im.height, C.height)
        if X1 <= X0 or Y1 <= Y0:
            continue
        a = a[Y0 - y:Y1 - y, X0 - x:X1 - x]
        region = cover[Y0:Y1, X0:X1]
        v = a * (1 - region)
        lay["rect"], lay["vis"] = (X0, Y0, X1, Y1), v
        union[Y0:Y1, X0:X1] = np.maximum(union[Y0:Y1, X0:X1], v)
        cover[Y0:Y1, X0:X1] = 1 - (1 - region) * (1 - a)
    return {"state": rec.get("state"), "C": C, "layers": layers, "union": union}, None


def align(C, union, shot):
    """Tỉ lệ g và dời t để điểm p của ảnh ghép lại nằm ở g*p + t trên ảnh chụp; kèm sai số màu cả màn."""
    ys, xs = np.nonzero(union > 0.05)
    bx0, by0, bx1, by1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    Cc, Uc = C.crop((bx0, by0, bx1, by1)), union[by0:by1, bx0:bx1]
    d = min(1.0, COARSE_H / shot.height)
    I = arr(shot.resize((round(shot.width * d), round(shot.height * d)), Image.BILINEAR))
    best = None
    for g in SCALES:
        tw, th = round(Cc.width * g * d), round(Cc.height * g * d)
        if tw < 8 or th < 8 or tw > I.shape[1] or th > I.shape[0]:
            continue
        e = mse_map(I, arr(Cc.resize((tw, th), Image.BILINEAR)), scaled(Uc, (tw, th)))
        k = int(e.argmin())
        if best is None or e.flat[k] < best[0]:
            best = (float(e.flat[k]), float(g), (k % e.shape[1]) / d, (k // e.shape[1]) / d)
    if best is None:
        return None
    _, g0, X, Y = best
    I = arr(shot); r = int(2 / d) + 2
    best = None
    for g in np.arange(g0 - 0.02, g0 + 0.0201, 0.004):
        tw, th = round(Cc.width * g), round(Cc.height * g)
        T, M = arr(Cc.resize((tw, th), Image.BILINEAR)), scaled(Uc, (tw, th))
        x0, y0 = round(X) - r, round(Y) - r
        e = mse_map(window(I, x0, y0, tw + 2 * r, th + 2 * r), T, M)
        k = int(e.argmin())
        if best is None or e.flat[k] < best[0]:
            fx, fy = x0 + k % e.shape[1], y0 + k // e.shape[1]
            best = (float(e.flat[k]), float(g), fx, fy, trimmed_err(window(I, fx, fy, tw, th), T, M))
    _, g, fx, fy, err = best
    return g, (fx - g * bx0, fy - g * by0), err


def check_layer(I, C, lay, g, t, H):
    """Dò layer theo mốc giữa (phép quy đổi chung) và theo mép trái, phải của màn: node bám mép đứng cách mép như art."""
    x0, x1 = lay["rect"][0], lay["rect"][2]
    anchors = [round(t[0] + g * x0)]
    # Chỉ layer nằm ở dải mép khung art mới thử mốc mép, để layer giữa màn không khớp nhầm ở chỗ khác.
    if x0 < EDGE_BAND * C.width:
        anchors.append(round(g * x0))
    if x1 > (1 - EDGE_BAND) * C.width:
        anchors.append(round(I.shape[1] - g * (C.width - x0)))
    tries = [_check_at(I, C, lay, g, (ax, t[1] + g * lay["rect"][1]), H) for ax in dict.fromkeys(anchors)]
    return min(tries, key=lambda r: (("issue" in r), r.get("rank", 9)))


def _check_at(I, C, lay, g, at, H):
    x0, y0, x1, y1 = lay["rect"]
    ex, ey = at
    R = round(SEARCH * H)
    found = []
    for f in LAYER_SCALES:
        tw, th = max(1, round((x1 - x0) * g * f)), max(1, round((y1 - y0) * g * f))
        M = scaled(lay["vis"], (tw, th))
        if M.sum() < MIN_PIXELS:
            return {"skip": "bị che gần hết"}
        T = arr(C.crop((x0, y0, x1, y1)).resize((tw, th), Image.BILINEAR))
        # Đổi cỡ quanh tâm: góc mong đợi dời theo nửa phần chênh.
        cx, cy = round(ex - (tw - (x1 - x0) * g) / 2), round(ey - (th - (y1 - y0) * g) / 2)
        e = mse_map(window(I, cx - R, cy - R, tw + 2 * R, th + 2 * R), T, M)
        k = int(e.argmin()); fx, fy = cx - R + k % e.shape[1], cy - R + k // e.shape[1]
        found.append({"f": f, "err": trimmed_err(window(I, fx, fy, tw, th), T, M), "rms": float(np.sqrt(e.flat[k])) / 255,
                      "box": (fx, fy, fx + tw, fy + th), "dx": fx - cx, "dy": fy - cy})
    at1 = next(x for x in found if x["f"] == 1.0)
    best = min(found, key=lambda x: x["err"])
    exp = (round(ex), round(ey), round(ex + (x1 - x0) * g), round(ey + (y1 - y0) * g))
    if best["err"] > ERR_MAX:
        return {"issue": f"không khớp (thiếu, khác màu hoặc bị thay), sai số màu {best['err']:.2f}", "box": exp, "rank": 3}
    # Cỡ lệch chủ yếu làm sai mép, nên so sai số đầy đủ (không bỏ điểm xấu) giữa các cỡ.
    size = min(found, key=lambda x: x["rms"])
    if size["f"] != 1.0 and at1["rms"] > SIZE_RATIO * size["rms"] + SIZE_MARGIN:
        return {"issue": f"sai cỡ x{size['f']:.2f}", "box": size["box"], "expected": exp, "rank": 2}
    if max(abs(at1["dx"]), abs(at1["dy"])) > SHIFT_MAX * H:
        return {"issue": f"lệch {at1['dx']:+d}, {at1['dy']:+d} px", "box": at1["box"], "expected": exp, "rank": 1}
    return {"box": at1["box"], "err": at1["err"], "rank": 0}


def check_shot(ref, shot_path, skips):
    shot = Image.open(shot_path).convert("RGB")
    name = Path(shot_path).name
    res = align(ref["C"], ref["union"], shot)
    if res is None:
        print(f"ART CHƯA KIỂM {name}: ảnh chụp nhỏ hơn GUI ở mọi tỉ lệ thử")
        return False
    g, t, _ = res
    I = arr(shot)
    ok, skipped, results = 0, [], []
    for lay in ref["layers"]:
        if lay["asset"] in skips:
            skipped.append(f"{lay['asset']}: {skips[lay['asset']]}")
            continue
        if lay["path"] is None:
            skipped.append(f"{lay['asset']}: thiếu file (thêm --lib cho sprite dùng lại)")
            continue
        if "vis" not in lay:
            skipped.append(f"{lay['asset']}: ngoài ảnh ghép lại")
            continue
        r = check_layer(I, ref["C"], lay, g, t, shot.height)
        results.append((lay, r))
        if "skip" in r:
            skipped.append(f"{lay['asset']}: {r['skip']}")
        elif "issue" in r:
            print(f"ART {name}: #{lay['i']} {lay['asset']}: {r['issue']}")
        else:
            ok += 1
    draw_compare(ref, shot, g, t, results, Path(shot_path).with_name(Path(shot_path).stem + "_art.png"))
    bad = sum(1 for _, r in results if "issue" in r)
    if bad:
        if bad * 2 > len(results):
            print(f"ART {name}: {bad}/{len(results)} layer không khớp, kiểm lại ảnh có đúng màn và trạng thái `{ref['state']}`")
        return False
    if ok == 0:
        print(f"ART CHƯA KIỂM {name}: không đo được layer nào")
        return False
    note = f" ({'; '.join(skipped)})" if skipped else ""
    print(f"ART OK {name}: {ok} layer khớp, {len(skipped)} không đo{note}, tỉ lệ {g:.3f}, trạng thái `{ref['state']}`")
    return True


def draw_compare(ref, shot, g, t, results, out):
    C = ref["C"]
    right = C.resize((round(C.width * shot.height / C.height), shot.height), Image.BILINEAR)
    k = shot.height / C.height
    sheet = Image.new("RGB", (shot.width + 10 + right.width, shot.height), "white")
    sheet.paste(shot, (0, 0)); sheet.paste(right, (shot.width + 10, 0))
    d = ImageDraw.Draw(sheet)
    for lay, r in results:
        if "box" not in r:
            continue
        color = (220, 30, 30) if "issue" in r else (40, 200, 60)
        d.rectangle(r["box"], outline=color, width=3 if "issue" in r else 1)
        if r.get("expected"):
            d.rectangle(r["expected"], outline=(255, 200, 0), width=1)
        d.text((r["box"][0] + 3, r["box"][1] + 2), f"#{lay['i']}", fill=color)
        x0, y0, x1, y1 = lay["rect"]
        d.rectangle([shot.width + 10 + x0 * k, y0 * k, shot.width + 10 + x1 * k, y1 * k], outline=color, width=1)
        d.text((shot.width + 13 + x0 * k, y0 * k + 2), f"#{lay['i']}", fill=color)
    sheet.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gui", required=True, type=Path)
    ap.add_argument("--shot", required=True, action="append")
    ap.add_argument("--lib", type=Path, help="thư viện sprite (ART_REPO_DIR) cho layer có reuse_path")
    ap.add_argument("--skip", action="append", default=[], help="<asset.png>=<lý do>: layer cố ý khác art")
    a = ap.parse_args(argv)
    skips = dict(s.split("=", 1) for s in a.skip)
    ref, why = load(a.gui, a.lib)
    if ref is None:
        print(f"ART CHƯA KIỂM {a.gui.name}: {why}")
        return 1
    passed = [check_shot(ref, s, skips) for s in a.shot]
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main())
