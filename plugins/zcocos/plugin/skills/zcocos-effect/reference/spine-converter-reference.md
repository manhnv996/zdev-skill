# Spine Cocos → Godot — converter reference

Generic reference for `scripts/spine3x_to_spinegodot.py` (Cocos Spine 3.x export → spine-godot
official GDExtension, Godot 4.x). No project-specific asset names or paths here. Resolve the Cocos
skeleton source by tracing the spine constructor arg (a `res.<key>` symbol or path string) to the
real `skeleton.json` on disk — **the source folder is project-specific** (commonly `res/spines/<key>/`
but verify; don't assume).

## Source (Cocos) → Target (Godot)

```
<spine_src>/<key>/   (resolved per game)   client/assets/spine/<key>/
├── skeleton.json                          ├── skeleton.spine-json   (converted, renamed)
├── skeleton.atlas                         ├── skeleton.atlas        (pma:false added)
└── skeleton.png  (skeleton2.png …)        ├── skeleton.png  (all copied)
                                           └── skeleton_data.tres    (hand-written)
```

## What the script fixes (3.x → 4.x)

| # | Issue | 3.x | 4.x |
|---|---|---|---|
| 1 | File extension | `.json` | `.spine-json` (triggers spine-godot importer) |
| 2 | Version string (**must be exact**) | `"3.x…"` / `"4.0"`/`"4.1"`/`"4.2"` all FAIL | `"4.2.31"` |
| 3 | Skins | dict `{name:{slots}}` | list `[{name, attachments}]` |
| 4 | Slot color timeline | `color` | `rgba` |
| 5 | Rotate keyframe | `angle` | `value` |
| 6 | Bezier curve length (**silent crash**) | 4 floats normalized | per-axis absolute: rotate/alpha 4, translate/scale/shear **8**, rgb **12**, rgba drop curve |

The script is **idempotent** — bezier rescale only runs when legacy 3.x markers are present, so
re-running on already-converted files is safe.

> **Bezier (most dangerous):** multi-axis timelines (translate/scale/shear) need per-axis rescaling
> from normalized `[0,1]` to absolute `(time,value)` space. Naive duplicate (`curve*N`) compiles but
> produces **jittery** motion; godot-spine **crashes/freezes silently** on a 4-float curve for a
> multi-axis track. The script's `fix_bezier_curve_axes` handles this.

## Usage

```bash
# Single key (output dir = the target folder, no extra subdir):
# <skeleton_json> = the resolved Cocos skeleton.json path (location varies per game).
py scripts/spine3x_to_spinegodot.py <skeleton_json> client/assets/spine/<key>
```
Or from Python: `from spine3x_to_spinegodot import process_spine_set; process_spine_set(json_path, out_dir)`.

## skeleton_data.tres (hand-written per key)

```
[gd_resource type="SpineSkeletonDataResource" format=3]
[ext_resource type="SpineAtlasResource" path="res://assets/spine/<key>/skeleton.atlas" id="1"]
[ext_resource type="SpineSkeletonFileResource" path="res://assets/spine/<key>/skeleton.spine-json" id="2"]
[resource]
atlas_res = ExtResource("1")
skeleton_file_res = ExtResource("2")
default_mix = 0.2
```

## Import (CRITICAL)

The spine-godot importer only runs once the GDExtension is loaded. Run headless import **twice**
(first scan detects new files, second imports them):

```bash
<godot> --headless --path client --import   # run 2×
```

Verify `.import` files appear for `skeleton.spine-json` and `skeleton.atlas`. If not → the runtime
(`client/addons/spine`) is missing or the conversion failed; do NOT mark the effect ported.

## Cocos → Godot wiring (SpineSprite)

Reference `SpineSprite` only via `ClassDB` so `.gd` compiles even when the runtime is absent:

```gdscript
if ClassDB.class_exists("SpineSprite"):
    var spr: Node = ClassDB.instantiate("SpineSprite")
    spr.skeleton_data_res = load("res://assets/spine/<key>/skeleton_data.tres")
    host.add_child(spr)
    spr.get_animation_state().set_animation("<anim>", <loop>, 0)
```

The Cocos spine class/variable/asset path are **project-specific** — read the source where the
`play()`/`setAnimation()` receiver is constructed to find the skeleton arg + the node it's attached to.
Do not assume any class name, accessor, or path. The Godot side below is the spine-godot GDExtension API.

| Cocos (class varies per game) | Godot (SpineSprite) |
|---|---|
| `new <SpineClass>(<skeleton_arg>)` + `parent.addChild(skeleton)` | `ClassDB.instantiate("SpineSprite")` + `host.add_child(spr)` |
| `spine.play(name, loop, track)` | `spr.get_animation_state().set_animation(name, loop, track)` |
| `spine.setSkin(name)` | `spr.get_skeleton().set_skin_by_name(name)` |
| `spine.setTimeScale(s)` | `spr.get_animation_state().set_time_scale(s)` |
| `spine.setCompleteListener(cb)` | `spr.animation_complete.connect(cb)` |
| `skeleton.setPosition(x, y)` | `spr.position = Vector2(x, -y)` — **Y-flip** |
| `spine.setScale(s)` | `spr.scale = Vector2(s, s)` |
| `spine.setOpacity(a)` | `spr.modulate.a = a / 255.0` |
| per-locale skin select | locale skin swap — **defer** (default skin), log |

## Validate

- [ ] `.spine-json` + `.atlas` have `.import` files after double-import
- [ ] `skeleton_data.tres` loads as `SpineSkeletonDataResource` (headless load check)
- [ ] animation names match the Cocos `play()` calls
- [ ] no `"Invalid timeline type"` / crash on scene load

## Runtime prerequisite

Needs the spine-godot GDExtension under `client/addons/spine/` (`.gdextension` + platform binaries).
Absent → convert assets but defer wiring (tell the user to install the runtime).

## Windows note

The script prints Unicode status glyphs and self-reconfigures stdout to UTF-8. For other tools that
choke on cp1252, run with `PYTHONIOENCODING=utf-8`.
