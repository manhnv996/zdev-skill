# Senior Dev Review — Rubric

Góc nhìn: kỹ sư senior đọc code và đánh giá chất lượng kỹ thuật.

## Tiêu chí đánh giá

### 1. Correctness (30đ)
- Logic đúng với spec và flow.md: +15
- Edge cases được handle: +10
- Protocol events đầy đủ handler: +5
- Mỗi logic sai: -5
- Mỗi missing handler: -3

### 2. Code quality (25đ)
- Type hints đầy đủ: +8
- Naming conventions đúng: +5
- Không hardcode: +5
- Null safety đủ: +4
- Signal-based communication: +3
- Mỗi Critical violation: -5
- Mỗi Warning: -2

### 3. Test coverage (25đ)
- Happy path covered: +10
- Edge cases covered: +8
- Error cases covered: +7
- Mỗi scenario missing: -5

### 4. Performance (20đ)
- Không load trong _process: +10
- Resource management đúng: +5
- Không memory leak tiềm ẩn: +5
- Mỗi performance issue: -5

## Safety checklist (chặn APPROVE nếu vi phạm)

- [ ] Signal connect → có disconnect trong `_exit_tree()` hoặc `CONNECT_ONE_SHOT`
- [ ] `await` → có guard `is_inside_tree()` sau khi resume
- [ ] Không có `print()` / `breakpoint` trong production path
- [ ] Không log data nhạy cảm (token, password, uid dạng raw)
- [ ] Mọi error_code từ server có handler riêng, không gộp chung

## Questions senior dev sẽ hỏi

- Nếu data thay đổi đột ngột, code có handle không?
- queue_free được gọi đúng chỗ chưa?
- Signal disconnect khi node free không?
- Có race condition nào giữa tween và state change không?
- Test đang test behavior hay implementation detail?
- Nếu server trả về error_code mới chưa biết, UI có crash không?

## Output format

```markdown
# Senior Dev Review — {Feature}

## Overall: APPROVE / REQUEST CHANGES

## Critical issues
- [{file}:{line}] {mô tả} → {fix đề xuất}

## Warnings
- [{file}:{line}] {mô tả} → {fix đề xuất}

## Suggestions
- {gợi ý không bắt buộc}

## Score: XX/100
```
