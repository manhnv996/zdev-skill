"""Bring a raw ZPS-3D GLB to real size: metres, pivot at the bottom centre, front on +Z, optional symmetry straightening.

  python normalize_glb.py <raw.glb> <out.glb> (--height H | --footprint W,D | --size W,H,D) [--yaw DEG] [--symmetry] [--max-stretch 0.4]
ZPS-3D returns one node without transform, the mesh inside a ~1 unit cube, Y up, the `front` view facing +Z.
--yaw       turn about Y first when the front is not on +Z (look at render_glb.py: front three-quarter is panel 1).
--symmetry  for left-right symmetric objects: fit the centre line of the mid-height band and turn it onto Z. MultiView
            meshes keep a yaw of a degree or two that otherwise reads as one side bulging (cars: a fender sticking out).
--height    uniform scale to this height (props whose exact footprint does not matter).
--footprint scale width (X) and depth (Z) to the real footprint, height by their geometric mean so the stylised
            silhouette keeps its look (gameplay objects: collision, parking, grid cells). Usual choice.
--size      per-axis scale to width, height and depth, when all three must be exact.
--footprint and --size fail when the axes need scales more than --max-stretch apart (default 40%): stylised toy-like
bodies differ 15-30% from real proportions, but views at different scales show up as 50%+ (a car built as wide as long
needed 158%). Regenerate those instead of squashing them.
Only POSITION and NORMAL change; the report goes to asset.extras.normalize and stdout.
"""
import argparse
import json
import struct
from pathlib import Path

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument('input', type=Path)
parser.add_argument('output', type=Path)
size = parser.add_mutually_exclusive_group(required=True)
size.add_argument('--height', type=float)
size.add_argument('--footprint', type=lambda s: [float(v) for v in s.split(',')], help='W,D in metres')
size.add_argument('--size', type=lambda s: [float(v) for v in s.split(',')], help='W,H,D in metres')
parser.add_argument('--yaw', type=float, default=0.0)
parser.add_argument('--symmetry', action='store_true')
parser.add_argument('--max-stretch', type=float, default=0.4)
args = parser.parse_args()

data = args.input.read_bytes()
n = struct.unpack_from('<I', data, 12)[0]
doc = json.loads(data[20:20 + n])
binary = bytearray(data[28 + n:])


def array(index):
    acc = doc['accessors'][index]
    view = doc['bufferViews'][acc['bufferView']]
    assert acc['componentType'] == 5126 and acc['type'] == 'VEC3' and 'byteStride' not in view
    return np.ndarray((acc['count'], 3), dtype='<f4', buffer=binary, offset=view.get('byteOffset', 0) + acc.get('byteOffset', 0))


def turn(deg):
    a = np.radians(deg)
    return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])


positions = sorted({p['attributes']['POSITION'] for m in doc['meshes'] for p in m['primitives']})
normals = sorted({p['attributes']['NORMAL'] for m in doc['meshes'] for p in m['primitives'] if 'NORMAL' in p['attributes']})
points = np.concatenate([array(i).copy() for i in positions])
rotation = turn(args.yaw)
rotated = points @ rotation.T
symmetry_yaw = 0.0
if args.symmetry:
    for _ in range(3):
        y0, y1 = np.percentile(rotated[:, 1], [35, 65])
        band = rotated[(rotated[:, 1] > y0) & (rotated[:, 1] < y1)]
        edges = np.linspace(band[:, 2].min(), band[:, 2].max(), 13)
        slices = [band[(band[:, 2] >= a) & (band[:, 2] < b)] for a, b in zip(edges[:-1], edges[1:])]
        centres = np.array([(s[:, 2].mean(), (s[:, 0].max() + s[:, 0].min()) / 2) for s in slices if len(s) > 20])
        yaw = np.arctan(np.polyfit(centres[:, 0], centres[:, 1], 1)[0])
        rotation = np.array([[np.cos(yaw), 0, -np.sin(yaw)], [0, 1, 0], [np.sin(yaw), 0, np.cos(yaw)]]) @ rotation
        rotated = points @ rotation.T
        symmetry_yaw += float(np.degrees(yaw))
lo, hi = rotated.min(axis=0), rotated.max(axis=0)
extent = hi - lo
if args.height:
    scale = np.full(3, args.height / extent[1])
else:
    if args.footprint:
        sx, sz = args.footprint[0] / extent[0], args.footprint[1] / extent[2]
        scale = np.array([sx, np.sqrt(sx * sz), sz])
    else:
        scale = np.array(args.size) / extent
    spread = scale.max() / scale.min() - 1
    if spread > args.max_stretch:
        raise SystemExit(f'axes need scales {np.round(scale, 3).tolist()} ({spread:.0%} apart > {args.max_stretch:.0%}): '
                         'the mesh proportions are off, fix the views and regenerate (or raise --max-stretch knowingly)')
origin = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
for index in positions:
    array(index)[:] = ((array(index).copy() @ rotation.T) - origin) * scale
    doc['accessors'][index]['min'] = array(index).min(axis=0).astype(float).tolist()
    doc['accessors'][index]['max'] = array(index).max(axis=0).astype(float).tolist()
for index in normals:
    result = (array(index).copy() @ rotation.T) / scale
    array(index)[:] = result / np.maximum(np.linalg.norm(result, axis=1, keepdims=True), 1e-12)
report = {'sizeMetres': np.round(extent * scale, 4).tolist(), 'axisScale': np.round(scale, 4).tolist(),
          'yawDeg': args.yaw, 'symmetryYawDeg': round(symmetry_yaw, 2), 'pivot': 'bottom centre', 'front': '+Z'}
doc.setdefault('asset', {}).setdefault('extras', {})['normalize'] = report
encoded = json.dumps(doc, separators=(',', ':')).encode()
encoded += b' ' * ((-len(encoded)) % 4)
binary += b'\x00' * ((-len(binary)) % 4)
args.output.write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(encoded) + 8 + len(binary))
                        + struct.pack('<I4s', len(encoded), b'JSON') + encoded + struct.pack('<I4s', len(binary), b'BIN\x00') + binary)
print(json.dumps(report))
