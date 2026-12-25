---
name: cocos-bind-nodes
description: "Utility: Convert @export var thành @onready var với $NodePath trong .gd file dựa trên node names từ .tscn tương ứng. Dùng sau khi port file Cocos→Godot để bind scene nodes tự động."
user-invocable: false

---

# cocos-bind-nodes — Auto-bind @export var → @onready var

Sau khi port file Cocos→Godot, các `@export var` cần được bind với node thật trong `.tscn`.
Skill này parse `.tscn` → extract node names → convert `@export var` → `@onready var $NodePath`.

## Khi nào trigger

User nói:
- `/cocos-bind-nodes`
- "bind nodes cho file X"
- "bind scene nodes"
- "convert @export sang @onready"
- "map nodes từ tscn vào gd"

## Khi được invoke

1. Hỏi user: **1 file** hay **batch tất cả**?
2. Nếu 1 file → hỏi path `.gd` (`.tscn` tự tìm từ `mapping.json`)
3. Nếu batch → chạy ngay với `mapping.json`
4. Luôn **dry-run trước**, show output, hỏi xác nhận rồi mới apply thật

## Usage

```bash
# Dry-run 1 file
python3 .claude/skills/cocos-bind-nodes/bind_nodes.py \
    --gd client/src/modules/table/graphics/guis/gui_end_game.gd \
    --tscn client/assets/ui/table/node_table_end_game.tscn \
    --dry-run

# Apply 1 file
python3 .claude/skills/cocos-bind-nodes/bind_nodes.py \
    --gd client/src/modules/table/graphics/guis/gui_end_game.gd \
    --tscn client/assets/ui/table/node_table_end_game.tscn

# Dry-run batch tất cả 34 file
python3 .claude/skills/cocos-bind-nodes/bind_nodes.py \
    --batch .claude/skills/cocos-bind-nodes/mapping.json \
    --dry-run

# Apply batch tất cả 34 file
python3 .claude/skills/cocos-bind-nodes/bind_nodes.py \
    --batch .claude/skills/cocos-bind-nodes/mapping.json
```

## Output

Script sửa trực tiếp file `.gd`:
- `@export var img_bg: TextureRect` → `@onready var img_bg: TextureRect = $img_bg`
- `@export var node_elo: Control` → `@onready var node_elo: Control = $node_elo`
- Node không tìm thấy trong `.tscn` → giữ `@export var` + thêm comment `# WARN: node not found in tscn`

## Mapping file (batch mode)

File `mapping.json` chứa danh sách cặp `.gd` ↔ `.tscn`. Xem `mapping.json` trong thư mục này.

## NodePath rules

- Node là **direct child** của root: `$node_name`
- Node là **nested child**: `$parent/child` (script tự tính từ path trong `.tscn`)
- Root node của `.tscn` không được dùng làm path

## Validate Checklist

- [ ] Chạy script, không có error
- [ ] Mở `.gd` trong editor — không còn `@export var` nào (trừ những cái có WARN)
- [ ] Chạy scene trong Godot — không có null reference error
- [ ] Những node có WARN → kiểm tra tay xem `.tscn` thiếu node hay tên sai
