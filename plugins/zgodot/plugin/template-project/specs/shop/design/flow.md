# ShopPanel — Flow & States

## States

| State | Mô tả | Node hiển thị |
|-------|-------|--------------|
| IDLE | Đang hiển thị danh sách item, chờ input | PanelBody, ItemGrid, Footer |
| LOADING | Đang tải danh sách item từ server | Spinner |
| CONFIRMING | Đang hiển thị dialog xác nhận mua | PanelBody + ConfirmDialog overlay |
| PURCHASING | Đang chờ server xử lý giao dịch | Spinner (overlay BtnBuy) |
| SUCCESS | Mua thành công, hiện thông báo và cập nhật gold | PanelBody (gold flash, item badge) |
| EMPTY | Category không có item nào | EmptyState |
| ERROR | Lỗi kết nối hoặc lỗi server | ErrorPanel |

## Transitions

| Từ state | Trigger | Sang state | Side effect |
|----------|---------|------------|-------------|
| — | show_panel() gọi | LOADING | gửi `shop_load_items`, reset selection |
| LOADING | `shop_items_loaded` nhận | IDLE | render ItemGrid, cập nhật LblGold |
| LOADING | `shop_items_loaded` items rỗng | EMPTY | hiện EmptyState |
| LOADING | timeout / lỗi mạng | ERROR | hiện ErrorPanel với thông báo |
| IDLE | BtnBuy pressed | CONFIRMING | hiện confirm dialog |
| CONFIRMING | Confirm "Có" | PURCHASING | gửi `shop_purchase`, disable BtnBuy |
| CONFIRMING | Confirm "Không" / BtnClose confirm | IDLE | đóng dialog |
| PURCHASING | `shop_purchase_success` nhận | SUCCESS | cập nhật gold, đánh dấu item owned |
| PURCHASING | `shop_purchase_failed` nhận | IDLE | hiện thông báo lỗi inline |
| PURCHASING | timeout server | ERROR | hiện ErrorPanel |
| SUCCESS | Tự động sau 1.5s | IDLE | item card cập nhật owned badge |
| ERROR | BtnRetry pressed | LOADING | gửi lại `shop_load_items` |
| * | BtnClose pressed | — | emit panel_closed, hide panel |
| * | BtnDim pressed (click ngoài) | — | emit panel_closed, hide panel |
| IDLE | tab_changed(tab_idx) | LOADING | gửi `shop_load_items` với category mới |

## Signals

| Signal | Emit khi | Payload |
|--------|----------|---------|
| item_purchased | Mua item thành công | item_id: String, quantity: int |
| panel_closed | Người dùng đóng panel | — |
| gold_updated | Gold thay đổi sau giao dịch | new_gold: int |
| state_changed | State machine chuyển state | new_state: State |

## Flows chính

### Flow 1 — Mở và duyệt shop
1. Parent scene gọi `shop_panel.show_panel()`
2. ShopPanel → LOADING → gửi `shop_load_items {category: "weapons", page: 1}`
3. Server trả `shop_items_loaded {items: [...], current_gold: 500}`
4. ShopPanel → IDLE → render ItemGrid, cập nhật LblGold "🪙 500"
5. Người dùng click tab "Giáp" → LOADING → gửi `shop_load_items {category: "armor", page: 1}`
6. Hiện items mới sau khi server trả về

### Flow 2 — Mua item thành công
1. Người dùng chọn item (click ShopItemCard) → Footer cập nhật tên + giá
2. BtnBuy enabled nếu đủ gold và chưa sở hữu
3. Người dùng nhấn BtnBuy → CONFIRMING → hiện dialog "Mua [Tên item] với giá 🪙 X?"
4. Người dùng nhấn "Có" → PURCHASING → gửi `shop_purchase {item_id: "sword_01", quantity: 1}`
5. Server trả `shop_purchase_success {item_id: "sword_01", new_gold: 450, item_data: {...}}`
6. ShopPanel → SUCCESS → emit item_purchased("sword_01", 1), emit gold_updated(450)
7. LblGold cập nhật, item card hiện owned badge
8. Sau 1.5s → về IDLE

### Flow 3 — Mua thất bại (không đủ gold)
1. Server trả `shop_purchase_failed {error_code: "ERR_NOT_ENOUGH_GOLD"}`
2. ShopPanel → IDLE → hiện toast "Không đủ vàng!"
3. BtnBuy tự disabled (gold < price)

### Flow 4 — Đóng panel
1. Người dùng nhấn BtnClose hoặc click BgDim
2. emit panel_closed
3. Chạy animation close (fade out)
4. hide() hoặc queue_free() tùy config
