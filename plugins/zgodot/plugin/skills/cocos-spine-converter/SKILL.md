---
name: cocos-spine-converter
description: "Utility: Convert và import Spine assets từ Cocos client sang Godot godot-spine plugin. Xử lý version mismatch, file structure, atlas path."
user-invocable: false
---

# cocos-spine-converter — Spine Cocos→Godot Converter

## Project Root Discovery (PHẢI check trước)

```
1. Glob "client-cocos/res/spines/**/*.json" HOẶC "reference/client/res/spines/**/*.json" trong CWD
   - Tìm thấy client-cocos/ → COCOS_SPINE = {CWD}/client-cocos/res/spines
   - Tìm thấy reference/  → COCOS_SPINE = {CWD}/reference/client/res/spines  (legacy layout)
   - Không thấy → Hỏi user:
     "Không tìm thấy spine assets trong CWD.
      Path chứa thư mục spines/? (ví dụ: /path/to/game-client-1-1/client-cocos/res/spines)
      Path Godot project (chứa client/)?"
```

**Lưu ý:** Skeleton bên dưới dùng `reference/client/res/spines/` — đây là layout của project cụ thể. Project khác có thể dùng `client-cocos/res/spines/`.

## Usage

```
/cocos-spine-converter <spine_dir_or_key> [--all]
```

- `<spine_dir_or_key>`: Tên key spine (vd: `table_boom`) hoặc path tới folder
- `--all`: Convert tất cả spines trong `reference/client/res/spines/`

## Source Structure (Cocos)

```
reference/client/res/spines/{key}/
├── skeleton.json    ← Spine skeleton data (version field: "spine": "3.7-from-3.8-from-4.0-from-4.1-from-4.2.31")
├── skeleton.atlas   ← Texture atlas
└── skeleton.png     ← Atlas texture (có thể nhiều: skeleton2.png, ...)
```

**Cocos loading pattern** (từ `SpineFactory.js`):
```javascript
SpineFactory.create("{key}/skeleton.json", "{key}/skeleton.atlas", scale)
// hoặc
SpineFactory.createWithPath("spines/{key}", "skeleton", "texture")
```

**Cocos playback** (từ `SpineAnimation.js`):
```javascript
spine.play("appear", false, 0)  // name, isLoop, trackIndex
spine.setSkin("default")
spine.setTimeScale(1.0)
spine.setCompleteListener(callback)
```

## Target Structure (Godot)

```
client/assets/spine/{key}/
├── skeleton.json    ← Converted/copied skeleton data
├── skeleton.atlas   ← Atlas (path references fixed)
└── skeleton.png     ← Texture(s)
```

**Godot SpineSprite usage:**
```gdscript
var spine: SpineSprite = %ExplodeSprite
# SpineSprite node: skeleton_data_res = preload("res://assets/spine/{key}/skeleton.json")
spine.get_animation_state().set_animation("appear", false)
spine.get_skeleton().set_skin_by_name("default")
spine.get_animation_state().set_time_scale(1.0)
```

## Available Spine Assets (30 keys)

### Gameplay (table_*)
| Key | Animations | Dùng cho |
|-----|-----------|---------|
| `table_boom` | appear, idle | Card exploding effect |
| `table_explode` | — | Player explode |
| `table_explode_gui` | — | Explode GUI overlay |
| `table_defuse` | — | Defuse card effect |
| `table_attack` | — | Attack card effect |
| `table_nope` | — | Nope card effect |
| `table_reverse` | — | Reverse card effect |
| `table_skip` | — | Skip card effect |
| `table_super_skip` | — | Super Skip effect |
| `table_slap` | — | Slap card effect |
| `table_target` | — | Target selection effect |
| `table_turn` | — | Turn indicator |
| `table_death` | — | Player death animation |
| `table_dino_win` | — | Win celebration |
| `table_dino_lose` | — | Lose animation |
| `table_meter` | — | Timer/meter |
| `table_dice_icon` | — | Dice icon (Chaos mode) |
| `table_dice_number` | — | Dice number (Chaos mode) |

### Lobby
| Key | Dùng cho |
|-----|---------|
| `lobby_bg` | Lobby background animation |
| `lobby_buttons` | Lobby button effects |
| `lobby_dino_red` | Lobby mascot |

### Features
| Key | Dùng cho |
|-----|---------|
| `daily_support_fx_glow` | Daily support glow |
| `daily_support_lock` | Daily support locked state |
| `daily_support_title` | Daily support title |
| `offer_bankrupt_board` | Bankrupt offer board |
| `gift_egg` | Gift egg animation |

### Effects
| Key | Dùng cho |
|-----|---------|
| `flare` | Light flare |
| `fx_glow_ray` | Glow ray effect |
| `smoke` | Smoke particles |

### Tutorial
| Key | Dùng cho |
|-----|---------|
| `tut_dino` | Tutorial dinosaur guide |

## Conversion Steps

### 1. Detect Spine Version
```
Read skeleton.json → skeleton.spine field
Current assets: "3.7-from-3.8-from-4.0-from-4.1-from-4.2.31"
→ Đã convert lên 4.2, format tương thích godot-spine 4.x
```

### 2. Version String Fix (CRITICAL)

godot-spine runtime requires **exact version match**. The runtime in this project is `4.2.31`.

```python
# MUST set version to exactly "4.2.31" — other values cause import failure
data['skeleton']['spine'] = '4.2.31'
```

> ⚠️ `"4.0"`, `"4.1"`, `"4.2"` all FAIL. Only `"4.2.31"` works.
> ⚠️ Original `"3.7-from-3.8-from-4.0-from-4.1-from-4.2.31"` also FAILS.

### 3. File Extension (CRITICAL)

godot-spine plugin imports `.spine-json` files, NOT `.json`.

```bash
# Copy and rename
cp skeleton.json skeleton.spine-json
# Then fix version + format in .spine-json
```

The `.spine-json` extension triggers `spine.json` importer → `SpineSkeletonFileResource`.

### 4. Spine 3.x → 4.x Format Migration (CRITICAL)

Data from Cocos (originally Spine 3.x, auto-upgraded) has format issues:

#### a) Slot timeline `"color"` → `"rgba"`
```python
# Spine 3.x: slots.{slot}.color = [...]
# Spine 4.x: slots.{slot}.rgba = [...]
for anim in data['animations'].values():
    for slot in anim.get('slots', {}).values():
        if 'color' in slot:
            slot['rgba'] = slot.pop('color')
```

#### b) Skins format `dict` → `array`
```python
# Spine 3.x: "skins": {"default": {...}}
# Spine 4.x: "skins": [{"name": "default", "attachments": {...}}]
skins = data.get('skins', {})
if isinstance(skins, dict):
    data['skins'] = [{'name': k, 'attachments': v} for k, v in skins.items()]
```

Without these fixes: `"Invalid timeline type for a slot: color"` error.

#### c) Bezier curve length for multi-property timelines (CRITICAL — silent crash)

Spine 4.x stores bezier as **per-axis absolute-space control points**: 4 floats
per axis = `[cx1, cy1, cx2, cy2]` in `(time, value)` coords. Multi-property
timelines have N×4 floats (N=axes). Spine 3.x export (which Cocos uses) writes
**only 4 floats** in normalized `[0,1]` space, even for multi-axis tracks. Loading
this as 4.x data → godot-spine **silent crash / freeze** (no console error).

Property axes per timeline:

| Timeline | Axes | Curve length 4.x |
|---|---|---|
| `bones.rotate` | 1 (value) | 4 |
| `bones.translate` | 2 (x, y) | **8** |
| `bones.scale` | 2 (x, y) | **8** |
| `bones.shear` | 2 (x, y) | **8** |
| `slots.alpha` | 1 (a) | 4 |
| `slots.rgb` | 3 (r,g,b) | **12** |
| `slots.rgba` | 4 (r,g,b,a) | drop curve (use stepped/linear) |

**FIX must rescale per-axis**, not just pad/duplicate. Naive duplicate
(`[c1,c2,c3,c4] * N`) compiles fine but produces **jittery animation** because
y-axis interpolation uses x-axis value range. Use `fix_bezier_curve_axes` from
the bundled converter script which handles:
1. Normalized → absolute coordinate rescaling
2. Per-axis bezier with correct `(time, value)` per axis range

```python
# Track type → list of value-field names per axis. 4 floats per axis in
# ABSOLUTE (time, value) space — convert from 3.x NORMALIZED [0,1].
TRACK_AXIS_FIELDS = {
    'rotate': ['value'],
    'alpha':  ['value'],
    'translate': ['x', 'y'],
    'scale':     ['x', 'y'],
    'shear':     ['x', 'y'],
    'translatex': ['value'], 'translatey': ['value'],
    'scalex':     ['value'], 'scaley':     ['value'],
    'shearx':     ['value'], 'sheary':     ['value'],
}

def _axis_value(frame, field):
    return frame.get('value', frame.get('angle', 0.0)) if field == 'value' else frame.get(field, 0.0)

def fix_bezier_curve_axes(frames, track_type):
    """Rescale Spine 3.x normalized 4-float curves to Spine 4.x absolute N*4."""
    axis_fields = TRACK_AXIS_FIELDS.get(track_type.lower())
    if axis_fields is None: return frames
    out = []
    for i, frame in enumerate(frames):
        f = dict(frame)
        c = f.get('curve')
        if isinstance(c, list) and len(c) == 4 and i + 1 < len(frames):
            cx1, cy1, cx2, cy2 = c
            nxt = frames[i + 1]
            t0, t1 = float(frame.get('time', 0)), float(nxt.get('time', 0))
            dt = t1 - t0
            absolute = []
            for field in axis_fields:
                v0 = float(_axis_value(frame, field))
                v1 = float(_axis_value(nxt, field))
                dv = v1 - v0
                absolute.extend([t0 + cx1*dt, v0 + cy1*dv, t0 + cx2*dt, v0 + cy2*dv])
            f['curve'] = absolute
        elif isinstance(c, list) and len(c) == 4 and i + 1 >= len(frames):
            f.pop('curve', None)  # last frame: curve has no effect
        out.append(f)
    return out

# RGBA: hex strings can't be bezier-interpolated → drop bezier list, keep stepped
def strip_bezier_curves(frames):
    out = []
    for f in frames:
        f = dict(f)
        if isinstance(f.get('curve'), list):
            f.pop('curve', None)
        out.append(f)
    return out

# Apply
for anim in data['animations'].values():
    for tracks in anim.get('bones', {}).values():
        for track_type in list(tracks.keys()):
            tracks[track_type] = fix_bezier_curve_axes(tracks[track_type], track_type)
    for slot_data in anim.get('slots', {}).values():
        for track_type in list(slot_data.keys()):
            if track_type == 'rgba':
                slot_data[track_type] = strip_bezier_curves(slot_data[track_type])
            else:
                slot_data[track_type] = fix_bezier_curve_axes(slot_data[track_type], track_type)
```

**Symptoms without fix**:
- **Crash/freeze on scene load** when track has 4-float curve on multi-axis (godot-spine reads past array).
- **Jittery animation** with naive duplicate fix when track values differ per axis (e.g., `translate(x=0→8, y=0→7)` will look correct on x but glitchy on y).
- **Static-looking spines** (rank 1-12 in trophy medal) hide the bug because tracks don't actually move; bug only visible on tier 5+ with real motion.

**Detection**:

```python
for anim in data['animations'].values():
    for tracks in anim.get('bones', {}).values():
        for prop in ['translate', 'scale', 'shear']:
            for k in tracks.get(prop, []):
                if isinstance(k.get('curve'), list) and len(k['curve']) == 4:
                    print(f"BROKEN: bones.{prop} has 4-float curve (need 8)")
```

> **Avoid naive duplicate** `curve * N`. It avoids crash but creates **jittery
> motion** when axis value ranges differ. Always rescale per-axis using the
> source/next frame's actual values.

### 5. Fix Atlas Paths
- Cocos atlas references: relative `skeleton.png`
- Godot needs: paths relative to `.atlas` file location
- Usually no change needed if files stay in same folder

### 6. Handle Special Cases
- **Mesh attachments**: Cocos Spine 3.x mesh format → verify 4.x compatible
- **Blend modes** (`"blend": "multiply"`): godot-spine supports: normal, additive, multiply, screen
- **Deform animations**: Format changed between 3.x and 4.x — verify vertex counts match
- **Multiple textures**: Some spines have `skeleton.png`, `skeleton2.png` — copy all

### 7. Copy to Godot

```bash
# Source: reference/client/res/spines/{key}/
# Target: client/assets/spine/{key}/
cp skeleton.json skeleton.atlas *.png target_dir/
# Then create .spine-json with fixes applied
```

### 8. Create SpineSkeletonDataResource (.tres)

After `.spine-json` is imported, create `skeleton_data.tres`:

```gdscript
# Via editor script:
var skel_data = load("res://assets/spine/{key}/skeleton_data.tres")
var skel_file = load("res://assets/spine/{key}/skeleton.spine-json")
skel_data.skeleton_file_res = skel_file
ResourceSaver.save(skel_data)
```

Or manually write `.tres`:
```
[gd_resource type="SpineSkeletonDataResource" format=3]
[ext_resource type="SpineAtlasResource" path="res://assets/spine/{key}/skeleton.atlas" id="1"]
[ext_resource type="SpineSkeletonFileResource" path="res://assets/spine/{key}/skeleton.spine-json" id="2"]
[resource]
atlas_res = ExtResource("1")
skeleton_file_res = ExtResource("2")
default_mix = 0.2
```

### 9. Validate

- [ ] `.spine-json` import successful (`valid=true` or `dest_files` present in `.import`)
- [ ] `skeleton_data.tres` has both `atlas_res` AND `skeleton_file_res`
- [ ] `is_skeleton_data_loaded()` returns `true`
- [ ] Animation names match expected list
- [ ] No `"Invalid timeline type"` errors in editor

## Godot Import Notes

### SpineSprite Node Setup
```
SpineSprite
├── skeleton_data_res: SpineSkeletonDataResource
│    ├── atlas_res: SpineAtlasResource (skeleton.atlas)
│    └── skeleton_json: skeleton.json
└── Properties:
     ├── animation_name: "idle" (default)
     ├── loop: true
     └── skin_name: "default"
```

### Cocos → Godot API Mapping

| Cocos (SpineAnimation.js) | Godot (SpineSprite) |
|---------------------------|---------------------|
| `spine.play(name, loop, track)` | `spine.get_animation_state().set_animation(name, loop, track)` |
| `spine.setSkin(name)` | `spine.get_skeleton().set_skin_by_name(name)` |
| `spine.setTimeScale(scale)` | `spine.get_animation_state().set_time_scale(scale)` |
| `spine.setCompleteListener(cb)` | `spine.animation_complete.connect(cb)` |
| `spine.getSkeleton().findBone(name)` | `spine.get_skeleton().find_bone(name)` |
| `spine.setVisible(bool)` | `spine.visible = bool` |
| `spine.setScale(s)` | `spine.scale = Vector2(s, s)` |
| `spine.setOpacity(a)` | `spine.modulate.a = a / 255.0` |
| `spine.setPosition(x, y)` | `spine.position = Vector2(x, y)` |
| `spine.setHighlighted(b)` | Tween scale 0.95 (code pattern giữ nguyên) |

### Touch → Godot Input

Cocos `SpineAnimation` có touch handling built-in. Trong Godot:
```gdscript
# Thay vì SpineAnimation touch system, dùng Area2D hoặc Control input:
func _gui_input(event: InputEvent) -> void:
    if event is InputEventMouseButton and event.pressed:
        # handle touch on spine
```

## Error Handling

- **skeleton.json parse fail**: Log error, skip file
- **Atlas texture missing**: Log warning, create placeholder
- **Version < 3.7**: Log error — cần re-export từ Spine Editor
- **Deform vertex mismatch**: Log warning — animation may glitch, need manual fix
