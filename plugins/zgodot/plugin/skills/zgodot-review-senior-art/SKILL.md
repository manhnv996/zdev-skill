---
name: zgodot-review-senior-art
description: Review art implementation từ góc nhìn senior artist: visual fidelity, asset completeness, polish feel, performance. Gen specs/{feature}/review/senior-art.md. Thường được gọi bởi agent zgodot:review.
user-invocable: false

---

# zgodot-review-senior-art

Mục tiêu: đọc toàn bộ art output, đánh giá theo rubric senior-art, ghi report. Không show thẳng cho user — lead-art sẽ review lại trước.

## Bước 1 — Load context

```
docs/rubrics/review/senior-art-review.md     → tiêu chí chấm điểm
specs/{feature}/art/plan.md                  → expected nodes, assets, test checklist
specs/{feature}/art/test.md                  → test results
specs/{feature}/art/showcase.md              → states covered
specs/{feature}/art/review.md               → art-review tự đánh giá
specs/{feature}/art/grader.md               → score hiện tại
client/modules/{feature}/*.tscn              → scene files thực tế
client/assets/{feature}/                    → assets thực tế
specs/{feature}/design/flow.md              → states expected
```

## Bước 2 — Review theo 4 tiêu chí

### 1. Visual fidelity (30đ)
Đọc `plan.md#Node chi tiết` và `art/test.md`, so sánh với scene thực tế:
- Layout match preview/design không?
- Asset đúng file, đúng size không?
- Z-order đúng không?

### 2. Asset completeness (25đ)
Đọc `plan.md#Asset checklist`:
- Tất cả states có texture chưa?
- Có placeholder/missing texture không?
- Mỗi TextureButton đủ 3 states không?

### 3. Polish feel (25đ)
Đọc `art/test.md` và scene:
- Animations smooth? Easing đúng?
- Audio feedback có không?
- Transitions không jarring?

### 4. Performance & reuse (20đ)
- Texture size hợp lý?
- Shared assets được reuse?
- NinePatch dùng đúng chỗ?

## Bước 3 — Ghi senior-art.md

Ghi vào `specs/{feature}/review/senior-art.md`:

```markdown
# Senior Art Review — {Feature}

## Overall: APPROVE / REQUEST CHANGES

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Visual fidelity | XX/30 | |
| Asset completeness | XX/25 | |
| Polish feel | XX/25 | |
| Performance & reuse | XX/20 | |

## Critical issues
- [{node/file}] {mô tả cụ thể} → {fix đề xuất}

## Warnings
- [{node/file}] {mô tả} → {fix đề xuất}

## Suggestions
- {gợi ý không bắt buộc}

## Questions senior art sẽ hỏi
- {điểm cần làm rõ}
```

Báo về orchestrator: "review-senior-art done → sẵn sàng cho review-lead-art"
