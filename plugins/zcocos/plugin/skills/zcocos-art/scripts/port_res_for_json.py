#!/usr/bin/env python3
"""Scan a Cocos UI JSON and port its relative resources to Godot client/assets/."""
import json
import re
import shutil
import argparse
from dataclasses import dataclass, field
from pathlib import Path

import cocos_plist_atlas as atlas


def _norm(p: str) -> str:
    """Strip leading slash and a leading 'res/' segment."""
    p = p.lstrip('/')
    if p.startswith('res/'):
        p = p[len('res/'):]
    return p


@dataclass
class Refs:
    images: set = field(default_factory=set)
    fonts: set = field(default_factory=set)
    plists: set = field(default_factory=set)
    scene_deps: set = field(default_factory=set)
    # atlas plist (normalized rel) → set of referenced frame names
    plist_frames: dict = field(default_factory=dict)


_IMG_FIELDS = ('FileData', 'NormalFileData', 'PressedFileData', 'DisabledFileData',
               'ImageFileData')  # ImageFileData = ccui.LoadingBar fill texture


def _iter_nodes(data: dict):
    root = data.get('Content', {}).get('Content', {}).get('ObjectData')
    if root is None:
        root = data.get('ObjectData', data)
    stack = [root]
    while stack:
        n = stack.pop()
        if not isinstance(n, dict):
            continue
        yield n
        for c in (n.get('Children') or []):
            stack.append(c)


def collect_refs(data: dict) -> Refs:
    refs = Refs()
    for n in _iter_nodes(data):
        for f in _IMG_FIELDS:
            fd = n.get(f) or {}
            path = fd.get('Path')
            if not path:
                continue
            plist = fd.get('Plist')
            if plist:
                # Sprite-sheet sub-image: Path is a frame NAME inside the atlas.
                # Record (atlas → frame); the frame is extracted, not copied.
                refs.plist_frames.setdefault(_norm(plist), set()).add(path)
                continue
            p = _norm(path)
            if p.endswith('.json'):
                refs.scene_deps.add(p)
            elif p.endswith('.plist'):
                refs.plists.add(p)
            else:
                refs.images.add(p)
        # TTF via FontResource; BMFont (.fnt) via LabelBMFontFile_CNB.
        fp = (n.get('FontResource') or {}).get('Path') \
            or (n.get('LabelBMFontFile_CNB') or {}).get('Path')
        if fp:
            refs.fonts.add(_norm(fp))
    return refs


def detect_image_ext(src: Path, fallback: str) -> str:
    head = src.read_bytes()[:8]
    if head.startswith(b'\x89PNG'):
        return '.png'
    if head[:3] == b'\xff\xd8\xff':
        return '.jpg'
    return fallback.lower()


def _copy(src: Path, dst: Path) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copy2(src, dst)
    return dst


def parse_fnt_pages(fnt_path: Path) -> list:
    """Page texture filenames from a BMFont .fnt (text or XML)."""
    text = fnt_path.read_text(encoding='utf-8', errors='ignore')
    return re.findall(r'file="([^"]+)"', text)


def _fix_bmfont_color_flags(text: str) -> str:
    """Make a colored/outline-encoded AngelCode .fnt render correctly in Godot.

    These game fonts bake color + outline into the page's RGB and use the channel
    flags (alphaChnl=1 → alpha holds outline) so a Cocos shader can tint fill/outline
    separately. Godot has no such shader: it reads the channel encoding, flattens to a
    monochrome coverage mask, and tints with font_color → the baked color/outline is
    lost (renders as a flat silhouette). Rewriting the flags to plain color glyphs
    (chnl=15, channels = 'one') makes Godot render the page's RGB as-is. No-op for
    normal monochrome fonts (alphaChnl≠1)."""
    if 'alphaChnl=1' not in text:
        return text
    text = re.sub(r'alphaChnl=\d+ redChnl=\d+ greenChnl=\d+ blueChnl=\d+',
                  'alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4', text)
    text = re.sub(r'(\s)chnl=\d+', r'\g<1>chnl=15', text)
    return text


def port_font(rel: str, cocos_root, godot_root):
    """Port a font ref. ttf → copy (lowercase ext). fnt → copy fnt (with color-flag
    fix) + page textures."""
    cocos_root, godot_root = Path(cocos_root), Path(godot_root)
    src = cocos_root / 'res' / rel
    if not src.exists():
        return []
    if rel.lower().endswith('.fnt'):
        fnt_dst = _copy(src, godot_root / 'assets' / rel)
        fixed = _fix_bmfont_color_flags(fnt_dst.read_text(encoding='utf-8', errors='ignore'))
        fnt_dst.write_text(fixed, encoding='utf-8')
        out = [fnt_dst]
        rel_dir = rel.rsplit('/', 1)[0] if '/' in rel else ''
        for page in parse_fnt_pages(src):
            page_rel = f'{rel_dir}/{page}' if rel_dir else page
            psrc = cocos_root / 'res' / page_rel
            if psrc.exists():
                out.append(_copy(psrc, godot_root / 'assets' / page_rel))
        return out
    base, _, ext = rel.rpartition('.')
    out_rel = f'{base}.{ext.lower()}'
    return [_copy(src, godot_root / 'assets' / out_rel)]


def port_image(rel: str, cocos_root, godot_root):
    """Copy res/{rel} → assets/{rel}, fixing extension to the real image format."""
    src = Path(cocos_root) / 'res' / rel
    if not src.exists():
        return None
    base, _, ext = rel.rpartition('.')
    real_ext = detect_image_ext(src, f'.{ext}')
    out_rel = f'{base}{real_ext}'
    return _copy(src, Path(godot_root) / 'assets' / out_rel)


def port_plist(rel: str, cocos_root, godot_root):
    """Copy a sprite-sheet .plist plus its sibling .png."""
    cocos_root, godot_root = Path(cocos_root), Path(godot_root)
    src = cocos_root / 'res' / rel
    out = []
    if src.exists():
        out.append(_copy(src, godot_root / 'assets' / rel))
    png_rel = rel.rsplit('.', 1)[0] + '.png'
    png_src = cocos_root / 'res' / png_rel
    if png_src.exists():
        out.append(_copy(png_src, godot_root / 'assets' / png_rel))
    return out


def port_plist_atlas(plist_rel: str, cocos_root, godot_root):
    """Extract EVERY frame of a referenced sprite-sheet atlas into
    assets/{plist_dir}/{stem}/. Returns the list of extracted PNG paths
    (empty if the atlas plist or its PNG is missing)."""
    cocos_root, godot_root = Path(cocos_root), Path(godot_root)
    plist_src = cocos_root / 'res' / plist_rel
    if not plist_src.exists():
        return []
    out_dir = godot_root / 'assets' / atlas.extracted_dir_relpath(plist_rel)
    return atlas.extract_atlas(plist_src, out_dir)


def _as_assets_rel(p: Path, godot_root: Path) -> str:
    return p.relative_to(godot_root).as_posix()


def port_all(json_path: str, cocos_root, godot_root) -> dict:
    cocos_root, godot_root = Path(cocos_root), Path(godot_root)
    with open(json_path, encoding='utf-8') as f:
        data = json.load(f)
    refs = collect_refs(data)
    manifest = {"images": [], "fonts": [], "plists": [],
                "scene_deps": sorted(refs.scene_deps), "missing": []}
    for rel in sorted(refs.images):
        dst = port_image(rel, cocos_root, godot_root)
        (manifest["images"].append(_as_assets_rel(dst, godot_root))
         if dst else manifest["missing"].append(rel))
    for rel in sorted(refs.fonts):
        outs = port_font(rel, cocos_root, godot_root)
        if outs:
            manifest["fonts"].extend(_as_assets_rel(o, godot_root) for o in outs)
        else:
            manifest["missing"].append(rel)
    for rel in sorted(refs.plists):
        outs = port_plist(rel, cocos_root, godot_root)
        if outs:
            manifest["plists"].extend(_as_assets_rel(o, godot_root) for o in outs)
        else:
            manifest["missing"].append(rel)
    for plist_rel in sorted(refs.plist_frames):
        outs = port_plist_atlas(plist_rel, cocos_root, godot_root)
        if outs:
            manifest["plists"].extend(_as_assets_rel(o, godot_root) for o in outs)
        else:
            manifest["missing"].append(plist_rel)
    for k in ("images", "fonts", "plists"):
        manifest[k] = list(dict.fromkeys(manifest[k]))
    return manifest


def main():
    parser = argparse.ArgumentParser(
        description='Port a Cocos UI JSON\'s relative resources to Godot assets/')
    parser.add_argument('json', help='Path to Cocos .json file')
    parser.add_argument('--cocos-root', required=True, help='Cocos project root (contains res/)')
    parser.add_argument('--godot-root', required=True, help='Godot client/ root (contains assets/)')
    args = parser.parse_args()
    manifest = port_all(args.json, args.cocos_root, args.godot_root)
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
