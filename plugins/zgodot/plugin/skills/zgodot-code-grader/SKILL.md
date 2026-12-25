---
name: zgodot-code-grader
description: Chấm điểm code phase theo rubric. Đọc review.md + testcases.md → gen grader.md với score. Thường được gọi bởi agent zgodot:code sau `zgodot-code-review`.
user-invocable: false
---

# zgodot-code-grader

Mục tiêu: chấm điểm theo `docs/rubrics/code-rubric.md`. Pass khi **tất cả** blockers = 0 **và** score ≥ 95/100. Fail → báo orchestrator để lặp review-grader (tối đa 3 vòng).

## Bước 1 — Load context

```
specs/{feature}/code/review.md      → issues đã tìm thấy
specs/{feature}/code/testcases.md   → coverage summary
client/modules/{feature}/           → code thực tế để verify
docs/rubrics/code-rubric.md         → tiêu chí và thang điểm
specs/{feature}/checklist.yml       → verify code.review: done
```

Nếu `code.review` chưa `done` → dừng, báo orchestrator chạy code-review trước.

## Bước 2 — Kiểm tra blockers (phải = 0 mới được tính điểm)

Blockers là các vấn đề không thể trừ điểm rồi bỏ qua — phải sửa hết.

Đọc lần lượt và verify trực tiếp từ file nguồn, **không tin review.md một chiều**:

| # | Blocker | Verify bằng cách |
|---|---------|-----------------|
| B1 | Có test fail | Đọc `testcases.md` — row nào status != pass → FAIL |
| B2 | Scenario missing | Đếm IDs trong `scenarios.yaml` vs rows trong `testcases.md` — thiếu bất kỳ ID nào → FAIL |
| B3 | Protocol handler thiếu | So từng `server_to_client` entry trong `protocol.yaml` với handlers trong impl — thiếu → FAIL |
| B4 | Critical issue còn tồn tại | `review.md` section Critical có dòng nào không phải `(none)` → FAIL |
| B5 | Logic sai | Đọc `flow.md` transitions, verify impl tương ứng — sai → FAIL |
| B6 | File bị bỏ review | `review.md` bảng Files reviewed có row nào chưa tick ✓ → FAIL |
| B7 | Late response test thiếu | `testcases.md` không có row map tới S-12 → FAIL |
| B8 | Duplicate response test thiếu | `testcases.md` không có row map tới S-13 → FAIL |
| B9 | Per-error-code test thiếu | Số error_codes trong `protocol.yaml` > số error test functions trong test file → FAIL |

Nếu có bất kỳ blocker nào → ghi `Blockers: N` vào grader.md, **không tính điểm**, báo orchestrator sửa hết rồi chạy lại.

## Bước 3 — Chấm điểm (chỉ khi blockers = 0)

Mỗi dimension: bắt đầu từ điểm tối đa, trừ theo issues cụ thể. Ghi rõ lý do trừ.

### Correctness (30đ)
- Base: 30đ
- Mỗi Warning về logic trong review.md: -5
- Mỗi state transition implement không khớp flow.md nhưng không gây crash: -3

### Quality (25đ)
- Base: 25đ
- Thiếu type hint trên bất kỳ public func/var: -2 mỗi chỗ (tối đa -10)
- Naming sai convention: -2 mỗi chỗ (tối đa -5)
- Hardcode magic string/number: -2 mỗi chỗ (tối đa -5)
- Thiếu null check trước node access: -2 mỗi chỗ
- Mỗi Warning issue khác trong review.md: -2

### Test coverage (25đ)
- Base: 25đ
- Cách tính: đếm từ `testcases.md`, không tự estimate
  - Happy path: (số scenario S-01..S-09 có test / tổng) × 10đ
  - Edge cases: (số scenario S-10..S-19 có test / tổng) × 8đ
  - Error cases: (số scenario S-20..S-29 có test / tổng) × 7đ
- Test assert "không crash" mà không assert behavior: -2 mỗi test

### Performance (20đ)
- Base: 20đ
- Loop nặng trong `_process()`: -10
- Resource load nhiều lần (warn từ review): -5
- `queue_free()` thiếu hoặc sai chỗ: -5

## Bước 4 — Ghi grader.md

Ghi vào `specs/{feature}/code/grader.md` theo template:
[references/code/templates/grader.md](../../references/code/templates/grader.md)

Ví dụ đầy đủ: [references/examples/code-example.md](../../references/examples/code-example.md) — phần `specs/wallet/code/grader.md`.

## Bước 5 — Xử lý kết quả

- **Blockers > 0** → FAIL, báo orchestrator danh sách blockers cụ thể (B1-B9) cần fix
- **Blockers = 0 và score < 95** → FAIL, báo orchestrator dimension nào thấp và cần cải thiện gì cụ thể
- **Blockers = 0 và score ≥ 95** → PASS, update checklist, báo orchestrator tiếp tục

**Vòng lặp review → grader tối đa 3 vòng.** Sau vòng 3 vẫn FAIL:
- Nếu còn blocker → escalate lên user: mô tả blocker, lý do không tự resolve được, yêu cầu quyết định
- Nếu score 90–94 (gần đạt) → orchestrator có thể quyết định accept với ghi chú, không cần hỏi user
- Nếu score < 90 → escalate lên user

## Bước 6 — Update checklist

```yaml
code.grader: done
```

Báo về orchestrator: "`zgodot-code-grader` done, blockers: N, score: XX/100, status: PASS/FAIL"
