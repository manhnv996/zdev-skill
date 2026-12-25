---
name: cocos-sim
description: Launch and drive a cocos2d-x JS game in its Windows simulator (e.g. simulator/win32/GameClientJS.exe) — pixel-exact screenshots and diffs, taps/drags that report which handler took them, text straight into a TextField/EditBox, JS inside the game to jump directly to a scene or GUI, scene tree and logs — without moving the user's mouse or taking focus, even while the window is minimized. Use when you need to see or verify something in the running game rather than in code.
---

# cocos-sim

```bash
py -3 -S <this-skill-dir>/scripts/cocos_sim.py --project <game dir> <command> ...
```

Python 3 stdlib only (`py -3`: plain `python` is 2.7 on some machines; `-S` starts faster). `--project` is the
folder holding `project.json` (default: current dir).

## Start

```bash
py -3 -S .../cocos_sim.py --project D:/Game/client launch --exe simulator/win32/GameClientJS.exe
```

- Reuses this session's simulator when it is up (≈50 ms); `--restart` for a fresh process. `kill` stops it. Both
  only ever touch the PID this session started (see Sessions). `--exe` is remembered for the project.
- Loads `scripts/agent.js` through the simulator's `-entry` flag before the game's `main.js` (`--entry` if it
  differs). No game file is edited; state lives in `<project>/.cocos-sim/`, which ignores itself.
- Writable path is the session's own `writable/` (persists across launches, separate from the user's own cache);
  `--writable <dir>` to share one, never with a simulator that is running. Extra simulator flags after `--`,
  e.g. `-- -resolution 1280x720`.
- A big game blocks its loop while loading its jsList; `launch` waits for the first scene. The UI you want may
  still be a loading screen — `wait` for it.

## Sessions: several agents on one project

- `--session NAME` (before the command) picks whose simulator a call drives. Default: the first 8 characters of
  `CLAUDE_CODE_SESSION_ID`, so each Claude Code session gets its own simulator without asking; outside Claude
  Code it is `default`. Subagents inherit the parent's id and share its simulator — give parallel subagents
  their own `--session`. `do` passes it on to every step.
- A session keeps its own simulator, IPC dir, log, `newErrors` offset, writable dir and shots in
  `.cocos-sim/sessions/<name>/`. `default` uses `.cocos-sim/` itself, the layout of older versions: a simulator
  they started is `--session default`.
- Every command touches only its own session's simulator. `launch` lists the other live ones in the project as
  `otherSessions`: they belong to someone else — never `eval` into them, never kill them (not with taskkill either).

## Commands

| command | does |
|---|---|
| `tree [--root NAME] [--depth N]` | `name [Class] "text" @x,y` per node; unnamed nodes print as `#index` |
| `find <selector>` | matching nodes: path, text, visibility, center |
| `shot [<selector>] [--label L]` | PNG rendered by the game itself, or cropped to one node; prints the path |
| `shot --window` | the window's pixels instead (screen resolution, includes the FPS overlay) |
| `diff A.png B.png [--out d.png] [--tolerance N]` | pixel compare: count, ratio, bounding box, red-marked diff image |
| `tap <selector>` / `tap --at x,y` | tap and report what the game did with it (see below) |
| `drag <selector or --at x,y> --to x,y [--ms 300]` | press, move, release; same report |
| `settext <selector> VALUE` | set a TextField/EditBox/label text directly |
| `wait <selector> [--gone] [--timeout 5]` | until a visible match appears / none is left |
| `eval "expr"` · `eval "stmts; return v;"` · `eval --file f.js` | run JS in the game, answer as JSON |
| `logs [--tail 40] [--grep TEXT] [--errors]` | simulator stdout: `cc.log`, JS errors |
| `do "STEP" "STEP" ...` | several of the above in one process, stops at the first failure |
| `status` | alive, frame counter, whether the touch witness is installed |

Selector: `--name`, `--text` (exact), `--contains`, `--cls` (`Button`, `TextField`, `ScrollView`…), `--under NAME`,
`--nth K`. Coordinates are cocos world coordinates (origin bottom-left), the space `tree` prints.

**Batch with `do`.** Each separate call costs ~300 ms of process start; inside `do` a step costs its own time
only (tap ≈150 ms, shot ≈330 ms). Quote each step; Vietnamese text is fine:

```bash
C="py -3 -S .../cocos_sim.py --project D:/Game/client"
$C do "wait --text 'Đăng nhập DEV' --timeout 20" "tap --text 'Đăng nhập DEV'" \
      "settext --name tfID --under imgUid 1200000001" "shot --label dev"
```

## Reading a tap

`tap`/`drag` post real mouse messages to the GLFW window (`PostMessage`: the cursor never moves, nothing
activates, works while minimized), then answer:

- `delivered` — the engine's dispatcher saw the touch; `landed` is where, in world coordinates.
- `owners` — game handlers that ran: ccui `addClickEventListener`/`addTouchEventListener` (ENDED) callbacks and
  eventManager listeners, by node path. `owned: true` means one of them is the node you aimed at, its ancestor
  or its descendant (aiming at a button's label is fine).
- `owners: []` — nothing took it. `above` lists what is drawn over that point, topmost first, with
  `touchEnabled`: a full-screen layer or modal there is the usual culprit.
- Widgets with native-only handling (ScrollView, PageView, Slider) do not show in `owners`, or show the popup
  that holds them. For those, the verdict is the game's state afterwards — read it with `eval` in the same `do`.

`ok`-looking output is not success; the answer to "did it work" is `owned`, then the state you expected.

## Screenshots for comparison

- Default `shot` renders the running scene into a RenderTexture at the game's own resolution
  (`cc.director.getWinSizeInPixels()`): lossless PNG, no FPS overlay, independent of window size and DPI,
  works while minimized. Two shots of a still screen are byte-identical — `diff` says `same` instantly.
- The game only reads the pixels back (~8 ms) and POSTs them raw to a one-shot receiver the CLI opens on
  127.0.0.1; the CLI encodes the PNG. The game keeps running (worst frame ~50 ms vs ~37 ms idle; encoding in the
  game used to freeze it ~0.3 s per shot). PNGs from before this change are pixel-identical to new ones but not
  byte-identical (different encoder), so `diff` decodes both — a couple of seconds, verdict unchanged.
- Animated screens differ frame to frame; compare a node crop (`shot --name popup`) or stop the animation
  first with `eval`.
- `diff` box is in image pixels (top-left origin). `--tolerance` ignores small per-channel noise.

## Jump instead of walking

To reach a screen deep in the game, grep the project source for how it opens that scene or GUI
(`runScene`, the GUI manager's `show…`, singletons like `X.getInstance()`), then call it with `eval`.
Walk the UI only when the path itself is under test. When you find a jump worth reusing, note the one-liner in
the game repo's `CLAUDE.md` so the next run skips the search.

## Rules

- The user keeps working while this runs. Never add `SetCursorPos`, `SendInput`, `mouse_event` or
  `SetForegroundWindow`; never restore or focus the window unless asked (`shot --window` restores it, without focus).
- `settext` sets the value, not keystrokes: input events do not fire. If the game reacts while typing, call that
  handler with `eval` too.
- `eval` runs in SpiderMonkey 33: ES5, arrow functions and `let` work, template strings do not. Results are
  depth-limited (`--depth`); a `cc.Node` comes back as `{node: {path, name, cls, visible, center, text}}`.
  A loop that never ends freezes the game: `kill`, then `launch`.
- Every answer may carry `newErrors`: JS errors the game printed since the previous command (a throw inside a
  callback never reaches `eval`'s return). Read them before trusting the step.

## When something is off

1. `status` — alive, `frame` climbing, `witness: true`.
2. `logs --errors`.
3. `launch` stuck on "agent never reported ready" — the exe ignores `-entry` (`grep -a -c -- -entry <exe>`).
4. `agent did not answer` — the game is frozen or its loop stopped; `logs`, then `launch --restart`.
5. `tap` refuses: the error names the hidden ancestor, or lists close matches (`Close: [...]`).
