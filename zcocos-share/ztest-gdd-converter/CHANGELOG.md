# Changelog — ztest-gdd-converter

Current version: see `VERSION`.

## v2.4.4

- **Refs Popup + State scoping.** `PROMPT_ASSEMBLE_GDD.md` Rule 7: Refs bullet now requires a `(Popup: X. State: Y)` suffix mapping to the Popups + State Matrix tables; Algorithm step 3c strengthened. Without it the BE parser falls back to full `featureData` → ambiguous scope → "missing popups/states" warnings.

## v2.4.3

- **Enum completeness + entity identification.** `PROMPT_EXTRACT_REQS.md` adds Rule H (enum values MUST list all possible values, no ellipsis) and Rule I (multi-entity scenarios MUST have identification fields). Per-scenario checklist in `PROMPT_ASSEMBLE_GDD.md` updated with enum + entity checks.

## v2.4.2

- **Component name grounding + self-containedness hardening.** `PROMPT_MAP_UI_COMPONENTS.md`: component `name` MUST be `_meta.cocosClass` from `.json` files, not derived from filename. `PROMPT_EXTRACT_REQS.md` adds Rule E (output/result fields in Data Model), F (self-containedness — LLM sees only 1 H2), G (edge-case coverage: tie/error/zero states). `PROMPT_ASSEMBLE_GDD.md`: Refs names MUST match `> UI folder` component names exactly.

## v2.4.1

- Component name fix: `PROMPT_MAP_UI_COMPONENTS.md` requires reading `_meta.cocosClass` from `.json` files, with an explicit filename→cocosClass example table.

## v2.4.0

- **BREAKING: scenario-based template.** The BE 0.44.21+ readiness LLM scores each H2 in isolation via `getFeatureSectionText()`, so flat `## Scope` / `## Requirements` / `## Data Model` sections fail readiness. Output now follows `examples/feature-template-game.md` — scenario H2s come FIRST (each self-contained with `### Requirements`, `### Data Model`, `### Out of scope`), shared spec sections (Popups, State Matrix, etc.) go at the END; the BE classifier tags spec H2s `featureRole='spec'` to skip them. Step 1 splits into scenarios; Step 2 extracts REQs per-scenario with anti-duplication; Step 5 outputs scope-tagged Test Suggestions.

## v2.3.1

- `## Gameplay Commands` is now explicitly scoped to the `socket_test` runner ONLY. The block header carries a `runner: socket_test ONLY — DO NOT emit to Poco/UI batch` callout so the UI generator skips it. Zero `API Negative` TCs in the Auto UI batch.

## v2.3.0

- Adds **Excl-E** (server-side API negative paths) to the banned-topic list. Server reject codes (`ACTION_INVALID`, `COMING_SOON`, `ERR_*`, `NOT_ENOUGH_*`) belong in the `socket_test` / `api_test` suite, not the Poco/UI runner. Route them to `## Notes` unless there is a UI-observable consequence (toast, disabled button) — then rewrite as a UI assertion.
- Touched: `PROMPT_EXTRACT_REQS.md` §2b, `PROMPT_EXTRACT_PARSER_SECTIONS.md` §3b, `PROMPT_ASSEMBLE_GDD.md` §6b.

## v2.2.0

- Cuts TC-garbage at the source. Adds the 4 banned-topic categories (Excl-A animation/broadcast/spine/particle, Excl-B disconnect/app-lifecycle, Excl-C time/wait-for-trigger, Excl-D config-only verification) enforced in `PROMPT_EXTRACT_REQS.md` §2b and `PROMPT_EXTRACT_PARSER_SECTIONS.md` §3b, with routed bullets consolidated into a single `## Notes` section by Step 6.

## v2.1.0

- Adds §13b self-rubric — Step 6 estimates readiness against the BE 3-category rubric (`featureScopeAndGrounding` 40, `requirements` 35, `dataModelAndExcludes` 25) BEFORE writing, and prepends a `READINESS_RISK:` blockquote when the estimated score is < 80.
- Step 1 rejects state-constant slugs (`locked-state`, `not-show`, etc.) that should merge into a parent feature.
- Step 2 enforces a hard floor of 8 REQs and marks under-specified features with `expectedReadiness: "insufficient"`.

## v2.0.0

- Template adds four human-only sections: `## Source of Truth` (provenance table), `## Suite Flow` (canonical TC chain on a clean account), `## Notes` (gotchas + version differences), `## Open Questions` (unresolved design gaps).
- None are parsed into `featureData`; the BE classifier (0.44.11+) tags them `featureRole='spec'` so the per-row Gen TC button is hidden. Emit them when the source GDD provides the material; omit when it doesn't — never invent.
- Repositions `## Source of Truth` BEFORE `## Scope` so reviewers see provenance first.

## v1.2.0

- Optional `## Gameplay Commands` section for API negative tests.

## v1.1.0

- Pipeline grows to 6 steps (Step 5 = `PROMPT_EXTRACT_PARSER_SECTIONS.md`). Assembled output appends `## Popups`, `## State Matrix`, `## Test Suggestions`, and optional `## UI States` / `## Config Reference` / `## Cheat Codes` so the BE parser can populate `featureData` and the doc-level **Generate Game UI TCs** button works end-to-end.

## v1.0.0

- Initial pipeline: split monolithic GDD into N per-feature ZTest-ready files that pass the readiness LLM.
