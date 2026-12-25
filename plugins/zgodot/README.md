# zgodot (plugin)

Plugin của team GD (ZPS): bộ skill làm game Godot (design → code → art → polish → review → bug, chuyển resource từ Cocos).
Khác thư mục `../../zgodot` (bộ skill dev-godot-* tự viết cho Bida Godot).

- `plugin/` là **bản dự phòng**: bản đang cài trên máy dev (2.6.0), chép nguyên văn 25/12/2026.
- Nguồn: chợ `zps-godot-marketplace`, repo https://gitlab.zingplay.com/gd/claude-plugin.git (thư mục `plugins/zgodot`).
  Máy dev clone ở `D:\workspace\zGodotFramework\claude-plugin-zcocos`. `plugin.json` ghi giấy phép MIT.
- Có file `.mcp.json` (danh sách MCP đang rỗng) và `.lsp.json`.

## Cài (nguồn chính)

```
git clone https://gitlab.zingplay.com/gd/claude-plugin.git <thư mục>
claude plugin marketplace add <thư mục>
claude plugin install zgodot@zps-godot-marketplace
```

Có quyền đọc gitlab thì thêm thẳng URL: `claude plugin marketplace add https://gitlab.zingplay.com/gd/claude-plugin.git`.

## Cập nhật bản dự phòng

Pull repo nguồn, `claude plugin marketplace update zps-godot-marketplace`, `claude plugin update zgodot@zps-godot-marketplace`,
rồi chép lại `plugin/` từ `~/.claude/plugins/cache/zps-godot-marketplace/zgodot/<bản mới>`.

## Khi nguồn chính không còn

Thêm `{ "name": "zgodot", "source": "./zgodot/plugin" }` vào `plugins/.claude-plugin/marketplace.json`, cài `zgodot@zdev-plugins`.

`claude plugin validate` báo lỗi frontmatter YAML ở vài file lệnh trong `commands/`, cả ở bản gốc; plugin vẫn cài được.
