# Step 05 — Apply (per scene)

Mục tiêu: chèn Godot effect code từ Step 04 vào controller `.gd` tại transition point. Chạy **per scene**.

---

## Bước 1 — Xác định transition point

Mỗi Cocos action chạy tại một điểm — map sang method `.gd` có sẵn:

| Cocos trigger | Godot method (có sẵn từ code/art phase) |
|---|---|
| `onEnter` / `onEnterTransitionDidFinish` | `_ready()` hoặc `_on_show()` |
| Trong button handler | handler tương ứng (`_on_btn_*_pressed`) |
| Response/callback | method xử lý response đã có |

- **Method không tồn tại** → KHÔNG tự tạo method mới tuỳ tiện. Dùng `_ready()` làm fallback cho onEnter-class effect; với handler/response không rõ → STOP, hỏi user method nào.

---

## Bước 2 — Chèn code

Trong method đích, chèn block effect với marker:

```gdscript
	# [effect] cite: src/modules/login/graphics/SceneLogin.js:121
	var _t := create_tween()
	_t.set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_SINE)
	_t.tween_property(img_bg_right, "position", Vector2(ORIGIN_X, -ORIGIN_Y), 0.5)
```

Quy tắc:
- Resolve node bằng pattern `.gd` đang dùng (vd `_find("img_bg_right")` nếu controller dùng `_find`, hoặc `@onready` nếu có). Khớp convention file hiện tại.
- Null-guard giống code phase (`if node != null:`).
- KHÔNG chạy effect trong test/mock/showcase: bọc bằng guard nếu controller có (vd `if not SceneService.mock_mode:`), theo pattern `_should_auto_show_dev_form` trong scene_login.gd.

---

## Bước 3 — Re-run safety

Trước khi chèn: grep marker `# [effect] cite: {same cite}` trong `.gd`.
- Đã có → skip (idempotent), KHÔNG chèn trùng.

---

## Bước 4 — Không phá code phase

- CHỈ thêm dòng. KHÔNG xoá/sửa logic handler hiện có.
- KHÔNG sửa `.tscn` ported (tween là code).

---

## Bước 4a — Replay safety (tween mutates pre-existing state)

**Đọc:** `specs/ARCHITECTURE.md` § Animation replay safety pattern — lấy tên cache var + key + 2 helper signatures từ project-locked bullets. KHÔNG hardcode tên từ doc khác.

**Áp khi:** tween mutate `position`/`scale`/`modulate`/`visible` + fire > 1 lần (re-render, button replay, response callback). Skip criteria: xem bullet trong section.

**Cách:**
1. Bullet "Ref" có path thật → cache var + 2 helper đã lock; copy signature + body từ ref impl vào controller (nếu chưa có). KHÔNG đổi tên.
2. Bullet "Ref" = `[⚠ TBD]` → controller này first-port: tự chọn tên + signature, implement, RỒI update bullets trong ARCHITECTURE + thêm entry § Project-specific decisions (ngày + lý do).
3. Mỗi effect func mutate state: gọi capture-rest lần đầu → kill-tween → snap node về rest → apply offset entrance → `create_tween()` lưu vào entry (key tween theo convention bullet).
4. Test: showcase/replay 2-3 lần, assert final = rest. Không có showcase → skip.

> § absent → STOP, suggest chạy `/zcocos:design mode: overview`.

---

## Bước 4b — Spine mount (nếu có spine ported)

Chèn 1 method mount + gọi tại transition point (thường `_ready`, gated `mock_mode`). Nhiều spine cùng scene → gom 1 dict + 1 helper.

**Đọc trước khi code:** `specs/ARCHITECTURE.md` § Spine animation pattern. Bullet "Wrapper class" cho biết class name + path; bullets "Constructor + skeleton build" / "Playback API" / "Skin / localize API" / "Touch handling" cho biết signature đúng. Mount method PHẢI dùng wrapper đó — KHÔNG gọi native runtime API trực tiếp.

- **Template:** `templates/spine_mount.gd.tmpl` — starter có placeholder cho wrapper class. Copy method `_mount_spines()` + dict `_SPINES` vào controller `.gd`. Replace placeholder `<WrapperClass>` bằng tên class thật từ § Spine animation pattern. Điền `_SPINES` từ các spine THỰC của scene; xoá dòng placeholder, KHÔNG hardcode tên bịa.
- Gọi trong `_ready`: `if not SceneService.mock_mode: _mount_spines()` (bỏ qua trong test).
- Marker `# [effect] cite:` trỏ Cocos `play()` site.
- **Headless guard:** dùng short-circuit idiom documented trong bullet "Headless / runtime-absent short-circuit" — `.gd` phải compile cả khi runtime addon vắng.
- **Ẩn placeholder:** Cocos thường ẩn art placeholder khi swap spine vào (đọc source). Ẩn placeholder đó. KHÔNG dời spine tới rect của placeholder.
- **Vị trí spine:** đặt tại **origin host** + offset = Cocos skeleton position call (Y-flip), đọc từ source; thường `Vector2.ZERO` vì host đã đúng vị trí trong `.tscn`. ĐỪNG dùng rect-center của placeholder (sẽ lệch). Nếu Cocos **dời chính host container** lúc runtime → port riêng phần dời layout đó, KHÔNG nhét vào offset spine.
- **Skin + localize (Pattern 18 #5):** source có `setSkinLocalize` → MUST port qua wrapper localize API documented trong bullet "Skin / localize API". Register full locale-skin map, apply cho current locale TRƯỚC `play` để skin active đúng từ frame đầu (method name từ bullet, KHÔNG hardcode). Wire wrapper với locale-change signal (cùng bullet → re-apply signal:connect site) để re-apply trên language change. **KHÔNG default-skin fallback** — non-English builds sẽ ship wrong skin silent.
- **Touch (Pattern 18 #6):** source có touch listener → đọc bullet "Touch handling" cho overlay convention. Spine không interactive → không cần. Target chưa port → handler TODO guarded.
- **Test:** tạo `client/tests/{feature}/unit/test_{feature}_spine_fx.gd` — gọi `_mount_spines()` trên instance với stub child nodes (KHÔNG add vào tree để tránh full wiring), assert wrapper mounted theo API documented trong § Spine animation pattern (skeleton node name + skeleton-data-set check). Guard đầu test theo bullet "Headless / runtime-absent short-circuit".

---

## Exit condition

- Mọi `ported[]` entry đã chèn vào `.gd` với marker.
- Set `apply: done` trong tracker cho scene.

→ Tiếp Step 06 (showcase).
