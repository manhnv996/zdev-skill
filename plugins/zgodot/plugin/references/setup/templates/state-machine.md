# State Machine Conventions
<!-- Template: state-machine — dùng khi detect enum State {} trong scene scripts -->

## Pattern chuẩn

```gdscript
# ĐÚNG — enum State + set_state() + _update_state()
enum State { IDLE, LOADING, ERROR }
var _state: State = State.IDLE

func set_state(new_state: State) -> void:
    if _state == new_state:
        return
    _state = new_state
    _update_state()

func _update_state() -> void:
    if not is_inside_tree():
        return
    match _state:
        State.IDLE:
            _btn_action.disabled = false
        State.LOADING:
            _btn_action.disabled = true
        State.ERROR:
            _label_error.visible = true
```

## Quy tắc

- Không set `_state` trực tiếp từ bên ngoài — luôn qua `set_state()`
- `_update_state()` chỉ update UI, không emit signal, không gọi network
- Guard `if not is_inside_tree()` trong `_update_state()` để tránh crash khi node chưa ready
- Signal emit sau khi state đã được set, không trong `_update_state()`

```gdscript
# ĐÚNG — emit sau set_state
func _on_server_response(pkt: SomeRecv) -> void:
    set_state(State.IDLE)
    result_received.emit(pkt)   # ← sau khi state đã update xong

# SAI — emit trong _update_state
func _update_state() -> void:
    match _state:
        State.IDLE:
            result_received.emit()  # ← không làm thế này
```

## Ghi chú thêm
<!-- State thêm, naming conventions riêng -->
