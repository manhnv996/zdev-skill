# Step 08 — Finalize Reports + Summary + Re-render PROJECT.md

Mục tiêu: chạy **1 lần** sau khi toàn bộ scenes đã qua vòng lặp per-scene (steps 03–07). Finalize tracker, viết gap report đầy đủ, in summary, re-render `specs/PROJECT.md`.

---

## Input

```
{feature}          # tên feature
{godot_path}       # abs path đến Godot project root
wire-progress.yml  # specs/{feature}/art/wire-progress.yml — đã update sau từng scene
```

Không đọc GDD. Không đọc file ngoài `ui.yaml`, `wire-progress.yml`, và các outputs đã tạo trong art phase.

---

## Bước 1 — Finalize wire-progress.yml

Đọc `specs/{feature}/art/wire-progress.yml`. Verify tracker có đủ fields cho mỗi scene đã xử lý:

```yaml
feature: {feature}
scenes:
  {scene_name}:
    cocos_json:  "..."          # traced ở step 03; null cho sprite-only
    cocos_src:   "..."          # abs path Cocos JS source, derive từ ui.yaml surface.cite
    tscn_path:   "..."          # abs path ported .tscn tại client/assets/
    tscn:        existing | converted | mismatched
    kind:        composite | sprite-only | facade | variant
    deps:        [...]          # list deps (snake_case scene names)
    ported_res:                 # từ step 04 port_res_for_json.py manifest
      count: N
      ported: [...]             # list paths ported thành công
      missing: [...]            # list refs referenced trong JSON nhưng không tìm thấy trên disk
    wire:        done | pending
    showcase:    done | pending
    verify:      pending        # KHÔNG bao giờ agent tự set done — xem quy tắc bên dưới
    notes:       "..."
```

**Quy tắc 3 fields độc lập:**

| Field | Gate | Ai set |
|---|---|---|
| `wire: done` | CHỈ set khi wire-blocking checklist (step 06) pass đủ. Còn wire-blocking gap = `wire: pending`. Showcase-blocking + visual-polish không block. | Agent (step 06) |
| `showcase: done` | CHỈ set khi đủ 3 điều kiện: (1) `.showcase.gd` tạo với `extends` match literal `class_name`; (2) `ShowcaseOverlay.attach_if_standalone(self)` verified trong `_ready()` bằng grep; (3) showcase-blocking gaps resolved. | Agent (step 07) |
| `verify: done` | **CHỈ user set** — sau khi user mở wrapper `.tscn` standalone trong Godot editor, click qua `_test_*` trong ShowcaseOverlay, confirm visual đúng design. **Agent KHÔNG BAO GIỜ tự set `verify: done`.** | User (sau editor run) |

Nếu field nào còn thiếu trong tracker → điền giá trị mặc định (`pending`, `null`, `[]`) và ghi note "auto-filled by step 08".

---

## Bước 2 — Viết wire-gap-report.md

Path: `specs/{feature}/art/wire-gap-report.md`

Dùng template tại `plugins/zcocos/skills/zcocos-art/templates/wire-gap-report.template.md` (render từ tracker + gap data đã collect qua các steps per-scene).

Cấu trúc report:

### Section: Wired

Bảng mapping `.gd` ↔ ported `.tscn` cho mọi scene đã wire:

| Scene | Controller .gd | Ported .tscn | Wire status |
|---|---|---|---|
| `{scene_name}` | `client/modules/{feature}/scenes/{scene}.gd` | `{tscn_path}` | done / pending |

### Section: Gaps

List mọi gap đã identify trong step 06 (gap analysis), phân loại:

| Scene | Node | Gap type | Description | Status |
|---|---|---|---|---|
| `{scene}` | `{node}` | WIRE-BLOCKING / SHOWCASE-BLOCKING / VISUAL-POLISH | `{desc}` | resolved / pending / deferred |

### Section: Dead UI

Nodes có trong ported `.tscn` nhưng Cocos source không ref (0 refs, xác định ở step 07 dead-UI check):

| Scene | Node | Cocos source checked | Notes |
|---|---|---|---|
| `{scene}` | `{node}` | `$(dirname {cocos_src})/` | "0 refs — dead UI, no showcase test" |

### Section: Ported resources

Từ `ported_res` field trong tracker (step 04 `port_res_for_json.py` manifest) — tổng hợp cho mọi scenes:

| Scene | Ported count | Missing count | Missing refs |
|---|---|---|---|
| `{scene}` | N | M | `[list paths referenced nhưng không tìm thấy trên disk]` |

Missing refs → cần user cung cấp file hoặc xác nhận skip (texture chưa port, out-of-scope asset).

### Section: Showcase

| Scene | Test count | Skipped (transient) | Skipped (dead UI) | Showcase status |
|---|---|---|---|---|
| `{scene}` | N | M | K | done / pending |

### Section: Verify

| Scene | Verify status | Notes |
|---|---|---|
| `{scene}` | pending | "Chờ user mở editor + click qua _test_* trong ShowcaseOverlay" |

> **`verify: done` CHỈ user set** — agent KHÔNG điền vào cột này.

---

## Bước 3 — In summary block

```
✓ art done — {feature}

Scenes processed: N
  Converted (new .tscn):  X
  Already converted:      Y
  Wired (this run):       Z
  Already wired:          W
  Skipped (out-of-scope): K
  Failed (wire: pending): F  ← list tên scene + lý do

Reports:
  specs/{feature}/art/wire-progress.yml
  specs/{feature}/art/wire-gap-report.md

Pending (chờ user verify trong Godot editor):
  - {scene_a} (verify: pending)
  - {scene_b} (verify: pending)
  ...

Bước tiếp:
  - Mở từng wrapper .tscn trong editor → click qua _test_* trong ShowcaseOverlay
  - Verify visual khớp design cho từng test
  - Set verify: done trong wire-progress.yml sau khi pass
```

Đếm từ tracker:
- **Converted**: `tscn: converted`
- **Already converted**: `tscn: existing` hoặc `tscn: mismatched`
- **Wired**: `wire: done` (set trong run này — so sánh với trạng thái đầu nếu có)
- **Already wired**: `wire: done` từ run trước (skip ở step 06)
- **Skipped**: scene có flag `out_of_scope` hoặc `dropped` trong `ui.yaml`
- **Failed**: `wire: pending` sau khi step 06 đã chạy

---

## Bước 4 — Re-render specs/PROJECT.md

Sau khi gap report và tracker đã finalize, re-render `specs/PROJECT.md`:

```bash
py -3 <plugin-root>/skills/zcocos-design/scripts/render_project_md.py --cwd <cwd>
```

Trong đó:
- `<plugin-root>` = abs path đến `plugins/zcocos/` (từ `.zcocos.local.json` hoặc derive từ `{godot_path}`)
- `<cwd>` = `{godot_path}`

> **Lưu ý:** Bước re-render này chạy sau khi `checklist.yml` đã được updated với `art.*: done`. Nếu `checklist.yml` chưa update → re-render vẫn chạy (feature catalog refresh), nhưng nhắc user cập nhật checklist thủ công.

Behavior giống design và code phases — feature catalog refreshes, decisions block preserved.

---

## Exit condition

Step 08 kết thúc thành công khi:

- `specs/{feature}/art/wire-progress.yml` đã finalize với đủ fields mọi scene.
- `specs/{feature}/art/wire-gap-report.md` đã viết với đủ 6 sections (Wired, Gaps, Dead UI, Ported resources, Showcase, Verify).
- Summary block đã in với counts chính xác + pending list.
- `render_project_md.py` đã chạy thành công (hoặc log lỗi nếu script không tìm thấy).

→ Báo user: "Art phase `{feature}` hoàn tất. Xem summary trên. Mở editor verify các scene `verify: pending` và set `verify: done` trong tracker khi pass."
