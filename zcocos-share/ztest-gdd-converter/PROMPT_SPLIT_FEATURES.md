# PROMPT_SPLIT_FEATURES.md

Step 1 of the `ztest-gdd-converter` pipeline. Slice a monolithic GDD into N features, then split each feature into M scenarios. **v2.4: scenario-based — the BE readiness LLM scores each scenario H2 in isolation.**

## Input

A single markdown file (the monolithic source GDD). May contain:
- One `#` H1 with a project-wide title (e.g. `# Game Design Document — M3 World`).
- Many `##` H2 sections covering different layers (gameplay, UI screens, audio, meta, etc.).
- Tables, narrative prose, code references, design notes.

The file may be in Vietnamese, English, or mixed.

## Output

A JSON array of feature plans. Save as `<output>/_plan.json`:

```json
[
  {
    "slug": "piggy-bank",
    "displayName": "Piggy Bank",
    "sourceLineRange": [1245, 1488],
    "designSummary": "Piggy Bank tích luỹ vàng qua mỗi ván, smash khi full.",
    "expectedSize": "medium",
    "uiFolder": "piggy-bank-v2",
    "scenarios": [
      {
        "slug": "locked-state",
        "displayName": "piggy-bank — locked state",
        "designSummary": "Player level < required, icon shows lock overlay, tap → toast.",
        "sourceLineRange": [1245, 1280],
        "estimatedReqs": 4
      },
      {
        "slug": "unlock-and-first-tap",
        "displayName": "piggy-bank — unlock and first activation",
        "designSummary": "Level gate passed, cutscene plays, piggy materialises, first popup open.",
        "sourceLineRange": [1281, 1320],
        "estimatedReqs": 6
      }
    ]
  }
]
```

Field semantics (NEW scenario fields in v2.4):

| Field | Type | Rule |
|---|---|---|
| `slug` | string | `^[a-z0-9-]+$` — MUST match a folder under `ui-nodes/` |
| `uiFolder` | string | **NEW v2.4** — exact `ui-nodes/<folder>/` name. All scenarios share this folder |
| `scenarios[]` | array | **NEW v2.4** — list of testable scenarios within this feature. Each becomes one `## <folder> — <name>` H2 scored independently by readiness LLM |
| `scenarios[].slug` | string | Short kebab-case identifier (e.g. `locked-state`, `accumulation-flow`). Used in Test Suggestions scope tags |
| `scenarios[].displayName` | string | Full H2 title format: `<folder> — <human name>`. The leading `<folder>` noun is CRITICAL — it gives the readiness LLM a grounded noun for folder fuzzy-match |
| `scenarios[].sourceLineRange` | [int,int] | Line range in source GDD for this scenario |
| `scenarios[].estimatedReqs` | int | Expected REQ count (3–6 per scenario per Anti-Dup Rule B) |

## Rules

### 1. Granularity — Features vs Scenarios (v2.4)

**Feature** = one UI surface / popup cluster mapped to a `ui-nodes/<folder>/`. One feature = one output `.md` file. Typically 3–6 scenarios per feature.

**Scenario** = one testable state or user flow within a feature. Each scenario becomes one `## <folder> — <name>` H2, scored independently by the readiness LLM.

Heuristics for splitting into scenarios:
- Each VISIBLE state the player can be in (locked, unlocked, empty, accumulating, full) → one scenario.
- Each DISTINCT user action flow (buy flow, claim flow, help popup) → one scenario.
- A scenario H2 with > 6 REQs → split further.
- A scenario describable in ONE sentence ("when X happens, Y is observed") → good granularity.

### 2. Slug naming

- Feature `slug` MUST match an existing `ui-nodes/<folder>/`.
- Each scenario `displayName` MUST use format `<folder> — <human name>`. The `<folder>` prefix is CRITICAL — the readiness LLM uses it for fuzzy folder matching (Levenshtein ≤ 2).
- Scenario `slug` is kebab-case, used only for Test Suggestions scope tags.

### 3. Skip rules

Do NOT emit feature plans for these section types:

| Section kind | Examples | Reason |
|---|---|---|
| Front-matter / TOC | `## Mục lục`, `## Tổng quan game` | No testable behaviour. |
| Pure data tables | `## Level Curriculum L1-50`, `## Bảng tham chiếu nhanh cho QC` | Inputs to other features, not features themselves. |
| Audio/asset registries | `## Audio`, `## Asset list` | Out of scope for AI TC gen in v1. |
| Cross-cutting policy | `## Hệ thống Moves & Combo` | Emit as `<slug>-engine` only if it has REQs; otherwise skip. |
| Author meta | `## Source of Truth`, `## Open Questions`, `## Known gaps` | Human-only blocks. |

### 4. Size budget

- Each feature MUST fit ≤ 12,000 chars in its final output file. If `sourceLineRange` covers more than ~10,000 chars of source text, mark `expectedSize: "large"` and split.
- Aim for 12–20 REQs per feature. Above 25, split. Below 5, merge or skip.

### 5. Cross-feature dependencies

If feature B requires feature A's state (e.g. "Spin Wheel requires player level ≥ 5" — depends on "Player Leveling"), note it in B's `designSummary`. The actual cross-feature link is set later via TC `preconditionTestCaseIds[]` in ZTest — not at GDD level.

### 6. Self-check before emitting `_plan.json` (NEW in v2.1)

Production failure observed in Pusoy-DN-TH project 7: Step 1 emitted a feature `locked-state` (a sub-state of `spin`) as a standalone feature. Result downstream: readiness LLM scored it 43/100 because the feature name had no noun mapping to `ui-nodes/locked-state/` (no such folder) and the rest of the spin context was missing. Rule §2 already says "merge states into one feature" — this rule adds a self-check that surfaces the violation BEFORE the plan reaches Step 2.

For every entry in the draft `_plan.json`, run these checks and fix or reject the entry:

| Check | Condition | Action |
|---|---|---|
| **State-constant slug** | `slug` matches a state constant pattern: starts with or equals one of `locked`, `unlocked`, `disabled`, `not-show`, `waiting`, `idle`, `ready`, `pending`, `active`, OR ends with `-state` | REJECT. Merge into the parent feature whose state machine contains this constant. The parent slug owns the state matrix row. |
| **Substring of another slug** | `slug` is a strict substring of another feature's `slug` in the same plan | REJECT. Merge into the longer slug. |
| **Slug not in `ui-nodes/`** | `<workdir>/ui-nodes/<slug>/` does not exist AND no fuzzy match within Levenshtein ≤ 2 (after lowercase/strip-non-alphanumeric) | DOWNGRADE. Rename `slug` to the closest existing folder. If none exists at all, keep the slug but set `todo: ["ui-nodes folder missing; dump before upload"]` so Step 3 surfaces it. |
| **`displayName` is a state phrase** | `displayName` is a verbatim or near-verbatim state name like "Locked state", "Waiting for buy", "Idle mode" | REWRITE. Prefix with the parent feature's display name so the readiness LLM has a grounded noun: `"Spin: locked state"` not `"Locked state"`. |

Emit a `<!-- PLAN_VIOLATIONS -->` block at the top of `_plan.json` listing any rejected/downgraded entries so Step 6's self-rubric (PROMPT_ASSEMBLE_GDD §13b) can surface them in the final doc.

## Algorithm (apply in order)

1. Read the source doc. Build a list of every `##` H2 with its line range.
2. For each H2, classify it as: **testable**, **meta**, or **shared-engine**. Use the skip rules above.
3. For each **testable** H2, draft a feature plan. If multiple H2s belong together (same UI surface, same state cluster), merge them.
4. For each **shared-engine** H2 with REQs, emit `<slug>-engine`.
5. Run the Rule §6 self-check on every draft entry. Fix or reject per the table.
6. Validate: total feature count should be 5–25 for a typical mid-size game. < 3 → granularity too coarse (re-split). > 30 → too fine (merge).
7. Output the JSON array sorted alphabetically by `slug`.

## Quality bar

The plan is good when:

- A reviewer reading only the plan can predict which `ui-nodes/<folder>/` each feature uses without looking at the source doc.
- No two features overlap in scope (`requirements: [{...REQ-01..., REQ-02...}]` would never end up in two features after Step 2).
- No `meta` section accidentally became a feature.
- Every feature has a real `ui-nodes/<slug>/` folder OR an explicit `todo` note that the folder doesn't exist yet.

## Anti-patterns

- **One feature per H2 blindly.** The source doc structure reflects design hierarchy, not test boundaries. Re-group.
- **Mega-feature.** "Combat" with 80 REQs is unreadable AND exceeds the 12k char cap. Split by sub-mechanic.
- **Feature that is just data.** "Reward table" is not a feature — it's an input to the "Reward claim" feature.
- **Engineering details as features.** "Networking", "Save system" — these are platform concerns, not user-facing features. Skip unless explicitly required by QC scope.
