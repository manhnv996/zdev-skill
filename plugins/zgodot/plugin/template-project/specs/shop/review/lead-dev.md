# Lead Dev Review — shop

## Overall: APPROVE

## Score: 85/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Architecture alignment | 30/35 | Tách shop.gd + shop_ui.gd + shop_data.gd đúng pattern, wallet/inventory dependency rõ ràng |
| Maintainability | 26/30 | Signals thay vì direct calls, state machine rõ, type hints đủ |
| Scalability concerns | 17/20 | Object pool cho card chưa implement, category cache chưa có |
| Risk assessment | 12/15 | Race condition duplicate request đã flag, timeout implementation cần verify |

## Senior Dev Review — Validation

- Senior findings confirmed: ["duplicate request guard", "await node check", "object pooling", "timeout implementation"]
- Senior findings disputed: []
- Senior findings missed: ["wallet integration: nên dùng signal wallet.gold_changed thay vì poll trong _update_buy_button để real-time update khi có external gold change"]

## Issues fixed in this review

- (none — chưa có implementation để verify)

## Issues escalated to zgodot:bugs

- (none — pre-implementation review)

## Issues pending user decision

- **Pagination UI**: design.review.md đề cập TBD về pagination khi > 12 items. Hiện tại spec code chưa có nút "Trang tiếp theo". Options: (A) infinite scroll, (B) prev/next buttons, (C) giới hạn cứng 12 items và không phân trang. Cần user quyết định trước khi implement.
- **Confirm dialog**: dùng Godot built-in `AcceptDialog` hay custom node? Built-in nhanh hơn nhưng khó style theo theme merchant. Custom node đẹp hơn nhưng tốn thêm 1-2h implement.
- **shop_cancel_purchase khi đóng panel ở PURCHASING**: behavior chưa confirmed với design — nên gửi cancel command hay không?

## Tech debt created

- Object pool cho ShopItemCard — priority: medium (có thể thêm sau khi verify performance thực tế)
- Category cache để tránh reload khi switch tab về cũ — priority: low (MVP không cần)
- wallet.gold_changed signal thay vì check trong _update_buy_button — priority: medium

## Must fix before show to user

- Guard check duplicate request trong `_send_load_items()`
- Check `is_inside_tree()` trước `_set_state()` trong SUCCESS await block

## Final summary for user

ShopPanel có architecture rõ ràng với state machine 7 states, tách biệt logic (shop.gd) và UI (shop_ui.gd), protocol mapping đầy đủ. Điểm cần chú ý: cần fix 2 critical issues về guard check trước khi release, và cần user confirm về pagination và confirm dialog style để implementation đúng hướng ngay từ đầu.
