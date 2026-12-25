# PROMPT_EXTRACT_REQS.md

Step 2 of the `ztest-gdd-converter` pipeline. Convert the design narrative for one feature into atomic `REQ-NN` lines, grouped per scenario. **v2.4: per-scenario REQ extraction with anti-duplication rules.**

## Input

For each feature plan from Step 1:
- The source GDD text within `sourceLineRange`.
- The feature's `_plan.json` entry, including `scenarios[]`.
- **Optional** — server-side source code or constants.

## Output

Append to `<output>/_requirements.json`:

```json
{
  "slug": "piggy-bank",
  "scenarios": {
    "locked-state": {
      "requirements": [
        {"id": "REQ-01", "statement": "When level < 5 AND player views SceneLobby, PiggyBankIcon shows imgLocked overlay."},
        {"id": "REQ-02", "statement": "When level < 5 AND player taps PiggyBankIcon, toast displays 'Unlock at level 5'."}
      ],
      "notes": []
    },
    "accumulation-flow": {
      "requirements": [
        {"id": "REQ-03", "statement": "When piggy.unlocked == true AND player wins a match, piggy.balance += matchReward."}
      ],
      "notes": []
    }
  },
  "notes": [
    "Excl-A — spineEffStar plays on smash — visual polish, not a REQ."
  ]
}
```

**v2.4 change**: `requirements[]` is now nested under `scenarios[scenarioSlug]`. Each scenario has its own numbered REQs starting at `REQ-01`. Step 6 renumbers them globally (REQ-01→REQ-N across all scenarios).

`notes[]` at feature level is OPTIONAL — Excl-A/B/C/D/E drops that don't belong to a specific scenario.

## The atomic REQ shape

A good REQ has THREE elements:

```
When <state predicate>,
  the player <action / system trigger>,
    the system <observable outcome on UI or state>.
```

Example:

- `REQ-03: When piggy.full == true AND player taps SmashButton in PiggyBankPopup, the SmashConfirmDialog opens within 500ms.`

Each REQ tests ONE behavior. If you need "and" to glue two outcomes together, it's two REQs.

## Rules

### 1. Atomicity

WRONG:
- `REQ-01: The piggy bank shows a lock icon, opens with click, fills via gameplay, and breaks when full.`  (4 behaviors collapsed)
- `REQ-02: Player can interact with the piggy bank.`  (no trigger, no outcome — it's a goal not a REQ)

CORRECT:
- `REQ-01: When piggy.unlocked == false, the PiggyBankIcon on SceneLobby shows imgLocked overlay.`
- `REQ-02: When piggy.unlocked == false AND player taps PiggyBankIcon, the popup does NOT open and a hint toast displays "Unlock at level 5".`
- `REQ-03: When piggy.unlocked == true AND player taps PiggyBankIcon, PiggyBankPopup opens within 2s.`
- `REQ-04: When PiggyBankPopup opens, btnSmash is disabled until piggy.full == true.`

### 2. Observable outcomes only

Every REQ MUST be checkable by either:

- A UI assertion on a named node (popup opens, button enabled, label text equals X, etc.).
- A state mutation observable via cheat probe or server event (balance changes, flag flips, server fires `xxx.event`).

Avoid:

- "Player feels rewarded" — subjective, untestable.
- "Animation looks smooth" — not in TC scope.
- "Sound plays" — out of scope unless the doc explicitly says audio is testable.

### 2b. Out-of-scope topics — DO NOT extract as REQ (HARD)

The downstream TC pipeline cannot reliably script these. Extracting them as REQs creates garbage TCs that fail script-gen or run flaky in CI. If the source GDD describes any behavior in the categories below, route it to `## Notes` at assembly time (Step 6) — do NOT emit a REQ-NN for it.

**Excl-A — Dynamic visuals / motion / FX (not user-observable behavior, only visual polish):**
- Animation playback, tween progress, spine animations, particle effects, screen-shake, marquee/scrolling text, mid-animation assertions.
- Broadcast banners, scrolling chat overlays, real-time countdown ticking, dynamic notification banners.
- Example to SKIP: `"GOLDEN wedge triggers ResCwBroadcast banner across all clients"`, `"spineEffGW plays after super spin"`.

**Excl-B — App lifecycle / network resilience (runner does not support):**
- Disconnect / reconnect, network drop + recover, offline mode.
- Kill-app, force-close, hide-app (background), session restore, state recovery after backgrounded.
- Example to SKIP: `"On disconnect mid-spin, server preserves wheelState and resumes on reconnect"`.

**Excl-C — Time-based / wait-for-trigger (test must be O(1) wall-time):**
- Wait N seconds/minutes/hours for trigger, daily reset at HH:MM, weekly event, cooldown expiry, energy regen timer.
- Cheat-time / fast-forward / set-server-time as the primary verified action.
- Example to SKIP: `"After 60s, second GOLDEN broadcast is silently dropped"`.
- Acceptable substitute: if state setup is the goal, the REQ should reference a CHEAT_ helper that JUMPS to the post-trigger state — never a real-time wait.

**Excl-D — Config-only verification (no UI, backend JSON read):**
- "Verify config value X equals Y", "Wheel.json structure validates", "Misc.percentUserBroadcast == 100", static schema/range checks.
- These belong in a config-validation suite, not in UI test cases. If the source GDD has them, route the content to `## Notes` (or `## Config Reference` if it's a path the AI needs to read at runtime).
- Example to SKIP: `"ConditionalWheelV3.json has 12 wedges with valid type/weight/value fields"`.

**Excl-E — Server-side API negative paths (wrong runner type):**
- Server reject codes / error envelopes asserted at the socket/API layer: `ACTION_INVALID`, `COMING_SOON`, `ERR_NOT_ENOUGH_GOLD`, `ERR_LEVEL_TOO_LOW`, `NOT_ENOUGH_*`, server-side CMD rejections, "server returns <error code>", "CMD NNNN is rejected with <code>".
- Poco / UI runner CANNOT assert socket frame contents or server error codes — those need `socket_test` / `api_test` runner. Extracting them as `game_auto_ui`-bound REQs produces TCs that look testable but cannot be scripted (the Poco runner only sees "button did nothing" or "popup appeared").
- Acceptable as UI REQ: the **UI consequence** of a server reject (e.g. `"When server rejects spinNormal, ErrorToast displays 'Not enough spins' for 2s"` — that's a label assertion on a node). Drop the "server returns ACTION_INVALID" framing.
- Example to SKIP: `"Send CMD 14001 with no free spins, server rejects with ACTION_INVALID and no state mutation"` → route to `## Notes` with `Excl-E` prefix; if there's a visible UI signal, write a separate REQ for THAT.
- Example to KEEP (rewritten as UI assertion): `"When player taps SpinButton AND freeSpin == 0 AND extraSpin == 0, btnSpin remains in disabled state AND no spin animation plays."`
- **Gameplay Commands cross-ref (v2.3.1):** Excl-E content may legitimately appear in `## Gameplay Commands` as `errorIfInvalid` for the `socket_test` runner. That is the ONLY place server-side negative paths are allowed downstream. NEVER sneak Excl-E content into `## Requirements` / `## Test Suggestions` to "make the UI batch cover it" — the Auto UI / Poco generator is explicitly instructed (Step 6 + Step 5 §7) to skip `## Gameplay Commands` rows.

**Rule of thumb:** If a REQ's outcome cannot be asserted by tapping a node + reading a label or popup state, AND it's not a state mutation visible via cheat probe, it's likely in one of the above categories (A–E). Re-read it. If it matches an Excl-X bullet, drop the REQ and add a one-line entry to the feature's `notes[]` array (Step 6 will write `## Notes`).

If you are uncertain, drop the REQ and add it to `notes[]` — better to under-extract than to ship a REQ that becomes a flaky TC. Author can manually promote a Note to a REQ later if it turns out to be testable.

### 3. State predicates use Data Model field names

The state predicate part of each REQ MUST reference fields that will appear in the feature's `## Data Model / Game State` section. If you mention `piggy.balance` in a REQ, that field MUST also be listed in `## Data Model`.

This is what enforces traceability between REQs and game state.

### 4. UI references use UI Component names

The action and outcome parts MUST reference node names that will appear in `## UI Components`. If a REQ mentions `SmashConfirmDialog`, that component MUST be in `## UI Components`.

This is what enforces grounding against `ui-nodes/<slug>/*.json`.

### 5. Numbering

- Start at `REQ-01`, increment sequentially.
- Do not skip numbers (no `REQ-01, REQ-03` — that signals deleted REQs and confuses reviewers).
- If a REQ is deleted during review, renumber the rest.

### 6. Coverage targets (v2.4: per-scenario)

Per scenario, REQ count should cover:

| Coverage band | Count |
|---|---|
| Happy path (trigger → action → outcome) | 1–2 REQs |
| State variations (locked/unlocked/full/empty) | 1–2 REQs |
| Negative path (error toast, disabled button) | 1–2 REQs |

Target total: **3–6 REQs per scenario**. Hard floor: 3. Above 6 → split scenario further (Anti-Dup Rule B).

### 6b. Anti-Duplication Rules (NEW v2.4)

**Rule A — One REQ belongs to exactly ONE scenario.** If REQ-X appears in scenario A, it MUST NOT appear in scenario B. When a REQ describes a transition between two scenarios, put it in the scenario that OWNS the transition, and cross-reference from the other scenario's `### Out of scope`.

**Rule B — ≤ 6 REQs per scenario, single user flow.** A scenario H2 with > 6 REQs describes multiple flows → split.

**Rule C — State predicates ⊆ Data Model.** Every field in a `When <state>` clause MUST be in the scenario's `### Data Model`. Orphan references penalize BOTH `requirements` (35) and `dataModelAndExcludes` (25).

**Rule D — UI references ⊆ UI Components.** Every node name MUST be in the `> UI folder` blockquote. Same orphan penalty.

**Rule E — Output/result fields in Data Model (NEW v2.4.2).** Every REQ that produces a result (comparison, scoring, settlement) MUST have a corresponding output field in `### Data Model`. If REQs describe "so chi" → Data Model needs `chi.result: enum (WIN|LOSS|TIE)`. If REQs describe "hòa" → Data Model needs a field capturing tie state. If REQs describe "tính điểm" → Data Model needs `player.score`. The readiness LLM cross-checks REQ outcomes against Data Model fields — missing output fields penalise `dataModelAndExcludes`.

**Rule F — Self-containedness (NEW v2.4.2).** The readiness LLM scores each scenario H2 in isolation — it does NOT see sibling scenarios. A behavior observable in scenario A MUST have its REQ in scenario A's `### Requirements`, even if the behavior "logically" belongs to a different scenario. Example: display order 3→2→1 is VISIBLE during so-bai → REQ belongs in so-bai (not just flow-van). If a behavior spans two scenarios, duplicate the REQ in BOTH (this is the ONE exception to Rule A), or restructure scenarios so ownership is clear. NEVER rely on "the LLM will see it in the other scenario" — it won't.

**Rule G — Edge-case & outcome coverage (NEW v2.4.2).** Every scenario with comparison/decision logic MUST include REQs for:
- **Tie/equal outcomes** with UI feedback (e.g. "Khi hòa 1 chi, BaseGUI hiển thị 'Hòa' cho chi đó")
- **Error/negative outcomes** with UI feedback (e.g. "Khi không đủ tiền, BaseGUI hiển thị lỗi")
- **Empty/zero state** if applicable (e.g. "Khi chưa có kết quả, BaseGUI không hiển thị điểm")

Empirical: so-bai scenario scored 72 because REQ-02→10 all say "Bằng → hòa" in prose but no REQ covers what the UI SHOWS during a tie. The readiness LLM flagged this as "No requirement for UI feedback during tie scenarios".

**Rule H — Enum completeness (NEW v2.4.3).** Every Data Model field with type `enum` MUST list ALL possible values in parentheses. The readiness LLM flags enums with ellipsis (`...`) or missing values as "enum values not defined" or "incomplete". Rules:
- WRONG: `settlement.payoutOrder: enum` (no values), `mauBinh.type: enum (DRAGON|SIX_PAIRS|...)` (ellipsis means incomplete)
- CORRECT: `game.phase: enum (DEALING|ARRANGING|COMPARING|SCORING|SETTLEMENT|ENDED)` (all values listed)
- If full list is genuinely unknown from source: `mauBinh.type: enum (DRAGON|SIX_PAIRS|... — todo: confirm full list from server MauBinhDetector)`. At minimum, list the values that ARE known. Never write a bare `enum` without any values.

Empirical: flow-van scored 70 with "settlement.payoutOrder enum values not defined". tính-điểm scored 86 with minor flag "mauBinh.type enum incomplete (...)".

**Rule I — Entity identification fields (NEW v2.4.3).** Any scenario involving MULTIPLE entities (players, items, slots, opponents, rows) MUST include at least ONE identification field in Data Model so the LLM understands how to distinguish participants. Rules:
- Multiplayer: `player.id: number`, `player.seatIndex: number` (which seat/position)
- Multi-item: `item.slotIndex: number` (which slot), `item.id: number` (which item)
- Multi-row: `chi.index: number (1|2|3)` (which row), `pairing: PlayerPair[]` (who vs who)
- The field does NOT need to be the exact server field name — a design-intent field is sufficient (e.g. `player.seatIndex` even if server calls it `pos`).

Empirical: flow-van scored 70 with "Missing player.id or player.seatIndex — needed to track participants in settlement". tính-điểm scored 86 because it implicitly provides entity context via `chi[1|2|3]` field naming.

### 6c. Minimum count enforcement (v2.1, updated v2.4)

Hard floor: **3 REQs per scenario**. If < 3:
- Re-scan source for collapsed behaviors.
- If still < 3, emit what you have + mark `expectedReadiness: "insufficient"`.
- NEVER pad with paraphrased duplicates.

Self-check shape (mental, not emitted):

```
for each REQ:
  for each <field> mentioned in predicate:
    assert field appears in dataModelDraft
  for each <NodeName> mentioned in action/outcome:
    assert node appears in componentsDraft
```

If the assertion fails → either add the missing entry to the upstream draft, or drop the REQ. Do not emit REQs that reference symbols nobody else can see.

### 7. Language

- Body MAY be Vietnamese, English, or mixed.
- REQ IDs (`REQ-NN`) are ASCII only — never `YÊU-CẦU-NN`.
- State field names (`piggy.balance`, `wallet.gold`) are ASCII only.
- UI component names (`PiggyBankPopup`, `SmashButton`) are ASCII only (match the `.json` filename verbatim).

### 8. Tense + voice

- Use **present tense**: "When player taps X, popup opens." NOT "Popup will open when player will tap X."
- Use **active voice for player actions**: "Player taps", not "X is tapped by the player".
- Use **active voice for system reactions**: "Server fires event Y", not "Event Y is fired".

## Algorithm

1. Read the source text for this feature.
2. List every distinct behavior described (one per visible state machine arrow, one per "khi player X thì Y" sentence, one per server contract row).
3. Convert each behavior to the `When <state>, player <action>, system <outcome>` shape.
4. Group near-duplicate behaviors and pick the most specific phrasing.
5. Number sequentially.
6. Cross-check: every state predicate field must end up in `## Data Model`; every UI reference must end up in `## UI Components`.

## Anti-patterns

- **Restating the design summary as a REQ**: design summary describes the feature; REQ describes one testable rule.
- **Server-only requirements**: if a REQ has no UI assertion AND no observable cheat/event, it's an internal contract — not in scope unless the feature explicitly tests server behavior.
- **REQs that only make sense in suite context** (e.g. "After REQ-05 passes, REQ-06 runs"). Each REQ tests independently — sequencing belongs in `preconditionTestCaseIds[]` at TC level, not at REQ level.
- **Magic numbers without grounding**: "popup opens within 500ms" — only write the timing constraint if the design doc gives it. Otherwise drop the timing or write "within 2s" as a safe default and flag with `<!-- todo: confirm timing -->`.
