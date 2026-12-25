# {Feature} — Code Spec

## File structure

```
client/modules/{feature}/
  {feature}.gd          → main logic, state machine
  {feature}_ui.gd       → UI controller, node bindings
  {feature}_data.gd     → data model, Resource class
```

## Classes & signals

```gdscript
class_name {FeatureName}
extends Control

signal item_selected(item_id: String)
signal panel_closed()

enum State { IDLE, LOADING, EMPTY, ERROR }
```

## Public API

| Function | Params | Return | Mô tả |
|----------|--------|--------|-------|
| initialize | config: Dictionary | void | Setup trước khi show |
| show_panel | — | void | Hiện panel, bắt đầu load |
| hide_panel | — | void | Ẩn panel |
| get_state | — | State | Trả về state hiện tại (dùng trong test) |

## Dependencies

| Module | File | Lý do |
|--------|------|-------|
| res://modules/{dep}/ | {dep}.gd | [lý do cần] |

## Protocol mapping

| Event server | Handler | Action |
|-------------|---------|--------|
| {feature}_success | _on_server_success | render data → IDLE |
| {feature}_failed | _on_server_failed | hiện error → ERROR |
