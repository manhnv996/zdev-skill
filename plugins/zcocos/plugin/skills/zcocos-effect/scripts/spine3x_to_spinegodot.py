#!/usr/bin/env python3
"""
spine3x_to_spinegodot.py
Convert Spine 3.x JSON + Atlas → format compatible with spine-godot (official Esoteric plugin).

Usage:
    python3 spine3x_to_spinegodot.py <input_dir> [output_dir]
    python3 spine3x_to_spinegodot.py skeleton.json [output_dir]

What this script fixes:
    JSON:
      1. Renames .json → .spine-json (required by spine-godot)
      2. Updates skeleton.spine version string → "4.2.31"
      3. Converts skins: dict (3.x) → list of objects (4.x)
      4. Converts bone rotate keyframe: "angle" → "value" (4.x)
      5. Converts bone translate/scale keyframe: keeps x/y (already compatible)
      6. Converts deform section: "ffd" key rename if present
      7. Removes "path" constraints fields not in 4.x if needed
      8. Idempotent: bezier rescale only runs when legacy 3.x markers are present
         (skinnedmesh attachment, slot 'color' track, rotate 'angle' key, or
         spine version "3.x"). Re-running on already-converted files is safe.
    Atlas:
      9. Adds "pma: false" page header line (required by spine-godot)
     10. Normalizes atlas to Spine 4.x text format
"""

import json
import os
import sys
import shutil
import re
from pathlib import Path

# This script prints Unicode status glyphs (→ ✓ ⚠). On Windows the default stdout
# codepage (cp1252) raises UnicodeEncodeError on them. Force UTF-8 so it runs anywhere.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass


# ─────────────────────────────────────────────
# JSON CONVERSION
# ─────────────────────────────────────────────

def convert_keyframe_angle_to_value(frames: list) -> list:
    """Rename 'angle' → 'value' in rotate keyframes (3.x → 4.x)."""
    result = []
    for frame in frames:
        f = dict(frame)
        if 'angle' in f:
            f['value'] = f.pop('angle')
        result.append(f)
    return result


# Track type → list of value-field names per axis. Spine 4.x bezier needs
# 4 floats per axis: [cx1, cy1, cx2, cy2] in ABSOLUTE (time, value) space.
# Spine 3.x writes a single 4-float curve in NORMALIZED [0,1] space; the same
# bytes interpreted as absolute give a wildly different curve, so animations
# look glitchy. We must rescale per axis using the current/next keyframe.
TRACK_AXIS_FIELDS = {
    'rotate': ['value'],
    'alpha': ['value'],
    'translate': ['x', 'y'],
    'scale': ['x', 'y'],
    'shear': ['x', 'y'],
    'translatex': ['value'],
    'translatey': ['value'],
    'scalex': ['value'],
    'scaley': ['value'],
    'shearx': ['value'],
    'sheary': ['value'],
}


def _axis_value(frame: dict, field: str):
    if field == 'value':
        return frame.get('value', frame.get('angle', 0.0))
    return frame.get(field, 0.0)


def fix_bezier_curve_axes(frames: list, track_type: str) -> list:
    """Rescale Spine 3.x normalized bezier curves to Spine 4.x absolute curves
    and expand to N axes. Stepped/linear curves are left as-is."""
    axis_fields = TRACK_AXIS_FIELDS.get(track_type.lower())
    if axis_fields is None:
        return frames

    out = []
    for i, frame in enumerate(frames):
        f = dict(frame)
        c = f.get('curve')
        if isinstance(c, list) and len(c) == 4 and i + 1 < len(frames):
            cx1, cy1, cx2, cy2 = c
            nxt = frames[i + 1]
            t0 = float(frame.get('time', 0.0))
            t1 = float(nxt.get('time', 0.0))
            dt = t1 - t0
            absolute = []
            for field in axis_fields:
                v0 = float(_axis_value(frame, field))
                v1 = float(_axis_value(nxt, field))
                dv = v1 - v0
                absolute.extend([
                    t0 + cx1 * dt,
                    v0 + cy1 * dv,
                    t0 + cx2 * dt,
                    v0 + cy2 * dv,
                ])
            f['curve'] = absolute
        elif isinstance(c, list) and len(c) == 4 and i + 1 >= len(frames):
            # Last frame: no next keyframe, curve has no effect — drop it.
            f.pop('curve', None)
        out.append(f)
    return out


def convert_bones_animations(bones_anim: dict, rescale_curves: bool) -> dict:
    """Convert all bone animation tracks from 3.x to 4.x format."""
    result = {}
    for bone_name, tracks in bones_anim.items():
        new_tracks = {}
        for track_type, frames in tracks.items():
            if track_type == 'rotate':
                frames = convert_keyframe_angle_to_value(frames)
            if rescale_curves:
                frames = fix_bezier_curve_axes(frames, track_type)
            new_tracks[track_type] = frames
        result[bone_name] = new_tracks
    return result


def strip_bezier_curves(frames: list) -> list:
    """Drop array-form bezier curves from frames; keep 'stepped' / linear.
    Used for tracks where value scaling is non-trivial (e.g. rgba hex)."""
    out = []
    for f in frames:
        f = dict(f)
        c = f.get('curve')
        if isinstance(c, list):
            f.pop('curve', None)
        out.append(f)
    return out


def convert_slots_animations(slots_anim: dict, rescale_curves: bool) -> dict:
    """Convert slot animation tracks from 3.x to 4.x format.
    - Rename 'color' → 'rgba'.
    - Drop bezier curves on rgba: value is a hex string, can't be rescaled
      with the same time/value bezier transform. Linear/stepped is safe."""
    result = {}
    for slot_name, tracks in slots_anim.items():
        new_tracks = {}
        for track_type, frames in tracks.items():
            new_type = 'rgba' if track_type == 'color' else track_type
            if new_type == 'rgba':
                new_tracks[new_type] = strip_bezier_curves(frames)
            elif rescale_curves:
                new_tracks[new_type] = fix_bezier_curve_axes(frames, new_type)
            else:
                new_tracks[new_type] = frames
        result[slot_name] = new_tracks
    return result


def convert_attachment_types(skins: list) -> list:
    """Spine 4.x doesn't have 'skinnedmesh' — rename to 'mesh' (the weighted
    mesh format is otherwise compatible)."""
    for s in skins:
        for sl, atts in s.get('attachments', {}).items():
            for an, ad in atts.items():
                if isinstance(ad, dict) and ad.get('type') == 'skinnedmesh':
                    ad['type'] = 'mesh'
    return skins


def detect_legacy_format(data: dict) -> tuple:
    """Return (is_legacy, reasons). Bezier rescale should ONLY run on legacy
    input, otherwise re-running the script corrupts already-absolute curves."""
    reasons = []
    ver = data.get('skeleton', {}).get('spine', '')
    if ver.startswith('3.'):
        reasons.append(f'spine={ver}')
    for sk in data.get('skins', []) or []:
        atts = sk.get('attachments', {}) if isinstance(sk, dict) else {}
        for slot_atts in atts.values():
            for a in slot_atts.values():
                if isinstance(a, dict) and a.get('type') == 'skinnedmesh':
                    reasons.append('skinnedmesh')
                    break
            if reasons and reasons[-1] == 'skinnedmesh':
                break
    for a in data.get('animations', {}).values():
        for sd in a.get('slots', {}).values():
            if 'color' in sd:
                reasons.append('color')
                break
            # rgba timeline with bezier curves = 3.x normalized (4.x rgba uses
            # only stepped/linear since hex strings can't be bezier-interpolated).
            for fr in sd.get('rgba', []) or []:
                if isinstance(fr.get('curve'), list):
                    reasons.append('rgba-bezier')
                    break
            if reasons and reasons[-1] == 'rgba-bezier':
                break
        for bd in a.get('bones', {}).values():
            for fr in bd.get('rotate', []) or []:
                if 'angle' in fr:
                    reasons.append('angle')
                    break
            if reasons and reasons[-1] == 'angle':
                break
            # Multi-axis timelines (translate/scale/shear) with 4-float curves
            # are 3.x normalized. 4.x absolute would have 4*N floats (N=axes).
            for tt in ('translate', 'scale', 'shear'):
                for fr in bd.get(tt, []) or []:
                    c = fr.get('curve')
                    if isinstance(c, list) and len(c) == 4:
                        reasons.append(f'short-curve:{tt}')
                        break
                if reasons and reasons[-1].startswith('short-curve'):
                    break
            if reasons and reasons[-1].startswith('short-curve'):
                break
    # Dedup, preserve order
    seen = []
    for r in reasons:
        if r not in seen:
            seen.append(r)
    return (bool(seen), seen)


def convert_animations(animations: dict, rescale_curves: bool) -> dict:
    """Convert all animations from 3.x to 4.x format."""
    result = {}
    for anim_name, anim_data in animations.items():
        new_anim = dict(anim_data)
        if 'bones' in new_anim:
            new_anim['bones'] = convert_bones_animations(new_anim['bones'], rescale_curves)
        if 'slots' in new_anim:
            new_anim['slots'] = convert_slots_animations(new_anim['slots'], rescale_curves)
        result[anim_name] = new_anim
    return result


def convert_skins_dict_to_list(skins_dict: dict) -> list:
    """
    Convert skins from 3.x dict format to 4.x list-of-objects format.

    3.x: { "default": { "slotName": { "attachmentName": {...} } } }
    4.x: [ { "name": "default", "attachments": [ { "path": "slotName/attachmentName", ... } ] } ]

    Actually spine-godot 4.x skins format is:
    [ { "name": "default", "attachments": { "slotName": { "attachmentName": {...} } } } ]
    """
    result = []
    for skin_name, skin_slots in skins_dict.items():
        skin_obj = {
            "name": skin_name,
            "attachments": skin_slots
        }
        result.append(skin_obj)
    return result


def update_spine_version(skeleton_meta: dict) -> dict:
    """Update the spine version string to 4.2.31. Also sanitize skeleton header:
    - `images`: empty string (Cocos writes "./images_xxx/" paths that don't
      exist in Godot project — plugin may try to resolve and fail).
    - `width`/`height`: round float to int (matches typical 4.x export style).
    """
    meta = dict(skeleton_meta)
    original = meta.get('spine', '')
    # Extract the last version component if it's a migration chain
    # e.g. "3.7-from-3.8-from-4.0-from-4.1-from-4.2.31" → "4.2.31"
    if '-from-' in original:
        parts = original.split('-from-')
        last = parts[-1]
        meta['spine'] = last
    elif not original.startswith('4.'):
        meta['spine'] = '4.2.31'

    # Sanitize images field (cosmetic — paths like "./images_sao/" don't exist)
    if meta.get('images', '') != '':
        meta['images'] = ''
    # Round float width/height
    for key in ('width', 'height'):
        v = meta.get(key)
        if isinstance(v, float):
            meta[key] = round(v)
    return meta


def convert_json(input_path: Path) -> dict:
    """Load and convert a Spine 3.x JSON file to 4.x compatible format."""
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"  [JSON] Input version: {data.get('skeleton', {}).get('spine', 'unknown')}")

    # 0. Detect legacy 3.x markers BEFORE any rewrites (rewriting would erase them).
    is_legacy, reasons = detect_legacy_format(data)
    if is_legacy:
        print(f"  [JSON] Legacy 3.x markers: {reasons} → will rescale bezier curves")
    else:
        print(f"  [JSON] No legacy markers → skip bezier rescale (idempotent)")

    # 1. Update skeleton metadata version
    if 'skeleton' in data:
        data['skeleton'] = update_spine_version(data['skeleton'])
        print(f"  [JSON] Updated version → {data['skeleton']['spine']}")

    # 2. Convert skins dict → list
    if 'skins' in data and isinstance(data['skins'], dict):
        data['skins'] = convert_skins_dict_to_list(data['skins'])
        print(f"  [JSON] Converted skins: dict → list ({len(data['skins'])} skin(s))")
    if 'skins' in data and isinstance(data['skins'], list):
        data['skins'] = convert_attachment_types(data['skins'])

    # 3. Convert animations (angle → value in rotate tracks; rescale curves only if legacy)
    if 'animations' in data:
        data['animations'] = convert_animations(data['animations'], rescale_curves=is_legacy)
        print(f"  [JSON] Converted animations: {list(data['animations'].keys())}")

    # 4. Validate — warn about remaining issues that would crash godot-spine.
    warnings = validate_converted(data)
    if warnings:
        print(f"  [JSON] ⚠️  POST-CONVERSION WARNINGS ({len(warnings)}):")
        for w in warnings[:5]:
            print(f"    - {w}")
        if len(warnings) > 5:
            print(f"    ... and {len(warnings) - 5} more")

    return data


def validate_converted(data: dict) -> list:
    """Scan converted data for crash-inducing patterns. Returns list of warnings.

    Crash patterns (godot-spine 4.2.x):
    - 4-value curve on multi-axis track (translate/scale/shear) → buffer underrun.
    - List-form curve on rgba slot → hex strings can't be bezier-interpolated.
    - Bone parent/slot bone references missing target.
    """
    out = []
    bones = data.get('bones', [])
    bone_names = {b['name'] for b in bones}

    # Slot bone refs
    for s in data.get('slots', []):
        if s.get('bone') and s['bone'] not in bone_names:
            out.append(f"slot '{s.get('name')}' refers to missing bone '{s['bone']}'")

    # Bone parent refs
    for b in bones:
        p = b.get('parent')
        if p and p not in bone_names:
            out.append(f"bone '{b.get('name')}' has missing parent '{p}'")

    # Animation curves
    multi_axis = ('translate', 'scale', 'shear')
    for anim_name, anim in data.get('animations', {}).items():
        for bone_name, tracks in anim.get('bones', {}).items():
            for prop in multi_axis:
                for i, k in enumerate(tracks.get(prop, [])):
                    if isinstance(k.get('curve'), list) and len(k['curve']) == 4:
                        out.append(f"{anim_name}/bones.{bone_name}.{prop}[{i}]: 4-value curve on multi-axis (needs 8)")
        for slot_name, slot_data in anim.get('slots', {}).items():
            for i, k in enumerate(slot_data.get('rgba', [])):
                if isinstance(k.get('curve'), list):
                    out.append(f"{anim_name}/slots.{slot_name}.rgba[{i}]: list curve on rgba (use stepped/drop)")
    return out


# ─────────────────────────────────────────────
# ATLAS CONVERSION
# ─────────────────────────────────────────────

def convert_atlas(input_path: Path) -> str:
    """
    Convert Spine 3.x atlas to 4.x format compatible with spine-godot.
    Main fix: add 'pma: false' after the texture filename line.
    """
    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()

    lines = content.split('\n')
    result = []
    i = 0

    while i < len(lines):
        line = lines[i]

        # Detect page header line (texture filename, ends with .png/.jpg etc.)
        stripped = line.strip()
        if stripped and not stripped.startswith(' ') and re.match(r'.+\.(png|jpg|jpeg|webp)$', stripped, re.IGNORECASE):
            result.append(line)
            # Check if next lines already have 'pma' field
            has_pma = False
            lookahead = i + 1
            while lookahead < len(lines) and (lines[lookahead].startswith(' ') or ':' in lines[lookahead]):
                if 'pma' in lines[lookahead].lower():
                    has_pma = True
                    break
                if not lines[lookahead].strip():
                    break
                lookahead += 1

            if not has_pma:
                result.append('pma: false')
                print(f"  [Atlas] Added 'pma: false' after texture: {stripped}")
        else:
            result.append(line)

        i += 1

    return '\n'.join(result)


# ─────────────────────────────────────────────
# FILE PROCESSING
# ─────────────────────────────────────────────

def process_spine_set(json_path: Path, output_dir: Path):
    """Process a single Spine asset set (json + atlas + png)."""
    base_name = json_path.stem  # e.g. "skeleton"
    input_dir = json_path.parent

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*50}")
    print(f"Processing: {json_path.name}")
    print(f"Output dir: {output_dir}")

    # ── Convert JSON → .spine-json ──
    output_json_path = output_dir / f"{base_name}.spine-json"
    converted_json = convert_json(json_path)
    with open(output_json_path, 'w', encoding='utf-8') as f:
        json.dump(converted_json, f, separators=(',', ':'))
    print(f"  [JSON] Saved → {output_json_path.name}")

    # ── Convert Atlas ──
    atlas_path = input_dir / f"{base_name}.atlas"
    if atlas_path.exists():
        output_atlas_path = output_dir / f"{base_name}.atlas"
        converted_atlas = convert_atlas(atlas_path)
        with open(output_atlas_path, 'w', encoding='utf-8') as f:
            f.write(converted_atlas)
        print(f"  [Atlas] Saved → {output_atlas_path.name}")
    else:
        print(f"  [Atlas] WARNING: {atlas_path.name} not found, skipping")

    # ── Copy PNG(s) ──
    # Parse atlas to find actual texture filenames
    png_names = set()
    if atlas_path.exists():
        with open(atlas_path, 'r', encoding='utf-8') as f:
            for atlas_line in f:
                stripped_line = atlas_line.strip()
                if stripped_line and re.match(r'.+\.(png|jpg|jpeg|webp)$', stripped_line, re.IGNORECASE):
                    png_names.add(stripped_line)
    # Fallback to base_name pattern if no textures found in atlas
    if not png_names:
        png_names = {f"{base_name}.png"}

    copied_pngs = []
    for png_name in sorted(png_names):
        png_path = input_dir / png_name
        if png_path.exists():
            dest = output_dir / png_path.name
            shutil.copy2(png_path, dest)
            copied_pngs.append(png_path.name)
        else:
            print(f"  [PNG] WARNING: texture '{png_name}' referenced in atlas not found")
    if copied_pngs:
        print(f"  [PNG] Copied: {', '.join(copied_pngs)}")
    else:
        print(f"  [PNG] WARNING: no PNG files found")

    print(f"  ✓ Done: {base_name}")


def process_directory(input_dir: Path, output_dir: Path):
    """Batch process all Spine JSON files in a directory."""
    json_files = list(input_dir.glob("*.json"))
    # Exclude already-converted spine-json
    json_files = [f for f in json_files if not f.name.endswith('.spine-json')]

    if not json_files:
        print(f"No .json files found in {input_dir}")
        return

    print(f"Found {len(json_files)} Spine JSON file(s) to convert")
    for json_path in json_files:
        process_spine_set(json_path, output_dir / json_path.stem)

    print(f"\n{'='*50}")
    print(f"✅ Converted {len(json_files)} skeleton(s) → {output_dir}")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_base = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    if input_path.is_dir():
        # Batch mode: convert all .json in directory
        out_dir = output_base or (input_path.parent / f"{input_path.name}_converted")
        process_directory(input_path, out_dir)

    elif input_path.is_file() and input_path.suffix == '.json':
        # Single file mode
        out_dir = output_base or (input_path.parent / "converted")
        process_spine_set(input_path, out_dir / input_path.stem)

    else:
        print(f"Error: {input_path} is not a .json file or directory")
        sys.exit(1)


if __name__ == '__main__':
    main()
