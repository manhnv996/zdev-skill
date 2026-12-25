---
name: zgodot-art-explore
description: Phân tích preview scene + code logic để tổng hợp input cho art-suggest. Đọc Preview scene, signals, interactions → gen suggest-input.json + context.md. Thường được gọi bởi agent zgodot:art.
user-invocable: false
---

# zgodot-art-explore

Mục tiêu: đọc preview + code logic, tổng hợp đủ context cho `zgodot-art-clarify` và `zgodot-art-suggest`.

## Bước 1 — Load context

```
specs/{feature}/design/flow.md                  → states, signals
specs/{feature}/design/nodes.md                 → expected node structure
specs/{feature}/design/scenarios.yaml           → interactions user sẽ làm
specs/{feature}/art/preview.md                  → kết quả art-preview
client/modules/{feature}/                       → code logic đã implement
```

Sau đó dùng `mcp__godot-editor__scene_open` để mở `res://preview/{feature}/Preview{Feature}.tscn`.

## Bước 2 — Phân tích 4 yếu tố

### Yếu tố 1 — Nodes + Images từ preview scene
Dùng `mcp__godot-editor__scene_get_tree` để lấy node tree của preview scene.

Từ node tree, extract:
- Tất cả texture paths đang được assign (TextureRect, TextureButton, NinePatchRect...)
- Node names và types
- Layout/position hints

```json
"images": [
    {"node": "BgMain",   "type": "TextureRect",   "texture": "res://assets/{feature}/bg_main.png"},
    {"node": "BtnClose", "type": "TextureButton",  "texture_normal": "res://assets/{feature}/btn_close_normal.png"},
    {"node": "PanelBody","type": "NinePatchRect",  "texture": "res://assets/{feature}/panel_body.png"}
]
```

Dùng node tree thay vì list file thủ công — chính xác hơn, không bỏ sót.

### Yếu tố 2 — Signals cần ghép vào UI
Đọc từ `flow.md` và code `{feature}.gd`:
```json
"signals": [
    "item_selected(item_id: String)  → highlight selected item, emit to parent",
    "panel_closed()                  → play close animation then queue_free",
    "state_changed(State.LOADING)    → show spinner, hide body"
]
```
Format: `signal_name(params) → visual response`

### Yếu tố 3 — Interactions user sẽ thực hiện
Đọc từ `scenarios.yaml`:
```json
"interactions": [
    "tap item card → select + visual feedback",
    "tap X button → close panel",
    "scroll list → smooth scroll",
    "pull to refresh → loading state"
]
```

### Yếu tố 4 — Description + tự đề xuất
Kết hợp:
- Mô tả feature từ `overview.md` (nếu có)
- Observations từ preview scene
- Tự đề xuất của agent về UX improvements

```json
"description": "Panel hiển thị danh sách items với 4 states. Preview cho thấy layout dạng grid 3 cột. Đề xuất: thêm shimmer loading animation thay vì spinner đơn giản, card item nên có pressed state scale 0.95."
```

## Bước 2.5 — Chụp screenshot preview scene

Chụp ảnh layout thực tế để subagents suggest nhìn thấy UI thay vì chỉ đọc text.

### 2.5a — Static screenshot

Scene đã open từ Bước 1. Chụp ngay:

```
mcp__godot-editor__editor_get_screenshot → lưu vào specs/{feature}/art/screenshots/preview_static.png
```

Tạo folder trước:
```bash
mkdir -p specs/{feature}/art/screenshots
```

### 2.5b — Per-state screenshots

Đọc code `client/modules/{feature}/{feature}.gd`, tìm:
- `enum State { ... }` hoặc các constant dạng `STATE_*`
- Method `set_state(state)` hoặc `_set_state(state)`

Nếu tìm thấy → trigger từng state bằng `mcp__godot-editor__editor_run_gdscript`, chụp ảnh mỗi state:

```gdscript
# Ví dụ script inject để trigger state
var node = get_tree().get_root().find_child("*", true, false)
if node and node.has_method("set_state"):
    node.set_state({FeatureName}.State.LOADING)
```

Sau mỗi inject, dùng `mcp__godot-editor__editor_get_screenshot` lưu vào:
```
specs/{feature}/art/screenshots/preview_state_{state_name_lower}.png
```

Nếu inject fail hoặc không có state enum → chỉ dùng static screenshot, ghi note vào context.md: `"states: không trigger được — dùng static only"`.

### 2.5c — Danh sách screenshots

Giữ list `screenshots[]` cho Bước 4:
```
[
  "specs/{feature}/art/screenshots/preview_static.png",
  "specs/{feature}/art/screenshots/preview_state_loading.png",   // nếu có
  ...
]
```

---

## Bước 3 — Gen suggest-input.json

Ghi vào `specs/{feature}/art/suggest-input.json`:

```json
{
    "feature": "{feature}",
    "images": ["previews/{feature}/..."],
    "signals": ["signal_name(params) → visual response"],
    "interactions": ["action → feedback"],
    "description": "Mô tả + tự đề xuất của agent"
}
```

## Bước 4 — Bổ sung context (NEW)

Sau khi có node tree và code, extract thêm 3 sections vào `specs/{feature}/art/context.md`:

### COORDINATE_SYSTEM_ANCHORS
Đọc từ node tree (rect, position, size) và `metadata.jsonl`:
```markdown
## COORDINATE_SYSTEM_ANCHORS
- Screen target: [từ project settings hoặc metadata]
- Layout type: fullscreen / popup / overlay / inline
- Safe area: [có notch/home bar cần offset không]

| Node | Anchor preset | Pivot | Custom size | Ghi chú |
|------|-------------|-------|------------|---------|
| Root | full rect | — | — | |
| PanelBody | center | 0.5,0.5 | 800x1000 | popup |
| BtnClose | top-right | 1,0 | 60x60 | |
```

### SCENE_HIERARCHY_CONTEXT
```markdown
## SCENE_HIERARCHY_CONTEXT
- Scene này là: [popup / HUD overlay / inline panel / fullscreen]
- Opened by: [scene nào hoặc code nào gọi scene này]
- Opens child scenes: [danh sách nếu có]
- z-index so với game: [above HUD / below system / etc.]
- Multi-scene: [yes/no]
  - Nếu yes: list các sub-scenes cần tạo riêng
```

### UI_ELEMENTS_ANALYSIS
Đọc từ node tree + textures trong preview scene:
```markdown
## UI_ELEMENTS_ANALYSIS
| Element | Godot Node type | Vị trí tương đối | States | Asset dự kiến |
|---------|----------------|-----------------|--------|--------------|
| Background | TextureRect | fullscreen z=0 | — | bg_main.png |
| Panel | NinePatchRect | center z=1 | — | panel_body.png |
| Close btn | TextureButton | top-right | normal/hover/pressed | btn_close_*.png |
```

### VISUAL_REFERENCE_SCREENSHOTS
Từ list `screenshots[]` đã chụp ở Bước 2.5:
```markdown
## VISUAL_REFERENCE_SCREENSHOTS

| File | Mô tả |
|------|-------|
| specs/{feature}/art/screenshots/preview_static.png | Layout tổng thể (static) |
| specs/{feature}/art/screenshots/preview_state_loading.png | State LOADING |
| specs/{feature}/art/screenshots/preview_state_idle.png | State IDLE |
```

Nếu chỉ có static → chỉ ghi 1 row. Note lý do nếu không trigger được states.

---

## Bước 5 — Verify

- Node tree đã được đọc thành công (không null)?
- Tất cả signals trong `flow.md` được include?
- Interactions cover đủ `scenarios.yaml`?
- `context.md` có đủ 4 sections: COORDINATE_SYSTEM_ANCHORS, SCENE_HIERARCHY_CONTEXT, UI_ELEMENTS_ANALYSIS, VISUAL_REFERENCE_SCREENSHOTS?
- Folder `specs/{feature}/art/screenshots/` có ít nhất 1 file `preview_static.png`?

Báo về orchestrator: "`zgodot-art-explore` done → sẵn sàng chạy `zgodot-art-clarify`"
