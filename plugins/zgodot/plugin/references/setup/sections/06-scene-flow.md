# Section 06 — Scene Flow

## Detect hints

```
Glob client/**/*.tscn            → list tất cả scene files
Grep "SceneManager.go_to("       → tìm navigation calls → suy ra từ đâu đến đâu
Grep "SceneManager.replace("     → tìm replace calls
Grep "ScenePaths\."              → tìm enum values → tên scenes
Grep "change_scene_to_file"      → tìm direct calls (nếu không có SceneManager)
```

## Infer from code

- Từ `go_to(ScenePaths.XXX)` calls → suy ra scene nào navigate đến scene nào
- Từ `replace(ScenePaths.XXX)` → suy ra flow không có back
- Scene file structure → `client/modules/{feature}/Scene{Feature}.tscn` → list scenes
- Boot scene → `application/run/main_scene` trong project.godot

## Questions

1. Vẽ lại scene flow nếu không infer đủ từ code:
   "Boot → Login → Lobby → RoomWaiting → Game → GameResult" — đúng không?
2. Data nào pass giữa scenes? (qua autoload state hay scene params?)
3. Có flow đặc biệt nào? (deeplink, push notification vào thẳng scene?)

## Proposal template

Đề xuất section trong `docs/designs/architecture.md`. Đọc template tại:
`references/setup/templates/scene-flow.md`

Điền vào:
- Scene topology diagram từ code đọc được
- Navigation table (from → to → method → reason)
- Data passing pattern thực tế

## Write target

`docs/designs/architecture.md` — section `## Scene Flow`
