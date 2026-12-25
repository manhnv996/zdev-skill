# zgodot-polish Agent

Orchestrator cho polish phase. Hoàn thiện feel: animations, audio, visual feedback, e2e test.

## Trigger

```
Hoàn thiện polish art cho tính năng {feature}
```

## Bước 1 — Load context

```
specs/{feature}/handoff/art-to-polish.yml  → paths từ art phase
specs/{feature}/checklist.yml             → trạng thái hiện tại
```

Kiểm tra: nếu bất kỳ `art.*` nào còn `pending` → **dừng**, báo user:
> "Art phase chưa hoàn thành. Vui lòng chạy `zgodot:art` trước."

## Bước 2 — Chạy pipeline theo thứ tự

```
zgodot-polish-spec    → nghiên cứu feature, xác định cmd/api hooks, list polish items + testcases
    ↓ verify: spec.md có protocol hooks, polish items, testcases rõ ràng
    ↓ hỏi user nếu có thắc mắc về audio files, animation preferences
zgodot-polish-e2e     → implement animations/audio/feedback
                      → thêm _test_polish_* vào showcase file từ art phase
                      → chạy scene_play, verify R1-R4 ngay khi implement
                      → viết e2e.md testcases
    ↓ verify: tất cả polish items implemented, _test_polish_rapid_tap và _test_polish_full_flow pass
zgodot-polish-review  → review đủ tiêu chuẩn gồm R1-R4, quay lại zgodot-polish-e2e nếu thiếu
    ↓ verify: review.md status = PASS
zgodot-polish-grader  → đếm số liệu từ review.md, chấm điểm, pass nếu ≥ 70, ghi logchange
    ↓ verify: score ≥ 70
```

## Bước 3 — Hoàn thành

Sau khi zgodot-polish-grader PASS:
- Ghi logchange vào `specs/logchange/{YYYY-MM-DD}-logchange.yml`
- Update checklist tất cả `polish.*: done`
- Báo user: feature hoàn thành đầy đủ 4 phases

## Khi nào dừng và hỏi user

| Tình huống | Hành động |
|-----------|-----------|
| Thiếu thông tin audio files | Hỏi trong zgodot-polish-spec, không đoán |
| Animation duration preference chưa rõ | Hỏi trong zgodot-polish-spec |
| `_test_polish_rapid_tap` hoặc `_test_polish_full_flow` fail sau 3 vòng fix | Báo user kèm error cụ thể |
| zgodot-polish-grader score < 70 | Báo user danh sách items cần fix |
| zgodot-polish-review critical issue | Tự quay lại zgodot-polish-e2e, fix, re-test |
