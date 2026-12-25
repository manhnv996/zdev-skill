# ARCHITECTURE.md — Godot conventions

## Module pattern

{Per-feature folder layout under the Godot project root. Render a fenced tree of folder names + role per subfolder.}

```
{folder tree}
```

{Asset layout.}

## Class taxonomy

| Role | Base class | Path convention |
|---|---|---|
| {role} | {base} | {path} |

## Naming conventions

- Files: {convention}
- Identifiers: {convention}
- Class names: {convention}
- Signals: {convention}
- Scene root node: {convention}

## Network layer

- Send packet base class: `{ClassName}` at `{path}`
- Recv packet base class: `{ClassName}` at `{path}`
- CMD constants registry: `{path}`
- Connection primitive(s): `{ClassName}` at `{path}`
- Send API: `{API signature}`
- Receive dispatch: `{API + mechanism}`
- Reconnect / lifecycle: {notes}

## Native plugins / SDK bridges

- Bridge folder (per-feature): `{path}`
- Shared bridges: `{path}`
- Plugin source: `{addons path}`
- Base class / pattern: `{base class + lifecycle}`
- Invoke API: `{signature}`
- Callback shape: `{signal | callable | other}`
- Platform gating: `{mechanism}`
- Availability marker: `{convention}`

## UI / Scene pattern

- Scene file (`.tscn`) + controller pattern: {rule}
- Popup show: `{API + signature}`
- Scene change: `{API + signature}`
- Cocos node lifecycle → Godot: every Cocos `cc.Node` (scene, layer, panel, widget) has four director-driven hooks. This mapping is a **fixed porting convention** — emit it verbatim; only `{scene transition owner}` and whether the transition hooks are wired are project-specific (see `ENGINE.md` § Node lifecycle).

  | Cocos hook (any node) | Godot method | Caller | Order |
  |---|---|---|---|
  | `onEnter` | `_enter_tree()` (or UI-base `_on_show()`) | Engine — automatic, recursive | top-down, every entry |
  | `onExit` | `_exit_tree()` (or UI-base `_on_hide()`) | Engine — automatic, recursive | bottom-up, every exit |
  | `onEnterTransitionDidFinish` | `_on_enter_transition_finished()` | `{scene transition owner}` via `propagate_call` after the swap | top-down |
  | `onExitTransitionDidStart` | `_on_exit_transition_started()` | `{scene transition owner}` via `propagate_call` before the swap | top-down |

  - `onEnter`/`onExit` need **no wiring** — the engine propagates `_enter_tree`/`_exit_tree` recursively to every node.
  - The two transition hooks have **no native notification**. The scene-transition owner must replay Cocos's recursion via `Node.propagate_call(method, [], true)` over the active scene subtree (before the swap for exit, after `await process_frame` for enter). If the project does not yet wire this, mark `[⚠ TBD]`.
  - Authoring rule: **never** put `onEnter` logic in `_ready` (runs once + bottom-up → re-entry & ordering bugs). Use `_enter_tree` for every-entry logic that doesn't touch child nodes; use `_on_enter_transition_finished` when the whole subtree must be `_ready` / you touch child nodes / it means "screen is fully shown".
- Layer / canvas convention: {notes}

## Spine animation pattern

{Omit if upstream `docs/gdd/ARCHITECTURE.md` § Pattern 18 is absent or marked N/A. Otherwise each bullet here is the Godot-side port of the matching Pattern 18 Why-port item.}

- Runtime addon + availability guard: `{addon path + native classes exposed + guard idiom}`
- Wrapper class (mirrors Pattern 18 wrapper): `{ClassName at path, naming rationale}`
- Constructor + skeleton build (Pattern 18 #1): `{ctor args vs Cocos ctor + skeleton node name + how skeleton_data is loaded}`
- Asset path + key derivation (Pattern 18 #2,#3): `{res:// pattern, key rule reconciled with Pattern 18 cite}`
- Playback API (Pattern 18 #4): `{wrapper signatures → underlying native call}`
- Skin / localize API (Pattern 18 #5): `{wrapper signatures + LANGUAGE.* → Godot locale code mapping + re-apply signal:connect site}`
- Touch handling (Pattern 18 #6): `{overlay convention + canonical example path:fn}`
- Headless / runtime-absent short-circuit: `{caller idiom + wrapper return + test gate}`

## Animation replay safety pattern

{Rule paragraph emit verbatim. Bullets dưới là project-locked — fill từ first effect port, else `[⚠ TBD — locked on first effect phase]`. zcocos-effect 05-apply đọc tên/signature từ bullets này, KHÔNG hardcode.}

Tween mutate state pre-existing (position/scale/modulate/visible) + có thể fire > 1 lần → MUST: (1) capture rest **một lần** từ live node, cache lại; (2) kill tween cũ trước khi tạo mới; (3) snap node về rest trước khi apply offset entrance. Bỏ qua → replay capture mid-tween value, tween cũ vẫn chạy → node drift. Tương ứng Cocos `_oriPos` + `stopAllActions` (`{cite Cocos SceneXxx replay site}`).

Skip khi: fire 1 lần trong `_ready` + node free cùng scene. Hoặc tween decorative không mutate state.

Project-locked (filled on first effect port):

- Cache: `{var name + type}`, key = `{key expression}`, slot lưu `{key list, e.g. rest_pos/rest_scale/tween}`.
- Helpers: `{capture signature}` (lazy), `{kill signature}`.
- Scope: `{e.g. per-controller inline}`.
- Ref: `{path:scene.gd}` — áp cho `{method list}`.

## Service/EventBus pattern

- Event bus: `{ClassName}` at `{path}`
- Per-module persistent state: `{convention}`
- Direct cross-module access: `{policy}`

## Cross-module rules

✅ Allowed:
- {rule}

❌ Forbidden:
- {rule}

## Project-specific decisions

{Append-only.}
