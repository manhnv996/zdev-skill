# Section 05 — Architecture Decisions

## Detect hints

```
project.godot [autoload]   → key systems
Glob client/**/*.gd        → patterns: singleton, observer, command
Glob client/**/*.tscn      → scene composition style
```

## Infer from code

- Autoloads → key systems có trong project
- Pattern usage → observer (signals), command (packets), MVC/MVP...
- Scene composition → flat vs nested, instanced scenes
- Save/load → FileAccess, ConfigFile, ResourceSaver

## Questions

Chỉ hỏi nếu không rõ từ code:

1. Có rule nào về ownership/responsibility không documented?
2. Có constraint kỹ thuật đặc biệt? (memory limit mobile, latency target...)
3. Decisions nào đã từng sai và đổi lại? (để ghi vào "why not")

## Proposal template

Đề xuất section trong `docs/designs/architecture.md`:

```markdown
## Key Systems

| System | Autoload | Trách nhiệm |
|--------|---------|-------------|
| [điền từ project.godot] | | |

## Architectural Decisions

### [Tên decision]
**Rule:** [quy tắc — vi phạm → review FAIL]
**Lý do:** [tại sao]
**Ví dụ:**
```gdscript
# ĐÚNG
...
# SAI
...
```
```

Decisions phổ biến cần ghi nếu project có:
- Service layer: mọi network call qua Service, không từ UI
- Autoload access: tên trực tiếp, không `get_node("/root/...")`
- Scene ownership: scene không giữ state — state trong autoload
- Audio: không set volume trong code, dùng AudioBus

## Write target

`docs/designs/architecture.md` — sections `## Key Systems` và `## Architectural Decisions`
