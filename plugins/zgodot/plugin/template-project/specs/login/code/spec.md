# Login — Code Spec

## File structure

```
client/modules/login/
  login.gd              → LoginPanel: main logic, state machine, protocol
  login_ui.gd           → LoginPanelUI: bind nodes, update visibility theo state
  login_validator.gd    → LoginValidator: validate username/password rules
client/tests/login/
  unit/
    test_login.gd       → GUT unit tests cho LoginPanel + LoginValidator
```

## Classes & signals

```gdscript
class_name LoginPanel
extends Control

## Emit khi server xác nhận đăng nhập thành công
signal login_success(user_id: String)

## Emit khi server từ chối hoặc timeout
signal login_failed(error_code: String)

## Emit khi panel đóng (bất kể lý do)
signal panel_closed()

## Emit khi state machine chuyển state
signal state_changed(new_state: State)

enum State {
    IDLE,     ## Chờ user nhập input
    LOADING,  ## Đang chờ server phản hồi
    SUCCESS,  ## Đăng nhập thành công
    ERROR,    ## Có lỗi (validation hoặc server)
}
```

## Public API

| Function | Params | Return | Mô tả |
|----------|--------|--------|-------|
| `initialize` | `config: Dictionary` | `void` | Setup panel: close_on_bg_click, request_timeout |
| `show_panel` | — | `void` | Hiện panel, reset form, focus InputUsername |
| `hide_panel` | — | `void` | Ẩn panel, close animation, queue_free |

## LoginValidator

```gdscript
class_name LoginValidator
extends RefCounted

const USERNAME_MIN_LENGTH: int = 3
const USERNAME_MAX_LENGTH: int = 32
const PASSWORD_MIN_LENGTH: int = 6
const PASSWORD_MAX_LENGTH: int = 64

static func is_username_valid(username: String) -> bool
static func is_password_valid(password: String) -> bool
static func are_credentials_valid(username: String, password: String) -> bool
```

## Dependencies

- (không có — login là self-contained feature)

## Protocol mapping

| Event server | Handler trong login.gd | Action |
|-------------|----------------------|--------|
| `login_success` | `_on_server_login_success(data: Dictionary)` | Lưu result, state → SUCCESS, emit login_success(user_id) |
| `login_failed` | `_on_server_login_failed(data: Dictionary)` | Đọc error_code, state → ERROR, emit login_failed(error_code) |

## State machine

```gdscript
func _set_state(new_state: State) -> void:
    if _current_state == new_state:
        return
    _current_state = new_state
    emit_signal("state_changed", new_state)
    _ui.update_for_state(new_state)
```
