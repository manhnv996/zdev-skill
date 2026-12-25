---
name: godot-sim
description: Launch and drive a Godot 4 game window — pixel-exact screenshots and diffs, taps/drags that report which Control the GUI hit test chose and whether the button fired, text straight into a LineEdit, GDScript inside the running game to jump directly to any scene or set up state, scene tree and logs — without moving the user's mouse or taking focus. One launch, then sub-second steps instead of a relaunch per check. Use when you need to see or verify something in the running game rather than in code.
---

# godot-sim

```bash
py -3 -S <this-skill-dir>/scripts/godot_sim.py --project <dir with project.godot> <command> ...
```

Python 3 stdlib only (`py -3`: plain `python` may be 2.7; `-S` starts faster).

## Start

```bash
G="py -3 -S .../godot_sim.py --project D:/Game/client"
$G launch --exe D:/path/to/godot.exe                       # the project's main scene
$G launch --scene res://modules/td/ui/scene_td_main.tscn  # straight into one scene
```

- The game starts through `res://.godot-sim/harness.tscn`, which puts the agent under the root Window
  (it survives scene changes) and then opens the main scene or `--scene`. Autoloads boot as usual. Nothing
  tracked is edited: `.godot-sim/` ignores itself for git (`.gitignore`) and the editor (`.gdignore`).
- Use the engine the project pins (its scripts or README say which). `--exe` is remembered for the project.
- `launch` reuses this session's game when it is up; `--restart` starts fresh; `kill` stops it. Both only ever
  touch the PID this session started — never kill a Godot found by name, it may be the user's editor or another
  agent's game.
- `--import` runs a headless `--import` first; needed only when assets changed since the last import.
- `--resolution WxH` fixes the window (and so the screenshot) size; the project's window override otherwise.
  The whole window, title bar and borders too, is kept inside the screen's work area so it never covers the
  taskbar: a bigger size is shrunk keeping its aspect, the window is centred, and the answer says so (`window` =
  the real size, `note`). For a shot bigger than that, resize in the game (`get_window().size = Vector2i(w, h)`);
  that window does run past the screen.
- `bootErrors` in the launch answer is environment noise at boot (audio device, platform SDKs) — read once.

## Sessions: several agents on one project

- `--session NAME` (before the command) picks whose game a call drives. Default: the first 8 characters of
  `CLAUDE_CODE_SESSION_ID`, so each Claude Code session gets its own game without asking; outside Claude Code
  it is `default`. Subagents inherit the parent's id and share its game — give parallel subagents their own
  `--session`. `do` passes it on to every step.
- A session keeps its own game, port, log, `newErrors` offset and shots in `.godot-sim/sessions/<name>/`.
  `default` uses `.godot-sim/` itself, the layout of older versions: a game they started is `--session default`.
- Every command touches only its own session's game. `launch` lists the other live games in the project as
  `otherSessions`: they belong to someone else — never `eval` into them, never kill them (not with taskkill either).
- Games of one project still share `user://` (saves, settings) and `.godot/` (`--import` rewrites it for all).

## Commands

| command | does |
|---|---|
| `tree [--root NAME] [--all] [--depth N]` | `name [Class:class_name] "text" @x,y` — current scene; `--all` from the root Window |
| `find <selector>` | matching nodes: path, class, text, visibility, position |
| `shot [<selector>] [--label L] [--out F]` | PNG of what the game draws (viewport texture), or cropped to one node |
| `diff A.png B.png [--out d.png] [--tolerance N]` | pixel compare: count, ratio, bounding box, red-marked diff image |
| `tap <selector>` / `tap --at x,y` | inject a click; report the GUI hit test (see below) |
| `drag <selector or --at x,y> --to x,y [--ms 300]` | press, move, release |
| `settext <selector> VALUE` | set `.text` of a LineEdit/TextEdit/Label directly |
| `wait <selector> [--gone] [--timeout 5]` | until a visible match appears / none is left |
| `eval "expr"` · `eval $'stmts\nreturn v'` · `eval --file f.gd` | GDScript inside the game, answer as JSON |
| `logs [--tail 40] [--grep TEXT] [--errors]` | the game's `--log-file` |
| `do "STEP" "STEP" ...` | several of the above in one process, stops at the first failure |
| `status` | scene, frame counter, fps, viewport size |

Selector: `--name`, `--text` (exact), `--contains`, `--cls` (engine class or `class_name`), `--under NAME`,
`--path` (exact, from `find`), `--nth K`. Coordinates are root-viewport coordinates (origin top-left), the
space `tree` prints. Auto-generated names like `@Button@196` change every run — select by `--under` + `--cls`
+ `--nth`, or by text, not by those paths.

Inside `do`, write file paths Windows-style (`D:/x/y.png`): Git Bash only rewrites `/d/...` paths in
top-level arguments, not inside a step string.

Git Bash also rewrites anything in a top-level argument that looks like a POSIX path: `--path /root/X` or
`eval 'get_node("/root/X")'` arrives as `C:/Program Files/Git/root/X`. Run with `MSYS_NO_PATHCONV=1` (e.g.
`G="MSYS_NO_PATHCONV=1 py -3 -S ..."`) — and then write every file path `D:/...` style, since nothing is rewritten.

## eval

Runs as `func run()` of a Node added under the agent, so `get_tree()`, `get_node("/root/...")` and `await`
work. Also in scope: `scene` (current scene) and `agent`. A single line without a leading keyword is an
expression (`return` is added). Several lines: pass real newlines (`$'...\n...'` in bash) or `--file`; indent
blocks with tabs. A parse error or runtime error shows up in `newErrors`.

```bash
$G eval 'get_tree().change_scene_to_file("res://modules/td/ui/scene_td_main.tscn")'   # jump
$G eval 'scene.get("_towers").size()'                                                   # read state
```

To reach a screen deep in the game, grep the source for how it opens that scene (`change_scene_to_file`, a
scene service, a `_test_*`/showcase setter for fake data) and call it — walk the UI only when the path itself
is under test.

## Reading a tap / drag

Events go in through `Input.parse_input_event` — Godot's own input path; the OS cursor never moves and the
window needs no focus. The answer:

- `hovered` — the Control Godot's GUI hit test put under the point (honours `mouse_filter`, z-order, clipping).
  `null` means no Control took it: the press went to the game world (`_unhandled_input`).
- `owned` — `hovered` is the node you aimed at, its ancestor or its descendant.
- `pressed` — when a BaseButton is involved, whether its `pressed` signal actually fired.
- `cursorMismatch` (drags) — **the root viewport's `get_mouse_position()` / `get_global_mouse_position()` read
  the REAL OS cursor, not injected events.** Game code that polls the mouse during a gesture (drag-to-place,
  ghosts that follow the mouse) sees the user's cursor, and the drop lands there; code that tracks the position
  from events (`_input` / `event.position`) works. The field is always present on desktop drags — check where
  the result landed (`eval`) before calling the gesture a verdict on the game. If it landed at the real cursor,
  the fix belongs in the game (record the pointer in `_input`), never in `warp_mouse`.
- Injected motion is flushed at the start of the NEXT frame, and `process_frame` fires before nodes' `_process`.
  State a game updates in `_process` from the new position shows after two frames. `tap`/`drag` already wait
  for it; a hand-written harness must `await get_tree().process_frame` twice.

## Screenshots for comparison

- `shot` reads the root viewport texture after `frame_post_draw`: lossless PNG (RGB), exactly what the game
  drew, no window border. Its size is the window size — fix it with `--resolution` when comparing across runs
  (`window` in the launch answer: a size bigger than the work area comes out smaller).
- The game only reads the pixels back (~6 ms), converts to RGB (~2 ms) and sends the raw rows over the agent's
  socket; the CLI encodes the PNG. `shot` takes ~0.15-0.2 s (crop ~0.05 s) and costs the game about one frame
  (worst frame ~30 ms vs ~17 ms idle). Encoding inside Godot used to freeze the game ~0.3 s per shot. PNGs from
  before this change are pixel-identical to new ones but not byte-identical (different encoder), so `diff`
  decodes both — a couple of seconds, same verdict.
- Two shots of a still screen are byte-identical; `diff` says `same` instantly. Animated screens differ frame
  to frame: crop to a node (`shot --name Panel`) or stop the animation first with `eval`.
- Godot stops drawing while its window is minimized. `shot` then restores it **without activating it**
  (`note` says so); everything else keeps working minimized.

## Rules

- The user keeps working while this runs: never `Input.warp_mouse`, `window_move_to_foreground`,
  `SetCursorPos` or anything that takes focus.
- `settext` sets the value, not keystrokes: `text_changed` does not fire. If the game reacts while typing,
  emit it or call that handler with `eval`.
- Every answer may carry `newErrors`: errors the game logged since the previous command. Read them before
  trusting the step.

## When something is off

1. `status` — scene, `frame` climbing.
2. `logs --errors`.
3. `launch` fails with "agent never answered" — read the log tail it prints; the harness or the game failed to
   load (missing import → `launch --import`).
4. `agent did not answer` — the game is frozen; `kill`, `launch`.
