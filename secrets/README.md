# secrets

Token / thông tin đăng nhập **của riêng máy này**. Mọi file ở đây bị `.gitignore` chặn, chỉ `README.md` và `*.example`
được commit. Script cài đọc file ở đây; không có thì agent mới hỏi user (theo `SETUP.md` mục 5).

| File | Dùng cho | Lấy ở đâu | Bắt buộc |
|---|---|---|---|
| `ztask.env` (`ZTASK_PAT=`) | MCP ztask → skill `dev-qc-bug` / `dev-godot-qc-bug` | https://ztask.zingplay.com/account/tokens | Khi cần xử lý bug QC trên ZTask |

Cách điền: chép `ztask.env.example` thành `ztask.env`, dán token sau `ZTASK_PAT=`, lưu. Rồi chạy `scripts\setup-ztask.ps1`.

## Quy tắc

- **Mỗi người dùng token của chính mình.** Token ZTask mang quyền và danh tính người tạo: comment, đổi người nhận sẽ hiện
  dưới tên người đó. Không chia sẻ token qua repo, kể cả repo private (lịch sử git giữ token mãi, ai có quyền repo đều đọc được).
- Agent đọc file qua script; không `cat` / in token, không đưa token vào lệnh gõ trong chat, không chép token sang file khác.
- Token lộ thì thu hồi trên trang Tokens của ZTask và tạo token mới.

## Đăng nhập không cần file ở đây

Các dịch vụ này đăng nhập qua trình duyệt (user bấm xác nhận 1 lần), thông tin đăng nhập lưu ở thư mục user của máy:

| Dịch vụ | Lệnh | Lưu ở |
|---|---|---|
| zps-ai (skill `zps-ai`, `zasset-3d-*`) | `zps-ai login` (bấm Approve) | do CLI `zps-ai` quản lý |
| zdeploy (plugin `zdeploy`) | lần deploy đầu, skill tự chạy `auth` / `zdeploy login` | `%USERPROFILE%\.config\zdeploy-easy.env` |
| gitlab.zingplay.com, GitHub | git tự hỏi khi clone / pull | Git Credential Manager |
| Claude Code | `claude` (đăng nhập tài khoản) | do Claude Code quản lý |
