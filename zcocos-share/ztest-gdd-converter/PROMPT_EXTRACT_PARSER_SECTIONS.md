# PROMPT_EXTRACT_PARSER_SECTIONS.md

Step 5 of the `ztest-gdd-converter` pipeline. Produces the 6 tables/lists that the ZTest backend's `parseGameFeatureSection` extracts from the GDD into `featureData`. Without these, the FE's `+ Gen TC` button hits a 400 even when the readiness LLM scores `ready`. **v2.4: Test Suggestions must be scope-tagged per scenario. Spec sections go at END of doc, after all scenario H2s.**

## Why this step exists

The Steps 1–4 output (Scope / UI Components / Requirements / Data Model / Out of Scope) feeds the **readiness LLM**, which is happy with narrative + REQs. But the **parser** (`parseGameFeatureSection`, [`p26005_ztest_backend/src/modules/gdd/services/game-spec-parser.util.ts`](../../src/modules/gdd/services/game-spec-parser.util.ts)) extracts ONLY these 6 headings:

| Section | Required? | Backend field | Failure mode if missing |
|---|---|---|---|
| `## Popups` | **REQUIRED** | `featureData.expectedPopups[]` | BE 400 on `+ Gen TC` click: `"GAME_UI feature chưa được parse (expectedPopups rỗng)"` |
| `## State Matrix` | recommended | `featureData.stateMatrix[]` | Empty matrix → agent can't cover state transitions; readiness `coverage` category drops |
| `## Test Suggestions` | recommended | `featureData.testSuggestions[]` | Empty → agent invents TC ideas from scratch (less aligned with author intent) |
| `## UI States` | optional | `featureData.uiStates[]` | No state-tag → AI helper-coverage suggestions weaker |
| `## Config Reference` | optional | `featureData.configReference[]` | AI uses `list_config_files` + grep blind instead of pre-resolved paths |
| `## Cheat Codes` | optional | `featureData.cheatCodes[]` | AI must call `list_cheat_schemas` to discover CMDs author already knew |
| `## Gameplay Commands` | optional | `featureData.gameplayCommands[]` | AI emits no API negative tests; only UI happy-path TCs. **Scoped to `socket_test` runner only (v2.3.1).** Auto UI / Poco generator MUST skip these rows. |

This step generates **all 6** in one pass so the final assembled `.md` is upload-ready for the button-flow path, not just the chat-agent fallback.

## Input

For each feature `slug`:

1. `_requirements.json[slug].requirements[]` — atomic REQs from Step 2
2. `_components.json[slug]` — `uiFolderMatched`, `components[]` from Step 3
3. `_plan.json[slug].designSummary` — Step 1 scope summary
4. **`mappingJsonPath` (NEW prerequisite)** — path to the game repo's `ui-nodes/_mapping.json`, e.g. `test-ui-game-pusoydn-th/ui-nodes/_mapping.json`. Required for Popups extraction. If absent → emit Popups as `<!-- todo -->` and warn.
5. **`cheatCatalogPath` (NEW prerequisite)** — either a JSON snapshot of `api_specs WHERE code LIKE 'CHEAT_%'` for the project, OR a markdown reference doc listing CMD codes (e.g. `pusoy-sub-th-server/.../CmdDefine.java` excerpt). Optional but recommended — without it `## Cheat Codes` falls back to `<!-- todo -->` and State Matrix CMDs read generic ("`cheatSetLevel(N)`" instead of specific CMD numbers).
6. The source GDD text within `sourceLineRange` — for State Matrix derivation when REQs don't make state transitions explicit.

## Output

Append per-feature entry to `<output>/_parser_sections.json`:

```jsonc
{
  "<slug>": {
    "popups": [
      { "cocosClass": "BaseGUI", "parentScene": "SceneLobby", "folder": "piggy-bank", "popup": "main", "note": "Main popup after activation" }
    ],
    "stateMatrix": [
      { "state": "Locked", "cmd": "cheatSetLevel(3)", "verify": "imgLocked visible on PiggyBankIcon; tap → no popup" }
    ],
    "testSuggestions": [
      "Locked state visual verification (level < 4)",
      "Unlock flow via level cheat + re-login"
    ],
    "uiStates": [
      { "tag": "piggy-bank.locked", "description": "Player level < 4", "precondition": "cheatSetLevel(3)", "visualSignal": "imgLocked visible on PB icon" }
    ],
    "configReference": [
      { "file": "PiggyV3.json", "keyPath": "Misc.levelRequired", "usedBy": "Locked-state REQs", "notes": "Level gate threshold (= 4 in TH V3)" }
    ],
    "cheatCodes": [
      { "code": "14002", "schemaName": "CHEAT_SET_LEVEL", "purpose": "Set player level", "exampleArgs": "{ level: 5 }" }
    ],
    "gameplayCommands": [
      { "code": "14123", "name": "CMD_SMASH_PIGGY", "payload": "{}", "validStates": "piggy.unlocked && piggy.full", "errorIfInvalid": "ERR_PIGGY_NOT_UNLOCKED / ERR_PIGGY_NOT_FULL" }
    ],
    "notes": [
      "Excl-D — `Misc.percentUserBroadcast == 100` is a config-only check; routed to ## Notes, not a Test Suggestion."
    ],
    "todo": [ /* annotated reasons any of the above are empty/incomplete */ ]
  }
}
```

`notes[]` (NEW v2.2) — banned-topic bullets routed away from `testSuggestions[]` (see Rule 3b). Step 6 appends them to `## Notes` so reviewers retain the context without the AI generator turning them into TCs.

## Rules

### 1. Popups — deterministic from `_mapping.json`

Read `_mapping.json`. Filter entries whose `folder` matches the feature slug. Two shapes possible:

```jsonc
// Single-parent form
"GUIShopV5": {
  "folder": "shop",
  "popup": "gui-shop-v5",
  "description": "Shop popup V5"
}

// Multi-parent form
"BaseGUI": [
  { "parentScene": "SceneLobby", "folder": "piggy-bank", "popup": "base-gui" },
  { "parentScene": "SceneTable", "folder": "game-scene", "popup": "base-gui" }
]
```

For each matching entry, emit:

```jsonc
{
  "cocosClass": "<class name>",       // the JSON key
  "parentScene": "<parentScene or empty>",
  "folder": "<folder>",
  "popup": "<popup>",
  "note": "<one short line — pull from description, OR derive from designSummary if absent>"
}
```

DO NOT invent popup rows the mapping doesn't list. If the design narrative names a popup not in `_mapping.json`, add a `todo` entry: `"Design names 'XPopup' but not in _mapping.json — confirm Cocos class with game dev, then add mapping + re-run Step 5."`

If `_mapping.json` is missing entirely → `popups: []`, `todo: ["mappingJsonPath not provided — Popups table required for + Gen TC button. Hand-fill before upload."]`. Mark the output `.md` with a visible `<!-- TODO: Popups -->` comment so reviewers can't miss it.

### 2. State Matrix — LLM-derived from REQs + cheat catalog

For each significant state mentioned in REQs (locked/unlocked/active/full/etc.), emit one row:

```jsonc
{ "state": "<short name>", "cmd": "<cheat or setup command>", "verify": "<UI signal>" }
```

Sourcing rules:

- **`state`**: pull from REQ predicates like `piggy.unlocked == false`, `piggy.full == true`. Use the natural-language form ("Locked", "Full"), not raw boolean.
- **`cmd`**: if cheat catalog is available, match the state to a `CHEAT_<NAME>` schema and write a helper call (`cheatSetLevel(3)`, not `CHEAT_SET_LEVEL` raw). If catalog absent → write a generic descriptor (`"play 1 round of channel-1"`) and add to `todo`.
- **`verify`**: pull from the visual signal in REQs ("imgLocked visible on PiggyBankIcon"). If REQ doesn't specify → mark `verify` as `<TBD>` and add a `todo`.

Coverage target: ≥1 row per **distinct testable state** in REQs. Don't emit a row for every REQ — REQs about the same state collapse to one row.

### 3. Test Suggestions — derived from REQs

One bullet per REQ-group (REQs about the same scenario merge into one bullet). Each bullet maps to one TC the AI generator will emit. **v2.4: scope-tagged format REQUIRED.**

```text
**[locked-state]** — chỉ scenario `piggy-bank — locked state`:
- "Locked state visual verification (level < 4) — covers REQ-01, REQ-02"

**[accumulation-flow]** — chỉ scenario `piggy-bank — accumulation flow`:
- "Accumulation via real gameplay — REQ-03, REQ-04"
```

**Scope-tagging rules (v2.4):**
- Every bullet MUST have a `**[scenario-slug]**` prefix matching a scenario from `_plan.json[slug].scenarios[]`.
- AI generator filters bullets by scope at gen time — bullets without scope tags produce cross-scenario duplicate TCs.
- Without scope prefixes, a flat list of 70+ bullets produces 4+ cross-scenario dup TCs per scenario (production data: 30% waste).
- Reference REQ IDs at the end of each bullet so the readiness coercer can match coverage.

### 3b. Test Suggestions — BANNED TOPICS (NEW v2.2)

`testSuggestions[]` feeds the downstream AI TC generator. The generator now has a hard block on the 4 topic categories below — but the cleanest fix is to NEVER emit a Test Suggestion in these categories in the first place. If the source material describes such a behavior, route it to `notes[]` (rendered as `## Notes` by Step 6).

| Category | Examples of bullets to REJECT | Where to route instead |
|---|---|---|
| **Excl-A — Dynamic visuals / FX** | "Verify spineEffGW plays on GOLDEN", "Broadcast banner scrolls across all clients", "Marquee text animation" | `notes[]` |
| **Excl-B — Disconnect / app lifecycle** | "On disconnect mid-spin, server preserves state", "Background app then resume restores popup", "Kill app + reopen keeps balance" | `notes[]` |
| **Excl-C — Time / wait-for-trigger** | "After 60s, second broadcast silently dropped", "Daily reset at 00:00 restores free spin", "Wait for cooldown then verify ready state" | `notes[]` |
| **Excl-D — Config-only verification** | "Verify ConditionalWheelV3.json has 12 wedges with valid type/weight/value", "Misc.percentUserBroadcast equals 100", "Wheel structure validates" | `notes[]` (or `configReference[]` if the path is what AI needs to fetch at TC runtime) |
| **Excl-E — Server-side API negative paths** | "API Negative — spinNormal returns ACTION_INVALID when no spins", "CMD 14001 rejected with COMING_SOON when level < 8", "Server rejects with ERR_NOT_ENOUGH_GOLD", "Verify ACTION_INVALID on invalid state" | `notes[]` — server reject codes belong in `socket_test`/`api_test` suite, not Poco/UI runner. **Exception:** if there's a UI-observable consequence (toast, disabled button, error popup), KEEP the bullet but rewrite it as a UI assertion: `"When server rejects spinNormal due to no spins, ErrorToast displays 'Not enough spins' for 2s"`. |

Pre-emit self-check (mental, not coded):
```
for each testSuggestion bullet:
  if bullet mentions broadcast / animation / spine / particle / marquee:
    drop → push to notes[] with "Excl-A — " prefix
  if bullet mentions disconnect / reconnect / kill app / background / hide app:
    drop → push to notes[] with "Excl-B — " prefix
  if bullet mentions wait N (seconds|minutes|hours) | daily reset | cooldown expir | timer:
    drop → push to notes[] with "Excl-C — " prefix
  if bullet is "Verify config X" / "JSON validates" / "structure has fields":
    drop → push to notes[] with "Excl-D — " prefix
  if bullet matches /\b(API[ -]?Negative|server (returns?|rejects?) (with )?(ACTION_INVALID|COMING_SOON|ERR_\w+|NOT_ENOUGH_\w+)|CMD \d+ is rejected (with)?|asserts? server rejects|returns? ACTION_INVALID|returns? COMING_SOON)\b/i:
    if a UI-observable consequence is present (toast / popup / disabled state):
      keep bullet but REWRITE as UI assertion (drop "server returns <code>" framing)
    else:
      drop → push to notes[] with "Excl-E — " prefix; the negative path belongs in socket_test, not game_auto_ui
```

Also pre-flight upstream REQs: if Step 2's `_requirements.json[slug].notes[]` is already non-empty, COPY those notes verbatim into this step's `notes[]` so Step 6 emits a single consolidated `## Notes`.

If after filtering `testSuggestions[]` has fewer than 3 bullets, that's fine — under-suggesting is better than spawning flaky TCs. Add a `todo[]` entry: `"testSuggestions sparse after filtering; review source for additional grounded scenarios"`.

### 4. UI States — optional, derived from State Matrix

Same data as State Matrix but with a state-tag namespace. Tag format: `<slug>.<state-name-kebab>`. Used by the AI to cross-reference `state-catalog.yaml` if the project maintains one.

```jsonc
{
  "tag": "piggy-bank.locked",
  "description": "Player level < 4",
  "precondition": "cheatSetLevel(3)",
  "visualSignal": "imgLocked visible on PB icon"
}
```

Skip if `state-catalog.yaml` not adopted by the project (most aren't yet). When skipped, omit the section from the assembled `.md` entirely — do NOT emit an empty header.

### 5. Config Reference — optional, derived from Data Model + source paths

For each `## Data Model` field whose `Source: <path>` points to a JSON config file, emit one row:

```jsonc
{
  "file": "<config filename, e.g. PiggyV3.json>",
  "keyPath": "<dotted path, e.g. Misc.levelRequired>",
  "usedBy": "<which REQs / scenarios depend on this>",
  "notes": "<one-line semantic, e.g. 'Level gate threshold (= 4 in TH V3)'>"
}
```

Skip the section entirely if no `## Data Model` field points to a config file.

### 6. Cheat Codes — filtered from cheat catalog

Filter the cheat catalog to CMDs referenced in State Matrix rows. For each, emit:

```jsonc
{
  "code": "<numeric CMD code, e.g. '14002'>",
  "schemaName": "<CHEAT_*>",
  "purpose": "<one line from catalog description>",
  "exampleArgs": "<{ ...sample payload... }>"
}
```

If cheat catalog is missing OR the State Matrix uses no CMDs → omit the section. Don't emit an empty header.

### 7. Gameplay Commands — LLM-derived from REQs + API spec source (NEW in v1.2; scoped to socket_test runner in v2.3.1)

**Distinct from Cheat Codes** — these are real CMDs the player triggers during play (smash piggy, claim reward, …), not cheat helpers for test setup. Step 5 extracts them so the TC generator can emit **API negative tests** in addition to UI tests.

**HARD RULE (v2.3.1) — runner scoping:**

- `## Gameplay Commands` rows feed the `socket_test` / `api_test` runner ONLY.
- The Auto UI / Poco / `game_auto_ui` runner MUST NOT emit ANY TC tagged `API Negative` derived from this section.
- Step 6 will inject an explicit `> runner: socket_test ONLY — DO NOT emit to Poco/UI batch.` callout above the table. Do not strip it.
- If a CMD's negative path has a UI-observable consequence (toast / disabled button / popup), express that as a UI assertion in `## Requirements` instead — keep `## Gameplay Commands` for the raw server-side error codes.

Sources, in order of preference:

1. **API spec source doc** (e.g. `api-piggy-bank.md` separate file, or a CMD list section inside the monolithic GDD). If passed as an extra input (`apiSpecPath`), parse it for `CMD_<NAME>` entries with payload + valid-state predicates + error codes.
2. **REQ scan** when no API spec available. Look for REQ statements like "When player taps SmashButton" → infer `CMD_SMASH_PIGGY`. For each inferred CMD, scan REQs for invalidation predicates ("smash before unlock → server rejects") to populate `errorIfInvalid`.
3. **Skip** when feature has no player-triggered CMDs (pure UI features) or no negative paths documented.

For each gameplay CMD, emit:

```jsonc
{
  "code": "<numeric CMD code from API spec, or '<TBD>' if not in source>",
  "name": "<CMD_NAME>",
  "payload": "<schema or example, e.g. '{}' or '{ amount: number }'>",
  "validStates": "<predicate, e.g. 'piggy.unlocked && piggy.full'>",
  "errorIfInvalid": "<error code(s), or '—' if no negative path defined>"
}
```

Sourcing rules:

- **`errorIfInvalid` empty / `—` / `none`** → the AI generator will skip emitting a negative TC for this CMD. Use this for read-only CMDs (`CMD_PIGGY_INFO`) where there's no invalid state.
- **`errorIfInvalid` populated** → emit negative TCs ONLY to the `socket_test` runner batch. The Auto UI / Poco generator MUST drop these rows entirely (v2.3.1).
- **Multiple error codes** for the same CMD (e.g. unlocked-yet vs not-full) → separate with `/` or `,`. AI emits one negative TC per error code.
- **CMD code unknown** → write `<TBD>` and add to `todo`. Test scripts won't execute until resolved, but the doc still passes parser.
- **Predicate format** → use the same field names referenced in `## Data Model / Game State`. The TC generator cross-references these to set up the invalid state.

If neither API spec source nor REQs yield CMDs → omit the section. Don't emit an empty header.

### 7. Todo surfacing

The `todo[]` array collects every gap you couldn't resolve from inputs:

- Missing `_mapping.json` → "mappingJsonPath not provided"
- Design names a popup not in mapping → "Popup 'XPopup' not in _mapping.json"
- State Matrix verify field unresolved → "REQ-NN doesn't specify visual signal for <state>"
- Cheat catalog missing → "cheatCatalogPath not provided — cmd column uses generic descriptors"

These get surfaced by Step 6 (`PROMPT_ASSEMBLE_GDD.md`) as a `<!-- TODO -->` block at the bottom of the `.md`.

## Algorithm

For each feature in `_plan.json`:

1. **Popups**: read `_mapping.json` (if path given) → filter by folder → emit rows. Else `popups=[]` + todo.
2. **State Matrix**: scan REQs for state predicates → group by state → match each to a cheat (if catalog given) → emit rows.
3. **Test Suggestions**: group REQs by scenario → one bullet per group → include REQ refs.
4. **UI States** (optional): if project uses state-catalog → mirror State Matrix with tag namespace. Else skip.
5. **Config Reference** (optional): scan Data Model for config-file sources → emit rows. Else skip.
6. **Cheat Codes** (optional): if cheat catalog + State Matrix use CMDs → filter catalog → emit rows. Else skip.
7. **Gameplay Commands** (optional, v1.2): parse `apiSpecPath` for CMDs OR infer from REQs → emit rows with valid-state predicates + error codes. Else skip.
8. Collect every unresolved fragment into `todo[]`.
9. Append `{slug: {popups, stateMatrix, testSuggestions, uiStates, configReference, cheatCodes, gameplayCommands, todo}}` to `_parser_sections.json`.

## Anti-patterns

- **Inventing Cocos class names.** If `_mapping.json` doesn't have it, don't make one up. Add a todo and move on.
- **Inventing cheat CMD codes.** Same rule — match against catalog or write generic descriptor + todo.
- **Padding State Matrix with redundant rows.** One row per testable state, not one per REQ. 4–6 rows is typical; >10 means you're over-emitting.
- **Emitting empty headers.** Optional sections (UI States / Config Reference / Cheat Codes) get omitted entirely when no data — parser skips them anyway, and an empty heading clutters the GDD outline.
- **Cross-referencing REQs without REQ IDs.** Test Suggestions bullets MUST end with `— REQ-NN, REQ-MM` references. Readiness coercer uses these to compute coverage.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| BE 400 on `+ Gen TC` despite `ready` badge | `## Popups` empty (Step 5 missing or `_mapping.json` not wired) | Re-run Step 5 with valid `mappingJsonPath`, or hand-fill the Popups table |
| State Matrix `cmd` column reads `<TBD>` everywhere | Cheat catalog not loaded | Provide `cheatCatalogPath` and re-run Step 5b |
| Agent emits TCs that ignore the design's state transitions | Test Suggestions bullets too generic | Re-run Step 5c with stricter "one bullet per state-transition" rule |
| `EVIDENCE_CHEAT_NOT_IN_CATALOG` rejections after TC gen | Cheat Codes table references CMD codes not in `api_specs` | Pull a fresh catalog snapshot and re-run Step 5 — the project's catalog may have changed since the snapshot |
