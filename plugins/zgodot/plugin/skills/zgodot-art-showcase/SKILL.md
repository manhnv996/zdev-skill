---
name: zgodot-art-showcase
description: Tạo .showcase.gd per scene — extends production class, _test_* functions cho từng state/animation. Art showcase gọi method trực tiếp, không qua EventBus. Thường được gọi bởi agent zgodot:art.
user-invocable: false
---

# zgodot-art-showcase

Mục tiêu: với mỗi scene đã implement, viết `.showcase.gd` để visual test states, nodes, animations mà không cần chạy game thật. Ghi kết quả vào `showcase.md` tổ chức theo scene.

## Bước 1 — Load context

```
specs/{feature}/art/plan.md           → scene list + build order
specs/{feature}/art/plan-showcase.md  → showcase cases main scene (XxxRecv, fields, signals)
specs/{feature}/art/plan-test.md      → test checklist tổng
```

Chưa đọc `plan-{scene}.md` — đọc từng cái ở Bước 3 khi cần.

## Bước 2 — Xác định scenes cần showcase và loại

| Scene type | Cần showcase? | Loại | Lý do |
|-----------|--------------|------|-------|
| Main scene | **Bắt buộc** | **Loại 2 — Scene-level** | Kết nối full game flow: EventBus → GameService → visual |
| Sub-scene có states riêng | **Có** | **Loại 1 — Node-level** | Gọi method trực tiếp là đủ, không cần signal chain |
| Sub-scene thuần layout | **Không** | — | Visual test qua main scene là đủ |

## Bước 3 — Viết showcase per scene

Trước khi viết, đọc script có sẵn của scene (`mcp__godot-editor__script_read`) để xác nhận tên methods/signals thực tế — không gọi method không tồn tại.

Từ `plan-{scene}.md` extract:
- Bảng Wiring → signals/methods cần cover
- Cột "Visible khi" trong Node table → states cần test
- Bảng Animations → animations cần trigger

### Main scene — Loại 2 (full game logic)

Đọc `specs/{feature}/art/plan-showcase.md` — đã có sẵn XxxRecv class, fields cần set, GameService signal, art response expected. Không cần tự suy ra từ `context.md`.

```gdscript
# {feature}.showcase.gd
class_name {FeatureName}Showcase
extends {FeatureName}

# KHÔNG có @onready

func _test_{cmd}_{state}_default() -> void:
    var data := {XxxRecv}.new()
    data.xxx = ...
    GameService.board_xxx.emit(data)

func _test_{cmd}_{state}_loading() -> void:
    var data := {XxxRecv}.new()
    ...
    GameService.board_xxx.emit(data)
```

### Sub-scene có states — Loại 1 (gọi trực tiếp)

```gdscript
# item_card.showcase.gd
class_name ItemCardShowcase
extends ItemCard

# KHÔNG có @onready

func _test_normal() -> void:
    set_selected(false)

func _test_selected() -> void:
    set_selected(true)

func _test_select_flash() -> void:
    play_select_animation()
```

**Naming:** `_test_{cmd_nếu_có}_{state_hoặc_action}_{variant_nếu_cần}`

**Constraints bắt buộc** (từ `zgodot-showcase`):
- Không `@onready` — `set_script()` không re-run `_ready()`
- `extends` đúng production class của scene đó
- `class_name` theo pattern `{SceneName}Showcase`
- Production script không chứa `_test_*` nào
- `ShowcaseOverlay.attach_if_standalone(self)` ở cuối `_ready()` trong production script

## Bước 4 — Verify từng showcase file

Sau khi viết, chạy theo thứ tự:
1. `mcp__godot-editor__script_validate` — validate syntax
2. `mcp__godot-editor__editor_reload_project`
3. `mcp__godot-editor__scene_open` — mở production scene
4. `mcp__godot-editor__scene_play` — kiểm tra ShowcaseOverlay hiện đúng danh sách `_test_*`

Checklist:
- Tất cả states trong `plan-test.md` của scene đó có `_test_*`?
- Tất cả animations trong `plan-{scene}.md` có test case?
- Không có `@onready`?
- `extends` đúng production class?
- Console không có lỗi null ref / missing node?

## Bước 5 — Ghi showcase.md (tổ chức theo scene)

```markdown
# {Feature} — Art Showcase

## Scenes covered

### {feature}.tscn (main scene)
File: `client/modules/{feature}/{feature}.showcase.gd`

| Test case | _test_ function | Covers |
|-----------|----------------|--------|
| IDLE | _test_idle | ItemGrid visible, Spinner hidden |
| LOADING | _test_loading | Spinner visible + spin, ItemGrid hidden |
| EMPTY | _test_empty | EmptyState visible |
| ERROR | _test_error | ErrorLabel shake |
| panel_open | _test_panel_open | scale + fade animation |
| panel_close | _test_panel_close | fade → queue_free |

### item_card.tscn
File: `client/modules/{feature}/item_card.showcase.gd`

| Test case | _test_ function | Covers |
|-----------|----------------|--------|
| Normal | _test_unselected | CardBg default, SelectBorder hidden |
| Selected | _test_selected | SelectBorder visible + flash |

## Uncovered
- panel_header.tscn: thuần layout — visual test qua main scene
```

Cập nhật checklist: `art.showcase: done`

Báo về orchestrator: `"art-showcase done → sẵn sàng chạy art-review"`
