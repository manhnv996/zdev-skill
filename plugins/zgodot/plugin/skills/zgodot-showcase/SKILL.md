---
name: zgodot-showcase
description: Guides writing a .showcase.gd file according to project standards — correct mock tier, role coverage, code constraints, and naming convention
trigger: When user needs to write or review a .showcase.gd file for any scene or node
---

# Showcase Skill

## Purpose

Hướng dẫn user viết file `.showcase.gd` đúng chuẩn dự án.
Rubric chấm điểm tại: `docs/rubrics/showcase.md` — **đọc file đó trước khi bắt đầu.**

---

## Step 1 — Đọc Rubric

```
Read: docs/rubrics/showcase.md
```

Nắm rõ 5 dimensions và trọng số:
- Mock Correctness (30%)
- Role Coverage (25%)
- Showcase Type Correctness (20%)
- Code Constraints (15%)
- Naming & Labeling (10%)

Threshold để pass: **95/100**

---

## Step 2 — Xác định loại showcase

Hỏi user (hoặc tự suy luận từ context):

| Câu hỏi | Loại |
|---------|------|
| Node đơn lẻ, test visual riêng, không cần signal chain? | **Loại 1 — Node-level** |
| Cần test full flow EventBus → Wiring → ActionQueue → UI? | **Loại 2 — Scene-level** |

**Loại 1** → đặt `.showcase.gd` cạnh node script
**Loại 2** → đặt `.showcase.gd` trong scene chính (vd: `scene_table_full.showcase.gd`)

---

## Step 3 — Xác định CMD và roles

Với mỗi CMD cần showcase:

1. **Xem server packet**: đọc `XxxRecv` class để biết fields
2. **Liệt kê roles**:
   - 1 role → `myplayer` + edge cases
   - 2 roles → `i_am_action` + `i_am_target` + `other_to_other`
   - 2 roles × ok/fail → 6 cases

3. **Đặt tên function**: `_test_{CMD}_{signal_name}_{scenario}`
   - ✓ `_test_2018_steal_card_i_steal`
   - ✓ `_test_2018_steal_card_i_am_target`
   - ✓ `_test_2018_steal_card_other_to_other`
   - ✗ `_test_steal` (thiếu CMD + scenario)

---

## Step 4 — Viết code theo đúng tầng

### Loại 1 — Node-level
```gdscript
# Gọi trực tiếp method/property của node — OK vì không cần signal chain
func _test_2018_card_selected() -> void:
    set_card_data(mock_card)
    play_selected_animation()
```

### Loại 2 — Scene-level (QUAN TRỌNG)
```gdscript
# ĐÚNG: đi qua GameService → update GameState → rồi mới cutscene
func _test_2018_steal_card_i_steal() -> void:
    var data := StealCardRecv.new()
    data.attacker_id = _game_state.my_player_id
    data.target_id = _game_state.other_player_id
    data.card_id = CardData.CardID.ATTACK
    GameService.board_steal_card.emit(data)

# SAI: emit bus trực tiếp — skip GameState update
func _test_2018_steal_card_i_steal() -> void:
    var ev := TableEvent.StealCardEvent.new()
    _bus_core.steal_card_received.emit(ev)  # ← SAI
```

---

## Step 5 — Code Constraints checklist

Trước khi viết, nhắc user về các ràng buộc bắt buộc:

- [ ] **Không `@onready`** trong `.showcase.gd` — `set_script()` không re-run `_ready()`, `@onready` sẽ null
- [ ] **`extends` đúng production class** — không extends base class
- [ ] **`class_name`** theo pattern `{ProductionClass}Showcase`
- [ ] **Production script không chứa `_test_*`** — sạch 100%
- [ ] **`ShowcaseOverlay.attach_if_standalone(self)`** có trong production `_ready()` (cuối hàm)

---

## Step 6 — Template chuẩn

### Loại 1 — Node-level

```gdscript
# foo_card.showcase.gd
class_name FooCardShowcase
extends FooCard

# KHÔNG có @onready — dùng node refs từ production class

func _test_2001_default_state() -> void:
    # reset về default
    pass

func _test_2002_selected() -> void:
    set_selected(true)

func _test_2003_disabled() -> void:
    set_disabled(true)
```

### Loại 2 — Scene-level

```gdscript
# scene_table_full.showcase.gd
class_name SceneTableFullShowcase
extends SceneTableFull

# KHÔNG có @onready

func _test_2018_steal_card_i_steal() -> void:
    var data := StealCardRecv.new()
    data.attacker_id = _game_state.my_player_id
    data.target_id = _game_state.other_player_ids[0]
    data.card_id = CardData.CardID.ATTACK
    GameService.board_steal_card.emit(data)

func _test_2018_steal_card_i_am_target() -> void:
    var data := StealCardRecv.new()
    data.attacker_id = _game_state.other_player_ids[0]
    data.target_id = _game_state.my_player_id
    data.card_id = CardData.CardID.SKIP
    GameService.board_steal_card.emit(data)

func _test_2018_steal_card_other_to_other() -> void:
    var data := StealCardRecv.new()
    data.attacker_id = _game_state.other_player_ids[0]
    data.target_id = _game_state.other_player_ids[1]
    data.card_id = CardData.CardID.NOPE
    GameService.board_steal_card.emit(data)
```

---

## Step 7 — Verify production script

Sau khi viết xong showcase, kiểm tra production script:

1. **Không có `_test_*` nào** trong production script
2. **`ShowcaseOverlay.attach_if_standalone(self)`** ở cuối `_ready()`

```gdscript
# production script — VÍ DỤ _ready()
func _ready() -> void:
    _setup_nodes()
    _connect_signals()
    ShowcaseOverlay.attach_if_standalone(self)  # ← luôn cuối cùng
```

---

## Step 8 — Self-check trước khi submit

Dùng checklist từ `docs/rubrics/showcase.md`:

- [ ] Mỗi `_test_*` bắt đầu bằng `XxxRecv` packet (Loại 2), không emit event trực tiếp?
- [ ] Cover đủ roles cho mỗi CMD?
- [ ] File đặt đúng chỗ (node-level vs scene-level)?
- [ ] Không có `@onready` trong `.showcase.gd`?
- [ ] `extends` đúng production class?
- [ ] `class_name` đúng pattern `{X}Showcase`?
- [ ] `_test_*` names có CMD + scenario?
- [ ] Production script không chứa `_test_*` nào?

---

## Step 9 — Chạy thử scene thực

1. Dùng `mcp__godot-editor__scene_open` với path `res://` của production scene (`.tscn` gắn production script)
2. Dùng `mcp__godot-editor__scene_play` để chạy scene đó
3. Kiểm tra Godot console:
   - Không có lỗi GDScript (syntax, missing node, null ref)
   - `ShowcaseOverlay` hiện đúng danh sách `_test_*` functions
4. Nếu có lỗi → fix ngay, **không submit** khi scene chưa chạy sạch

---

## Common Mistakes

| Lỗi | Fix |
|-----|-----|
| Dùng `@onready` trong showcase | Xóa — dùng refs từ production class qua inheritance |
| Emit `_bus_core.xxx.emit(ev)` trực tiếp (Loại 2) | Dùng `GameService.board_xxx.emit(data)` |
| Chỉ viết 1 case cho CMD 2-role | Thêm `i_am_target` + `other_to_other` |
| `_test_steal` không có CMD number | Đổi thành `_test_2018_steal_card_i_steal` |
| Showcase của signal flow nằm trong node showcase | Chuyển sang `scene_table_full.showcase.gd` |

---

## Tools Used
- `Read` — đọc `docs/rubrics/showcase.md` và production scripts
- `Grep` — tìm `XxxRecv` class, `GameService.board_*` signals
- `Edit` / `Write` — tạo/sửa `.showcase.gd`
- `mcp__godot-editor__script_validate` — validate GDScript syntax sau khi viết
- `mcp__godot-editor__scene_open` + `mcp__godot-editor__scene_play` — chạy thử scene thực, verify ShowcaseOverlay hiện đúng
