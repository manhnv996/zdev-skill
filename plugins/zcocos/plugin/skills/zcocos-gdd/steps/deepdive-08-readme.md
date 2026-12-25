# Deep-dive Step 8 — Generate README.md

Render `templates/readme.template.md` — entry / index only:

- Feature summary (1–3 paragraphs), cite PROJECT.md row.
- Range owned table.
- Index linking to `protocol.yaml` + `entities.yaml` + `bridges.yaml` + `flows.yaml` + `ui.yaml` + `usecases.yaml` (in generation order).
- **CMD wiring stats** (from `protocol.yaml`): total + breakdown theo `wiring` (`C2S` / `S2C` / `BOTH` / `DEAD`); cite-audit status từ Step 3 (`✓ CITE-OK` / `✗ FABRICATED|ORDER|WIRING-MISMATCH` / `⚠ DROPPED-FIELD|THIN-NOTE`). `DEAD` count = số CMD cần điều tra (0 kênh sống).
- **Artifact sizes**: entity count (`entities.yaml`), procedure count + branched-procedure count (`flows.yaml`), UI-surface count (`ui.yaml`), UC count (`usecases.yaml`).
- **Use-case coverage** — 5 dimensions × (hit / total), computed by `python scripts/verify_gdd.py <dir> --coverage` (do NOT hand-count): CMDs, entities, UI surfaces, **scenarios**, and **outcome branches**.
  - **scenarios** unit = entry-point flow (`procedures[]` of `kind: trigger_handler`/`retry_timeout`) referenced in `usecases.yaml`. Should be 100% — a missing one means a real actor/system scenario has no UC (e.g. boot auto-relogin, reconnect).
  - **outcome branches** unit = procedure carrying `branches[]`. < 100% is normal (granular variants need not all be diagrammed — note it, don't fudge).
  Also report the **scenario count** = UCs + total `alt_flows` (the "16-cases"-style figure), since top-level UC count alone undersells coverage.
- **Flow extraction coverage** (anti-thinning — measured against `protocol.yaml` + `entities.yaml`, NOT self-referential): 2 dimensions × (hit / total / missing):
  1. CMDs covered = CMDs in `protocol.yaml` that appear as some procedure `cmd`. Missing = `⚠ UNCOVERED-CMD`.
  2. Entities referenced = entity ids in `entities.yaml` that appear in some flow `reads`/`writes` (incl. steps). Missing = entity never touched by any flow → likely dropped flow→entity link.
  A non-empty Missing here, or any open completeness flag from Step 5 Subagent C, is a dropped-logic signal — surface it in the punch-list, do not silently report 100%.
- **Porter punch-list** — synthesize every `⚠` marker from all 5 upstream docs into one actionable table. Procedure:
  1. Grep all upstream docs (`protocol.yaml`, `entities.yaml`, `bridges.yaml`, `flows.yaml`, `ui.yaml`, `usecases.yaml`) for `⚠` plus the literal patterns `UNCERTAIN`, `DEAD`, `FABRICATED`, `WIRING-MISMATCH`, `DROPPED-FIELD`, `THIN-NOTE`, `FRAMEWORK`, `stub`, `asymmetric`, `silent return`, `not located`, `NOT IN DOC`.
  2. Cluster adjacent occurrences of the same underlying issue into a single row.
  3. Assign severity per template legend: 🔴 must-resolve (silent failure / latent bug / missing contract), 🟡 decide-during-port (stub / dormant / cross-CMD / asymmetric path), 🟢 track / re-verify (framework-opaque / out-of-scope-adjacent).
  4. For each row record: short risk description, severity, first-flagged doc + path:line, porter notes (what decision is required).
  5. Do NOT invent risks — every row must trace to a literal upstream ⚠ or gap callout. Empty punch-list is acceptable if no markers exist.
- Source-of-truth matrix (concise — server for rules, cross-check for wire, client for UI).

Write to `<output_dir>/<feature>/README.md`.
