---
name: zcocos-art
description: "Art-phase port Cocos → Godot cho 1 feature: đọc specs/{feature}/design/ui.yaml + handoff/code-to-art.yml, detect Cocos JSON via ccs.load trace, port relative resources (png/jpg/ttf/fnt/plist) vào client/assets/, convert JSON→.tscn, replace mockup bằng wrapper + rebind controller. Batch cho mọi scene spec'd trong ui.yaml. Trigger: 'port art {feature}', 'wire toàn bộ {feature}', 'art-phase {feature}', '/zcocos:art {feature}', 'wire popup X', 'tạo showcase cho popup'."
user-invocable: false
---

# zcocos-art — Art-phase orchestrator

## Mục đích

Hoàn tất art phase cho 1 feature trong 1 lần chạy:
detect JSON → port resources → convert JSON→.tscn → wire/rebind mockup + showcase, batch cho **mọi scene** spec'd trong `specs/{feature}/design/ui.yaml`.

Nếu user muốn xử lý 1 scene đơn lẻ, vẫn chạy skill này — chỉ định scene cụ thể qua arg `scene:`.

## Khi nào dùng / Khi nào KHÔNG

- **DÙNG** khi: `/zcocos:design` đã chạy (có `specs/{feature}/design/ui.yaml`) VÀ `/zcocos:code` đã gen mockup `.tscn` + controller `.gd` VÀ `specs/{feature}/handoff/code-to-art.yml` tồn tại.
- **KHÔNG dùng** khi: bất kỳ artifact trên còn thiếu — `/zcocos:design` và `/zcocos:code` phải hoàn thành trước.

## Args

```
feature:     <name>       # required — vd: payment
godot_path:  <abs path>   # required — project root chứa client/ và client-cocos/
scene:       <name>       # optional — chỉ xử lý 1 scene; default = tất cả
language:    vi | en      # default vi
```

Thiếu arg required → hỏi user. Art không đọc GDD — scope lấy từ `ui.yaml` và `code-to-art.yml`.

## Input contract

| Input | Dùng cho |
|---|---|
| `specs/{feature}/design/ui.yaml` | scope (`surfaces[]`), `surface.cite`, `scene_path`, `states[]` (showcase scope; `shows[]`), `elements[]` (name/role — gap analysis), `dropped[]` |
| `specs/{feature}/handoff/code-to-art.yml` | `ui:` pointer + `mockup_scenes:` (mockup nào cần replace) |
| `.zcocos.local.json` | `godot_path`, project paths |
| Cocos JS/JSON source (via `surface.cite`) | JSON detection + layout values — real source, không phải GDD |

## 5 quy tắc cốt lõi (wire)

1. **Ported `.tscn` = source of truth** — KHÔNG sửa. Script adapt theo node names trong `.tscn`.
2. **Wrapper pattern** — tạo `.tscn` mới trong module instance ported asset + attach script. Asset gốc giữ nguyên.
3. **Read Cocos source cho values** — cell size, padding, anchor, position offset đều phải grep từ Cocos JS source tại `surface.cite`. **KHÔNG hardcode** path layout — derive `{cocos_src_dir}` = dirname của `cite` trong `ui.yaml surface` (vd `src/modules/features/offer_system/graphics/`). Grep trong dir đó hoặc parent.
4. **`ui.yaml states[]` = scope cho showcase** — chỉ test states liệt kê trong design. Bỏ test cho dead UI.
5. **Y-axis flip** — Cocos Y-up, Godot Y-down. Đảo dấu Y khi copy coords.

---

## Pipeline driver

```
Step 1 (steps/01-prechecks.md)   — chạy 1 lần
Step 2 (steps/02-scope.md)       — chạy 1 lần → ordered scene list (leaves first)

Per scene (dep-order, sequential):
  steps/03-detect-json.md
    → steps/04-port-res.md
    → steps/05-convert.md
    → steps/06-wire-rebind.md
    → steps/07-showcase.md

Step 8 (steps/08-verify.md)      — chạy 1 lần
```

**Giữa các bước**, orchestrator:

- **Đọc tracker** `specs/{feature}/art/wire-progress.yml` trước mỗi scene.
- **Skip** scene đã có `wire: done` + `showcase: done` — không re-process.
- **Skip** steps 04-port-res + 05-convert nếu ported `.tscn` đã tồn tại tại mirror path.
- **STOP + hỏi user** ngay nếu detect-json (step 03) không resolve được JSON path cho 1 scene — không fabricate.
- **STOP** nếu dep của composite scene chưa `wire: done` — topo order từ step 02 đã enforce, nhưng double-check.
- Ghi progress vào tracker sau mỗi scene.

---

## Ràng buộc tổng

1. **Sequential per scene** — không parallel sub-agent (cocos source grep + dep order race-prone).
2. **Dep order strict** — leaf (Cell, Item) wire xong trước composite (Popup, Tab). Topo sort Step 2 bắt buộc.
3. **Không sửa `.tscn` ported** — convert ghi file mới, wire chỉ tạo wrapper.
4. **Không invent scene** — chỉ wire scenes có trong `specs/{feature}/design/ui.yaml`. Cocos JSON dư thừa → skip, log dead UI.
5. **Re-run safe** — scenes đã `wire+showcase done` skip mặc định. `.tscn` ported đã có không bị re-convert.

## Red flags — STOP

- Sửa file `.tscn` ported
- Hardcode layout value mà không grep Cocos source
- Var name trong `.gd` khác node name trong `.tscn`
- Showcase test cho state không có trong `ui.yaml states[]`
- `bind()` trước `add_child()`
- Thiếu `ShowcaseOverlay.attach_if_standalone(self)`
- Quên Y-flip khi copy Cocos coord
- Position node = (cx, cy) mong là center (Godot position = top-left)
- Mark `wire: done` chưa pass wire-blocking checklist
- Method body rỗng `pass` / `# TODO` cho show/bind method cần logic — wire-blocking
- Spawn child mà container không có layout logic (items stack 0,0) — wire-blocking
- Design specs chưa tồn tại → đừng tự gen scope từ Cocos source (sai layer)
- Stub `.gd` chưa có → code phase chưa chạy, dừng + báo user
- Cocos JSON 0 match cho scene design yêu cầu → KHÔNG fabricate, hỏi user

## Outputs

| File | Tạo/Sửa |
|------|---------|
| `client/assets/**/{scene}.tscn` | TẠO (ported — per scene chưa convert) |
| `client/assets/{plist_dir}/{plist_stem}/{frame}.png` | TẠO (frame extract từ sprite-sheet atlas — cần Pillow; xử lý đúng `rotated`) |
| `client/modules/{feature}/scenes/{scene}.tscn` | TẠO wrapper (replace mockup) |
| `client/modules/{feature}/scenes/{scene}.gd` | SỬA (@onready rebind + handlers) |
| `client/modules/{feature}/scenes/{scene}.showcase.gd` | TẠO |
| Cell `.tscn` + `.gd` | TẠO nếu spawn cells |
| `specs/{feature}/art/wire-progress.yml` | UPDATE per scene — ghi per-scene fields: `cocos_json`, `tscn`, `kind`, `deps`, `ported_res` (count + list resources ported bởi step 04), và status `wire`/`showcase`/`verify` |
| `specs/{feature}/art/wire-gap-report.md` | UPDATE per scene |

## Verify

Sau khi skill xong, user mở từng wrapper `.tscn` standalone trong Godot editor:
- ShowcaseOverlay hiện `_test_*` list
- Click qua từng test, verify visual khớp design
- Set `verify: done` trong `wire-progress.yml` per scene

## Next step in workflow

```
Workflow: gdd → design → code → art ✓ → effect

Feature {feature} đã xong art phase. Bước tiếp:
  - Effect / animation:       `/zcocos:effect feature:{feature}`
  - Deep-dive feature khác:   `/zcocos:gdd` mode deep-dive feature: <Y>
  - Tích hợp với main scene:  manual wire vào game flow
```

## Re-render specs/PROJECT.md

Sau khi art deliverables tích hợp xong và `checklist.yml` updated (`art.*: done`), re-render:

```bash
python <skill-root>/../zcocos-design/scripts/render_project_md.py --cwd <cwd>
```

Behavior giống design và code phases — feature catalog refreshes, decisions block preserved.
