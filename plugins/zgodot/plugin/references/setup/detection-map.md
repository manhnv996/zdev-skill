# Setup Detection Map

Dùng bởi `sections/00-discovery.md` để xác định sections nào relevant.

## Detection rules

| Detect trong code | Section | Template output |
|-------------------|---------|----------------|
| Luôn luôn | `01-project-basics` | `architecture.md ## Project` |
| Luôn luôn | `02-rules-code` | `code-conventions.md` base |
| Files trong `client/assets/` | `03-rules-art` | `art-conventions.md` |
| Luôn luôn | `04-rubrics` | `rubrics/code.md`, `rubrics/art.md` |
| Luôn luôn | `05-architecture` | `architecture.md ## Key Systems + ## Decisions` |
| `SceneManager.go_to(` / `replace(` / `change_scene` | `06-scene-flow` | `architecture.md ## Scene Flow` — template: `scene-flow.md` |
| `WebSocket`, `TCPClient`, `*_send.gd`, `*_recv.gd`, `NetworkService` | `07-client-server` | `architecture.md ## Client/Server Flow` — template: `client-server-flow.md` |
| `*Service` / `*Manager` trong `project.godot [autoload]` | `08-services` | `code-conventions.md ## Autoload / Service Conventions` — template: `autoload-services.md` |
| `enum State {` + `set_state(` | `09-state-machine` | `code-conventions.md ## State Machine` — template: `state-machine.md` |
| `tr("` / `LocaleService` / `.csv` / `.po` | `10-i18n` | `code-conventions.md ## Localization` — template: `i18n-localization.md` |

## Cách dùng

1. Scan theo hints trong `sections/00-discovery.md`
2. Mark sections relevant → build checklist
3. Chạy từng section theo thứ tự 01→10
4. Mỗi section: detect → infer → hỏi → queue write
5. Show full proposal → user confirm → write all

## Không append khi

- Section không relevant (không detect được pattern)
- Section tương ứng đã có đầy đủ trong output file (skip, không duplicate)
