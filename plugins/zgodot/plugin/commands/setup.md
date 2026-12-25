# /zgodot:setup

Kích hoạt skill `zgodot-setup` để phỏng vấn project, setup hoặc update rules/rubrics/architecture.

## Cách dùng

```
/zgodot:setup
```

Chạy **lần đầu** để khởi tạo toàn bộ `docs/rules/`, `docs/rubrics/`, `docs/designs/architecture.md`.  
Chạy **lại bất cứ lúc nào** để update convention khi project thay đổi (đổi naming, thêm networking, v.v.).

## Hành động

Đọc skill tại `{plugin_dir}/skills/zgodot-setup/SKILL.md` và thực hiện đúng quy trình được mô tả:

1. Đọc codebase (`project.godot`, `.gd` files, `.tscn`, `docs/` hiện tại) để suy ra conventions đang dùng
2. Đề xuất rules/rubrics/architecture dựa trên những gì đọc được
3. Chỉ hỏi user những gì không thể suy ra từ code (platform target, pass threshold, v.v.)
4. Ghi hoặc update `docs/rules/` — không ghi đè section "Ghi chú thêm"
5. Ghi hoặc update `docs/designs/architecture.md` với architectural decisions thực tế
6. Copy template files còn thiếu (không ghi đè file đã có)

Sau khi setup xong, project sẵn sàng để dùng các commands:
- `/zgodot-design {feature}` — bắt đầu design phase
- `/zgodot-code {feature}` — implement tính năng
- `/zgodot-art {feature}` — ghép art
- `/zgodot-polish {feature}` — hoàn thiện polish
- `/zgodot-review {feature}` — review trước khi ship
- `/zgodot-bugs {feature} {mô tả}` — fix bug
