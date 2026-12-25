# {Feature} — Code Grade

## Blockers: N
<!-- N > 0 → FAIL ngay, không tính điểm.
     Verify từng blocker trực tiếp từ file nguồn, không tin review.md một chiều. -->

| # | Blocker | Status |
|---|---------|--------|
| B1 | Test fail | ✓ none / ✗ [tên test] |
| B2 | Scenario missing | ✓ X/X / ✗ thiếu [gdd_ref] |
| B3 | Protocol handler thiếu | ✓ none / ✗ [event name] |
| B4 | Critical issue còn tồn tại | ✓ none / ✗ [file:line] |
| B5 | Logic sai vs flows.yaml | ✓ none / ✗ [state] |
| B6 | File bị bỏ review | ✓ none / ✗ [file] |
| B7 | Late response test thiếu (NET-late) | ✓ có / ✗ thiếu |
| B8 | Duplicate response test thiếu (NET-dup) | ✓ có / ✗ thiếu |
| B9 | Per-error-code test thiếu | ✓ X error_codes / X tests / ✗ thiếu |
| B14 | Mockup scene thiếu (nếu có ui.yaml surface) | ✓ X/X / ✗ thiếu [surface] |

## Score: XX/100
<!-- Chỉ điền khi Blockers = 0. Ghi rõ lý do trừ từng dòng. -->
<!-- Coverage mẫu số từ usecases.yaml (main_flow/alt_flows.kind), NET-* ngoài mẫu số. -->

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
