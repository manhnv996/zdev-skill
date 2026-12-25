# Code Conventions

Quy tắc viết GDScript cho project. Agent `zgodot:code` đọc file này trước khi implement.

## Naming
- Class: PascalCase (`class_name ShopManager`)
- Function/variable: snake_case (`func load_items()`, `var item_count`)
- Constant: SCREAMING_SNAKE_CASE (`const MAX_ITEMS = 99`)
- Private: prefix `_` (`var _cache`, `func _on_button_pressed()`)
- Signal: snake_case, động từ quá khứ (`signal item_purchased`)

## GDScript style
- Dùng type hints (`func get_item(id: String) -> Item`)
- Không dùng `setget` — dùng property với getter/setter rõ ràng
- `@onready` thay vì gán trong `_ready()`
- Null check trước khi access: `if node == null: return`
- Không `await` trong vòng lặp

## Signal lifecycle — bắt buộc

Signal connect trong `_ready()`, disconnect trong `_exit_tree()` hoặc dùng `CONNECT_ONE_SHOT`:

```gdscript
# ĐÚNG — disconnect khi node free
func _ready() -> void:
    SomeService.data_updated.connect(_on_data_updated)

func _exit_tree() -> void:
    if SomeService.data_updated.is_connected(_on_data_updated):
        SomeService.data_updated.disconnect(_on_data_updated)

# ĐÚNG — one-shot nếu chỉ cần nghe 1 lần
SomeService.room_joined.connect(_on_room_joined, CONNECT_ONE_SHOT)

# SAI — connect không disconnect → memory leak / ghost callback
func _ready() -> void:
    SomeService.data_updated.connect(_on_data_updated)
# (không có _exit_tree)
```

## Async / await safety

```gdscript
# ĐÚNG — guard is_inside_tree() sau await
func _load_data() -> void:
    var result = await SomeService.data_ready
    if not is_inside_tree():
        return
    _update_ui(result)

# SAI — node có thể đã free khi await xong
func _load_data() -> void:
    var result = await SomeService.data_ready
    _update_ui(result)  # crash nếu node đã free
```

## _process / _physics_process

- Không dùng `_process` cho logic chỉ cần chạy 1 lần — dùng signal/timer
- Nếu bắt buộc dùng `_process`, guard điều kiện sớm để exit nhanh:

```gdscript
func _process(_delta: float) -> void:
    if not _is_active:
        return
    # heavy logic chỉ chạy khi cần
```

## Error handling

Mỗi error code xử lý riêng — không gộp chung. Luôn có fallback:

```gdscript
# ĐÚNG
match error_code:
    ErrorCode.NOT_ENOUGH_GOLD:
        _show_toast(tr("ERROR_NOT_ENOUGH_GOLD"))
    ErrorCode.SERVER_BUSY:
        _show_toast(tr("ERROR_SERVER_BUSY"))
    _:
        _show_toast(tr("ERROR_GENERIC").format({"code": error_code}))

# SAI — nuốt lỗi hoặc gộp chung
if error_code != 0:
    _show_toast("Something went wrong")
```

## Không để lại debug code

Trước khi commit: không còn `print()`, `breakpoint`, `assert(false)` trong production path.

## File structure
```gdscript
class_name FeatureName
extends Node

# Signals
signal item_selected(item: Item)

# Constants
const MAX_COUNT = 99

# Exported vars (editable in Inspector)
@export var title: String = ""

# Private vars
var _data: Array = []

# Onready
@onready var _btn = $Button

# Lifecycle
func _ready() -> void: pass

# Public API
func initialize(config: Dictionary) -> void: pass

# Private
func _load_data() -> void: pass

# Signal handlers
func _on_button_pressed() -> void: pass
```

## Ghi chú thêm
<!-- Bổ sung quy tắc riêng của project tại đây -->
