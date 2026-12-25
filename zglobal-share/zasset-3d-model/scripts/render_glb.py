"""Offline inspection render of a GLB (node transforms applied, base colour texture sampled per face). No browser.

  python render_glb.py <model.glb> <out.png>
Four panels, the model's front on +Z: front three-quarter, left side (front to the right), top (front down), rear
three-quarter. Painter's algorithm with flat Lambert shading: enough to check orientation, proportions, symmetry,
stray fragments and texture colour. Cheap on RAM (one numpy pass), unlike a headless browser.
"""
import io
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

path, out = Path(sys.argv[1]), Path(sys.argv[2])
data = path.read_bytes()
n = struct.unpack_from('<I', data, 12)[0]
doc = json.loads(data[20:20 + n])
binary = data[28 + n:]


def accessor(i):
    a = doc['accessors'][i]
    v = doc['bufferViews'][a['bufferView']]
    dtype = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
    width = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[a['type']]
    return np.frombuffer(binary, dtype=dtype, count=a['count'] * width, offset=v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, width)


textures = {}
for ti, t in enumerate(doc.get('textures', [])):
    view = doc['bufferViews'][doc['images'][t['source']]['bufferView']]
    raw = binary[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']]
    textures[ti] = np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'), np.float32)


def material_colour(mi, uv, tris):
    m = doc['materials'][mi].get('pbrMetallicRoughness', {})
    if 'baseColorTexture' in m and uv is not None:
        tex = textures[m['baseColorTexture']['index']]
        h, w = tex.shape[:2]
        c = uv[tris].mean(axis=1)
        return tex[np.clip((c[:, 1] * h).astype(int), 0, h - 1), np.clip((c[:, 0] * w).astype(int), 0, w - 1)]
    f = np.array(m.get('baseColorFactor', [0.8, 0.8, 0.8, 1])[:3])
    return np.tile((f ** (1 / 2.2)) * 255, (len(tris), 1))


def matrix(node):
    if 'matrix' in node:
        return np.array(node['matrix'], float).reshape(4, 4).T
    t = np.eye(4)
    if 'translation' in node:
        t[:3, 3] = node['translation']
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    r = np.eye(4)
    r[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                 [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                 [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    s = np.diag(node.get('scale', [1, 1, 1]) + [1])
    return t @ r @ s


world_tris, colours = [], []


def walk(index, parent):
    node = doc['nodes'][index]
    m = parent @ matrix(node)
    if 'mesh' in node:
        for p in doc['meshes'][node['mesh']]['primitives']:
            pos = accessor(p['attributes']['POSITION']).astype(float)
            pos = (np.c_[pos, np.ones(len(pos))] @ m.T)[:, :3]
            tris = accessor(p['indices']).reshape(-1, 3)
            uv = accessor(p['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in p['attributes'] else None
            world_tris.append(pos[tris])
            colours.append(material_colour(p['material'], uv, tris))
    for c in node.get('children', []):
        walk(c, m)


for root in doc['scenes'][doc.get('scene', 0)]['nodes']:
    walk(root, np.eye(4))
T = np.concatenate(world_tris)
C = np.concatenate(colours)
centre = (T.reshape(-1, 3).max(0) + T.reshape(-1, 3).min(0)) / 2
light = np.array([0.4, 0.8, 0.45]) / np.linalg.norm([0.4, 0.8, 0.45])


def panel(yaw, pitch, size=420):
    y, p = np.radians(yaw), np.radians(pitch)
    ry = np.array([[np.cos(y), 0, -np.sin(y)], [0, 1, 0], [np.sin(y), 0, np.cos(y)]])
    rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    R = rx @ ry
    v = (T - centre) @ R.T
    normal = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    shade = 0.45 + 0.55 * np.abs(normal @ light)
    order = np.argsort(v[:, :, 2].mean(1))
    span = np.abs(v[:, :, :2]).max() * 1.1
    img = Image.new('RGB', (size, size), (205, 215, 222))
    d = ImageDraw.Draw(img)
    for i in order:
        pts = [(size / 2 + x / span * size / 2, size / 2 - yv / span * size / 2) for x, yv in v[i, :, :2]]
        d.polygon(pts, fill=tuple(int(c) for c in np.clip(C[i] * shade[i], 0, 255)))
    return img


views = [panel(-35, 20), panel(-90, 0), panel(0, 90), panel(145, 20)]
sheet = Image.new('RGB', (840, 840))
for k, im in enumerate(views):
    sheet.paste(im, ((k % 2) * 420, (k // 2) * 420))
sheet.save(out)
print('saved', out)
