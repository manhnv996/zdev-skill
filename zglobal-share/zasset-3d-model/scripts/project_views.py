"""Re-texture a raw ZPS-3D MultiView mesh from its own input views (replaces ZPS-3D's base colour texture).

  python project_views.py <raw.glb> <mv-dir> <out.glb> [--min-facing 0.2] [--fill zps|spread] [--paint R,G,B]
<mv-dir> holds the RGBA front/left/back/right.png sent to ZPS-3D (mv_views.py output). ZPS-3D repaints the
texture itself: details come out smeared, pale paints wash out and it invents things (a red light bar across the EX2
tailgate). The views are the approved art, so every texel takes its colour from the views that see it:
  * raw mesh frame: Y up, front +Z, car's left +X (ZPS-3D MultiView output). Front view: image x = X; back: -X;
    left (camera on +X): -Z; right: +Z. Each view is fitted to the mesh by matching the mesh's projected bounding box to
    the object's alpha box (length dots ignored).
  * weight per view = ((n . view - f) / (0.8 - f))^2 with f = --min-facing (default 0.2, the approved EX2; 0.35 skips
    more grazing angles), only where the texel is visible in that view (depth buffer) and inside
    the alpha mask eroded by 4 px (no background at silhouettes); views are blended by weight.
  * texels no view sees well (roof, bonnet top, underside): --fill zps (default, the approved EX2 of 2026-11-02) keeps
    ZPS-3D's colour after an affine colour map fitted on the texels the views cover; --fill spread diffuses the projected
    vertex colours along mesh edges instead (for remeshed bodies whose ZPS colours are washed out).
  * the result is grown 8 px into the UV padding so mipmaps do not pull seam colours in.
  * --paint R,G,B evens out the paint before projecting: the image model draws each view a little lighter or darker (the
    EX2 front came out near white), so in every view the light, low-chroma pixels take the concept paint colour scaled
    by their brightness against that view's own paint brightness; white lamps (brighter than the paint) keep theirs.
Only the base colour image changes; geometry, UVs and the rest of the file are untouched.
"""
import io
import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

parser = argparse.ArgumentParser()
parser.add_argument('src', type=Path)
parser.add_argument('mv', type=Path)
parser.add_argument('dst', type=Path)
parser.add_argument('--min-facing', type=float, default=0.2)
parser.add_argument('--fill', choices=['zps', 'spread'], default='zps')
parser.add_argument('--paint', type=lambda s: [float(v) for v in s.split(',')])
args = parser.parse_args()
src, mv, dst, min_facing = args.src, args.mv, args.dst, args.min_facing
LUMA = np.array([0.299, 0.587, 0.114])


def repaint(rgb, mask, paint):
    """Light, low-chroma pixels inside `mask` take `paint`, scaled by brightness against this image's paint brightness."""
    luma = rgb @ LUMA
    chroma = np.abs(rgb - luma[..., None]).max(axis=-1)
    pale = luma[mask & (luma > 100) & (chroma < 30)]
    counts, edges = np.histogram(pale, bins=64, range=(100, 256))
    level = (edges[counts.argmax()] + edges[counts.argmax() + 1]) / 2
    high = np.percentile(pale[np.abs(pale - level) < 25], 90)
    ramp = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1)
    w = mask * ramp(luma, 100, 130) * (1 - ramp(chroma, 30, 45)) * (1 - ramp(luma, high + 4, high + 14))
    target = np.array(paint) * (luma / level)[..., None]
    return np.clip(rgb + w[..., None] * (target - rgb), 0, 255)
data = src.read_bytes()
n = struct.unpack_from('<I', data, 12)[0]
doc = json.loads(data[20:20 + n])
binary = data[28 + n:]


def acc(i):
    a = doc['accessors'][i]
    v = doc['bufferViews'][a['bufferView']]
    dt = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
    w = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[a['type']]
    return np.frombuffer(binary, dt, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w).astype(np.float64)


prim = doc['meshes'][0]['primitives'][0]
P, N, UV = acc(prim['attributes']['POSITION']), acc(prim['attributes']['NORMAL']), acc(prim['attributes']['TEXCOORD_0'])
T = acc(prim['indices']).reshape(-1, 3).astype(np.int64)
image_index = doc['textures'][doc['materials'][prim['material']]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
bv = doc['bufferViews'][doc['images'][image_index]['bufferView']]
original = np.asarray(Image.open(io.BytesIO(binary[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB'), np.float64)
size = original.shape[0]


def raster(tri2d):
    """Yield (triangle index, pixel rows, pixel cols, barycentric weights) for pixel centres inside each 2D triangle."""
    for t, (a, b, c) in enumerate(tri2d):
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int)
        x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12:
            continue
        w0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
        w1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if inside.any():
            yield t, (ys[inside] - 0.5).astype(int), (xs[inside] - 0.5).astype(int), np.stack([w0[inside], w1[inside], w2[inside]], 1)


# Texels: 3D point, normal and source triangle/barycentrics of every texel covered by a triangle in UV space.
rows, cols, pts, nors, tri_of, bary = [], [], [], [], [], []
for t, r, c, w in raster(UV[T] * size):
    ok = (r >= 0) & (r < size) & (c >= 0) & (c < size)
    rows.append(r[ok]); cols.append(c[ok])
    pts.append(w[ok] @ P[T[t]]); nors.append(w[ok] @ N[T[t]])
    tri_of.append(np.full(ok.sum(), t)); bary.append(w[ok])
rows, cols, pts, nors, tri_of, bary = map(np.concatenate, (rows, cols, pts, nors, tri_of, bary))
nors /= np.maximum(np.linalg.norm(nors, axis=1, keepdims=True), 1e-12)

VIEWS = {  # name: (towards-camera direction, image x axis as a function of the point)
    'front': (np.array([0, 0, 1.0]), lambda p: p[..., 0]),
    'back': (np.array([0, 0, -1.0]), lambda p: -p[..., 0]),
    'left': (np.array([1.0, 0, 0]), lambda p: -p[..., 2]),
    'right': (np.array([-1.0, 0, 0]), lambda p: p[..., 2]),
}
acc_rgb = np.zeros((len(pts), 3))
acc_w = np.zeros(len(pts))
vacc_rgb = np.zeros((len(P), 3))  # the same projection per vertex, to fill what no view sees
vacc_w = np.zeros(len(P))
Nv = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
face_n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
for name, (d, ux) in VIEWS.items():
    rgba = np.asarray(Image.open(mv / f'{name}.png').convert('RGBA'), np.float64)
    alpha = rgba[..., 3] > 0
    alpha[:, ~(alpha.sum(axis=0) > 4)] = False  # drop the 2x2 length dots
    if args.paint:
        rgba[..., :3] = repaint(rgba[..., :3], alpha, args.paint)
    ys, xs = np.nonzero(alpha)
    ix0, ix1, iy0, iy1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    eroded = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9))) > 0
    u, v = ux(P), P[:, 1]
    to_px = lambda uu, vv: (ix0 + (uu - u.min()) / np.ptp(u) * (ix1 - ix0), iy1 - (vv - v.min()) / np.ptp(v) * (iy1 - iy0))
    px, py = to_px(u, v)
    depth = P @ d
    zbuf = np.full(alpha.shape, -np.inf)
    facing = np.nonzero(face_n @ d > 0)[0]
    for t, r, c, w in raster(np.stack([px, py], -1)[T[facing]]):
        ok = (r >= 0) & (r < zbuf.shape[0]) & (c >= 0) & (c < zbuf.shape[1])
        z = w[ok] @ depth[T[facing[t]]]
        np.maximum.at(zbuf, (r[ok], c[ok]), z)
    qx, qy = to_px(ux(pts), pts[:, 1])
    ci, ri = np.clip(qx.astype(int), 0, alpha.shape[1] - 1), np.clip(qy.astype(int), 0, alpha.shape[0] - 1)
    seen = (pts @ d >= zbuf[ri, ci] - 0.01) & eroded[ri, ci]
    w = np.clip((nors @ d - min_facing) / (0.8 - min_facing), 0, 1) ** 2 * seen
    acc_rgb += w[:, None] * rgba[ri, ci, :3]
    acc_w += w
    vx, vy = to_px(ux(P), P[:, 1])
    vc, vr = np.clip(vx.astype(int), 0, alpha.shape[1] - 1), np.clip(vy.astype(int), 0, alpha.shape[0] - 1)
    vw = np.clip((Nv @ d - min_facing) / (0.8 - min_facing), 0, 1) ** 2 * ((P @ d >= zbuf[vr, vc] - 0.01) & eroded[vr, vc])
    vacc_rgb += vw[:, None] * rgba[vr, vc, :3]
    vacc_w += vw
    print(f'{name}: {int((w > 0).sum())} texels')

proj = acc_rgb / np.maximum(acc_w, 1e-9)[:, None]
blend = np.clip(acc_w / 0.25, 0, 1)
full = blend >= 1
# Vertex colours where the views see well, diffused along mesh edges into the rest (positions welded first, so UV seams
# do not cut the surface apart).
key = np.unique(np.round(P, 5), axis=0, return_inverse=True)[1].reshape(-1)
known = np.zeros(key.max() + 1, bool)
colour = np.zeros((key.max() + 1, 3))
seen_v = vacc_w >= 0.25
np.add.at(colour, key[seen_v], vacc_rgb[seen_v] / vacc_w[seen_v, None])
count = np.bincount(key[seen_v], minlength=len(colour))
known[count > 0] = True
colour[known] /= count[known, None]
edges = np.unique(np.sort(np.concatenate([key[T[:, [0, 1]]], key[T[:, [1, 2]]], key[T[:, [2, 0]]]]), axis=1), axis=0)
for _ in range(400):
    if known.all():
        break
    a, b = edges[:, 0], edges[:, 1]
    gather = np.zeros_like(colour)
    hits = np.zeros(len(colour))
    for s, o in ((a, b), (b, a)):
        m = known[o] & ~known[s]
        np.add.at(gather, s[m], colour[o[m]])
        np.add.at(hits, s[m], 1)
    new = hits > 0
    colour[new] = gather[new] / hits[new, None]
    known |= new
colour[~known] = colour[known].mean(axis=0)
fill = np.einsum('nk,nkc->nc', bary, colour[key[T[tri_of]]])
out = np.zeros((size, size, 3))
covered = np.zeros((size, size), bool)
if args.fill == 'zps':
    X = np.c_[original[rows, cols][full], np.ones(full.sum())]
    colour_map, *_ = np.linalg.lstsq(X, proj[full], rcond=None)  # ZPS colour -> projected paint, for the unseen texels
    out = np.clip(np.c_[original.reshape(-1, 3), np.ones(size * size)] @ colour_map, 0, 255).reshape(size, size, 3)
    fill = out[rows, cols]
    covered[:] = True
out[rows, cols] = (1 - blend[:, None]) * fill + blend[:, None] * proj
covered[rows, cols] = True
for _ in range(8):  # grow into the UV padding
    acc = np.zeros_like(out)
    hit = np.zeros((size, size))
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        acc += np.roll(np.roll(out * covered[..., None], dy, 0), dx, 1)
        hit += np.roll(np.roll(covered, dy, 0), dx, 1)
    grow = ~covered & (hit > 0)
    out[grow] = acc[grow] / hit[grow, None]
    covered |= grow
out[~covered] = out[covered].mean(axis=0)
buf = io.BytesIO()
Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(buf, 'PNG')
replace = {doc['images'][image_index]['bufferView']: buf.getvalue()}
blob = bytearray()
for i, view in enumerate(doc['bufferViews']):
    chunk = replace.get(i) or binary[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']]
    blob.extend(b'\x00' * ((-len(blob)) % 4))
    view['byteOffset'] = len(blob)
    view['byteLength'] = len(chunk)
    blob.extend(chunk)
blob.extend(b'\x00' * ((-len(blob)) % 4))
doc['buffers'][0]['byteLength'] = len(blob)
encoded = json.dumps(doc, separators=(',', ':')).encode()
encoded += b' ' * ((-len(encoded)) % 4)
dst.write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(encoded) + 8 + len(blob))
                + struct.pack('<I4s', len(encoded), b'JSON') + encoded + struct.pack('<I4s', len(blob), b'BIN\x00') + blob)
print(f'{src.name}: {len(rows)} texels, {int(full.sum())} fully from the views, {int((blend > 0).sum())} partly -> {dst}')
