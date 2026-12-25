---
name: zgodot-art-impl
description: Implement art theo plan per scene: tạo/sửa .tscn, assign textures, wire vào code có sẵn, setup animations. Mỗi scene đọc plan-{scene}.md riêng. Thường được gọi bởi agent zgodot:art.
user-invocable: false
---

# zgodot-art-impl

Mục tiêu: implement từng scene theo thứ tự leaf → root trong `plan.md`. Mỗi scene chỉ đọc `plan-{scene}.md` — không load thừa.

## Bước 1 — Load plan index

Đọc `specs/{feature}/art/plan.md`:
- Lấy task list + build order
- Tìm task đầu tiên chưa done `[ ]`

Không đọc gì thêm ở bước này.

## Bước 2 — Loop: implement từng task

Lặp cho đến khi hết task trong `plan.md`:

```
1. Đánh dấu task đang làm: [→]
2. Đọc file tương ứng (xem bảng dưới)
3. Nếu plan-{scene}.md có section "## Fix notes" → đọc notes đó TRƯỚC, chỉ fix đúng vấn đề được ghi
4. Implement (hoặc fix)
5. Self-check
6. Đánh dấu done: [x], xóa Fix notes nếu đã fix xong
7. Sang task tiếp theo
```

| Task | File cần đọc |
|------|-------------|
| Chuẩn bị assets | `plan-assets.md` |
| Build scene {name} | `plan-{name}.md` |
| Integration cross-scene | `plan.md` phần Integration |

**Không đọc `art-suggest.md` trong lúc impl** — mọi thứ đã được plan distill, đọc suggest là load thừa.

## Bước 3 — Implement scene (đọc plan-{scene}.md)

Với mỗi scene, thực hiện theo thứ tự:

### 3a — Tạo node tree từ Node table

Xây node tree theo đúng thứ tự trong bảng (parent trước, child sau). Với mỗi node:
- Set type, parent, anchor, size theo plan
- Assign art asset nếu có
- Set NinePatch margins nếu có
- Set `visible = false` nếu cột "Visible khi" không phải `always`

```
# client/modules/{feature}/{scene}.tscn

[ext_resource type="Script" path="res://modules/{feature}/{scene}.gd" id="1"]
[ext_resource type="Texture2D" path="res://assets/{feature}/item_card_bg.png" id="2"]

[node name="ItemCard" type="Control"]
script = ExtResource("1")

[node name="CardBg" type="NinePatchRect" parent="."]
texture = ExtResource("2")
patch_margin_left = 12
patch_margin_right = 12
patch_margin_top = 12
patch_margin_bottom = 12
```

Nếu scene là leaf (sub-scene) → script đã tồn tại, attach bằng `ext_resource`.
Nếu scene là main → instantiate sub-scenes bằng `instance=ExtResource(...)`.

### 3b — Wire vào code có sẵn (đọc bảng Wiring)

Với mỗi row trong bảng Wiring của `plan-{scene}.md`:
- Đọc script có sẵn để hiểu signature thực tế
- Connect signal hoặc gọi method theo đúng tên trong code — không đổi tên, không thêm method mới trừ khi plan ghi rõ

```gdscript
# Ví dụ: connect signal trong _ready()
func _ready() -> void:
    item_selected.connect(_on_item_selected)

func _on_item_selected(id: String) -> void:
    # art response: SelectBorder visible + flash
    %SelectBorder.visible = true
    _play_select_flash()
```

### 3c — State visibility

Từ cột "Visible khi" trong Node table, gen `_update_visibility()`:

```gdscript
func _update_visibility() -> void:
    %Spinner.visible = (_state == State.LOADING)
    %EmptyState.visible = (_state == State.EMPTY)
    %ErrorLabel.visible = (_state == State.ERROR)
    %Body.visible = (_state == State.IDLE)
```

### 3d — Animations (đọc bảng Animations)

Với mỗi row trong bảng Animations của `plan-{scene}.md`, implement Tween:

```gdscript
func _play_select_flash() -> void:
    var tw := create_tween()
    tw.tween_property(%SelectBorder, "scale", Vector2(1.05, 1.05), 0.075)\
      .set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
    tw.tween_property(%SelectBorder, "scale", Vector2(1.0, 1.0), 0.075)\
      .set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
```

Không bịa easing — dùng đúng TransitionType + EaseType từ plan.

## Bước 4 — Self-check sau mỗi scene

Sau khi implement xong 1 scene, theo thứ tự:

1. `mcp__godot-editor__editor_reload_project` — reload để Godot nhận file mới / thay đổi
2. `mcp__godot-editor__script_validate` — validate script attach vào scene, kiểm tra lỗi parse
3. `mcp__godot-editor__scene_open` với path cụ thể của scene vừa làm
4. `mcp__godot-editor__scene_play` — chạy thử

Nếu bước nào có lỗi → fix ngay, không chạy bước tiếp theo.

- Không có lỗi missing resource / null ref trong console?
- Asset paths tồn tại, đúng convention name?
- Tất cả texture states được assign?
- `@onready` vars match node names trong scene?
- Z-order đúng (background dưới, UI trên)?
- Visible conditions đúng với từng state?
- Animations chạy đúng easing, không giật?

Fix ngay trước khi sang scene tiếp theo. Đánh dấu `[x]` trong `plan.md` chỉ khi self-check pass.

## Bước 5 — Integration (nếu multi-scene)

Sau khi tất cả scenes done, kiểm tra cross-scene:
- Sub-scenes instantiate đúng trong main scene?
- Signals cross-scene được connect?
- Không có node name conflict?

Cập nhật checklist: `art.impl: done`

Báo về orchestrator: `"zgodot-art-impl done → sẵn sàng chạy zgodot-art-showcase"`
