"""So ảnh chụp màn game với ảnh nguồn (mockup, `_preview_*`, ảnh render layout gốc) theo từng vùng, đơn vị px ảnh chụp.

    python -B <skill>/scripts/shot_compare.py pair --mock M.png --mock-box x0,y0,x1,y1 --shot S.png --shot-box x0,y0,x1,y1
        --out OUT.png [--zoom 3] [--grid 10]
    python -B <skill>/scripts/shot_compare.py bbox IMG.png [IMG.png ...]
    python -B <skill>/scripts/shot_compare.py scale --mock-span x0,x1 --shot-span x0,x1

pair   Cắt cùng một vùng ở hai ảnh, đưa vùng của ảnh nguồn về cỡ vùng ảnh chụp, phóng to cả hai rồi xếp chồng (nguồn trên,
       game dưới) kèm lưới mỗi `--grid` px ảnh chụp: đọc thẳng độ lệch và cỡ trên lưới. Hai khung lấy từ một phần tử có ở cả
       hai ảnh (khung nền, thẻ), tính bằng `scale` trước.
bbox   Cỡ canvas, vùng có hình (alpha > 10 và > 200) và lề trong suốt mỗi phía. So VÙNG CÓ HÌNH với nguồn trước khi kết
       luận ảnh art sai cỡ: layer hay có lề cho bóng, glow, hiệu ứng.
scale  Hệ số nguồn -> game từ bề ngang của một phần tử ở cả hai ảnh (mép trái và mép phải khung nền).

Ảnh chụp Godot ở chiều cao 720 có px ảnh = px canvas (= px thiết kế × 1,125); chụp cao H khác thì px ảnh = px canvas × H / 720.
Nguồn từ bản C++/Cocos 1136×640 hoặc canvas art 1280: dùng `scale` thay vì tự nhân hệ số.
"""
import argparse
import sys

from PIL import Image, ImageDraw


def parse_numbers(text, count):
    values = [float(v) for v in text.split(",")]
    if len(values) != count:
        raise SystemExit("cần %d số cách nhau bằng dấu phẩy: %s" % (count, text))
    return values


def draw_grid(image, step, color):
    draw = ImageDraw.Draw(image)
    for x in range(0, image.width, step):
        draw.line([(x, 0), (x, image.height)], fill=color, width=1)
    for y in range(0, image.height, step):
        draw.line([(0, y), (image.width, y)], fill=color, width=1)


def with_caption(image, text):
    strip = Image.new("RGB", (image.width, 18), (30, 30, 30))
    ImageDraw.Draw(strip).text((4, 3), text, fill=(255, 255, 0))
    out = Image.new("RGB", (image.width, image.height + 18))
    out.paste(strip, (0, 0))
    out.paste(image, (0, 18))
    return out


def pair(mock_path, mock_box, shot_path, shot_box, out_path, zoom=3, grid=10):
    """Ghi ảnh ghép nguồn/game, trả cỡ vùng ảnh chụp (px ảnh chụp)."""
    sx0, sy0, sx1, sy1 = (int(round(v)) for v in shot_box)
    mx0, my0, mx1, my1 = (int(round(v)) for v in mock_box)
    shot = Image.open(shot_path).convert("RGB").crop((sx0, sy0, sx1, sy1))
    mock = Image.open(mock_path).convert("RGB").crop((mx0, my0, mx1, my1)).resize(shot.size, Image.LANCZOS)
    parts = []
    for name, im in (("nguon (dua ve px anh chup)", mock), ("anh chup game", shot)):
        big = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        draw_grid(big, grid * zoom, (0, 255, 255))
        parts.append(with_caption(big, "%s  luoi = %d px anh chup" % (name, grid)))
    out = Image.new("RGB", (parts[0].width, parts[0].height + parts[1].height + 4), (255, 0, 255))
    out.paste(parts[0], (0, 0))
    out.paste(parts[1], (0, parts[0].height + 4))
    out.save(out_path)
    return shot.size


def bbox(path):
    """(canvas, vùng có hình alpha > 10 hoặc None, vùng alpha > 200 hoặc None)."""
    image = Image.open(path).convert("RGBA")
    alpha = image.split()[3]
    loose = alpha.point(lambda v: 255 if v > 10 else 0).getbbox()
    solid = alpha.point(lambda v: 255 if v > 200 else 0).getbbox()
    return image.size, loose, solid


def scale(mock_span, shot_span):
    """Hệ số nguồn -> game theo bề ngang một phần tử."""
    m0, m1 = mock_span
    s0, s1 = shot_span
    return (s1 - s0) / (m1 - m0)


def cmd_pair(args):
    size = pair(args.mock, parse_numbers(args.mock_box, 4), args.shot, parse_numbers(args.shot_box, 4), args.out,
                args.zoom, args.grid)
    print("SHOT_COMPARE ghi %s (%dx%d px ảnh chụp, phóng %d, lưới %d px)" % (args.out, size[0], size[1], args.zoom,
                                                                           args.grid))


def cmd_bbox(args):
    for path in args.images:
        (w, h), loose, solid = bbox(path)
        if loose is None:
            print("SHOT_COMPARE %s %dx%d trong suốt hết" % (path, w, h))
            continue
        x0, y0, x1, y1 = loose
        print("SHOT_COMPARE %s canvas %dx%d | có hình %dx%d tại (%d,%d)-(%d,%d) | lề T%d Tr%d P%d D%d | alpha>200 %s" % (
            path, w, h, x1 - x0, y1 - y0, x0, y0, x1, y1, x0, y0, w - x1, h - y1, solid))


def cmd_scale(args):
    m0, _m1 = parse_numbers(args.mock_span, 2)
    s0, _s1 = parse_numbers(args.shot_span, 2)
    factor = scale(parse_numbers(args.mock_span, 2), parse_numbers(args.shot_span, 2))
    print("SHOT_COMPARE nguồn -> game: x %.4f (game = %.2f + (nguồn - %.2f) * %.4f)" % (factor, s0, m0, factor))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pair")
    p.add_argument("--mock", required=True)
    p.add_argument("--mock-box", required=True)
    p.add_argument("--shot", required=True)
    p.add_argument("--shot-box", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--zoom", type=int, default=3)
    p.add_argument("--grid", type=int, default=10)
    b = sub.add_parser("bbox")
    b.add_argument("images", nargs="+")
    s = sub.add_parser("scale")
    s.add_argument("--mock-span", required=True)
    s.add_argument("--shot-span", required=True)
    args = parser.parse_args()
    {"pair": cmd_pair, "bbox": cmd_bbox, "scale": cmd_scale}[args.cmd](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
