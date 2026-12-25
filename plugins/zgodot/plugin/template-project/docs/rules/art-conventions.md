# Art Conventions

Quy tắc asset và art implementation. Agent `zgodot:art` đọc file này trước khi ghép art.

## Asset naming
- Texture: `{type}_{name}_{state}.png`
  - VD: `btn_shop_normal.png`, `btn_shop_hover.png`, `btn_shop_pressed.png`
- Icon: `icon_{name}.png`
- Background: `bg_{name}.png`
- Panel: `panel_{name}.png`

## Resolution
- UI icons: 48x48 hoặc 64x64
- Buttons: theo design, không stretch
- Background: theo screen target (1280x720 hoặc 1920x1080)
- NineSlice margin: ghi rõ trong art-spec

## Asset location
```
client/assets/{feature}/
  textures/     → Texture2D (.png)
  audio/        → AudioStream (.ogg, .wav)
  fonts/        → Font (.tres)
  animations/   → AnimationLibrary (.res)
```

## Reuse policy
- Kiểm tra `client/assets/shared/` trước khi tạo asset mới
- Asset dùng ở 2+ feature → chuyển vào `shared/`

## Godot node setup
- TextureButton: Normal/Hover/Pressed/Disabled đầy đủ — thiếu Disabled → bug khi button bị lock
- Sprite2D: centered = true theo mặc định, trừ khi layout yêu cầu khác
- NinePatchRect: ghi rõ patch_margin trong art-spec

## Import settings

- Texture2D: compress mode = `Lossy` cho background/decoration, `Lossless` cho UI text/icon
- Mobile target: max texture size 1024×1024 (2048 nếu full-screen background)
- Không import texture chưa cần thiết — mỗi asset thừa tăng app size

## Audio format

- SFX: `.wav` (short, < 3s) hoặc `.ogg` (longer)
- Music/loop: `.ogg` với loop point set trong import
- Không import `.mp3` — Godot decode chậm hơn `.ogg`
- Volume normalize: -14 LUFS cho music, -6 dBFS peak cho SFX

## Touch target

- Mọi button/interactive area: minimum 88×88 px ở resolution cơ sở (tương đương 44dp)
- TextureButton với texture nhỏ: dùng `expand_mode` + tăng minimum_size, hoặc wrap trong Control lớn hơn

## Scene decomposition rules

Quyết định tách sub-scene theo 2 rule cứng — không cần judgment:

| Rule | Điều kiện | Hành động |
|------|-----------|-----------|
| **R1 — Repeated** | Node được instantiate >1 lần (item list, grid, slot...) | Tách thành `{name}.tscn` riêng |
| **R2 — Has script** | Node có `.gd` script riêng (không phải script của parent) | Tách thành `{name}.tscn` riêng |

Các trường hợp **không tách**:
- Node chỉ là layout container (HBoxContainer, VBoxContainer, MarginContainer)
- Node chỉ có 1 instance và không có script riêng
- Node là state group (Spinner, EmptyState, ErrorLabel) — để flat trong main scene, dùng `visible`

### Multi-scene structure

```
client/modules/{feature}/
  {feature}.tscn          ← main scene, root
  {feature}.gd            ← logic chính
  {sub_node}.tscn         ← sub-scene nếu R1 hoặc R2
  {sub_node}.gd           ← script của sub-scene
```

Sub-scene được instantiate trong main scene qua `[ext_resource]`, không hardcode node path.

### Shared scenes

Nếu sub-scene xuất hiện ở 2+ feature → chuyển vào:
```
client/ui/common/{name}.tscn
```

Kiểm tra `client/ui/common/` trước khi tạo mới.

## Ghi chú thêm
<!-- Bổ sung quy tắc riêng của project tại đây -->
