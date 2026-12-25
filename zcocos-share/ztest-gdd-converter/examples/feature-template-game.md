# Game Feature: <folder-name>

> Replace `<folder-name>` with the kebab-case folder name under `ui-nodes/` (e.g. `piggy-bank`, `shop`, `league`). Must match `test_scripts/<folder-name>/` if test scripts exist.
>
> **How the parser uses this doc (current as of BE 0.44.21 / FE 0.4.13):**
> 1. The H1 line `# Game Feature: <folder>` triggers `featureType = GAME_UI` on every heading row. Regex: `/^#\s+Game\s+Feature:\s+([a-z0-9-]+)\s*$/m` — lowercase kebab-case, single H1, exact prefix `Game Feature:`.
> 2. Every `##` (H2) and `###` (H3) becomes one feature row in `gdd_features`, in source order. Use one heading per **user-facing scenario / popup** — those names show up in the FE Outline and get TCs linked to them.
> 3. `parseGameFeatureSection` extracts SEVEN section headings into shared `featureData` (folded into the AI userPrompt for every TC in the doc):
>    - `## Popups` — REQUIRED. Per-feature endpoint rejects 400 if empty; doc-level flow downgrades to a coverage warning.
>    - `## State Matrix` — REQUIRED. Drives `coveredStates[]` assertion + missing-state warnings.
>    - `## Test Suggestions` — RECOMMENDED. Human-readable TC inventory used as AI context.
>    - `## UI States` — OPTIONAL. Reference state tags (`<feature>.<state>`).
>    - `## Config Reference` — OPTIONAL. `read_config_file` paths for formula-based assertions.
>    - `## Cheat Codes` — OPTIONAL. CMD → `CHEAT_*` schema map (test-setup helpers).
>    - `## Gameplay Commands` — OPTIONAL. Player-triggered API actions; auto-emits one API negative TC per row with non-empty `Error if invalid`.
> 4. `feature-role-classifier.util.ts` auto-tags H2s in the spec-heading set above (plus `Source of Truth`, `Suite Flow`, `Open Questions`, `Notes`, `Authoring checklist`, `Output Language`, `Anti-Duplication Rules`) as `featureRole='spec'`. The FE Outline hides the per-row "Gen TC" button + readiness chip on these rows. **Doc-level LLM instruction blocks (Output Language, dedup rules) MUST use one of these exact names** — any other H2 is treated as a scenario row and the readiness LLM tries to score it.
> 5. Use the doc-level **Generate Game UI TCs** button at the doc header instead. It fans out one LLM call per scenario H2 via BullMQ queue `gdd-scenario-tc-gen` (concurrency 3). Per-scenario `featureData` scoping priority: `- Refs:` bullet > body token mention > full fallback. WS events: `gdd:doc-gen:phase` (per scenario) + `gdd:doc-gen:summary` (terminal banner with `missingPopups[]` / `missingStates[]` warnings).
> 6. Put the spec sections at the END of the doc, after all scenario headings, so the Outline lists scenarios first and the spec tables last.

> **Readiness LLM scoring — critical authoring contract (BE 0.44.17+):**
>
> Each scenario H2 is fed to the BE readiness LLM in ISOLATION via `getFeatureSectionText(featureId)` — the LLM does NOT see the H1, parent doc context, or sibling H2s. It scores the section against 3 weighted categories ([`gdd-readiness-prompt.builder.ts`](../../p26005_ztest_backend/src/modules/gdd/services/gdd-readiness-prompt.builder.ts)):
>
> | Category (weight) | What the LLM checks |
> |---|---|
> | `featureScopeAndGrounding` (40) | Is the H2 title clear? Does it fuzzy-match a folder in `ui-nodes/` (Levenshtein ≤ 2 after slug-normalize)? Are UI components mentioned by exact node name? |
> | `requirements` (35) | Are there atomic `REQ-XX` acceptance criteria with "When …, the system …" shape — not vague prose? |
> | `dataModelAndExcludes` (25) | Are game-state fields declared with type + source path? Are out-of-scope behaviours explicit (≥ 3 concrete non-goals)? |
>
> Status bands: `≥ 80 ready`, `50–79 has_gaps`, `< 50 insufficient`. Below 50 the BE blocks `+ Gen TC` until the GDD is fixed or a manual bypass is recorded.
>
> **Failure mode observed in production:** a scenario H2 named `Locked state` (no parent context) scored 43/100 because the LLM saw an ambiguous title, no folder match, and prose-only behaviour. To make each scenario H2 self-grounding, every scenario MUST include four sub-blocks documented in the scenario template below.

## Source of Truth

> **RECOMMENDED — human-only.** Declare provenance so future maintainers know whether to trust the doc or the code when they diverge.
>
> ⚠️ **Not parsed by the backend today.** `parseGameFeatureSection` does not extract this block — it's read by humans (reviewers, QC, triage) and appears in the FE Outline as a feature row. Future enhancement: add a parser branch + `featureData.sourceOfTruth` field.
>
> ℹ️ **FE auto-hides the per-row Gen TC button on this section** (classifier tags it `featureRole='spec'`, BE 0.44.11+). On older deployments without the classifier, the button still appears — do not click it; use the doc-level **Generate Game UI TCs** button instead.

| Field         | Value                                                                          |
|---------------|--------------------------------------------------------------------------------|
| Derived from  | `gdd` \| `source` \| `hybrid`                                                  |
| Source refs   | <paths to source files / GDD links read while authoring this doc>              |
| Design spec   | <link to authoritative GDD; `(none)` if not available>                         |
| Last verified | YYYY-MM-DD                                                                     |
| Verified by   | <author / reviewer>                                                            |
| Known gaps    | <bullets — points the source cannot answer; should match `## Open Questions`>  |

## Feature Summary

> **RECOMMENDED — human-only block; reviewer-oriented condensed spec.** Tagged `featureRole='spec'` by BE classifier (added in BE 0.49.5) — FE auto-hides per-row Gen TC button on this section.
>
> **Purpose.** Reviewers and QC read this block FIRST to understand the feature in ≤ 60 seconds before diving into 10-20 scenario H2s. It is the executive summary that answers "what does this feature do, when does it trigger, what are the load-bearing rules, what is explicitly NOT in scope, and what changed vs prior versions?". Without it, reviewers have to reconstruct the picture from scenario REQs — slow + error-prone.
>
> **Author responsibility.** Fill this section LAST after writing all scenarios — it should reflect what the doc actually says, not what you initially planned. Re-summarize when you add/remove scenarios. If summary and scenarios diverge, the scenarios are the source of truth and the summary is wrong.
>
> **Length cap.** Keep each subsection to 3-7 bullets. Anything longer means the feature has too much variability for one doc — split into multiple feature docs.

### What the feature does

<2-4 sentences describing the player-facing behaviour: when it appears, what the player can do, what the success outcome is. No code/config details — those go in `### Load-bearing rules`. Example:

> Piggy Bank shows on Lobby + Table when the player crosses level X. Each round, a fraction of the player's gold (win or loss) accumulates into a virtual piggy. When the piggy fills up, the player can pay real money to "break" it and collect the accumulated gold. After collection (or expire-without-purchase) a fresh piggy is generated with a price tier chosen by the player's RFM segment.>

### Triggers & unlock

<Bullet list of conditions that put the player INTO the feature scope:>
- Trigger 1 (e.g. `playerLevel >= levelRequired`)
- Trigger 2 (e.g. `userSegment ∈ segmentsCanShowPiggy`)

<Bullet list of conditions that take the player OUT of feature scope:>
- Exit 1 (e.g. piggy bought → fresh piggy regen)
- Exit 2 (e.g. full countdown expired without buy → fresh piggy regen)

### Load-bearing rules (the 3-7 facts a reviewer MUST know)

<Each rule = one sentence stating a non-obvious invariant or behaviour. Reference config keys / field names verbatim. Example:>
- Accumulation is `Δpiggy = goldChange × ratio[stake]` where `goldWinRatio[stake]` ≠ `goldLoseRatio[stake]` (separate tables per win/lose, NOT `Math.abs(goldChange) × ratio`).
- When `curPointAccumulated + Δpiggy > capMax`, server clamps to `capMax - curPointAccumulated` (no overflow).
- `cost` is generated by server at piggy-create-time from RFM segment (`mostPaid` + `lastPaid` + `Npaying`). Mid-piggy segment changes do NOT update the active piggy's cost — only the next piggy after expire/buy uses the new segment.
- On full-countdown expire without buy, server regens a fresh piggy with `cost` from the CURRENT segment. NO downgrade, NO "min level" concept.
- ...

### Explicitly NOT in scope (anti-features)

<≥ 3 things this feature does NOT do — especially callouts that prior versions DID have, to prevent reviewers assuming continuity. Example:>
- No "piggy level 1/2/3" tier system (prior versions had this; design 2024 dropped it in favour of pure RFM `cost` gen).
- No downgrade-on-expire (prior versions reduced level after N skipped buys; design 2024 always regens at current segment).
- No Booster piggy / Sale piggy items (prior design had these; dropped from 2024 spec).
- No "play X rounds before viewing detail" gate (show is purely level-based in 2024).

### What's new vs prior version (only when doc supersedes an older one)

<Bullet list of behaviour differences vs the prior `feature-<x>.md`. Omit this subsection for greenfield features. Example:>
- Replaces [`feature-piggy-bank.md`](./feature-piggy-bank.md) (V3 server + V2 client design). Server-side semantics retained; client-side UI flow + accumulation formula are new.
- New: per-stake `goldWinRatio` / `goldLoseRatio` (prior: uniform `Math.abs(goldChange)`).
- Removed: 3-tier piggy level (`30/50/75`), downgrade-on-expire, booster offer items, sale event cap-bump.
- Migration: piggy state from prior version migrates to the new gen by ... <fill from design doc>.

### Coverage map (which scenarios cover which rules)

<Optional 1-line-per-scenario index mapping rule → scenario slug. Helps reviewer cross-check that every rule has at least one scenario. Example:>
- Rule "Accumulation formula" → `tích-luỹ-win-lose-theo-stake` + `bigstake-variant-accumulation`.
- Rule "Cap clamp" → `cap-clamp-on-overflow`.
- Rule "Cost gen by RFM at create-time" → `full-state-countdown-expire-regen` (REQ-04) + `buy-success-regen` (REQ-01).
- Rule "Full state no accumulate" → `full-state-no-accumulate`.

## <folder> — <scenario 1 — e.g. "locked state">

> **Title rule:** prefix the scenario name with the feature `<folder>` and an em-dash so the readiness LLM has the grounding noun ("`spin — locked state`" not "`Locked state`"). Without the prefix the LLM treats the H2 as a standalone feature with no `ui-nodes/` mapping.

> UI folder: `ui-nodes/<folder>/`. Components: `<node1>`, `<node2>`, `<node3>` (on `<CocosClass>` in `ui-nodes/<folder>/<popup-file>.json`).

Short description of when this state/scenario is reached and what the player sees.

### Requirements

> **Required for `requirements` category (weight 35).** Atomic `REQ-XX` lines, each in "When `<state predicate>`, the system `<observable outcome>`" shape. Aim for 3–8 REQs per scenario. Every field referenced in a predicate MUST appear in the `### Data Model` block below; every node name MUST appear in the `> UI folder` blockquote above.

- `REQ-01`: When `<state predicate referencing fields/nodes by exact name>`, the system `<observable outcome on UI or state>`.
- `REQ-02`: When `<state>`, the system `<outcome>`.
- `REQ-03`: When `<negative branch — insufficient state, error path>`, server returns `<ERROR_CODE>` AND no state mutation occurs.

### Data Model / Game State

> **Required for `dataModelAndExcludes` category (weight 25).** Every field mentioned in a REQ predicate above. Format: `name: type — semantic. Source: <path>`. Source can be a server file path or `design doc §X` — do not invent.

- `<field>: <type>` — <one-line semantic>. Source: `<server-path or design-doc ref>`.
- `<field>: <type>` — <semantic>. Source: `<path>`.

### Out of scope

> **Required for `dataModelAndExcludes` category (weight 25).** Three concrete non-goals minimum. Pull from: cross-feature pointers ("covered by `<other>` doc"), engine/platform concerns (animation, audio), backend-only concerns. Never write "everything else" or "all of the above".

- <Cross-feature non-goal pointing at another doc>
- <Engine/UX concern not in TC scope>
- <Backend-only concern>

#### Authoring bullets (preserved from original template)

- Trigger: <event or condition that puts the player here>
- Visual: <nodes / labels / overlays that confirm the state>
- Interaction: <what tapping / clicking does in this state>
- Refs: <popup-or-state token>, <popup-or-state token> — plain comma-separated tokens, NO backticks/wrappers (the BE scoper matches tokens verbatim — a backtick breaks the first/last token). Tightens per-scenario `featureData` scoping (priority chain: Refs > body token > full fallback)
- Reference script: `T_<TC-ID>_<short>.ts` (optional; helps the AI map back to existing scripts)

## <folder> — <scenario 2 — e.g. "unlock and first tap">

Same shape as Scenario 1. Each scenario H2 MUST be self-grounding because the readiness LLM scores each in isolation (no parent context). Repeat all four sub-blocks: `> UI folder`, `### Requirements`, `### Data Model`, `### Out of scope`.

## <folder> — <scenario 3>

...

## <folder> — <scenario N>

...

## Popups

> REQUIRED. One row per popup the player can encounter. The doc-level **Generate Game UI TCs** button uses this table for coverage assertions — each generated TC declares which popups it asserts on via `coveredPopups[]`; the post-gen summary banner lists popups no TC covered.

| Cocos Class | parentScene | Folder/file | Note |
|---|---|---|---|
| <ClassName> | <SceneName or empty> | <folder>/<popup-file> | <when shown> |

## State Matrix

> REQUIRED. One row per testable state transition. `CMD` is the cheat / setup command; `Verify` is the UI signal that confirms the state. Generated TCs declare `coveredStates[]`; missing states surface in the doc-gen summary banner.

| State | CMD | Verify |
|---|---|---|
| <state name> | <cheat or setup command> | <UI signal that confirms state> |

## Test Suggestions

> RECOMMENDED. Bullet list — human-readable TC inventory used as AI context. The doc-level **Generate Game UI TCs** button fans out per scenario H2 (not per bullet); bullets remain useful as coverage cross-check + QC review aid. Reference existing scripts with `— T_<id>_<name>.ts` to help the AI map to existing coverage.

- <TC outline 1> — `T_<id>_<name>.ts`
- <TC outline 2>
- <TC outline N>

## Suite Flow

> **RECOMMENDED — human-only.** Declares the canonical linear order to chain TCs on **one clean account**. Suite ends with a `resetAccount()` / return-to-lobby step so CI/regression re-runs cleanly. Each TC body opens with a small inline `IF` block that replays its own setup when the state isn't already satisfied, so the same TC works standalone and as part of the suite.

| # | TC                                       | Notes                                       |
|---|------------------------------------------|---------------------------------------------|
| 1 | `T_<id>_<name>.ts`                       | starts from clean account                   |
| 2 | `T_<id>_<name>.ts`                       | reuses state from previous TC               |
| N | `T_<id>_<name>.ts`                       | last step returns account to lobby          |

## UI States

> OPTIONAL but RECOMMENDED. Parsed into `featureData.uiStates` and folded into the AI userPrompt as a `### UI States` reference block when the TC is linked to this feature.

| State tag | Description | Precondition CMD / setup | Visual signal |
|---|---|---|---|
| <feature>.<state-name> | <when player is in this state> | <cheat command or flow to reach it> | <UI element that confirms state> |

Example for piggy-bank:

| State tag | Description | Precondition CMD / setup | Visual signal |
|---|---|---|---|
| piggy-bank.locked | Player level < 4 | cheatSetLevel(3) | imgLocked visible on PB icon |
| piggy-bank.unlocked | Player level ≥ 4 | cheatSetLevel(5) | imgLocked NOT visible |
| piggy-bank.activated | Piggy materialized on server | cheatPB(amount=low) | lbSaveValue visible |
| piggy-bank.full | Piggy at cap | cheatPB(amount=cap) | lbFull visible, btnSmash enabled |

## Config Reference

> OPTIONAL but RECOMMENDED for formula-based tests. Parsed into `featureData.configReference` and folded into the AI userPrompt as a `### Config Reference` block. AI then knows which (file, key path) pairs to fetch via `read_config_file` for formula-based assertions — instead of `list_config_files` + grep blind.

| Config file | Key path | Used by | Notes |
|---|---|---|---|
| <ConfigName>.json | <dotted.path.to.value> | <which test scenarios depend on this> | <semantics> |

Example for piggy-bank:

| Config file | Key path | Used by | Notes |
|---|---|---|---|
| PiggyV3.json | Piggies.30.Accumulation.1000 | ch1 accumulation tests | Multiplier 1.0 means Δpiggy = stake |
| PiggyV3.json | Piggies.30.MaxValue | full-state test | Cap value |
| Channels.json | GameStructures.1000.stake | ch1 accumulation | 1,000,000 |
| Channels.json | GameStructures.1000.minBuyIn | ch routing | 5,000,000 |

## Cheat Codes

> OPTIONAL but RECOMMENDED. Parsed into `featureData.cheatCodes` and folded into the AI userPrompt as a `### Cheat Codes` block. AI uses this CMD → schema mapping directly instead of discovering via `list_cheat_schemas`. Required cells: `CMD code` + `Schema name` — rows missing either are skipped.
>
> Distinct from `## Gameplay Commands` — cheats are test-setup helpers; gameplay CMDs are real player-triggered actions.

| CMD code | Schema name | Purpose | Example args |
|---|---|---|---|
| <code> | CHEAT_<NAME> | <what it does> | <{ ... }> |

Example for piggy-bank:

| CMD code | Schema name | Purpose | Example args |
|---|---|---|---|
| 14056 | CHEAT_SUB_FEATURE | Trigger sub-feature config (PB range) | `{ subId: 30, value: 100000 }` |
| 14001 | CHEAT_SET_GOLD | Set player gold balance | `{ amount: 6000000 }` |
| 14002 | CHEAT_SET_LEVEL | Set player level | `{ level: 5 }` |

## Gameplay Commands

> OPTIONAL but RECOMMENDED for features with player-triggered API actions (smash piggy, claim reward, place bet, etc.). Parsed into `featureData.gameplayCommands` and folded into the AI userPrompt as a `### Gameplay Commands` block. The TC generator emits **one API negative test per row whose `Error if invalid` column is non-empty**: drive the game to violate `Valid states`, send the CMD, assert the listed error code WITHOUT state mutation. 5-col table; rows with <5 cells or missing `CMD code`/`Name` are skipped; section omitted entirely when no rows.
>
> Distinct from `## Cheat Codes` — gameplay CMDs are real player-triggered actions; cheats are test-setup helpers.

| CMD code | Name | Payload | Valid states | Error if invalid |
|---|---|---|---|---|
| <code> | <action name> | <{ fields }> | <state tag list> | <error code, or empty to skip negative test> |

Example schema for piggy-bank (replace placeholders with real CMD codes from `pusoy-sub-th-server/.../piggy_v3/cmd/`):

| CMD code | Name | Payload | Valid states | Error if invalid |
|---|---|---|---|---|
| 14010 | smashPiggy | `{ piggyId }` | `piggy-bank.full` | `ERROR_PIGGY_NOT_FULL` |
| 14011 | claimReward | `{ piggyId }` | `piggy-bank.smashed` | `ERROR_PIGGY_NOT_SMASHED` |

## Notes

Free text. Non-obvious gotchas, version differences, related features, helper function names — anything the AI generator should know but doesn't fit elsewhere. This heading is OPTIONAL and shows in the Outline as a feature; omit if you don't have notes to add.

## Open Questions

> **RECOMMENDED when `Derived from = source` or `hybrid`** — human-only. Source code answers WHAT is implemented but not WHY or WHETHER it matches design intent. Park those gaps here so designer/PM has a single place to sign off before the doc is treated as authoritative.
>
> ⚠️ **Not parsed by the backend today.** AI does NOT skip TCs for unchecked items — it will emit TCs based on whatever's in `## Test Suggestions` + scenario H2s. To actually block generation, REMOVE the corresponding bullet/scenario until the question is resolved. Future enhancement: parser + AI prompt instruction to honor this section.
>
> ℹ️ **FE auto-hides the per-row Gen TC button on this section** (classifier tags it `featureRole='spec'`).

- [ ] <question — e.g. "Should GOLDEN wedge on the normal wheel also broadcast, or is the super-only broadcast intentional?">
- [ ] <question — e.g. "Is `timeDelayBroadcast = 60s` the production value or a debug override?">

---

## Anti-Duplication Rules (MANDATORY — applies during authoring)

> **Why this section exists.** Doc-level `Generate Game UI TCs` fan-outs 1 LLM call per scenario H2 with `concurrency=3` (queue `gdd-scenario-tc-gen`). Each job sees only its own scenario text — no sibling-scenario context. Without explicit doc discipline, scenarios with overlapping REQs collapse onto each other (real incident on `piggy-bank-2024`: 46 generated TCs → 14 duplicates = 30% waste). The 5 rules below are derived from that incident's root-cause analysis. Following them at authoring time prevents the duplication from happening in the first place — the BE dedup block (`### EXISTING TCs`) is a safety net, not a license to write overlapping scenarios.

### Rule A — One REQ belongs to exactly one scenario H2

If REQ-X appears in scenario `tích luỹ`, it MUST NOT appear in scenario `full state` even partially. When a REQ describes a transition between two scenarios (e.g. "khi tích luỹ + đầy capMax → enter FULL"), pick the scenario that OWNS the transition (here: `full state enter`) and put the REQ there. The other scenario references it via `### Out of scope`:

```markdown
### Out of scope
- Cap clamp khi `Δ_raw > capMax - cur` — covered bởi `cap-clamp-on-overflow`.
- Full state UI (banner + countdown) — covered bởi `full-state-banner`.
```

Anti-pattern that produced duplicates:
- Scenario `tích luỹ` REQ-03: `"When curPointAccumulated + Δpiggy > capMax, server clamp delta"` ← belongs to scenario `cap-clamp`
- Scenario `tích luỹ` REQ-08: `"When stake < minStakeForAccumulation, Δpiggy == 0"` ← belongs to scenario `low-stake-blocked`

Result: 3 separate scenarios all emitted "low-stake" TCs because the REQ was visible in all of them.

### Rule B — Scenario H2 scope MUST be narrow (≤ 6 REQs, single user flow)

A scenario H2 with > 6 REQs is a sign you're describing multiple flows. Split it. As a heuristic, if you can describe the scenario in ONE sentence ("when X happens, Y is observed"), it's narrow enough. If you need conjunctions like "and also when ... then ..." in the description, split.

Anti-pattern that produced duplicates:
- Scenario `full state & countdown timer` had 6 REQs covering: enter full banner + icon tooltip + no-accumulate + countdown reset + tích lại từ đầu. LLM emitted 4-5 TCs and several collapsed with scenarios `tích luỹ` and `update-and-regen` which also mentioned related state transitions.

Fix: split into `full-state-enter-banner` / `full-state-no-accumulate` / `full-state-countdown-expire` — each with 2-3 REQs.

### Rule C — Component ownership stated in `> UI folder` blockquote, with anti-confusion note when needed

LLM can confuse which popup owns which node (e.g. `btnDetails` is on `GUIPBMainV2`, NOT `GUIPBHelpV2`; LLM emitted steps like `"Tap btnDetails trên GUIPBHelpV2"` repeatedly). When two popups have overlapping node names or are used in the same flow, add an explicit anti-confusion line in the blockquote:

```markdown
> **Component ownership rõ ràng:** `btnDetails` nằm TRÊN `GUIPBMainV2`, KHÔNG phải trên `GUIPBHelpV2`. Bất kỳ TC nào viết step `"Tap btnDetails trên GUIPBHelpV2"` là SAI.
```

### Rule D — `## Test Suggestions` MUST be scope-tagged per scenario

The full `## Test Suggestions` list is folded into `featureData` and visible to EVERY scenario LLM call. Without scope tags, an LLM processing scenario `buy flow` can pick a bullet from scenario `locked state` and emit it as a `buy flow` TC.

Format MUST be:

```markdown
**`[<scenario-slug>]`** — chỉ scenario `<full H2 title>`:
- <test idea 1>
- <test idea 2>
```

With a preamble:

```markdown
> **SCOPE-STRICT.** Mỗi bullet có prefix `[<scenario-slug>]` chỉ định scenario H2 mà bullet đó thuộc về. AI generator MUST chỉ dùng bullet có cùng scope với scenario H2 đang xử lý — bỏ qua bullet không cùng scope. KHÔNG emit TC từ bullet thuộc scenario khác.
```

Anti-pattern: a flat bullet list of 70+ items with no scope prefix produces 4+ cross-scenario duplicate TCs.

### Rule E — Description of scenario H2 MUST NOT cite negative state from a sibling scenario

The H2 body prose is grounding context for the LLM. If scenario `unlocked-enough-rounds` description mentions `"when roundsPlayed < playRoundsRequired"` as a contrast, the LLM may emit a "what happens when roundsPlayed < playRoundsRequired" TC inside this scenario — which collides with scenario `unlocked-no-rounds`.

Anti-pattern from the production incident:
- Scenario `đủ x' ván` REQ-02 wrote: `"When ... AND roundsPlayed < playRoundsRequired AND user taps PB icon, GUIPBHelpV2 mở"` — this case BELONGS to scenario `chưa đủ x' ván`. The LLM emitted `PST-1179` (open help when `roundsPlayed < playRoundsRequired`) inside the `đủ x' ván` scenario, duplicating `PST-1172` from the correct scenario.

Fix: state only the POSITIVE case in REQs. For contrasts, refer to the sibling scenario in `### Out of scope`:

```markdown
### Out of scope
- Khi `roundsPlayed < playRoundsRequired` (mở `GUIPBHelpV2`) — covered bởi `chưa-đủ-x'-ván`.
```

### Rule F — Every node referenced in REQs MUST exist in `ui-nodes/<folder>/*.json` dump

LLM cannot drive a node that isn't in the dump. The grounding block fed to the LLM is derived live from `ui-nodes/`; any node name referenced in a REQ that isn't in that dump triggers the skill's "missing node → emit BLOCKED TC" fallback ([`PROMPT_GENERATE_TCS.md` §GROUNDING RULES](../../p26005_ztest_backend/skills/ztest-game-tc-generator/PROMPT_GENERATE_TCS.md)). Each missing-node REQ produces one BLOCKED TC row, which QC must triage and delete.

Anti-pattern from the production incident:
- `feature-piggy-bank-2024.md` `buy flow` scenario had REQs naming `GUIChooseNetwork`, `GUIConfirm`, `btnClaim`, `BaseGUIConfirm` — none of which were in `ui-nodes/piggy-bank-v2/`. Result: 8 BLOCKED TCs (`PST-1281`, `PST-1296..1299`, etc.) all saying "missing X — re-dump first". Same root cause for `locked state` referencing `imgLocked`, `imgIconLock`, `iconPiggy` not in dump.

Authoring discipline:
1. **Before writing a REQ**, grep the relevant `ui-nodes/<folder>/*.json` files: `grep -oE '"name":\s*"[a-zA-Z_]+[a-zA-Z0-9_]*"' ui-nodes/<folder>/*.json | sort -u`.
2. If a needed node is missing, EITHER:
   - (a) Remove the REQ and add an `Open Questions → Re-dump cần thiết` item naming the missing node + which scene/popup needs dumping, OR
   - (b) Reword the REQ to assert via observable proxy (e.g. instead of "verify imgLocked overlay visible", use "verify `GUIPBMainV2` KHÔNG mở khi tap").
3. **Never write REQs referencing planned-but-not-yet-dumped nodes.** A scenario with 4 REQs referencing 4 missing nodes will produce 4 BLOCKED TCs — pure waste.

### Rule G — `### Out of scope` items are SKIP instructions, not TC seeds

The `### Out of scope` block is INSTRUCTIONAL CONTEXT telling the LLM what NOT to test in this scenario. Items there should be **silently ignored** by the LLM, not emitted as BLOCKED TCs.

Anti-pattern from the production incident:
- `feature-piggy-bank-2024.md` `buy flow` `### Out of scope` listed `Payment gateway IAP / webpay internals — covered bởi iap feature doc` and `Gold animation on wallet.gold increase — UX`. LLM emitted `PST-1303 "BLOCKED: Out of scope — Payment gateway flow covered by iap feature doc"` and `PST-1304 "BLOCKED: Out of scope — Gold animation ... UX"` — duplicating the doc's own out-of-scope declaration as TC rows. 5 such rows total = 5 wasted TC slots.

Authoring discipline:
1. **`### Out of scope` items MUST be phrased as negatives** (X is NOT in scope) and have a pointer to where it IS covered (sibling scenario / other feature doc / "UX-only" / "backend-only"). Don't phrase as an open question or unanswered ask — LLM may interpret "Should we test X?" as "we need a TC for X".
2. **Don't restate an out-of-scope item as a `## Test Suggestions` bullet** — even with `[skip]` tag, LLM may still emit a BLOCKED row. Pure removal from suggestions is the correct action.
3. **The skill prompt (BE 0.49.4+) actively blocks this**: `PROMPT_GENERATE_TCS.md §BLOCKED TC RULES` rule (3) says "NEVER emit BLOCKED for items listed under `### Out of scope`". Doc still needs to phrase out-of-scope items as negatives to give the skill rule a clear signal.
nj
---

## Authoring checklist

### Doc-level (once per file)

- [ ] H1 is exactly `# Game Feature: <kebab-folder-name>` (lowercase, no spaces)
- [ ] `## Source of Truth` declares `Derived from`, `Last verified`, and `Verified by`
- [ ] At least one scenario H2 between the H1 and the spec sections
- [ ] `## Popups` table is non-empty (per-feature endpoint rejects 400 on empty; doc-level flow downgrades to a coverage warning)
- [ ] `## State Matrix` table is non-empty (drives `coveredStates[]` assertion)
- [ ] `## Test Suggestions` has one bullet per intended TC AND every bullet has a `**[scenario-slug]**` scope prefix per Rule D (LLM filters bullets by scope at gen time; flat list produces cross-scenario dup TCs)
- [ ] `## Suite Flow` chains TCs end-to-end on a clean account; ends with `resetAccount()`
- [ ] `## UI States` table documents the state tags referenced by the feature's TCs
- [ ] `## Config Reference` lists the JSON paths the feature depends on (enables formula tests)
- [ ] `## Cheat Codes` lists test-setup CMDs with matching `CHEAT_*` schemas (reduces AI guessing)
- [ ] `## Gameplay Commands` lists player-triggered API CMDs with `Valid states` + `Error if invalid` (auto-emits API negative TCs)
- [ ] `## Open Questions` is reviewed — any unchecked item should have its scenario/bullet removed until resolved
- [ ] Filenames in references match files under `test_scripts/<folder-name>/`
- [ ] Re-upload with the same filename creates a new version; verify in FE you've switched to the new doc (versionNo bump) before clicking **Generate Game UI TCs**

### Per scenario H2 (must pass for each one — readiness LLM scores each in isolation)

- [ ] Title is `<folder> — <scenario>` form so the readiness `matchFolder` fuzzy-check (Levenshtein ≤ 2) has a grounding noun. Never name a scenario after a bare state constant like `Locked state` or `WAITING_BUY_SUPER`.
- [ ] First blockquote after the title is `> UI folder: ui-nodes/<folder>/. Components: <node1>, <node2>, ...` — cites the folder AND lists ≥ 3 node names from `ui-nodes/<folder>/*.json` verbatim. Drives `featureScopeAndGrounding` (weight 40).
- [ ] `### Requirements` block has ≥ 3 atomic `REQ-XX` lines in "When …, the system …" shape. Each predicate field appears in `### Data Model`; each node ref appears in the `> UI folder` blockquote. Drives `requirements` (weight 35).
- [ ] `### Data Model / Game State` block lists every field referenced in REQ predicates with `name: type — semantic. Source: <path>` format. Drives `dataModelAndExcludes` (weight 25).
- [ ] `### Out of scope` block has ≥ 3 concrete non-goals (cross-feature pointer, engine/UX, backend concern). Drives `dataModelAndExcludes` (weight 25).
- [ ] `- Refs:` bullet preserved in the legacy bullet block so per-scenario `featureData` scoping (Refs > body token > full fallback) still tightens correctly.
- [ ] **Anti-Duplication Rule A**: every REQ belongs to exactly one scenario (no REQ overlap with sibling scenarios — cross-references go in `### Out of scope`).
- [ ] **Anti-Duplication Rule B**: ≤ 6 REQs per scenario, single user flow describable in one sentence (else split into multiple H2).
- [ ] **Anti-Duplication Rule C**: `> UI folder` blockquote lists exact component ownership; add explicit anti-confusion note when nodes are shared across popups (e.g. "btnDetails on GUIPBMainV2, NOT GUIPBHelpV2").
- [ ] **Anti-Duplication Rule E**: REQs and body prose describe only POSITIVE cases for this scenario; negative / contrast cases referenced via `### Out of scope` with `— covered bởi <sibling-scenario-slug>` pointer.
- [ ] **Anti-BLOCKED Rule F**: every node name referenced in REQs / steps EXISTS in `ui-nodes/<folder>/*.json` dump. If a REQ references a missing node, EITHER (a) remove that REQ and add an `Open Questions` re-dump item, OR (b) reword the REQ to use only nodes that exist. Goal: avoid BLOCKED TCs (LLM emits one per missing-node REQ; 4 missing-node REQs → 4 BLOCKED rows = waste).
- [ ] **Anti-BLOCKED Rule G**: `### Out of scope` items are INSTRUCTIONS to SKIP, not TC seeds. Never restate an out-of-scope item as a positive ask elsewhere in the scenario — if you do, LLM may emit a BLOCKED TC documenting the out-of-scope item ("BLOCKED: Out of scope — Payment gateway covered by iap feature"). Out-of-scope is a signal to NOT emit anything, not to emit a refusal row.

### Estimating readiness score before upload

> Self-rubric: for each scenario H2, mentally score against the 3 categories. Weighted = `(scope × 40 + req × 35 + data × 25) / 100`. Status: `≥ 80 ready`, `50–79 has_gaps`, `< 50 insufficient`.

- [ ] Estimated readiness ≥ 50 for every scenario H2 (otherwise BE blocks `+ Gen TC` until fixed)
- [ ] Estimated readiness ≥ 80 for scenarios you want to ship without manual bypass
