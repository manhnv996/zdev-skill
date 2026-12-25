---
name: zgodot-bugs-impl
description: Apply fix theo surgical scope đã định. Chạy sau bugs-test (khi failing test đã có). Verify test PASS sau fix. Thường được gọi bởi agent zgodot:bugs.
user-invocable: false
---

# zgodot-bugs-impl

Mục tiêu: apply fix tối giản, chỉ đúng scope đã định trong simplicity.md. Verify test pass sau fix.

**Nguyên tắc:** Touch only what you must. Every changed line must trace to the bug.

## Bước 1 — Load context

```
Glob docs/rules/code-*.md                    → conventions, naming, type hints
specs/{feature}/bugs/{bug-id}/think.md       → root cause
specs/{feature}/bugs/{bug-id}/simplicity.md  → scope chính xác cần thay đổi
specs/{feature}/bugs/{bug-id}/test.md        → test function cần PASS
```

Verify: `bugs-test` đã có failing test → nếu chưa → dừng, báo orchestrator.

## Bước 2 — Apply fix

Chỉ thay đổi đúng những gì trong `simplicity.md#SẼ thay đổi`.

### Surgical rules

```
✓ Thay đổi: đúng lines liên quan đến bug
✓ Clean up: orphans do fix này tạo ra (unused import/var/func)
✗ Không: improve adjacent code
✗ Không: refactor thứ không broken
✗ Không: thêm error handling không liên quan
✗ Không: fix style/format của code xung quanh
✗ Không: xóa pre-existing dead code (chỉ mention, không xóa)
```

### Match existing style + follow conventions

Fix mới phải theo `docs/rules/code-*.md`: type hints, naming, signal thay vì direct call.
Dù code xung quanh có style khác → **code mới viết theo conventions**, không sửa code cũ xung quanh.

## Bước 3 — Validate script sau khi fix

Sau khi apply fix, validate ngay file vừa sửa:

```
script_validate {path_to_fixed_file}
```

- **Pass** → tiếp tục.
- **Fail** → đọc error, sửa ngay, validate lại. **Không chạy test khi còn syntax error.**

Sau khi validate pass, reload để đảm bảo không có error mới:

```
editor_clear_output
editor_reload_project
editor_get_errors
```

Nếu có error liên quan đến file vừa fix → sửa ngay, không để tích lũy.

## Bước 4 — Verify loop

Sau khi 0 errors:

1. **Bug test PASS?**

   Chạy GUT qua editor (cùng pattern với bugs-test):
   ```
   editor_clear_output
   editor_run_gdscript  ← GUT script với set_unit_test_name("test_bug_{bug_id}_[description]")
   editor_get_output_log → parse "RESULT pass=X fail=Y"
   ```
   → `fail=0` là PASS → tiếp tục. Nếu `fail>0` → đọc lại think.md, điều chỉnh fix, quay lại Bước 3.

2. **Existing tests PASS?**

   Chạy toàn bộ test file (bỏ `set_unit_test_name`):
   ```
   editor_clear_output
   editor_run_gdscript  ← GUT script không filter theo function
   editor_get_output_log → parse "RESULT pass=X fail=Y"
   ```
   → `fail=0` là không có regression. Nếu `fail>0` → fix đang gây regression, rollback fix một phần.

3. **Scope đúng không?** → diff lại với simplicity.md, không có line nào ngoài scope.

Nếu bug test vẫn FAIL sau khi đã thử → báo orchestrator kèm:
- Fix đã thử
- Error message từ GUT
- Hypothesis mới về root cause

## Bước 5 — Handle orphans

Từ `simplicity.md#Orphans to clean`:

```gdscript
# Xóa những gì FIX NÀY làm unused
# KHÔNG xóa pre-existing dead code
```

Nếu thấy pre-existing dead code trong quá trình fix → **mention trong bugs-review**, không xóa.

## Bước 6 — Ghi impl report

Ghi vào `specs/{feature}/bugs/{bug-id}/impl.md`:

```markdown
# Bug {bug-id} — Impl

## Changes made

| File | Lines | Change |
|------|-------|--------|
| `client/modules/{feature}/{file}.gd` | L42-44 | [mô tả thay đổi] |

## Orphans cleaned
- `{symbol}` trong `{file}`: removed (unused after fix)

## Pre-existing dead code noticed (not touched)
- `{symbol}` trong `{file}`: [mô tả, để user quyết định]

## Test results
- Bug test: PASS ✓
- Existing tests: PASS ✓ (X/X)
```

Báo về orchestrator: "bugs-impl done, all tests pass → sẵn sàng chạy bugs-review"
