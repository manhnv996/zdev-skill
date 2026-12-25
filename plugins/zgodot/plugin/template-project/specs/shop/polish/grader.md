# ShopPanel — Polish Grade

## Score: pending/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Feel | /30 | press feedback, smooth transitions, satisfying purchase animation |
| Completeness | /30 | 12 polish items, không debug, không placeholder audio, 5 sfx |
| E2E coverage | /20 | P-01..P-12 pass rate, full flow P-12 không glitch |
| Consistency | /20 | ANIM_ constants, audio bus SFX, Tween nhất quán |

## Automated checks
- Hardcoded durations (không qua ANIM_ const): ?
- ANIM_ constants định nghĩa: ?/6
- Debug lines (print/breakpoint): ?
- Wrong audio bus (không phải "SFX"): ?
- Tests pass: ?/12

## Ghi chú chi tiết

### Feel (30%)
- Panel open TRANS_BACK tạo cảm giác "bounce" thú vị
- Item select TRANS_ELASTIC tạo cảm giác responsive
- Coin shower là highlight animation, không nên quá dài (tối đa 1.0s)
- Gold flash phải đủ nhanh (0.4s) để không làm gián đoạn flow

### Completeness (30%)
- 12 animation items trong spec đều phải có
- 5 sfx files đều phải trong bus "SFX"
- Không có `print()` hay `breakpoint` nào còn sót

### E2E coverage (20%)
- P-12 (full flow) là test quan trọng nhất — animation không overlap
- P-05 (BtnBuy pulse) phải dừng đúng lúc

### Consistency (20%)
- Tất cả durations qua ANIM_ const, không hardcode 0.35 trực tiếp
- Dùng Tween cho tất cả animation, không mix AnimationPlayer

## Pass/Fail: pending
