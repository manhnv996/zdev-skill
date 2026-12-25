# Section 00 — Discovery

Scan codebase để xác định sections nào relevant. Chạy trước tất cả sections khác.

## Scan

```
project.godot              → Godot version, [autoload], [application]
CLAUDE.md                  → project structure nếu có
docs/rules/*.md            → rules đã có
docs/rubrics/*.md          → rubrics đã có
docs/designs/architecture.md → architecture đã có
Glob client/**/*.gd        → đọc 5–10 file để infer patterns
Glob client/**/*.tscn      → scene structure
```

## Build checklist

Sau khi scan, xác định từng section có relevant không:

| Section | Relevant nếu |
|---------|-------------|
| 01-project-basics | Luôn luôn |
| 02-rules-code | Luôn luôn |
| 03-rules-art | Có file trong `client/assets/` hoặc `res://` paths trong .tscn |
| 04-rubrics | Luôn luôn |
| 05-architecture | Luôn luôn |
| 06-scene-flow | Tìm thấy `SceneManager` hoặc `change_scene` hoặc có nhiều scene files |
| 07-client-server | Tìm thấy `WebSocket`, `TCPClient`, `NetworkService`, `PacketPeer`, `*_send.gd`, `*_recv.gd` |
| 08-services | Có `[autoload]` trong project.godot với `*Service` hoặc `*Manager` |
| 09-state-machine | Tìm thấy `enum State {` + `set_state(` trong .gd files |
| 10-i18n | Tìm thấy `tr("`, `LocaleService`, `.csv`, `.po` files |

## Output

Trình bày checklist cho user trước khi bắt đầu từng section:

```
Phát hiện từ codebase:
✓ SceneManager → sẽ setup scene-flow
✓ NetworkService + packets → sẽ setup client/server flow
✓ 4 autoloads: LobbyService, NetworkService, SceneManager, Log
✓ tr() trong 12 files → sẽ setup i18n
✗ state-machine pattern không thấy → bỏ qua section 09

Sẽ chạy qua 9 sections. Mỗi section sẽ hỏi vài câu rồi đề xuất để bạn confirm.
```
