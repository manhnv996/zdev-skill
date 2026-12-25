# Step overview-03: Render `specs/PROJECT.md`

**Mode**: overview, step 3 of 3.
**Output**: `specs/PROJECT.md`
**Gate**: none — file is a rendered view of truth sources; user does not edit directly.

## Mechanism

Main agent runs the renderer script. No subagent.

```bash
python <skill-root>/scripts/render_project_md.py --cwd <cwd>
```

The script:
- Reads `<cwd>/.zcocos.local.json` for `client_path`.
- Reads `<cwd>/docs/gdd/*/README.md` to discover features.
- For each feature, checks `<client_path>/modules/<feature>/` existence and `<cwd>/specs/<feature>/checklist.yml` for phase status.
- Writes `<cwd>/specs/PROJECT.md` (replacing if exists).
- Preserves the `<!-- BEGIN DECISIONS -->` / `<!-- END DECISIONS -->` block from any prior render.
- Prints a JSON summary to stdout.

## Main agent actions

1. Run the script. Capture stdout JSON.
2. If exit code ≠ 0 → relay stderr to user, abort.
3. Read written `specs/PROJECT.md` to sanity-check (sections: Engine ref, Feature catalog, Decisions log).
4. Print to user:
   ```
   ✓ specs/PROJECT.md rendered.
     Features cataloged: <N>
     Decisions preserved: <yes|no>

   Overview mode complete. 3 layered docs ready under specs/:
     • specs/ENGINE.md
     • specs/ARCHITECTURE.md
     • specs/PROJECT.md

   Next: run `/zcocos:design mode: feature feature:<X>` to generate per-feature design specs.
   ```

## Failure modes

- Script exits non-zero with missing `.zcocos.local.json` → suggest `/zcocos:start`.
- Script exits non-zero with another error → relay stderr verbatim, abort.
- `docs/gdd/PROJECT.md` missing → script still runs but emits empty catalog; warn user the Cocos GDD overview may be incomplete.
