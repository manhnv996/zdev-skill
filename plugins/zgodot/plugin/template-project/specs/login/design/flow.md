# Login — Flow & States

## States

| State | Mô tả | Node hiển thị |
|-------|-------|--------------|
| IDLE | Chờ user nhập username/password | Body (form), BtnLogin, LblTitle |
| LOADING | Đang gửi request và chờ server phản hồi | Spinner, BtnLogin (disabled) |
| SUCCESS | Đăng nhập thành công, panel sắp đóng | Body (brief flash), hiệu ứng success |
| ERROR | Server trả về lỗi hoặc validation fail | Body, LblError (visible) |

## Transitions

| Từ state | Trigger | Sang state | Side effect |
|----------|---------|------------|-------------|
| IDLE | BtnLogin pressed, input hợp lệ | LOADING | Gửi `login_request` cmd, disable BtnLogin, ẩn LblError |
| IDLE | InputUsername/InputPassword thay đổi | IDLE | Enable/disable BtnLogin theo validation |
| LOADING | Server emit `login_success` | SUCCESS | Emit `login_success(user_id)`, play sfx_login_success |
| LOADING | Server emit `login_failed` | ERROR | Hiện LblError với nội dung lỗi, emit `login_failed(error_code)` |
| LOADING | Timeout (request_timeout giây) | ERROR | Hiện "Kết nối thất bại, thử lại sau", emit `login_failed("ERR_SERVER_DOWN")` |
| ERROR | User sửa InputUsername hoặc InputPassword | IDLE | Ẩn LblError, enable/disable BtnLogin theo validation |
| SUCCESS | Sau tween close animation | — | queue_free, emit `panel_closed` |
| * | BtnClose pressed | — | Emit `panel_closed`, close animation → queue_free |
| * | BgDim clicked (nếu close_on_bg_click) | — | Tương tự BtnClose |

## Signals

| Signal | Emit khi | Payload |
|--------|----------|---------|
| `login_success` | Server xác nhận đăng nhập thành công | `user_id: String` |
| `login_failed` | Server từ chối hoặc timeout | `error_code: String` |
| `panel_closed` | Panel đóng (bất kể lý do) | — |
| `state_changed` | State machine chuyển sang state mới | `new_state: State` |

## Flows chính

### Flow 1 — Đăng nhập thành công
1. User mở panel → state IDLE → form hiện, focus vào InputUsername
2. User nhập username (≥3 ký tự) và password (≥6 ký tự) → BtnLogin enable
3. User nhấn BtnLogin → state LOADING → gửi `login_request` lên server
4. Server trả `login_success` → state SUCCESS → emit `login_success(user_id)`
5. Play sfx_login_success → close animation → queue_free → emit `panel_closed`

### Flow 2 — Đăng nhập thất bại
1. Tương tự Flow 1 đến bước 3
2. Server trả `login_failed` với `error_code` → state ERROR
3. LblError hiện thông báo tương ứng error_code, play sfx_login_failed
4. User sửa input → state IDLE, LblError ẩn

### Flow 3 — Đóng panel thủ công
1. User nhấn BtnClose hoặc click BgDim (nếu close_on_bg_click=true)
2. Emit `panel_closed` → close animation → queue_free

### Flow 4 — Validation inline
1. User nhập username < 3 ký tự → BtnLogin disabled, không có lỗi hiện
2. User xoá sạch password → BtnLogin disabled ngay lập tức
3. Khi input đủ hợp lệ → BtnLogin tự enable, không cần nhấn gì
