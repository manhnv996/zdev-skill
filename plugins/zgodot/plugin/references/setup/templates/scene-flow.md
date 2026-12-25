# Scene Flow
<!-- Template: scene-flow — điền vào docs/designs/architecture.md ## Scene Flow -->

## Scene Topology

<!-- Điền scene hierarchy thực tế — từ SceneManager calls và scene files -->
```
Boot ──auto──▶ Loading (init network, check session)
                  └──▶ Login
                          └──▶ Lobby
                                ├──▶ RoomWaiting ──▶ Table/Game ──▶ Lobby
                                └──▶ [other flows]
```

Scene files tương ứng: `client/modules/{feature}/Scene{Feature}.tscn`

## Navigation Rules

<!-- Điền từ SceneManager calls trong code -->
| From | To | Method | Reason |
|------|----|--------|--------|
| Loading | Login | `replace()` | không cần back về Loading |
| Login | Lobby | `replace()` | không cần back về Login |
| Lobby | RoomWaiting | `go_to()` | user có thể leave room → back về Lobby |
| RoomWaiting | Game | `replace()` | game bắt đầu, không back vào waiting |
| Game | Lobby | `replace()` + `clear_history()` | fresh session sau game |

```gdscript
# ĐÚNG
SceneManager.go_to(SceneManager.ScenePaths.ROOM_WAITING)
SceneManager.replace(SceneManager.ScenePaths.LOGIN)
SceneManager.go_back()

# SAI — bypass SceneManager
get_tree().change_scene_to_file("res://modules/lobby/SceneLobby.tscn")
```

## ScenePaths

<!-- Điền từ SceneManager thực tế — class const hoặc enum -->
```gdscript
# Dạng class const (nếu project dùng)
class ScenePaths:
    const LOADING  := "res://modules/loading/scene_loading.tscn"
    const LOGIN    := "res://modules/login/scene_login.tscn"
    const LOBBY    := "res://modules/lobby/SceneLobby.tscn"
    const ROOM_WAITING := "res://modules/lobby/room_waiting/SceneRoomWaiting.tscn"
    const TABLE    := "res://modules/table/scenes/SceneTable.tscn"

# Dạng enum (nếu project dùng)
enum ScenePaths { LOADING, LOGIN, LOBBY, ROOM_WAITING, TABLE }
```

## Data Passing Between Scenes

<!-- Điền pattern thực tế: autoload state, scene params, hay signals? -->

**Pattern chuẩn:** Scene đọc state từ Service autoload trong `_ready()` — không pass qua navigate params.

```gdscript
# ĐÚNG — scene pull state từ autoload
func _ready() -> void:
    _label_name.text = LobbyService.player_info.display_name
    _label_gold.text = str(LobbyService.player_info.gold)

# SAI — pass data qua navigate
SceneManager.go_to(ScenePaths.LOBBY, {"gold": 100})
```

Ngoại lệ: <!-- Điền nếu project có pattern khác -->

## Scene Lifecycle & Service Subscription

```gdscript
# Pattern chuẩn trong mọi scene có network
func _ready() -> void:
    NetworkService.subscribe(CmdDefine.SOME_CMD, SomeRecv, _on_some_recv)
    LobbyService.some_signal.connect(_on_some_signal)

func _exit_tree() -> void:
    NetworkService.unsubscribe_all(self)
    # Signal disconnect tự động khi node bị free
```

## Ghi chú thêm
<!-- Transition animations, loading overlay, deeplink, push notification flow -->
