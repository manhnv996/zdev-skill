---
name: zgodot-bugs-review
description: Review fix: verify surgical scope, không regression, success criteria met. Gen bugs/{bug-id}/review.md. Bước cuối trong pipeline bugs. Thường được gọi bởi agent zgodot:bugs.
user-invocable: false
---

# zgodot-bugs-review

Mục tiêu: verify fix đúng scope, đúng success criteria, không side effects. Đây là gate cuối trước khi close bug.

## Bước 0 — Spawn subagent

Context của orchestrator sau bugs-impl + bugs-test đầy debug logs, fix attempts → review trong context đó sẽ bị nhiễu.

**Spawn subagent với context sạch**:

```
Agent(
  prompt: "Review bug fix cho feature {feature}, bug-id {bug-id}.

  Đọc theo thứ tự:
  1. Glob docs/rules/code-*.md                    → conventions (type hints, naming, signals)
  2. specs/{feature}/bugs/{bug-id}/think.md       → root cause, success criteria
  3. specs/{feature}/bugs/{bug-id}/simplicity.md  → expected scope
  4. specs/{feature}/bugs/{bug-id}/impl.md        → actual changes made
  5. specs/{feature}/bugs/{bug-id}/test.md        → test results
  6. client/modules/{feature}/                    → code sau fix

  Verify: success criteria met, scope surgical, không side effects, code mới follow code-conventions.
  Ghi kết quả vào specs/{feature}/bugs/{bug-id}/review.md.
  Trả về: verdict PASS/FAIL + lý do cụ thể nếu FAIL."
)
```

Nhận kết quả từ subagent → orchestrator quyết định close bug hay quay lại impl.

## Bước 1 — Load context (fallback nếu không có Agent tool)

> Fallback khi không có Agent tool. Đọc lại từ disk — không tin context conversation.

```
Glob docs/rules/code-*.md
specs/{feature}/bugs/{bug-id}/think.md
specs/{feature}/bugs/{bug-id}/simplicity.md
specs/{feature}/bugs/{bug-id}/impl.md
specs/{feature}/bugs/{bug-id}/test.md
client/modules/{feature}/
```

## Bước 2 — Verify success criteria

Từ `think.md#Success criteria`, check từng item:

```markdown
## Success criteria verification

| Criteria | Status | Evidence |
|----------|--------|---------|
| Bug test PASS | ✓ / ✗ | test_bug_XXX: pass |
| Existing tests PASS | ✓ / ✗ | X/X tests pass |
| [criteria từ think.md] | ✓ / ✗ | [evidence] |
```

Nếu bất kỳ criteria nào ✗ → FAIL, không close bug.

## Bước 3 — Verify surgical scope

So sánh `impl.md#Changes made` với `simplicity.md#SẼ thay đổi`:

```markdown
## Scope check

| Changed | In scope? | Trace to bug? |
|---------|-----------|---------------|
| {file}:{lines} | ✓ | [lý do trực tiếp] |
| {file}:{lines} | ✗ OUT OF SCOPE | ← flag này |
```

Mỗi line thay đổi phải trace trực tiếp đến bug. Nếu không → flag, yêu cầu rollback.

## Bước 4 — Check side effects + conventions

- Có behavior nào thay đổi ngoài bug đang fix không?
- Có signal nào bị ảnh hưởng không mong muốn không?
- Có state transition nào bị break không?
- Code mới có theo `docs/rules/code-*.md` không? (type hints, snake_case, signals, không magic string)

## Bước 5 — Ghi review report

Ghi vào `specs/{feature}/bugs/{bug-id}/review.md`:

```markdown
# Bug {bug-id} — Review

## Status: PASS / FAIL

## Success criteria
| Criteria | Status |
|----------|--------|
| Bug reproduced by test | ✓ |
| Bug test now PASS | ✓ |
| No regression | ✓ |
| Scope surgical | ✓ |

## Scope verification
- All changed lines trace to bug: ✓ / ✗
- No unrelated changes: ✓ / ✗

## Side effects
- (none) hoặc [mô tả]

## Pre-existing dead code noticed
- [{symbol}] trong [{file}]: [để user quyết định xử lý]

## Verdict
PASS — bug fixed, scope clean, no regression
hoặc
FAIL — [lý do cụ thể, cần làm gì]
```

## Bước 6 — Update testcases.md

Cập nhật dòng bug test trong `specs/{feature}/code/testcases.md`:

```markdown
| BUG-{bug-id} | test_bug_{bug_id}_... | unit/test_{feature}.gd | pass |
```

Báo về orchestrator: "bugs-review done, verdict: PASS/FAIL"
