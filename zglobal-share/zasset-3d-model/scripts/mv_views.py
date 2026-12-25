"""Turn front / left / back (/ right) views on a flat white background into ZPS-3D MultiView inputs at one scale.

  python mv_views.py <views-dir> <out-dir> [--no-mirror] [--symmetric] [--expect W,H,D]
<views-dir> holds front.png, left.png, back.png and optionally right.png (object on flat white, no floor shadow
touching it). Without right.png the right view is the mirrored left (left-right symmetric objects only; --no-mirror
makes a missing right.png an error). Writes RGBA front/left/back/right.png, sheet.png and mv_views.json to <out-dir>;
send them with `remove_background:=false`.

ZPS-3D crops every view so the object's largest side fills the frame. When that side differs between views (a car is
long from the side but narrow from the front; a chest is wide from the front but shallow from the side) the views
arrive at different scales and the mesh is distorted (a car came out as wide as it was long). The object's height is
the same in every view, so each view whose width is not the largest gets two opaque white 2x2 px dots on its mid
height, as far apart as the largest width at that view's scale. Every alpha box then has the same largest side, and the
dots vanish when the service composites the views onto white.
--symmetric (left-right symmetric objects): the front and back views are made exactly symmetric about the centre of
their lower third (mirrors excluded) by reflecting the object's own left half. Image models draw the two halves a little
differently and ZPS-3D turns that into a bent, one-sided mesh (a sedan went from 0.73 to 0.99 top-view symmetry).
--expect W,H,D (metres) compares each view's width/height with the real object before any GPU is spent: front/back
should show W/H, left/right D/H. Stylised bodies differ 15-30%; more means the view is wrong, regenerate it.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

WHITE = 238  # background: every channel at or above this, connected to the image border
DOT = 2


def cut_out(name: str, image: Image.Image) -> Image.Image:
    """RGBA: alpha 255 on the object, 0 on the white background reachable from the border."""
    rgb = np.asarray(image.convert('RGB'))
    # copy(): Pillow 12 wraps the array read-only and floodfill would write to a throwaway copy
    light = Image.fromarray(np.where((rgb >= WHITE).all(axis=2), 255, 0).astype(np.uint8)).copy()
    w, h = light.size
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    if (border >= WHITE).all(axis=1).mean() < 0.98:
        raise SystemExit(f'{name}: the background is not flat white (border min {border.min(axis=0).tolist()}); '
                         '/send-edit it onto a flat pure white background with no shadow first')
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if light.getpixel(seed) == 255:
            ImageDraw.floodfill(light, seed, 128)
    alpha = Image.fromarray(np.where(np.asarray(light) == 128, 0, 255).astype(np.uint8))
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)).copy()  # drop specks and the 1 px halo
    # Keep only the object: the region holding the object pixel nearest the centroid (a detached shadow is dropped)
    ys, xs = np.nonzero(np.asarray(alpha))
    if not len(xs):
        raise SystemExit('empty view: nothing but white background')
    nearest = int(np.argmin((xs - xs.mean()) ** 2 + (ys - ys.mean()) ** 2))
    ImageDraw.floodfill(alpha, (int(xs[nearest]), int(ys[nearest])), 128)
    alpha = Image.fromarray(np.where(np.asarray(alpha) == 128, 255, 0).astype(np.uint8))
    out = image.convert('RGBA')
    out.putalpha(alpha)
    x0, y0, x1, y1 = alpha.getbbox()
    if x0 == 0 or y0 == 0 or x1 == w or y1 == h:
        raise SystemExit(f'{name}: the object touches the image edge; regenerate it with margin around the whole object')
    return out


def symmetric(view: Image.Image, keep_right: bool) -> Image.Image:
    """Reflect one half of the view onto the other about the centre of its lower third."""
    a = np.asarray(view).copy()
    alpha = a[..., 3] > 0
    ys = np.nonzero(alpha.any(axis=1))[0]
    low = alpha[int(ys.max() - 0.35 * (ys.max() - ys.min())):ys.max() + 1]
    xs = np.nonzero(low.any(axis=0))[0]
    centre = (xs.min() + xs.max()) / 2
    cols = np.arange(a.shape[1])
    src = np.round(2 * centre - cols).astype(int)
    replace = cols < centre if keep_right else cols > centre
    valid = (src >= 0) & (src < a.shape[1])
    out = a.copy()
    out[:, replace & valid] = a[:, src[replace & valid]]
    out[:, replace & ~valid] = 0
    return Image.fromarray(out)


def bbox(view: Image.Image) -> tuple[int, int, int, int]:
    return view.getchannel('A').getbbox()


def with_width_dots(view: Image.Image, span_px: float) -> Image.Image:
    """Pad the canvas if needed and add two dots `span_px` apart, centred on the object."""
    x0, y0, x1, y1 = bbox(view)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = span_px / 2
    pad = max(0, int(np.ceil(half - cx)) + DOT + 8, int(np.ceil(cx + half - view.width)) + DOT + 8)
    canvas = Image.new('RGBA', (view.width + 2 * pad, view.height), (255, 255, 255, 0))
    canvas.paste(view, (pad, 0))
    draw = ImageDraw.Draw(canvas)
    for x in (pad + cx - half, pad + cx + half - DOT):
        draw.rectangle((round(x), round(cy), round(x) + DOT - 1, round(cy) + DOT - 1), fill=(255, 255, 255, 255))
    return canvas


def sheet(views: dict[str, Image.Image]) -> Image.Image:
    """Each view on grey (dots show as white) with its alpha box in red, 384 px tall."""
    tiles = []
    for view in views.values():
        tile = Image.new('RGB', view.size, (150, 150, 150))
        tile.paste(view, mask=view.getchannel('A'))
        ImageDraw.Draw(tile).rectangle(bbox(view), outline=(220, 0, 0), width=3)
        tiles.append(ImageOps.contain(tile, (10_000, 384)))
    out = Image.new('RGB', (sum(t.width for t in tiles), 384), 'white')
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.width
    return out


parser = argparse.ArgumentParser()
parser.add_argument('src', type=Path)
parser.add_argument('dst', type=Path)
parser.add_argument('--no-mirror', action='store_true', help='require right.png instead of mirroring left.png')
parser.add_argument('--symmetric', action='store_true', help='make front and back exactly left-right symmetric')
parser.add_argument('--expect', type=lambda s: [float(v) for v in s.split(',')], help='real W,H,D in metres')
args = parser.parse_args()
args.dst.mkdir(parents=True, exist_ok=True)
views = {k: cut_out(k, Image.open(args.src / f'{k}.png')) for k in ('front', 'left', 'back')}
if (args.src / 'right.png').exists():
    views['right'] = cut_out('right', Image.open(args.src / 'right.png'))
elif args.no_mirror:
    raise SystemExit('right.png missing and --no-mirror given')
else:
    views['right'] = ImageOps.mirror(views['left'])
views = {k: views[k] for k in ('front', 'left', 'back', 'right')}
if args.symmetric:  # keep the object's own left half: right of the image from the front, left of it from behind
    views['front'] = symmetric(views['front'], keep_right=True)
    views['back'] = symmetric(views['back'], keep_right=False)

# width / height of each view; the largest side of the object, in object heights, is the max of these and 1
ratio = {}
for k, v in views.items():
    x0, y0, x1, y1 = bbox(v)
    ratio[k] = (x1 - x0) / (y1 - y0)
largest = max(1.0, *ratio.values())
report = {'widthOverHeight': {k: round(r, 4) for k, r in ratio.items()}, 'largestSideInHeights': round(largest, 4)}
if args.expect:
    w, h, d = args.expect
    want = {'front': w / h, 'back': w / h, 'left': d / h, 'right': d / h}
    off = {k: round(ratio[k] / want[k] - 1, 3) for k in views}
    report['offFromExpected'] = off
    for k, o in off.items():
        if abs(o) > 0.3:
            print(f'WARNING {k}: width/height {ratio[k]:.2f} vs real {want[k]:.2f} ({o:+.0%}); regenerate this view before 3D')
for k, v in views.items():
    x0, y0, x1, y1 = bbox(v)
    if largest > ratio[k] * 1.02:  # this view would be cropped by a smaller side than the others
        views[k] = with_width_dots(v, (y1 - y0) * largest)
        report[k] = {'box': [x0, y0, x1, y1], 'dotSpanPx': round((y1 - y0) * largest, 1), 'canvas': list(views[k].size)}
    views[k].save(args.dst / f'{k}.png')
sheet(views).save(args.dst / 'sheet.png')
(args.dst / 'mv_views.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report))
