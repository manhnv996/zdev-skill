# SETUP — cài bộ skill / plugin / MCP lên một máy mới

Viết cho agent (Claude Code, Codex) làm theo từ đầu đến cuối. User chỉ cần prompt, ví dụ:
"Làm theo SETUP.md trong repo zdev-skill để cài cho máy này".

`<repo>` = thư mục clone repo này. `<ws>` = thư mục workspace, mặc định `D:\workspace\BidaMobile`.
Lệnh viết cho Windows PowerShell; cùng tên lệnh dùng được trong bash.

## 0. Quy tắc

- Mỗi bước: chạy lệnh kiểm trước; đã đạt thì bỏ qua. Chạy lại cả file nhiều lần vẫn an toàn.
- Token chỉ đọc từ `<repo>\secrets\` qua script cài (`secrets/README.md`). Không in token, không gõ token vào lệnh trong chat,
  không commit, không bảo user dán token vào chat. Thiếu thì gom vào **một lần hỏi** ở mục 6.
- Mỗi người dùng token / tài khoản của chính mình; không lấy token của người khác.
- Không tự chép đè vào repo dự án (Client, client_godot): skill tự viết nằm sẵn trong git của chúng.
- Đầu phiên hỏi user **một lần** (gộp một câu, có mặc định):
  1. Cài phần nào: Cocos (Bida Client), Godot (client_godot), skill global, plugin, MCP ztask. Mặc định: tất cả.
  2. `<ws>` có phải `D:\workspace\BidaMobile` không.

## 1. Kiểm điều kiện

| Cần | Lệnh kiểm | Thiếu thì |
|---|---|---|
| git | `git --version` | Báo user cài Git for Windows |
| Claude Code CLI có lệnh plugin | `claude --version`, `claude plugin marketplace --help` | Báo user cài / cập nhật Claude Code |
| Node + npm | `node -v`, `npm -v` | Báo user cài Node LTS (cần cho `zps-godot`, script của `dev-ui-layout`) |
| Python 3 | `py -3 --version` | Báo user cài Python 3 (có `py` launcher) |
| Pillow | `py -3 -c "import PIL"` | `py -3 -m pip install --user pillow` |
| uv | — | `scripts\setup-ztask.ps1` tự cài |
| Mạng nội bộ | `Test-NetConnection gitlab.zingplay.com -Port 443` (`TcpTestSucceeded : True`) | Cần VPN: đưa vào mục 6. Đừng thử bằng `git ls-remote`: chưa đăng nhập thì Git Credential Manager mở cửa sổ và lệnh treo |

Thiếu công cụ mà agent không tự cài được thì ghi lại, làm tiếp các phần không phụ thuộc, báo ở mục 7.

## 2. Repo

| Repo | Thư mục | Lấy |
|---|---|---|
| Client Cocos | `<ws>\Client` | `git clone https://gitlab.zingplay.com/bida2d/client.git` — dùng nhánh build mới nhất (nhánh 188 trở đi có bộ skill `dev-*` mới nhất; `master` cũ hơn) |
| Client Godot | `<ws>\client_godot` | `git clone https://gitlab.zingplay.com/bida2d/godot.git client_godot` |
| Server | `<ws>\Server` | `git clone https://gitlab.zingplay.com/bida2d/server_dev.git Server` (skill `dev-config` đọc config server ở đây) |
| ui_studio | `<ws>\ui_studio` | `git clone https://gitlab.zingplay.com/bida2d/ui_studio.git` (project Cocos Studio, skill `dev-ui-layout`) |
| language_tool | `<ws>\language_tool` | `git clone https://gitlab.zingplay.com/bida2d/language_tool.git` (Excel ngôn ngữ, skill `dev-languagetool`) |

Repo đã có thì không clone lại; không tự pull / đổi nhánh khi repo có thay đổi chưa commit (báo user).

## 3. Skill

| Phần | Làm gì | Kiểm |
|---|---|---|
| `zcocos/` (dev-* Cocos) | Không chép: đã nằm trong git của `<ws>\Client\.claude\skills` | 10 thư mục `dev-*` có trong `<ws>\Client\.claude\skills` |
| `zcocos-share/` | Chép từng thư mục skill vào `<ws>\Client\.claude\skills\` và `<ws>\Client\.agents\skills\` (cả hai bị gitignore trong Client). Trùng tên mà khác nội dung thì hỏi user | 43 thư mục có mặt |
| `zgodot/` (dev-godot-*) | Không chép: đã nằm trong git của `<ws>\client_godot\.claude\skills`. `dev-godot-ui-spec` chỉ dành cho STM-Godot | 13 thư mục có trong `<ws>\client_godot\.claude\skills` |
| `zglobal-share/zps-ai`, `zasset-3d-model`, `zasset-3d-from-outlines` | Chép vào `%USERPROFILE%\.claude\skills\` (Codex: `%USERPROFILE%\.agents\skills\`) | Thư mục có mặt |
| CLI `zps-ai` | `zps-ai doctor --json`; chưa có thì `irm https://zps-ai-console.zingplay.com/cli/install.ps1 \| iex` (lệnh cài chính thức của portal ZPS), mở terminal mới | `zps-ai doctor --json` chạy được; chưa đăng nhập → mục 6 |
| `zps-godot`, `zps-godot-build` | Không chép tay: `npx -y --@zp:registry=https://npm.zingplay.dev/ @zp/zps-godot@latest setup` (cài CLI + skill) | `zps-godot --version` |

Không chép `~/.claude/skills/synced` (skill của Anthropic, claude.ai tự đồng bộ theo tài khoản).

## 4. Plugin

Chi tiết từng plugin: `plugins/<tên>/README.md`.

```powershell
# plugin tự viết (chợ của repo này)
claude plugin marketplace add <repo>\plugins
claude plugin install cocos-sim@zdev-plugins
claude plugin install godot-sim@zdev-plugins
claude plugin install query-bida-data@zdev-plugins
claude plugin install zdeploy@zdev-plugins

# superpowers (chợ chính thức)
claude plugin install superpowers@claude-plugins-official

# zcocos, zgodot của team GD (cần quyền gitlab)
git clone https://gitlab.zingplay.com/gd/claude-plugin.git D:\workspace\zGodotFramework\claude-plugin-zcocos
claude plugin marketplace add D:\workspace\zGodotFramework\claude-plugin-zcocos
claude plugin install zcocos@zps-godot-marketplace
claude plugin install zgodot@zps-godot-marketplace
```

- Plugin đã có trong `claude plugin list` thì bỏ qua. Lệnh báo marketplace đã tồn tại thì dùng tiếp, không xoá.
- Máy đăng nhập cùng tài khoản với máy dev: 4 plugin tự viết có thể đã được claude.ai đồng bộ sẵn (mục "My Uploads");
  `claude plugin list` có rồi thì không cài thêm bản từ repo (tránh hai bản cùng tên).
- `phaser` (tùy chọn, chỉ cho game Phaser): cần repo zAINeuroDash, xem `plugins/phaser/README.md`.
- `query-bida-data` cần MCP `bida_metric`, chưa có hướng dẫn cài: báo user ở mục 7.
- Cài xong plugin: mở phiên mới để nạp.

## 5. MCP ztask

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File <repo>\scripts\setup-ztask.ps1          # Claude Code
powershell -NoProfile -ExecutionPolicy Bypass -File <repo>\scripts\setup-ztask.ps1 -Codex   # thêm cấu hình Codex
```

Script lấy token theo thứ tự: biến môi trường `ZTASK_PAT` → `<repo>\secrets\ztask.env` → mục ztask đã có trên máy.
Không in token. Kết quả theo exit code:

| Exit | Nghĩa | Agent làm |
|---|---|---|
| 0 | Đã cài, Connected (hoặc đã có sẵn) | Xong |
| 2 | Không tìm thấy token | Tạo `<repo>\secrets\ztask.env` từ `ztask.env.example` (chưa có thì chép), đưa vào câu hỏi mục 6, chờ user báo xong rồi chạy lại |
| 3 | Không có / không cài được `uv` | Kiểm Python (mục 1), báo user |
| 4 | Không có `claude` | Mục 1 |
| 5 | `claude mcp add` lỗi | Báo user dòng lỗi (script đã che token) |
| 6 | Cài xong nhưng không Connected (token sai, thiếu VPN). Script đã tự gỡ mục vừa thêm | Đưa vào mục 6: kiểm token / VPN, rồi chạy lại |
| 7 | (chỉ với `-Check`) chưa cài | Chạy script không kèm `-Check` |
| 8 | Token có ký tự lạ (dấu cách, nháy) | Nhờ user sửa file `secrets\ztask.env` |

Kiểm lại bất kỳ lúc nào: `setup-ztask.ps1 -Check` (0 = Connected).

## 6. Hỏi user một lần

Gom mọi thứ còn thiếu từ mục 1–5 vào **một tin nhắn**, chỉ những mục đang thiếu, ví dụ:

> Để cài nốt, cần bạn làm giúp (xong thì báo "xong"):
> 1. ZTask: tạo token tại https://ztask.zingplay.com/account/tokens, mở file `<repo>\secrets\ztask.env`, dán token sau
>    `ZTASK_PAT=`, lưu. (Không dán token vào chat.) Hoặc tự chạy trong cửa sổ PowerShell của bạn:
>    `powershell -ExecutionPolicy Bypass -File <repo>\scripts\setup-ztask.ps1 -Prompt -Save`
> 2. zps-ai: chạy `zps-ai login`, bấm Approve trên trình duyệt.
> 3. Gitlab / VPN: bật VPN, đăng nhập khi git hỏi.

User báo xong thì chạy lại đúng các bước đang dở. User vẫn dán token vào chat thì ghi token vào `secrets\ztask.env`
(không in lại), chạy script, và nhắc user nên tạo token mới vì token đã nằm trong lịch sử phiên.

`zdeploy` không cần ở đây: lần deploy đầu skill tự mở trình duyệt đăng nhập.

## 7. Xác nhận và báo cáo

```powershell
claude plugin list
powershell -NoProfile -ExecutionPolicy Bypass -File <repo>\scripts\setup-ztask.ps1 -Check
zps-ai doctor --json
zps-godot --version
```

Báo cáo user một bảng: phần, trạng thái (xong / bỏ qua vì đã có / còn thiếu), việc user còn phải làm. Không in token.
Cuối cùng nhắc mở phiên Claude Code mới để nạp plugin và MCP.
