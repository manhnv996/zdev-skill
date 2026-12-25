# {Feature} — Flow & States

> File này do `zgodot-design-gen` tạo ra tại `specs/{feature}/design/flow.md`.
> Đọc bởi: `zgodot:code` — để hiểu state machine, network flow và viết logic.
> Nếu feature không có network call: bỏ section "Network flow", giữ phần còn lại.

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
| IDLE | btn_refresh pressed | LOADING | send {FEATURE}_INFO |
| LOADING | recv {FEATURE}_INFO error_code==0 | IDLE | render items |
| LOADING | recv {FEATURE}_INFO items rỗng | EMPTY | hiện empty_state |
| LOADING | recv error_code!=0 / timeout | ERROR | hiện error message |
| * | btn_close pressed | — | emit panel_closed, queue_free |

## Network flow

Mô tả vòng lặp đầy đủ: UI action → cmd → server xử lý → event → state transition.
Map 1-1 với `protocol.yaml` — không được có cmd/event ở đây mà thiếu trong protocol.

### Load data

```
[User mở panel / nhấn Retry]
    → send:  {FEATURE}_INFO (cmd_id: XXXX)  via {Feature}InfoSend
    → recv:  {FEATURE}_INFO (cmd_id: XXXX)  via {Feature}InfoRecv
             error_code == 0  → _on_info_recv()  → set_state(IDLE), render items
             error_code != 0  → set_state(ERROR), hiện message theo error_code
          TIMEOUT (load_timeout_sec giây không có recv)
                              → set_state(ERROR), message "Kết nối thất bại"
```

### [Action khác nếu có — ví dụ: claim, purchase]

```
[User nhấn BtnConfirm]
    → send:  {FEATURE}_CLAIM (cmd_id: XXXX)  via {Feature}ClaimSend
    → recv:  {FEATURE}_CLAIM (cmd_id: XXXX)  via {Feature}ClaimRecv
             error_code == 0  → cập nhật balance, emit signal ra ngoài
             error_code != 0  → hiện thông báo lỗi theo error_code
```

## Signals

| Signal | Emit khi | Payload |
|--------|----------|---------|
| item_selected | user chọn item | item_id: String |
| panel_closed | đóng panel | — |

## Flows chính (từ user perspective)

1. User mở panel → LOADING → gửi {feature}_req → nhận {feature}_res → IDLE, hiện items
2. User chọn item → emit item_selected → parent scene xử lý
3. User đóng panel → emit panel_closed → queue_free
4. Load thất bại → ERROR → user nhấn Retry → LOADING → gửi lại {feature}_req
