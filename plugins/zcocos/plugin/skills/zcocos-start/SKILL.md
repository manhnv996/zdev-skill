---
name: zcocos-start
description: Bootstrap a ZP Cocos2d-x → Godot porting project và route workflow. Idempotent — re-run được nhiều lần, mỗi lần tự detect state (zcocos.json marker) và resume đúng step. Fresh init: yêu cầu cwd strict-empty, git init local, giải nén bundle game-client.zip (zcocos.json + client/ + docs/), prompt env paths (godot/client/server/other), lưu vào .zcocos.local.json. Resume: top-up env paths missing, check docs/gdd/PROJECT.md, loop specs/<feature>/checklist.yml để tìm pending step, suggest skill kế tiếp (runtime pattern match `zcocos-<phase>-<step>` hoặc `zcocos-<phase>` fallback). Workflow: gdd → design → code → art → effect. Trigger phrases như "start porting project", "khởi tạo project port", "setup zcocos", "tiếp tục port", "next step porting", "feature nào tiếp theo", "đang ở step nào", "bắt đầu port".
user-invocable: false
---

# zcocos-start — Bootstrap + Workflow router

## Mục đích

Idempotent skill gộp 2 chức năng:

1. **Bootstrap**: tạo project porting mới ở cwd hiện tại — git init, copy template, thu thập env paths.
2. **Workflow router**: đọc state hiện tại → suggest skill kế tiếp theo workflow `gdd → design → code → art → effect`.

Re-run được nhiều lần. Mỗi lần tự detect state qua marker file `zcocos.json` và resume đúng step.

## State files

| File | Tracked? | Vai trò |
|---|---|---|
| `zcocos.json` | committed | Marker "đây là zcocos porting project" + shared metadata. Step 0 detect file này. |
| `.zcocos.local.json` | gitignored | Per-dev env paths (godot/client/server/other_sources). |
| `.gitignore` | committed | Pre-populated lúc bootstrap. |
| `ZCOCOS.md` | committed | Context map trỏ tới file quan trọng (PROJECT/ARCHITECTURE/ENGINE/design/gdd). Render bởi `render_zcocos.py`; respect marker `<!-- zcocos:auto -->` nên chỉnh tay được giữ. |
| `docs/gdd/PROJECT.md` | committed | Feature catalog + Suggested port order. Sinh bởi `/zcocos:gdd mode: overview`. |
| `specs/ENGINE.md` | committed | Godot runtime ref. Sinh bởi `/zcocos:design mode: overview` step 1. |
| `specs/ARCHITECTURE.md` | committed | Godot porting conventions. Sinh bởi `/zcocos:design mode: overview` step 2. |
| `specs/PROJECT.md` | committed | Rendered port status + decisions log. Sinh bởi `/zcocos:design mode: overview` step 3, re-rendered ở cuối mỗi phase skill. |
| `specs/<feature>/checklist.yml` | committed | Per-feature workflow status. Sinh bởi `/zcocos:design`. |

### `zcocos.json` schema (v1)

```json
{
  "schema_version": 1,
  "project_name": "<folder-name>"
}
```

### `.zcocos.local.json` schema

```json
{
  "godot_path": "/path/to/godot-binary",
  "client_path": "/path/to/old-cocos-client",
  "server_path": "/path/to/old-server",
  "other_sources": {
    "art": "/path/to/art-source"
  }
}
```

Examples per OS:
- Windows: `"godot_path": "C:/Godot/godot.exe"`
- macOS:   `"godot_path": "/Applications/Godot.app/Contents/MacOS/Godot"`
- Linux:   `"godot_path": "/usr/local/bin/godot"`

**Path semantics — important:**

| Field | Points to | Note |
|---|---|---|
| `godot_path` | Godot engine binary (Windows `godot.exe`, macOS `Godot.app/Contents/MacOS/Godot`, Linux `godot`) | Used to launch editor / headless export. |
| `client_path` | **Cocos source** client project (the "old" client being ported FROM) | Read-only reference for GDD + design phases. |
| `server_path` | Cocos-era server project | Read-only reference (server protocol contract). |

**Godot port target (the "new" client being ported TO) is always `<cwd>/client/`** — convention, not configurable. The porting project layout is:

```
<cwd>/
├── zcocos.json
├── .zcocos.local.json
├── docs/gdd/          # GDD docs (port-from analysis)
├── specs/             # Port-to specs (ENGINE.md, ARCHITECTURE.md, PROJECT.md, <feature>/)
├── client/            # ← Godot project root (project.godot + addons/ + modules/...)
└── server/            # New server (if any), or omit
```

Skills + scripts that need the Godot project (overview-01 engine scan, render_project_md module check, etc.) read `<cwd>/client/` directly — they do NOT use `client_path` for this.

## Step flow

### Step 0 — scan state (1 script call)

**LUÔN** chạy đầu tiên:

```bash
python <skill-root>/scripts/zcocos_state.py --cwd <cwd>
```

Script read-only, không prompt, không write, không git. Output JSON dump trạng thái thô để skill khỏi tốn nhiều tool call đọc file:

| Field | Ý nghĩa |
|-------|---------|
| `detect.mode` | `resume` (có `zcocos.json`) / `empty` / `blocked` / `corrupt` |
| `detect.entries` | (blocked only) list entry trong cwd |
| `env.exists`, `env.data` | `.zcocos.local.json` content |
| `env.missing` | required field chưa có |
| `env.invalid` | path khai báo nhưng không tồn tại |
| `godot_client.exists`, `.has_project_godot`, `.has_addons_dir` | Presence flags cho Godot port target tại `<cwd>/client/`. Convention path — không phải `client_path`. |
| `project_md.exists`, `project_md.port_order_section` | raw markdown của section "Suggested port order" — LLM tự parse format |
| `design_overview.engine_exists`, `.architecture_exists`, `.project_exists` | Existence flags cho 3 layer docs Godot-side. Skill route về `mode: overview` nếu thiếu bất kỳ cái nào. |
| `features` | array `{feature, gdd_deep_dive_done, has_checklist, steps?}` — union của `docs/gdd/*/` và `specs/*/`. `gdd_deep_dive_done = true` khi `docs/gdd/<feature>/README.md` tồn tại. `steps` là parsed dict từ checklist.yml |
| `pending_wiring.total`, `.by_dep` | Deferred wiring TODOs (`# TODO(wire when {DEP} ported)...`) quét trong `<cwd>/client/` (bỏ `addons/`), gom theo `DEP`. `DEP` trích động từ chữ trong TODO — không hardcode tên nào. Mỗi item `{cite, note}`. Bắt cả dep là FEATURE (vd BOARD/LOBBY) lẫn dep là SERVICE hạ tầng (vd TIME/ANALYTICS/RESOURCESMGR) — loại sau không có pipeline riêng nên đây là **lưới duy nhất** cho chúng. Tự bảo trì: resolve TODO → tự rớt khỏi list. |
| `bundle_path` | path tới `game-client.zip` |

Script CHỦ Ý không quyết định gì — chỉ gom data. Skill (LLM) quyết định:
- Feature/step nào ưu tiên (Step 5).
- Skill nào suggest (Step 5).
- Wording cuối (Output summary).
- Xử lý state lạ (corrupt / malformed).

Routing tóm tắt theo `detect.mode`:
- `resume` → render ZCOCOS.md self-heal (`python <skill-root>/scripts/render_zcocos.py --cwd <cwd>`; nếu status `rendered` và đây là file mới/đổi, gợi ý user commit — không tự commit ngoài bootstrap), rồi skip Step 2, tiếp Step 3.
- `empty` → tiếp Step 2 (bootstrap).
- `blocked` → ABORT:
  ```
  Folder hiện tại không empty và không phải zcocos project (thiếu zcocos.json).
  Gợi ý:
    mkdir <project-name>
    cd <project-name>
  Rồi chạy lại /zcocos:start.
  ```
- `corrupt` → in lỗi, hỏi user fix hay overwrite.

### Step 2 — bootstrap (chỉ khi `detect.mode = empty`)

**2.1 Git init:**
- Chạy `git init`.
- Prompt: `"Git remote URL (Enter để skip):"`.
- User nhập URL → `git remote add origin <url>`. Enter rỗng → local only.

**2.2 Giải nén bundle:**
- `bundle_path` từ JSON Step 0. Null → ABORT: `Không tìm thấy game-client.zip. Plugin có thể chưa được cài đúng.`
- Giải nén `<bundle_path>` vào cwd. Archive bọc trong 1 folder gốc `game-client/` (chứa `zcocos.json`, `.gitignore`, `.gitattributes`, `client/`, `docs/`). Sau khi giải nén, **flatten** lớp bọc đó: move toàn bộ nội dung trong `game-client/` (kể cả dotfiles) lên cwd rồi xoá folder `game-client/` rỗng. Kết quả: cwd chứa trực tiếp `zcocos.json`, `client/`, `docs/`, …
  - Windows PowerShell: `Expand-Archive -Path <bundle_path> -DestinationPath <cwd> -Force`, rồi `Get-ChildItem -Force <cwd>\game-client | Move-Item -Destination <cwd> -Force`, rồi `Remove-Item <cwd>\game-client`.
  - Unix: `unzip -q <bundle_path> -d <cwd> && cp -a <cwd>/game-client/. <cwd>/ && rm -rf <cwd>/game-client`.
- Edit `zcocos.json` vừa giải nén: set `"project_name"` = `basename(cwd)`.
- Render ZCOCOS.md context-map (trước commit, để file đi vào commit init):
  ```bash
  python <skill-root>/scripts/render_zcocos.py --cwd <cwd>
  ```
- Commit:
  ```bash
  git add .
  git commit -m "chore: init zcocos porting project"
  ```

Bootstrap xong → re-run script Step 0 refresh state, tiếp Step 3.

### Step 3 — env setup

Dựa vào `env` từ JSON Step 0:

- `env.missing` + `env.invalid` rỗng → skip Step 3 hoàn toàn.
- Có entry → prompt user từng field theo thứ tự `godot_path`, `client_path`, `server_path`:
  ```
  Đường dẫn <field> (vd ...):
  ```
  Verify path user nhập tồn tại. Sai → re-prompt cùng key, max 3 lần → abort.

**`other_sources` (optional):**
- Fresh init hoặc `env.data.other_sources` absent → prompt 1 lần:
  ```
  Còn source nào khác (art, docs, v.v.)?
  Nhập mỗi dòng `<key>=<path>`, dòng trống = xong:
  ```
- Verify path tồn tại per entry.
- Resume mode + `other_sources` đã có entry valid → giữ nguyên, không hỏi.

**Write back:** ghi `.zcocos.local.json` merge field cũ + field mới.

### Step 4 — pre-porting check

`project_md.exists = false` từ JSON Step 0 → in:
```
Chưa có docs/gdd/PROJECT.md. Cần chạy GDD overview trước:
  /zcocos:gdd mode: overview
```
STOP skill.

### Step 5 — workflow router (LLM judgment)

Dùng `project_md.port_order_section` + `features` từ JSON Step 0. **LLM tự** làm — script chủ ý không pick giúp.

**5.1 Discover features theo thứ tự ưu tiên:**
- Parse `port_order_section` (markdown raw — có thể table, bullets, hoặc prose). Extract tên feature theo thứ tự xuất hiện.
- Section null hoặc parse fail → fallback alphabetic theo `features[].feature`.
- Feature có trong PROJECT.md nhưng không trong `features[]` → vẫn liệt kê (chưa start phase nào).

**5.2a Global gate — design overview**:

Before per-feature pending detection, check `design_overview` field from JSON Step 0:

- `engine_exists` AND `architecture_exists` AND `project_exists` all `true` → proceed to 5.2b.
- Else → pending = `design.overview`, suggest `/zcocos:design mode: overview`. STOP routing (do not iterate features). Reason: feature-mode steps depend on these docs for conventions, so all features are blocked until overview is done.

**5.2b Pending step detection per feature** (3 trạng thái, check theo thứ tự):

1. **GDD chưa deep-dive** — `gdd_deep_dive_done = false` (hoặc feature không có trong `features[]`):
   → pending = `gdd.deep-dive`, suggest `/zcocos:gdd mode: deep-dive feature:<X>`.
2. **Design chưa start** — `gdd_deep_dive_done = true` + `has_checklist = false`:
   → pending = `design.clarify`, suggest `/zcocos:design feature:<X>`.
3. **Có checklist** — scan `steps` (đã parsed) theo thứ tự **fixed**:

  ```
  design.clarify, design.gen, design.review, design.grader,
  code.spec, code.plan, code.impl, code.test, code.testcases, code.review, code.grader,
  art.spec, art.plan, art.impl, art.showcase, art.verify,
  effect.detect, effect.apply, effect.showcase, effect.verify
  ```

  - First step có value khác `done`/`skipped` → pending step.
   - **Art chưa xong** — có `art.<step>: pending` (thứ tự: spec → plan → impl → showcase → verify):
     pending = `art.<first-pending-step>`, suggest `/zcocos:art feature:<X>`.
     (Router runtime pattern: `zcocos-art-<step>` → fallback `zcocos-art`.)
   - **Effect chưa xong** — `art.*` all done nhưng có `effect.<step>: pending` (thứ tự: detect → apply → showcase → verify):
     pending = `effect.<first-pending-step>`, suggest `/zcocos:effect feature:<X>`.
     (Router runtime pattern: `zcocos-effect-<step>` → fallback `zcocos-effect`.)
  - Hết list không có pending → feature `<X>` đã hoàn tất gdd→design→code→art→effect.

`steps._malformed` field tồn tại → in warning `⚠ checklist.yml của <feature> malformed, skip`, tiếp tục feature kế tiếp.

**5.3 Skill resolution (runtime pattern match, KHÔNG hardcode):**

Cho mỗi pending step `<phase>.<step>`:

1. List available skills của plugin từ system reminder đầu session ("Available skills"). Filter prefix `zcocos-`.
2. Match theo priority:
   - **Exact**: skill name = `zcocos-<phase>-<step>` → suggest `/zcocos:<phase>-<step> feature:<X>`. (Hiện tại plugin không có skill nào dạng này — toàn bộ phase đều dùng orchestrator pattern; rule giữ để future-proof.)
   - **Phase-level fallback**: skill name = `zcocos-<phase>` (vd `zcocos-code` cho mọi `code.*` step; `zcocos-design` cho mọi `design.*` step) → suggest `/zcocos:<phase> feature:<X>`. Orchestrator tự đọc `checklist.yml` và skip step đã `done`, nên KHÔNG cần truyền `step:<step>` arg.
   - **No match**: in `⚠ chưa có skill tương ứng cho <phase>.<step> — làm thủ công`.

**Convention:** sub-step name trong `checklist.yml` phải khớp với step file trong `steps/` của phase orchestrator (vd `code.spec` ↔ `zcocos-code/steps/01-spec.md`). Nếu thêm step mới: cập nhật cả checklist convention + step file.

**5.4 Routing decision:**

| State | Action |
|---|---|
| ≥ 1 feature có pending step | List **tất cả features có pending** (theo PROJECT.md order), mỗi feature kèm pending step + skill resolved. Recommend chạy feature đầu trước. |
| Tất cả feature có checklist = all `done` | Suggest deep-dive feature **chưa có checklist.yml** kế tiếp trong PROJECT.md order → `/zcocos:gdd mode: deep-dive feature:<X>`. |
| Không feature nào có checklist | Cùng action ↑ — suggest deep-dive feature đầu PROJECT.md. |
| PROJECT.md không có feature nào | In warning, suggest re-run `/zcocos:gdd mode: overview`. |

### Output cuối skill

In summary block:

```
=== zcocos-start summary ===
Project: <project_name> at <cwd>
Env:
  godot:  <godot_path>
  client: <client_path>
  server: <server_path>
  other:  <n> sources (<keys list>)

PROJECT.md: docs/gdd/PROJECT.md (<N> features cataloged, <M> có checklist.yml)

Next actions (theo PROJECT.md order):
  1. [<feature_A>] pending: <phase.step> → /<skill> feature:<feature_A>
  2. [<feature_B>] pending: <phase.step> → /<skill> feature:<feature_B>
  ...

Recommend: chạy action 1 trước.

Pending wiring (deferred deps — resolve khi DEP được port): <pending_wiring.total>
  <DEP> (<n>): <cite> — <note>
  ...
```

**Pending wiring block** (chỉ in khi `pending_wiring.total > 0`): liệt kê từ `pending_wiring.by_dep`, mỗi `DEP` 1 nhóm. Đây là các `# TODO(wire when {DEP} ported)` còn treo trong code — gồm cả dep là FEATURE (thường cũng đã có `inbound_cross_feature` lo) lẫn dep là SERVICE hạ tầng (không có pipeline riêng → block này là lưới duy nhất). Khi 1 `DEP` vừa được port (feature có checklist mới / service vừa thêm), nhắc user resolve các entry thuộc `DEP` đó. `pending_wiring.total == 0` → bỏ block.

## Error handling

| Tình huống | Behavior |
|---|---|
| Step 0: `detect.mode = blocked` | ABORT với hướng dẫn `mkdir <name> && cd <name>` |
| Step 0: `detect.mode = corrupt` (zcocos.json parse fail) | In lỗi, hỏi user fix hay overwrite |
| Step 0: script không chạy được (Python missing) | Hướng dẫn cài Python 3.8+ |
| Step 2.1: `git init` fail | ABORT, in stderr |
| Step 2.2: `bundle_path = null` | ABORT, plugin có thể chưa cài đúng |
| Step 3.x: path user nhập không tồn tại | Re-prompt cùng key, max 3 lần → abort |
| Step 3: user skip optional `other_sources` | OK, lưu `{}` |
| Step 4: `project_md.exists = false` | Suggest `/zcocos:gdd mode: overview`, STOP |
| Step 5: `steps._malformed` field | Warning, skip feature đó, tiếp tục |
| Step 5: `port_order_section = null` | Fallback alphabetic `features[].feature` |
| Step 5.2a: `design_overview` thiếu file | Hard route `/zcocos:design mode: overview`, không iterate features |

## Idempotency

- Re-run trên project đã init: Step 0 detect marker → jump Step 3 (env top-up nếu path mất), Step 4, Step 5.
- Re-run sau khi user xong 1 feature step: checklist.yml đã được skill khác update → Step 5 tự pick pending kế tiếp.
- Mọi prompt skip nếu field đã có giá trị valid (path exists).

## Out of scope (explicit)

- Tự động tạo remote git repo (GitHub/Gitea).
- Tự động chạy `/zcocos:gdd` hay bất kỳ skill nào khác — chỉ **suggest**.
- Migration schema `.zcocos.json` v0 → v1 (chưa có v0).
- Cross-feature dependency detection ngoài "Suggested port order" của PROJECT.md.
