# {Feature} — Flow & States

## States

| State | Mô tả | Node hiển thị |
|-------|-------|--------------|
| IDLE | Chờ input | body, items |
| LOADING | Đang tải | spinner |
| EMPTY | Không có data | empty_state |
| ERROR | Có lỗi | error_label |

## Transitions

| Từ state | Trigger | Sang state | Side effect |
|----------|---------|------------|-------------|
| IDLE | btn_refresh pressed | LOADING | gọi _load_data() |
| LOADING | data trả về | IDLE | render items |
| LOADING | timeout / error | ERROR | hiện error message |
| * | btn_close pressed | — | emit panel_closed, queue_free |

## Signals

| Signal | Emit khi | Payload |
|--------|----------|---------|
| item_selected | user chọn item | item_id: String |
| panel_closed | đóng panel | — |

## Flows chính

1. User mở panel → LOADING → data load xong → IDLE → hiện items
2. User chọn item → emit item_selected → parent scene xử lý
3. User đóng panel → emit panel_closed → queue_free
