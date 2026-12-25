#!/usr/bin/env python3
"""
cocos_plist_atlas.py
Sprite-sheet (TexturePacker plist format 2 + PNG) → individual extracted PNGs.

Cocos UI nodes reference an atlas frame via FileData:
    {"Type": "PlistSubImage", "Path": "<frame>.png", "Plist": "<dir>/<atlas>.plist"}

Godot has no Cocos-style plist atlas; UI sprites need a real Texture2D. So Step 04
(port_res_for_json.py) extracts EVERY frame of a referenced atlas into a per-atlas
folder, and Step 05 (cocos_ui_to_tscn.py) points each sprite at its extracted PNG.

Both steps must agree on where a frame lands. `extracted_assets_relpath()` is the
single source of truth for that mapping, used by both.

CRITICAL — rotated frames: TexturePacker rotates a frame 90° CW to pack it tighter.
When rotated=true the plist {w,h} are already swapped (H,W of the original), so we
crop with swapped dims then rotate 90° CCW to restore the original orientation.

Frame extraction requires Pillow (`py -3 -m pip install Pillow`).
"""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    from PIL import Image
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False


# ── Path helpers (shared by Step 04 + Step 05 — must stay in sync) ─────────────

def _norm(p: str) -> str:
    """Strip leading slash and a leading 'res/' segment."""
    p = p.lstrip('/')
    if p.startswith('res/'):
        p = p[len('res/'):]
    return p


def safe_stem(frame_name: str) -> str:
    """Sanitize a frame name to a filesystem-safe stem (drops dir + extension)."""
    return re.sub(r'[^a-zA-Z0-9_]', '_', Path(frame_name).stem)


def extracted_dir_relpath(plist_rel: str) -> str:
    """assets-relative folder holding an atlas's extracted frames: {plist_dir}/{stem}."""
    p = Path(_norm(plist_rel))
    parent = p.parent.as_posix()
    return f'{parent}/{p.stem}' if parent and parent != '.' else p.stem


def extracted_assets_relpath(plist_rel: str, frame_name: str) -> str:
    """assets-relative path of one extracted frame PNG: {plist_dir}/{stem}/{safe}.png."""
    return f'{extracted_dir_relpath(plist_rel)}/{safe_stem(frame_name)}.png'


# ── plist parsing (TexturePacker format 2) ────────────────────────────────────

def _parse_rect(s: str) -> tuple:
    """Parse {{x,y},{w,h}} → (x, y, w, h)."""
    nums = re.findall(r'-?\d+', s)
    return int(nums[0]), int(nums[1]), int(nums[2]), int(nums[3])


def _plist_to_dict(element) -> dict:
    """Recursively convert a plist XML <dict> to a Python dict."""
    result = {}
    children = list(element)
    i = 0
    while i < len(children):
        key = children[i].text
        val = children[i + 1]
        if val.tag == 'dict':
            result[key] = _plist_to_dict(val)
        elif val.tag == 'string':
            result[key] = val.text or ''
        elif val.tag == 'true':
            result[key] = True
        elif val.tag == 'false':
            result[key] = False
        elif val.tag in ('integer', 'real'):
            result[key] = val.text
        i += 2
    return result


def iter_frames(plist_path) -> list:
    """Return [{name, x, y, w, h, rotated}] for every frame in the plist."""
    root = ET.parse(str(plist_path)).getroot().find('dict')
    data = _plist_to_dict(root)
    frames = data.get('frames', {})
    out = []
    for name, f in frames.items():
        rect = f.get('frame') or f.get('textureRect')
        if not rect:
            continue
        x, y, w, h = _parse_rect(rect)
        rotated = bool(f.get('rotated', f.get('textureRotated', False)))
        out.append({'name': name, 'x': x, 'y': y, 'w': w, 'h': h, 'rotated': rotated})
    return out


# ── extraction ────────────────────────────────────────────────────────────────

def _atlas_png_for(plist_path: Path) -> Path | None:
    """Locate the atlas PNG for a plist: <stem>.png sibling (TexturePacker convention)."""
    png = plist_path.with_suffix('.png')
    return png if png.exists() else None


def extract_atlas(plist_path, out_dir) -> list:
    """Extract every frame of an atlas into out_dir as individual PNGs.

    Returns the list of written Path objects. Returns [] if the atlas PNG is
    missing. Raises RuntimeError if Pillow is unavailable.
    """
    plist_path, out_dir = Path(plist_path), Path(out_dir)
    if not HAS_PILLOW:
        raise RuntimeError(
            'Pillow required to extract sprite-sheet frames. '
            'Install with: py -3 -m pip install Pillow')
    png_path = _atlas_png_for(plist_path)
    if png_path is None:
        return []
    atlas_img = Image.open(str(png_path))
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for fr in iter_frames(plist_path):
        x, y, w, h = fr['x'], fr['y'], fr['w'], fr['h']
        if fr['rotated']:
            # plist {w,h} are swapped (H,W of original): crop swapped, then 90° CCW.
            region = atlas_img.crop((x, y, x + h, y + w))
            region = region.transpose(Image.Transpose.ROTATE_90)
        else:
            region = atlas_img.crop((x, y, x + w, y + h))
        dst = out_dir / f'{safe_stem(fr["name"])}.png'
        region.save(str(dst))
        written.append(dst)
    return written
