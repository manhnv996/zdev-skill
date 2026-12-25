# SKILL: cocos-spine-converter

Convert Spine 3.x assets (JSON + Atlas + PNG) sang format tương thích với **spine-godot official plugin** (Esoteric Software, Godot 4.x GDExtension).

## Khi nào dùng skill này

- User cung cấp file `.json` + `.atlas` + `.png` từ Spine 3.x
- Lỗi import trong Godot: "version mismatch", "unsupported format", "failed to parse"
- Cần batch convert nhiều skeleton cùng lúc
- File JSON có `"spine": "3.x..."` trong trường `skeleton`
- Sau khi `/m-cocos-godot-art` extract spine assets → cần convert trước khi dùng trong Godot
- Khi `/m-assets-to-godot` import spine vào Godot project

## Files trong skill này

```
cocos-spine-converter/
├── SKILL.md                    ← file này
└── spine3x_to_spinegodot.py    ← script convert chính
```

## Cách dùng

### Từ Python (recommended cho agent workflow)
```python
import sys; sys.path.insert(0, '.claude/skills/cocos-spine-converter')
from spine3x_to_spinegodot import process_spine_set
from pathlib import Path

# Convert trực tiếp vào đúng output dir (không tạo subdir)
process_spine_set(
    Path('docs-ai/resources/assets/scene_lobby/assets/spine/lobby_bg/skeleton.json'),
    Path('client-godot/assets/spine/lobby_bg')
)
```

### CLI — Single file
```bash
python3 .claude/skills/cocos-spine-converter/spine3x_to_spinegodot.py path/to/skeleton.json [output_dir]
```

### CLI — Batch (cả thư mục)
```bash
python3 .claude/skills/cocos-spine-converter/spine3x_to_spinegodot.py path/to/spine_assets/ [output_dir]
```

**LƯU Ý**: CLI single file tạo subdir `<stem>/` trong output. Dùng `process_spine_set()` trực tiếp để output vào đúng dir mong muốn.

---

## Những gì script này fix

### JSON (3.x → 4.x)

| Vấn đề | 3.x format | 4.x format |
|--------|-----------|-----------|
| File extension | `.json` | `.spine-json` |
| Version string | `"3.7-from-3.8-from-4.0-..."` | Extract version cuối cùng (e.g. `"4.2.31"`) |
| Skins structure | `{ "default": { slots } }` (dict) | `[{ "name": "default", "attachments": { slots } }]` (list) |
| Bone rotate keyframe | `{ "angle": 34.26 }` | `{ "value": 34.26 }` |
| Slot color track | `"color": [frames]` | `"rgba": [frames]` |

### Atlas (3.x → 4.x)

| Vấn đề | Fix |
|--------|-----|
| Thiếu `pma: false` | Thêm sau dòng tên texture |

### PNG
- Parse atlas để tìm tên texture thực tế (e.g. `background.png`, không chỉ `skeleton.png`)
- Copy nguyên gốc, không thay đổi

---

## Cấu trúc output cho Godot

Sau khi convert, mỗi spine set gồm 3+ file:

```
res://assets/spine/<anim-name>/
├── skeleton.spine-json    ← skeleton data (converted)
├── skeleton.atlas         ← atlas metadata (đã fix pma)
├── <texture>.png          ← texture (tên từ atlas, có thể là background.png)
└── SkeletonData.tres      ← SpineSkeletonDataResource (agent tạo)
```

Godot auto-import tạo ra:
- `skeleton.spjson` (SpineSkeletonFileResource)
- `skeleton.spatlas` (SpineAtlasResource)

### Tạo SkeletonData.tres

Sau convert, **bắt buộc** tạo `SkeletonData.tres` để link atlas + skeleton. Lấy UID từ file `.import` tương ứng:

```ini
[gd_resource type="SpineSkeletonDataResource" format=3 uid="uid://xxxxx"]

[ext_resource type="SpineAtlasResource" uid="uid://yyyyy" path="res://assets/spine/<anim-name>/skeleton.atlas" id="1_atlas"]
[ext_resource type="SpineSkeletonFileResource" uid="uid://zzzzz" path="res://assets/spine/<anim-name>/skeleton.spine-json" id="2_skeleton"]

[resource]
atlas_res = ExtResource("1_atlas")
skeleton_file_res = ExtResource("2_skeleton")
```

---

## Tích hợp với /m-assets-to-godot

### Step 4: Import Spine (PHẢI convert, KHÔNG copy nguyên gốc)

```python
# ❌ SAI — copy raw files gây lỗi version/pma/color
cp skeleton.json → client-godot/assets/spine/<name>/

# ✅ ĐÚNG — chạy converter
from spine3x_to_spinegodot import process_spine_set
process_spine_set(
    Path(f'{SCENE_DIR}/assets/spine/{anim_name}/skeleton.json'),
    Path(f'client-godot/assets/spine/{anim_name}')
)
```

### Step 6.6: Set Spine Properties trong Scene

Sau convert + Godot auto-import, agent tạo `.tres` và reference trong `.tscn`:

```ini
[ext_resource type="SpineSkeletonDataResource" path="res://assets/spine/<anim-name>/SkeletonData.tres" id="spine_xxx"]

[node name="SpineXxx" type="SpineSprite" parent="."]
skeleton_data_res = ExtResource("spine_xxx")
position = Vector2(cocos_x, design_h - cocos_y)
```

**KHÔNG dùng** `create_resource` MCP cho spine — tạo `.tres` file trực tiếp đáng tin cậy hơn.

---

## Sử dụng trong GDScript

```gdscript
# Tự động qua Inspector: assign SpineSkeletonDataResource
# Hoặc code:
var spine_sprite = SpineSprite.new()
var skeleton_data_res = SpineSkeletonDataResource.new()
skeleton_data_res.atlas = preload("res://assets/spine/dino/skeleton.spatlas")
skeleton_data_res.skeleton_file = preload("res://assets/spine/dino/skeleton.spjson")
spine_sprite.skeleton_data_res = skeleton_data_res
add_child(spine_sprite)

# Phát animation
var anim_state = spine_sprite.get_animation_state()
anim_state.set_animation("idle", true, 0)
```

---

## Khi convert bằng Claude Code agent

1. **Xác định input**: tìm `.json`, `.atlas`, texture files trong thư mục source
2. **Chạy convert**: gọi `process_spine_set()` cho từng skeleton → output vào `client-godot/assets/spine/<name>/`
3. **Validate**:
   - `.spine-json` tồn tại, version `4.x`
   - `.atlas` có `pma: false`
   - Skins là list (không phải dict)
   - Slot animation dùng `"rgba"` (không phải `"color"`)
   - Texture PNG tồn tại (tên match atlas)
4. **Tạo SkeletonData.tres**: đọc UID từ `.import` files, viết `.tres`
5. **Báo cáo**: list file convert, animations, warnings

## Troubleshooting

| Lỗi | Nguyên nhân | Fix |
|-----|-------------|-----|
| `version mismatch` | JSON version sai | Chạy script convert |
| `pma atlas error` | Atlas thiếu `pma: false` | Script đã fix |
| `skins parse error` | Skins dạng dict thay vì list | Script đã fix |
| `bone rotate NaN` | Keyframe dùng `angle` thay `value` | Script đã fix |
| `color track error` | Slot dùng `"color"` thay `"rgba"` | Script đã fix |
| File không import | Dùng `.json` thay `.spine-json` | Script đổi extension |
| PNG không copy | Atlas dùng tên khác (e.g. `background.png`) | Script parse atlas |
| Texture trắng | Wrong Godot build | Dùng custom Godot build từ Esoteric |
| SkeletonData lỗi | `.tres` thiếu/UID sai | Đọc `.import` lấy UID, tạo lại `.tres` |

## Notes

- Script **không** xử lý Spine 4.x → 4.x (không cần thiết)
- Script **không** convert binary `.skel` format, chỉ JSON
- Nếu skeleton dùng **linked meshes** phức tạp, test kỹ trong Godot sau convert
- `pma: false` bắt buộc — spine-godot không hỗ trợ pre-multiplied alpha atlas
- Luôn dùng `process_spine_set()` thay vì CLI khi gọi từ agent (tránh nested dir)
