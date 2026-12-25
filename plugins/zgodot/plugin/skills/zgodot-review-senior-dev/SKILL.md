---
name: zgodot-review-senior-dev
description: Review code implementation từ góc nhìn senior dev: correctness, quality, test coverage, performance. Gen specs/{feature}/review/senior-dev.md. Thường được gọi bởi agent zgodot:review.
user-invocable: false

---

# zgodot-review-senior-dev

Mục tiêu: đọc toàn bộ code output, đánh giá theo rubric senior-dev, ghi report. Không show thẳng cho user — lead-dev sẽ review lại trước.

## Bước 1 — Load context

```
docs/rubrics/review/senior-dev-review.md     → tiêu chí chấm điểm
specs/{feature}/code/spec.md                 → expected classes, API, protocol
specs/{feature}/code/testcases.md            → mapping scenarios → tests
specs/{feature}/code/review.md              → code-review tự đánh giá
specs/{feature}/code/grader.md              → score hiện tại
specs/{feature}/design/flow.md              → expected state machine
specs/{feature}/design/protocol.yaml        → expected server events
client/modules/{feature}/                   → code thực tế
client/tests/{feature}/                     → test code thực tế
```

## Bước 2 — Review theo 4 tiêu chí

### 1. Correctness (30đ)
Đọc `flow.md` và compare với code:
- State machine đúng transitions chưa?
- Tất cả protocol events có handler không?
- Edge cases từ `scenarios.yaml` được handle không?

### 2. Code quality (25đ)
Đọc từng file trong `client/modules/{feature}/`:
- Type hints đầy đủ chưa?
- Naming đúng convention không?
- Không hardcode không?
- Signal-based communication chưa?

### 3. Test coverage (25đ)
Đọc `testcases.md`:
- Tất cả scenarios có test function không?
- Happy path, edge cases, error cases đủ không?
- Test đang test behavior hay implementation detail?

### 4. Performance (20đ)
- Có load trong `_process()` không?
- `queue_free()` gọi đúng chỗ không?
- Signal disconnect khi free không?
- Race condition tiềm ẩn không?

## Bước 3 — Ghi senior-dev.md

Ghi vào `specs/{feature}/review/senior-dev.md`:

```markdown
# Senior Dev Review — {Feature}

## Overall: APPROVE / REQUEST CHANGES

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Correctness | XX/30 | |
| Code quality | XX/25 | |
| Test coverage | XX/25 | |
| Performance | XX/20 | |

## Critical issues
- [{file}:{line}] {mô tả cụ thể} → {fix đề xuất}

## Warnings
- [{file}:{line}] {mô tả} → {fix đề xuất}

## Suggestions
- {gợi ý không bắt buộc}

## Questions senior dev sẽ hỏi
- {điểm cần làm rõ}
```

Báo về orchestrator: "review-senior-dev done → sẵn sàng cho review-lead-dev"
