# ztest-gdd-converter — Quick start

Convert a monolithic Game Design Document into N per-feature ZTest-ready GDD files. The output is the input format that ZTest's GDD readiness check accepts (≥80 `ready` score, `featureType=GAME_UI`).

## Install

```bash
# In your dev repo (the one with Claude Code + the design doc):
mkdir -p .claude/skills
tar -xzf ztest-gdd-converter-v1.0.0.tar.gz -C .claude/skills/
```

Verify:

```bash
ls .claude/skills/ztest-gdd-converter/
# SKILL.md  VERSION  PROMPT_*.md  examples/  README.md
```

## Run

In Claude Code chat:

```
Run the ztest-gdd-converter skill on docs/source/my-game-gdd.md.
Output to docs/ztest-gdd/.
```

Claude reads `SKILL.md`, follows the 4-step pipeline:

1. **Split** the monolithic doc into N feature plans (`_plan.json`).
2. **Extract REQs** per feature, atomic `REQ-NN` lines (`_requirements.json`).
3. **Map UI components** against `ui-nodes/<slug>/*.json` if available (`_components.json`).
4. **Assemble** one ZTest-ready `<slug>.md` per feature under `docs/ztest-gdd/`.

## Prerequisites

| Required | Optional |
|---|---|
| Monolithic source GDD as markdown (convert from .docx/.pdf via `pandoc`) | `ui-nodes/<slug>/` dumped from live game build for grounding |
| Claude Code installed in the repo | Server-side source code (e.g. `pusoy-sub-th-server/...`) for REQ grounding |

Without `ui-nodes/<slug>/`, the skill emits `## UI Components` with a TODO note — you must dump UI nodes and re-run Step 3 manually before upload.

## Upload to ZTest

After the skill finishes:

1. Review each `docs/ztest-gdd/<slug>.md`. Look for `<!-- TODO -->` blocks at the bottom.
2. Open ZTest FE → Project → GDD tab → Upload Document.
3. Upload one feature file at a time. Each upload creates ONE GDD doc + N feature rows (typically 1 since each file is single-feature).
4. ZTest backend assesses readiness per feature. Open the ReadinessDetailDrawer to see score + gaps.
5. If a feature scores below 80, read the gap list, patch the local `<slug>.md`, re-upload.

## Files

| File | Role |
|---|---|
| `SKILL.md` | Claude trigger phrases + 4-step workflow + output contract + validation checklist |
| `PROMPT_SPLIT_FEATURES.md` | Step 1 rules — slice monolithic into N feature plans |
| `PROMPT_EXTRACT_REQS.md` | Step 2 rules — design narrative → atomic `REQ-NN` |
| `PROMPT_MAP_UI_COMPONENTS.md` | Step 3 rules — resolve against `ui-nodes/<slug>/*.json` |
| `PROMPT_ASSEMBLE_GDD.md` | Step 4 rules — compose final `<slug>.md` per template |
| `examples/input-monolithic-sample.md` | Before-shot — fragment of a typical monolithic GDD |
| `examples/output-feature-sample.md` | After-shot — one ZTest-ready feature file |

## What it does NOT do

- Doesn't dump `ui-nodes/` — that's a separate script in the test repo.
- Doesn't upload files to ZTest — you do that manually via the FE (one upload per feature).
- Doesn't run readiness assessment locally — that happens on the ZTest backend.
- Doesn't auto-generate test cases — that's a different skill (`ztest-game-tc-generator`, runs inside ZTest backend).
- Doesn't preserve the source doc's `## Source of Truth` blocks — those are dropped (intentional, see `PROMPT_ASSEMBLE_GDD.md` §4).

## Troubleshooting

| Symptom | Fix |
|---|---|
| Skill emits 1 mega-feature with 80 REQs | Re-read `PROMPT_SPLIT_FEATURES.md` § "Granularity" + re-run Step 1 with stricter splits. |
| Output `<slug>.md` exceeds 12,000 chars | Trim REQ statements + drop verbose `purpose` strings, then re-validate. |
| ZTest readiness shows `insufficient` after upload | Open ReadinessDetailDrawer, read `gaps[]`. Common: missing REQs (Step 2 under-extracted), wrong slug (H1 doesn't match `ui-nodes/<slug>/` folder name). |
| Multiple feature files reference the same REQ-01 | REQ IDs are PER-FEATURE; same `REQ-01` in `spin.md` and `piggy-bank.md` is fine. They're not globally unique. |
| Skill not appearing in ZTest FE dialog | Backend hasn't deployed the new skill yet. Refresh the dialog after a backend redeploy. |

## Version

1.0.0 — Initial release. Pipeline: split → extract → map → assemble.
