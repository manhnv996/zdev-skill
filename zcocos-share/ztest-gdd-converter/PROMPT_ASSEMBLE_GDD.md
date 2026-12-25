# PROMPT_ASSEMBLE_GDD.md

Step 6 (final) of the `ztest-gdd-converter` pipeline. Compose one ZTest-ready `gdd-<slug>.md` file per feature using outputs from Steps 1, 2, 3, 5.

> Version history moved to `CHANGELOG.md` in this skill folder.

## Input

For each feature `slug`:
- `_plan.json[slug]` — `displayName`, `designSummary`, `scenarios[]` (NEW v2.4: list of scenario names)
- `_requirements.json[slug]` — `requirements[]` grouped by scenario
- `_components.json[slug]` — `uiFolderMatched`, `components[]`, `todo[]`
- `_parser_sections.json[slug]` — `popups[]`, `stateMatrix[]`, `testSuggestions[]` (scope-tagged), `uiStates[]`, `configReference[]`, `cheatCodes[]`, `todo[]`
- The source GDD text within `sourceLineRange`

## Output

Write `<output>/gdd-<slug>.md` matching the template below. The `gdd-` prefix is REQUIRED — the FE "Upload" dialog filters for `gdd-*.md` files.

## Template

```markdown
# Game Feature: <slug>

> Auto-converted from <source-gdd-filename> via `ztest-gdd-converter` <read from VERSION>.
> Source range: lines <start>–<end>. Review scenarios + spec sections before uploading.

## Feature Summary

> RECOMMENDED human-only block. Tagged `featureRole='spec'` by BE classifier (BE 0.53.5+). Reviewers/QC read this FIRST to understand the feature in ≤ 60 seconds before diving into scenarios. Emit when source GDD provides the material; SKIP entire block when source is too thin to fill ≥ 3 subsections (do NOT invent rules). Length cap: each subsection 3-7 bullets.

### What the feature does

<2-4 sentences: when it appears, what the player can do, success outcome. From designSummary if rich enough.>

### Triggers & unlock

<Bullets for entering scope AND exiting scope. From REQ predicates.>
- Trigger 1
- Exit 1

### Load-bearing rules (3-7 facts a reviewer MUST know)

<Each rule = one sentence with config keys / field names verbatim. Skip pure UI plumbing.>
- Rule 1

### Explicitly NOT in scope (anti-features)

<≥ 3 bullets. CRITICAL: highlight removed-vs-prior-version behaviours.>
- Anti-feature 1

### Coverage map (rule → scenario)

<One-line index mapping each load-bearing rule to scenario slug.>
- "Rule label" → `scenario-slug-A`

## <folder> — <scenario 1>

> UI folder: `ui-nodes/<folder>/`. Components: `<comp1>`, `<comp2>`, `<comp3>` (on `<CocosClass>` in `ui-nodes/<folder>/<popupfile>.json`).

<Short description: when this state/scenario is reached and what the player sees.>

- Trigger: <event or condition that puts the player here>
- Visual: <nodes / labels / overlays that confirm the state>
- Interaction: <what tapping / clicking does in this state>
- Refs: <comp1>, <comp2>, <state1>, <state2>

### Requirements

> Atomic REQ-XX lines, each in "When `<state predicate>`, the system `<observable outcome>`" shape. Aim 3–8 REQs per scenario. Every field in a predicate MUST appear in `### Data Model`; every node name MUST appear in the `> UI folder` blockquote.

- `REQ-01`: When `<state predicate>`, the system `<observable outcome>`.
- `REQ-02`: When `<state>`, the system `<outcome>`.

### Data Model / Game State

> Every field mentioned in a REQ predicate above. Format: `name: type — semantic. Source: <path>`.

- `<field>: <type>` — <semantic>. Source: `<server-path or design-doc ref>`.

### Out of scope

> ≥ 3 concrete non-goals. Cross-reference sibling scenarios: "covered by `<scenario-slug>`".

- <Cross-feature non-goal>
- <Engine/UX concern>
- <Backend-only concern>

## <folder> — <scenario 2>

Same shape as Scenario 1. Each scenario H2 MUST be self-grounding — the readiness LLM scores each in isolation.

## <folder> — <scenario N>

...repeat for all scenarios from `_plan.json[slug].scenarios[]`...

## Popups

> REQUIRED. One row per Cocos popup the player can encounter. Empty table → BE blocks `+ Gen TC` with 400. From `_parser_sections.json[slug].popups[]` verbatim.

| Cocos Class | parentScene | Folder/file | Note |
|---|---|---|---|
| <ClassName> | <SceneName> | <folder>/<popup-file> | <when shown> |

## State Matrix

> REQUIRED. One row per testable state transition. From `_parser_sections.json[slug].stateMatrix[]` verbatim.

| State | CMD | Verify |
|---|---|---|
| <state> | <cheat or setup> | <UI signal> |

## Test Suggestions

> **SCOPE-STRICT.** Every bullet has a `**[scenario-slug]**` prefix indicating which scenario H2 owns it. The AI generator MUST only use bullets matching the scenario being processed — ignore bullets from other scenarios. From `_parser_sections.json[slug].testSuggestions[]`.

**[scenario-1-slug]** — chỉ scenario `## <folder> — <scenario 1>`:
- <test idea 1> — REQ-NN
- <test idea 2>

**[scenario-2-slug]** — chỉ scenario `## <folder> — <scenario 2>`:
- <test idea 1>

## Suite Flow

> RECOMMENDED. Canonical linear TC chain on ONE clean account. Ends with `resetAccount()` / return-to-lobby.

| # | Flow | Notes |
|---|---|---|
| 1 | `<setup + TC>` | starts from clean account |
| N | `<last TC>` | returns account to lobby |

## UI States

> OPTIONAL. State tags from project's state vocabulary. Only emit when `_parser_sections.json[slug].uiStates[]` is non-empty.

| State tag | Description | Precondition CMD / setup | Visual signal |
|---|---|---|---|
| `<slug>.<state>` | <description> | <cheat or flow> | <UI element> |

## Config Reference

> OPTIONAL. Pre-resolved (file, key) pairs for formula-based assertions. Only emit when `_parser_sections.json[slug].configReference[]` is non-empty.

| Config file | Key path | Used by | Notes |
|---|---|---|---|
| <Config>.json | <dotted.path> | <scenarios> | <semantics> |

## Cheat Codes

> OPTIONAL. CMD → schema mapping. Only emit when `_parser_sections.json[slug].cheatCodes[]` is non-empty.

| CMD code | Schema name | Purpose | Example args |
|---|---|---|---|
| <code> | CHEAT_<NAME> | <what it does> | `{ ... }` |

## Gameplay Commands

> **runner: socket_test ONLY — DO NOT emit to Poco/UI batch.** Only emit when `_parser_sections.json[slug].gameplayCommands[]` is non-empty.

| CMD code | Name | Payload | Valid states | Error if invalid |
|---|---|---|---|---|
| <code> | CMD_<NAME> | `{ ... }` | <predicate> | <code or —> |

## Notes

> Free text. Gotchas, version differences, Excl-A/B/C/D/E routed bullets. Omit if empty.

- <Gotcha>
- Excl-E — <server reject path covered by socket_test suite>

## Open Questions

> Unresolved design gaps for designer/PM sign-off. Omit if empty.

- [ ] <question>

## Authoring checklist

### Doc-level
- [ ] H1 `# Game Feature: <slug>` matches `ui-nodes/<slug>/` exactly
- [ ] ≥ 1 scenario H2 between H1 and spec sections
- [ ] `## Popups` non-empty
- [ ] `## State Matrix` non-empty
- [ ] `## Test Suggestions` scope-tagged per scenario
- [ ] `## Suite Flow` chains end-to-end, ends cleanly
- [ ] `## Cheat Codes` CMD codes match `api_specs` DB

### Per scenario
- [ ] Title `<folder> — <scenario>` format (Levenshtein ≤ 2 for folder match)
- [ ] `> UI folder:` blockquote with folder + ≥ 3 components
- [ ] `- Refs:` bullet includes Component names + (Popup: X. State: Y) — all matching Popups + State Matrix exactly (v2.4.4)
- [ ] `### Requirements` ≥ 3 REQ atomic, every field in Data Model, every node in UI folder
- [ ] `### Data Model` every REQ field listed with type + Source
- [ ] `### Data Model` all `enum` fields list COMPLETE values (no `...` ellipsis — Rule H)
- [ ] `### Data Model` includes entity ID fields for multi-entity scenarios (Rule I)
- [ ] `### Out of scope` ≥ 3 concrete non-goals with cross-refs
- [ ] Anti-Dup: each REQ belongs to exactly ONE scenario
- [ ] Anti-Dup: ≤ 6 REQs per scenario, single flow
```

## Rules

### 1. Scenario H2 is the core unit (UPDATED v2.4.2)

Each `## <folder> — <scenario>` H2 is a **self-contained testable unit**. The BE readiness LLM scores each in isolation — it does NOT see sibling H2s, the H1, or parent doc context. Every scenario MUST contain:
- `> UI folder:` blockquote (≥ 3 components, names from `_meta.cocosClass`)
- Authoring bullets: Trigger, Visual, Interaction, **Refs** (names MUST match blockquote exactly)
- `### Requirements` (3–8 atomic REQ-XX covering happy path, edge cases, tie/error outcomes)
- `### Data Model / Game State` (input fields from REQ predicates **AND output/result fields** from REQ outcomes — e.g. `chi.result: enum (WIN\|LOSS\|TIE)`)
- `### Out of scope` (≥ 3 concrete non-goals, cross-ref sibling scenarios)

**v2.4.2: Data Model MUST include result/enum fields.** If REQs describe comparison/scoring/settlement logic, the Data Model needs output fields (not just input state). Missing output fields → readiness `dataModelAndExcludes` penalty. Examples of commonly missed output fields: `chi.result`, `comparison.outcome`, `player.score`, `settlement.payout`.

**v2.4.2: Self-containedness means visible behaviors live where they're seen.** A behavior that is VISIBLE during scenario A MUST have its REQ in scenario A, even if the behavior "logically" originates elsewhere. Example: display order 3→2→1 is observable in so-bai → REQ belongs in so-bai. If a behavior is observable in multiple scenarios, either pick the PRIMARY owner or duplicate the REQ (this is the ONE exception to Anti-Dup Rule A).

Without these blocks, the readiness LLM sees incomplete context → fails scoring.

**Readiness score target: ≥ 80 (`ready`).** Every scenario H2 MUST be complete enough to achieve
`ready` status when scored in isolation by the BE readiness LLM. If any scenario scores
< 80, the entire upload counts as degraded and the doc-level "Generate Game UI TCs"
button may block or produce incomplete results.

### 2. H1 strictness

H1 MUST be exactly `# Game Feature: <slug>` where `<slug>` matches `^[a-z0-9-]+$`. Must match a folder under `ui-nodes/`.

### 3. Section order (CRITICAL)

1. `# Game Feature: <slug>` (H1)
2. `## Feature Summary` (spec, optional)
3. `## <folder> — <scenario 1>` (first scenario, scored by readiness)
4. `## <folder> — <scenario 2>` ... (more scenarios, each scored independently)
5. `## Popups` (spec, REQUIRED)
6. `## State Matrix` (spec, REQUIRED)
7. `## Test Suggestions` (spec, scope-tagged)
8. `## Suite Flow` (spec)
9. `## UI States` (spec)
10. `## Config Reference` (spec)
11. `## Cheat Codes` (spec)
12. `## Gameplay Commands` (spec)
13. `## Notes` (spec)
14. `## Open Questions` (spec)
15. `## Authoring checklist` (spec)

**Scenarios FIRST, spec sections LAST.** The BE classifier tags H2s matching spec names as `featureRole='spec'` → FE hides per-row Gen TC button → readiness LLM skips them. All other H2s are `scenario` → readiness LLM scores each in isolation.

### 4. Feature Summary rules

- Tagged `spec` by classifier — FE hides Gen TC button
- Emit when source GDD provides material; SKIP whole section when too thin
- Limit each subsection to 3-7 bullets
- Write AFTER authoring all scenarios, not before

### 5. Requirement ownership (Anti-Duplication Rule A)

Each REQ belongs to exactly ONE scenario. If a behavior spans two scenarios, put the REQ in the scenario that OWNS the transition, and cross-reference from the other scenario's `### Out of scope`.

### 6. Per-scenario REQ cap

≤ 6 REQs per scenario. More than 6 → split into multiple scenarios. Each scenario = one user flow describable in one sentence.

### 7. Refs bullet (UPDATED v2.4.5)

Every scenario body MUST include a `- Refs:` bullet listing ALL relevant popup CocosClass names AND state names from `## Popups` and `## State Matrix` as **plain comma-separated tokens** — no backticks, no wrappers, no prefixes:

```
- Refs: GUIRankCard, BaseGUI, Arranging, Binh Lủng, Ready
```

**CRITICAL — BE parser behavior (`feature-data-scoper.util.ts:53-57`):**
The BE splits the Refs line by comma (`.split(',')`) and matches each trimmed token against `cocosClass` (from Popups table) and `state` (from State Matrix). Backticks, parentheses, or any prefix/suffix on tokens will cause the split to produce garbage tokens → nothing matches → full fallback.

**Format rules:**
- Use **plain comma-separated** tokens — no backticks, no quotes, no parenthetical wrappers
- Popup names MUST match Cocos Class column from `## Popups` table EXACTLY
- State names MUST match State column from `## State Matrix` table EXACTLY (including spaces, parentheses, arrows)
- List only popups/states relevant to THIS scenario — not all from the doc
- Continuation lines are allowed: indent subsequent lines with leading whitespace (the parser joins with comma and splits)

### 8. Banned topics (Excl-A/B/C/D/E)

Same Excl rules as v2.3 — filter from `## Test Suggestions` and REQs, route to `## Notes` with prefix.

### 9. Test Suggestions scope-tagging

Every bullet in `## Test Suggestions` MUST have a `**[scenario-slug]**` prefix. The AI generator filters bullets by scope at gen time. Flat lists produce cross-scenario duplicate TCs.

### 10. Char limit

Total file ≤ 50,000 chars (increased from 12K because multi-scenario docs are naturally larger). Each scenario section text (what the readiness LLM sees) ≤ 12,000 chars extracted individually by `getFeatureSectionText()`.

### 11. Parser-section sourcing

Compose `## Popups`, `## State Matrix`, `## Test Suggestions` (and optional tables) verbatim from `_parser_sections.json[slug]`. Do NOT regenerate — Step 5 already grounded them.

### 12. TODO surfacing

If Step 3 left any `todo[]` entries, surface them under `<!-- TODO -->` at file bottom.

## Algorithm

For each feature in `_plan.json`:

1. Compose H1 + auto-header.
2. Compose `## Feature Summary` from `designSummary` + REQ predicates (if source is rich enough).
3. For each scenario in `_plan.json[slug].scenarios[]`:
   a. Compose `## <folder> — <scenario>` heading.
   b. Compose `> UI folder:` blockquote from `_components.json[slug]`.
   c. Compose body text + authoring bullets (Trigger, Visual, Interaction, Refs). **Refs MUST include Popup + State from parser sections** — cross-reference `_parser_sections.json[slug].popups[]` and `.stateMatrix[]` to select only popups/states relevant to this scenario.
   d. Compose `### Requirements` from `_requirements.json[slug].requirements[]` filtered by scenario.
   e. Compose `### Data Model` from REQ predicate fields belonging to this scenario.
   f. Compose `### Out of scope` (≥ 3 bullets, cross-ref sibling scenarios).
4. Compose `## Popups` from `_parser_sections.json[slug].popups[]` verbatim.
5. Compose `## State Matrix` from `_parser_sections.json[slug].stateMatrix[]` verbatim.
6. Compose `## Test Suggestions` scope-tagged per scenario.
7. Conditionally compose optional sections (UI States, Config Ref, Cheat Codes, Gameplay Commands, Notes, Open Questions) — omit header if empty.
8. Append `## Authoring checklist` with doc-level + per-scenario items.
9. Validate against Rules §1–12.
10. Write to `<output>/gdd-<slug>.md`.

## Quality bar

The file is ready to upload when:
- H1 matches regex exactly, maps to existing `ui-nodes/` folder.
- Every scenario H2 has `<folder> — <scenario>` format with all 4 sub-blocks.
- Every scenario has `- Refs:` with Component names + (Popup: X. State: Y) — all matching `## Popups` and `## State Matrix` tables exactly.
- `## Popups` is non-empty (REQUIRED — else `+ Gen TC` 400s).
- `## State Matrix` is non-empty.
- `## Test Suggestions` is scope-tagged, non-empty.
- Optional sections either present with data OR absent entirely — never empty headers.
- Each scenario section text ≤ 12,000 chars.
- Anti-duplication rules followed (no REQ in 2 scenarios).
