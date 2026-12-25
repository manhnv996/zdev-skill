# Code Rubric

Agent `zgodot:code` dùng rubric này để chấm điểm code phase.

## Correctness (30 điểm)
- 30: Tất cả GUT tests pass, logic đúng với spec, mọi error code được xử lý riêng
- 20: Tests pass nhưng có 1-2 edge case chưa xử lý
- 10: Tests có fail, nhưng happy path đúng
- 0: Logic sai hoặc crash

## Quality (25 điểm)
- 25: Clean, idiomatic GDScript, follow conventions hoàn toàn, signal disconnect đúng
- 20: Nhỏ lẻ vi phạm convention, không ảnh hưởng readability
- 10: Code khó đọc, naming không rõ, hoặc signal leak tiềm ẩn
- 0: Không follow conventions, debug code còn sót, hardcode

## Test coverage (25 điểm)
- 25: Cover happy path + tất cả edge cases + mỗi error code có test riêng
- 20: Cover happy path + phần lớn edge cases
- 10: Chỉ cover happy path
- 0: Không có test hoặc test không chạy được

## Safety & performance (20 điểm)
- 20: Không memory leak, await có guard is_inside_tree(), không logic nặng trong _process
- 15: Có 1 vấn đề nhỏ không ảnh hưởng UX
- 10: Có bottleneck ảnh hưởng UX, hoặc signal connect không disconnect
- 0: Memory leak rõ ràng, crash tiềm ẩn, hoặc data nhạy cảm bị log

## Ngưỡng pass: 70/100
