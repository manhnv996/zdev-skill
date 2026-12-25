# Polish Rubric

Agent `zgodot:polish` dùng rubric này để chấm điểm polish phase.

## Feel (30 điểm)
- 30: Animations smooth, responsive, đúng easing conventions
- 20: Hầu hết đúng, 1-2 animation hơi cứng
- 10: Animations có nhưng feel không tốt (linear, jarring)
- 0: Không có animation, UI static hoàn toàn

## Completeness (30 điểm)
- 30: Không còn placeholder, debug print, test nodes
- 20: Còn 1-2 debug print nhỏ không ảnh hưởng
- 10: Còn placeholder hoặc debug code visible với user
- 0: Nhiều placeholder, chưa polish

## E2E coverage (20 điểm)
- 20: Tất cả scenarios trong e2e.md đều pass
- 15: 1 scenario minor fail, không ảnh hưởng happy path
- 10: Happy path pass nhưng error/edge states fail
- 0: Happy path fail

## Consistency (10 điểm)
- 10: Feel đồng nhất với các feature khác trong game, duration constants dùng đúng
- 7: Gần đồng nhất, 1-2 điểm khác biệt nhỏ
- 4: Khác biệt rõ về animation speed hoặc easing
- 0: Hoàn toàn khác phong cách game hoặc hardcode duration

## Tween safety R1-R4 (10 điểm)
- 10: Tất cả 4 rules pass — xem polish-conventions.md
- Mỗi rule vi phạm: -2 đến -4 tùy severity
- R1 vi phạm (tween không kill): -4 (bug production)
- R3 vi phạm (queue_free trong tween): -4 (crash)

## Performance (bonus check — chặn PASS nếu vi phạm)
- Không FPS drop rõ ràng trong animation (< 30fps trên target device)
- Animation callback không trigger resource load
- Tween duration tổng ≤ 500ms cho 1 interaction

## Ngưỡng pass: 70/100
