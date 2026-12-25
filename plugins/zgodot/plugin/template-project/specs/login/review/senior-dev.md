# Senior Dev Review — login

## Overall: PASS

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Correctness | XX/40 | State machine đúng spec, signals emit đúng lúc, timeout hoạt động |
| Code quality | XX/30 | Type hints đầy đủ, tách UI/logic/validator, không hardcode |
| Test coverage | XX/20 | S-01..S-22 + validator tests đều pass |
| Protocol mapping | XX/10 | login_success/login_failed handler đúng, login_cancel gửi khi close lúc LOADING |

## Critical issues

- Kiểm tra: sau khi gửi `login_request`, password phải được xoá khỏi biến local ngay lập tức — không để tồn tại trong bất kỳ node nào
- Kiểm tra: timeout Timer phải được dừng (stop) khi nhận được `login_success` hoặc `login_failed` để tránh emit lỗi sau khi close

## Warnings

- `_on_input_text_changed` gọi validate mỗi ký tự — cân nhắc debounce nếu validator phức tạp hơn về sau
- Đảm bảo BgDim có `mouse_filter = MOUSE_FILTER_STOP` để không click xuyên qua khi `close_on_bg_click = false`

## Suggestions

- Có thể dùng `Dictionary` với `error_code` key để map thông báo lỗi thay vì `match` statement — dễ localise
- `LoginValidator` nên có `get_username_error(username: String) -> String` để UI hiện inline error cụ thể hơn

## Questions senior dev sẽ hỏi

- Có plan để thêm "Quên mật khẩu" link sau này không? Nên để placeholder vị trí trong Body ngay bây giờ
- Token sau khi nhận từ server được lưu ở đâu? LoginPanel chỉ emit signal — parent scene phải xử lý — cần document rõ
