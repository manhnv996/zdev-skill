---
name: zgodot-review-lead-art
description: Đọc senior-art.md, review lại từ góc nhìn lead art (consistency, asset management, UX). Nếu thấy issue → tự fix hoặc gọi zgodot:bugs. Gen specs/{feature}/review/lead-art.md. Thường được gọi bởi agent zgodot:review.
user-invocable: false

---

# zgodot-review-lead-art

Mục tiêu: review lại report của senior-art từ góc nhìn lead — focus vào consistency, asset management, UX toàn project. Sau đó **tự fix issues nếu tự tin**, hoặc gọi `zgodot:bugs` nếu phức tạp, hoặc hỏi user nếu không chắc.

## Bước 1 — Load context

```
docs/rubrics/review/lead-art-review.md       → tiêu chí chấm điểm lead
specs/{feature}/review/senior-art.md         → report của senior-art (INPUT chính)
docs/rules/art-conventions.md               → project conventions
client/assets/shared/                       → shared assets library
client/assets/{feature}/                    → assets của feature
```

## Bước 2 — Review senior-art report

Đọc `senior-art.md` và verify từng điểm từ góc nhìn lead:

### Validate senior findings
- Senior có miss issue quan trọng nào không?
- Senior có flag sai (false positive) điểm nào không?
- Critical issues của senior có thực sự critical không?

### Thêm lead-level concerns

```
✓/✗ Visual consistency với project style?
✓/✗ Color palette match design system?
✓/✗ Asset naming đúng convention toàn project?
✓/✗ Shared assets được reuse (check assets/shared/)?
✓/✗ Có duplicate asset với feature khác không?
✓/✗ UX feedback states đủ rõ?
✓/✗ Animation style nhất quán với features khác?
```

## Bước 3 — Quyết định xử lý issues

Với mỗi issue (từ senior + lead findings):

### Nếu issue nhỏ, tự tin fix
Tự fix trực tiếp trong code/assets → ghi rõ đã fix gì.

Ví dụ: sai asset name, wrong z-order, thiếu texture state.

### Nếu issue phức tạp (logic, bug)
Gọi `zgodot:bugs` với mô tả rõ ràng:
```
Bug: [mô tả issue]
File: [file liên quan]
Expected: [behavior đúng]
Actual: [behavior sai]
```

### Nếu không tự tin
Hỏi user trước khi làm:
```
Lead art review phát hiện: [issue]
Đề xuất fix: [cách fix]
Bạn có đồng ý không?
```

## Bước 4 — Ghi lead-art.md

Ghi vào `specs/{feature}/review/lead-art.md`:

```markdown
# Lead Art Review — {Feature}

## Overall: APPROVE / REQUEST CHANGES / BLOCK

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Visual consistency | XX/35 | |
| Asset management | XX/30 | |
| UX & accessibility | XX/20 | |
| Scalability | XX/15 | |

## Senior Art Review — Validation
- Senior findings confirmed: [list]
- Senior findings disputed: [list + lý do]
- Senior findings missed: [list thêm vào]

## Issues fixed in this review
- [{node/file}] {fix đã làm}

## Issues escalated to zgodot:bugs
- [{bug-id}] {mô tả}

## Issues pending user decision
- {issue} → {câu hỏi cho user}

## Must fix before show to user
- (none) hoặc [list]

## Final summary for user
{1-2 câu tóm tắt chất lượng art, điểm mạnh và điểm cần lưu ý}
```

Báo về orchestrator: "review-lead-art done, verdict: APPROVE/REQUEST CHANGES/BLOCK"
