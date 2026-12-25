# Game Feature: piggy-bank

> Auto-converted from `sample-match3-gdd.md` via `ztest-gdd-converter` v1.2.0.
> Source range: lines 49–84. Review the REQs + UI Components + Popups + Gameplay Commands before uploading to ZTest.
>
> ⚠ **This is a FICTIONAL match-3 sample for documentation purposes.** It demonstrates the v1.1 output shape end-to-end, but the Cocos class names (`PiggyBankIcon`, `PiggyBankPopup`, …), the `## UI Components` items, the State Matrix helper names (`cheatPiggyAddPoints`), and the Cheat Codes rows are illustrative only. Real game teams MUST source these from:
>
> - `## Popups` → Cocos class + `parentScene` from the game repo's `ui-nodes/_mapping.json` (Step 5 input `mappingJsonPath`). Real Pusoy class names look like `BaseGUI`, `BaseGUIHelp`, `GUIShopV5` — engine-named, not feature-named.
> - `## UI Components` → exact `.json` filenames under `ui-nodes/<slug>/*.json` produced by `scripts/dump-ui-nodes.js`. These are node names (`imgLocked`, `lbSaveValue`, `btnSmash`), NOT popup class names — they're a different layer than `## Popups`.
> - `## State Matrix` `cmd` column → helper names derived from `CHEAT_<NAME>` schemas via `cheatCodeToHelperName()` (e.g. `CHEAT_SUB_FEATURE` → `cheatSubFeature`). Do NOT invent helper names like `cheatPiggyAddPoints`.
> - `## Cheat Codes` → rows MUST be filtered from the project's `api_specs` catalog snapshot (Step 5 input `cheatCatalogPath`). Inventing CMD codes triggers `EVIDENCE_CHEAT_NOT_IN_CATALOG` rejections at TC coercion time.
>
> The parser accepts everything below regardless (it only validates structure, not semantics), so this file would upload + score `ready` + enable `+ Gen TC` — but the generated TCs would reference nodes/cheats that don't exist in a real game project. Replace each section with real data before relying on it.

## Scope

Piggy Bank là cơ chế tích luỹ phần thưởng phụ trên lobby. Mở khoá ở level 5 qua cutscene, tích luỹ qua mỗi match thắng (server-credited), đạt cap `piggy.cap` thì vào full state, player smash để claim reward và reset balance về 0.

UI folder: `ui-nodes/piggy-bank/`.

## UI Components

- `PiggyBankIcon` — Icon trên SceneLobby. Render `imgLocked` overlay khi `piggy.unlocked == false`, render `imgFullGlow` khi `piggy.full == true`.
- `PiggyBankPopup` — Popup chính. Hiển thị balance + cap. Chỉ mở khi `piggy.unlocked == true`.
- `SmashButton` — Nút trong PiggyBankPopup. Disabled cho đến khi `piggy.full == true`.
- `SmashConfirmDialog` — Yes/No prompt confirm smash. Mở từ SmashButton.
- `RewardClaimDialog` — Hiển thị reward array sau khi smash confirm. Đóng → player nhận reward.

## Requirements

- `REQ-01`: When `level < 5` AND player views SceneLobby, PiggyBankIcon shows `imgLocked` overlay.
- `REQ-02`: When `level < 5` AND player taps PiggyBankIcon, no popup opens and a toast displays "Mở khoá ở level 5".
- `REQ-03`: When `level >= 5` AND `piggy.unlocked == false` AND player opens SceneLobby, the unlock cutscene plays and `piggy.unlocked` becomes true with `piggy.balance = 0`.
- `REQ-04`: When `piggy.unlocked == true` AND `piggy.balance < piggy.cap` AND player wins a match, server credits `piggy.balance += matchReward` and fires event `piggy.accumulated`.
- `REQ-05`: When server fires `piggy.accumulated`, the PiggyBankIcon balance label updates within 1s.
- `REQ-06`: When `piggy.balance >= piggy.cap`, server clamps `piggy.balance = piggy.cap` and sets `piggy.full = true`.
- `REQ-07`: When `piggy.full == true`, PiggyBankIcon shows `imgFullGlow` effect.
- `REQ-08`: When `piggy.unlocked == true` AND player taps PiggyBankIcon, PiggyBankPopup opens within 2s.
- `REQ-09`: When PiggyBankPopup opens, SmashButton is disabled while `piggy.full == false`.
- `REQ-10`: When `piggy.full == true` AND player taps SmashButton, SmashConfirmDialog opens.
- `REQ-11`: When player taps Yes on SmashConfirmDialog, server returns reward array, fires `piggy.smashed`, and RewardClaimDialog opens with the reward items.
- `REQ-12`: When player taps No on SmashConfirmDialog, the dialog closes with no state change to `piggy.balance` or `piggy.full`.
- `REQ-13`: After smash claim completes, `piggy.balance` resets to 0 and `piggy.full` resets to false while `piggy.unlocked` stays true.
- `REQ-14`: After smash, player can immediately start accumulating again — next match win triggers REQ-04.

## Data Model / Game State

- `piggy.unlocked: boolean` — feature unlocked flag, set true after level-5 cutscene. Source: pusoy-sub-th-server/PiggyBank/model.
- `piggy.balance: number` — accumulated value, server-authoritative. Source: pusoy-sub-th-server/PiggyBank/model.
- `piggy.cap: number` — max balance before auto-clamp. Source: pusoy-sub-th-server/PiggyBank/config.json `piggyBankCap`.
- `piggy.full: boolean` — derived from `piggy.balance >= piggy.cap`. Source: pusoy-sub-th-server/PiggyBank/model.
- `matchReward: number` — credit per match win. Source: pusoy-sub-th-server/PiggyBank/config.json `matchReward`.
- `level: number` — player profile level. Source: pusoy-sub-th-server/Profile/model.

## Out of Scope

- Audio playback verification — covered by `audio` feature doc, only event-fire is asserted here.
- `piggy.megaMode` — flagged `[CODE CŨ - HIDDEN]` in source, not active in L1-50.
- Reward animation timing — UX concern, not test scope.
- Cross-feature flow when smash interacts with PowerUp cascade — covered by `powerup-rainbow` doc.
- Server anti-cheat detection on tampered balance — backend concern.

## Popups

| Cocos Class | parentScene | Folder/file | Note |
|---|---|---|---|
| PiggyBankIcon | SceneLobby | piggy-bank/icon | Lobby icon, gates locked/unlocked overlay |
| PiggyBankPopup | SceneLobby | piggy-bank/main | Main popup after unlock |
| SmashConfirmDialog | SceneLobby | piggy-bank/smash-confirm | Yes/No confirm before smash |
| RewardClaimDialog | SceneLobby | piggy-bank/reward-claim | Reward array display after smash confirm |

## State Matrix

| State | CMD | Verify |
|---|---|---|
| Locked | cheatSetLevel(3) | imgLocked visible on PiggyBankIcon; tap → toast "Mở khoá ở level 5" |
| Unlocked-empty | cheatSetLevel(5) → relogin | imgLocked hidden; PiggyBankPopup opens on tap; SmashButton disabled |
| Accumulating | cheatSetLevel(5) + play one winning match | piggy.balance label updates within 1s; piggy.full == false |
| Full | cheatPiggyAddPoints(99999999) | imgFullGlow visible; SmashButton enabled; piggy.balance == piggy.cap |
| Post-smash | tap SmashButton + Yes on SmashConfirmDialog | RewardClaimDialog opens; piggy.balance resets to 0; piggy.full = false |

## Test Suggestions

- Locked state visual verification (level < 5) — REQ-01, REQ-02
- Unlock flow via level cheat + cutscene replay — REQ-03
- Accumulation via real match win + balance label refresh — REQ-04, REQ-05
- Cap clamp + full-state visual transition — REQ-06, REQ-07
- Popup gating: tap before unlock vs after — REQ-08, REQ-09
- Smash confirmation flow (Yes path) — REQ-10, REQ-11
- Smash confirmation flow (No path — no state change) — REQ-12
- Post-smash reset + immediate re-accumulation — REQ-13, REQ-14

## UI States

| State tag | Description | Precondition CMD / setup | Visual signal |
|---|---|---|---|
| piggy-bank.locked | Player level < 5 | cheatSetLevel(3) | imgLocked visible on PiggyBankIcon |
| piggy-bank.unlocked | Player level ≥ 5, balance < cap | cheatSetLevel(5) + relogin | imgLocked hidden, SmashButton disabled |
| piggy-bank.full | balance ≥ cap | cheatPiggyAddPoints(99999999) | imgFullGlow visible, SmashButton enabled |

## Config Reference

| Config file | Key path | Used by | Notes |
|---|---|---|---|
| PiggyBank.json | piggyBankCap | Full-state tests, cap clamp REQ-06 | Cap value the server clamps balance to |
| PiggyBank.json | matchReward | Accumulation REQ-04 | Per-match credit amount |
| Profile.json | levelGate.piggyBank | Locked-state REQ-01, REQ-02 | Minimum level to unlock the feature (= 5) |

## Cheat Codes

| CMD code | Schema name | Purpose | Example args |
|---|---|---|---|
| 14002 | CHEAT_SET_LEVEL | Set player level | `{ level: 5 }` |
| 14056 | CHEAT_SUB_FEATURE | Add points to piggy bank | `{ subId: 30, value: 100000 }` |

## Gameplay Commands

> **runner: socket_test ONLY — DO NOT emit to Poco/UI batch.**
> Rows below feed the `socket_test` / `api_test` runner. The Auto UI / Poco / `game_auto_ui` generator MUST emit ZERO TCs tagged `API Negative` derived from this table. If a server reject has a UI-observable consequence, capture it as a UI assertion in `## Requirements`, not here.

| CMD code | Name | Payload | Valid states | Error if invalid |
|---|---|---|---|---|
| 14123 | CMD_SMASH_PIGGY | `{}` | piggy.unlocked && piggy.full | ERR_PIGGY_NOT_UNLOCKED / ERR_PIGGY_NOT_FULL |
| 14124 | CMD_PIGGY_INFO | `{}` | always | — |
| 14125 | CMD_PIGGY_HISTORY | `{ limit: number }` | piggy.unlocked | ERR_PIGGY_NOT_UNLOCKED |
