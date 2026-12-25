# ShopPanel — Code Grade

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Correctness | /40 | State machine đúng, gold validation đúng, protocol mapping đủ |
| Test coverage | /30 | 27 test cases cover đủ S-01..S-23 + data model |
| Code quality | /20 | Type hints, signals, không hardcode, snake_case/PascalCase |
| Protocol mapping | /10 | shop_load_items, shop_purchase, shop_cancel_purchase đủ handlers |

## Pass/Fail: PASS (≥70) / FAIL (<70)

## Ghi chú chi tiết

### Correctness (40%)
- State machine có 7 states với transition đầy đủ: IDLE → LOADING → IDLE/EMPTY/ERROR, IDLE → CONFIRMING → PURCHASING → SUCCESS/IDLE/ERROR
- BtnBuy enable logic: check gold AND owned trước khi enable
- Gold validation phải đồng bộ với wallet.gd, không hardcode

### Test coverage (30%)
- Happy path S-01..S-05: ít nhất 11 test functions
- Edge cases S-10..S-14: ít nhất 7 test functions
- Error cases S-20..S-23: ít nhất 5 test functions
- Data model: ít nhất 4 test functions

### Code quality (20%)
- Tất cả hàm có return type hint
- Tất cả params có type hint
- Không có `get_node()` trùng lặp (dùng @onready)
- Không có magic numbers (dùng const hoặc export)

### Protocol mapping (10%)
- `_on_shop_items_loaded` đúng payload
- `_on_shop_purchase_success` đúng payload
- `_on_shop_purchase_failed` xử lý tất cả 4 error codes
