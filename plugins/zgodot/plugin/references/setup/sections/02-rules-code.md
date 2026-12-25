# Section 02 — Code Conventions

## Detect hints

```
Glob client/**/*.gd → đọc 5–10 files, quan sát:
  - func/var/const naming: snake_case, camelCase, hay mixed?
  - type hints: có -> Type không? bao nhiêu % có type hint?
  - signal naming: on_xxx hay xxx_happened hay verb_noun?
  - private prefix: có dùng _ prefix không?
  - static typing: có @export, @onready không?
```

## Infer from code

- Naming → xem majority pattern trong 5+ files → suy ra convention đang dùng
- Type hints → đếm tỉ lệ func có `-> Type` → infer mức độ enforce
- Signal naming → xem pattern đang có
- `_` prefix → có hay không → infer private convention

## Questions (chỉ hỏi những gì không rõ)

1. Type hints: enforce bắt buộc hay best-effort? (infer nếu tỉ lệ cao/thấp rõ ràng)
2. Max lines per function? (default: không giới hạn cứng, chỉ gợi ý)
3. Có rule nào đặc biệt không thấy trong code không?

Detect thêm: đếm line count của các .gd files → nếu thấy file > 250 lines phổ biến → hỏi team có muốn enforce limit không.

## Proposal template

Đề xuất ghi vào `docs/rules/code-conventions.md`:

```markdown
# Code Conventions

## Naming

- Functions / variables: `snake_case`
- Classes / enums: `PascalCase`
- Constants: `SCREAMING_SNAKE_CASE`
- Private members: `_underscore_prefix`
- Signals: `verb_noun` — ví dụ: `room_joined`, `player_kicked`

## Type Hints

[enforce bắt buộc / best-effort] — mọi func public phải có `-> Type`

```gdscript
# ĐÚNG
func get_player_name() -> String:
func send_packet(pkt: SendPacket) -> void:

# SAI
func get_player_name():
```

## File Size

Mỗi `.gd` file tối đa **250 lines** — trừ packet files (data class) và auto-generated.  
Vượt → tách thành class riêng hoặc helper script.

## Signals

Khai báo trên đầu file, trước variables:

```gdscript
signal room_joined(room_id: int)
signal player_kicked(reason: String)
```

## File Size

Mỗi `.gd` file không quá **250 lines**. Vượt → tách class hoặc tách helper script.

Ngoại lệ chấp nhận được:
- Packet files với nhiều fields (data class)
- Auto-generated files

```gdscript
# Nếu file > 250 lines → xem xét tách:
# scene_lobby.gd (UI logic) + lobby_state_machine.gd (state) + lobby_helpers.gd (utils)
```

## Ghi chú thêm
<!-- Conventions riêng của project -->
```

## Write target

`docs/rules/code-conventions.md` — base file (tạo mới nếu chưa có, hoặc update section đã có)
