# godot-sim

Plugin tự viết: chạy và điều khiển cửa sổ game Godot 4. Chụp ảnh đúng từng điểm ảnh, tap / kéo (báo Control nào nhận và nút
có bấm được không), gõ chữ vào LineEdit, chạy GDScript trong game để mở thẳng scene, xem cây scene và log, không chiếm chuột
hay focus của người dùng.

- `plugin/` là bản gốc: chép 25/12/2026 từ bản claude.ai đồng bộ về máy. Trên claude.ai: mục "My Uploads", tải lên 27/10/2026, bản 0001.
- Cần: Python 3, Godot 4 (editor / bản chạy có thể gọi từ dòng lệnh).
- Dùng cho các skill Godot trong `zgodot` khi cần xem game đang chạy.

## Cài lại

Máy đăng nhập cùng tài khoản Claude: claude.ai tự đồng bộ plugin trong "My Uploads", không cần làm gì.

Máy khác hoặc thành viên khác (`<repo>` = thư mục clone repo zdev-skill):

```
claude plugin marketplace add <repo>/plugins
claude plugin install godot-sim@zdev-plugins
```

Trong phiên Claude Code: `/plugin marketplace add <repo>/plugins`, `/plugin install godot-sim@zdev-plugins`. Mở phiên mới để nạp.

Cả tổ chức: đưa plugin lên thư viện tổ chức trên claude.ai, thành viên cài từ thư viện.

## Sửa plugin

Sửa trong `plugin/`, tải lại lên "My Uploads" trên claude.ai. Máy cài từ repo: pull repo,
`claude plugin marketplace update zdev-plugins`, `claude plugin update godot-sim@zdev-plugins`.
