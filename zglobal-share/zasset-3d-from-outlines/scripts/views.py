"""Bring a car's three straight concept views to its real size and to one shared set of heights.

A car's `normalize_views.py` holds the numbers and calls `run`. The concept views never agree with each other or with the real
proportions: each one is resampled so its landmarks (sill, arches, lamps, belt, roof) land on the same heights and its axles and
bumpers on the spec's. Lamps keep a scale of their own, so round lamps stay round.
Metres: f = forward from the rear axle, x = to the image's right from the centre line, h = up from the ground.

A view: src = dict(u0, ppm, y, h): the pixel column of u = 0, pixels per metre, and the row `y` that shows height `h`;
u, h = [(in the source, target), ...]; lamps = [(centre u, source h, target h, vertical scale, radius)]; keep='right' mirrors the
right half over the left one.
"""
import json

import numpy as np
from PIL import Image, ImageDraw

PPM, GROUND, HEIGHT_PX = 300, 620, 700


def inverse(points, v):
    """Piecewise-linear target -> source, carried on past both ends."""
    s, t = np.array(points, float).T
    r = np.interp(v, t, s)
    lo, hi = v < t[0], v > t[-1]
    r[lo] = s[0] + (v[lo] - t[0])
    r[hi] = s[-1] + (v[hi] - t[-1])
    return r


def sample(img, x, y):
    x, y = np.clip(x, 0, img.shape[1] - 1.001), np.clip(y, 0, img.shape[0] - 1.001)
    i, j = x.astype(int), y.astype(int)
    a, b = (x - i)[..., None], (y - j)[..., None]
    return (img[j, i] * (1 - a) + img[j, i + 1] * a) * (1 - b) + (img[j + 1, i] * (1 - a) + img[j + 1, i + 1] * a) * b


def frame_of(name, spec):
    """Size and origin of a normalised view, in pixels, and the way its axis runs (the car's nose points left in the side view)."""
    if name != 'side':
        half = round((spec['width'] / 2 + .6) * PPM / 10) * 10
        return dict(width_px=2 * half, origin_px=half, sign=1)
    front = round((spec['wheelbase'] + spec['front_overhang'] + .35) * PPM / 10) * 10
    return dict(width_px=front + round((spec['rear_overhang'] + .18) * PPM / 10) * 10, origin_px=front, sign=-1)


def normalise(img, v):
    px, py = np.meshgrid(np.arange(v['width_px']) + .5, np.arange(HEIGHT_PX) + .5)
    u, h = v['sign'] * (px - v['origin_px']) / PPM, (GROUND - py) / PPM
    su, sh = inverse(v['u'], u), inverse(v['h'], h)
    for cu, src_h, dst_h, scale, r in v['lamps']:
        d = np.hypot(u - cu, h - dst_h) / r
        w = np.clip((1.75 - d) / .75, 0, 1)
        w = w * w * (3 - 2 * w)
        sh = sh * (1 - w) + (src_h + (h - dst_h) / scale) * w
    s = v['src']
    out = sample(img, s['u0'] + v['sign'] * su * s['ppm'], s['y'] - (sh - s['h']) * s['ppm'])
    if v.get('keep') == 'right':  # one half mirrored: both sides alike, and the lone tow-hook cap goes
        c = v['origin_px']
        out[:, :c] = out[:, c:2 * c][:, ::-1]
    return Image.fromarray(np.clip(out + .5, 0, 255).astype(np.uint8))


def outside(bg):
    """Background joined to the image border, spread run by run along rows and columns until nothing changes."""
    seen = np.zeros_like(bg)
    seen[0], seen[-1], seen[:, 0], seen[:, -1] = bg[0], bg[-1], bg[:, 0], bg[:, -1]
    h, w = bg.shape
    runs = [np.cumsum(~bg, axis=1) + np.arange(h)[:, None] * (w + 1), np.cumsum(~bg, axis=0) + np.arange(w)[None] * (h + 1)]
    while True:
        before = seen.sum()
        for ids in runs:
            seen = (np.bincount(ids.ravel(), weights=seen.ravel()) > 0)[ids] & bg
        if seen.sum() == before:
            return seen


def silhouette(im):
    a = np.asarray(im, int)
    m = ~outside((a.min(2) >= 238) & (np.ptp(a, axis=2) <= 7))
    n = m.copy()  # drop specks: a kept pixel has its four neighbours
    n[1:-1, 1:-1] &= m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
    return n


def run(here, src, spec, views, ticks):
    """Writes here/views/*.png, *-mask.png, sheet.png and report.json. ticks: [(height, label)] drawn on the sheet."""
    out = here / 'views'
    out.mkdir(parents=True, exist_ok=True)
    report, tiles = {'spec': spec, 'frames': {}}, []
    nose, tail = spec['wheelbase'] + spec['front_overhang'], -spec['rear_overhang']
    for name, v in views.items():
        v = {**frame_of(name, spec), **v}
        report['frames'][name] = {k: v[k] for k in ('width_px', 'origin_px', 'sign')}
        im = normalise(np.asarray(Image.open(src / f'{name}.png').convert('RGB'), float), v)
        im.save(out / f'{name}.png')
        m = silhouette(im)
        Image.fromarray(m.astype(np.uint8) * 255).save(out / f'{name}-mask.png')
        r, c = np.where(m.sum(1) > 3)[0], np.where(m.sum(0) > 3)[0]
        report[name] = dict(size_m=[round((c[-1] + 1 - c[0]) / PPM, 3), round((GROUND - r[0]) / PPM, 3)],
                            bottom_m=round((GROUND - r[-1] - 1) / PPM, 3))
        t = im.copy()
        d = ImageDraw.Draw(t)
        X = lambda u: v['origin_px'] + v['sign'] * u * PPM
        for h, label in ticks:
            y = GROUND - h * PPM
            d.line((0, y, t.width, y), fill=(90, 130, 255))
            d.text((4, y - 11), label, fill=(20, 50, 190))
        a, b = (X(nose), X(tail)) if name == 'side' else (X(-spec['width'] / 2), X(spec['width'] / 2))
        d.rectangle((a, GROUND - spec['height'] * PPM, b, GROUND), outline=(230, 0, 0), width=2)
        R = spec['tyre_radius'] * PPM
        for f in (0, spec['wheelbase']) if name == 'side' else ():
            d.ellipse((X(f) - R, GROUND - 2 * R, X(f) + R, GROUND), outline=(230, 0, 0), width=2)
        tiles.append(t)
    w = max(tiles[0].width, tiles[1].width + tiles[2].width)
    sheet = Image.new('RGB', (w, 1400), 'white')
    sheet.paste(tiles[0], ((w - tiles[0].width) // 2, 0))
    sheet.paste(tiles[1], (0, 700))
    sheet.paste(tiles[2], (tiles[1].width, 700))
    sheet.save(out / 'sheet.png')
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in views}))
