# Section 08 — Services / Autoloads

## Detect hints

```
project.godot [autoload]                → tên, path, thứ tự load
Glob client/**/autoloads/*Service.gd    → feature-local services
Glob client/**/autoloads/*Manager.gd    → feature-local managers
Glob client/autoloads/**/*.gd           → legacy global autoloads (nếu có)
```

## Infer from code

- Path của mỗi autoload trong project.godot → infer đang dùng flat global hay feature-local pattern
- Mỗi Service → đọc signals + public funcs → infer responsibility
- Dependency giữa services → tìm `ServiceA.signal.connect(` trong ServiceB
- Nếu path là `res://autoloads/*.gd` (flat) → đề xuất migrate sang `modules/{feature}/autoloads/`
- Đọc template tại `references/setup/templates/autoload-services.md`

## Questions

Chỉ hỏi nếu không rõ từ code:

1. Service nào nào là entry point cho user flow? (thường là LobbyService, GameService...)
2. Có service nào deprecated hoặc sắp thay thế không?

## Proposal template

Đề xuất append vào `docs/rules/code-conventions.md`. Đọc template tại:
`references/setup/templates/autoload-services.md`

Điền vào:
- Bảng Services thực tế với trách nhiệm từng service
- Signal pattern thực tế từ code đọc được

## Write target

`docs/rules/code-conventions.md` — section `## Autoload / Service Conventions`
