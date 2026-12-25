---
name: cocos-ui-convert
user-invocable: false

---
# Skill: cocos-ui-convert

Convert CocosStudio UI JSON (`.json`) sang Godot 4 `.tscn`.

## Project Root Discovery (PHẢI check trước)

```
1. Glob "client-cocos/res/ui/**/*.json" trong CWD
   - Tìm thấy → COCOS_ROOT = CWD, GODOT_ROOT = CWD/client
   - Không thấy → Hỏi user:
     "Không tìm thấy client-cocos/res/ui/ trong CWD.
      Path Cocos2d-JSB project (chứa client-cocos/)? 
      Path Godot project (chứa client/)?"
```

Script path và `find` command bên dưới dùng COCOS_ROOT/GODOT_ROOT thay vì relative path.

## Script

```
.claude/skills/cocos-ui-convert/cocos_ui_to_tscn.py
```

## Usage

```bash
python3 .claude/skills/cocos-ui-convert/cocos_ui_to_tscn.py <json_path> --output <tscn_path>
```

### Regen toàn bộ

```bash
find client-cocos/res/ui -name "*.json" | while read json; do
  rel="${json#client-cocos/res/ui/}"
  out="client/assets/ui/${rel%.json}.tscn"
  mkdir -p "$(dirname "$out")"
  python3 .claude/skills/cocos-ui-convert/cocos_ui_to_tscn.py "$json" --output "$out"
done
```

## Coordinate System

### Cocos2d-JSB
- Origin: **bottom-left** của parent node
- Y-axis: **UP** (positive = upward)
- `X/Y`: vị trí của `AnchorPoint`, relative to parent bottom-left
- `AnchorPoint`: (0..1, 0..1) — tỉ lệ của node size (default = 0,0 = bottom-left)
- Scale/Rotation: áp dụng từ AnchorPoint (pivot)
- `RotationSkewX/Y`: rotation degrees (nếu khác nhau = skew)

### Godot 4 Control
- Origin: **top-left** của parent node
- Y-axis: **DOWN** (positive = downward)
- `layout_mode=3`: anchor-based (dùng cho mọi positioned node)
- `layout_mode=0`: free (dùng cho zero-size container)

### Công thức convert

```
ap_x = cocos_x
ap_y = parent_h - cocos_y           # flip Y

godot_offset_left  = ap_x - ax * size_x - parent_w * anchor_x
godot_offset_top   = ap_y - (1-ay) * size_y - parent_h * anchor_y
godot_offset_right = godot_offset_left + size_x
godot_offset_bottom= godot_offset_top  + size_y
```

## Scene Type Detection

| Cocos `Type` | Godot output |
|---|---|
| `Scene` | `PRESET_FULL_RECT` (full-screen) |
| `Node` | `anchors_preset=8` (center), `size=0` |

Zero-size node (`size_x=0, size_y=0`): dùng `layout_mode=0`, `position=Vector2(gx, gy)` — không có anchor/offset.

## Xử lý theo node type

| Cocos type | Godot type |
|---|---|
| `Sprite` / `SingleNodeObjectData` | `TextureRect` |
| `Button` / `CheckBox` | `TextureButton` |
| `TextBMFont` / `Text` | `Label` |
| `RichText` | `RichTextLabel` |
| `Node` / zero-size container | `Control` |

### TextureButton
- `ignore_texture_size = true`
- `stretch_mode = 0` (Scale)
- Giữ size theo Cocos bounds, không bị resize bởi texture
- Cocos Button có `ButtonText` non-empty → emit child `Label` tên `lb_text` (full_rect anchors, `mouse_filter=2`, center-align, font/font_size/color từ Cocos `FontResource`/`FontSize`/`TextColor`). Godot `TextureButton` không render text native.

### Label outline
- Cocos `OutlineSize` × 3 = Godot `outline_size` (Godot render nhỏ hơn ~3x)

### Missing texture
- Bỏ qua silently (không emit `texture =` property, không ghi comment vào file)
- Log warning ra stderr

## Known Limitations / Chưa xử lý

### 1. `PositionType` (Percent layout)
Cocos hỗ trợ `PositionType`:
- `0` = absolute pixel (đang xử lý ✅)
- `1` = percent của parent size (❌ **chưa xử lý**)

Khi `PositionType=1`, `X/Y` là tỉ lệ 0..1 của parent width/height — node tự động di chuyển theo khi màn hình thay đổi tỉ lệ.

Godot tương đương: dùng `anchor_left/top/right/bottom` = percent thay vì fixed offset.

**Note:** Toàn bộ JSON trong project hiện tại dùng `PositionType=0` — không ảnh hưởng production.  
Nếu sau này có file dùng `PositionType=1`, cần thêm xử lý: đọc X/Y là anchor fraction → set `anchor_left = X`, `anchor_top = 1-Y` thay vì offset pixel.

### 2. Skew transform
`RotationSkewX != RotationSkewY` = skew. Godot Control không có skew.  
Xử lý hiện tại: lấy rotation trung bình, log warning ra stderr.

### 3. Spine / DragonBones nodes
Không convert — cần skill riêng (`cocos-spine-converter`, `dragonbones-convert`).

### 4. Particle nodes
Không convert — cần skill riêng (`cocos-port-res`).

## Fixes đã apply (lịch sử)

| Fix | Mô tả |
|---|---|
| Anchor preset Y-flip | Bỏ flip `ay`, map direct `(ax,ay)→preset` |
| layout_zero_size hardcode (0,0) | Dùng actual `gx, gy` |
| Offsets từ top-left | Subtract `parent * anchor_fraction` |
| Root Node size | Return `(0,0)` trực tiếp, không infer từ child |
| Zero-size child origin | Inherit `parent_is_scene` thay vì luôn dùng center |
| TextureButton size | `ignore_texture_size=true`, `stretch_mode=0` |
| Outline size | `× 3` multiplier |
| Comment trong .tscn | Bỏ tất cả `#` output — Godot parse error |
| Duplicate `pivot_offset` | Filter trước khi append `scale_props` |
| Skew warning | Log ra stderr, không ghi vào file |
| Button text child Label | Emit `lb_text` Label dưới TextureButton khi Cocos `ButtonText` non-empty |
