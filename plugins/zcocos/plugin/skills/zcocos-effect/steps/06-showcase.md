# Step 06 — Showcase (per scene)

Mục tiêu: thêm effect playback vào `{scene}.showcase.gd` đã có (từ art phase) để verify visual. Chạy **per scene**.

---

## Bước 1 — Locate showcase

Controller `{scene}.gd` → showcase `{scene}.showcase.gd` cùng thư mục (tạo bởi art phase).

- **Không tồn tại** → ghi note "no showcase from art"; skip (KHÔNG tạo mới — art phase sở hữu showcase scaffolding).

---

## Bước 2 — Thêm effect test

Với mỗi effect đã apply, thêm 1 `_test_*` method playback effect (không cần server data):

```gdscript
func _test_play_appear_slidein() -> void:
	# [effect] cite: src/modules/login/graphics/SceneLogin.js:121
	var node := _find("img_bg_right")
	if node == null:
		return
	var t := create_tween()
	t.set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_SINE)
	t.tween_property(node, "position", Vector2(ORIGIN_X, -ORIGIN_Y), 0.5)
```

- Tên `_test_*` để ShowcaseOverlay tự liệt kê (giống art showcase convention).
- Re-run: skip nếu method cùng cite đã tồn tại.

---

## Exit condition

- Mỗi effect có `_test_*` playback trong showcase (nếu showcase tồn tại).
- Set `showcase: done` trong tracker cho scene.

→ Sang scene kế (Step 03) hoặc Step 07 nếu hết scene.
