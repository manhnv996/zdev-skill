# Step overview-01: Generate `specs/ENGINE.md`

**Mode**: overview, step 1 of 3.
**Output**: `specs/ENGINE.md`
**Gate**: human review after generation, before step 2.

## Inputs (subagent reads)

> Godot project lives at `<cwd>/client/` by convention (see `zcocos-start` SKILL.md).

- `<cwd>/client/project.godot` — Godot version + autoloads + addons enabled
- `<cwd>/client/addons/*/plugin.cfg` — each addon's name/version/script
- `<cwd>/client/addons/*/README*` (if present) — addon purpose
- Template: `templates/engine.template.md`

## Subagent prompt (ENGINE-RESEARCH)

> Generate `specs/ENGINE.md` filled in from the template structure.
>
> 1. Read `<cwd>/client/project.godot`. Extract Godot version (from `config/features` line, e.g. `4.6`). Extract autoload entries from `[autoload]` section.
> 2. List `<cwd>/client/addons/*/` directories. For each, read `plugin.cfg` (name, version, description) and `README*` if present.
> 3. **Use the context7 MCP tool** to fetch current Godot {version} documentation for: node taxonomy (Node, Node2D, Control + subclasses, CanvasLayer, Resource, RefCounted), node lifecycle (`_enter_tree` / `_ready` / `_exit_tree`, `NOTIFICATION_ENTER_TREE/READY/EXIT_TREE`, call order + recursion, `Node.propagate_call`), autoload mechanism, signal syntax, preload vs load, type primitives.
> 4. Fill in `templates/engine.template.md`:
>    - § Godot version: from project.godot
>    - § Type primitives: from context7 docs
>    - § Node taxonomy: from context7 docs
>    - § Node lifecycle: from context7 docs — confirm `_enter_tree` is top-down + every entry, `_ready` is bottom-up + once, `_exit_tree` every exit, and that the engine propagates recursively to descendants. Keep the `_ready` once/bottom-up caveat and the `propagate_call` note (downstream ARCHITECTURE § UI/Scene maps Cocos lifecycle hooks onto these).
>    - § Autoload mechanism: from context7 docs + autoloads found in project.godot
>    - § Signal patterns: from context7 docs
>    - § Preload vs load: from context7 docs
>    - § Addons catalogue: one section per addon found
> 5. Write to `specs/ENGINE.md`.
>
> **Constraints:**
> - No hard-coding. Every fact must trace to a source (project.godot, addon file, context7 lookup).
> - If context7 unavailable for a section, mark `[⚠ NEEDS DOCS LOOKUP]` and continue — do not fabricate from training.
> - File must end with a blank line.

## Main agent actions after subagent returns

1. Read `specs/ENGINE.md` written by subagent. Verify all template sections present.
2. Print to user:
   ```
   ✓ specs/ENGINE.md generated.

   Sections:
     • Godot version: <version>
     • Type primitives: <N> rows
     • Node taxonomy: <N> classes
     • Node lifecycle
     • Autoload mechanism
     • Signal patterns
     • Preload vs load
     • Addons catalogue: <N> addons

   Please review the file. Approve to continue to step 2 (ARCHITECTURE.md),
   or request edits.
   ```
3. Wait for human approval. Edit per user feedback (re-dispatch subagent if substantive changes needed). Proceed to step 2 only after explicit approval.

## Failure modes

- `<cwd>/client/project.godot` missing → abort: "Godot port project not found at <cwd>/client/. Convention: porting project layout puts Godot client at <cwd>/client/."
- No version line in `project.godot` → mark `⚠ UNCERTAIN` in section, ask user.
- context7 returns nothing → emit `[⚠ NEEDS DOCS LOOKUP]` markers, do not invent.
