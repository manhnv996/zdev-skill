# Overview Step 1 — ENGINE.md

Dispatch 2 Explore subagents song song:

- **Subagent A — client** (`<client_path>`):
  - **Engine identity**: chỉ đọc `<client_path>/.cocos-project.json` cho engine version / native flag / engine path. Không tồn tại → abort skill, báo user "không phải Cocos2d-x project".
  - **KHÔNG đọc `project.json`** cho engine identity (file này chứa modules/plugins/jsListOrder — project-level, thuộc Layer 2/3). Nhưng **được phép đọc** để liệt kê 3rd-party JS libraries trong section 1.3.3.
  - **Native bridges / plugin inventory** (section 1.3) — engine boundary của port, KHÔNG bỏ sót:
    - **Discovery rule** (project-agnostic, ZP-stack convention; cụ thể path tuỳ project):
      - Tìm folder chứa native-plugin wrappers. Heuristic: glob `**/plugins/*.js` dưới framework/lib code (vd `src/framework/plugins/`, `src/plugins/`, ...). Mỗi `*.js` trong folder này = candidate native bridge.
      - Tìm enum file map JS namespace ↔ native module name (heuristic: file declare `PluginName = {...}` hoặc tương tự). Read nếu tồn tại.
      - Cross-verify: 1 file = 1 bridge khi có **cả hai** dấu hiệu: (1) top-level `fr.<name> = {...}` declaration; (2) call `<loader>.loadPlugin("<NativeName>")` somewhere in file. Thiếu cả hai → không phải native bridge, skip.
    - Per detected bridge, extract:
      - JS namespace từ `fr.<name> = {...}` declaration.
      - Native module name từ arg của `loadPlugin("<NativeName>")` call.
      - **Inbound callbacks** (native → JS): methods declared on `fr.<name>` mà được native gọi vào (heuristic naming: `onResult`, `on<Event>Result`, `on<Event>Success`, `on<Event>Failed`, ...). Liệt kê tên + suy ra param shape từ usage site bên trong method body.
      - **Outbound calls** (JS → native): methods invoked on plugin instance object (vd `setListener`, `callStringFuncWithParam`, hoặc method-name từ JSB binding cụ thể của project).
      - Global JSB services được dùng (singleton `<namespace>.<Class>.getInstance()`).
  - **3rd-party JS libraries** (section 1.3.3): derive từ project manifest (vd `project.json` `jsList`) + vendor folders. Liệt kê: name, version (nếu có), purpose.
  - Native targets: derive từ folder structure (list folder), KHÔNG đọc file config khác.

- **Subagent B — server** (`<server_path>`):
  - **Ưu tiên đọc `<server_path>/build.gradle`** để detect framework + Java version + main class + dependencies. Không có → LLM tự discover build system (Maven `pom.xml`, custom script, hoặc inventory `libs/` jars).
  - Inventory: dependency categorize (persistence / messaging / HTTP / logging / networking / compression / bespoke), runtime config/resources, framework class symbol space.

Main agent merge → render `templates/engine.template.md` → write `<output_dir>/ENGINE.md`.

**Out of scope**: nội dung yêu cầu hiểu code customize/patch bên trong engine hoặc framework (vd fork state, behavior khác stock). LLM không có ground-truth, mark `TBD` thay vì suy đoán. Sẽ gen sau bằng tool/skill khác.

**Human review gate**: Print "Step 1 ENGINE.md sinh xong tại <path>. Reply `ok`/`next` để tiếp Step 2, hoặc feedback cụ thể để re-gen." Wait for user reply.
