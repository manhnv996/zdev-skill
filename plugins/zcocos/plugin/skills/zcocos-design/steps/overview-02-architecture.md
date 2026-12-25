# Step overview-02: Generate `specs/ARCHITECTURE.md`

**Mode**: overview, step 2 of 3.
**Output**: `specs/ARCHITECTURE.md`
**Gate**: human review after generation, before step 3.

## Inputs (subagent reads)

- `<cwd>/client/project.godot` — autoloads, features, run config
- `<cwd>/client/` tree — folder layout, existing modules, addons, scripts
- `<cwd>/client/addons/*/plugin.cfg` — plugin metadata
- `specs/ENGINE.md` — primitive vocabulary
- Template: `templates/architecture.template.md` — section skeleton

## Subagent prompt (ARCHITECTURE-DESIGN)

> Generate `specs/ARCHITECTURE.md` filled from the template structure.
>
> Source of truth is `<cwd>/client/`. Every value (class name, file path, base class, autoload name, API signature) MUST trace to a file or line in `<cwd>/client/`. Do not invent. If the Godot project does not yet define a convention for a section, fill that section's bullets with `[⚠ TBD]` and continue.
>
> 1. Read `<cwd>/client/project.godot`. Extract `[autoload]` entries (name → script path). Extract `config/features`.
> 2. Detect primary language: count `.gd` vs `.cs` files under `<cwd>/client/` (exclude `addons/`). Whichever is larger is primary. Tie or zero → mark `[⚠ TBD — language]`.
> 3. Walk `<cwd>/client/` top-level + first-level subfolders. Identify per-feature module convention (folder name pattern, subfolder roles).
> 4. For each `[autoload]` entry, open the script file. Note its class name, base class, public API surface (top 5 methods/signals), declared `class_name`.
> 5. Identify network primitives by scanning autoload + module scripts for send/recv/packet/connection/socket/cmd vocabulary. Record actual class names + paths.
> 6. Identify UI primitives: scan for scene-change API, popup/modal API. Record actual class names + paths. Identify the **scene-transition owner** — the service that calls `get_tree().change_scene_to_file(...)` — and substitute its name for `{scene transition owner}` in the UI/Scene § lifecycle mapping. Check whether it propagates the transition hooks (a `propagate_call` of an `onEnterTransitionDidFinish` / `onExitTransitionDidStart` equivalent over the active scene subtree); if not wired, mark those two rows `[⚠ TBD]`.
> 7. Identify event-bus / cross-module signal mechanism. Record actual class name + path.
> 8. Identify native bridge convention: list `<cwd>/client/addons/*/` + any `*native*` / `*bridge*` / per-feature `native/` folders. Record paths.
> 9. Spine animation pattern. **Source-side reference**: read `docs/gdd/ARCHITECTURE.md` § Pattern 18. If Pattern 18 is absent / marked N/A → omit this section from the Godot ARCHITECTURE.md. If present, map every Cocos rule to a Godot mechanism by answering these from `<cwd>/client/`:
>    1. Which addon / GDExtension provides the spine runtime? What native classes does it expose (probe via `ClassDB`)? What availability guard is used at runtime?
>    2. Is there a Godot-side wrapper that mirrors the Cocos wrapper surface in Pattern 18? Class name, path, base. Naming rationale (any collision with a native class registered by the addon)? If wrapper does not exist yet, mark `[⚠ TBD]`.
>    3. **Constructor + skeleton build** (maps Pattern 18 Why-port #1): what arguments does the Godot wrapper ctor accept compared to the Cocos ctor? Does it accept `dataPath` / `atlasPath` or are they baked into the Godot asset? How is the skeleton node instantiated and named?
>    4. **Asset path rule** (maps Pattern 18 Why-port #2 + #3): what is the full `res://` path pattern with `<key>` placeholder? How does `<key>` derive from the Cocos resource identifier recorded in Pattern 18 cite? (Don't re-derive — read the rule from Pattern 18 and verify it matches the Godot caller.)
>    5. **Playback API** (maps Pattern 18 Why-port #4): wrapper signatures + which underlying native call each dispatches to.
>    6. **Skin + localize** (maps Pattern 18 Why-port #5): wrapper signatures. What is the mapping between Cocos `LANGUAGE.*` constants (from Pattern 18 cite) and the locale codes the Godot wrapper accepts? What signal re-applies on language change, and where is it connected in a scene controller?
>    7. **Touch handling** (maps Pattern 18 Why-port #6): how does the port handle touch given the Godot spine node may not be a UI control? Record the overlay convention and one canonical example as `path:fn`.
>    8. Headless / runtime-absent short-circuit pattern in callers, wrapper, and tests.
> 10. Animation replay safety pattern. Rule paragraph emit verbatim. Bullets fill từ first ported scene: scan `<cwd>/client/modules/**/*.gd` cho instance var `*anim_cache*` + helper nhận `node` trả `Dictionary` (capture) + helper kill stored tween. Đọc tên + signature thật từ source, list các method call helpers (grep kill helper) làm ref impl. Chưa có → mọi bullet = `[⚠ TBD — locked on first effect phase]`. KHÔNG bịa tên.
> 11. Render `templates/architecture.template.md`. Replace each `{placeholder}` with the value observed in step 1–10, or `[⚠ TBD]` if not present.
>
> **Constraints:**
> - No content from training data. Every concrete value must be observable in `<cwd>/client/`. **Exception:** the UI/Scene § "Cocos node lifecycle → Godot" mapping table is a fixed cross-engine porting convention — emit it verbatim from the template; only `{scene transition owner}` and the wired/`[⚠ TBD]` status of the two transition-hook rows are observed from `<cwd>/client/`.
> - Preserve section headers exactly as in the template — downstream skill files reference them by name.
> - Section bodies may be `[⚠ TBD]` lists but the section header must exist.
> - File must end with a blank line.

## Main agent actions after subagent returns

1. Read `specs/ARCHITECTURE.md`. Verify all template sections present.
2. Print to user:
   ```
   ✓ specs/ARCHITECTURE.md generated.

   Sections:
     • Module pattern
     • Class taxonomy
     • Naming conventions
     • Network layer
     • Native plugins / SDK bridges
     • UI / Scene pattern
     • Spine animation pattern  (or "Not used in this project.")
     • Animation replay safety pattern
     • Service/EventBus pattern
     • Cross-module rules
     • Project-specific decisions

   Please review the file. Approve to continue to step 3 (PROJECT.md render),
   or request edits.
   ```
3. Wait for human approval. Re-dispatch subagent if structural changes needed; user may also edit file directly. Proceed to step 3 only after explicit approval.

## Failure modes

- `<cwd>/client/project.godot` missing → abort: "Godot project not found at <cwd>/client/."
- `specs/ENGINE.md` missing → abort: "Run step 1 (overview-01-engine) first."
- Subagent removes or renames any template section header → reject output, re-dispatch with explicit list of altered sections.
