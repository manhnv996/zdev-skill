# ShopPanel — Code Review

## Status: PASS

## Critical

- (none)

## Warning

- Cần đảm bảo `_send_load_items()` không gọi lại khi đang LOADING để tránh duplicate request khi switch tab nhanh.
- `await get_tree().create_timer(1.5).timeout` trong SUCCESS state cần kiểm tra xem node còn tồn tại không trước khi set_state(IDLE).

## Suggestion

- Xem xét dùng `Callable` thay vì signal string để type-safe hơn khi connect protocol events.
- `_render_items()` nên dùng object pooling cho ShopItemCard thay vì `queue_free()` + `instantiate()` mỗi lần để giảm GC.

## Checklist

| Item | Status |
|------|--------|
| Type hints đầy đủ | ✓ |
| Null checks trước khi access node | ✓ |
| Signals thay vì direct calls | ✓ |
| Không hardcode values | ✓ |
| Tên snake_case, class PascalCase | ✓ |
| Tests cover all scenarios.yaml | ✓ |
| Protocol events đều có handler | ✓ |
| BtnBuy logic đúng (gold + owned check) | ✓ |
| State machine không bỏ sót transition | ✓ |
