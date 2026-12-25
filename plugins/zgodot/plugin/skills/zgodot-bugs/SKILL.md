---
name: zgodot-bugs
description: Orchestrator cho bug fix pipeline. Điều phối think → simplicity → test (fail first) → impl → review. User-invocable.
user-invocable: false

---

# zgodot-bugs

Orchestrator cho bug fix pipeline theo 4 nguyên tắc: Think → Simplicity → Test (fail first) → Impl → Review.

## Input

```
/zgodot-bugs {feature} "{mô tả bug}"
```

Hoặc được gọi từ pipeline khác khi phát hiện bug.

## Bước 1 — Khởi tạo bug tracking

Tạo bug ID: `BUG-{YYYYMMDD}-{N}` (N=1,2,3... nếu cùng ngày có nhiều bug)

Kiểm tra folder `specs/{feature}/bugs/` để tìm bug ID lớn nhất trong ngày → tăng N lên 1.

Tạo folder:
```
specs/{feature}/bugs/{bug-id}/
```

## Bước 2 — Chạy pipeline theo thứ tự

```
zgodot-bugs-think
    ↓ verify: think.md tồn tại, success criteria rõ ràng (≥ 2 criteria)
zgodot-bugs-simplicity
    ↓ verify: simplicity.md tồn tại, surgical scope được định nghĩa
zgodot-bugs-test        ← VIẾT TEST TRƯỚC KHI FIX
    ↓ HARD GATE: test phải FAIL với code hiện tại trước khi tiếp tục
zgodot-bugs-impl
    ↓ verify: bug test PASS, existing tests PASS
zgodot-bugs-review      ← subagent với context sạch
    ↓ verify: review.md verdict = PASS
```

**Thứ tự bắt buộc.** Không skip bước nào.

### HARD GATE — bugs-test phải FAIL trước

Sau `zgodot-bugs-test`, kiểm tra kết quả:
- Test FAIL → tiếp tục `zgodot-bugs-impl`
- Test PASS (bug không reproduce được) → **dừng**, báo user, quay lại `zgodot-bugs-think`

Không bao giờ chạy `zgodot-bugs-impl` khi test chưa được verify FAIL.

## Bước 3 — Xử lý kết quả

### PASS

Cập nhật `specs/{feature}/code/testcases.md`:
```markdown
| BUG-{bug-id} | test_bug_{bug_id}_... | unit/test_{feature}.gd | pass |
```

Ghi logchange vào `specs/logchange/{YYYY-MM-DD}-logchange.yml`:
```yaml
date: "{YYYY-MM-DD}"
feature: "{feature}"
phase: bugs
bug_id: "{bug-id}"
summary: "Fixed: [root cause ngắn gọn] — test added"
```

Báo user: bug fixed, kèm summary (root cause + fix + test added).

### FAIL

Báo user kèm verdict từ `review.md`, danh sách criteria chưa met.
Không tự tiếp tục — chờ user quyết định.

## Khi nào dừng và hỏi user

| Tình huống | Hành động |
|-----------|-----------|
| Bug description không đủ thông tin | Hỏi ngay, không đoán |
| Assumption quan trọng không chắc | Dừng bugs-think, hỏi user |
| Bug test không reproduce được (test PASS ngay) | Báo user, quay lại bugs-think |
| Fix cần đụng đến module ngoài {feature} | Hỏi user trước khi expand scope |
| bugs-review verdict FAIL | Báo user, không tự retry |

## Output files

```
specs/{feature}/bugs/{bug-id}/
├── think.md       ← root cause, assumptions, success criteria
├── simplicity.md  ← chosen approach, surgical scope
├── test.md        ← failing test, test results
├── impl.md        ← changes made, orphans cleaned
└── review.md      ← final verdict
```
