# {{FEATURE_ID}} — {{FEATURE_NAME}}

## Mô tả tổng quan

{{1-3 paragraph mô tả mục đích + phương thức + scope của feature, cite PROJECT.md row}}

## Range owned

| Field | Value |
|---|---|
| CMD range | `{{lo}}–{{hi}}` |
| Client root | `{{client_path}}` |
| Server root | `{{server_path}}` |
| PROJECT.md row | [{{feature_name}}](../PROJECT.md#{{anchor}}) |

## Index — files in this folder

| File | Audience | Nội dung |
|---|---|---|
| [`README.md`](./README.md) (file này) | All | Overview + range + index + stats |
| [`protocol.yaml`](./protocol.yaml) | Backend + Frontend + AI port | Per-CMD section (wiring, controller, multi-packet, payload schemas, note, cite-audit status) |
| [`entities.yaml`](./entities.yaml) | Backend + AI port | Per-entity schema (fields, types, persistence, R/W by CMD) |
| [`bridges.yaml`](./bridges.yaml) | Frontend + AI port | Per-bridge contract (invoke API, callback shape, lifecycle, platform) for native plugins / 3rd-party SDKs |
| [`flows.yaml`](./flows.yaml) | Backend + Frontend + AI port | `procedures[]` (named algorithm: `cmd` + `steps[]` LINEAR hoặc `branches[]` mỗi outcome 1 `case`, per-step cite + reads/writes) |
| [`ui.yaml`](./ui.yaml) | Frontend + Product + AI port | Per-UI-surface `elements` (widgets), `states` (display variants), `reactions` (trigger→effect: emit/to_state/local/animate) |
| [`usecases.yaml`](./usecases.yaml) | Product, design, QA, AI port | Diagram-first: top-level use-case diagram + per-UC sequence diagrams (main + 1 per error/alternate branch). 5-dim coverage report at bottom. |

## Stats

### CMD wiring (from `protocol.yaml`)

| Metric | Count |
|---|---|
| CMDs in range | {{total}} |
| C2S / S2C / BOTH | {{c2s}} / {{s2c}} / {{both}} |
| DEAD (0 kênh sống — cần điều tra) | {{dead}} |
| ✗ cite-audit issues (FABRICATED / WIRING-MISMATCH / DROPPED-FIELD / THIN-NOTE) | {{audit_issues}} |

### Artifact sizes

| Artifact | Count |
|---|---|
| Entities (`entities.yaml`) | {{entities_total}} |
| Native bridges (`bridges.yaml`) | {{bridges_total}} |
| Procedures (`flows.yaml`) | {{procedures_total}} |
| Branched procedures (`flows.yaml`) | {{branched_procedures_total}} |
| UI surfaces (`ui.yaml`) | {{ui_surfaces_total}} |
| Use cases (`usecases.yaml`) | {{ucs_total}} |

### Use-case coverage (from `usecases.yaml` coverage report)

| Dimension | Hit / Total | Missing |
|---|---|---|
| CMDs | {{cmd_hit}}/{{cmd_total}} | {{cmd_missing}} |
| Entities | {{ent_hit}}/{{ent_total}} | {{ent_missing}} |
| UI surfaces | {{ui_hit}}/{{ui_total}} | {{ui_missing}} |
| Scenarios (entry-point flows) | {{scn_hit}}/{{scn_total}} | {{scn_missing}} |
| Outcome branches (procedures with branches) | {{eb_hit}}/{{eb_total}} | {{eb_missing}} |

> Numbers from `verify_gdd.py --coverage`. **Scenarios** = entry-point flows (trigger_handler/retry_timeout) with a UC — should be 100%. **Outcome branches** = procedures carrying `branches[]` referenced by a UC — < 100% acceptable (human adjudicates). Also report **scenario count = {{ucs_total}} UC + {{alt_total}} alt_flows = {{scenario_total}}**.

### Flow extraction coverage (anti-thinning — NOT self-referential)

Detects under-extraction in `flows.yaml`. Measured against `protocol.yaml` / `entities.yaml`, not against the flows' own reduced set.

| Dimension | Hit / Total | Missing |
|---|---|---|
| CMDs covered by a procedure | {{flow_cmd_hit}}/{{flow_cmd_total}} | {{flow_cmd_missing}} |
| Entities referenced in flow `reads`/`writes` | {{flow_ent_hit}}/{{flow_ent_total}} | {{flow_ent_missing}} |

> Stats sinh tự động khi main agent finalize artifacts. `Mismatch > 0`, any coverage `Missing > 0`, or any unresolved completeness flag (Step 5 Subagent C) → human reviewer adjudicate. A CMD with no flow, or an entity never read/written by any flow, is a likely **dropped-logic** signal — investigate before port.

## Porter punch-list — known risks / open issues

Synthesized from `⚠` markers across upstream docs (`protocol.yaml`, `entities.yaml`, `bridges.yaml`, `flows.yaml`, `ui.yaml`, `usecases.yaml`). README is the **only** place these are collected — each ⚠ is already documented in its native doc; this table is the single actionable list a porter needs to walk before going live.

**Severity legend**:
- 🔴 **must-resolve** — silent failure, latent bug, missing contract that the port cannot infer from current docs.
- 🟡 **decide-during-port** — stub / dormant / cross-CMD / asymmetric path that requires an explicit decision (port, drop, replace).
- 🟢 **track / re-verify** — framework-opaque, UNCERTAIN-pending-test, or "out-of-scope but adjacent" item that ports forward but should be re-verified on the new stack.

| # | Risk | Severity | First-flagged in | Notes |
|---|---|---|---|---|
| 1 | {{1-line risk}} | 🔴 / 🟡 / 🟢 | `<file>` (path:line if applicable) | {{why it matters; what decision a porter must make}} |
| ... | ... | ... | ... | ... |

> **How to populate**: when finalizing this README, scan every upstream doc for `⚠ UNCERTAIN` / `DEAD` / `✗ FABRICATED` / `✗ WIRING-MISMATCH` / `⚠ DROPPED-FIELD` / `⚠ THIN-NOTE` / `⚠ FRAMEWORK` / `⚠ stub` / `[⚠ NOT IN DOC]` / `(asymmetric ...)` / `silent return` / `silent failure` and similar gap markers. Each match becomes a row. Group adjacent occurrences of the same issue into one row with multiple cites. Do NOT invent risks — every row must trace to a literal `⚠` or explicit gap callout in upstream.

## Source-of-truth matrix

| Concern | SoT | Reference |
|---|---|---|
| Wire protocol (CMD + payload) | Cross-check 2 phía | `protocol.yaml` (verify status badge) |
| Persisted / in-memory data shapes | Cross-check 2 phía | `entities.yaml` |
| Game rules, validation, scoring | Server | `flows.yaml` (server request handlers + event handlers) |
| Economy / pricing constants | Server | `flows.yaml` |
| UI flow / animations / sounds | Client | `flows.yaml` (client trigger + response handlers) |
| UI surfaces / elements / states / reactions | Client | `ui.yaml` |
| Use-case flow | Cross-derived | `usecases.yaml` |

## Trạng thái port

{{(chưa port) | (đã document, chưa port) | (đã port)}} — last updated {{DATE}}.
