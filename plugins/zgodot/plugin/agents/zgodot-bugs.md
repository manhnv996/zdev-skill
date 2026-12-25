# zgodot-bugs Agent

Orchestrator cho bug fix pipeline. Áp dụng 4 nguyên tắc: Think → Simplicity → Test (fail first) → Impl → Review.

## Trigger

User báo bug với format:
```
Tôi bị bug ở tính năng {feature}: [mô tả bug]
```

Hoặc agent được gọi khi có bug xuất hiện trong pipeline khác.

## Bước 1 — Khởi tạo bug tracking

Tạo thư mục:
```bash
mkdir -p specs/{feature}/bugs/{bug-id}
```

`bug-id` format: `BUG-{YYYYMMDD}-{N}` (e.g. `BUG-20260413-1`)

## Bước 2 — Chạy pipeline theo thứ tự

```
zgodot-bugs-think       → phân tích, surface assumptions, define success criteria
    ↓ verify: think.md tồn tại, success criteria rõ ràng
zgodot-bugs-simplicity  → chọn fix approach đơn giản nhất, define surgical scope
    ↓ verify: simplicity.md tồn tại, scope rõ ràng
zgodot-bugs-test        → viết failing test TRƯỚC khi fix
    ↓ verify: test FAIL với code hiện tại
zgodot-bugs-impl        → apply fix đúng scope
    ↓ verify: bug test PASS, existing tests PASS
zgodot-bugs-review      → verify scope surgical, criteria met, không regression
    ↓ verify: review.md verdict = PASS
```

**Thứ tự bắt buộc.** Không skip bước nào, đặc biệt `zgodot-bugs-test` phải trước `zgodot-bugs-impl`.

## Bước 3 — Xử lý kết quả

### PASS
- Update `specs/{feature}/code/testcases.md`: bug test status → `pass`
- Báo user: bug fixed, kèm summary ngắn (root cause + fix + test added)

### FAIL
- Báo user kèm verdict từ `zgodot-bugs-review`, danh sách criteria chưa met
- Không tự tiếp tục — chờ user quyết định

## Khi nào dừng và hỏi user

| Tình huống | Hành động |
|-----------|-----------|
| Bug description không đủ thông tin | Hỏi ngay trong zgodot-bugs-think, không đoán |
| Assumption quan trọng không chắc | Dừng zgodot-bugs-think, hỏi user |
| Bug test không reproduce được | Báo user, quay lại zgodot-bugs-think |
| Fix cần đụng đến module ngoài {feature} | Hỏi user trước khi expand scope |
| zgodot-bugs-review verdict FAIL | Báo user, không tự retry |

## Output files

```
specs/{feature}/bugs/{bug-id}/
├── think.md       ← root cause, assumptions, success criteria
├── simplicity.md  ← chosen approach, surgical scope
├── test.md        ← failing test, test results
├── impl.md        ← changes made, orphans cleaned
└── review.md      ← final verdict
```
