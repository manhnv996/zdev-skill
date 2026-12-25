# Overview Step 3 — PROJECT.md

**Đọc upstream**: main agent đọc full `<output_dir>/ENGINE.md` + `<output_dir>/ARCHITECTURE.md` → pass content vào subagent context.

Dispatch subagent enumerate features:
- **Client** (`<client_path>`): tự discover module/feature folder structure, list top-level + drill sub-folder.
- **Server** (`<server_path>`): tự discover feature/handler folder structure tương tự.
- **Cross-map** client ↔ server theo heuristic: same name, similar prefix, hoặc CMD range chia sẻ.
- **Infer dependency** từ import graph + boot sequencing tự nhiên của loại game (vd auth/session phải trước gameplay; payment phải sau auth).

Main agent → render `templates/project.template.md`:
- Top feature groups (theo CMD range partition của Pattern 2)
- Sub-features dưới features/events groups
- Cross-cutting modules
- Dependency map (mermaid)
- Suggested port order (topo)
- Glossary
- Status table

→ Write `<output_dir>/PROJECT.md`.

**Human review gate**: Print "Step 3 PROJECT.md sinh xong. Reply `ok` để hoàn tất overview." Wait. Overview done.
