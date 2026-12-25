# zgodot

Skill tự viết cho client Godot của Bida, bản gốc trong repo `client_godot` (`.claude/skills`, giống `.agents/skills` và
`plugins/bida2d-godot-skill-client/skills`). Cập nhật 25/12/2026 theo các file đang track trong git của `client_godot`.

- 9 skill `dev-godot-*` (feature, config, mock, art, languagetool, tracking, diagnose, qc-bug, pipeline-feature) và
  4 skill `bida2d-client-*` (plan, implement, validate, status).
- `dev-godot-ui-spec`: bộ cũ (tháng 8/2026), **client_godot không dùng** — phần lập danh sách scene UI và cây node đã chuyển
  vào `dev-godot-feature` (mục A2 UI) và `dev-godot-art/references/new-ui-split.md`. Giữ lại vì project STM-Godot
  (`STM-Godot/client/.agents/skills`) vẫn dùng đúng bản này; playable_ads có một bản hơi khác.
