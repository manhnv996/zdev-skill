"""Re-encode a GLB's PNG textures as JPEG (core glTF, no extension) to cut download size; geometry and nodes untouched.

  python jpeg_textures.py <in.glb> <out.glb> [--quality 90] [--paint R,G,B]
Every bufferView keeps its bytes except the image ones; the binary chunk is repacked with 4-byte alignment.
--paint recolours the body paint of the base colour texture to the concept's paint colour (ZPS-3D washes pale paints
out to near grey or near white): light, low-chroma texels take that colour, scaled by their brightness relative to the
paint's own brightness (the most common brightness among those texels, so mid-grey fill elsewhere cannot drag it), so a
typical body texel becomes exactly the concept colour and shading survives. Dark trim,
glass, coloured lights and texels clearly brighter than the paint (white lamps) keep theirs. One main paint only.
"""
import argparse
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def ramp(x, lo, hi):
    return np.clip((x - lo) / (hi - lo), 0, 1)


def repaint(image: Image.Image, paint: list[float]) -> Image.Image:
    c = np.asarray(image, np.float32)
    luma = c @ LUMA
    chroma = np.abs(c - luma[..., None]).max(axis=2)
    pale = luma[(luma > 100) & (chroma < 30)]  # the washed-out paint and other light, colourless texels
    counts, edges = np.histogram(pale, bins=64, range=(100, 256))
    median = float((edges[counts.argmax()] + edges[counts.argmax() + 1]) / 2)  # brightness of the paint (mode)
    high = float(np.percentile(pale[np.abs(pale - median) < 25], 90))
    p = np.array(paint, np.float32)
    target = p * (luma / median)[..., None]
    weight = ramp(luma, 100, 130) * (1 - ramp(chroma, 30, 45)) * (1 - ramp(luma, high + 4, high + 14))
    return Image.fromarray(np.clip(c + weight[..., None] * (target - c), 0, 255).round().astype(np.uint8))

parser = argparse.ArgumentParser()
parser.add_argument('input', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--quality', type=int, default=90)
parser.add_argument('--paint', type=lambda s: [float(v) for v in s.split(',')], help='R,G,B of the body paint in the concept')
args = parser.parse_args()

data = args.input.read_bytes()
n = struct.unpack_from('<I', data, 12)[0]
doc = json.loads(data[20:20 + n])
binary = data[28 + n:]
base_colour = {doc['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
               for m in doc.get('materials', []) if 'baseColorTexture' in m.get('pbrMetallicRoughness', {})}

replace = {}
for index, image in enumerate(doc.get('images', [])):
    if image.get('mimeType', 'image/png') != 'image/png' or 'bufferView' not in image:
        continue
    v = doc['bufferViews'][image['bufferView']]
    raw = binary[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
    buf = io.BytesIO()
    pixels = Image.open(io.BytesIO(raw)).convert('RGB')
    if args.paint and index in base_colour:
        pixels = repaint(pixels, args.paint)
    pixels.save(buf, 'JPEG', quality=args.quality, optimize=True)
    replace[image['bufferView']] = buf.getvalue()
    image['mimeType'] = 'image/jpeg'

blob = bytearray()
for i, v in enumerate(doc['bufferViews']):
    chunk = replace.get(i) or binary[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
    blob.extend(b'\x00' * ((-len(blob)) % 4))
    v['byteOffset'] = len(blob)
    v['byteLength'] = len(chunk)
    blob.extend(chunk)
blob.extend(b'\x00' * ((-len(blob)) % 4))
doc['buffers'][0]['byteLength'] = len(blob)
encoded = json.dumps(doc, separators=(',', ':')).encode()
encoded += b' ' * ((-len(encoded)) % 4)
args.output.write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(encoded) + 8 + len(blob))
                        + struct.pack('<I4s', len(encoded), b'JSON') + encoded + struct.pack('<I4s', len(blob), b'BIN\x00') + blob)
print(f'{args.input.name}: {len(data)} -> {args.output.stat().st_size} bytes ({len(replace)} texture(s) as JPEG q{args.quality}'
      + (f', paint {args.paint}' if args.paint else '') + ')')
