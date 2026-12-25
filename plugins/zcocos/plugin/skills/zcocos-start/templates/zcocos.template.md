<!-- zcocos:auto — file này do /zcocos:start render. Sửa tay (xóa dòng marker này) sẽ được giữ nguyên. -->
# {project_name} — Port Cocos2d-x → Godot

> Context map cho LLM/dev. Trước khi sửa gì, mở file tương ứng bên dưới để nắm
> đúng convention. Đây là index — không phải nội dung; mở file để đọc.

## Project là gì
Port game từ Cocos2d-x (client cũ) sang Godot. Godot target: `client/`.
Đường dẫn source Cocos per-dev nằm trong `.zcocos.local.json` (gitignored).

## Đọc file nào, khi nào (quan trọng nhất trước)
| File | Đọc khi | Để biết |
|------|---------|---------|
| `specs/PROJECT.md` | luôn — bắt đầu ở đây | Feature catalog, status, port order, decisions log |
| `specs/ARCHITECTURE.md` | trước khi tạo module / port feature | Conventions: module pattern, naming, network, UI/scene, event bus |
| `specs/ENGINE.md` | trước khi viết `.gd` | Godot primitives: node taxonomy, lifecycle, autoload, signals |
| `specs/<feature>/design/` | khi port 1 feature cụ thể | Design specs (protocol/entities/bridges/ui/flows/usecases/wiring) |
| `docs/gdd/<feature>/` | khi cần hiểu hành vi gốc Cocos | GDD reverse-engineer từ source Cocos |

## Layout
```
<project>/
├── zcocos.json            # marker (committed)
├── .zcocos.local.json     # env paths per-dev (gitignored)
├── ZCOCOS.md              # file này — context map
├── docs/gdd/              # GDD reverse-engineer từ Cocos
├── specs/                 # Godot port specs (ENGINE/ARCHITECTURE/PROJECT + per-feature)
├── client/                # Godot project (project.godot, modules/, addons/)
└── server/                # server mới (nếu có)
```

## Workflow
`gdd → design → code → art → effect`. Chạy `/zcocos:start` bất cứ lúc nào
để biết feature/step kế tiếp.

## Trace ngược về source Cocos

Hai flow tùy mục tiêu. Có cite line-number → Read `<client_path>` với `offset+limit`,
không bao giờ Read full file.

**Debug bug trong file đã port** (symbol-driven):
`bug symptom → symbol trong .gd → file JS tương ứng → grep symbol trong JS → so diff`.
Symbol lấy từ `.gd`, KHÔNG grep keyword trong `specs/` hoặc `docs/gdd/` (chỉ chứa cite,
không chứa symbol).

**Verify behavior chưa port** (cite-driven):
`specs/<feature>/design/ → docs/gdd/<feature>/ → cite inline trong .gd → infer pattern →
glob class → grep narrow`. Dừng ở step đầu tiên có cite.

Không có cite/grep-hit nào → STOP, hỏi user trước khi sửa.

## File trạng thái
- `zcocos.json` — marker + metadata (committed)
- `.zcocos.local.json` — env paths per-dev (gitignored)
