"""Compare a game screenshot with the art mockup, region by region, in game pixels.

  py -3 shot_compare.py pair --mock M.png --mock-box x0,y0,x1,y1 --shot S.png --shot-box x0,y0,x1,y1 --out OUT.png [--zoom 3]
  py -3 shot_compare.py bbox IMG.png [IMG.png ...]
  py -3 shot_compare.py scale --mock-span x0,x1 --shot-span x0,x1

pair   Crops the same region from both images, brings the mockup crop to the shot crop's size (game px), zooms both and
       stacks them (mockup above, game below) with a grid every 10 game px, so offsets and sizes are read off directly.
       Pick the two boxes from one element present in both (panel, card) with `scale` first.
bbox   Canvas size, visible box (alpha > 10 and > 200) and the transparent padding on each side. Compare the VISIBLE box
       with the mockup before saying an art image has the wrong size: layers often carry a shadow / glow margin.
scale  Mockup -> game factor from the span of one element in both images (e.g. the panel's left and right edges).
"""
import argparse
import sys

from PIL import Image, ImageDraw


def parse_box(text, count):
    values = [float(v) for v in text.split(",")]
    if len(values) != count:
        raise SystemExit("expected %d comma-separated numbers: %s" % (count, text))
    return values


def grid(image, step, color):
    draw = ImageDraw.Draw(image)
    for x in range(0, image.width, step):
        draw.line([(x, 0), (x, image.height)], fill=color, width=1)
    for y in range(0, image.height, step):
        draw.line([(0, y), (image.width, y)], fill=color, width=1)


def label(image, text):
    strip = Image.new("RGB", (image.width, 18), (30, 30, 30))
    ImageDraw.Draw(strip).text((4, 3), text, fill=(255, 255, 0))
    out = Image.new("RGB", (image.width, image.height + 18))
    out.paste(strip, (0, 0))
    out.paste(image, (0, 18))
    return out


def cmd_pair(args):
    mx0, my0, mx1, my1 = parse_box(args.mock_box, 4)
    sx0, sy0, sx1, sy1 = parse_box(args.shot_box, 4)
    shot = Image.open(args.shot).convert("RGB").crop((int(sx0), int(sy0), int(sx1), int(sy1)))
    mock = Image.open(args.mock).convert("RGB").crop((int(mx0), int(my0), int(mx1), int(my1)))
    mock = mock.resize(shot.size, Image.LANCZOS)
    k = args.zoom
    zoomed = []
    for name, im in (("mockup (scaled to game px)", mock), ("game shot", shot)):
        big = im.resize((im.width * k, im.height * k), Image.NEAREST)
        grid(big, 10 * k, (0, 255, 255))
        zoomed.append(label(big, "%s  grid = 10 game px" % name))
    out = Image.new("RGB", (zoomed[0].width, zoomed[0].height + zoomed[1].height + 4), (255, 0, 255))
    out.paste(zoomed[0], (0, 0))
    out.paste(zoomed[1], (0, zoomed[0].height + 4))
    out.save(args.out)
    print("wrote %s (%dx%d game px, zoom %d)" % (args.out, shot.width, shot.height, k))


def cmd_bbox(args):
    for path in args.images:
        image = Image.open(path).convert("RGBA")
        alpha = image.split()[3]
        loose = alpha.point(lambda v: 255 if v > 10 else 0).getbbox()
        solid = alpha.point(lambda v: 255 if v > 200 else 0).getbbox()
        if loose is None:
            print("%s %dx%d fully transparent" % (path, image.width, image.height))
            continue
        x0, y0, x1, y1 = loose
        print("%s canvas %dx%d | visible %dx%d at (%d,%d)-(%d,%d) | padding L%d T%d R%d B%d | alpha>200 %s" % (
            path, image.width, image.height, x1 - x0, y1 - y0, x0, y0, x1, y1,
            x0, y0, image.width - x1, image.height - y1, solid))


def cmd_scale(args):
    m0, m1 = parse_box(args.mock_span, 2)
    s0, s1 = parse_box(args.shot_span, 2)
    factor = (s1 - s0) / (m1 - m0)
    print("mockup -> game: x %.4f (game = %.2f + (mockup - %.2f) * %.4f)" % (factor, s0, m0, factor))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    pair = sub.add_parser("pair")
    pair.add_argument("--mock", required=True)
    pair.add_argument("--mock-box", required=True)
    pair.add_argument("--shot", required=True)
    pair.add_argument("--shot-box", required=True)
    pair.add_argument("--out", required=True)
    pair.add_argument("--zoom", type=int, default=3)
    bbox = sub.add_parser("bbox")
    bbox.add_argument("images", nargs="+")
    scale = sub.add_parser("scale")
    scale.add_argument("--mock-span", required=True)
    scale.add_argument("--shot-span", required=True)
    args = parser.parse_args()
    {"pair": cmd_pair, "bbox": cmd_bbox, "scale": cmd_scale}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
