---
name: zgodot-art-plan
description: Đọc art-suggest (index + per-scene files) → gen plan.md (index + build order) + plan-{scene}.md (per scene, impl đọc khi làm) + plan-assets.md + plan-test.md. Thường được gọi bởi agent zgodot:art.
user-invocable: false
---

# zgodot-art-plan

Mục tiêu: dịch suggest thành plan thực thi — split per scene để impl chỉ load file của scene đang làm, không load thừa.

## Output files

```
specs/{feature}/art/
  plan.md              ← index: build order + task list tổng (impl đọc để biết làm gì tiếp)
  plan-{scene}.md      ← per scene: node table + animations + wiring (impl đọc khi làm scene đó)
  plan-assets.md       ← asset checklist tổng hợp (đọc ở task chuẩn bị assets)
  plan-showcase.md     ← showcase cases cho main scene: XxxRecv, fields, signals (showcase đọc)
  plan-test.md         ← test checklist (showcase đọc, impl không cần)
```

Mỗi task trong `plan.md` ghi rõ **file nào cần đọc** để impl không load thừa.

## Bước 1 — Verify input

```
specs/{feature}/art/art-suggest.md             → index (scene list, build order)
specs/{feature}/art/art-suggest-{scene}.md     → per scene (1 file mỗi scene)
specs/{feature}/art/art-suggest-assets.md      → asset checklist tổng
specs/{feature}/art/context.md                 → COORDINATE_SYSTEM_ANCHORS (nếu suggest thiếu)
specs/{feature}/design/flow.md                 → states
docs/rubrics/art-*.md + docs/rubrics/review/art-*.md → đọc TRƯỚC
docs/rules/art-conventions.md
```

**Gate:** Nếu thiếu `art-suggest.md` hoặc bất kỳ `art-suggest-{scene}.md` nào trong scene list → dừng, báo orchestrator: `"art-plan blocked — thiếu: [list file]"`

## Bước 2 — Đọc suggest index

Từ `art-suggest.md`, extract:

- **Scene list + build order** → thứ tự tasks trong `plan.md`
- **OPTIMIZATION_TIPS 🔴 HIGH** → thêm task riêng vào đầu task list
- **VISUAL_STATES_MATRIX** → gen `plan-test.md`

## Bước 3 — Gen plan-{scene}.md cho từng scene

Với mỗi scene trong build order, đọc `art-suggest-{scene}.md` và transform:

### Node table
Copy từ suggest. Bổ sung cột `Status [ ]` để impl check off khi xong.

### Effects & Animations → keyframe detail
Copy từ suggest. Nếu keyframe chưa đủ chi tiết (không có From/To/Duration cụ thể) → đánh dấu `⚠️ thiếu detail`.

### Wiring vào code có sẵn
Copy từ suggest. Thêm cột `Status [ ]`.

### OPTIMIZATION_TIPS scope scene này
Copy từ suggest. 🔴 HIGH → thêm vào task list scene. 🟡 MED → ghi chú trong node liên quan.

### Fix notes (section dành cho fix loop)
Để trống khi tạo. Orchestrator ghi vào đây khi showcase/review/grader phát hiện lỗi — impl đọc section này thay vì đọc lại toàn bộ file.

```markdown
## Fix notes
- [vòng 1] SelectBorder không flash: kiểm tra lại _play_select_flash(), easing sai TRANS_QUAD
```

### Showcase cases (chỉ main scene)
Không ghi vào `plan-{main_scene}.md` — tách riêng thành `plan-showcase.md` (xem Bước 3b).

Format file:

```markdown
# {scene}.tscn — Plan

Script: client/modules/{feature}/{scene}.gd
Build sau: [danh sách scenes phải xong trước, nếu có]

## Node table

| Node | Type | Parent | Anchor | Size | Art asset | NinePatch margins | Visible khi | Status |
|------|------|--------|--------|------|-----------|------------------|-------------|--------|
| Root | Control | — | full rect | — | — | — | always | [ ] |
| CardBg | NinePatchRect | Root | full rect | 370×370 | item_card_bg.png | T12 R12 B12 L12 | always | [ ] |

## Animations

| Node | Trigger | Effect | Keyframes | Easing | Status |
|------|---------|--------|-----------|--------|--------|
| SelectBorder | item tap | scale flash | 1.0→1.05→1.0 / 0.15s | TRANS_QUAD EASE_OUT | [ ] |

## Wiring

| Signal / Method | Tồn tại ở | Art response | Status |
|----------------|-----------|-------------|--------|
| item_selected(id) | item_card.gd | SelectBorder visible + flash | [ ] |

```

## Bước 3b — Gen plan-showcase.md (chỉ cho main scene)

Đọc `GODOT_CODE_STRUCTURE` trong `specs/{feature}/art/context.md`. Với mỗi signal nhận từ server (`board_xxx`), extract các variants (state, role, edge case) → gen test cases.

```markdown
# {Feature} — Showcase Cases

(showcase đọc file này, impl không cần)

Loại: Scene-level (Loại 2) — đi qua GameService → visual response.

| _test_ function | XxxRecv class | Fields cần set | GameService signal | Art response expected |
|----------------|--------------|---------------|-------------------|-----------------------|
| _test_2001_idle_default | InventoryRecv | items=[mock×3] | board_inventory | ItemGrid populated, Spinner hidden |
| _test_2001_loading | InventoryRecv | state=LOADING | board_inventory | Spinner visible + spin |
| _test_2001_empty | InventoryRecv | items=[] | board_inventory | EmptyState visible |
| _test_2001_error | InventoryRecv | error="timeout" | board_inventory | ErrorLabel shake |
```

Sub-scenes không có file này — dùng Loại 1, gọi method trực tiếp.

## Bước 4 — Gen plan-assets.md

Copy từ `art-suggest-assets.md`. Nếu NinePatch margins chưa có giá trị cụ thể → đánh dấu `⚠️ cần đo trước khi impl`.

```markdown
# {Feature} — Assets

| Scene | Node | File | Convention name | States | NinePatch margins | Status |
|-------|------|------|----------------|--------|------------------|--------|
| inventory.tscn | PanelBody | panel_body.png | panel_inventory_body.png | — | T20 R20 B20 L20 | [ ] |
| item_card.tscn | CardBg | item_card_bg.png | item_card_bg.png | normal/selected | T12 R12 B12 L12 | [ ] |
```

## Bước 5 — Gen plan-test.md

Từ `VISUAL_STATES_MATRIX` trong suggest index. Mỗi state × mỗi scene = 1 nhóm test case. 🟢 LOW optimization tips ghi ở cuối.

```markdown
# {Feature} — Test Checklist

(showcase đọc, impl không cần)

## States

- [ ] IDLE: Spinner hidden, ItemGrid visible, BtnClose visible
- [ ] LOADING: Spinner visible + animated, ItemGrid hidden
- [ ] EMPTY: EmptyState visible, ItemGrid hidden
- [ ] ERROR: ErrorLabel visible + shake, ItemGrid hidden

## Interactions

- [ ] Tap item card: SelectBorder flash, item highlighted
- [ ] Tap BtnClose: panel_close animation → queue_free

## Animations

- [ ] panel_open: scale + fade đúng easing, không giật
- [ ] panel_close: fade → queue_free không glitch
- [ ] Touch targets >= min size mọi interactive node
- [ ] Không Tween leak khi open/close nhanh

## Optimization (LOW flags từ suggest)

- [ ] ...
```

## Bước 6 — Gen plan.md (index)

```markdown
# {Feature} — Art Plan

## Build order (leaf → root)

| # | Scene | Depends on | Plan file |
|---|-------|-----------|-----------|
| 1 | item_card.tscn | — | plan-item_card.md |
| 2 | panel_header.tscn | — | plan-panel_header.md |
| 3 | inventory.tscn | 1, 2 | plan-inventory.md |

## Tasks

- [ ] 0. Chuẩn bị assets — đọc `plan-assets.md`
- [ ] 1. `item_card.tscn` — đọc `plan-item_card.md`
- [ ] 2. `panel_header.tscn` — đọc `plan-panel_header.md`
- [ ] 3. `inventory.tscn` — đọc `plan-inventory.md`
- [ ] 4. Integration: wire cross-scene signals (nếu có)

[OPT-HIGH tasks nếu có, thêm trước task 1]
```

## Bước 7 — Verify

- Mọi scene trong suggest đều có file `plan-{scene}.md`?
- Mọi node trong mỗi scene có đủ: type, anchor, asset, visible condition?
- Mọi animation có đủ keyframe detail (không có `⚠️ thiếu detail` còn sót)?
- Mọi wiring có đủ signal/method tên cụ thể từ code có sẵn?
- Build order đúng: leaf → root, dependencies không vòng?

Cập nhật checklist: `art.plan: done`

Báo về orchestrator: `"art-plan done → sẵn sàng chạy art-impl"`
