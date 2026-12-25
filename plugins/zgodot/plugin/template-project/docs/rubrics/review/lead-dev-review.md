# Lead Dev Review — Rubric

Góc nhìn: tech lead đánh giá architecture, maintainability, và alignment với project standards.

## Tiêu chí đánh giá (cao hơn senior — focus vào big picture)

### 1. Architecture alignment (35đ)
- Follow project conventions nhất quán: +15
- Không vi phạm module boundaries: +10
- Signal flow đúng pattern toàn project: +10
- Mỗi architecture violation: -8

### 2. Maintainability (30đ)
- Code dễ đọc, dễ modify: +15
- Không over-engineer: +8
- Constants và config tách rõ: +7
- Mỗi maintainability issue: -5

### 3. Scalability concerns (20đ)
- Không hardcode assumptions: +10
- Patterns có thể reuse cho feature khác: +10
- Mỗi scalability issue: -5

### 4. Risk assessment (15đ)
- Không có breaking changes ẩn: +8
- Side effects được document: +7
- Mỗi undocumented side effect: -5

## Security & data checklist (chặn APPROVE nếu vi phạm)

- [ ] Không expose session token / credential trong log hoặc signal payload
- [ ] Không store sensitive data trong plain text (ConfigFile, Dictionary without encryption)
- [ ] Input từ server được validate trước khi dùng (tránh crash từ malformed packet)
- [ ] Không có hard-coded server endpoint / credentials trong code

## Questions lead dev sẽ hỏi

- Feature này có affect features khác không? Signals được document chưa?
- Nếu cần thêm 1 state mới, mất bao nhiêu công?
- Constants có nên move vào global config không?
- Pattern này có nhất quán với feature khác trong project không?
- Tech debt nào được tạo ra, có plan trả không?
- Nếu server down hoặc timeout, user experience như thế nào?

## Output format

```markdown
# Lead Dev Review — {Feature}

## Overall: APPROVE / REQUEST CHANGES / BLOCK

## Architecture concerns
- {concern} → {action required}

## Maintainability issues
- {issue} → {suggestion}

## Risk flags
- {risk} → {mitigation}

## Tech debt created
- {debt item} — priority: high/medium/low

## Score: XX/100
```
