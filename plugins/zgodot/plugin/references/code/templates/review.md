# {Feature} — Code Review

## Status: PASS / NEEDS REVISION

<!-- PASS: không còn Critical, tất cả files đã review, tất cả scenarios có test -->
<!-- NEEDS REVISION: còn Critical bất kỳ, hoặc có file/scenario chưa được review -->

## Files reviewed

<!-- Liệt kê TOÀN BỘ files trong client/modules/{feature}/ và client/tests/{feature}/
     Mỗi file phải tick ✓ sau khi review. Không được bỏ file nào. -->

| File | Lines | Status |
|------|-------|--------|
| `client/modules/{feature}/{feature}.gd` | N | ✓ reviewed |
| `client/modules/{feature}/{feature}_ui.gd` | N | ✓ reviewed |
| `client/modules/{feature}/{feature}_data.gd` | N | ✓ trivial — no issues |
| `client/tests/{feature}/unit/test_{feature}.gd` | N | ✓ reviewed |

## Critical
<!-- issue phải fix trước khi pipeline tiếp tục — không tự sửa, báo orchestrator -->
<!-- Format: [file:line] mô tả → hướng fix gợi ý -->
- (none)

## Warning
<!-- nên fix, không chặn pipeline -->
- (none)

## Suggestion
<!-- optional, ghi chú cho lần sau -->
- (none)

## Checklist tổng hợp

| Dimension | Item | Status |
|-----------|------|--------|
| Correctness | State transitions đúng với flow.md | ✓ / ✗ |
| Correctness | Tất cả protocol handlers đủ | ✓ / ✗ |
| Correctness | Từng error_code xử lý riêng | ✓ / ✗ |
| Correctness | Signals đúng payload type | ✓ / ✗ |
| Quality | Type hints đầy đủ | ✓ / ✗ |
| Quality | Naming convention đúng | ✓ / ✗ |
| Quality | Không hardcode | ✓ / ✗ |
| Quality | @onready / null checks | ✓ / ✗ |
| Test | Tất cả scenarios có test | ✓ / ✗ |
| Test | Handler entry point đúng | ✓ / ✗ |
| Test | Late / duplicate response test | ✓ / ✗ |
| Test | Per-error-code + unknown fallback | ✓ / ✗ |
| Performance | Không loop nặng trong _process | ✓ / ✗ |
| Performance | Resource load đúng chỗ | ✓ / ✗ |

## Pass condition verdict

- [ ] Không còn Critical issue
- [ ] Tất cả N files đã tick ✓ trong bảng Files reviewed
- [ ] Tất cả scenarios.yaml có test (X/X)
- [ ] Tất cả Correctness items ✓
