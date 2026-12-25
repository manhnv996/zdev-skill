---
name: zgodot-polish-review
description: Review lại 1 lượt: số lượng testcases đủ chưa, có cần chỉnh sửa gì không theo file tiêu chuẩn. Nếu có → quay lại chỉnh sửa. Thường được gọi bởi agent zgodot:polish.
user-invocable: false

---

# zgodot-polish-review

Mục tiêu: verify toàn bộ polish đủ tiêu chuẩn. Nếu thiếu → chỉ rõ quay lại bước nào.

## Bước 0 — Spawn subagent

Context của orchestrator sau e2e đầy bug logs, fix attempts, intermediate states → review trong context đó sẽ bị nhiễu.

**Spawn subagent với context sạch**, truyền vào đúng những gì cần:

```
Agent(
  prompt: "Review polish phase cho feature {feature}.

  Đọc và review theo thứ tự:
  1. Glob docs/rubrics/polish-*.md
  2. Glob docs/rubrics/review/polish-*.md
  3. docs/rules/polish-conventions.md (đặc biệt safety rules R1-R4)
  4. specs/{feature}/polish/spec.md
  5. specs/{feature}/polish/e2e.md
  6. client/modules/{feature}/{feature}.gd  (main scene — polish code chủ yếu ở đây)
  7. client/modules/{feature}/{feature}.showcase.gd  (main showcase — _test_polish_*)
  8. Glob client/modules/{feature}/*.gd  → nếu polish code lan sang sub-scene scripts

  Đánh giá theo 5 tiêu chí: Feel, Completeness, E2E coverage, Consistency, Tween safety R1-R4.
  Ghi kết quả vào specs/{feature}/polish/review.md.
  Trả về: status PASS/NEEDS REVISION + danh sách issues nếu có."
)
```

Nhận kết quả từ subagent → orchestrator quyết định tiếp tục hay quay lại e2e.

## Bước 1 — Load context (nếu không dùng subagent)

> Fallback khi không có Agent tool. Đọc lại tất cả từ disk — không tin context conversation.

```
# Rubrics/rules — luôn đọc lại, ngắn, cần đúng version
Glob "docs/rubrics/polish-*.md"
Glob "docs/rubrics/review/polish-*.md"    → nếu tồn tại
docs/rules/polish-conventions.md

# Output files — source of truth của e2e phase
specs/{feature}/polish/spec.md            → polish items gốc, đối chiếu đã implement đủ chưa
specs/{feature}/polish/e2e.md             → testcases expected

# Implementation — đọc lại từ disk, không dùng version trong context
client/modules/{feature}/{feature}.gd
client/modules/{feature}/{feature}.showcase.gd
```

## Bước 2 — Review theo 4 tiêu chí

### 1. Feel (30đ) — cảm giác đúng không?

```
✓/✗ Button press có feedback rõ ràng?
✓/✗ Transitions smooth (không pop/flash)?
✓/✗ Audio phù hợp với action?
✓/✗ Error state có clear indicator?
✓/✗ Loading state có progress indicator?
```

### 2. Completeness (30đ) — đủ chưa?

```
✓/✗ Tất cả polish items trong spec.md đã implement?
✓/✗ Tất cả protocol events có visual/audio feedback?
✓/✗ Tất cả states có transition animation?
✓/✗ Không còn debug code (print, breakpoint)?
✓/✗ Không còn placeholder audio?
```

### 3. E2E coverage (20đ)

```
✓/✗ Tất cả testcases trong e2e.md đã test?
✓/✗ Full flow (open→interact→close) test pass?
✓/✗ Không có audio overlap trong full flow?
✓/✗ Không có animation stack khi rapid tap?
```

### 4. Consistency (20đ)

```
✓/✗ Duration constants dùng thống nhất (không hardcode)?
✓/✗ Easing functions nhất quán với polish-conventions.md?
✓/✗ Audio bus đúng ("SFX", không hardcode volume)?
✓/✗ Style nhất quán với features khác?
```

### 5. Tween safety — R1-R4

```
✓/✗ R1: Mỗi animate func có kill tween cũ trước create_tween()?
✓/✗ R2: Không tween position trên node trong Container?
✓/✗ R3: queue_free dùng tween_callback, không gọi trực tiếp?
✓/✗ R4: z_index set cố định trong _ready(), không thay đổi trong tween?
✓/✗ _test_polish_rapid_tap pass (không stack tween)?
```

## Bước 3 — Quyết định

- **Critical** (completeness, crash) → quay lại `polish-e2e`, fix, re-test, re-review
- **Warning** (feel, consistency) → fix tại chỗ nếu nhỏ
- **Pass** → tiếp tục polish-grader

## Bước 4 — Ghi review.md

```markdown
# {Feature} — Polish Review

## Status: PASS / NEEDS REVISION

## Feel
| Item | Status | Ghi chú |
|------|--------|---------|
| Button press feedback rõ | ✓ | |
| Transitions smooth, không pop/flash | ✓ | |
| Audio phù hợp với action | ✓ | |
| Error state có clear indicator | ✓ | |
| Loading state có progress indicator | ✓ | |

## Completeness
| Item | Status | Ghi chú |
|------|--------|---------|
| All polish items in spec.md implemented | ✓ | |
| All protocol events có feedback | ✓ | |
| All states có transition animation | ✓ | |
| No debug code (print, breakpoint) | ✓ | |
| No placeholder audio | ✓ | |

## E2E coverage
| Item | Status | Ghi chú |
|------|--------|---------|
| All testcases có _test_polish_* | ✓ | |
| _test_polish_full_flow pass | ✓ | |
| No audio overlap in full flow | ✓ | |
| No animation stack on rapid tap | ✓ | |

## Consistency
| Item | Status | Ghi chú |
|------|--------|---------|
| Duration constants, không hardcode | ✓ | |
| Easing nhất quán với conventions | ✓ | |
| Audio bus đúng ("SFX") | ✓ | |
| Style nhất quán với features khác | ✓ | |

## Tween safety R1-R4
| Rule | Status | Ghi chú |
|------|--------|---------|
| R1: kill tween trước create_tween | ✓ | |
| R2: không tween position trong Container | ✓ | |
| R3: queue_free qua tween_callback | ✓ | |
| R4: z_index cố định trong _ready() | ✓ | |

## Issues
### Critical
- (none)

### Warning
- (none)

## Back to step
(none) hoặc → quay lại `zgodot-polish-e2e` vì [lý do]
```

Báo về orchestrator: "`zgodot-polish-review` done, status: PASS/NEEDS REVISION"
