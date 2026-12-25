# PROMPT_MAP_UI_COMPONENTS.md

Step 3 of the `ztest-gdd-converter` pipeline. Resolve design-layer names (e.g. `imgLocked`, `btnSmash`, `lbTimeLeft`) against real `ui-nodes/<slug>/*.json` files dumped from the live game build.

## Input

For each feature:
- The source GDD text within `sourceLineRange`.
- The REQs from Step 2 (each REQ may reference UI nodes — those references are candidates).
- The contents of `ui-nodes/<slug>/` if it exists. List of `.json` files = the **authoritative** node vocabulary.
- **CRITICAL (v2.4.1):** Read `_meta.cocosClass` from each `.json` file. Use THAT value as the component `name`, NOT the filename. The BE `readFolderComponents()` extracts `_meta.cocosClass` (fallback: basename without folder prefix). Mismatched names → LLM cannot verify components → readiness `featureScopeAndGrounding` penalised. Example real data from `test-ui-game-pusoydn-th/ui-nodes/game-scene/`:

## Output

Append to `<output>/_components.json`:

> **v2.4.1 CRITICAL:** Component `name` MUST be the `_meta.cocosClass` value from the `.json` file, NOT a name derived from the filename. Example from `test-ui-game-pusoydn-th/ui-nodes/game-scene/`:
> ```
> Filename                  →  _meta.cocosClass  →  Use THIS name
> ────────────────────────────────────────────────────────────
> game-scene-base-gui.json  →  BaseGUI           →  `BaseGUI`
> game-scene-gui-rank-card.json → GUIRankCard     →  `GUIRankCard`
> game-scene-table.json     →  table             →  `table`
> ```
> WRONG: `GameSceneBaseGui` (derived from filename). CORRECT: `BaseGUI` (from `_meta.cocosClass`). The BE `readFolderComponents()` reads `_meta.cocosClass` — mismatched names cause readiness `featureScopeAndGrounding` penalty.

```json
{
  "slug": "piggy-bank",
  "uiFolderMatched": "ui-nodes/piggy-bank/",
  "components": [
    {
      "name": "PiggyBankIcon",
      "source": "ui-nodes/piggy-bank/PiggyBankIcon.json",
      "purpose": "Lobby icon entry point. Shows imgLocked overlay when piggy.unlocked == false."
    },
    {
      "name": "PiggyBankPopup",
      "source": "ui-nodes/piggy-bank/PiggyBankPopup.json",
      "purpose": "Main popup body. Hosts balance/cap labels and SmashButton."
    },
    {
      "name": "SmashConfirmDialog",
      "source": "ui-nodes/piggy-bank/SmashConfirmDialog.json",
      "purpose": "Yes/No prompt before smash. Opens only when piggy.full == true."
    }
  ],
  "todo": []
}
```

When the folder is missing:

```json
{
  "slug": "piggy-bank",
  "uiFolderMatched": null,
  "components": [],
  "todo": [
    "Dump ui-nodes for piggy-bank first: cd test-ui-game-*/ && node scripts/dump-ui-nodes.js 5003 --auto lobby"
  ]
}
```

When some referenced UI elements lack a `.json` file:

```json
{
  "slug": "piggy-bank",
  "uiFolderMatched": "ui-nodes/piggy-bank/",
  "components": [
    { "name": "PiggyBankPopup", "source": "ui-nodes/piggy-bank/PiggyBankPopup.json", "purpose": "..." }
  ],
  "todo": [
    "Design mentions 'BonusCoinShower' VFX but no node file under ui-nodes/piggy-bank/. Confirm correct node name after next dump, or remove from REQs."
  ]
}
```

## Rules

### 1. Authoritative vocabulary

The **only** valid UI component names are basenames of `.json` files under `ui-nodes/<slug>/`. Never invent. Never paraphrase. `SmashConfirmDialog.json` → component name `SmashConfirmDialog`.

If `ui-nodes/<slug>/` doesn't exist, emit `components: []` + `todo` and let the dev decide whether to dump first or drop the feature.

### 2. Design name → real name resolution

The design doc often uses non-canonical names: `pop-up xác nhận smash`, `bảng heo đất`, `nút smash`. Map these to real node names via:

1. **Exact match**: design says `PiggyBankPopup` and the file `PiggyBankPopup.json` exists → easy.
2. **Stem match**: design says `Piggy Bank Popup` (with spaces) → match `PiggyBankPopup.json` (kebab/pascal removed).
3. **Synonym match**: design says `bảng heo đất` → likely `PiggyBankPopup` (root popup). Confirm via the design's context paragraph.
4. **Best-effort**: if no clean match, prefer the most-specific node mentioned in the design's nearest paragraph. Annotate with `<!-- design said "X", mapped to Y -->` in the final assembly step.

Never invent a name to make the design wording fit.

### 3. Components vs sub-nodes

`ui-nodes/<slug>/*.json` files are usually **top-level popups, icons, dialogs**. Inner buttons (`btnSmash`, `lbTimeLeft`) are children of those nodes, not separate files. Convention:

- Top-level node → goes in `components[]` with full purpose description.
- Inner button referenced by a REQ → leave as text in the REQ body (e.g. `SmashButton inside PiggyBankPopup`). Do NOT add it to `components[]` unless it has its own `.json`.

If unclear which level the design intends, default to the top-level node — most TCs target popups/dialogs.

### 4. Coverage

Every UI reference appearing in the feature's REQs MUST be either:

- A name in `components[]`, OR
- An inner descendant explicitly written as `<ParentNode>.<childName>` in the REQ body.

After Step 3, cross-check: scan REQs for capitalised names, ensure each is reachable from `components[]`. Add to `todo` if not.

### 5. Cap

Limit `components[]` to **≤ 12 top-level nodes**. If a feature legitimately uses more, split it in Step 1's re-plan.

### 6. Purpose field

For each component, write 1–2 sentences naming:
- **What** the node renders (icon, popup, dialog, label, button cluster).
- **When** it's relevant (state condition that gates its visibility or interaction).

This drives the readiness LLM's `featureScopeAndGrounding` score. Vague purposes ("the popup") fail the score.

## Algorithm

1. Check if `ui-nodes/<slug>/` exists.
2. If not → emit empty `components[]` + clear `todo` action item. Stop.
3. List all `.json` filenames under `ui-nodes/<slug>/`.
4. Read the feature's REQs and source text. Extract every PascalCase / Capitalized noun likely to be a UI node.
5. Match each candidate to a `.json` file using exact → stem → synonym matching.
6. For unmatched references, add a `todo` entry.
7. For each matched component, write the `purpose` field grounded in the design text.
8. Sort `components[]` by appearance order in the user flow (entry icon first, then main popup, then dialogs, then result dialogs).

## Anti-patterns

- **Listing every .json file as a component.** Only list components that REQs reference or that are visible to the player in the feature flow. A node existing in the dump folder doesn't make it part of THIS feature.
- **Adding components nobody references.** Bloats `## UI Components`, dilutes the readiness score. Drop unused nodes.
- **Inventing canonical names.** If design wording can't be mapped, set a `todo` — never guess.
- **Inline purpose strings like "the X popup".** Always describe what triggers visibility and what it contains.
