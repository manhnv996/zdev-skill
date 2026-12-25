---
name: zgodot-polish-grader
description: Script check đầy đủ số lượng states, animations, audio. Chấm điểm, pass nếu ≥70. Thường được gọi bởi agent zgodot:polish.
user-invocable: false

---

# zgodot-polish-grader

Mục tiêu: automated checks + chấm điểm theo rubric. Pass nếu ≥ 70/100.

## Bước 1 — Load context

> Tất cả paths là relative đến project CWD của user.
> Grader chỉ **tổng hợp** — không re-evaluate chất lượng. Source of truth là `review.md`.

```
Glob "docs/rubrics/polish-*.md"           → đọc thang điểm (để map score đúng)
specs/{feature}/polish/review.md          → kết quả review (nguồn chính)
specs/{feature}/polish/spec.md            → đếm items expected
specs/{feature}/polish/e2e.md             → đếm testcases expected
client/modules/{feature}/{feature}.gd     → đếm số liệu thực tế
client/modules/{feature}/{feature}.showcase.gd → đếm _test_polish_* functions
```

## Bước 2 — Đếm số liệu thực tế

Dùng Grep và Glob tool (không dùng bash):

```
# Polish items: còn pending không?
Grep "^- \[ \]" specs/{feature}/polish/spec.md   → phải = 0

# Testcases expected
Grep "^| P-" specs/{feature}/polish/e2e.md        → tổng số testcases

# Showcase functions
Grep "_test_polish_" client/modules/{feature}/{feature}.showcase.gd
→ phải có đủ: panel_open, btn_press, error_shake, rapid_tap, full_flow

# Tween safety — R1: mỗi create_tween phải có _tween.kill trước
Grep "create_tween" client/modules/{feature}/{feature}.gd   → count A
Grep "_tween.kill" client/modules/{feature}/{feature}.gd    → count B
→ B phải = A

# Dùng ANIM_ constants (không hardcode)
Grep "^const ANIM_" client/modules/{feature}/{feature}.gd   → phải có ≥ 1
Grep "tween_property.*[^A-Z_][0-9]\+\.[0-9]" client/modules/{feature}/{feature}.gd → phải = 0

# Debug code
Grep "^[^#]*print\(" client/modules/{feature}/{feature}.gd  → phải = 0
```

## Bước 3 — Map điểm từ review.md theo rubric

Đọc `review.md#Status` của từng section, áp thang điểm từ `polish-rubric.md`:

### Feel (30đ)
Đọc `review.md#Feel` — dùng thang điểm rubric (0/10/20/30), không đếm ✓/✗:
- Tất cả ✓ → 30
- 1-2 ✗ warning → 20
- ✗ critical (animation jarring, no feedback) → 10
- Không có animation → 0

### Completeness (30đ)
Đọc `review.md#Completeness` + đếm thực tế:
- Pending spec items = 0 và debug = 0 → 30
- Pending items > 0: -5 mỗi item
- Debug print còn sót: -2 mỗi dòng

### E2E coverage (20đ)
- `_test_polish_full_flow` tồn tại: bắt buộc, thiếu → 0 điểm dimension này
- Tất cả testcases trong e2e.md có _test_polish_* tương ứng → 20
- Thiếu mỗi testcase: -4

### Consistency (10đ)
Đọc `review.md#Consistency`:
- Không hardcode duration + audio bus đúng + style nhất quán → 10
- Mỗi vi phạm: -3

### Tween safety R1-R4 (10đ)
Từ số liệu Bước 2:
- R1 (create_tween = _tween.kill): +4, mỗi vi phạm: -4
- R2/R3/R4 (từ review.md): +2 mỗi rule pass

## Bước 4 — Ghi grader.md

```markdown
# {Feature} — Polish Grade

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Feel | XX/30 | [dựa theo thang rubric] |
| Completeness | XX/30 | X/Y items done, X debug lines |
| E2E coverage | XX/20 | X/Y testcases có _test_polish_* |
| Consistency | XX/10 | No hardcode, bus đúng |
| Tween safety R1-R4 | XX/10 | create_tween=A, kill=B |

## Automated checks
- Pending spec items: X (phải = 0)
- Debug print lines: X (phải = 0)
- create_tween() calls: A — _tween.kill() calls: B (phải A=B)
- _test_polish_* functions: X / testcases in e2e.md: Y
- _test_polish_full_flow: EXISTS / MISSING

## Items cần fix (nếu FAIL)
- [ ] ...

## Pass/Fail: PASS (≥70) / FAIL (<70)
```

## Bước 5 — Xử lý kết quả + logchange

Nếu **PASS**:

Ghi logchange vào `specs/logchange/{YYYY-MM-DD}-logchange.yml`:

```yaml
date: "{YYYY-MM-DD}"
feature: "{feature}"
phase: polish
score: XX/100
summary: "Polish complete: animations, audio, X testcases pass"
```

Báo về orchestrator: "polish-grader done, score: XX/100, status: PASS/FAIL"
