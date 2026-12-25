# Project Setup for zgodot

File này được agents của plugin `zgodot` đọc tự động khi khởi động.  
Giữ file này ở root của project Godot.

## Folder structure

```
{project-root}/
  CLAUDE.md                        ← file này
  docs/
    rules/
      design-conventions.md        → quy tắc design
      code-conventions.md          → quy tắc GDScript
      art-conventions.md           → quy tắc asset/art
      polish-conventions.md        → quy tắc animation/audio
    rubrics/
      design-rubric.md             → tiêu chí chấm design
      code-rubric.md               → tiêu chí chấm code
      art-rubric.md                → tiêu chí chấm art
      polish-rubric.md             → tiêu chí chấm polish
      review/
        senior-art-review.md       → tiêu chí senior art review
        senior-dev-review.md       → tiêu chí senior dev review
        lead-art-review.md         → tiêu chí lead art review
        lead-dev-review.md         → tiêu chí lead dev review
    design/
      {feature}/                   → context docs do user viết (optional)
  specs/
    {feature}/
      design/                      → output của design phase
      code/                        → output của code phase
      art/                         → output của art phase
      polish/                      → output của polish phase
      handoff/                     → handoff files giữa agents
      review/                      → output của review phase
      checklist.yml                → tracking progress
    logchange/                     → yyyy-mm-dd-logchange.yml
  previews/
    {feature}/
      metadata.jsonl               → node metadata cho art-preview skill
      *.png                        → preview images từ designer
  client/
    addons/                        → Godot plugins
    assets/
      shared/                      → assets dùng chung nhiều feature
      {feature}/                   → assets riêng của feature
    modules/
      {feature}/                   → GDScript + .tscn files
    tests/
      {feature}/
        unit/                      → GUT unit tests
        gut/                       → GUT integration tests
```

## Agents sẽ đọc/ghi ở đây

| Agent | Đọc | Ghi |
|-------|-----|-----|
| `zgodot:design` | `docs/rules/design-*`, `docs/rubrics/design-*`, `docs/designs/{feature}/` | `specs/{feature}/design/`, `specs/{feature}/checklist.yml` |
| `zgodot:code` | `specs/{feature}/design/`, `docs/rules/code-*`, `docs/rubrics/code-*` | `specs/{feature}/code/`, `client/modules/{feature}/`, `client/tests/{feature}/` |
| `zgodot:art` | `specs/{feature}/design/gen.md`, `docs/rules/art-*`, `docs/rubrics/art-*` | `specs/{feature}/art/`, `client/assets/{feature}/`, `client/modules/{feature}/*.tscn` |
| `zgodot:polish` | `specs/{feature}/art/`, `docs/rules/polish-*`, `docs/rubrics/polish-*` | `specs/{feature}/polish/`, `specs/logchange/` |
| `zgodot:review` | `specs/{feature}/checklist.yml`, `docs/rubrics/review/` | `specs/{feature}/review/` |
| `zgodot:bugs` | `specs/{feature}/`, `client/modules/{feature}/` | `specs/{feature}/bugs/{bug-id}/` |

## Cách sử dụng

```
# Lần đầu — hoặc khi đổi convention
/zgodot-setup

# Phase 1 — Design
Hãy giúp tôi hoàn thành PDG cho tính năng shop

# Phase 2 — Code
Hãy implement đầy đủ cho tính năng shop

# Phase 3 — Art
Giúp tôi ghép art preview cho màn hình shop

# Phase 4 — Polish
Hoàn thiện polish art cho tính năng shop

# Phase 5 — Review
Review tính năng shop

# Bug
Tôi bị bug ở tính năng shop: [mô tả bug]
```

## Tuỳ chỉnh

Sửa trực tiếp các file trong `docs/rules/` và `docs/rubrics/`, hoặc chạy lại `/zgodot-setup` để cập nhật theo phỏng vấn.  
Agents sẽ tự động đọc theo conventions bạn định nghĩa ở đó.

Đặc biệt chú ý section "Ghi chú thêm" ở cuối mỗi file rules — đây là nơi ghi quy tắc riêng của project, sẽ không bị ghi đè khi chạy lại `/zgodot-setup`.
