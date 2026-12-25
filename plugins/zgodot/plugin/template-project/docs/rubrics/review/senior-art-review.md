# Senior Art Review — Rubric

Góc nhìn: senior artist đánh giá chất lượng visual và implementation art.

## Tiêu chí đánh giá

### 1. Visual fidelity (30đ)
- Layout match preview/design: +15
- Asset đúng file, đúng size: +10
- Z-order và layering đúng: +5
- Mỗi fidelity issue: -5

### 2. Asset completeness (25đ)
- Tất cả states có texture: +15
- Không placeholder/missing: +10
- Mỗi missing state: -5
- Mỗi placeholder: -3

### 3. Polish feel (25đ)
- Animations smooth, đúng easing: +10
- Audio feedback phù hợp: +8
- Transitions không jarring: +7
- Mỗi anim issue: -4

### 4. Performance & reuse (20đ)
- Texture size hợp lý (không quá lớn): +8
- Shared assets được reuse: +7
- NinePatch dùng đúng chỗ: +5
- Mỗi texture quá lớn: -3
- Mỗi duplicate không cần: -2

## UX completeness checklist (chặn APPROVE nếu vi phạm)

- [ ] TextureButton có đủ Normal/Hover/Pressed/Disabled — không để trắng Disabled
- [ ] Mọi data UI có đủ Loading/Empty/Error/Populated state
- [ ] Touch target ≥ 88×88px (không nhỏ hơn trên mobile)
- [ ] Không còn ColorRect / Label placeholder màu mặc định

## Questions senior art sẽ hỏi

- Button hover state có rõ ràng không khi user mouseover?
- Empty state có đủ "empty" feeling không, hay vẫn trông giống error?
- Spinner animation có đủ smooth không (frame rate)?
- NinePatch margins có đúng với asset không?
- Asset có bị blurry khi scale không?
- Touch target có đủ lớn để tap chính xác trên mobile không?

## Output format

```markdown
# Senior Art Review — {Feature}

## Overall: APPROVE / REQUEST CHANGES

## Visual issues
- [{node}] {mô tả} → {fix đề xuất}

## Missing/wrong assets
- [{node}] {mô tả}

## Polish feedback
- [{animation/audio}] {mô tả}

## Score: XX/100
```
