# Step 6 — Wiring (WIRE-MAP)

## Mục đích

Build `specs/{feature}/design/wiring.yaml` — **seam contract** dịch gdd wiring.yaml sang Godot signal/method ids.

**PRIMARY source**: `docs/gdd/{feature}/wiring.yaml` — translate gdd connections, KHÔNG re-derive wiring từ đầu.
**Resolution sources**: design `ui.yaml`/`flows.yaml`/`bridges.yaml` ids để resolve emitter/handler/source/target sang Godot tên thật.

**Chạy SAU** batch parallel (steps 2/3/3b/4/5/5b) vì cần output của chúng. Spawn 1 subagent WIRE-MAP.

## Subagent prompt

Điền `{feature}`, `{project_root}`, `{plugin_dir}` trước khi spawn:

```
### Layer-docs context (read these first, before anything else)

You have been given 3 read-only reference docs at the top of this prompt:

- `specs/ENGINE.md` — Godot type mapping, node taxonomy, signal syntax, addons
- `specs/ARCHITECTURE.md` — Module folder pattern, class taxonomy (Resource/RefCounted/Packet/Autoload), naming conventions, network/UI/service patterns
- `specs/PROJECT.md` — Existing autoloads/services already established by prior feature ports, plus decisions log

These are the **single source of truth** for every Godot-side convention. Do not infer conventions from training data or generic Godot knowledge — look up each convention in these docs. If a convention is missing from the layer docs, mark `[⚠ NOT IN LAYER DOCS — <convention>]` and continue; do not invent.

Bạn là WIRE-MAP subagent cho feature "{feature}". Gen file specs/{feature}/design/wiring.yaml.

TUYỆT ĐỐI KHÔNG BỊA. Chỉ trích từ nguồn dưới. Thông tin không có trong nguồn → marker
[⚠ NOT FOUND IN SOURCE — <mô tả>], không tự chế. Mỗi connection phải có `gdd_ref` trỏ gdd connection id.

ĐỌC (theo thứ tự):
1. Template (schema + comment): {plugin_dir}/skills/zcocos-design/templates/wiring.template.yaml
2. PRIMARY SOURCE — gdd wiring: {project_root}/docs/gdd/{feature}/wiring.yaml
   - Đọc `connections[]` → translate sang design Godot signal/method ids.
   - Đọc `deferred[]` → translate sang design `deferred[]`.
3. Resolution — design ui: {project_root}/specs/{feature}/design/ui.yaml → `surfaces[].reactions` (emit signal ids)
4. Resolution — design flows: {project_root}/specs/{feature}/design/flows.yaml → `procedures[]` ids
5. Resolution — design bridges: {project_root}/specs/{feature}/design/bridges.yaml → `bridges[].signals` ids
6. Composition root + tên service thật: {project_root}/specs/ARCHITECTURE.md § Module pattern + § UI/Scene pattern + § Network layer

OUTPUT RULE (áp dụng cho MỌI element phát ra):
For every emitted element: set `gdd_ref` = the source element's `id` from the GDD yaml; copy `cite` verbatim from that GDD element (cocos file:line passthrough); fill the Godot fields by looking up conventions in the layer docs (ENGINE.md/ARCHITECTURE.md). Preserve fidelity exactly: protocol field order + types, ui reaction `trigger` + effect keys, bridge signal `name` MUST equal the GDD value. If a GDD element is intentionally not ported, add it to `dropped:` with reason — never omit silently. Output MUST validate against the schema (additionalProperties:false): no invented keys.

QUY TẮC BUILD (theo template):

1. Với mỗi `connections[]` entry trong gdd wiring.yaml → 1 entry trong design `connections:`:
   - Set `gdd_ref` = gdd connection's `id`.
   - Translate `emitter` → design signal id (từ design ui.yaml `reactions[].emit` hoặc bridges.yaml `signals`).
   - Translate `handler` → design Godot method id (từ design flows.yaml hoặc ARCHITECTURE.md).
   - Hoặc translate `source`/`target` tương ứng.
   - Copy `cite` verbatim từ gdd connection.

2. Với mỗi `deferred[]` entry trong gdd wiring.yaml → 1 entry trong design `deferred[]`:
   - Set `gdd_ref` = gdd deferred entry's `id` (hoặc connection id nó ref).
   - Copy `cite` verbatim.

3. Connection nào trong gdd wiring.yaml không resolve được (consumer feature chưa port) → `deferred[]` với marker.

4. KHÔNG re-derive wiring từ flows/ui/bridges từ đầu — chỉ TRANSLATE từ gdd wiring.yaml.

5. composition_root: tên service/orchestrator thật từ ARCHITECTURE.md (ai wire, ai tạo module/scene).

GHI: {project_root}/specs/{feature}/design/wiring.yaml.

TRẢ VỀ (report < 250 từ): số connections/deferred; danh sách marker [⚠ ...] đã đặt.
```

## Verify subagent output

- File `specs/{feature}/design/wiring.yaml` tồn tại, đúng schema template.
- Mỗi `connections[]` entry trong gdd wiring.yaml có entry trong design `connections:` hoặc `deferred:`.
- Mỗi entry có `gdd_ref` set đúng.
- Mỗi entry có `cite` copied verbatim.
- Không có invented key nào ngoài schema (additionalProperties:false).

Thiếu / có placeholder chưa resolve → re-spawn (max 2 retries).

## Exit condition

- `wiring.yaml` written.
- Markers (nếu có) sẽ được Step 8 copy vào README.md "Human review" section.
- Sang Step 7 (steps/07-verify.md).
