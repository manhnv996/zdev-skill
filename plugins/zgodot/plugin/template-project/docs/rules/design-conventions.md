# Design Conventions

Quy tắc design cho project. Agent `zgodot:design` đọc file này trước khi bắt đầu.

## Node naming
- Scene root: PascalCase theo tên tính năng (VD: `ShopPanel`, `InventoryUI`)
- Container nodes: suffix rõ ràng (`HBoxContainer`, `VBoxContainer`, `MarginContainer`)
- Interactive nodes: prefix theo loại (`btn_`, `input_`, `slider_`)
- Label nodes: prefix `lbl_`

## Scene structure
- Mỗi tính năng = 1 scene riêng trong `client/modules/{feature}/`
- Showcase scene tách biệt khỏi scene game thật
- Không nest scene quá 5 cấp

## Signal conventions
- Tên signal: snake_case, động từ quá khứ (VD: `item_selected`, `panel_closed`)
- Không emit signal từ _ready, dùng call_deferred nếu cần

## Required states — bắt buộc cho mọi feature có data

Mọi UI hiển thị data từ server phải define đủ 4 states:

| State | Hiển thị |
|-------|---------|
| **Loading** | Spinner hoặc skeleton — button disabled |
| **Empty** | Icon + message, không để blank |
| **Error** | Error label + retry action nếu có |
| **Populated** | Content chính |

Thiếu bất kỳ state nào → design review FAIL.

## Touch targets (mobile)

- Minimum tap target: 44×44 dp
- Khoảng cách giữa 2 button liền kề: ≥ 8dp
- Không đặt button sát cạnh màn hình (safe area)

## Safe area

- Tránh đặt UI quan trọng trong 20px viền màn hình
- Trên iOS/Android: tính đến notch và home indicator

## Accessibility

- Contrast ratio text/background ≥ 4.5:1 (WCAG AA)
- Không dùng màu duy nhất để phân biệt trạng thái — kết hợp với icon hoặc label

## Ghi chú thêm
<!-- Bổ sung quy tắc riêng của project tại đây -->
