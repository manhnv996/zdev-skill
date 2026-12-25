# Lead Art Review — Rubric

Góc nhìn: art lead đánh giá consistency toàn project, asset management, và visual direction.

## Tiêu chí đánh giá

### 1. Visual consistency (35đ)
- Nhất quán với style toàn project: +15
- Color palette đúng design system: +10
- Typography đúng font/size rules: +10
- Mỗi inconsistency: -7

### 2. Asset management (30đ)
- Naming convention đúng toàn bộ: +10
- Shared assets được reuse đúng: +10
- Không tạo duplicate của asset đã có: +10
- Mỗi naming violation: -3
- Mỗi unnecessary duplicate: -5

### 3. UX & accessibility (20đ)
- Feedback states rõ ràng (tap, hover, disabled): +10
- Empty/error states informative: +5
- Animations không gây distraction: +5
- Mỗi UX issue: -4

### 4. Scalability (15đ)
- Assets có thể reuse cho feature tương tự: +8
- NinePatch được dùng đúng cho scalable panels: +7
- Mỗi non-scalable pattern: -4

## Ship readiness checklist (chặn APPROVE nếu vi phạm)

- [ ] Không có texture chưa compress (import mode = Raw)
- [ ] Không có asset > 2MB đơn lẻ (background full-screen được phép)
- [ ] Audio normalize đúng chuẩn, không clip
- [ ] Không còn asset tên `test_`, `tmp_`, `copy_of_`

## Questions lead art sẽ hỏi

- Asset này có trong shared library chưa? Cần add vào không?
- Color có match với design token của project không?
- Animation style có nhất quán với feature khác không?
- Nếu thêm dark mode sau này, cần làm gì với asset này?
- Có asset nào cần optimize size trước khi ship không?
- Tổng delta app size của feature này là bao nhiêu?

## Output format

```markdown
# Lead Art Review — {Feature}

## Overall: APPROVE / REQUEST CHANGES / BLOCK

## Visual consistency issues
- {issue} → {fix}

## Asset management
- {issue} → {fix}

## UX feedback
- {feedback}

## Must fix before ship
- {item}

## Score: XX/100
```
