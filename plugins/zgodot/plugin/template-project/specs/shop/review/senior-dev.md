# Senior Dev Review — shop

## Overall: APPROVE

## Score: 88/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Correctness | 36/40 | State machine đúng, gold validation đúng, protocol mapping đủ |
| Test coverage | 27/30 | 27 test cases cover S-01..S-23 + data model |
| Code quality | 18/20 | Type hints đủ, signals thay vì direct calls, snake_case/PascalCase đúng |
| Protocol mapping | 7/10 | 3 commands, 3 events, 4 error codes đều có handler |

## Critical issues

- `shop.gd`: Cần đảm bảo `_send_load_items()` có guard check `if _current_state == State.LOADING: return` để tránh duplicate request khi switch tab nhanh. Nếu thiếu có thể gây race condition với server response.
- `shop.gd`: Block `await get_tree().create_timer(1.5).timeout` trong SUCCESS state phải kiểm tra `if not is_inside_tree(): return` trước khi gọi `_set_state(State.IDLE)` để tránh crash khi panel bị queue_free trong khi đang await.

## Warnings

- `shop_ui.gd`: `_render_items()` nên dùng object pooling cho ShopItemCard thay vì `queue_free()` + `instantiate()` mỗi lần để tránh GC spike khi switch tab nhanh.
- `shop.gd`: Timeout server (S-22) cần implement rõ ràng — recommend dùng `get_tree().create_timer(10.0)` và cancel khi nhận response, thay vì để trôi nổi.
- `test_shop.gd`: Mock wallet.gd cần dùng interface/duck typing, không inject trực tiếp singleton để unit test không phụ thuộc autoload.

## Suggestions

- Xem xét cache danh sách item theo category để không phải load lại khi switch tab về category đã load (có thể invalidate khi purchase success).
- `shop_data.gd`: Thêm `func is_affordable(gold: int) -> bool: return price <= gold` vào ShopItem để logic này không nằm rải rác.
- Tách `_update_buy_button()` ra `shop_ui.gd` thay vì `shop.gd` để giữ separation of concerns đúng hơn.

## Questions senior dev sẽ hỏi

- Khi người dùng đóng panel đang ở PURCHASING state, `shop_cancel_purchase` có được gửi không? Cần confirm với design.
- `user_id` trong PurchaseRequest lấy từ đâu? Global singleton hay truyền qua `initialize(config)`?
- ShopItemCard có cần handle double-tap hay không? Nếu tap nhanh 2 lần có mở confirm dialog 2 lần không?
