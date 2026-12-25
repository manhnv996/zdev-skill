#!/usr/bin/env python3
"""
cocos_plist_to_godot.py
Convert TexturePacker plist (format 2) + PNG → Godot SpriteFrames .tres

ALL frames are extracted to individual PNGs in an "extracted/" subfolder.
Rotated frames (rotated=true) are extracted with 90° CCW rotation applied.
The .tres references only ExtResource (no AtlasTexture sub_resources).

Usage:
    python3 cocos_plist_to_godot.py <plist_path> --output <tres_path> --godot-root <root>

Example:
    python3 cocos_plist_to_godot.py \
        client-cocos/res/texture/spritesheets/feature_the_flash.plist \
        --output client/assets/texture/spritesheets/feature_the_flash.tres \
        --godot-root /Volumes/MinhTrung/proj/game-client-1-1/client
"""

import sys
import re
import xml.etree.ElementTree as ET
from pathlib import Path
import argparse

try:
    from PIL import Image
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False


def parse_rect(s: str) -> tuple:
    """Parse {{x,y},{w,h}} → (x, y, w, h)"""
    nums = re.findall(r'-?\d+', s)
    return int(nums[0]), int(nums[1]), int(nums[2]), int(nums[3])


def parse_size(s: str) -> tuple:
    """Parse {w,h} → (w, h)"""
    nums = re.findall(r'-?\d+', s)
    return int(nums[0]), int(nums[1])


def plist_to_dict(element) -> dict:
    """Recursively convert plist XML dict to Python dict"""
    result = {}
    children = list(element)
    i = 0
    while i < len(children):
        key = children[i].text
        val_el = children[i + 1]
        if val_el.tag == 'dict':
            result[key] = plist_to_dict(val_el)
        elif val_el.tag == 'string':
            result[key] = val_el.text or ''
        elif val_el.tag == 'integer':
            result[key] = int(val_el.text)
        elif val_el.tag == 'real':
            result[key] = float(val_el.text)
        elif val_el.tag == 'true':
            result[key] = True
        elif val_el.tag == 'false':
            result[key] = False
        elif val_el.tag == 'array':
            result[key] = [plist_to_dict(c) if c.tag == 'dict' else c.text for c in val_el]
        i += 2
    return result


def extract_frame(atlas_img, x: int, y: int, w: int, h: int, out_path: Path, rotate: bool = False):
    """
    Crop region from atlas. If rotate=True, apply 90° CCW to undo TexturePacker CW rotation.
    """
    region = atlas_img.crop((x, y, x + w, y + h))
    if rotate:
        region = region.transpose(Image.Transpose.ROTATE_90)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    region.save(str(out_path))


def convert(plist_path: str, output_path: str = None, godot_root: str = None, rotate_all: bool = False):
    tree = ET.parse(plist_path)
    root = tree.getroot().find('dict')
    data = plist_to_dict(root)

    frames_data = data['frames']
    meta = data['metadata']
    texture_file = meta.get('textureFileName') or meta.get('realTextureFileName', '')
    atlas_w, atlas_h = parse_size(meta.get('size', '{0,0}'))

    frame_names = sorted(frames_data.keys())

    print(f"Texture: {texture_file} ({atlas_w}x{atlas_h})")
    print(f"Frames: {len(frame_names)}")

    if not HAS_PILLOW:
        print("⚠ Pillow not installed — cannot extract frames.")
        print("  Install with: pip3 install Pillow")
        return

    atlas_png_path = Path(plist_path).parent / texture_file
    if not atlas_png_path.exists():
        # Fallback: plist stem matches png filename
        fallback = Path(plist_path).with_suffix(".png")
        if fallback.exists():
            print(f"⚠ Atlas PNG '{texture_file}' missing, falling back to {fallback.name}")
            atlas_png_path = fallback
    if not atlas_png_path.exists():
        print(f"⚠ Atlas PNG not found: {atlas_png_path}")
        return

    atlas_img = Image.open(str(atlas_png_path))

    # Output dir: "extracted/" subfolder next to .tres
    if output_path:
        extracted_dir = Path(output_path).parent / "extracted"
    else:
        extracted_dir = Path(plist_path).parent / "extracted"

    regions = []

    for fname in frame_names:
        f = frames_data[fname]
        rect_str = f.get('frame') or f.get('textureRect')
        x, y, w, h = parse_rect(rect_str)
        rotated = f.get('rotated', f.get('textureRotated', False))

        safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', Path(fname).stem)
        safe_id = f"f{len(regions)}_{safe_name}"

        out_png = extracted_dir / f"{safe_name}.png"
        # Rotated frames: TexturePacker stores H×W in atlas (swapped), plist {w,h} are swapped too
        # Must crop with swapped dims then rotate 90° CCW to restore original orientation
        if rotated:
            extract_frame(atlas_img, x, y, h, w, out_png, rotate=True)
        else:
            extract_frame(atlas_img, x, y, w, h, out_png, rotate=rotate_all)

        tag = "ROTATED" if rotated else "      "
        crop_w, crop_h = (h, w) if rotated else (w, h)
        out_w, out_h = (w, h) if rotated else (w, h)
        rot_marker = " [swap+CCW]" if rotated else ""
        print(f"  ✓ {tag}  {fname}: crop({crop_w}x{crop_h}){rot_marker} → {out_w}x{out_h} → extracted/{safe_name}.png")

        regions.append({
            'name': safe_id,
            'safe_name': safe_name,
            'rotated': rotated,
            'png': out_png,
        })

    # Build res:// paths
    if output_path and godot_root:
        tres_abs = Path(output_path).resolve()
        root_abs = Path(godot_root).resolve()
        tres_dir_rel = tres_abs.parent.relative_to(root_abs)
        extracted_res_dir = f"res://{tres_dir_rel.as_posix()}/extracted"
    else:
        extracted_res_dir = "res://extracted"

    # load_steps = N ext_resources + 1 (SpriteFrames itself)
    load_steps = len(regions) + 1

    lines = []
    lines.append(f'[gd_resource type="SpriteFrames" load_steps={load_steps} format=3]')
    lines.append('')

    for r in regions:
        png_name = r['png'].name
        lines.append(f'[ext_resource type="Texture2D" path="{extracted_res_dir}/{png_name}" id="{r["name"]}"]')

    lines.append('')
    lines.append('[resource]')
    lines.append('animations = [{')

    frame_entries = [f'{{"duration": 1.0, "texture": ExtResource("{r["name"]}")}}' for r in regions]
    lines.append(f'"frames": [{", ".join(frame_entries)}],')
    lines.append('"loop": true,')
    lines.append('"name": &"default",')
    lines.append('"speed": 5.0')
    lines.append('}]')

    tres_content = '\n'.join(lines)

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_text(tres_content)
        print(f"\n✅ Written to: {output_path}")
        print(f"✅ Extracted {len(regions)} frames → {extracted_dir}/")
    else:
        print('\n--- Generated .tres ---')
        print(tres_content)


def main():
    parser = argparse.ArgumentParser(description='Convert Cocos plist to Godot SpriteFrames .tres')
    parser.add_argument('plist', help='Path to .plist file')
    parser.add_argument('--output', '-o', help='Output .tres path (default: print to stdout)')
    parser.add_argument('--godot-root', '-r', help='Godot project root (for correct res:// path)', default=None)
    parser.add_argument('--rotate-all', action='store_true', help='Apply CCW rotation to ALL frames (not just rotated=true)')
    args = parser.parse_args()
    convert(args.plist, args.output, args.godot_root, args.rotate_all)


if __name__ == '__main__':
    main()
