---
name: cocos-port-res
description: "Utility: Hướng dẫn port từng loại resource file từ Cocos2d-JSB sang Godot 4. Image (PNG/JPG copy), Audio (mp3→ogg), Font (TTF copy), Particle (.plist→GPUParticles), Shader (link sang cocos-shader-convert)."
user-invocable: false
---

# cocos-port-res — Hướng Dẫn Port Resource Files Cocos → Godot

## Project Root Discovery (PHẢI check trước)

Trước khi bắt đầu:
```
1. Glob "client-cocos/res/**/*" trong CWD
   - Tìm thấy → COCOS_ROOT = CWD, GODOT_ROOT = CWD/client
   - Không thấy → Hỏi user:
     "Không tìm thấy client-cocos/ trong project hiện tại.
      Path Cocos2d-JSB project (chứa client-cocos/)? 
      Path Godot project (chứa client/)?"
```

Tất cả path trong skill này đều relative từ COCOS_ROOT / GODOT_ROOT.

## Usage

```
/cocos-port-res              # overview tất cả loại
/cocos-port-res image        # hướng dẫn port image
/cocos-port-res audio        # hướng dẫn port audio
/cocos-port-res font         # hướng dẫn port font
/cocos-port-res particle     # hướng dẫn port particle
/cocos-port-res shader       # redirect sang /cocos-shader-convert
```

Track status: `/porting-checklist-res`

---

## 1. Image (PNG / JPG)

**Mức độ:** Dễ — copy trực tiếp, không cần convert. Áp dụng cho cả `.png`, `.jpg`, `.jpeg`.

### Source → Target — STRICT 1:1 MIRROR

```
client-cocos/res/{path}/{name}.png   → client/assets/{path}/{name}.png
client-cocos/res/{path}/{name}.jpg   → client/assets/{path}/{name}.jpg
client-cocos/res/{path}/{name}.jpeg  → client/assets/{path}/{name}.jpg  (lowercase + chuẩn hoá .jpeg → .jpg)
```

**Quan trọng:** giữ nguyên cấu trúc folder gốc (`res/X/Y/Z` → `assets/X/Y/Z`), KHÔNG reorganize sang `{module}/images/`. Tool `cocos-ui-convert` map path 1:1 — đặt sai chỗ → script không tìm thấy texture, silently skip.

**Ví dụ:**
| Cocos | Godot |
|-------|-------|
| `res/texture/loading/img_x.jpg` | `assets/texture/loading/img_x.jpg` |
| `res/texture/lobby/new_lobby_2022/img_y.jpg` | `assets/texture/lobby/new_lobby_2022/img_y.jpg` |
| `res/features/trophy/static/texture/img_z.jpg` | `assets/features/trophy/static/texture/img_z.jpg` |
| `res/fonts/main.ttf` | `assets/fonts/main.ttf` |

**⚠️ GOTCHA: Cocos đôi khi đặt sai extension** — file `.jpg` thực chất là PNG bytes (vd: `img_scene_loading_background.jpg` → header `\x89PNG`). Godot decode theo header, không theo extension → fail import, hiện chữ X. **PHẢI detect format thật bằng `file` rồi rename theo header thật.**

**Bulk copy (mirror 1:1, auto-fix wrong extension):**
```bash
find client-cocos/res -type f \( -iname "*.png" -o -iname "*.jpg" -o -iname "*.jpeg" \) | while read src; do
    rel="${src#client-cocos/res/}"
    # detect actual format từ magic bytes
    real="$(file -b --mime-type "$src")"
    case "$real" in
        image/png)  rel="${rel%.*}.png" ;;
        image/jpeg) rel="${rel%.*}.jpg" ;;
    esac
    dst="client/assets/$rel"
    mkdir -p "$(dirname "$dst")"
    cp "$src" "$dst"
done
```

Sau bulk copy, nếu đã có `.tscn` reference path cũ (sai ext) → search & replace `.jpg` → `.png` cho file bị rename:
```bash
# liệt kê các file bị rename ext (so sánh src ext vs dst ext)
# rồi sed update tscn references
```

**JPG vs PNG (theo header thật):**
- JPG: photo lớn (background, splash) — không alpha, nén tổn hao, nhẹ
- PNG: UI, icon, sprite có trong suốt — KHÔNG re-encode để đổi format (giữ bytes gốc, chỉ đổi extension cho khớp header)

### Steps

1. Copy file PNG vào Godot target path
2. Godot tự import (`.import` file tự tạo)
3. Nếu cần `TextureRect` background: set `expand_mode=IGNORE_SIZE`, `stretch_mode=KEEP_ASPECT_COVERED`
4. Nếu cần icon/sprite cố định: set `expand_mode=KEEP_SIZE`, `stretch_mode=KEEP_ASPECT_CENTERED`

### Bỏ qua

- `.plist` sprite sheet (e.g. `mascot_pack.plist`) — xem section Plist bên dưới
- File đã được replace bởi Spine animation → đánh `⏭` trong checklist

---

## 2. Audio (MP3 → OGG)

**Mức độ:** Trung bình — Godot support MP3 nhưng OGG nhẹ hơn và loop tốt hơn.

### Source → Target

```
client-cocos/res/audio/common/{name}.mp3   → client/assets/audio/sfx/{name}.ogg
client-cocos/res/audio/common/music/*.mp3  → client/assets/audio/music/{name}.ogg
client-cocos/res/audio/table/{name}.mp3    → client/assets/audio/sfx/table/{name}.ogg
```

### Convert MP3 → OGG

**Option A — ffmpeg (recommended):**
```bash
# Single file
ffmpeg -i input.mp3 -c:a libvorbis -q:a 4 output.ogg

# Bulk convert toàn bộ thư mục
find client-cocos/res/audio -name "*.mp3" | while read f; do
    out="client/assets/audio/sfx/$(basename "${f%.mp3}.ogg")"
    ffmpeg -i "$f" -c:a libvorbis -q:a 4 "$out"
done
```

**Option B — giữ MP3:**
Godot 4 support MP3 trực tiếp, copy thẳng nếu không cần loop mượt.
```bash
cp client-cocos/res/audio/common/s_button_click.mp3 client/assets/audio/sfx/
```

### Dùng trong Godot

```gdscript
# SFX
var sfx: AudioStreamPlayer = $SfxPlayer
sfx.stream = preload("res://client/assets/audio/sfx/s_button_click.ogg")
sfx.play()

# Music (looping)
var music: AudioStreamPlayer = $MusicPlayer
music.stream = preload("res://client/assets/audio/music/lobby_bgm.ogg")
# Set loop trong Import tab: Loop Mode = Forward
music.play()
```

### Lưu ý

- Music: bật **Loop** trong Godot Import settings (chọn file → Import tab → Loop Mode: Forward)
- SFX ngắn (< 1s): dùng `AudioStreamPlayer`, KHÔNG dùng `AudioStreamPlayer2D` (game 2D flat)
- Volume: `AudioBusLayout` quản lý bus `Master/Music/SFX` — KHÔNG hardcode `volume_db`

---

## 3. Font (TTF)

**Mức độ:** Dễ — copy trực tiếp.

### Source → Target

```
client-cocos/res/fonts/{name}.ttf  →  client/assets/fonts/{name}.ttf
client-cocos/res/fonts/{name}.TTF  →  client/assets/fonts/{name}.ttf  (lowercase ext)
```

**Files cần port:**
```
calibri.ttf       → calibri.ttf
calibrib.ttf      → calibri_bold.ttf
font_ica_normal.ttf → font_ica_normal.ttf
kanitb.ttf        → kanit_bold.ttf
main_font.TTF     → main_font.ttf
title_font.TTF    → title_font.ttf
```

### Steps

1. Copy TTF vào `client/assets/fonts/`
2. Godot tự import
3. Tạo `FontVariation` resource nếu cần bold/italic variant
4. Assign vào Theme hoặc trực tiếp vào Label

### Dùng trong Godot

```gdscript
# Inline
label.add_theme_font_override("font", preload("res://client/assets/fonts/main_font.ttf"))
label.add_theme_font_size_override("font_size", 24)
```

Hoặc tạo `Theme` resource dùng chung — ưu tiên dùng Theme thay vì override từng node.

---

## 4. Particle (.plist → GPUParticles2D)

**Mức độ:** Khó — không có tool tự động, phải recreate thủ công.

### Cocos Particle Format

```
client-cocos/res/particles/{name}.plist
```

Plist là XML chứa: emitter type, texture, angle, speed, gravity, color, lifetime...

### Approach

**Option A — Manual recreate (recommended cho production):**

1. Mở `.plist` bằng text editor, đọc các params
2. Tạo `GPUParticles2D` node trong Godot
3. Tạo `ParticleProcessMaterial` resource
4. Map các params:

| Cocos Plist | Godot GPUParticles2D |
|-------------|---------------------|
| `maxParticles` | `amount` |
| `particleLifespan` | `lifetime` |
| `speed` | `ProcessMaterial.initial_velocity_min/max` |
| `angle` | `ProcessMaterial.direction` + `spread` |
| `gravityx/y` | `ProcessMaterial.gravity` |
| `startColor` RGBA | `ProcessMaterial.color` |
| `startColorVariance` | `ProcessMaterial.color_ramp` |
| `startSize` | `ProcessMaterial.scale_min/max` |
| `textureFileName` | Assign texture → `draw_passes[0]` |
| `emitterType=0` (gravity) | Default |
| `emitterType=1` (radial) | `ProcessMaterial.emission_shape = SPHERE` |

5. Điều chỉnh visual cho khớp với Cocos

**Option B — Skip nếu effect đơn giản:**
Recreate bằng Tween + AnimationPlayer thay vì Particle nếu hiệu ứng đơn giản (< 10 particles).

### Files cần port

```
particle_bubble_touch.plist    → GPUParticles2D scene
particle_bp_highlight.plist    → GPUParticles2D scene
energy_ball.plist              → GPUParticles2D scene
defaultParticle.plist          → review, có thể skip
```

---

## 5. Sprite Sheet (.plist texture atlas)

**Mức độ:** Trung bình — dùng cho sprite animation frames.

### Cocos Format

```
client-cocos/res/texture/common/mascot_pack.plist  +  mascot_pack.png
```

Plist định nghĩa frame coordinates trong spritesheet PNG.

### Options

**Option A — Extract frames:**
Dùng tool `TexturePacker` hoặc script Python để extract từng frame thành PNG riêng.
Sau đó dùng `SpriteFrames` resource + `AnimatedSprite2D`.

**Option B — Dùng AtlasTexture:**
Godot hỗ trợ `AtlasTexture` — định nghĩa region trong PNG gốc.
```gdscript
var atlas := AtlasTexture.new()
atlas.atlas = preload("res://client/assets/core/images/mascot_pack.png")
atlas.region = Rect2(0, 0, 64, 64)  # từ plist coords
```

**Option C — Replace bằng Spine/DragonBone:**
Nếu mascot có animation phức tạp → dùng `/cocos-spine-converter` thay vì sprite sheet.

---

## 6. Shader

Xem skill: `/cocos-shader-convert`

```
client-cocos/res/shaders/{name}.fsh + {name}.vsh
    → client/assets/shaders/{snake_name}.gdshader
```

---

## Quick Reference — Độ Ưu Tiên Port

| Loại | Effort | Priority | Skill |
|------|--------|----------|-------|
| Image PNG/JPG | Thấp | 🔴 Cao | Manual copy |
| Font TTF | Thấp | 🔴 Cao | Manual copy |
| Audio MP3 | Thấp | 🟡 Trung | ffmpeg hoặc copy |
| Shader | Trung | 🟡 Trung | `/cocos-shader-convert` |
| Sprite Sheet | Trung | 🟡 Trung | Manual / AtlasTexture |
| Particle | Cao | 🟢 Thấp | Manual recreate |
| Spine | Cao | 🔴 Cao | `/cocos-spine-converter` |
| DragonBone | Cao | 🔴 Cao | `/dragonbones-convert` |

Track toàn bộ: `/porting-checklist-res`
