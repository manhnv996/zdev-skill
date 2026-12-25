# query-bida-data

Plugin tự viết: hỏi số liệu game Bida (DAU, doanh thu, ARPU / ARPPU, retention, hành vi người chơi, nạp, kinh tế vàng / ruby…)
qua MCP server `bida_metric` (24 công cụ).

- `plugin/` là bản gốc: chép 25/12/2026 từ bản claude.ai đồng bộ về máy. Trên claude.ai: mục "My Uploads", cập nhật 16/11/2026, bản 0002.
- **Cần MCP `bida_metric`.** Plugin chỉ chứa skill hướng dẫn, không chứa cấu hình MCP. Máy dev này (25/12) không có cấu hình
  `bida_metric` trong `~/.claude.json`: kiểm lại nơi đã cài MCP này (máy khác, hoặc connector trên claude.ai) và ghi cách cài vào đây.

## Cài lại

Máy đăng nhập cùng tài khoản Claude: claude.ai tự đồng bộ plugin trong "My Uploads", không cần làm gì.

Máy khác hoặc thành viên khác (`<repo>` = thư mục clone repo zdev-skill):

```
claude plugin marketplace add <repo>/plugins
claude plugin install query-bida-data@zdev-plugins
```

Trong phiên Claude Code: `/plugin marketplace add <repo>/plugins`, `/plugin install query-bida-data@zdev-plugins`. Mở phiên mới để nạp.

## Sửa plugin

Sửa trong `plugin/`, tải lại lên "My Uploads" trên claude.ai. Máy cài từ repo: pull repo,
`claude plugin marketplace update zdev-plugins`, `claude plugin update query-bida-data@zdev-plugins`.
