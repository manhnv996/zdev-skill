# Deep-dive Step 5 — Generate flows.yaml

`flows.yaml` carries the **algorithm**. 1 unit: **`procedures[]`** = named algorithm (trigger handler / preparation / response handler / retry-timeout / persistence). Mỗi handler = 1 `cmd` (số ít); dùng `steps[]` (LINEAR) hoặc `branches[]` (CÓ NHÁNH).

Do NOT collapse a multi-step algorithm into a single step. A trigger handler with 9 ordered steps is a `procedure` with 9 `steps[]`. Một response_handler nhiều outcome → `branches[]`, mỗi outcome 1 `case` — KHÔNG gộp.

## Dispatch — 2 Explore subagents song song (trace), then 1 completeness subagent

### Trace subagents (parallel)

- **Subagent A — client logic flows** (`<client_path>`, feature's CMD range `<lo>–<hi>`):
  - Input context: ENGINE.md + ARCHITECTURE.md + PROJECT.md + `protocol.yaml` + `entities.yaml` + `bridges.yaml` (just written).
  - Discover named client-side logic flows touched by CMDs in range:
    - Trigger handlers (UI button / native bridge callback from `bridges.yaml` / event listener that initiates a CMD send).
    - Pre-send validation / preparation logic (gate checks, payload building).
    - Response handlers (post-receive: decode → mutate state → dispatch client events → UI update).
    - Cross-CMD transaction logic (consuming multiple CMD responses) → mỗi response 1 `response_handler` procedure.
    - Retry / timeout / error recovery logic.
  - **Both directions per CMD (do NOT stop at the first hit).** For every CMD with `wiring: C2S` or `BOTH` in `protocol.yaml`, trace BOTH:
    - the **sender** — whatever builds the outgoing packet for this CMD and the call site that triggers it (an event listener, UI tap, timer, or another module). This is a `trigger_handler` (or `preparation`) procedure.
    - the **receiver** — whatever handles the response. This is a `response_handler` procedure.
    These are two **separate** procedures. A response handler covering a CMD does NOT satisfy its send side. The classic miss: a `BOTH` CMD with an empty `fields_c2s` (e.g. a "get X" request) — easy to document only the rich receive payload and silently drop the trivial send.
    - **How to find both ends (convention-driven, not hard-coded):** the send-side vs receive-side file/class naming is project-specific — look it up from ARCHITECTURE.md (§ Network layer / packet naming) or infer it from how `protocol.yaml`'s cites are organized; do not assume any particular filename. Then **grep the CMD's constant/id across the whole `<client_path>`** (every reference site), not just the file where you first found it. References split into: build/serialize sites (outgoing) and parse/dispatch sites (incoming) — both must map to a procedure.
    - If the sender lives in another module (e.g. one module calls `otherModule.sendGetX()`), still capture it as a real step with its cite, and note the cross-module caller in `cross_feature[]`.
  - **For each flow capture, at the granularity the schema stores:**
    - **`note`** (1-2 câu, BẮT BUỘC): mô tả business intent của procedure — handler làm gì, outcome chính, role trong feature. Code phase sẽ đọc `note` để hiểu ý đồ trước khi đọc steps.
    - **`cmd`** (SỐ ÍT): 1 procedure = 1 cmd — cmd nó GỬI (`trigger_handler`) hoặc cmd nó NHẬN response (`response_handler`).
    - **`steps[]` HOẶC `branches[]`** (đúng 1 trong 2):
      - **LINEAR** (không rẽ nhánh — đa số `trigger_handler`) → `steps[]`: 1 step / quyết định-hành-động, mỗi step `cite` riêng. KHÔNG gộp step.
      - **CÓ NHÁNH** (`response_handler`, hoặc `trigger_handler` có validation gate) → `branches[]`: **MỖI outcome = 1 branch** `{case, condition?, steps[], cite}`. Branch nhiều bước → để hết trong `branches[].steps[]`. Mỗi branch **tự chứa đủ bước** (kể cả phần chung decode/đọc code/tắt overlay — lặp vào từng branch; KHÔNG có section chung).
      - **Server trả nhiều case → `response_handler` PHẢI liệt kê ĐỦ outcome** (SUCCESS + mọi error/edge/timeout), dedup theo `case`. Lấy outcome từ source (mọi `if errorCode == X` / switch / reject path). Thiếu 1 outcome = miss; `case` không có trong source = bịa.
    - `reads[]` / `writes[]`: **entity ids từ `entities.yaml`** touched (R/W) — ở procedure level và/hoặc trong từng step.
  - Cross-feature flows (cmd/call drive sang feature khác) → list mỗi cái vào `cross_feature[]` `{call, target, trigger?, cite}`, stop. cmd gửi ra ngoài range = cross_feature, KHÔNG phải step. Do not redocument.

- **Subagent B — server logic flows** (`<server_path>`, feature's CMD range `<lo>–<hi>`):
  - Input context: same as A.
  - Discover named server-side logic flows touched by CMDs in range:
    - Request handler business logic (validation rules, dedupe / locking, branch conditions, computation — scoring, pricing, currency conversion, etc).
    - Response composition logic (when to send, packet partitioning, error code selection → mỗi code 1 `branches[].case`).
    - Event handlers (handlers registered for `EventType`s, fan-in triggers, fire conditions).
    - Async / scheduled / broker-driven flows (callbacks, Kafka consumers, timer tasks).
    - Persistence patterns (transactional writes, cache-then-DB, locking strategies) → `kind: persistence`.
  - Same per-flow capture rules as A. Server response handler → `response_handler` với `branches[]` đủ mọi outcome (error code selection ↔ mỗi `case`).

Main agent merges A + B → render `templates/flows.template.yaml` → write `<output_dir>/<feature>/flows.yaml`.

### Completeness subagent (Subagent C) — re-read pass, NOT trust-upstream

After flows.yaml is written, dispatch **1 Explore subagent C** with strict scope to catch under-extraction (flattened algorithms, dropped entity R/W, missing branches/cases):

- Input: `protocol.yaml` (the CMD list) + the just-written `flows.yaml` + read access to `<client_path>` / `<server_path>`.
- For **each CMD in range** (from `protocol.yaml`): locate its handler/sender in source and check the flow that owns it in `flows.yaml`:
  1. **Depth + outcome coverage**: handler có rẽ nhánh → flow phải dùng `branches[]`, và **MỖI outcome trong source (mọi error code / switch / reject path) phải có 1 `case`**. Handler N nhánh mà flow gộp 1 step / thiếu case → `⚠ FLATTENED — <CMD> handler N outcomes, flow M`. Branch nhiều bước mà flow rút 1 dòng → cùng flag.
  2. **Entity R/W**: does every entity the handler reads/writes appear in the flow's `reads[]`/`writes[]` (procedure-level hoặc trong `branches[].steps[]`)? Flag missing as `⚠ MISSING-RW`.
  3. **Outcome/case**: mọi error/reject path trong source xuất hiện thành 1 `branches[].case`? Thiếu → `⚠ MISSING-CASE`.
  4. **Orphan CMD**: any CMD in range with no procedure covering it → `⚠ UNCOVERED-CMD`.
  5. **Send/recv coverage (both directions).** `UNCOVERED-CMD` is NOT enough — it does not distinguish send from receive, so a CMD that has a response handler but no sender passes it silently. For each CMD with `wiring: C2S` or `BOTH` in `protocol.yaml`, verify a **sender** procedure exists (a `trigger_handler`/`preparation` that builds + sends the packet), SEPARATE from any response handler. To check: grep the CMD's constant/id across the whole source tree (every reference site, not just the file where the existing procedure cites it) and classify each site as outgoing (build/serialize/send) or incoming (parse/dispatch) — the send/receive file or class naming is project-specific, so derive it from ARCHITECTURE.md or the cite layout, never assume a fixed filename. If an outgoing call site has no corresponding procedure, flag `⚠ MISSING-SENDER — <CMD> sent at <file:line> but no sender procedure`. Symmetrically, a `S2C`/`BOTH` CMD whose response is consumed but has no `response_handler` → `⚠ MISSING-RECEIVER`. Exception: CMDs with `wiring: DEAD` are expected to lack BOTH sides (0 live channel) — do NOT flag those, and do NOT fabricate a procedure to silence the flag; the absence is the documented truth. A `DEAD` CMD must NOT appear as a live sender/receiver in any procedure → if one does, flag `✗ DEAD-CMD-USED — <CMD>`.
- Output: a flag list only (no rewrite). Main agent applies fixes, re-renders flows.yaml, and re-runs C if any 🔴 flag remained. Genuinely-absent logic (dormant/uncertain) stays marked `[⚠ UNCERTAIN]` — do not fabricate to silence a flag.

**Human review gate**: Print "Step 5 flows.yaml xong tại `<path>` (completeness check: <N flags resolved / M open>). Reply `ok` để tiếp Step 6 (ui.yaml)." Wait.

## IMPORTANT — Reconcile flow với protocol liveness

Chỉ tạo procedure client-sender (trigger_handler/preparation gửi 1 CMD) cho CMD mà `protocol.yaml` đánh `wiring: C2S`/`BOTH` (có send-site thật). KHÔNG tạo client-sender cho CMD `wiring: S2C` (client chỉ nhận → chỉ có `response_handler`) hoặc `wiring: DEAD` (0 kênh sống → KHÔNG tạo procedure nào). `reads`/`writes` chỉ trỏ entity đọc-xác-minh-được trong source, không bịa. (Xem `references/lessons-learned.md` Case 8.)

## Output contract (YAML)

Emit `<feature>/flows.yaml` per `templates/flows.template.yaml` + `schemas/flows.schema.json`. Hard rules:
- `procedures[]` present (đơn vị duy nhất).
- Mỗi element có `id` ổn định + `cite: "file:line"` (relative to client_path/server_path). **Mỗi step có cite riêng** — không gộp nhiều step vào 1 cite.
- CHỈ các ô trong schema — thêm ô lạ = verifier L1 fail.
- KHÔNG bỏ ô `required` (`owner`/`driver`; procedure cần `steps` HOẶC `branches`; `cmd` số ít). Rớt = orphan.
- `reads[]`/`writes[]` phải là entity id có trong `entities.yaml` (verifier L2 resolve). KHÔNG bịa. `cmd` (procedure) phải resolve sang `protocol.yaml`.
- `branches[].case` = tên outcome (SUCCESS / ERROR_CODE / ...); UI step (06) sẽ neo `recv:CMD case:<case>` về đây.
- KHÔNG bịa id/field không có trong source → đánh `[⚠ UNCERTAIN]` trong `cite`, không tự fill.
- KHÔNG markdown table cho doc này.
- Mọi side-output bắn CMD/call sang **range feature khác** (fan-out, vd post-login → PLAYER/FEATURE/EVENT/BOARD/PAYMENT) → liệt kê từng cái vào `cross_feature[]` `{call, target, cite}`. CẤM gói thành prose trong `side_effect` (vd 'broadcast to all modules').
