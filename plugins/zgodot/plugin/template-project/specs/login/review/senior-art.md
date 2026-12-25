# Senior Art Review — login

## Overall: PASS

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Visual fidelity | XX/30 | Layout khớp nodes.md, theme fantasy RPG dark nhất quán |
| Asset completeness | XX/25 | Đủ 4 states BtnLogin, 3 states BtnClose, spinner, panel body |
| Polish feel | XX/25 | Open/close animation smooth, error shake rõ, button feedback OK |
| Performance & reuse | XX/20 | Textures preloaded, NinePatchRect đúng |

## Critical issues

- Kiểm tra `panel_login_body.png` patch margins đúng số — NinePatchRect bị stretch sai nếu margins sai
- Spinner phải loop seamlessly — kiểm tra frame cuối khớp frame đầu

## Warnings

- `LblError` cần `custom_minimum_size.x` đủ rộng — text dài như "Tên đăng nhập hoặc mật khẩu không đúng" dễ bị wrap xấu
- BgDim alpha 0.6 có thể quá tối trên một số map — cân nhắc để export var `dim_alpha: float = 0.6`

## Suggestions

- Thêm subtle glow effect cho InputUsername/InputPassword khi focus — hợp với theme fantasy
- Success flash có thể dùng particles nhẹ thay vì chỉ color tint — tuỳ timeline art

## Questions senior art sẽ hỏi

- Font cho LblTitle đã match với global theme hay đang dùng default font?
- `icon_username.png` và `icon_password.png` có bắt buộc không hay optional cho v1?
