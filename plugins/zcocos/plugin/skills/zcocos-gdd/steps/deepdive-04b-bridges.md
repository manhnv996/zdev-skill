# Deep-dive Step 4b — Generate bridges.yaml

Dispatch **1 Explore subagent** (client-only; native bridges live in client JS plugin wrappers):

- **Subagent — client native bridges** (`<client_path>`, feature's CMD range `<lo>–<hi>`):
  - Input context: ENGINE.md (section 1.3 native bridge inventory) + ARCHITECTURE.md + PROJECT.md + `protocol.yaml` + `entities.yaml` (just written).
  - Discover native plugin / 3rd-party SDK bridges invoked by flows in this CMD range. Scope strictly bridge contracts — NOT internal classes (already in `entities.yaml`).
    - **Provider entries** — each distinct native module / SDK provider (e.g. IAP billing, social login, analytics, attribution, push notifications, or any custom JSB module) touched by ≥ 1 CMD in range.
    - **Invoke API** (JS → native): method names called on the plugin instance object (`callStringFuncWithParam("<func>")`, `setListener`, JSB-bound method names), parameters, `returns_via: "callback" | "sync"`.
    - **Callback shape** (native → JS): methods declared on `fr.<namespace>` that the native layer invokes back into JS. Separate `on_success` / `on_failure` fields when provider distinguishes; merge into a single error shape otherwise. Capture `user_cancelled` only when provider exposes a dedicated flag.
    - **Lifecycle**: when invoked (which UI trigger / flow step), when callback fires (sync vs async, single-shot vs streamed), thread/timing notes if observable.
    - **Platform**: `android` / `ios` / `both` / `web` — deduced from JSB binding file location, `cc.sys.os` branches around the call site, or platform-prefixed plugin filenames.
    - **Plugin path** + `loadPlugin("<NativeName>")` cite — `path:line` of the JS wrapper file and the native module name string passed to the loader.
  - For each bridge: name, **note** (1-2 câu: bridge này làm gì, ai gọi, dùng trong flow nào — porter cần context này), platform, invoke API list, callback shape, lifecycle notes, CMDs in range that drive it (R = subscribes to callback, W = invokes API, RW = both).
  - Cross-feature bridges (declared elsewhere but invoked here) → mark `⚠ cross-feature — owner: <feature>` and stop. Do not redocument.
  - Mark `[⚠ UNCERTAIN]` per field when callback shape is suspected but not pinned (heuristic naming match without usage-site param confirmation).

Main agent renders `templates/bridges.template.yaml` → write `<output_dir>/<feature>/bridges.yaml`.

No verify subagent. bridges derives from protocol.yaml (already verified) + ENGINE.md section 1.3 (already verified at overview) + direct source reads; trust upstream.

**Human review gate**: Print "Step 4b bridges.yaml xong tại `<path>`. Reply `ok` để tiếp Step 5 (flows.yaml)." Wait.

## Output contract (YAML)

Emit `<feature>/bridges.yaml` per `templates/bridges.template.yaml` schema. Hard rules:
- Mỗi element có `id` ổn định + `cite: "file:line"` (file relative to client_path/server_path).
- CHỈ các ô trong template — thêm ô lạ = verifier L1 fail.
- KHÔNG bỏ ô `required` (đặc biệt `owner`/`driver` ở ui/flows) — rớt = orphan.
- KHÔNG bịa id/field không có trong source → đánh `[⚠ UNCERTAIN]` trong `cite` nếu chưa chắc, không tự fill.
- KHÔNG markdown table cho doc này nữa.
- Field porter-critical có slot riêng — điền đủ: `platform` (android|ios|both|web), `lifecycle` (sync/async, single-shot/streamed, khi invoke/callback), `purpose` (1 dòng) ở bridge; `returns_via` (callback|sync) ở mỗi `invoke`. Không detect được platform → `[⚠ UNCERTAIN]`, không đoán bừa.
