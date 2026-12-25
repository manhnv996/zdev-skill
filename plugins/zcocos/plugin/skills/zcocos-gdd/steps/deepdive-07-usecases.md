# Deep-dive Step 7 — Generate usecases.yaml + coverage check

**Framing**: when porting from legacy source, design docs and test-cases are not trusted (drift / staleness). Diagrams reconstructed from current source ARE trustworthy and become the human-review surface. `usecases.yaml` is **diagram-first**: per-UC sequence diagrams covering happy path + every error/alternate branch are embedded directly in the yaml as mermaid literal-block strings inside `main_flow_diagram` and `alt_flows[].diagram`. Reviewer compares diagrams ↔ source (via upstream artifacts) to spot missing logic. No test-cases, no QC checklists — just diagrams + structured anchors.

Dispatch **1 Explore subagent**:

- **Subagent — use cases** (`<client_path>` + `<server_path>`, feature's CMD range `<lo>–<hi>`):
  - Input context: ENGINE.md + ARCHITECTURE.md + PROJECT.md + `protocol.yaml` + `entities.yaml` + `bridges.yaml` + `flows.yaml` + `ui.yaml` (just written).
  - Enumerate **use cases** = end-to-end actor-driven scenarios that may span 1..N CMDs. A scenario crosses a CMD boundary when a single user/system intent triggers a chain (e.g. one trigger fans out to a sequence of related CMDs in the feature's range).
  - For each use case:
    - `actor`: actors involved (Player / Admin / External Payment Service / Kafka Broker / Scheduler / ...).
    - `preconditions`: which entities from `entities.yaml` must be in which state before this UC executes. Goes into the `preconditions` field.
    - `postconditions`: entities written, events fired, UI surfaces reached from `ui.yaml`. Goes into the `postconditions` field.
    - `main_flow`: 1-line happy-path summary.
    - `main_flow_diagram`: 1 `sequenceDiagram` showing CMD round-trip(s) including multi-packet ordering / cross-CMD response chains. Written as a mermaid literal-block string inside the `main_flow_diagram` field.
    - `alt_flows`: 1 entry per outcome/case enumerated in `flows.yaml` `procedures[].branches[]` (mỗi `case` = 1 outcome: SUCCESS + mọi error/edge). Each entry carries its own `diagram` field (mermaid `sequenceDiagram`). Examples: duplicate transaction, signature fail, sandbox-in-production gate, cheat disabled gate, pack not found, multi-packet partial (success-only or fail-only), cross-CMD response timeout. Do NOT bundle multiple branches into a single diagram.
    - `linked`: list of anchor ids (CMD ids from `protocol.yaml`, entity ids from `entities.yaml`, flow procedure ids from `flows.yaml`, surface ids from `ui.yaml`) that this UC exercises.
  - Cross-feature use cases (UC drives into another feature's CMD range) → mark `⚠ cross-feature — owner: <feature>`, document trigger only, do not expand.

Main agent renders `templates/usecases.template.yaml` → write `<output_dir>/<feature>/usecases.yaml`.

No verify subagent. UCs derive from upstream (already grounded). Human review is the verification gate.

## Coverage check (set diff — 5 dimensions, human-adjudicated)

Run this before printing the Step 7 review gate. It is **not** machine-gated: the Step 10 verifier (`verify_gdd.py` without `--coverage`) never fails on coverage — gaps are surfaced to the human, who decides. Do NOT silently skip a gap to "pass".

**Where gaps go**: report every missing id in the Step 7 human-review gate print (below) AND carry it into the README porter punch-list at Step 8. Do NOT write `## Missing …` sections into any `.yaml` — those files are L1-schema-validated and prose sections corrupt them.

- **CMD coverage**: build set of CMD IDs from `protocol.yaml` (`commands[].id`). Build set of CMD IDs referenced anywhere in `usecases.yaml` text (including inside `main_flow_diagram`, `alt_flows[].diagram`, `linked`, and `main_flow` string values). Every CMD must appear in ≥ 1 UC. Missing → report in the review-gate print + README punch-list (per "Where gaps go" above).
- **Outcome coverage** (schema-matched to `flows.yaml` `procedures[].branches[]`): the unit is an **outcome-bearing flow** = any `procedures[]` entry that carries non-empty `branches[]`. Total = the set of their ids. Hit = ids referenced anywhere in `usecases.yaml` (`alt_flows[].desc` / `alt_flows[].diagram` / `linked`, or main text). Each outcome-bearing flow SHOULD be exercised by ≥ 1 `alt_flow` covering its error/edge `case`s. Missing entries are **review signals**, not hard failures — granular variants (e.g. per-provider Portal HTTP error, generic "other error") may legitimately share or skip a dedicated diagram; the human reviewer adjudicates which un-diagrammed outcomes matter (esp. silent/latent ones). Missing flow ids → report in the review-gate print + README punch-list. Outcomes are explicit in `branches[].case` — KHÔNG suy từ state-name heuristic. Reproduce all five dimensions mechanically with: `python scripts/verify_gdd.py <feature_dir> --coverage`.
- **Entity coverage**: build set of entity IDs from `entities.yaml` (`entities[].id`). Build set of entities referenced anywhere in `usecases.yaml` (`preconditions`, `postconditions`, `linked`, `main_flow_diagram`, `alt_flows[].diagram`, or other string values). Every entity must appear in ≥ 1 UC. Missing → report in the review-gate print + README punch-list.
- **UI-surface coverage**: build set of surface IDs from `ui.yaml` (`surfaces[].id`). Build set of surfaces referenced anywhere in `usecases.yaml`. Every surface must appear in ≥ 1 UC. Missing → report in the review-gate print + README punch-list.
- **Scenario coverage** (catches missing UCs the CMD/entity dims can't): unit = **entry-point flow** = a `flows.yaml` `procedures[]` entry of `kind: trigger_handler` or `kind: retry_timeout` (an actor/system-initiated scenario). Total = their ids; hit = ids referenced anywhere in `usecases.yaml` (`main_flow` / `linked` / `alt_flows[].desc`). Every entry-point flow must map to ≥ 1 UC. **Why this dim exists**: a scenario that reuses already-covered CMDs/entities (e.g. boot auto-relogin, in-game reconnect — both replay CMD.0/CMD.1 already covered by the happy-path login UC) is INVISIBLE to CMD/entity/UI coverage; without this dim it silently has no UC. Deduped variants (e.g. per-provider social logins folded into one login UC) are covered by referencing their flow ids in that UC's `linked`. Missing → report in the review-gate print + README punch-list.
- Coverage gaps are generation failures, not source-of-truth failures — human reviewer adjudicates. Skill does NOT silently skip.

**Human review gate**: Print "Step 7 usecases.yaml xong tại `<path>`. Coverage (run `verify_gdd.py <dir> --coverage`): CMD <h>/<t>, entities <h>/<t>, UI surfaces <h>/<t>, scenarios <h>/<t>, error-branches <h>/<t>. Reply `ok` để tiếp Step 8 (README.md)." Wait.

## Output contract (YAML)

Emit `<feature>/usecases.yaml` per `templates/usecases.template.yaml` schema. Hard rules:
- Mỗi element có `id` ổn định + `cite: "file:line"` (file relative to client_path/server_path).
- CHỈ các ô trong template — thêm ô lạ = verifier L1 fail.
- KHÔNG bỏ ô `required` (`id`, `actor`, `main_flow`, `cite` cho UC; `id`, `kind`, `cite` cho alt_flows item).
- KHÔNG bịa id/field không có trong source → đánh `[⚠ UNCERTAIN]` trong `cite` nếu chưa chắc, không tự fill.
- KHÔNG markdown table cho doc này.
- Diagrams go INSIDE yaml string fields (`main_flow_diagram` / `alt_flows[].diagram`) as mermaid `sequenceDiagram` literal-block strings — NOT as separate markdown files or top-level flowchart blocks.
