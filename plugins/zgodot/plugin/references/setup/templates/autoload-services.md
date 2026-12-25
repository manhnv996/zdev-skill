# Autoload / Service Conventions
<!-- Template: autoload-services — dùng khi project có *Service, *Manager autoloads -->

## Folder Structure

Service/autoload file đặt **cùng feature** — không tập trung vào 1 folder global:

```
client/modules/
  lobby/
    autoloads/
      lobby_service.gd        ← state + signals của lobby
    packets/
      ...
    SceneLobby.tscn
  table/
    autoloads/
      game_service.gd
  login/
    autoloads/
      login_service.gd
  _core/
    autoloads/
      network_service.gd      ← infrastructure dùng chung
      scene_manager.gd
      toast_service.gd
      log_service.gd
```

**Rule:**
- Service thuộc feature nào → nằm trong `modules/{feature}/autoloads/`
- Service infrastructure dùng chung (network, scene, toast, log) → `modules/_core/autoloads/`
- Không tạo flat `autoloads/` ở root client

```
# ĐÚNG
client/modules/lobby/autoloads/lobby_service.gd

# SAI — gom hết vào 1 folder global
client/autoloads/lobby_service.gd
```

## Truy cập autoload

Dùng tên autoload trực tiếp — không dùng `get_node("/root/...")`:

```gdscript
# ĐÚNG
NetworkService.send_packet(pkt)
LobbyService.player_info
ToastService.show(message)
Log.p("[SceneLobby] entered")

# SAI
get_node("/root/NetworkService").send_packet(pkt)
```

## Subscribe / Unsubscribe pattern

```gdscript
# ĐÚNG — subscribe typed packet trong _ready(), cleanup trong _exit_tree()
func _ready() -> void:
    NetworkService.subscribe(CmdDefine.GET_USER_INFO, GetUserInfoRecv, _on_user_info)
    LobbyService.room_joined.connect(_on_room_joined)

func _exit_tree() -> void:
    NetworkService.unsubscribe_all(self)   # bắt buộc — tránh stale handler + memory leak
    # Signal disconnect tự động khi node free

# ĐÚNG — CONNECT_ONE_SHOT cho event chỉ cần nghe 1 lần
LobbyService.room_joined.connect(_on_room_joined, CONNECT_ONE_SHOT)

# SAI — dùng legacy signal thay vì subscribe()
NetworkService.packet_received.connect(_on_packet)
```

## Services có trong project

<!-- Điền autoloads thực tế của project vào đây khi chạy /zgodot-setup -->
| Service | Trách nhiệm |
|---------|-------------|
| `NetworkService` | TCP/WebSocket connect, send/recv, route packets theo cmd_id |
| `LobbyService` | State lobby: player_info, room list, matchmaking signals |
| `GameService` | State game: board, hand, game events |
| `LoginService` | Auth flow, session token |
| `SceneManager` | Chuyển scene, history navigation |
| `ReconnectService` | Auto-reconnect + rejoin sau mất kết nối |
| `PopupService` | Modal dialogs, confirm popups |
| `ToastService` | Toast notification ngắn |
| `AppConfig` | Runtime config: host, port, env |
| `ServerConfig` | Server address theo environment |
| `Log` | Debug logging (`Log.p(...)`) |
| `LocaleService` | Ngôn ngữ, `set_language()`, `populate_option_button()` |
| `AnimStyle` | Shared animation configs |

## Log format

```gdscript
# ĐÚNG — prefix class name để dễ filter
Log.p("[SceneLobby] entering state IDLE")
Log.p("[LobbyService] user_info uid=%d gold=%d" % [info.uid, info.gold])

# SAI — print trực tiếp (sẽ bị lint bắt)
print("entering state IDLE")
```

## Ghi chú thêm
<!-- Autoload mới, conventions riêng của project -->
