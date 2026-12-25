# Design Rubric

Agent `zgodot:design` dùng rubric này để chấm điểm design phase.

## Completeness (30 điểm)
- 30: Tất cả user stories có trong spec, không thiếu case nào
- 20: Thiếu 1-2 user stories nhỏ
- 10: Thiếu user story chính
- 0: Spec quá sơ sài, không đủ để implement

## Clarity (30 điểm)
- 30: Agent sau đọc được mà không cần hỏi thêm bất kỳ điều gì
- 20: Cần hỏi thêm 1-2 chi tiết nhỏ
- 10: Nhiều điểm ambiguous, cần clarification
- 0: Không đủ rõ để làm việc

## Feasibility (20 điểm)
- 20: Hoàn toàn implement được trong Godot với resources hiện có
- 15: Cần thêm 1 dependency nhỏ ngoài dự kiến
- 10: Một phần khó implement, cần giải pháp thay thế
- 0: Không khả thi về mặt kỹ thuật

## Edge cases (20 điểm)
- 20: Xử lý đầy đủ: null, empty, error, concurrent actions
- 15: Thiếu 1-2 edge case nhỏ
- 10: Thiếu edge case quan trọng
- 0: Không có edge case nào

## Ngưỡng pass: 70/100
