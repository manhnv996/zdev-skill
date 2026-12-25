---
name: zgodot-bugs-test
description: Viết test reproduce bug TRƯỚC khi fix. Verify test FAIL. Đây là bước bắt buộc trước bugs-impl. Thường được gọi bởi agent zgodot:bugs.
user-invocable: false
---

# zgodot-bugs-test

Mục tiêu: viết failing test chứng minh bug tồn tại. Fix chỉ được chạy khi test này FAIL.

**Nguyên tắc:** "Fix the bug" → transform thành "Write a test that reproduces it, then make it pass."

## Bước 1 — Load context

```
specs/{feature}/bugs/{bug-id}/think.md        → root cause, success criteria
specs/{feature}/bugs/{bug-id}/simplicity.md   → scope của fix
client/tests/{feature}/unit/test_{feature}.gd → file test hiện tại
specs/{feature}/code/testcases.md             → scenarios đang được cover
```

## Bước 2 — Viết failing test

Thêm test function vào `client/tests/{feature}/unit/test_{feature}.gd`:

```gdscript
# BUG-{bug-id}: [mô tả ngắn bug]
# Reproduces: [link hoặc mô tả issue]
func test_bug_{bug_id}_[mô_tả_ngắn]() -> void:
    # Arrange: setup state dẫn đến bug
    var sut := {FeatureName}.new()
    add_child(sut)
    # ... setup cụ thể

    # Act: action trigger bug
    sut.[action_that_triggers_bug]()

    # Assert: expected behavior (hiện tại BỊ FAIL)
    assert_eq(sut.[state_or_value], [expected_value])

    sut.queue_free()
```

**Quy tắc viết test bug:**
- Test phải fail với code hiện tại
- Test phải pass sau khi fix
- Test phải test behavior, không test implementation detail
- Không sửa existing tests

## Bước 3 — Validate script trước khi chạy

```
script_validate client/tests/{feature}/unit/test_{feature}.gd
```

- **Pass** → tiếp tục bước 4.
- **Fail** → đọc error, sửa ngay, validate lại. **Không chạy test khi còn syntax error.**

Sau khi validate pass, reload để editor pick up:

```
editor_clear_output
editor_reload_project
editor_get_errors
```

Nếu có error → fix trước khi tiếp tục.

## Bước 4 — Chạy test, xác nhận FAIL

Chạy GUT qua editor:

```
mcp__godot-editor__editor_clear_output
mcp__godot-editor__editor_run_gdscript  ← script bên dưới
mcp__godot-editor__editor_get_output_log  ← đọc kết quả
```

GDScript chạy GUT với đúng test function:
```gdscript
var gut = load("res://addons/gut/gut.gd").new()
get_tree().root.add_child(gut)
gut.add_script("res://client/tests/{feature}/unit/test_{feature}.gd")
gut.set_should_print_to_console(true)
gut.set_unit_test_name("test_bug_{bug_id}_[description]")
await gut.test_scripts()
print("RESULT pass=%d fail=%d" % [gut.get_pass_count(), gut.get_fail_count()])
```

Parse output log: tìm dòng `RESULT pass=X fail=Y`.

Kết quả bắt buộc:
- `fail=1` (test mới) + `pass=N` (existing tests) ← FAIL như mong đợi
- Nếu `fail=0` → bug không reproduce được → báo orchestrator, quay lại bugs-think để re-analyze
- Nếu `fail>1` → có regression trong existing tests → fix regression trước khi tiếp tục

## Bước 5 — Update testcases.md

Thêm dòng vào `specs/{feature}/code/testcases.md`:

```markdown
| BUG-{bug-id} | test_bug_{bug_id}_... | unit/test_{feature}.gd | reproducing (fail) |
```

## Bước 6 — Ghi test report

Ghi vào `specs/{feature}/bugs/{bug-id}/test.md`:

```markdown
# Bug {bug-id} — Test

## Test function
`test_bug_{bug_id}_[description]` trong `unit/test_{feature}.gd`

## Status trước fix
- Bug test: FAIL ✓ (expected)
- Existing tests: PASS ✓

## Expected sau fix
- Bug test: PASS
- Existing tests: PASS
```

Báo về orchestrator: "bugs-test done, failing test confirmed → sẵn sàng chạy bugs-impl"
