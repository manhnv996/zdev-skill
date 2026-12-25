---
name: zcocos-effect
description: "Effect-phase port Cocos → Godot cho 1 feature: đọc specs/{feature}/design/ui.yaml + art/wire-progress.yml, grep Cocos JS source cho runtime mutation (runAction tween, setTexture/setSpriteFrame/setFontName swap, ProgressTimer, addChild/removeFromParent spawn, spine play), map sang Godot Tween/property/spawn code, edit thẳng controller .gd tại transition point. Chỉ port cái LIVE (bỏ commented). Asset (spine convert/particle/shader) = detect+defer. Batch mọi scene trong ui.yaml. Trigger: 'thêm effect cho {feature}', 'effect-phase {feature}', '/zcocos:effect {feature}', 'làm animation cho {scene}'."
user-invocable: false
---

# zcocos-effect — Effect-phase orchestrator

## Mục đích

Port runtime mutation từ Cocos sang Godot cho 1 feature đã qua art phase: animation (tween), texture/font/sprite swap, ProgressTimer, dynamic node spawn, spine playback wiring — bằng cách grep Cocos JS source + edit controller `.gd`. Batch mọi scene spec'd trong `specs/{feature}/design/ui.yaml`.

## Khi nào dùng / Khi nào KHÔNG

- **DÙNG** khi: `/zcocos:art {feature}` đã xong (mọi scene `wire: done` + `showcase: done` trong `art/wire-progress.yml`).
- **KHÔNG dùng** khi: art chưa xong — controller `.gd` + ported `.tscn` phải tồn tại trước.

## Args

```
feature:     <name>       # required
scene:       <name>       # optional — chỉ xử lý 1 scene; default = tất cả
language:    vi | en      # default vi
```

## Input contract

| Input | Dùng cho |
|---|---|
| `specs/{feature}/design/ui.yaml` | scope (`surfaces[]`), `surface.cite` (điểm vào grep), `elements[]` (map node name/role), `reactions[]` với `animate:` và `sfx:` key (index animation/sound đã spec'd — đối chiếu với Cocos grep; effect phase port cả animation lẫn sound) |
| `specs/{feature}/art/wire-progress.yml` | gate — chỉ effect scene art đã xong |
| Controller `.gd` đã port | node names + method để chèn |
| `.zcocos.local.json` | `client_path`, Cocos root |
| Cocos JS source (qua `surface.cite`) | **source of truth** — grep mutation thật |

## Quy tắc cốt lõi

1. **Grep Cocos source cho mọi value** — duration, easing, frame, texture path, pos. KHÔNG hardcode, KHÔNG bịa.
2. **Chỉ port cái LIVE** — bỏ animation commented-out (`detect_effects.py` flag `live`). 1:1 = port cái thực chạy.
3. **Không invent effect** — chỉ port mutation có thật. 0 match → log "no effects", không bịa.
4. **Edit controller .gd tại transition point** — chèn vào method có sẵn + marker `# [effect] cite:`. KHÔNG phá logic code phase.
5. **Y-axis flip** — Cocos Y-up → Godot Y-down khi copy toạ độ.
6. **Không sửa `.tscn` ported** — tween là code.
7. **Spine = copy + convert + wire qua wrapper** — khi gặp spine `play`/`setAnimation`: source-side info đọc từ `docs/gdd/ARCHITECTURE.md` § Pattern 18 (wrapper ctor + asset path rule + canonical invocation order). Godot-side mount qua wrapper class documented trong `specs/ARCHITECTURE.md` § Spine animation pattern — KHÔNG gọi native runtime API trực tiếp. Skin-localize MUST port nếu source có (Pattern 18 #5). Asset convert qua `scripts/spine3x_to_spinegodot.py`. Runtime addon thiếu → convert asset + **defer wiring** (không bịa). Particle (.plist) / custom GLSL shader = detect + defer + log.

## Tier phân loại (detect_effects.py)

| Tier | Pattern | Hành động |
|---|---|---|
| PORT | runAction / setTexture / setSpriteFrame / setFontName / setColor / setPercentage / addChild / removeFromParent | code-gen tween/property/spawn |
| PORT_CONDITIONAL | spine `play`/`setAnimation` | copy+convert asset → mount qua wrapper trong § Spine animation pattern. Runtime addon thiếu → convert asset + defer wiring |
| DEFER | particle (.plist) / custom GLSL (setShaderProgram) | log report, KHÔNG port |

**Spine convert pipeline** (xem `reference/spine-converter-reference.md` cho chi tiết fix version/bezier/atlas):
1. Resolve skeleton nguồn: trace ngược chỗ tạo object spine theo Pattern 18 (wrapper ctor + asset path rule). Asset key derivation rule documented ở Pattern 18 #3; apply để resolve ra `skeleton.json` thật. Object không dựng từ skeleton json/atlas → bỏ qua (`play` trùng tên method khác).
2. `py scripts/spine3x_to_spinegodot.py <skeleton_json> client/assets/spine/<key>` (script tự ép UTF-8 stdout).
3. Viết `client/assets/spine/<key>/skeleton_data.tres` (per template `templates/skeleton_data.tres.tmpl`).
4. Reimport: chạy Godot `--headless --path client --import` **2 lần** (lần 1 detect, lần 2 import) → sinh `.import`.
5. Mount qua wrapper API documented trong § Spine animation pattern. Mỗi Cocos surface item (Pattern 18 #1-#6) map sang Godot bullet tương ứng. Headless guard theo bullet "Headless / runtime-absent short-circuit".

## Pipeline driver

```
Step 1 (steps/01-prechecks.md)   — 1 lần
Step 2 (steps/02-scope.md)       — 1 lần → ordered scene list

Per scene (sequential):
  steps/03-detect-effects.md
    → steps/04-map.md          (spine hit → copy+convert asset, xem "Spine convert pipeline")
    → steps/05-apply.md        (spine → mount qua wrapper từ § Spine animation pattern; tween/swap/spawn → chèn .gd)
    → steps/06-showcase.md

Step 7 (steps/07-verify.md)      — 1 lần
```

**Giữa các bước:** đọc tracker `specs/{feature}/effect/effect-progress.yml`; skip scene đã `apply: done` + `showcase: done`; STOP + hỏi nếu Cocos var không map được node; ghi progress sau mỗi scene.

## Ràng buộc tổng

1. Sequential per scene (grep race-prone).
2. Không sửa `.tscn` ported.
3. Chỉ thêm vào `.gd`, không xoá logic code phase.
4. Không invent effect ngoài Cocos JS.
5. Re-run safe (marker idempotent + scene done skip).

## Red flags — STOP

- Port animation đang bị comment.
- Hardcode duration/easing/pos không grep Cocos.
- Không Y-flip toạ độ.
- Sửa/xoá logic code phase.
- Sửa `.tscn` ported.
- Cocos var không map được node → bịa node name.
- Invent effect không có trong Cocos JS.
- Gọi native spine runtime API trực tiếp trong `.gd` thay vì wrapper documented trong § Spine animation pattern (vỡ compile khi runtime vắng + bỏ skin localize).
- Mark spine `ported` khi runtime addon chưa cài hoặc `.spine-json` chưa import được (false-green) — phải convert + import + load OK đã.
- Skip skin-localize port khi source có `setSkinLocalize` (silent visual regression cho non-default-language builds).
- Port particle (.plist) / custom GLSL shader (vẫn defer + log).

## Outputs

| File | Tạo/Sửa |
|---|---|
| `client/modules/{feature}/.../{scene}.gd` | SỬA — chèn tween/swap/spawn + spine mount + marker |
| `client/modules/{feature}/.../{scene}.showcase.gd` | SỬA — thêm `_test_*` playback |
| `client/assets/spine/<key>/{skeleton.spine-json,skeleton.atlas,skeleton.png,skeleton_data.tres}` | TẠO — spine convert (per key, nếu có spine) |
| `client/tests/{feature}/unit/test_{feature}_spine_fx.gd` | TẠO (nếu wire spine) — guard skip khi runtime vắng |
| `specs/{feature}/effect/effect-progress.yml` | per scene tracker |
| `specs/{feature}/effect/effect-report.md` | per scene: ported / deferred / skipped-commented |

> **Spine runtime prereq:** cần runtime addon documented trong `specs/ARCHITECTURE.md` § Spine animation pattern bullet "Runtime addon" (`.gdextension` + binary platform). Thiếu → convert asset nhưng defer wiring (báo user cài addon theo path documented).
>
> **Pattern reference prereq:** § Spine animation pattern + Pattern 18 trong gdd ARCHITECTURE.md PHẢI có trước khi run effect phase với spine. Cả 2 sinh bởi `/zcocos:design mode: overview` + `/zcocos:gdd mode: overview`. Thiếu → STOP, suggest user chạy overview trước.

## Verify

User mở showcase từng scene trong Godot, click qua `_test_*`, so khớp Cocos. Set `verify: done` per scene. Re-render PROJECT.md sau khi `effect.*: done`.

## Next step in workflow

```
Workflow: gdd → design → code → art → effect ✓
Feature {feature} hoàn tất port (trừ asset deferred — xem effect-report.md).
```
