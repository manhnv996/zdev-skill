# cocos-sim

Plugin tự viết: chạy và điều khiển game cocos2d-x JS trong simulator Windows (`simulator/win32/GameClientJS.exe`).
Chụp ảnh đúng từng điểm ảnh, tap / kéo, gõ chữ vào ô nhập, chạy JS trong game để mở thẳng màn / GUI, xem cây scene và log,
không chiếm chuột hay focus của người dùng.

- `plugin/` là bản gốc: chép 25/12/2026 từ bản claude.ai đồng bộ về máy. Trên claude.ai: mục "My Uploads", tải lên 27/10/2026, bản 0001.
- Cần: Windows, Python 3 (chỉ thư viện chuẩn, gọi `py -3`), game có simulator win32.
- Dùng bởi: `zcocos/dev-mock` (chụp ảnh / quay GIF mock) và `zcocos/dev-ui-layout` (chụp so mockup).

## Cài lại

Máy đăng nhập cùng tài khoản Claude: claude.ai tự đồng bộ plugin trong "My Uploads" về `~/.claude/plugins/synced/...`,
không cần làm gì.

Máy khác hoặc thành viên khác, cài từ repo này (`<repo>` = thư mục clone repo zdev-skill):

```
claude plugin marketplace add <repo>/plugins
claude plugin install cocos-sim@zdev-plugins
```

Trong phiên Claude Code thì dùng `/plugin marketplace add <repo>/plugins` và `/plugin install cocos-sim@zdev-plugins`.
Mở phiên mới để nạp plugin.

Cả tổ chức: đưa plugin lên thư viện tổ chức trên claude.ai (admin có thể phải duyệt), thành viên cài từ thư viện.

## Sửa plugin

Sửa trong `plugin/`, rồi tải lại lên "My Uploads" trên claude.ai (máy của mình nhận bản mới qua đồng bộ).
Máy cài từ repo: pull repo, chạy `claude plugin marketplace update zdev-plugins` và `claude plugin update cocos-sim@zdev-plugins`.
