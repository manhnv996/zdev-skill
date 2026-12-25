---
name: cocos-spritesheet-convert
description: "Utility: Convert Sprite Sheet (.plist + .png) từ Cocos2d-JSB (TexturePacker format 2) sang Godot 4. Output: SpriteFrames .tres + extracted PNGs."
user-invocable: false
---

# cocos-spritesheet-convert — Sprite Sheet Cocos→Godot Converter

## Project Root Discovery (PHẢI check trước)

```
1. Glob "client-cocos/res/texture/**/*.plist" trong CWD
   - Tìm thấy → COCOS_ROOT = CWD
   - Không thấy → Hỏi user:
     "Không tìm thấy client-cocos/ trong CWD.
      Path Cocos2d-JSB project (chứa client-cocos/)?
      Path Godot project (chứa client/)?"
```

Dùng absolute path cho `<plist_path>`, `--output`, và `--godot-root`.

## Usage

```bash
python3 .claude/skills/cocos-spritesheet-convert/cocos_plist_to_godot.py \
    <plist_path> \
    --output <tres_path> \
    --godot-root <godot_project_root>
```

**Example:**
```bash
python3 .claude/skills/cocos-spritesheet-convert/cocos_plist_to_godot.py \
    client-cocos/res/texture/spritesheets/feature_the_flash.plist \
    --output client/assets/texture/spritesheets/feature_the_flash.tres \
    --godot-root /Volumes/MinhTrung/proj/game-client-1-1/client
```

Track status: `/porting-checklist-res`

---

## Output Structure

```
client/assets/texture/spritesheets/
├── feature_the_flash.tres          ← SpriteFrames resource (ExtResource only)
└── extracted/
    ├── tf_btn_close.png            ← non-rotated: crop as-is
    ├── tf_img_gun.png              ← rotated: swap w/h + rotate 90° CCW
    └── ...                         ← all 18 frames extracted
```

- Atlas PNG (`.png` gốc) **KHÔNG** được reference trong `.tres` — có thể xóa sau khi extract
- `.tres` chỉ dùng `ExtResource` trỏ vào `extracted/` — không có `AtlasTexture` sub_resource

---

## Cocos Format (TexturePacker plist format 2)

```xml
<dict>
  <key>frames</key>
  <dict>
    <key>{frame_name}.png</key>
    <dict>
      <key>frame</key>     <!-- {{x,y},{w,h}} — vị trí trong atlas -->
      <key>rotated</key>   <!-- true = TexturePacker rotate frame 90° CW khi pack -->
      <key>sourceSize</key><!-- {sw,sh} — size frame gốc (TRƯỚC khi rotate) -->
    </dict>
  </dict>
  <key>metadata</key>
  <dict>
    <key>textureFileName</key>  <!-- PNG filename -->
    <key>size</key>             <!-- {atlas_w,atlas_h} -->
  </dict>
</dict>
```

---

## CRITICAL — Logic xử lý `rotated=true`

TexturePacker rotate frame 90° CW để tối ưu packing. Khi `rotated=true`:

| | Non-rotated | Rotated |
|--|-------------|---------|
| Plist `{w,h}` | kích thước thật của frame | kích thước **đã swap** (H,W của frame gốc) |
| Crop từ atlas | `(x, y, w, h)` | `(x, y, h, w)` — **phải swap w/h** |
| Sau crop | done | rotate 90° CCW để undo TexturePacker CW |

**Ví dụ `tf_img_gun`:**
```
plist: {{1651,322},{238,186}}, rotated=true
→ trong atlas thực tế chiếm: 186×238 (đã swap)
→ crop: (1651, 322, 186, 238)   ← dùng h,w thay vì w,h
→ rotate 90° CCW
→ output PNG: 238×186           ← kích thước frame gốc đúng
```

**Code trong script:**
```python
if rotated:
    extract_frame(atlas_img, x, y, h, w, out_png, rotate=True)   # swap h,w
else:
    extract_frame(atlas_img, x, y, w, h, out_png, rotate=False)
```

**Lưu ý:** `sourceSize` trong plist ghi kích thước frame gốc (TRƯỚC khi rotate) — có thể dùng để verify output PNG size khớp.

---

## Godot Usage — SpriteFrames + AnimatedSprite2D

```gdscript
@onready var sprite: AnimatedSprite2D = %Sprite

func _ready() -> void:
    sprite.sprite_frames = preload("res://assets/texture/spritesheets/feature_the_flash.tres")
    sprite.animation = "default"
    sprite.play()
    ShowcaseOverlay.attach_if_standalone(self)
```

---

## Godot Usage — TextureRect (1 frame tĩnh)

```gdscript
var tex := preload("res://assets/texture/spritesheets/extracted/tf_btn_close.png")
texture_rect.texture = tex
```

---

## Validate Checklist

- [ ] Chạy script, không có error
- [ ] `extracted/` có đủ số frame = số frame trong plist
- [ ] Mở vài frame rotated bằng Preview — hướng đúng với Cocos
- [ ] `.tres` load được trong Godot (không có parse error)
- [ ] Atlas PNG gốc đã xóa (không còn reference)
- [ ] Cập nhật `/porting-checklist-res`
