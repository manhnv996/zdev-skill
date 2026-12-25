# Section 01 — Project Basics

## Detect hints

```
project.godot → config/name, config/description, application/config/version
project.godot → config/features → Godot version
CLAUDE.md     → project description nếu có
```

## Infer from code

- Godot version → `config/features` array trong project.godot
- Project name → `config/name`
- Có editor plugin → tìm `[editor_plugins]` section

## Questions (chỉ hỏi những gì không infer được)

1. Game genre/type? (puzzle, RPG, platformer, casual, multiplayer...)
2. Target platform? (mobile iOS/Android, desktop, web, multi-platform)
3. Team size? (solo, 2–5, 5+)
4. Game có server (multiplayer/online) hay offline hoàn toàn?

## Proposal template

Đề xuất section này trong `docs/designs/architecture.md`:

```markdown
## Project

- **Game:** [tên game] — [genre]
- **Platform:** [mobile / desktop / web]
- **Godot:** [version]
- **Team:** [size]
- **Mode:** [online với server / offline / hybrid]
```

## Write target

`docs/designs/architecture.md` — section `## Project` (đầu file, trước tất cả sections khác)
