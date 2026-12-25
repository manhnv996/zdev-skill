# Overview Step 2 — ARCHITECTURE.md

**Đọc upstream**: main agent đọc full `<output_dir>/ENGINE.md` → pass content vào subagent context.

Dispatch **2 Explore subagents song song**, mỗi subagent extract evidence cho tất cả pattern thuộc side của mình. Pattern enumerate trong `templates/architecture.template.md`.

- **Subagent A — client patterns** (`<client_path>`): scan các vùng networking core (CMD enum, connector, listener dispatch), UI base (scene / GUI / manager), client boot entry, event bus broadcast, async task framework, **Cocos spine runtime nếu có** (Pattern 18 — anchor detection: grep `sp\.Skeleton\(Animation\|Renderer\)?\b` trong `<client_path>/src/`. Hit → tìm wrapper class trong framework folder bọc các call đó, extract ctor body + asset path derivation + 1 resource registry entry + skin/localize method bodies + touch method bodies. Record actual wrapper class/method names verbatim từ source — KHÔNG paraphrase, KHÔNG bias bằng tên kỳ vọng. Miss → mark Pattern 18 N/A). Pattern liên quan thường share file (vd boot + event bus + async đều touch lifecycle code) → 1 subagent đọc 1 lần, extract đa pattern, tránh lãng phí.

- **Subagent B — server patterns** (`<server_path>`): scan networking core (extension register, CMD enum, event register), representative request handler + service + response writer, server boot/init flow, server event type catalog.

Mỗi subagent tự discover file relevant bằng glob/grep theo mục tiêu, không cần filename hint. Output dạng evidence per pattern (cite path:line).

Main agent merge evidence từ 2 subagent → render `templates/architecture.template.md` (mỗi pattern: Rule + Why-port + Contract + Checklist + Cite-only) → write `<output_dir>/ARCHITECTURE.md`.

**Hard rule**: Pattern viết generic language. Class cite chỉ là **example**, không phải rule. Khi port → re-implement RULE bằng API mới, không copy code.

**Human review gate**: Print "Step 2 ARCHITECTURE.md sinh xong. Reply `ok` để tiếp Step 3." Wait.
