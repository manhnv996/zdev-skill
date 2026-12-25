# zcocos (plugin)

Plugin của team GD (ZPS): quy trình chuyển game Cocos2d-x sang Godot (GDD → design → code → art → effect).
Khác thư mục `../../zcocos` (bộ skill dev-* tự viết cho Bida Cocos).

- `plugin/` là **bản dự phòng**: bản đang cài trên máy dev (0.4.3), chép nguyên văn 25/12/2026. Kèm `game-client.zip` 15,5 MB
  (game mẫu của plugin).
- Nguồn: chợ `zps-godot-marketplace`, repo https://gitlab.zingplay.com/gd/claude-plugin.git (thư mục `plugins/zcocos`).
  Máy dev clone ở `D:\workspace\zGodotFramework\claude-plugin-zcocos`. `plugin.json` ghi giấy phép MIT.

## Cài (nguồn chính)

```
git clone https://gitlab.zingplay.com/gd/claude-plugin.git <thư mục>
claude plugin marketplace add <thư mục>
claude plugin install zcocos@zps-godot-marketplace
```

Có quyền đọc gitlab thì thêm thẳng URL được: `claude plugin marketplace add https://gitlab.zingplay.com/gd/claude-plugin.git`.
Trong phiên Claude Code dùng `/plugin marketplace add …` và `/plugin install zcocos@zps-godot-marketplace`.

## Cập nhật bản dự phòng

Pull repo nguồn, `claude plugin marketplace update zps-godot-marketplace`, `claude plugin update zcocos@zps-godot-marketplace`,
rồi chép lại `plugin/` từ `~/.claude/plugins/cache/zps-godot-marketplace/zcocos/<bản mới>`.

## Khi nguồn chính không còn

Thêm `{ "name": "zcocos", "source": "./zcocos/plugin" }` vào `plugins/.claude-plugin/marketplace.json`, cài `zcocos@zdev-plugins`.

`claude plugin validate` báo lỗi frontmatter YAML ở vài file lệnh trong `commands/`, cả ở bản gốc; plugin vẫn cài được.
