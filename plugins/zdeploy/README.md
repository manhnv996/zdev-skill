# zdeploy

Plugin tự viết: deploy app lên nền tảng Dokploy của ZPS ZingPlay (nhận dạng stack, sinh Dockerfile, đăng nhập, deploy, xem log).

- `plugin/` là bản gốc: chép 25/12/2026 từ bản claude.ai đồng bộ về máy. Trên claude.ai: mục "My Uploads", tải lên 16/10/2026, bản 0001.
- Script `auth` / `deploy` có bản PowerShell (`.ps1`) và bash (`.sh`). `auth` mở trình duyệt tới portal, nhận token một lần qua
  `localhost` rồi ghi thông tin đăng nhập vào `%USERPROFILE%\.config\zdeploy-easy.env` trên máy; plugin không chứa token nào.

## Cài lại

Máy đăng nhập cùng tài khoản Claude: claude.ai tự đồng bộ plugin trong "My Uploads", không cần làm gì.

Máy khác hoặc thành viên khác (`<repo>` = thư mục clone repo zdev-skill):

```
claude plugin marketplace add <repo>/plugins
claude plugin install zdeploy@zdev-plugins
```

Trong phiên Claude Code: `/plugin marketplace add <repo>/plugins`, `/plugin install zdeploy@zdev-plugins`. Mở phiên mới để nạp.

## Sửa plugin

Sửa trong `plugin/`, tải lại lên "My Uploads" trên claude.ai. Máy cài từ repo: pull repo,
`claude plugin marketplace update zdev-plugins`, `claude plugin update zdeploy@zdev-plugins`.
