# {Feature} — Code Grade

## Blockers: N
<!-- N > 0 → FAIL ngay, không tính điểm.
     Verify từng blocker trực tiếp từ file nguồn, không tin review.md một chiều. -->

| # | Blocker | Status |
|---|---------|--------|
| B1 | Test fail | ✓ none / ✗ [tên test] |
| B2 | Scenario missing | ✓ X/X / ✗ thiếu [S-XX] |
| B3 | Protocol handler thiếu | ✓ none / ✗ [event name] |
| B4 | Critical issue còn tồn tại | ✓ none / ✗ [file:line] |
| B5 | Logic sai vs flow.md | ✓ none / ✗ [state] |
| B6 | File bị bỏ review | ✓ none / ✗ [file] |
| B7 | Late response test thiếu (S-12) | ✓ có / ✗ thiếu |
| B8 | Duplicate response test thiếu (S-13) | ✓ có / ✗ thiếu |
| B9 | Per-error-code test thiếu | ✓ X error_codes / X tests / ✗ thiếu |

## Score: XX/100
<!-- Chỉ điền khi Blockers = 0. Ghi rõ lý do trừ từng dòng. -->

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Correctness | XX/30 | [lý do trừ nếu có] |
| Quality | XX/25 | [lý do trừ nếu có] |
| Test coverage | XX/25 | happy X/X, edge X/X, error X/X |
| Performance | XX/20 | [lý do trừ nếu có] |

## Pass/Fail: PASS / FAIL

<!-- PASS: blockers=0 và score ≥ 95 -->
<!-- FAIL: còn blocker BẤT KỲ, hoặc score < 95 -->

## Cần cải thiện
<!-- Chỉ ghi khi FAIL. Mỗi dòng: blocker/dimension → việc cụ thể cần làm -->
- (none) ← hoặc list cụ thể
