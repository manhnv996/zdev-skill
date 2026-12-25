---
name: ztest-gdd-converter
description: "Convert a monolithic Game Design Document into N per-feature GDD files that pass ZTest's readiness check (>=80, ready), populate the parser's featureData (Popups / State Matrix / Test Suggestions) so the doc-level Generate Game UI TCs button works end-to-end. v2.4 BREAKING: scenario-based template matching feature-template-game.md (BE 0.44.21+). Each scenario H2 is self-contained with Requirements/Data Model/Out of Scope — the BE readiness LLM scores each H2 in isolation. Shared spec sections at end. v2.3 adds Excl-E. v2.3.1 hardens Gameplay Commands runner scoping."
stack: Markdown + Claude Code
protocol: http
outputPrefix: gdd-
version: 2.4.4
---

# ztest-gdd-converter

Convert a single monolithic GDD (e.g. `GDD_M3World.md`, design narrative, layered tables, no `REQ-XX`) into **N per-feature ZTest-ready files** that:

1. Pass the readiness LLM (`featureScopeAndGrounding` / `requirements` / `dataModelAndExcludes`) with score ≥80.
2. Populate the parser's `featureData` (`expectedPopups`, `stateMatrix`, `testSuggestions`, `uiStates`, `configReference`, `cheatCodes`) so the FE `+ Gen TC` button per H2 works on the button-flow path, not just chat-agent.

## History

Full version history lives in `CHANGELOG.md`. In brief: v1.0 emitted the narrative half; v1.1 added Step 5 (parser sections grounded against `_mapping.json` + cheat catalog); v1.2 added `## Gameplay Commands` for API negative tests; v2.0 added the four human-only sections; v2.1 added the §13b self-rubric + 8-REQ floor; v2.2 added the Excl-A..D banned-topic categories; v2.3 added Excl-E (server-side API negative paths); v2.3.1 scoped `## Gameplay Commands` to the `socket_test` runner only; v2.4 switched to the scenario-based template (each scenario H2 self-contained, scored in isolation by the BE 0.44.21+ readiness LLM), refined through v2.4.4 (component-name grounding, enum/entity completeness, Refs Popup+State scoping).

## When to invoke

- Dev/QC drops a monolithic design doc (one file = whole game) into the project repo and wants to upload it to ZTest.
- The doc has no `REQ-XX` lines, no `# Game Feature: <slug>` heading, no per-feature `## Scope`/`## UI Components` sections, OR exceeds 15,000 chars per feature slice.
- ZTest readiness assessment on the raw doc returns `insufficient`/`assessment_failed` (see `feature-readiness-check.md`).

## Triggers

- "convert monolithic gdd to ztest"
- "split gdd into ztest features"
- "convert design doc to ztest gdd"
- "extract REQ from gdd"
- "tạo gdd ztest từ design doc"
- "convert gdd"

## Prerequisites

Before running this skill, the dev repo MUST contain:

1. The monolithic source GDD as a markdown file (`docs/source/<game>-gdd.md` or similar). If the original is `.docx`/`.pdf`, convert to markdown first (e.g. `pandoc input.docx -o input.md`).
2. **Required for the v1.1 button-flow path** — the game repo's `ui-nodes/_mapping.json` (e.g. `test-ui-game-pusoydn-th/ui-nodes/_mapping.json`). Passed to Step 5 as `mappingJsonPath` so Popups extraction can ground against real Cocos class names. Without it Step 5 emits `## Popups` with a placeholder + TODO, and the resulting upload 400s on `+ Gen TC` until hand-filled.
3. **Recommended** — a populated `ui-nodes/<slug>/` folder for each feature slug (output of `scripts/dump-ui-nodes.js` from the test repo). Without it the `## UI Components` section MUST be hand-filled by the dev.
4. **Recommended for the v1.1 button-flow path** — a cheat catalog source. Either:
   - JSON snapshot of `api_specs WHERE code LIKE 'CHEAT_%'` for the target project (export from BE before running the skill), OR
   - A markdown reference doc listing CMD codes (e.g. excerpt of `pusoy-sub-th-server/.../CmdDefine.java`).
   Passed to Step 5 as `cheatCatalogPath`. Without it State Matrix `cmd` column reads generic descriptors and `## Cheat Codes` section is omitted.
5. **Optional (recommended for v1.2 negative-test path)** — API spec source. Either:
   - A separate API spec markdown (e.g. `api-piggy-bank.md` next to the GDD), OR
   - A CMD list embedded inside the monolithic GDD (Step 5 will scan for it).
   Passed as `apiSpecPath`. Without it Step 5 falls back to inferring gameplay CMDs from REQ statements — works but coverage is lower and CMD codes may be `<TBD>` until the dev resolves them manually.
6. **Optional** — server-side source code or constants (e.g. `pusoy-sub-th-server/src/domain/features/<feature>/`) for grounding requirements against real handlers + config. The skill works without it but REQ coverage drops.

## Output contract

The skill emits **N markdown files** under an output directory the caller chooses (default `docs/ztest-gdd/`), one per feature. Each file follows `examples/feature-template-game.md`:

### Structure (v2.4 scenario-based)

1. `# Game Feature: <slug>` (H1) — must match a folder under `ui-nodes/`
2. `## Feature Summary` — condensed spec (spec row, skipped by readiness)
3. `## <folder> — <scenario 1>` — self-contained scenario H2 (scored by readiness LLM in isolation)
   - `> UI folder:` blockquote with component names
   - Body text + authoring bullets (Trigger, Visual, Interaction, Refs)
   - `### Requirements` (3–8 atomic REQ-XX)
   - `### Data Model / Game State` (fields from REQ predicates)
   - `### Out of scope` (≥ 3 non-goals, cross-ref sibling scenarios)
4. `## <folder> — <scenario N>` ... (repeat for each scenario)
5. `## Popups` — REQUIRED, from `_mapping.json` (spec row)
6. `## State Matrix` — REQUIRED (spec row)
7. `## Test Suggestions` — scope-tagged (spec row)
8. Shared spec sections: Suite Flow, UI States, Config Reference, Cheat Codes, Gameplay Commands, Notes, Open Questions, Authoring checklist (all spec rows — skipped by readiness)

**Critical rule:** Scenarios FIRST, spec sections LAST. All spec H2s are auto-tagged `featureRole='spec'` by BE classifier → readiness LLM skips them. All other H2s are `scenario` → readiness LLM scores each in isolation. Each scenario MUST contain all 4 sub-blocks because the LLM does NOT see sibling H2s.

### Readiness LLM contract (per-scenario)

| Requirement | Rule | Backend enforcement |
|---|---|---|
| H1 heading | `# Game Feature: <slug>` where slug is `^[a-z0-9-]+$` | `gdd-feature.service.ts:30` — without this the doc parses as `featureType=OTHER`, not `GAME_UI` |
| `## Scope` section | Maps to a real folder under `ui-nodes/<slug>/` | Readiness `featureScopeAndGrounding` category (weight 40) |
| `## UI Components` section | Lists nodes by **exact file name** (no inventions) — verifiable against `ui-nodes/<folder>/*.json` | Coercer rejects fabricated nodes with `EVIDENCE_NODE_NOT_FOUND` |
| `## Requirements` section | Atomic `REQ-NN` lines matching `/REQ-\d+/`. One observable statement per REQ. | Coercer rejects fabricated REQ-IDs with `EVIDENCE_REQ_NOT_IN_GDD` — IDs MUST appear verbatim |
| `## Data Model / Game State` section | Server-authoritative fields with type + source | Readiness `dataModelAndExcludes` (weight 25) |
| `## Out of Scope` section | ≥3 explicit non-goals | Same category |

Target readiness score: ≥80 (`ready`) per feature.

### Parser contract (button-flow half — NEW in v1.1)

These sections are extracted by `parseGameFeatureSection` ([`src/modules/gdd/services/game-spec-parser.util.ts`](../../src/modules/gdd/services/game-spec-parser.util.ts)) into `featureData`. The FE `+ Gen TC` button on each feature H2 row depends on at least `## Popups` being non-empty.

| Section | Required? | featureData field | Source in Step 5 |
|---|---|---|---|
| `## Popups` | **REQUIRED** | `expectedPopups[]` — BE 400 when empty | `_mapping.json` filtered by folder |
| `## State Matrix` | recommended | `stateMatrix[]` | REQ predicates + cheat catalog |
| `## Test Suggestions` | recommended | `testSuggestions[]` | Grouped REQs (one bullet per state-transition) |
| `## UI States` | optional | `uiStates[]` | State Matrix re-emitted with `<slug>.<state>` tags |
| `## Config Reference` | optional | `configReference[]` | Data Model fields whose source = JSON config |
| `## Cheat Codes` | optional | `cheatCodes[]` | Cheat catalog filtered by State Matrix usage |
| `## Gameplay Commands` (v1.2) | optional | `gameplayCommands[]` | API spec parsing or REQ inference; enables API negative tests |

Size cap: ≤ 15,000 chars per feature slice (`READINESS_MAX_EXTRACTED_TEXT_CHARS` cap; tail silently truncated above).

## Reference files

Load these before generating. They are the source-of-truth for the pipeline:

| File | Purpose |
|---|---|
| `PROMPT_SPLIT_FEATURES.md` | Step 1 — slice the monolithic doc into N feature scopes, then split each into scenarios |
| `PROMPT_EXTRACT_REQS.md` | Step 2 — turn design narrative into atomic `REQ-NN` lines per scenario with anti-duplication rules |
| `PROMPT_MAP_UI_COMPONENTS.md` | Step 3 — resolve design layer names against real `ui-nodes/<folder>/*.json` |
| `PROMPT_EXTRACT_PARSER_SECTIONS.md` | Step 5 — emit Popups + State Matrix + scope-tagged Test Suggestions + optional tables, grounded against `_mapping.json` + cheat catalog |
| `PROMPT_ASSEMBLE_GDD.md` | Step 6 — compose final per-feature markdown per the scenario-based template |
| `examples/input-monolithic-sample.md` | Before-shot — trimmed fragment of a real monolithic GDD |
| `examples/output-feature-sample.md` | After-shot — what one feature file looks like after conversion |
| `examples/feature-template-game.md` | **Authoritative template (BE 0.44.21+)** — Step 6 output MUST follow this structure exactly |

## Workflow (run in order)

The pipeline is **6 sequential prompts** (was 4 in v1.0; v1.1 inserts Steps 4–5 between Map UI Components and Assemble — old Step 4 is now Step 6). Do NOT skip a step — each one produces input the next one needs.

### Step 1 — Split features

1. Load the monolithic source GDD as input.
2. Apply `PROMPT_SPLIT_FEATURES.md` rules.
3. Emit a JSON array of feature plans: `[{slug, displayName, sourceLineRange, designSummary, expectedSize}]`.
4. Save as `<output>/_plan.json`.

### Step 2 — Extract REQs

For each feature in `_plan.json`:

1. Slice the source GDD to the lines in `sourceLineRange`.
2. Apply `PROMPT_EXTRACT_REQS.md` rules.
3. Emit `{slug, requirements: [{id: "REQ-01", statement: "..."}, ...]}`.
4. Append to `<output>/_requirements.json`.

### Step 3 — Map UI components

For each feature:

1. If `ui-nodes/<slug>/` exists, list every `.json` filename without extension as the candidate set.
2. Apply `PROMPT_MAP_UI_COMPONENTS.md` rules.
3. Emit `{slug, components: [{name: "PiggyBankPopup", source: "ui-nodes/piggy-bank/PiggyBankPopup.json"}, ...]}`.
4. If `ui-nodes/<slug>/` is missing → emit `{slug, components: [], todo: "dump ui-nodes first"}` and warn the user.

### Step 4 — Load grounding inputs (NEW v1.1)

Resolve and load the two new prerequisites Step 5 needs:

1. `mappingJsonPath` → parse the game repo's `ui-nodes/_mapping.json`. Build an in-memory index `{folder → [{cocosClass, parentScene, popup, description}]}`. If file missing → emit a single global todo and continue (Step 5 will mark each feature's Popups as TODO).
2. `cheatCatalogPath` → load either the JSON snapshot OR the markdown reference doc. Normalise to a list `[{code, schemaName, purpose, exampleArgs}]`. If file missing → continue without; Step 5 will fall back to generic descriptors.

No file emitted in this step — it's a load-and-index pass.

### Step 5 — Extract parser sections (NEW v1.1)

For each feature in `_plan.json`:

1. Apply `PROMPT_EXTRACT_PARSER_SECTIONS.md` rules using outputs from Steps 2 + 3 + 4.
2. Emit `{slug, popups, stateMatrix, testSuggestions, uiStates, configReference, cheatCodes, todo}`.
3. Append to `<output>/_parser_sections.json`.

### Step 6 — Assemble GDD (was Step 4 in v1.0)

For each feature:

1. Apply `PROMPT_ASSEMBLE_GDD.md` rules using outputs from Steps 2, 3, 5 + the design summary from Step 1.
2. Emit `<output>/<slug>.md` matching the output contract above.
3. After all features are written, list which files have `todo:` annotations (UI components missing, REQ count too low, Popups empty, etc.) so the dev knows what to refine manually. Flag any file whose `## Popups` is the placeholder row — these will 400 on `+ Gen TC` until hand-filled.

## Validation checklist (run after Step 6)

Before handing the output dir to the dev for upload:

- [ ] Every `<slug>.md` starts with `# Game Feature: <slug>` matching `/^# Game Feature: [a-z0-9-]+\s*$/m`
- [ ] Every REQ matches `/REQ-\d+/`
- [ ] Every UI component referenced exists as a file in `ui-nodes/<slug>/` (or is annotated with `<!-- todo -->`)
- [ ] Each file is ≤ 15,000 chars
- [ ] `## Scope` + `## UI Components` + `## Requirements` + `## Data Model` + `## Out of Scope` are all present
- [ ] **(v1.1)** `## Popups` is present AND non-empty (no placeholder `<!-- TODO -->` row). Empty Popups = `+ Gen TC` 400.
- [ ] **(v1.1)** `## State Matrix` is present AND non-empty.
- [ ] **(v1.1)** `## Test Suggestions` is present AND non-empty.
- [ ] **(v1.1)** Optional sections (`## UI States` / `## Config Reference` / `## Cheat Codes`) are either present with data OR omitted entirely — no empty headers.
- [ ] **(v1.2)** If `## Gameplay Commands` is present, every row has all 5 columns filled. Rows with empty `Error if invalid` ARE valid (means "no negative path") — but the column itself must exist.
- [ ] **(v1.1)** Every Cocos class in `## Popups` exists in `_mapping.json` (no inventions).
- [ ] **(v1.1)** Every CMD code in `## Cheat Codes` (if present) exists in the cheat catalog snapshot.
- [ ] No file references a feature slug other than its own H1 in the body (cross-feature mentions allowed, but only by name not by slug invocation)

If any check fails, fix that feature file and re-validate.

## Upload to ZTest

After validation:

1. Open the ZTest FE → Project → GDD tab.
2. Click "Upload Document" for each `<slug>.md` in the output directory (one file per upload, one feature row created per upload).
3. The backend extracts the H1 + H2 sections, runs the readiness LLM per feature, and persists `gddFeatureId` + readiness report.
4. In the GDD outline you should see each new feature with badge `ready` (≥80). If a feature shows `has_gaps` or `insufficient`, open the ReadinessDetailDrawer and read `gaps[]`/`suggestions[]` — patch the relevant `<slug>.md` and re-upload.

## Anti-patterns

Common ways this pipeline degrades — avoid:

- **Splitting too coarse.** "Combat" as one feature with 100+ REQs is unreadable. Aim for 12–25 REQs per feature; split further if more.
- **Inventing UI components.** Never reference a node name not present in `ui-nodes/<slug>/*.json`. If the design mentions a UI element with no dump file, leave the row with `<!-- todo: confirm node name after next dump -->` and move on.
- **Re-stating design narrative as a REQ.** "Player can interact with piggy bank" is not a REQ — it's a goal. The atomic form is `REQ-NN: When player clicks PiggyBank icon on SceneLobby, PiggyBankPopup opens within 2s`.
- **Mixing locales.** Doc body can be Vietnamese, English, or mixed — but `REQ-NN` IDs and state field names (`wallet.gold`, `piggy.balance`) MUST stay ASCII. The readiness coercer matches REQ IDs verbatim — `REQ-01` matches `REQ-01`, not `YÊU-CẦU-01`.
- **Pasting the whole `## Source of Truth` block under each feature.** That block (server file links, config refs) is human-only context — KEEP IT in the monolithic source file but do NOT inline it under every feature file. The ZTest readiness LLM treats it as noise.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Upload succeeds, readiness shows `assessment_failed` | LLM/infra error, NOT a doc quality issue | Wait, click Reassess; if persistent → check ZTest backend logs |
| Readiness shows `insufficient`, `requirements` category scores 0 | No `REQ-NN` lines in doc | Re-run Step 2 with more grounding context (point at server code) |
| Readiness shows `has_gaps`, `featureScopeAndGrounding` low | `## Scope` doesn't name a real `ui-nodes/<folder>/`, or H1 slug differs from folder name | Fix the H1 slug to match the folder; re-upload |
| **`+ Gen TC` button returns 400 with `'GAME_UI feature chưa được parse (expectedPopups rỗng)'`** | `## Popups` empty or placeholder row | Re-run Step 5 with valid `mappingJsonPath`; or hand-fill the Popups table from `_mapping.json`; re-upload |
| Coercer rejects TC with `EVIDENCE_NODE_NOT_FOUND` | A component name in `## UI Components` is not a real `ui-nodes/<slug>/<name>.json` | Re-run `dump-ui-nodes.js` and re-run Step 3 |
| Coercer rejects TC with `EVIDENCE_CHEAT_NOT_IN_CATALOG` | A CMD code in `## Cheat Codes` doesn't match an `api_specs` row | Pull a fresh cheat catalog snapshot, re-run Step 5 |
| State Matrix `cmd` column reads `<TBD>` everywhere | `cheatCatalogPath` not provided to Step 5 | Provide catalog and re-run Step 5 |
| Multiple uploads create duplicate features with `-1`, `-2` suffix | Re-uploading without deleting the old GDD doc first | In ZTest GDD page, delete the old doc, then re-upload |
