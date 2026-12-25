---
name: zgodot-art-review
description: Review art theo tiêu chuẩn: completeness, fidelity, performance, reuse. Nếu thiếu → bổ sung và quay lại bước trước. Gen specs/{feature}/art/review.md. Thường được gọi bởi agent zgodot:art.
user-invocable: false
---

# zgodot-art-review

Mục tiêu: đánh giá toàn bộ art output theo tiêu chuẩn. Nếu thiếu → chỉ rõ thiếu gì, quay lại bước nào.

## Bước 0 — Đọc plan index, xác định scenes

Đọc `specs/{feature}/art/plan.md` để lấy scene list. Đây là file duy nhất cần đọc ở bước này.

## Bước 1 — Spawn subagent per scene (song song)

Với mỗi scene, spawn 1 subagent với scope hẹp — context sạch, không bị nhiễu từ impl/showcase:

```
Agent(
  prompt: "Review art scene {scene}.tscn cho feature {feature}.

  Đọc theo thứ tự:
  1. docs/rubrics/art-*.md + docs/rubrics/review/art-*.md (tiêu chí)
  2. docs/rules/art-conventions.md (conventions)
  3. specs/{feature}/art/plan-{scene}.md (node table, animations, wiring — source of truth)
  4. client/modules/{feature}/{scene}.tscn (implementation thực tế)
  5. client/modules/{feature}/{scene}.gd (script thực tế)
  6. client/assets/{feature}/ (assets)

  Đánh giá:
  A. Completeness: mọi node trong plan-{scene}.md đã có trong .tscn?
     Mọi wiring trong plan đã connect trong .gd?
     Mọi animation đã implement đúng keyframe + easing?
  B. Fidelity: size/anchor/z-order đúng với plan?
     Asset đúng file, đúng NinePatch margins?
  C. Performance: không load trong _process? textures preloaded?
  D. Effect audit — scan toàn bộ Tween/AnimationPlayer code trong {scene}.gd:
     Với mỗi effect, đối chiếu với plan-{scene}.md bảng Animations:
     - Duration hợp lý? (button: 0.05-0.15s / panel: 0.2-0.4s / shake: 0.2-0.4s)
     - Easing đúng với loại animation? (open → EASE_OUT, close → EASE_IN, shake → EASE_IN_OUT)
     - Property đúng? (scale thay vì position trong Container, modulate:a thay vì visibility toggle)
     - Values hợp lý? (scale không dưới 0.8 hay trên 1.2, alpha từ 0 đến 1)
     - Có kill tween cũ trước create_tween() không?
     - Có effect nào bịa không có trong plan? → flag ⚠️ extra
     - Có effect nào trong plan nhưng values sai hoàn toàn? → flag 🔴 wrong

  **Fix luôn tại đây** nếu phát hiện:
  - 🔴 wrong values → sửa thành giá trị đúng theo plan + conventions
  - ⚠️ extra (không có trong plan) → xóa nếu không cần thiết, hoặc giữ nếu có lý do rõ ràng
  - Ghi lại những gì đã fix vào phần issues khi trả kết quả

  Trả về: list issues theo mức CRITICAL / WARNING / OK cho scene này, kèm danh sách đã fix."
)
```

Spawn tất cả scene subagents song song.

## Bước 2 — Main agent review cross-scene

Sau khi có kết quả từ tất cả subagents, main agent tự review:

```
Đọc:
- specs/{feature}/art/plan.md          (scene list, build order)
- specs/{feature}/art/plan-assets.md   (asset checklist tổng)
- specs/{feature}/art/plan-test.md     (test checklist)
- specs/{feature}/art/showcase.md      (kết quả showcase)
- specs/{feature}/design/flow.md       (states expected)
- docs/rules/art-conventions.md        (R1/R2)
```

Kiểm tra:
- **Scene structure**: số scenes đúng, R1/R2 đúng, không thiếu/thừa scene so với plan?
- **Assets tổng**: mọi asset trong `plan-assets.md` đã có trong `client/assets/{feature}/`?
- **Showcase coverage**: `showcase.md` cover đủ `plan-test.md`?
- **Reuse**: không tạo asset/component trùng với feature khác?

## Bước 3 — Quyết định

Với mỗi ✗ theo mức độ:
- **Critical** (completeness, scene structure R1/R2 sai) → quay lại `zgodot-art-impl`, fix, re-showcase, re-review
- **Warning** (fidelity, performance) → fix tại chỗ nếu nhỏ, hoặc note cho user
- **Suggestion** (reuse) → note trong review, không block

## Bước 4 — Ghi review.md

```markdown
# {Feature} — Art Review

## Status: PASS / NEEDS REVISION

## Completeness
| Item | Status | Ghi chú |
|------|--------|---------|
| All states handled | ✓ | |
| All signals wired | ✓ | |
| No placeholder textures | ✓ | |

## Fidelity
| Item | Status | Ghi chú |
|------|--------|---------|
| Layout match preview | ✓ | |
| Scene files match plan | ✓ | |

## Performance
| Item | Status | Ghi chú |
|------|--------|---------|
| No _process load | ✓ | |
| Textures preloaded | ✓ | |

## Effect audit (per scene)

### {scene}.tscn
| Effect | Property | Values thực tế | Plan | Status | Fix applied |
|--------|----------|---------------|------|--------|-------------|
| panel_open | scale | 0.9→1.0 / 0.3s TRANS_BACK EASE_OUT | ✓ match | OK | — |
| item_select | scale | 1.0→1.5→1.0 / 0.1s | plan: 1.05 | 🔴 sai | fixed → 1.05 |
| error_shake | position:x | offset 20px | plan: 3px | 🔴 sai | fixed → 3px |
| spinner_rotate | rotation | không có kill() | — | ⚠️ missing kill | fixed |

## Scene structure
| Item | Status | Ghi chú |
|------|--------|---------|
| R1 applied (repeated nodes) | ✓ | item_card.tscn tách đúng |
| R2 applied (has script) | ✓ | panel_header.tscn tách đúng |
| Checked ui/common/ | ✓ | |

## Issues
### Critical
- (none)

### Warning
- (none)

### Suggestion
- (none)

## Back to step
(none) hoặc → quay lại `zgodot-art-impl` task [X] vì [lý do]
```

Cập nhật checklist: `art.review: done`

Báo về orchestrator: "`zgodot-art-review` done, status: PASS/NEEDS REVISION"
