---
name: zgodot-art-grader
description: Script check đầy đủ số lượng states, assets, nodes theo rubric. Chấm điểm, pass nếu ≥85. Thường được gọi bởi agent zgodot:art.
user-invocable: false
---

# zgodot-art-grader

Mục tiêu: automated check + chấm điểm theo rubric. Pass nếu ≥ 85/100.

## Bước 1 — Load context

> Tất cả paths bên dưới là relative đến **project CWD** của user (không phải plugin dir).
> User copy từ `template-project/` khi init project, có thể customize theo project.

```
Glob "docs/rubrics/art-*.md"            → tất cả rubric files có prefix art-* (đọc hết, đọc TRƯỚC)
Glob "docs/rubrics/review/art-*.md"     → tất cả review criteria files có prefix art-* (đọc hết, đọc TRƯỚC)
docs/rules/art-conventions.md           → scene decomposition rules R1/R2
specs/{feature}/art/review.md           → review results (nguồn chính để tính điểm)
specs/{feature}/art/showcase.md         → states covered
specs/{feature}/art/plan.md             → scene list (đếm scenes expected)
specs/{feature}/art/plan-assets.md      → asset checklist (đếm assets expected)
specs/{feature}/design/flow.md          → states expected
client/assets/{feature}/               → assets thực tế
client/modules/{feature}/              → scene files thực tế
```

## Bước 2 — Đếm số liệu từ review.md + thực tế

Dùng Grep và Glob tool (không dùng bash):

```
# Đọc kết quả từ review.md — review đã đánh giá chất lượng
Grep "✓|✗" specs/{feature}/art/review.md  → đếm pass/fail từng dimension

# Đếm assets expected vs actual
Grep "\.png" specs/{feature}/art/plan-assets.md   → expected count
Glob "client/assets/{feature}/*.png"               → actual count

# States expected vs covered
Grep "^| " specs/{feature}/design/flow.md       → states expected
Grep "_test_" specs/{feature}/art/showcase.md   → states covered

# Scene files expected vs actual
Glob "client/modules/{feature}/*.tscn"  → actual scene files
So với plan.md#Scene structure          → khớp không?

# Placeholder còn sót không
Grep "placeholder|TODO|FIXME" client/modules/{feature}/  → phải = 0
```

## Bước 3 — Tính điểm từ review.md

Đọc `review.md` theo từng dimension, đếm số ✓/✗, áp thang điểm từ rubric:

### Completeness (30đ)
- Mỗi ✓ trong section Completeness: theo rubric
- Mỗi ✗ Critical: -10, Warning: -5

### Fidelity (30đ)
- Mỗi ✓ trong section Fidelity: theo rubric
- Mỗi ✗: -5

### Performance (20đ)
- Mỗi ✓ trong section Performance: theo rubric
- Mỗi ✗: -5

### Scene structure (20đ)
- Mỗi ✓ trong section Scene structure: theo rubric
- Mỗi ✗ R1/R2 vi phạm: -5

## Bước 4 — Ghi grader.md

```markdown
# {Feature} — Art Grade

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Completeness | XX/30 | X/Y states, X/Y signals covered |
| Fidelity | XX/30 | Layout, assets, scene structure match plan |
| Performance | XX/20 | Preloaded, no _process load, NinePatch đúng |
| Scene structure | XX/20 | R1/R2 applied, shared reuse, no duplicate logic |

## Automated checks
- Assets expected/actual: X/Y
- States covered in showcase: X/Y
- Placeholder count: 0
- Scene files match plan: YES/NO

## Items cần fix (nếu FAIL)
- [ ] ...

## Pass/Fail: PASS / FAIL
```

## Bước 5 — Xử lý kết quả

- **Score ≥ 85** → update checklist `art.grader: done`, báo orchestrator tiếp tục
- **Score < 85** → dừng, báo orchestrator kèm danh sách cần fix

Báo về orchestrator: "`zgodot-art-grader` done, score: XX/100, status: PASS/FAIL"
