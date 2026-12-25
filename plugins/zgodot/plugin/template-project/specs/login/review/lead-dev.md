# Lead Dev Review — login

## Overall: PASS

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Architecture alignment | XX/35 | LoginPanel self-contained, không phụ thuộc module khác — đúng thiết kế |
| Maintainability | XX/30 | Tách login.gd / login_ui.gd / login_validator.gd rõ ràng |
| Scalability concerns | XX/20 | Dễ thêm 2FA, OAuth sau này mà không phá vỡ interface |
| Risk assessment | XX/15 | Password handling cần kiểm tra kỹ — xem critical issues |

## Senior Dev Review — Validation

- Senior findings confirmed: [password clear after send, timeout timer stop]
- Senior findings disputed: []
- Senior findings missed: [token storage phải document rõ ở handoff — parent scene responsibility]

## Issues fixed in this review

- (pending implementation)

## Issues escalated to zgodot:bugs

- (không có ở giai đoạn spec)

## Issues pending user decision

- **Token storage**: LoginPanel chỉ emit `login_success(user_id)` — không emit token. Nếu parent scene cần token để gọi API sau, cần thêm `login_success(user_id: String, token: String)` → hỏi user: emit cả token trong signal hay chỉ user_id?
- **2FA placeholder**: có để chỗ cho step 2FA không, hay feature riêng sau?

## Tech debt created

- LoginValidator hiện chỉ check length — về sau cần check ký tự đặc biệt, whitespace — priority: low

## Must fix before show to user

- Đảm bảo password bị xoá khỏi `InputPassword` node ngay sau khi submit (dùng `input_password.clear()` hoặc `input_password.text = ""`)

## Final summary for user

LoginPanel được thiết kế self-contained và sạch — tách biệt tốt giữa logic, UI, và validation. Điểm cần lưu ý: cần làm rõ token có được emit trong signal không, và đảm bảo password clear đúng chỗ trước khi merge.
