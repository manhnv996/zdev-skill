# ShopPanel — Design Review

## Status: PASS

## Map docs → design

| Docs item | Covered trong | Status |
|-----------|--------------|--------|
| Flow: mở panel, load items | flow.md#Flow 1 | ✓ |
| Flow: mua item thành công | flow.md#Flow 2 | ✓ |
| Flow: mua thất bại | flow.md#Flow 3 | ✓ |
| Flow: đóng panel | flow.md#Flow 4 | ✓ |
| State CONFIRMING (confirm dialog) | flow.md#States | ✓ |
| State PURCHASING (chờ server) | flow.md#States | ✓ |
| State SUCCESS sau mua | flow.md#States | ✓ |
| Edge: không đủ gold → BtnBuy disabled | scenarios.yaml S-11 | ✓ |
| Edge: item đã owned | scenarios.yaml S-12 | ✓ |
| Edge: category rỗng → EMPTY | scenarios.yaml S-10 | ✓ |
| Error: server timeout khi mua | scenarios.yaml S-22 | ✓ |
| Error: ERR_ITEM_NOT_FOUND | scenarios.yaml S-23 | ✓ |
| Constraint: max 12 items/page | data.yaml#constraints | ✓ |
| Constraint: price > 0 | data.yaml#constraints | ✓ |
| Constraint: quantity = 1 | data.yaml#constraints | ✓ |
| Protocol: shop_load_items | protocol.yaml | ✓ |
| Protocol: shop_purchase | protocol.yaml | ✓ |
| Protocol: shop_cancel_purchase | protocol.yaml | ✓ |
| Signal: item_purchased | flow.md#Signals | ✓ |
| Signal: gold_updated | flow.md#Signals | ✓ |
| Dep: wallet.gd | data.yaml#dependencies | ✓ |
| Dep: inventory.gd | data.yaml#dependencies | ✓ |
| Node: TabBar chuyển category | nodes.md | ✓ |
| Node: Footer với BtnBuy | nodes.md | ✓ |
| Node: BgDim click để đóng | nodes.md | ✓ |

## Issues

- Không có issues, tất cả yêu cầu đã được cover.

## TBD chưa được resolve

- Phân trang (pagination): flow.md đề cập `total_pages` nhưng chưa có nút "Trang tiếp theo" trong nodes.md — cân nhắc thêm nút phân trang hoặc infinite scroll nếu category có > 12 items. Hiện tại chấp nhận tải full 12 items/page là đủ cho MVP.
- Confirm dialog: chưa định nghĩa là Node riêng hay dùng Godot AcceptDialog built-in — để code phase quyết định.
