# phaser

Plugin của bên ngoài (tác giả QuangDN): bộ skill làm game Phaser 4 (setup, scene, sprite, animation, tween, vật lý Arcade /
Matter, input, camera, tilemap, particle, audio, chuyển từ v3 sang v4). Là bản rút gọn từ `game-skills-kit`
(file `_zskill_dev/game-skills-kit.zip`), chỉ giữ plugin Phaser 4.

- `plugin/` là **bản dự phòng**: bản đang cài trên máy dev (0.0.1), chép nguyên văn 25/12/2026. Không có file giấy phép.
- Nguồn: chợ `factory-game-zps-plugins`, nằm trong repo https://github.com/manhnv996/zAINeuroDash
  (thư mục `.claude/plugins/factory-game-zps-plugins`; máy dev: `D:\AI\zAINeuroDash`).

## Cài (nguồn chính)

```
claude plugin marketplace add <zAINeuroDash>/.claude/plugins/factory-game-zps-plugins
claude plugin install phaser@factory-game-zps-plugins
```

## Cập nhật bản dự phòng

Pull repo zAINeuroDash, `claude plugin marketplace update factory-game-zps-plugins`, `claude plugin update phaser@factory-game-zps-plugins`,
rồi chép lại `plugin/` từ `~/.claude/plugins/cache/factory-game-zps-plugins/phaser/<bản mới>`.

## Khi nguồn chính không còn

Thêm `{ "name": "phaser", "source": "./phaser/plugin" }` vào `plugins/.claude-plugin/marketplace.json`, cài `phaser@zdev-plugins`.
