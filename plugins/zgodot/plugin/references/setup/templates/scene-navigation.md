# Scene Navigation Conventions
<!-- Template: scene-navigation — dùng khi detect SceneManager.go_to() / replace() -->

## API

```gdscript
SceneManager.go_to(SceneManager.ScenePaths.LOBBY)      # push to history — có thể back
SceneManager.replace(SceneManager.ScenePaths.LOGIN)    # replace current — không thể back
SceneManager.clear_history()                           # xóa history (dùng sau logout)
```

## Quy tắc

- Dùng `go_to()` khi user có thể navigate back (vào game từ lobby → có thể về lobby)
- Dùng `replace()` khi không muốn user back lại (sau logout → về login)
- `clear_history()` trước `replace()` khi start fresh session
- Không dùng `get_tree().change_scene_to_file()` trực tiếp — luôn qua `SceneManager`

```gdscript
# ĐÚNG
SceneManager.go_to(SceneManager.ScenePaths.ROOM_WAITING)

# SAI
get_tree().change_scene_to_file("res://modules/lobby/SceneLobby.tscn")
```

## Scene paths

<!-- Điền ScenePaths thực tế khi chạy /zgodot-setup -->
```gdscript
# SceneManager.ScenePaths enum — điền từ project thực tế
enum ScenePaths {
    LOGIN,
    LOBBY,
    ROOM_WAITING,
    # ...
}
```

## Ghi chú thêm
<!-- Navigation rules riêng, transition animations -->
