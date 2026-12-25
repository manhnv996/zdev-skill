# Section 04 — Rubrics

## Detect hints

```
docs/rubrics/*.md          → rubrics đã có, đọc pass threshold
docs/rules/*.md            → rules đã có → suy ra categories quan trọng
```

## Infer from code

- Nếu có `docs/rubrics/code.md` → đọc threshold hiện tại
- Nếu có rules về networking → networking category quan trọng
- Nếu có rules về i18n enforce → i18n category nên strict

## Questions

1. Pass threshold? (default: 70/100 — team muốn giữ hay strict hơn?)
2. Có category nào BLOCKER (0 điểm = fail ngay) không?

## Proposal template

Đề xuất rubrics dựa trên rules đã detect:

```markdown
# Code Review Rubric

Pass threshold: **[70]/100**

## Categories

| Category | Max | BLOCKER? |
|----------|-----|---------|
| Naming conventions | 20 | No |
| Type hints | 15 | No |
| Signal patterns | 15 | No |
| Networking (nếu có) | 20 | Yes — handler phải trong Service |
| i18n (nếu enforce) | 15 | Yes — không hardcode string |
| State machine (nếu có) | 15 | No |

## BLOCKER rules

Vi phạm bất kỳ rule nào dưới đây → FAIL ngay dù tổng điểm cao:
- [list từ rules đã detect]
```

## Write target

`docs/rubrics/code.md` và `docs/rubrics/art.md` — tạo mới nếu chưa có, update threshold nếu đã có
