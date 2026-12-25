# Step 07 — Showcase + Verify ShowcaseOverlay

Mục tiêu: tạo `.showcase.gd` từ `ui.yaml` `states[]` của scene + verify `ShowcaseOverlay.attach_if_standalone(self)` trong production `.gd`. Chạy **per scene**, sau khi step 06 wire-rebind hoàn tất.

> **Scope = state catalog.** `states[]` cho các hình thái FSM (visible/error/empty/selected) — mỗi non-transient state sinh **một `_test_*`** để showcase hiện đủ mọi hình thái user thực sự thấy, không chỉ 1 ảnh "visible".

---

## Input từ tracker (wire-progress.yml, per scene)

```
scene_name:   <tên scene, snake_case>
surface_id:   <surface.id trong ui.yaml>
cocos_src:    <abs path đến Cocos JS source — từ tracker, KHÔNG đọc GDD>
wire:         done   # bắt buộc — step 07 chỉ chạy sau wire: done
showcase:     ~      # chưa set
```

Biến môi trường sẵn có (từ Step 01):

```
{godot_path}   # abs path đến Godot project root
{feature}      # tên feature
```

---

## Bước 1 — Kiểm tra tracker (re-run safety)

Đọc tracker. Nếu entry scene đã có `showcase: done` → **SKIP** toàn bộ step 07, báo orchestrator "showcase already done".

Nếu `wire: pending` → **STOP**: "Scene `{scene_name}` chưa `wire: done` — step 06 phải pass wire-blocking checklist trước khi tạo showcase."

---

## Bước 2 — Đọc ui.yaml states[] cho scene

Mở `specs/{feature}/design/ui.yaml`, tìm surface có `id: {surface_id}`:

```yaml
surfaces:
  - id: {surface_id}
    states:
      - { id: STATE_A, gdd_ref: ..., desc: ..., shows: [...], cite: ... }
      - { id: STATE_B, ... }
```

Thu thập **toàn bộ `states[]`** của surface này.

### Phân loại states: test vs skip

**Test** (tạo `_test_*`): states có visual phân biệt — thường là `error`, `loading`, `empty`, `has_items`, `selected`, `disabled`, `promo`, v.v.

**Skip** (không tạo `_test_*`): transient states — `idle`, `confirmed`, `dismissed`, `pending`, `transitioning`, hoặc bất kỳ state nào mà desc/shows cho thấy đây là trạng thái thoáng qua (không có visual layout để test).

> Khi không chắc state nào là transient: đọc `desc` và `shows` trong `ui.yaml`. Nếu desc ghi "transitioning", "waiting for response", "momentary" hoặc `shows` rỗng/không rõ → skip. Nếu có element names cụ thể trong `shows` → test.

### Dead UI check (TRƯỚC khi viết `_test_*`)

Với mỗi state sẽ test, kiểm tra node refs từ **Cocos source** (dùng `cocos_src` từ tracker):

```bash
# {cocos_src_dir} = dirname của cocos_src trong tracker
grep -rn "{nodeNameCamelCase}\|{nodeNameSnake}" "$(dirname '{cocos_src}')/"
```

Nếu 0 refs trong Cocos source → **dead UI**:
- Skip showcase test cho state/node đó.
- Ghi vào gap report section "Dead UI" với note "0 refs in Cocos source at `$(dirname {cocos_src})`".
- **KHÔNG** cố fix dead UI — document only.

---

## Bước 3 — Lấy class_name để extends

```bash
grep -n "class_name" "client/modules/{feature}/scenes/{scene}.gd"
```

Lấy literal string sau `class_name` (vd `OfferSystemGuiBase`). Đây là tên class mà `.showcase.gd` phải `extends` — **match chính xác**, không tự suy hoặc rename.

Nếu production `.gd` không có `class_name` → **STOP**: "Production `.gd` cho `{scene_name}` thiếu `class_name` — step 06 (wire-rebind) chưa hoàn chỉnh. Fix `class_name` trước khi tạo showcase."

---

## Bước 4 — Tạo .showcase.gd

Path: `client/modules/{feature}/scenes/{scene}.showcase.gd`

```gdscript
class_name {ClassName}Showcase
extends {ClassName}

# KHÔNG dùng @onready — set_script không re-run _ready, @onready sẽ null


func _test_{state_id_snake}_{detail}() -> void:
	# Gọi methods trên production class để đẩy scene vào state này.
	# Vd: show_error("Lỗi kết nối")
	pass


# ... một _test_* per non-transient state trong states[]
```

**Quy tắc bắt buộc:**

- `extends {ClassName}` — literal match class_name từ production `.gd` (bước 3). Sai → ShowcaseOverlay swap script fail runtime.
- **1 `_test_*` per non-transient state** trong `ui.yaml states[]` — không dư, không thiếu.
- **KHÔNG tạo test cho**: (a) transient states, (b) dead UI states/nodes đã xác định ở bước 2.
- **KHÔNG dùng `@onready`** trong showcase — `set_script` không re-run `_ready`, `@onready` sẽ null.
- Body của mỗi `_test_*`: gọi method production class để set state (vd `show_for_items([...])`, `show_error(...)`) — nếu chưa biết method cụ thể, để `pass` + comment `# TODO: call <method> để set state`.
- Tên function: `_test_{state_id_snake}_{short_desc}` (vd state `SURFACEA.ERROR` → `_test_error_network_fail`).

---

## Bước 5 — Verify ShowcaseOverlay attach (FORCING FUNCTION)

**BẮT BUỘC trước khi mark `showcase: done`.** Không có line này thì standalone scene không discover được `.showcase.gd` → showcase không chạy.

```bash
grep -n "ShowcaseOverlay\.attach_if_standalone(self)" "client/modules/{feature}/scenes/{scene}.gd"
```

### 3 cases:

| Kết quả grep | Action |
|---|---|
| 1 match nằm trong `_ready()` | PASS — tiếp tục bước 6 |
| 0 match | **INJECT** dòng `	ShowcaseOverlay.attach_if_standalone(self)` vào cuối `_ready()` của production `.gd`. Nếu `_ready()` chưa có → tạo. Re-grep để verify (1 match) trước khi tiếp tục. |
| Match ngoài `_ready()` (vd trong `_init()`, function khác) | SAI scope → **di chuyển** vào cuối `_ready()`. ShowcaseOverlay yêu cầu đúng `_ready()` để swap script sau khi node enter tree. Re-grep verify. |

**Class name match check (double-verify):**

```bash
grep -n "^class_name" "client/modules/{feature}/scenes/{scene}.gd"
grep -n "^extends" "client/modules/{feature}/scenes/{scene}.showcase.gd"
```

- Production: `class_name X` → Showcase phải: `extends X` (cùng token, không khoảng trắng dư).
- Không khớp → fix `.showcase.gd extends` cho đúng trước khi tiếp tục.

---

## Bước 6 — Resolve showcase-blocking gaps (từ step 06)

Step 06 (wire-rebind) có thể đã log các gap `SHOWCASE-BLOCKING` vào `wire-gap-report.md`. Đọc section Gaps của gap report, lọc các item thuộc scene này có label `SHOWCASE-BLOCKING`.

Với mỗi showcase-blocking gap:
- Resolve nếu có thể trong step này (vd thêm signal expose method, thêm setter).
- Nếu không resolve được: ghi vào notes tracker `showcase: pending — <lý do>`, KHÔNG mark `showcase: done`.

---

## Bước 7 — Gate `showcase: done`

Mark `showcase: done` CHỈ khi **đủ 3 điều kiện** (fail 1 → `showcase: pending`):

1. `.showcase.gd` đã tạo tại `client/modules/{feature}/scenes/{scene}.showcase.gd` với `extends {ClassName}` match literal `class_name` của production `.gd`.
2. `ShowcaseOverlay.attach_if_standalone(self)` verified trong `_ready()` của production `.gd` (grep confirm — 1 match, đúng vị trí).
3. Mọi showcase-blocking gaps từ step 06 đã resolved (hoặc không có).

Khi pass:

```yaml
# wire-progress.yml entry cập nhật
{scene_name}:
  wire: done
  showcase: done   # CHỈ set khi đủ 3 điều kiện trên
  verify: pending  # user set sau khi run editor
  notes: "showcase: S state-tests (skip M transient, K dead-UI)"
```

Khi fail:

```yaml
{scene_name}:
  showcase: pending   # ghi rõ lý do trong notes
  notes: "showcase pending — <lý do cụ thể>"
```

---

## Quy tắc bất biến

1. **Scope showcase = `ui.yaml states[]`**. `cocos_src` từ tracker chỉ dùng cho dead-UI grep.
2. **`extends` phải match literal `class_name`** — kiểm tra bằng grep, không tin agent claim.
3. **ShowcaseOverlay verify bằng grep** — grep confirm 1 match trong `_ready()`. Nếu 0 match → inject + re-grep. Không bỏ qua bước này.
4. **Dead UI check dùng `cocos_src` từ tracker** — KHÔNG hardcode path.
5. **KHÔNG `@onready` trong showcase** — `set_script` không re-run `_ready`.

---

## Red flags — STOP

- `extends` trong showcase khác `class_name` trong production `.gd`
- Tạo `_test_*` cho transient state (`idle`, `confirmed`, `dismissed`)
- Tạo `_test_*` cho state không có trong `ui.yaml states[]` của surface này
- Dùng `@onready` trong `.showcase.gd`
- Bỏ qua bước verify ShowcaseOverlay (bước 5)
- Mark `showcase: done` khi còn showcase-blocking gap chưa resolve

---

## Exit condition

Step 07 kết thúc thành công khi:

- `.showcase.gd` đã tạo tại đúng path với `extends {ClassName}` (literal match).
- `ShowcaseOverlay.attach_if_standalone(self)` verified trong `_ready()` production `.gd` (grep confirm).
- Showcase-blocking gaps resolved (hoặc notes tracker ghi rõ lý do pending).
- Tracker updated với `showcase: done` (hoặc `showcase: pending` kèm notes).
- Gap report updated (dead UI, showcase-blocking status).

→ Báo orchestrator: "Step 07 (showcase) done cho `{scene_name}` — showcase: {done|pending}. Tiếp tục scene tiếp theo hoặc Step 08 nếu hết scenes."
