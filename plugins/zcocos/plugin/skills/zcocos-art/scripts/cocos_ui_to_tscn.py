#!/usr/bin/env python3
"""
cocos_ui_to_tscn.py
Convert CocosStudio UI JSON → Godot 4 .tscn

## CocosStudio Coordinate System (source of truth)
  - Origin:   bottom-left corner of PARENT node
  - Y-axis:   UP  (positive = upward)
  - Position: location of node's AnchorPoint, relative to parent bottom-left
  - AnchorPoint: (0..1, 0..1) normalized ratio of node size
                 default = (0.0, 0.0) when field is missing = bottom-left of node
  - Scale:    applied from AnchorPoint (pivot)
  - Rotation: degrees, stored in RotationSkewX/Y

## Godot Coordinate System (target)
  - Origin:   top-left corner of PARENT node
  - Y-axis:   DOWN (positive = downward)
  - position: top-left corner of node, in parent-local space

## Conversion Formula (layout_mode=0, free positioning)
  Given:
    cocos_x, cocos_y  = Cocos position (anchor point location from parent bottom-left)
    ax, ay            = AnchorPoint (0..1)
    size_x, size_y    = node size
    parent_h          = parent height

  Step 1 — find anchor point in Godot space (from parent top-left, Y-down):
    ap_x = cocos_x
    ap_y = parent_h - cocos_y

  Step 2 — find node top-left from anchor point:
    godot_x = ap_x - ax * size_x
    godot_y = ap_y - (1.0 - ay) * size_y

## Scene type detection
  data["Type"] == "Scene" → full-screen layer (PRESET_FULL_RECT)
  data["Type"] == "Node"  → reusable component (anchors_preset=0, size from design)

Usage:
    python3 cocos_ui_to_tscn.py <json_path> --output <tscn_path>

Example:
    python3 cocos_ui_to_tscn.py \\
        client-cocos/res/ui/table/node_card.json \\
        --output client/assets/ui/table/node_card.tscn
"""

import json
import math
import re
import argparse
from pathlib import Path

import cocos_plist_atlas as atlas


def tscn_str(s: str) -> str:
    """Quote a string for a .tscn value. Escapes backslash, quote and whitespace
    control chars, but keeps non-ASCII as LITERAL UTF-8. Godot .tscn is UTF-8 and
    does NOT decode \\uXXXX escapes — json.dumps' \\u escaping silently drops
    non-ASCII glyphs (e.g. 'Đập' → only 'p' renders)."""
    s = (s.replace('\\', '\\\\').replace('"', '\\"')
          .replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t'))
    return f'"{s}"'


def to_snake_case(name: str) -> str:
    """Convert PascalCase / camelCase / mixed names to snake_case."""
    # Insert underscore before uppercase letter preceded by lowercase or digit
    s = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name)
    # Insert underscore before uppercase letter followed by lowercase (e.g. XMLParser → XML_Parser)
    s = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', s)
    # Strip non-alphanumeric chars (replace with _)
    s = re.sub(r'[^a-zA-Z0-9]+', '_', s)
    # Collapse multiple underscores, strip leading/trailing
    s = re.sub(r'_+', '_', s).strip('_')
    return s.lower()


# ── Cocos ctype → Godot node type ────────────────────────────────────────────

CTYPE_MAP = {
    'SingleNodeObjectData':  'Control',
    'PanelObjectData':       'Panel',
    'ImageViewObjectData':   'NinePatchRect',   # ccui.ImageView is UI widget — supports setScale9Enabled
    'SpriteObjectData':      'TextureRect',     # cc.Sprite — basic 2D image
    'TextObjectData':        'Label',
    'TextBMFontObjectData':  'Label',     # bitmap font label (.fnt) — render w/o font, ok for layout
    'TextAtlasObjectData':   'Label',     # atlas font label — same fallback
    'ButtonObjectData':      'TextureButton',
    'TextFieldObjectData':   'LineEdit',
    'ScrollViewObjectData':  'ScrollContainer',
    'ListViewObjectData':    'ScrollContainer',     # ccui.ListView → ScrollContainer (clip + scroll)
    'LoadingBarObjectData':  'TextureProgressBar',  # ccui.LoadingBar = textured fill + direction
    'PageViewObjectData':    'Control',
    'ProjectNodeObjectData': 'Control',   # overridden to instanced scene
}

# Cocos BlendFunc GL constants → Godot CanvasItem blend mode
# Only the most common combos are mapped; rest are left as MIX.
BLEND_MODE_MAP = {
    (770, 771): 'mix',      # GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA → normal
    (1,   771): 'mix',      # GL_ONE, GL_ONE_MINUS_SRC_ALPHA → premul alpha
    (1,   1):   'add',      # GL_ONE, GL_ONE → additive
    (770, 1):   'add',      # GL_SRC_ALPHA, GL_ONE → additive
}


# ─────────────────────────────────────────────────────────────────────────────
# CocosMath — pure coordinate conversion helpers
# ─────────────────────────────────────────────────────────────────────────────

class CocosMath:
    """
    Stateless helpers for Cocos→Godot coordinate math.
    All methods are @staticmethod — no state, no side effects.
    """

    @staticmethod
    def anchor(node: dict) -> tuple[float, float]:
        """
        Read AnchorPoint from node dict.
        Missing ScaleX or ScaleY → defaults to 0.0 each (Cocos default = bottom-left).
        """
        ap = node.get('AnchorPoint', {})
        return float(ap.get('ScaleX', 0.0)), float(ap.get('ScaleY', 0.0))

    @staticmethod
    def size(node: dict) -> tuple[float, float]:
        """Read Size from node dict. Missing → (0.0, 0.0)."""
        s = node.get('Size', {})
        return float(s.get('X', 0.0)), float(s.get('Y', 0.0))

    @staticmethod
    def position(node: dict) -> tuple[float, float]:
        """Read Position from node dict. Missing → (0.0, 0.0)."""
        p = node.get('Position', {})
        return float(p.get('X', 0.0)), float(p.get('Y', 0.0))

    @staticmethod
    def scale(node: dict) -> tuple[float, float]:
        """Read Scale from node dict. Missing → (1.0, 1.0)."""
        s = node.get('Scale', {})
        return float(s.get('ScaleX', 1.0)), float(s.get('ScaleY', 1.0))

    @staticmethod
    def rotation_deg(node: dict) -> float:
        """
        Read rotation in degrees.
        CocosStudio stores rotation as RotationSkewX (and RotationSkewY for skew).
        When SkewX == SkewY → pure rotation (no skew). Use SkewX directly.
        When SkewX != SkewY → skew transform; approximate as average (warn).
        Sign: cocos2d-x RotationSkewX positive = clockwise on screen, and Godot
        rotation positive = clockwise too (Y-down) → SAME sign, no negation.
        (The Y-flip applies to positions, not to the visual rotation direction.)
        """
        rx = float(node.get('RotationSkewX', 0.0))
        ry = float(node.get('RotationSkewY', 0.0))
        if rx != ry:
            # True skew — not directly representable in Godot Control nodes.
            # Approximate as average rotation and emit a warning comment.
            return (rx + ry) / 2.0
        return rx

    @staticmethod
    def has_skew(node: dict) -> bool:
        rx = float(node.get('RotationSkewX', 0.0))
        ry = float(node.get('RotationSkewY', 0.0))
        return abs(rx - ry) > 0.001

    @staticmethod
    def to_godot_position(
        cocos_x: float, cocos_y: float,
        ax: float, ay: float,
        size_x: float, size_y: float,
        parent_w: float, parent_h: float,
        parent_is_scene: bool = False,
    ) -> tuple[float, float]:
        """
        Convert Cocos position → Godot layout_mode=0 position (top-left corner).

        ## Two different origins depending on parent type:

        ### Parent is a Scene/Layer (Type="Scene"):
          - Origin = BOTTOM-LEFT of parent, Y-up
          - Verified: scene_loading.json imgBg pos=(568, 321.6) anchor=(0.5,0.5)
            size=1404×640, parent=1136×640
            gx = 568 - 0.5*1404 = -134  (= (1136-1404)/2, centered) ✓
            gy = 640 - 321.6 - 0.5*640 = -1.6 ≈ 0 ✓

        ### Parent is a Node component (Type="Node"):
          - Origin = CENTER of parent, Y-up
          - Verified: node_card.json btn pos=(0,0) anchor=(0.5,0.5)
            size=192×242, parent=192×242
            gx = 192/2 + 0 - 0.5*192 = 0 ✓
            gy = 242/2 - 0 - 0.5*242 = 0 ✓

        ### Godot target:
          position = top-left corner of node, from parent top-left, Y-down

        ### Steps (Scene parent):
          ap_x = cocos_x
          ap_y = parent_h - cocos_y        (flip Y: bottom→top origin)
          godot_x = ap_x - ax * size_x
          godot_y = ap_y - (1-ay) * size_y

        ### Steps (Node parent):
          ap_x = parent_w/2 + cocos_x
          ap_y = parent_h/2 - cocos_y      (flip Y + center offset)
          godot_x = ap_x - ax * size_x
          godot_y = ap_y - (1-ay) * size_y
        """
        if parent_is_scene:
            ap_x = cocos_x
            ap_y = parent_h - cocos_y
        else:
            ap_x = parent_w / 2.0 + cocos_x
            ap_y = parent_h / 2.0 - cocos_y

        godot_x = ap_x - ax * size_x
        godot_y = ap_y - (1.0 - ay) * size_y
        return godot_x, godot_y

    @staticmethod
    def pivot_offset(ax: float, ay: float, size_x: float, size_y: float) -> tuple[float, float]:
        """
        Compute Godot pivot_offset so that scale/rotation happens from the Cocos anchor point.

        Cocos scales/rotates from anchor point = (ax*w, ay*h) from node bottom-left.
        In Godot, pivot_offset is from node TOP-LEFT.
        → pivot_x = ax * size_x
        → pivot_y = (1 - ay) * size_y   (flip Y)
        """
        return ax * size_x, (1.0 - ay) * size_y

    @staticmethod
    def color_normalized(c: dict) -> tuple[float, float, float, float]:
        """Convert Cocos RGBA (0-255) dict → normalized (0.0-1.0) tuple."""
        return (
            c.get('R', 255) / 255.0,
            c.get('G', 255) / 255.0,
            c.get('B', 255) / 255.0,
            c.get('A', 255) / 255.0,
        )

    @staticmethod
    def blend_mode(node: dict) -> str | None:
        """
        Map Cocos BlendFunc → Godot CanvasItem blend mode string.
        Returns None if blend is normal (no override needed).
        """
        bf = node.get('BlendFunc', {})
        src = bf.get('Src', 770)   # GL_SRC_ALPHA
        dst = bf.get('Dst', 771)   # GL_ONE_MINUS_SRC_ALPHA
        mode = BLEND_MODE_MAP.get((src, dst))
        if mode == 'mix':
            return None  # default, no override needed
        return mode


# ─────────────────────────────────────────────────────────────────────────────
# ResourceRegistry — track ext_resource declarations
# ─────────────────────────────────────────────────────────────────────────────

class ResourceRegistry:
    """Tracks [ext_resource] entries and assigns stable IDs."""

    def __init__(self):
        self._resources: dict[tuple[str, str], str] = {}  # (type, path) → id
        self._counter = 1

    def register(self, res_type: str, res_path: str) -> str:
        """Register a resource and return its id string."""
        key = (res_type, res_path)
        if key not in self._resources:
            rid = f'{res_type.lower()}_{self._counter}'
            self._resources[key] = rid
            self._counter += 1
        return self._resources[key]

    def emit_lines(self) -> list[str]:
        """Return [ext_resource ...] declaration lines."""
        lines = []
        for (res_type, res_path), rid in self._resources.items():
            lines.append(f'[ext_resource type="{res_type}" path="{res_path}" id="{rid}"]')
        return lines

    def count(self) -> int:
        return len(self._resources)


# ─────────────────────────────────────────────────────────────────────────────
# SubResourceRegistry — track inline [sub_resource] declarations
# ─────────────────────────────────────────────────────────────────────────────

class SubResourceRegistry:
    """
    Tracks inline [sub_resource] blocks (e.g. LabelSettings).
    Each entry stores (type, props_dict) keyed by a stable id string.
    emit_lines() returns the blocks to insert between ext_resources and nodes.
    """

    def __init__(self):
        self._entries: list[tuple[str, str, dict]] = []  # (id, type, props)
        self._counter = 1

    def register(self, res_type: str, props: dict) -> str:
        """Register a sub_resource and return its id string."""
        rid = f'{res_type}_{self._counter}'
        self._entries.append((rid, res_type, props))
        self._counter += 1
        return rid

    def emit_lines(self) -> list[str]:
        lines = []
        for rid, res_type, props in self._entries:
            lines.append('')
            lines.append(f'[sub_resource type="{res_type}" id="{rid}"]')
            for k, v in props.items():
                lines.append(f'{k} = {v}')
        return lines

    def count(self) -> int:
        return len(self._entries)


# ─────────────────────────────────────────────────────────────────────────────
# PathMapper — Cocos texture path → Godot res:// path
# ─────────────────────────────────────────────────────────────────────────────

class PathMapper:
    """Maps Cocos asset paths to Godot res:// paths."""

    def __init__(self, godot_root=None):
        # Project root for existence checks. CLI passes --godot-root (the Godot
        # client/ dir). Without it, fall back to a path relative to this script —
        # which is WRONG for real projects (see steps/05-convert.md, footgun #1),
        # but keeps unit imports working.
        self._GODOT_ROOT = Path(godot_root) if godot_root else (
            Path(__file__).parent.parent.parent.parent / 'client')

    def _resolve_on_disk(self, rel: str) -> str:
        """Return rel if it exists; else try .png/.jpg/.jpeg ext swap; else rel unchanged."""
        if (self._GODOT_ROOT / rel).exists():
            return rel
        p = Path(rel)
        base = (p.parent / p.stem).as_posix()
        for ext in ('.png', '.jpg', '.jpeg'):
            if (self._GODOT_ROOT / f'{base}{ext}').exists():
                return f'{base}{ext}'
        return rel

    def texture(self, cocos_path: str) -> str:
        """Convert a Cocos texture path to res:// path (with on-disk ext swap)."""
        if not cocos_path:
            return ''
        p = cocos_path.lstrip('/')
        p = self._resolve_on_disk(f'assets/{p}').removeprefix('assets/')
        return f'res://assets/{p}'

    def plist_subimage(self, frame_path: str, plist_path: str) -> str:
        """Convert a Cocos plist sub-image (frame inside an atlas) to the res://
        path of the PNG extracted by port_res_for_json.py (Step 04)."""
        rel = atlas.extracted_assets_relpath(plist_path, frame_path)
        return f'res://assets/{rel}'

    def exists(self, res_path: str) -> bool:
        """Check if a res:// path exists on disk."""
        rel = res_path.removeprefix('res://')
        return (self._GODOT_ROOT / rel).exists()

    def bmfont_native_size(self, res_path: str):
        """font_size for a BMFont = the .fnt 'info size' (nominal point size).

        Cocos renders the (hi-res baked) bitmap normalized to this nominal size, then
        applies the node Scale. Godot matches when font_size = info size and the Cocos
        Scale is kept. (lineHeight is the baked pixel height — using it renders the
        glyph at full baked size, too big.)"""
        rel = res_path.removeprefix('res://')
        p = self._GODOT_ROOT / rel
        if not p.exists():
            return None
        try:
            for line in p.read_text(encoding='utf-8', errors='ignore').splitlines():
                if line.startswith('info '):
                    m = re.search(r'\bsize=(-?\d+)', line)
                    return abs(int(m.group(1))) if m else None
        except Exception:
            return None
        return None

    def image_size(self, res_path: str):
        """(w, h) of an image on disk, or None. Used to compute 9-slice margins."""
        rel = res_path.removeprefix('res://')
        p = self._GODOT_ROOT / rel
        if not p.exists():
            return None
        try:
            from PIL import Image
            with Image.open(p) as im:
                return im.size
        except Exception:
            return None

    def font(self, cocos_path: str) -> str:
        """Convert a Cocos font path to res:// path."""
        if not cocos_path:
            return ''
        p = cocos_path.lstrip('/')
        # Normalize extension to lowercase (.TTF → .ttf)
        base, ext = p.rsplit('.', 1) if '.' in p else (p, '')
        p = f'{base}.{ext.lower()}' if ext else p
        return f'res://assets/{p}'

    def scene(self, cocos_json_path: str) -> str:
        """Convert a Cocos .json scene ref to res:// .tscn path."""
        p = cocos_json_path.lstrip('/')
        p = p.replace('ui/', '', 1)
        p = p.replace('.json', '.tscn')
        return f'res://assets/ui/{p}'


# ─────────────────────────────────────────────────────────────────────────────
# PropBuilder — build Godot property lines for each node type
# ─────────────────────────────────────────────────────────────────────────────

# Control nodes have no skew (only Node2D does). To preserve a Cocos RotationSkewX/Y
# shear while keeping the Control's anchor layout, apply the shear in a canvas_item
# shader (offset VERTEX by the other axis) via a ShaderMaterial. One shared Shader
# per scene; per-node ShaderMaterial carries the shear amounts.
_SKEW_SHADER_CODE = (
    "shader_type canvas_item;\n"
    "// Emulate Cocos RotationSkewX/Y on a Control (Godot Control has no skew).\n"
    "uniform float shear_x = 0.0;\n"
    "uniform float shear_y = 0.0;\n"
    "void vertex() {\n"
    "\tVERTEX.x += VERTEX.y * shear_x;\n"
    "\tVERTEX.y += VERTEX.x * shear_y;\n"
    "}\n"
)


class PropBuilder:
    """
    Builds Godot .tscn property lines for a single node.
    One instance per convert_node call — stateless between calls.
    """

    def __init__(self, registry: ResourceRegistry, sub_registry: SubResourceRegistry, mapper: PathMapper):
        self._reg = registry
        self._sub = sub_registry
        self._map = mapper
        self._skew_shader_sid = None  # shared Shader sub_resource id (one per scene)

    def _skew_shader(self) -> str:
        """Register (once per scene) and return the shared shear Shader sub_resource id."""
        if self._skew_shader_sid is None:
            self._skew_shader_sid = self._sub.register('Shader', {'code': json.dumps(_SKEW_SHADER_CODE)})
        return self._skew_shader_sid

    def skew_material(self, node: dict) -> list[str]:
        """Single-axis Cocos skew (shear) → ShaderMaterial that shears in a shader,
        keeping the Control's layout. Returns [] when the node is not a single-axis
        skew (pure rotation or dual-axis), so the caller can fall back to rotation.

        Sign: Cocos is Y-up, Godot Y-down — the shear coefficient is negated on the
        X-shear so the visual slant direction matches."""
        rx = float(node.get('RotationSkewX', 0.0))
        ry = float(node.get('RotationSkewY', 0.0))
        if ry == 0.0 and rx != 0.0:
            sx, sy = -math.sin(math.radians(rx)), 0.0   # horizontal shear (Y-flip → negate)
        elif rx == 0.0 and ry != 0.0:
            sx, sy = 0.0, math.sin(math.radians(ry))    # vertical shear
        else:
            return []  # dual-axis: no clean shear — caller approximates as rotation
        mid = self._sub.register('ShaderMaterial', {
            'shader': f'SubResource("{self._skew_shader()}")',
            'shader_parameter/shear_x': f'{sx:.6f}',
            'shader_parameter/shear_y': f'{sy:.6f}',
        })
        return [f'material = SubResource("{mid}")']

    # ── Layout ───────────────────────────────────────────────────────────────

    def layout_scene_root(self) -> list[str]:
        """Root node of a Scene file → fill viewport (PRESET_FULL_RECT)."""
        return [
            'layout_mode = 3',
            'anchors_preset = 15',
            'anchor_right = 1.0',
            'anchor_bottom = 1.0',
            'grow_horizontal = 2',
            'grow_vertical = 2',
        ]

    def layout_node_root(self, design_w: float, design_h: float) -> list[str]:
        """
        Root node of a Node component file.
        Top-left anchor (preset=0) — local space [0..w]×[0..h], children position from top-left.
        Cocos Node origin is center, so children use ap_x = parent_w/2 + cocos_x (handled in convert).
        """
        hw = design_w / 2.0
        hh = design_h / 2.0
        return [
            'layout_mode = 3',
            'anchors_preset = 8',
            'anchor_left = 0.5',
            'anchor_top = 0.5',
            'anchor_right = 0.5',
            'anchor_bottom = 0.5',
            f'offset_left = {-hw:.1f}',
            f'offset_top = {-hh:.1f}',
            f'offset_right = {hw:.1f}',
            f'offset_bottom = {hh:.1f}',
            f'pivot_offset = Vector2({hw:.1f}, {hh:.1f})',
        ]

    def layout_zero_size(self, gx: float, gy: float) -> list[str]:
        """
        Container node with size=(0,0) → transparent pass-through.
        layout_mode=0 (Free), no size emitted — children still render.
        Position is the computed Godot position from parent.
        """
        return [
            'layout_mode = 0',
            f'position = Vector2({gx:.1f}, {gy:.1f})',
        ]

    # Map Cocos AnchorPoint (ax, ay) → Godot anchors_preset integer
    # Cocos ay=0 = bottom, ay=1 = top → Godot ay=0 = top, ay=1 = bottom (flipped)
    _ANCHOR_PRESET_MAP: dict[tuple[int,int], int] = {
        (0, 0): 0,    # top-left     (cocos: left-top)
        (1, 0): 2,    # top-right
        (0, 1): 6,    # bottom-left
        (1, 1): 14,   # bottom-right
        (1, 2): 1,    # top-center   (ax=0.5→1 after *2)
        (1, 0): 2,    # top-right
        (1, 6): 7,    # bottom-center
        (0, 2): 3,    # left-center
        (2, 2): 8,    # center
        (2, 0): 1,    # top-center
        (2, 6): 7,    # bottom-center
        (0, 4): 3,    # left-center
        (2, 4): 8,    # center (0.5,0.5)
        (4, 4): 14,   # bottom-right... no
    }

    @staticmethod
    def _anchor_preset(ax: float, ay: float) -> int:
        """
        Map Cocos AnchorPoint (ax, ay) → Godot 4 anchors_preset integer.
        Cocos ay=0=bottom → Godot anc_y=1=bottom (Y-flip).
        Offset compute uses anc_y = 1 - ay; preset matches resulting Godot anchor.
        """
        ax_r = round(ax * 2) / 2
        ay_r = round(ay * 2) / 2
        table = {
            (0.0, 0.0): 2,    # Cocos BL → Godot BOTTOM_LEFT preset 2 (anchor 0, 1)
            (0.5, 0.0): 7,    # Cocos BC → Godot CENTER_BOTTOM preset 7 (anchor 0.5, 1)
            (1.0, 0.0): 3,    # Cocos BR → Godot BOTTOM_RIGHT preset 3 (anchor 1, 1)
            (0.0, 0.5): 4,    # Cocos CL → Godot CENTER_LEFT preset 4 (anchor 0, 0.5)
            (0.5, 0.5): 8,    # Cocos C → Godot CENTER preset 8 (anchor 0.5, 0.5)
            (1.0, 0.5): 6,    # Cocos CR → Godot CENTER_RIGHT preset 6 (anchor 1, 0.5)
            (0.0, 1.0): 0,    # Cocos TL → Godot TOP_LEFT preset 0 (anchor 0, 0)
            (0.5, 1.0): 5,    # Cocos TC → Godot CENTER_TOP preset 5 (anchor 0.5, 0)
            (1.0, 1.0): 1,    # Cocos TR → Godot TOP_RIGHT preset 1 (anchor 1, 0)
        }
        return table.get((ax_r, ay_r), 0)

    def layout_positioned(
        self,
        gx: float, gy: float,
        size_x: float, size_y: float,
        ax: float = 0.0, ay: float = 0.0,
        is_control_node: bool = False,
        ap_x: float | None = None, ap_y: float | None = None,
        parent_w: float = 0.0, parent_h: float = 0.0,
        pct_x: bool = False, pct_y: bool = False,
        pre_x: float = 0.0, pre_y: float = 0.0,
    ) -> list[str]:
        """
        Normal node: Control nodes use layout_mode=0 (free), visual nodes use layout_mode=3.
        PositionPercent (pct_x/pct_y): use PrePosition fractions as anchor → node adapts when parent resizes.
        """
        if is_control_node:
            return [
                'layout_mode = 0',
                f'position = Vector2({gx:.1f}, {gy:.1f})',
            ]
        if ap_x is None:
            ap_x = gx + ax * size_x
        if ap_y is None:
            ap_y = gy + (1.0 - ay) * size_y
        # ol/or_/ot/ob = absolute position from parent top-left
        ol  = ap_x - ax * size_x
        or_ = ap_x + (1.0 - ax) * size_x
        ot  = ap_y - (1.0 - ay) * size_y
        ob  = ap_y + ay * size_y
        # Godot anchor fraction: if PositionPercent, use PrePosition (adaptive).
        # Else use Cocos ax (Y flipped: ay=1=top → Godot anchor_y=0).
        anc_x = pre_x if pct_x else ax
        anc_y = (1.0 - pre_y) if pct_y else (1.0 - ay)
        ol  -= parent_w * anc_x
        or_ -= parent_w * anc_x
        ot  -= parent_h * anc_y
        ob  -= parent_h * anc_y
        lines = ['layout_mode = 3']
        # PositionPercent → emit explicit anchor_* (no preset). Else use preset.
        if pct_x or pct_y:
            lines += [
                f'anchor_left = {anc_x:.4f}',
                f'anchor_top = {anc_y:.4f}',
                f'anchor_right = {anc_x:.4f}',
                f'anchor_bottom = {anc_y:.4f}',
            ]
        else:
            preset = self._anchor_preset(ax, ay)
            lines.append(f'anchors_preset = {preset}')
        lines += [
            f'offset_left = {ol:.1f}',
            f'offset_top = {ot:.1f}',
            f'offset_right = {or_:.1f}',
            f'offset_bottom = {ob:.1f}',
        ]
        # pivot_offset = anchor point within node bounds
        px = ax * size_x
        py = (1.0 - ay) * size_y
        if px != 0.0 or py != 0.0:
            lines.append(f'pivot_offset = Vector2({px:.1f}, {py:.1f})')
        return lines

    # ── Transform ─────────────────────────────────────────────────────────────

    def scale_props(self, sx: float, sy: float, px: float, py: float) -> list[str]:
        """Scale + pivot_offset. Only emitted when scale != 1."""
        return [
            f'scale = Vector2({sx:.3f}, {sy:.3f})',
            f'pivot_offset = Vector2({px:.1f}, {py:.1f})',
        ]

    def rotation_props(self, deg: float) -> list[str]:
        """Rotation in radians (Godot uses radians for Control nodes)."""
        rad = math.radians(deg)
        return [f'rotation = {rad:.6f}']

    # ── Visibility / Opacity ──────────────────────────────────────────────────

    def visibility_props(self, node: dict) -> list[str]:
        props = []
        visible = node.get('VisibleForFrame', node.get('Visible', True))
        if isinstance(visible, str):
            visible = visible.lower() != 'false'
        if not visible:
            props.append('visible = false')

        opacity = float(node.get('Alpha', 255)) / 255.0
        if opacity < 0.999:
            props.append(f'modulate = Color(1, 1, 1, {opacity:.3f})')

        return props

    # ── Tint color ────────────────────────────────────────────────────────────

    def color_props(self, node: dict) -> list[str]:
        """CColor tint → modulate (Cocos cascadeColor is universally enabled).

        Cocos parser timelineParser-2.x.js:136,290 unconditionally calls
        setCascadeColorEnabled(true), so the tint propagates to children.
        Godot equivalent is `modulate` (cascades) — `self_modulate` does NOT
        propagate and would break parity with Cocos rendering.
        """
        c = node.get('CColor', {})
        if not c:
            return []
        r, g, b, a = CocosMath.color_normalized(c)
        return [f'modulate = Color({r:.3f}, {g:.3f}, {b:.3f}, {a:.3f})']

    # ── Blend mode ────────────────────────────────────────────────────────────

    def blend_props(self, node: dict) -> list[str]:
        mode = CocosMath.blend_mode(node)
        if mode == 'add':
            return ['blend_mode = 1']  # CanvasItem.BLEND_MODE_ADD
        return []

    # ── Type-specific properties ──────────────────────────────────────────────

    def _tex_res_path(self, file_data: dict) -> str:
        """res:// texture path for a Cocos FileData. Plist sub-images resolve to the
        frame PNG extracted by Step 04; plain files resolve via PathMapper.texture."""
        path = file_data.get('Path', '')
        if not path:
            return ''
        plist = file_data.get('Plist')
        if plist:
            return self._map.plist_subimage(path, plist)
        return self._map.texture(path)

    def _nine_patch_margins(self, node: dict, res_path: str) -> tuple[int, int, int, int]:
        """9-slice margins (l, t, r, b) in px from Cocos Scale9 cap insets.

        Cocos cap = origin (OriginX, OriginY) + center size (Width, Height). The
        right/bottom borders need the texture size (read via Pillow) — falls back to
        symmetric (origin) margins if the texture can't be read or Width/Height are
        absent. Returns zeros when Scale9 is disabled (no 9-slice)."""
        if not node.get('Scale9Enable', False):
            return 0, 0, 0, 0
        ox = abs(int(node.get('Scale9OriginX', 0)))
        oy = abs(int(node.get('Scale9OriginY', 0)))
        cw = int(node.get('Scale9Width', 0))
        ch = int(node.get('Scale9Height', 0))
        l, t, r, b = ox, oy, ox, oy
        size = self._map.image_size(res_path)
        if size and cw > 0 and ch > 0:
            w, h = size
            r = max(0, w - ox - cw)
            b = max(0, h - oy - ch)
        return l, t, r, b

    def image_props(self, node: dict, ctype: str) -> tuple[str | None, list[str]]:
        """
        ImageViewObjectData (ccui.ImageView) → NinePatchRect (UI widget, supports scale9 by default).
        SpriteObjectData (cc.Sprite) → TextureRect (basic 2D, render at native size; no scale9).
        Returns (override_godot_type, props). override_godot_type used khi cần force type khác từ CTYPE_MAP.
        """
        props = []
        override_type = None

        fd = node.get('FileData', {})
        tex_path = fd.get('Path', '')
        if not tex_path:
            if ctype != 'ImageViewObjectData':
                props += ['expand_mode = 1', 'stretch_mode = 5']
            return override_type, props

        res_path = self._tex_res_path(fd)
        if not self._map.exists(res_path):
            if ctype != 'ImageViewObjectData':
                props += ['expand_mode = 1', 'stretch_mode = 5']
            return override_type, props
        rid = self._reg.register('Texture2D', res_path)
        props.append(f'texture = ExtResource("{rid}")')

        if ctype == 'ImageViewObjectData':
            # NinePatchRect. 9-slice margins from Scale9 cap insets (0 when disabled =
            # full-texture stretch region). Only ccui.ImageView has scale9; cc.Sprite
            # does not, so SpriteObjectData never 9-slices.
            l, t, r, b = self._nine_patch_margins(node, res_path)
            props += [
                f'patch_margin_left = {l}',
                f'patch_margin_top = {t}',
                f'patch_margin_right = {r}',
                f'patch_margin_bottom = {b}',
            ]
        else:
            # SpriteObjectData → TextureRect render at native texture size.
            props += ['expand_mode = 1', 'stretch_mode = 5']

        # Cocos FlipX/FlipY is handled as negative node scale in convert() (mirrors
        # around the anchor), not flip_h/flip_v — so it works on NinePatchRect too.
        return override_type, props

    def text_props(self, node: dict, godot_type: str, scale_x: float = 1.0) -> list[str]:
        """
        TextObjectData → Label or RichTextLabel properties.

        Cocos fields mapped:
          LabelText            → text
          FontSize * scale_x   → theme_override_font_sizes/font_size
          FontResource.Path    → theme_override_fonts/font (ext_resource)
          CColor               → theme_override_colors/font_color  (text color, not tint)
          HorizontalAlignmentType → horizontal_alignment
          VerticalAlignmentType   → vertical_alignment
          OutlineEnabled + OutlineColor + OutlineSize → comment (no native Label support)
          ShadowEnabled  + ShadowColor  + ShadowOffset → comment (no native Label support)
        """
        props = []
        text     = node.get('LabelText', '')
        font_size = int(node.get('FontSize', 24))

        # Font color: CColor is the text color for TextObjectData (not a tint)
        color = node.get('CColor', {})

        ## Cocos AP determines text render origin. Khi HorizontalAlignmentType empty
        ## (mặc định cho TextBMFont), derive align từ ax: 0=LEFT, 0.5=CENTER, 1=RIGHT.
        ax, ay = CocosMath.anchor(node)
        h_align_str = node.get('HorizontalAlignmentType', '')
        if h_align_str:
            h_align = 0 if 'Left' in h_align_str else (2 if 'Right' in h_align_str else 1)
        else:
            h_align = 0 if ax < 0.25 else (2 if ax > 0.75 else 1)

        v_align_str = node.get('VerticalAlignmentType', '')
        if v_align_str:
            v_align = 0 if 'Top' in v_align_str else (2 if 'Bottom' in v_align_str else 1)
        else:
            ## Cocos ay=0 (bottom anchor) → text bottom-aligned; ay=1 → top; ay=0.5 → center.
            v_align = 2 if ay < 0.25 else (0 if ay > 0.75 else 1)

        # Font resource — TTF (FontResource) hoặc BMFont .fnt (LabelBMFontFile_CNB)
        font_path = node.get('FontResource', {}).get('Path', '') \
                    or node.get('LabelBMFontFile_CNB', {}).get('Path', '')
        font_rid: str | None = None
        if font_path:
            res_path = self._map.font(font_path)
            # Only emit the font ext_resource if the file exists on disk. A font referenced by the
            # Cocos JSON but absent from res/ (incomplete art source, e.g. a missing .fnt) must NOT
            # become a dangling ext_resource — that breaks the whole .tscn load in Godot. Skip it so
            # the Label falls back to the default font (visual-polish gap, logged by port-res missing[]).
            if self._map.exists(res_path):
                font_rid = self._reg.register('FontFile', res_path)
                # BMFont (no Cocos FontSize) must render at the .fnt native size, not the
                # arbitrary 24 default — else Godot scales the bitmap glyphs down.
                if (node.get('LabelBMFontFile_CNB') or {}).get('Path') and not node.get('FontSize'):
                    native = self._map.bmfont_native_size(res_path)
                    if native:
                        font_size = native

        if godot_type == 'RichTextLabel':
            props.append('bbcode_enabled = true')
            if text:
                props.append(f'text = {tscn_str(text)}')
            props.append(f'theme_override_font_sizes/normal_font_size = {font_size}')
            if font_rid:
                props.append(f'theme_override_fonts/normal_font = ExtResource("{font_rid}")')
            if color:
                r, g, b, a = CocosMath.color_normalized(color)
                props.append(f'theme_override_colors/default_color = Color({r:.3f}, {g:.3f}, {b:.3f}, {a:.3f})')
            props.append('fit_content = true')
        else:
            if text:
                props.append(f'text = {tscn_str(text)}')
            if '\n' in text:
                # Cocos has no inter-line leading; Godot Label defaults line_spacing=3.
                # Zero it so multi-line vertical spacing matches Cocos (font metrics align).
                props.append('theme_override_constants/line_spacing = 0')
            props.append(f'theme_override_font_sizes/font_size = {font_size}')
            if font_rid:
                props.append(f'theme_override_fonts/font = ExtResource("{font_rid}")')
            if color:
                r, g, b, a = CocosMath.color_normalized(color)
                props.append(f'theme_override_colors/font_color = Color({r:.3f}, {g:.3f}, {b:.3f}, {a:.3f})')
            props.append(f'horizontal_alignment = {h_align}')
            props.append(f'vertical_alignment = {v_align}')

        # Outline + Shadow → LabelSettings sub_resource
        ls_props = {}
        if node.get('OutlineEnabled'):
            oc = node.get('OutlineColor', {})
            os_ = round(node.get('OutlineSize', 1) * 3)
            r, g, b, a = CocosMath.color_normalized(oc)
            ls_props['outline_size'] = os_
            ls_props['outline_color'] = f'Color({r:.3f}, {g:.3f}, {b:.3f}, {a:.3f})'
        if node.get('ShadowEnabled'):
            sc = node.get('ShadowColor', {})
            sx = float(node.get('ShadowOffsetX', 0))
            sy = float(node.get('ShadowOffsetY', 0))
            r, g, b, a = CocosMath.color_normalized(sc)
            ls_props['shadow_size'] = 1
            ls_props['shadow_color'] = f'Color({r:.3f}, {g:.3f}, {b:.3f}, {a:.3f})'
            ls_props['shadow_offset'] = f'Vector2({sx:.1f}, {-sy:.1f})'  # Cocos Y-up → Godot Y-down
        if ls_props:
            # label_settings overrides ALL theme_overrides (font/size/color), so every
            # one must be mirrored here or it reverts to default (e.g. white text).
            ls_props['font_size'] = font_size
            if font_rid:
                ls_props['font'] = f'ExtResource("{font_rid}")'
            if color:
                r, g, b, a = CocosMath.color_normalized(color)
                ls_props['font_color'] = f'Color({r:.3f}, {g:.3f}, {b:.3f}, {a:.3f})'
            sid = self._sub.register('LabelSettings', ls_props)
            props.append(f'label_settings = SubResource("{sid}")')

        return props

    def button_props(self, node: dict) -> tuple[str | None, list[str]]:
        """ButtonObjectData → button properties.

        Scale9Enable (the Cocos default for ccui.Button) → override to a `Button`
        with StyleBoxTexture styles, which 9-slice the texture (stretch the middle,
        keep corners). TextureButton has NO 9-slice, so a small button skin
        stretched to a larger Size renders distorted. Non-scale9 → TextureButton.
        Returns (override_godot_type, props).
        """
        slots = [('NormalFileData', 'normal'),
                 ('PressedFileData', 'pressed'),
                 ('DisabledFileData', 'disabled')]

        if node.get('Scale9Enable', False):
            styles = {}
            for key, slot in slots:
                fd = node.get(key, {})
                if not fd.get('Path'):
                    continue
                res_path = self._tex_res_path(fd)
                if not self._map.exists(res_path):
                    continue
                rid = self._reg.register('Texture2D', res_path)
                ml, mt, mr, mb = self._nine_patch_margins(node, res_path)
                sb = {
                    'texture': f'ExtResource("{rid}")',
                    'texture_margin_left': float(ml),
                    'texture_margin_top': float(mt),
                    'texture_margin_right': float(mr),
                    'texture_margin_bottom': float(mb),
                }
                styles[slot] = self._sub.register('StyleBoxTexture', sb)
            if styles:
                normal_sid = styles.get('normal') or next(iter(styles.values()))
                props = []
                # hover/focus reuse normal so the default theme box doesn't show through.
                for slot in ('normal', 'hover', 'pressed', 'disabled', 'focus'):
                    sid = styles.get(slot, normal_sid)
                    props.append(f'theme_override_styles/{slot} = SubResource("{sid}")')
                return 'Button', props

        # Non-scale9 (or no usable texture) → TextureButton at native size.
        props = ['ignore_texture_size = true', 'stretch_mode = 0']
        for key, prop in [
            ('NormalFileData',   'texture_normal'),
            ('PressedFileData',  'texture_pressed'),
            ('DisabledFileData', 'texture_disabled'),
        ]:
            fd = node.get(key, {})
            if fd.get('Path', ''):
                res_path = self._tex_res_path(fd)
                if self._map.exists(res_path):
                    rid = self._reg.register('Texture2D', res_path)
                    props.append(f'{prop} = ExtResource("{rid}")')
        return None, props

    def button_text_label_lines(self, node: dict, button_path: str) -> list[str]:
        """If Cocos Button has ButtonText, emit a child Label node 'lb_text' under the button
        (Godot TextureButton has no native text rendering)."""
        text = node.get('ButtonText', '')
        if not text:
            return []
        lines = [
            '',
            f'[node name="lb_text" type="Label" parent="{button_path}"]',
            'layout_mode = 1',
            'anchors_preset = 15',
            'anchor_right = 1.0',
            'anchor_bottom = 1.0',
            'mouse_filter = 2',
        ]
        color = node.get('TextColor') or {}
        r = color.get('R', 255) / 255.0
        g = color.get('G', 255) / 255.0
        b = color.get('B', 255) / 255.0
        a = color.get('A', 255) / 255.0
        lines.append(f'theme_override_colors/font_color = Color({r:.3f}, {g:.3f}, {b:.3f}, {a:.3f})')
        font_path = (node.get('FontResource') or {}).get('Path', '')
        if font_path:
            res_path = self._map.font(font_path)
            if self._map.exists(res_path):
                rid = self._reg.register('FontFile', res_path)
                lines.append(f'theme_override_fonts/font = ExtResource("{rid}")')
        font_size = node.get('FontSize', 0)
        if font_size:
            lines.append(f'theme_override_font_sizes/font_size = {int(font_size)}')
        lines.append(f'text = {tscn_str(text)}')
        lines.append('horizontal_alignment = 1')
        lines.append('vertical_alignment = 1')
        return lines

    def text_field_props(self, node: dict) -> list[str]:
        """TextFieldObjectData → LineEdit properties."""
        props: list[str] = []

        text = node.get('LabelText', '')
        if text:
            props.append(f'text = {tscn_str(text)}')

        placeholder = node.get('PlaceHolderText', '')
        if placeholder:
            props.append(f'placeholder_text = {tscn_str(placeholder)}')

        max_len = node.get('MaxLengthText', 0)
        if max_len and int(max_len) > 0:
            props.append(f'max_length = {int(max_len)}')

        color = node.get('CColor')
        if color:
            r = color.get('R', 255) / 255.0
            g = color.get('G', 255) / 255.0
            b = color.get('B', 255) / 255.0
            a = color.get('A', 255) / 255.0
            props.append(f'theme_override_colors/font_color = Color({r:.3f}, {g:.3f}, {b:.3f}, {a:.3f})')

        font_size = node.get('FontSize', 0)
        if font_size:
            props.append(f'theme_override_font_sizes/font_size = {int(font_size)}')

        font_path = node.get('FontResource', {}).get('Path', '')
        if font_path:
            res_path = self._map.font(font_path)
            if self._map.exists(res_path):
                rid = self._reg.register('FontFile', res_path)
                props.append(f'theme_override_fonts/font = ExtResource("{rid}")')

        if not node.get('TouchEnable', True):
            props.append('editable = false')

        return props

    def scroll_props(self) -> list[str]:
        return ['horizontal_scroll_mode = 0', 'vertical_scroll_mode = 1']

    def listview_props(self, node: dict) -> list[str]:
        """
        ccui.ListView → Godot ScrollContainer.

        Cocos JSON fields mapped:
          DirectionType   → horizontal/vertical_scroll_mode (Vertical/Horizontal)
          ClipAble        → clip_contents
          IsBounceEnabled → warning (no Godot equivalent)

        Cocos fields NOT mapped (cần xử lý ở GD code, không có Godot prop tương ứng):
          ItemMargin      → spacing between items (set VBoxContainer.separation khi spawn)
          VerticalType    → item alignment trong row (Align_VerticalCenter, etc.)
          ScrollDirectionType → vertical/horizontal/both — đã infer từ DirectionType
          SingleColor / FirstColor / BackColorAlpha → background tint (ListView có color overlay)

        Cocos ListView không hiển thị scrollbar mặc định → SHOW_NEVER (3) cho axis active.
        """
        direction = node.get('DirectionType', 'Vertical')
        if 'Horizontal' in direction:
            h_mode, v_mode = 3, 0   # show-never horizontal, disabled vertical
        else:
            h_mode, v_mode = 0, 3   # disabled horizontal, show-never vertical
        clip = bool(node.get('ClipAble', True))
        name = node.get('Name', '?')
        if node.get('IsBounceEnabled', False):
            print(f"WARNING: ListView '{name}' IsBounceEnabled=true — "
                  "Godot ScrollContainer không hỗ trợ bounce native (cần custom).",
                  file=__import__('sys').stderr)
        margin = node.get('ItemMargin', 0)
        if margin:
            print(f"INFO: ListView '{name}' ItemMargin={margin} — set "
                  "VBoxContainer.add_theme_constant_override('separation', {margin}) ở GD code.",
                  file=__import__('sys').stderr)
        props = [
            f'clip_contents = {"true" if clip else "false"}',
            'follow_focus = true',
            f'horizontal_scroll_mode = {h_mode}',
            f'vertical_scroll_mode = {v_mode}',
        ]
        if margin:
            # Preserve Cocos ItemMargin in metadata so .gd code (or a future
            # regen pass) can apply VBoxContainer.separation = {margin}.
            props.append(f'metadata/cocos_item_margin = {margin}')
        return props

    def loading_bar_props(self, node: dict) -> list[str]:
        props = [
            f'value = {float(node.get("ProgressInfo", 0)):.1f}',
            'max_value = 100.0',
        ]
        # Cocos DirectionType: Left (default) → fill L→R (0); Right → R→L (1).
        if 'Right' in (node.get('DirectionType') or ''):
            props.append('fill_mode = 1')
        # ccui.LoadingBar fill texture lives in ImageFileData (not FileData).
        fd = node.get('ImageFileData', {})
        if fd.get('Path', ''):
            res_path = self._tex_res_path(fd)
            if self._map.exists(res_path):
                rid = self._reg.register('Texture2D', res_path)
                props.append(f'texture_progress = ExtResource("{rid}")')
        return props

    def project_node_header(self, node: dict, base_header: str) -> str:
        """
        ProjectNodeObjectData → instanced scene.
        Rewrites the node header to use instance= instead of type=.
        Returns new header string, or original if no path found.
        """
        ref_path = node.get('FileData', {}).get('Path', '')
        if not ref_path:
            return base_header
        tscn_path = self._map.scene(ref_path)
        rid = self._reg.register('PackedScene', tscn_path)
        # Replace type="..." with instance=ExtResource("...")
        header = re.sub(r' type="[^"]*"', '', base_header)
        header = header.replace(']', f' instance=ExtResource("{rid}")]', 1)
        return header


# ─────────────────────────────────────────────────────────────────────────────
# NodeConverter — converts one Cocos node (and children) to .tscn lines
# ─────────────────────────────────────────────────────────────────────────────

class NodeConverter:
    """
    Recursively converts a Cocos node dict to .tscn node lines.
    Owns PropBuilder; receives shared ResourceRegistry.
    """

    def __init__(self, registry: ResourceRegistry, sub_registry: SubResourceRegistry, mapper: PathMapper):
        self._reg = registry
        self._props = PropBuilder(registry, sub_registry, mapper)

    def convert(
        self,
        node: dict,
        parent_w: float,
        parent_h: float,
        parent_path: str,
        depth: int,
        is_scene_root: bool = False,
        parent_is_scene: bool = False,
    ) -> list[str]:
        """
        Convert one Cocos node and all its children to .tscn lines.

        Args:
            node:            Cocos node dict from JSON
            parent_w/h:      effective parent size for position calculation
            parent_path:     Godot scene tree path of parent ("." for root children)
            depth:           recursion depth (0 = root node of this file)
            is_scene_root:   True when the file's Type is "Scene" (full-screen layout)
            parent_is_scene: True when parent uses Scene/bottom-left origin
                             False when parent uses Node/center origin
        """
        ctype = node.get('ctype', 'SingleNodeObjectData')
        name  = to_snake_case(node.get('Name', 'Node')) or 'node'

        # Determine Godot node type
        godot_type = CTYPE_MAP.get(ctype, 'Control')
        if ctype == 'TextObjectData' and name.lower().startswith('html'):
            godot_type = 'RichTextLabel'

        # Avatar nodes → use CircleAvatar instanced scene
        _is_avatar = name.lower().startswith('avatar')

        # ── Read Cocos properties ─────────────────────────────────────────────
        size_x, size_y   = CocosMath.size(node)
        ax, ay           = CocosMath.anchor(node)
        cocos_x, cocos_y = CocosMath.position(node)
        scale_x, scale_y = CocosMath.scale(node)
        # cc.Sprite renders at TEXTURE-NATIVE size × scale — its Cocos `Size` (contentSize)
        # does NOT scale a plain sprite (only scale9 does, which SpriteObjectData lacks). When
        # the editor Size differs from the texture (e.g. a name banner left at a default Size),
        # using Size crushes the image. Override to native so the box matches what Cocos draws.
        # ImageView (NinePatchRect) keeps Cocos Size — it genuinely stretches to contentSize.
        if ctype == 'SpriteObjectData':
            _fd = node.get('FileData', {})
            if _fd.get('Path', ''):
                _rp = self._props._tex_res_path(_fd)
                if self._props._map.exists(_rp):
                    _nat = self._props._map.image_size(_rp)
                    if _nat:
                        size_x, size_y = float(_nat[0]), float(_nat[1])
        # Cocos FlipX/FlipY = negative scale (mirror around the anchor), NOT a texture
        # flip. Folding it into the node scale mirrors around pivot_offset (= anchor),
        # matching Cocos position AND correctly reversing the visual rotation. Works on
        # any node type (incl. NinePatchRect, which ignores flip_h/flip_v).
        if node.get('FlipX', False):
            scale_x = -scale_x
        if node.get('FlipY', False):
            scale_y = -scale_y
        rot_deg          = CocosMath.rotation_deg(node)

        # ── Compute Godot position (only used for non-root, non-zero-size) ────
        gx, gy = CocosMath.to_godot_position(cocos_x, cocos_y, ax, ay, size_x, size_y, parent_w, parent_h, parent_is_scene)
        # ap_x/ap_y = anchor point in Godot space, relative to parent anchor
        if parent_is_scene:
            # Scene: top-left origin, anchor at (0,0)
            ap_x = cocos_x
            ap_y = parent_h - cocos_y
        else:
            # Node: center origin (preset=8), offsets relative to center (0,0)
            ap_x = cocos_x
            ap_y = -cocos_y

        # ── Build scene-tree path for this node's children ────────────────────
        if depth == 0:
            node_path = '.'
        elif parent_path == '.':
            node_path = name
        else:
            node_path = f'{parent_path}/{name}'

        # ── Build header ──────────────────────────────────────────────────────
        if depth == 0:
            header = f'[node name="{name}" type="{godot_type}"]'
        else:
            header = f'[node name="{name}" type="{godot_type}" parent="{parent_path}"]'

        # ── Build props ───────────────────────────────────────────────────────
        props: list[str] = []
        override_type: str | None = None

        # --- Layout ---
        if depth == 0 and is_scene_root:
            # Case 1: Scene root → PRESET_FULL_RECT
            props += self._props.layout_scene_root()

        elif depth == 0:
            # Case 2: Node component root → top-left, design size, center pivot
            props += self._props.layout_node_root(parent_w, parent_h)

        elif size_x == 0 and size_y == 0:
            # Case 4: Zero-size transparent container — position but no size
            props += self._props.layout_zero_size(gx, gy)

        else:
            # Case 3: Normal positioned node
            is_ctrl = ctype == 'SingleNodeObjectData'
            # PositionPercent layout (Cocos PositionType=1): position is PrePosition × parent_size.
            # Godot equivalent: emit explicit anchor_left/right/top/bottom matching PrePosition fractions.
            pct_x = bool(node.get('PositionPercentXEnabled', False))
            pct_y = bool(node.get('PositionPercentYEnabled', False))
            pre_pos = node.get('PrePosition', {})
            pre_x = float(pre_pos.get('X', 0.0))
            pre_y = float(pre_pos.get('Y', 0.0))
            props += self._props.layout_positioned(
                gx, gy, size_x, size_y, ax, ay, is_ctrl, ap_x, ap_y, parent_w, parent_h,
                pct_x, pct_y, pre_x, pre_y,
            )

        # --- Scale (with pivot) ---
        if scale_x != 1.0 or scale_y != 1.0:
            px, py = CocosMath.pivot_offset(ax, ay, size_x, size_y)
            # Remove pivot_offset emitted by layout_positioned to avoid duplicate
            props = [p for p in props if not p.startswith('pivot_offset')]
            props += self._props.scale_props(scale_x, scale_y, px, py)

        # --- Rotation / Skew ---
        if CocosMath.has_skew(node):
            # Single-axis skew → shear shader (keeps layout). Dual-axis → approximate
            # as average rotation (lossy) with a warning, as before.
            skew_lines = self._props.skew_material(node)
            if skew_lines:
                props += skew_lines
            elif abs(rot_deg) > 0.001:
                props += self._props.rotation_props(rot_deg)
                print(f"WARNING: dual-axis skew on '{node.get('Name', '?')}' — approximated as rotation", file=__import__('sys').stderr)
        elif abs(rot_deg) > 0.001:
            props += self._props.rotation_props(rot_deg)

        # --- Visibility / Opacity ---
        props += self._props.visibility_props(node)

        # --- Mouse filter ---
        # Cocos timelineParser-2.x.js: widget.setTouchEnabled(json["TouchEnable"] || false).
        # Cocos default = touch-transparent (TouchEnable missing/false).
        # Godot Control default = MOUSE_FILTER_STOP (captures input) — must emit IGNORE (2)
        # for non-interactive widgets/containers, else they block clicks on children below.
        # Interactive ctypes keep Godot default (STOP) which is correct.
        _INTERACTIVE_CTYPES = {
            'ButtonObjectData', 'ScrollViewObjectData', 'ListViewObjectData',
            'CheckBoxObjectData', 'SliderObjectData', 'TextFieldObjectData',
            'PageViewObjectData',
        }
        if ctype not in _INTERACTIVE_CTYPES and not node.get('TouchEnable', False):
            props.append('mouse_filter = 2')

        # --- Tint color ---
        # TextObjectData / TextBMFontObjectData / TextAtlasObjectData: CColor = font color (handled inside text_props).
        # TextFieldObjectData: CColor = font color too, handled inside text_field_props.
        if ctype not in ('TextObjectData', 'TextBMFontObjectData', 'TextAtlasObjectData', 'TextFieldObjectData'):
            props += self._props.color_props(node)

        # --- Blend mode ---
        props += self._props.blend_props(node)

        # --- Type-specific ---
        if ctype in ('ImageViewObjectData', 'SpriteObjectData'):
            override_type, extra = self._props.image_props(node, ctype)
            props += extra

        elif ctype in ('TextObjectData', 'TextBMFontObjectData', 'TextAtlasObjectData'):
            props += self._props.text_props(node, godot_type, scale_x)

        elif ctype == 'ButtonObjectData':
            override_type, extra = self._props.button_props(node)
            props += extra

        elif ctype == 'TextFieldObjectData':
            props += self._props.text_field_props(node)

        elif ctype == 'ScrollViewObjectData':
            props += self._props.scroll_props()

        elif ctype == 'ListViewObjectData':
            props += self._props.listview_props(node)

        elif ctype == 'LoadingBarObjectData':
            props += self._props.loading_bar_props(node)

        elif ctype == 'ProjectNodeObjectData':
            # Case 9: Instanced scene — rewrite header, clear props
            header = self._props.project_node_header(node, header)
            props = []

        if _is_avatar:
            # Avatar node → instance CircleAvatar scene, override header
            _CIRCLE_AVATAR_TSCN = 'res://modules/framework/ui/circle-avatar/circle_avatar.tscn'
            rid = self._reg.register('PackedScene', _CIRCLE_AVATAR_TSCN)
            header = re.sub(r' type="[^"]*"', '', header)
            header = header.replace(']', f' instance=ExtResource("{rid}")]', 1)
            # Remove texture props — CircleAvatar manages its own texture
            props = [p for p in props if 'texture' not in p.lower()]

        # Apply type override (e.g. NinePatchRect)
        if override_type:
            header = header.replace(f'type="{godot_type}"', f'type="{override_type}"')

        # ── Assemble lines ────────────────────────────────────────────────────
        lines = ['', header]
        lines.extend(props)

        # ── Cocos Button with ButtonText → emit child 'lb_text' Label ─────────
        # (Godot TextureButton has no native text rendering — replicate via child Label.)
        if ctype == 'ButtonObjectData':
            lines.extend(self._props.button_text_label_lines(node, node_path))

        # ── Recurse children ──────────────────────────────────────────────────
        # child_w/h: the parent size children use to compute their positions.
        # Actual-sized nodes: use own size.
        # Zero-size nodes: size is truly 0 — children position from the node's
        #   anchor point (which is the node's position in parent space).
        child_w = size_x
        child_h = size_y

        # Determine coordinate origin for children:
        #
        # Scene root (depth=0, is_scene_root):
        #   → bottom-left origin (parent_is_scene=True)
        #
        # Node component root (depth=0, not scene):
        #   → center origin (parent_is_scene=False)
        #   CocosStudio places the root at center of the canvas by convention.
        #
        # Zero-size node (size==0, depth>0):
        #   → bottom-left with size=0 (parent_is_scene=True, child_w/h=0)
        #   Children position relative to zero-size node's anchor point.
        #   anchor=(0,0) → origin = bottom-left = the node's position itself.
        #
        # Actual-sized non-root node (size>0, depth>0):
        #   → bottom-left origin (parent_is_scene=True)
        #   In Cocos2d, children positions are from parent bottom-left, Y-up.
        #
        if depth == 0 and is_scene_root:
            child_is_scene = True    # Scene root children: bottom-left
        elif depth == 0:
            child_is_scene = False   # Node component root children: center origin
        elif size_x > 0 and size_y > 0:
            child_is_scene = True    # Actual-sized non-root: children use bottom-left
        else:
            child_is_scene = parent_is_scene  # Zero-size: inherit parent's coordinate origin

        for child in node.get('Children', []):
            lines += self.convert(
                child, child_w, child_h, node_path, depth + 1,
                parent_is_scene=child_is_scene,
            )

        return lines


# ─────────────────────────────────────────────────────────────────────────────
# TscnBuilder — orchestrates the full build pipeline
# ─────────────────────────────────────────────────────────────────────────────

class TscnBuilder:
    """
    Top-level builder: reads JSON, drives NodeConverter, emits .tscn text.
    """

    # Design viewport fallback when root size is not specified
    VIEWPORT_W = 1136.0
    VIEWPORT_H = 640.0

    def __init__(self, godot_root=None):
        self._godot_root = godot_root

    def build(self, json_path: str, output_path: str | None = None) -> str:
        with open(json_path, encoding='utf-8') as f:
            data = json.load(f)

        file_type = data.get('Type', 'Node')   # "Scene" or "Node"
        is_scene  = (file_type == 'Scene')

        root_node = data['Content']['Content']['ObjectData']
        root_w, root_h = self._resolve_root_size(root_node, is_scene)

        # Override root name with file stem (cleaner than generic "Node")
        root_node = dict(root_node)
        root_node['Name'] = to_snake_case(Path(json_path).stem) or 'root'

        # Shared state
        registry     = ResourceRegistry()
        sub_registry = SubResourceRegistry()
        mapper       = PathMapper(self._godot_root)
        converter    = NodeConverter(registry, sub_registry, mapper)

        node_lines = converter.convert(
            root_node, root_w, root_h, '.', depth=0, is_scene_root=is_scene
        )

        # ── Assemble final .tscn content ──────────────────────────────────────
        load_steps = registry.count() + sub_registry.count() + 1
        header = [f'[gd_scene load_steps={load_steps} format=3]', '']
        header += registry.emit_lines()
        header += sub_registry.emit_lines()

        content = '\n'.join(header + node_lines) + '\n'

        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            Path(output_path).write_text(content, encoding='utf-8')
            n_nodes = content.count('\n[node ')
            # ASCII only — Windows consoles default to cp1252 and crash on emoji,
            # which would make Step 05's exit-code check falsely report failure.
            print(f'[ok] {output_path}  ({n_nodes} nodes, {registry.count()} ext_resources)')
        else:
            print(content)

        return content

    def _resolve_root_size(self, root_node: dict, is_scene: bool) -> tuple[float, float]:
        """
        Determine effective root size for coordinate calculations.

        Scene file:   use root Size if set, else fallback to viewport (1136×640).
        Node file:    root size is (0,0) — that IS the real size. Children of a Node root
                      use center-origin with parent_w=0, parent_h=0.
        """
        w = float(root_node.get('Size', {}).get('X', 0.0))
        h = float(root_node.get('Size', {}).get('Y', 0.0))

        if w > 0 and h > 0:
            return w, h

        if is_scene:
            return self.VIEWPORT_W, self.VIEWPORT_H

        # Node component: root size is truly (0,0)
        return 0.0, 0.0


# ─────────────────────────────────────────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description='Convert CocosStudio UI JSON → Godot 4 .tscn')
    parser.add_argument('json',     help='Path to CocosStudio .json file')
    parser.add_argument('--output', '-o', help='Output .tscn path (default: stdout)', default=None)
    parser.add_argument('--godot-root', '-r',
                        help='Godot client/ root (REQUIRED for correct texture resolution)',
                        default=None)
    args = parser.parse_args()

    TscnBuilder(godot_root=args.godot_root).build(args.json, args.output)


if __name__ == '__main__':
    main()
