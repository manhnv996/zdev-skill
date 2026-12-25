# {Feature} — Code Spec

## File structure

```
client/modules/{feature}/
  {feature}.gd          → main logic, state machine
  {feature}_ui.gd       → UI controller (state machine + signal handlers, has_node-guarded; .tscn + binding = art-phase)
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

## Native bridges

<!-- CHỈ điền nếu bridges: non-empty. Feature thuần GDScript/network → xóa section này. -->

| Bridge | Loại | Path | Invoke API | Contract trả về | Trạng thái |
|--------|------|------|-----------|-----------------|-----------|
| {Provider} | native-plugin | res://modules/framework/plugins/{vendor}_plugin.gd | sign_in(), exchange_token(token) | signal: signed_in(token) / cancelled() / sign_in_failed(reason) | ✓ reuse / ⚠ author / placeholder |
| {Gateway} | HTTP flow | — (HTTPRequest qua GatewayService) | login(username, password) | callback dict: {status, session_key, ...} | ✓ reuse |

<!--
- Loại "native-plugin": extends Node, KHÔNG class_name, truy cập qua autoload; giao tiếp qua signal (locked contract).
- Loại "HTTP flow": KHÔNG phải plugin — implement trong module bằng HTTPRequest; dùng GatewayService + ServerConfig constants.
- Divergence / TBD (provider thiếu cancel code, field thừa, plugin_path null...): ghi ở cột Trạng thái hoặc note bên dưới bảng.
-->

<!-- Cross-bridge invariants (từ bridges.yaml shared_notes): vd mọi provider funnel accessToken qua 1 gateway chung. -->

## UI surfaces (mockup scenes)

<!-- Từ ui.yaml. Mỗi surface non-dropped → 1 row. Step 5 build mockup .tscn (named nodes + layout phỏng đoán) từ đây.
     `scene_path` lấy verbatim từ ui.yaml (relative to client/) — không tự đặt path.
     Nodes từ `elements[]` (name:role); role button/input/toggle/list = ⚡ tương tác.
     Reactions = mỗi reaction trong `reactions[]`: trigger → effect (emit/to_state/local/animate) + cite. -->

| Surface | scene_path | Controller | Nodes (name : role — ⚡ = tương tác) | Reactions (trigger → effect) |
|---------|-----------|-----------|--------------------------------------|------------------------------|
| UI.SceneLogin | modules/login/scene_login.tscn | SceneLogin | btnFacebook : button ⚡, lbFacebook : label | tap:btnFacebook → emit: LOGIN_REQUESTED (Login.js:42) |
