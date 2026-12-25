"""Lay a model over its normalised views: same orthographic camera, same ruler.

  python check.py <work folder> [model.glb] [out.png]
Per view: concept, model, outline (red = concept only, blue = model only), and the 3/4 view beside its concept. Wheels, mirrors
and what stands on the roof are not scored. A high score only means the outline fits; judge parts, lamps and glass by eye.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from views import GROUND, HEIGHT_PX, PPM


def load(path):
    """Triangles in place and their linear colours."""
    b = Path(path).read_bytes()
    n = struct.unpack_from('<I', b, 12)[0]
    d, raw = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i):
        a = d['accessors'][i]
        v = d['bufferViews'][a['bufferView']]
        k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        t = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']])
        step = v.get('byteStride') or t.itemsize * k
        return np.ndarray((a['count'], k), t, raw, v.get('byteOffset', 0) + a.get('byteOffset', 0), (step, t.itemsize))
    tri, col = [], []
    for i, node in enumerate(d['nodes']):
        if 'mesh' not in node:
            continue
        move, k = np.zeros(3), i                        # wheels hang under their steering pivots
        while k is not None:
            move = move + d['nodes'][k].get('translation', [0, 0, 0])
            k = next((j for j, n in enumerate(d['nodes']) if k in n.get('children', [])), None)
        for p in d['meshes'][node['mesh']]['primitives']:
            v, t = acc(p['attributes']['POSITION']) + move, acc(p['indices']).reshape(-1, 3)
            if 'COLOR_0' in p['attributes']:
                c = acc(p['attributes']['COLOR_0'])[t][:, :, :3].mean(1)
            else:
                c = np.tile(d['materials'][p['material']]['pbrMetallicRoughness'].get('baseColorFactor', [.8, .8, .8])[:3], (len(t), 1))
            tri.append(v[t]), col.append(c)
    return np.concatenate(tri), np.concatenate(col)


def splat(tri, col, azimuth, elevation, size, centre, at, scale, distance=None, shade=True):
    """Dense point splat with a depth sort. The point `centre` (x, h, f) lands on pixel `at`; distance=None: no perspective."""
    tri, col = tri.astype(np.float32), col.astype(np.float32)
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    nrm = np.cross(e1, e2)
    area = np.linalg.norm(nrm, axis=1) + 1e-12
    count = np.maximum(1, np.ceil(area / 2 * (scale * 1.2) ** 2)).astype(int)
    idx = np.repeat(np.arange(len(tri)), count)
    rng = np.random.default_rng(1)
    a, b = rng.random(len(idx), np.float32), rng.random(len(idx), np.float32)
    flip = a + b > 1
    a[flip], b[flip] = 1 - a[flip], 1 - b[flip]
    p = tri[idx, 0] + a[:, None] * e1[idx] + b[:, None] * e2[idx]
    az, el = np.radians(azimuth), np.radians(elevation)
    back = np.array([np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)])
    right = np.array([np.cos(az), 0, -np.sin(az)])
    up = np.cross(back, right)
    q = p - centre
    z = q @ back
    k = scale * (1 if distance is None else distance / (distance - z))
    X, Y = np.floor(at[0] + (q @ right) * k).astype(int), np.floor(at[1] - (q @ up) * k).astype(int)
    N = nrm[idx] / area[idx, None]
    N *= np.where((N @ back) < 0, -1, 1)[:, None]
    light = back * .55 + up * .75 + right * -.25
    s = (.45 + .6 * np.clip(N @ (light / np.linalg.norm(light)), 0, 1))[:, None] if shade else 1
    c = np.clip(col[idx] * s, 0, 1)
    c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255
    # nearest point per pixel first, then each pixel takes the nearest of its 3 x 3 neighbours: no pinholes
    o = np.argsort(z)
    o = o[(X[o] >= 0) & (X[o] < size[0]) & (Y[o] >= 0) & (Y[o] < size[1])]
    depth = np.full((size[1] + 2, size[0] + 2), -1e9, np.float32)
    pix = np.full((size[1] + 2, size[0] + 2, 3), 255, np.uint8)
    depth[Y[o] + 1, X[o] + 1], pix[Y[o] + 1, X[o] + 1] = z[o], c[o].astype(np.uint8)
    best = depth[1:-1, 1:-1].copy()
    out = pix[1:-1, 1:-1].copy()
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            dd = depth[dy:dy + size[1], dx:dx + size[0]]
            near = dd > best + .04  # clearly in front: the pixel itself was a gap
            best[near], out[near] = dd[near], pix[dy:dy + size[1], dx:dx + size[0]][near]
    return Image.fromarray(out)


AZIMUTH = dict(side=90, front=0, rear=180)


def compare(path, views, shrink=2):
    """Per view: overlap of the outlines (1 = the same), the model's picture and both outlines."""
    report = json.loads((views / 'report.json').read_text(encoding='utf-8'))
    spec, tri, col = report['spec'], *load(path)
    ppm, ground, H = PPM / shrink, GROUND / shrink, HEIGHT_PX // shrink
    h, out = ((ground - np.arange(H)) / ppm)[:, None], {}
    for name, az in AZIMUTH.items():
        fr = report['frames'][name]
        o = fr['origin_px'] / shrink
        m = (np.asarray(Image.open(views / f'{name}-mask.png')) > 0)[::shrink, ::shrink]
        across = np.arange(m.shape[1])[None]
        keep = np.broadcast_to((h < spec['height'] - .065) & (h > spec['clearance'] + .04), m.shape).copy()
        if name == 'side':
            for ax in (0, spec['wheelbase']):
                keep &= np.hypot((o - across) / ppm - ax, h - spec['tyre_radius']) > spec['tyre_radius'] + .17
        else:
            u = np.abs(across - o) / ppm
            low, high = spec.get('mirror_zone', (.98, 1.27))             # heights where the mirrors stick out: not compared
            keep &= (h > 2 * spec['tyre_radius'] * .55) & ((u < .8 * spec['width'] / 2) | (h < low) | (h > high))
        im = splat(tri, col, az, 0, (m.shape[1], H), np.zeros(3), (o, ground), ppm)
        s = np.asarray(im).min(2) < 250
        line = np.full(m.shape + (3,), 255, np.uint8)
        line[m & s], line[m & ~s], line[s & ~m] = (60, 64, 70), (225, 40, 40), (40, 110, 230)
        out[name] = round(float((m & s & keep).sum() / ((m | s) & keep).sum()), 4), im, Image.fromarray(line)
    return out, spec


def main():
    work = Path(sys.argv[1]).resolve()
    path = Path(sys.argv[2]) if len(sys.argv) > 2 else next((work / 'model').glob('*.glb'))
    out, spec = compare(path, work / 'views')
    w = max(v[1].width for v in out.values())
    H = HEIGHT_PX // 2
    sheet = Image.new('RGB', (3 * w, 4 * H + 60), 'white')
    d = ImageDraw.Draw(sheet)
    for k, (name, (score, im, line)) in enumerate(out.items()):
        concept = Image.open(work / f'views/{name}.png').resize(im.size, Image.LANCZOS)
        for q, t in enumerate((concept, im, line)):
            sheet.paste(t, (q * w, k * H))
        d.text((2 * w + 8, k * H + 6), f'{name}: outline {score}', fill='black', font_size=14)
    tri, col = load(path)
    mid = spec['wheelbase'] / 2 + (spec['front_overhang'] - spec['rear_overhang']) / 2
    for q, (az, el) in enumerate(((-48, 16), (-138, 16), (48, 40))):
        sheet.paste(splat(tri, col, az, el, (w, H + 60), np.array([0, spec['height'] * .46, mid]), (w / 2, H / 2 + 30), .8 * w / spec['length'], 9.), (q * w, 3 * H))
    target = sys.argv[3] if len(sys.argv) > 3 else work / 'review/check.png'
    Path(target).parent.mkdir(exist_ok=True)
    sheet.save(target)
    print(json.dumps({k: v[0] for k, v in out.items()}))


if __name__ == '__main__':
    main()
