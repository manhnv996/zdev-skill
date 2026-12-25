# {Feature} — Code Spec

## File structure

```
client/modules/{feature}/
  {feature}.gd          → main logic
  {feature}_ui.gd       → UI controller (nếu cần)
  {feature}_data.gd     → data model (nếu cần)
client/tests/{feature}/
  unit/
    test_{feature}.gd
```

## Classes & signals

```gdscript
class_name {FeatureName}
extends Control

signal item_selected(item_id: String)
signal panel_closed()
signal state_changed(new_state: State)

enum State { IDLE, LOADING, EMPTY, ERROR }
```

## Public API

| Function | Params | Return | Mô tả |
|----------|--------|--------|-------|
| initialize | config: Dictionary | void | Setup trước khi show |
| show_panel | — | void | Hiện panel, bắt đầu load |
| hide_panel | — | void | Ẩn panel |

## Dependencies

- `res://modules/wallet/wallet.gd` → đọc balance
- `res://modules/inventory/inventory.gd` → check owned items

## Protocol mapping

| Event server | Handler | Action |
|-------------|---------|--------|
| `{feature}_success` | `_on_server_success` | render data, → IDLE |
| `{feature}_failed` | `_on_server_failed` | hiện error, → ERROR |
