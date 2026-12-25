# Rubric — Showcase Review

> Dùng để review `.showcase.gd` files sau khi Implementer hoàn thành.
> Reviewer nhận ONLY artifacts + rubric này — không nhận implementation reasoning.
> Threshold: **95/100** để pass.

---

## Scoring Dimensions

### 1. Mock Correctness (30%)

Showcase phải mock từ đúng tầng — KHÔNG emit event signal trực tiếp.

| Score | Criteria |
|-------|----------|
| 10 | Tất cả `_test_*` bắt đầu bằng `XxxRecv.new()` + `GameService.board_xxx.emit(data)` — full chain |
| 8 | Phần lớn đúng, 1-2 test emit trực tiếp nhưng không ảnh hưởng state |
| 6 | Một số test emit event signal trực tiếp (`_bus_*.emit(ev)`) thay vì qua GameService |
| 4 | Phần lớn emit event trực tiếp — skip logic layer |
| 2 | Toàn bộ mock sai tầng |

**Rule:** `_bus_*.emit(ev)` trực tiếp = sai. Phải đi qua `GameService.board_xxx.emit(data)` để update GameState trước khi cutscene chạy.

---

### 2. Role Coverage (25%)

Mỗi CMD có N roles — showcase PHẢI cover đủ tất cả perspectives.

| Loại CMD | Required cases tối thiểu |
|----------|--------------------------|
| 1 role (gửi cho 1 player) | myplayer + edge cases |
| 2 roles (action + target) | i_am_action + i_am_target + other_to_other |
| 2 roles với ok/fail | 6 cases (3 roles × 2 outcomes) |

| Score | Criteria |
|-------|----------|
| 10 | Cover đủ mọi role × outcome combination |
| 8 | Thiếu 1 case nhỏ (vd: other_to_other) nhưng happy path đủ |
| 6 | Chỉ có myplayer, thiếu i_am_target + other_to_other |
| 4 | Chỉ có 1-2 cases, thiếu phần lớn roles |
| 2 | 1 case duy nhất |

---

### 3. Showcase Type Correctness (20%)

Xác định đúng loại showcase và đặt đúng chỗ.

| Loại | Điều kiện | File đặt |
|------|-----------|----------|
| **Loại 1 — Node-level** | Test visual của node đơn lẻ, không cần signal chain | `.showcase.gd` của chính node |
| **Loại 2 — Scene-level** | Test full flow EventBus → Wiring → ActionQueue → UI | `.showcase.gd` của **scene chính** |

| Score | Criteria |
|-------|----------|
| 10 | Đúng loại, đặt đúng file, `_test_*` emit đúng tầng cho loại đó |
| 8 | Loại đúng nhưng 1-2 function emit sai (vd: gọi cutscene trực tiếp trong Loại 2) |
| 6 | Đặt nhầm file (Loại 2 trong node showcase thay vì scene chính) |
| 2 | Sai loại hoàn toàn |

---

### 4. Code Constraints (15%)

`.showcase.gd` PHẢI tuân các ràng buộc kỹ thuật bắt buộc.

| Constraint | Mô tả |
|-----------|-------|
| Không có `@onready` | `set_script()` không re-run `_ready()` → `@onready` = null |
| `extends` đúng class | Phải `extends ProductionClass`, không extends base class |
| `class_name` đúng pattern | `{ProductionClass}Showcase` |
| Không có `_test_*` trong production script | Production script sạch 100% |
| `ShowcaseOverlay.attach_if_standalone(self)` trong production `_ready()` | Bắt buộc để overlay hiện |

| Score | Criteria |
|-------|----------|
| 10 | Tất cả constraints đều đúng |
| 7 | 1 vi phạm nhỏ (vd: class_name sai pattern) |
| 4 | `@onready` vars có mặt, hoặc extends sai class |
| 2 | Nhiều vi phạm nghiêm trọng |

---

### 5. Naming & Labeling (10%)

`_test_*` function names phải đủ thông tin để nhận biết trong ShowcaseOverlay.

**Pattern chuẩn:** `_test_{CMD}_{signal_name}_{scenario}`

Ví dụ:
- `_test_2018_steal_card_i_steal` ✓
- `_test_2018_steal_card_other_steals_me` ✓
- `_test_steal` ✗ (thiếu CMD number + scenario)

| Score | Criteria |
|-------|----------|
| 10 | Tất cả có CMD number + signal name + scenario |
| 8 | Phần lớn đúng, 1-2 thiếu scenario |
| 6 | Có CMD number nhưng thiếu scenario |
| 4 | Tên chung chung, không rõ CMD hay scenario |
| 2 | Không theo convention |

---

## Scoring Formula

```
score = (mock_correctness * 0.30) + (role_coverage * 0.25) + (showcase_type * 0.20) + (code_constraints * 0.15) + (naming * 0.10)
```

---

## Pass / Fail

| Score | Decision |
|-------|----------|
| >= 95/100 | **PASS** — proceed to Finalizer |
| 70–94/100 | **REVISE** — Reviewer ghi `todo_notes` → Finalizer append vào `specs/todo_review/active.md` |
| < 70/100 | **REJECT** — gửi feedback cụ thể cho Implementer (max 3 retries) |

---

## Feedback Format (khi REVISE / REJECT)

Mỗi issue PHẢI specific:

```
ISSUE: {_test_function_name} — {dimension vi phạm}
  Current: {mô tả code hiện tại}
  Expected: {mô tả đúng}
  Risk: {hậu quả nếu không fix}
```

Ví dụ:
```
ISSUE: _test_2018_steal — Mock Correctness
  Current: _bus_core.steal_card_received.emit(ev)
  Expected: var data := StealCardRecv.new(); data.attacker_id = ...; GameService.board_steal_card.emit(data)
  Risk: GameState không được update → cutscene không tìm được card node → crash hoặc silent wrong state

ISSUE: _test_2018_steal — Role Coverage
  Current: Chỉ có i_am_action (tôi steal)
  Expected: Cần thêm i_am_target (bị steal) + other_to_other (2 other players)
  Risk: Thiếu 2/3 visual cases → bug lọt production
```

---

## Self-check (Reviewer chạy trước khi score)

- [ ] Mỗi `_test_*` bắt đầu bằng `XxxRecv` packet, không emit event trực tiếp?
- [ ] Cover đủ roles cho mỗi CMD?
- [ ] File đặt đúng chỗ (node-level vs scene-level)?
- [ ] Không có `@onready` trong `.showcase.gd`?
- [ ] `extends` đúng production class?
- [ ] `class_name` đúng pattern `{X}Showcase`?
- [ ] `_test_*` names có CMD + scenario?
- [ ] Production script không chứa `_test_*` nào?
