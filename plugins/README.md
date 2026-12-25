# plugins

Plugin và MCP đang dùng trên máy dev (25/12/2026). Mỗi thư mục có `README.md` (cách cài lại) và `plugin/` (bản chép nguyên văn).
Cài cả bộ lên máy mới: `../SETUP.md`. Token: `../secrets/README.md`.

| Thư mục | Loại | Bản | `plugin/` là | Nguồn chính |
|---|---|---|---|---|
| `cocos-sim` | tự viết | 0001 | bản gốc | claude.ai "My Uploads" |
| `godot-sim` | tự viết | 0001 | bản gốc | claude.ai "My Uploads" |
| `query-bida-data` | tự viết | 0002 | bản gốc | claude.ai "My Uploads" (cần MCP `bida_metric`) |
| `zdeploy` | tự viết | 0001 | bản gốc | claude.ai "My Uploads" |
| `superpowers` | bên ngoài | 5.1.0 | bản dự phòng | chợ `claude-plugins-official` (github obra/superpowers) |
| `zcocos` | bên ngoài (team GD) | 0.4.3 | bản dự phòng | chợ `zps-godot-marketplace` (gitlab gd/claude-plugin) |
| `zgodot` | bên ngoài (team GD) | 2.6.0 | bản dự phòng | chợ `zps-godot-marketplace` (gitlab gd/claude-plugin) |
| `phaser` | bên ngoài (QuangDN) | 0.0.1 | bản dự phòng | chợ `factory-game-zps-plugins` (repo zAINeuroDash) |
| `ztask-mcp` | MCP | — | không chép (có token cá nhân) | `https://ztask.zingplay.com/ztask-mcp.py` |

## Chợ plugin của repo này

`.claude-plugin/marketplace.json` (tên `zdev-plugins`) liệt kê 4 plugin tự viết. Cài từ repo (`<repo>` = thư mục clone zdev-skill):

```
claude plugin marketplace add <repo>/plugins
claude plugin install cocos-sim@zdev-plugins
```

Plugin bên ngoài cài từ nguồn chính của nó (xem README từng thư mục); bản dự phòng chỉ dùng khi nguồn đó không còn
(thêm một mục vào `marketplace.json` trỏ tới `./<tên>/plugin`). Kiểm file: `claude plugin validate <repo>/plugins`.

## Không chép vào đây

- `bida2d-godot-skill-client`: plugin đóng gói bộ skill Godot, bản gốc nằm trong repo client Godot
  (`client_godot/plugins/bida2d-godot-skill-client`); skill của nó chính là `../zgodot`.
- Skill của Anthropic trong `~/.claude/skills/synced/` (docx, pdf, xlsx…): claude.ai tự đồng bộ theo tài khoản.
