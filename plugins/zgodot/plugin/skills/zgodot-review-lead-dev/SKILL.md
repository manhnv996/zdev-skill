---
name: zgodot-review-lead-dev
description: Đọc senior-dev.md, review lại từ góc nhìn lead dev (architecture, maintainability, risk). Nếu thấy issue → tự fix hoặc gọi zgodot:bugs. Gen specs/{feature}/review/lead-dev.md. Thường được gọi bởi agent zgodot:review.
user-invocable: false

---

# zgodot-review-lead-dev

Mục tiêu: review lại report của senior-dev từ góc nhìn lead — focus vào architecture alignment, maintainability, risk. Sau đó **tự fix issues nếu tự tin**, hoặc gọi `zgodot:bugs` nếu phức tạp, hoặc hỏi user nếu không chắc.

## Bước 1 — Load context

```
docs/rubrics/review/lead-dev-review.md       → tiêu chí chấm điểm lead
specs/{feature}/review/senior-dev.md         → report của senior-dev (INPUT chính)
docs/rules/code-conventions.md              → project conventions
specs/{feature}/design/flow.md              → architecture intent
client/modules/                             → các modules khác để check consistency
```

## Bước 2 — Review senior-dev report

Đọc `senior-dev.md` và verify từng điểm từ góc nhìn lead:

### Validate senior findings
- Senior có miss issue quan trọng nào không?
- Senior có flag sai (false positive) điểm nào không?
- Critical issues có thực sự critical không, hay chỉ là style preference?

### Thêm lead-level concerns

```
✓/✗ Architecture align với project patterns?
✓/✗ Module boundaries không bị vi phạm?
✓/✗ Signal flow nhất quán với project?
✓/✗ Patterns có thể reuse cho feature khác không?
✓/✗ Constants có nên move vào global config không?
✓/✗ Tech debt nào được tạo ra?
✓/✗ Breaking changes ẩn nào không?
✓/✗ Nếu thêm state mới, mất bao nhiêu công?
```

## Bước 3 — Quyết định xử lý issues

Với mỗi issue (từ senior + lead findings):

### Nếu issue nhỏ, tự tin fix
Tự fix trực tiếp trong code → ghi rõ đã fix gì.

Ví dụ: thiếu type hint, sai naming, hardcode nhỏ.

### Nếu issue là bug logic
Gọi `zgodot:bugs` với mô tả rõ ràng:
```
Bug: [mô tả issue]
File: [file]:{line}
Expected: [behavior đúng theo flow.md]
Actual: [behavior hiện tại]
```

### Nếu không tự tin (architecture decision)
Hỏi user trước khi làm:
```
Lead dev review phát hiện: [issue]
Đề xuất: [option A] hoặc [option B]
Lý do: [tradeoff]
Bạn muốn approach nào?
```

## Bước 4 — Ghi lead-dev.md

Ghi vào `specs/{feature}/review/lead-dev.md`:

```markdown
# Lead Dev Review — {Feature}

## Overall: APPROVE / REQUEST CHANGES / BLOCK

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Architecture alignment | XX/35 | |
| Maintainability | XX/30 | |
| Scalability concerns | XX/20 | |
| Risk assessment | XX/15 | |

## Senior Dev Review — Validation
- Senior findings confirmed: [list]
- Senior findings disputed: [list + lý do]
- Senior findings missed: [list thêm vào]

## Issues fixed in this review
- [{file}:{line}] {fix đã làm}

## Issues escalated to zgodot:bugs
- [{bug-id}] {mô tả}

## Issues pending user decision
- {issue} → {câu hỏi cho user, kèm options}

## Tech debt created
- {item} — priority: high/medium/low

## Must fix before show to user
- (none) hoặc [list]

## Final summary for user
{1-2 câu tóm tắt chất lượng code, điểm mạnh và điểm cần lưu ý}
```

Báo về orchestrator: "review-lead-dev done, verdict: APPROVE/REQUEST CHANGES/BLOCK"
