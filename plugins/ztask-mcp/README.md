# ztask-mcp

MCP server của ZTask (ztask.zingplay.com): đọc / sửa issue, comment, chuyển trạng thái, sprint, wiki. Skill
`zcocos/dev-qc-bug` và `zgodot/dev-godot-qc-bug` dùng MCP này để xử lý bug QC.

Không có bản chép: server chạy thẳng từ `https://ztask.zingplay.com/ztask-mcp.py` (phía ZTask giữ bản mới nhất), và
cấu hình trên máy chứa **token cá nhân** `ZTASK_PAT`, không đưa vào repo.

## Cài

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File <repo>\scripts\setup-ztask.ps1 [-Codex]
```

Script `scripts/setup-ztask.ps1`:

- Lấy token theo thứ tự: biến môi trường `ZTASK_PAT` → `<repo>\secrets\ztask.env` (dòng `ZTASK_PAT=<token>`, file bị
  gitignore, mẫu `secrets/ztask.env.example`) → mục ztask đã có trên máy → `-Prompt` (ô nhập ẩn, chỉ khi user tự chạy).
- Tự tìm `uv` (Windows thường không có trong PATH), thiếu thì cài `py -3 -m pip install --user uv`.
- `claude mcp add ztask --scope user ...` rồi kiểm `claude mcp get ztask` ra `Connected`. Token sai / thiếu VPN thì báo
  lỗi (exit 6) và tự gỡ mục vừa thêm. Không in token ra màn hình.
- `-Codex`: ghi thêm `[mcp_servers.ztask]` vào `~/.codex/config.toml` (sao lưu file cũ `.bak-setup-ztask`).
- `-Check`: chỉ kiểm trạng thái. Đã cài và Connected thì không làm gì.

Token tạo tại https://ztask.zingplay.com/account/tokens. Mỗi người một token (comment / đổi người nhận hiện dưới tên chủ token).
Các bước cài đầy đủ cho máy mới, và cách hỏi user khi thiếu token: `SETUP.md` mục 5–6.

## Cài tay (không dùng script)

```
claude mcp add ztask --scope user --env ZTASK_PAT=<token> -- <đường dẫn đầy đủ tới uv.exe> run https://ztask.zingplay.com/ztask-mcp.py
```

Codex: `[mcp_servers.ztask]` gồm `command` (đường dẫn uv), `args = ["run", "https://ztask.zingplay.com/ztask-mcp.py"]`,
và `[mcp_servers.ztask.env]` có `ZTASK_PAT`. Mở phiên mới để nạp MCP.
