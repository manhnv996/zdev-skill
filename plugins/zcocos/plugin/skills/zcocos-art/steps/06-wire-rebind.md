# Step 06 — Wire + Rebind (Mockup Replace)

Mục tiêu: tạo wrapper `.tscn` tại `surface.scene_path` (THAY THẾ mockup code-phase), attach controller `.gd` hiện có, rebind `@onready` vars theo node names trong ported `.tscn`, phân tích gap vs `ui.yaml`, spawn runtime nodes (cell/list/grid) nếu cần. Chạy **per scene**, sau khi ported `.tscn` đã tồn tại (từ step 03 existing/mismatched, hoặc steps 04+05).

> **Mockup là scaffold tạm thời.** Code phase gen mockup tại `surface.scene_path` để stub workflow — art phase THAY THẾ hoàn toàn file đó bằng wrapper thực. Ported asset tại `client/assets/` là source of truth và KHÔNG BAO GIỜ bị chỉnh sửa.

---

## Input từ tracker (wire-progress.yml, per scene)

```
scene_name:   <tên scene, snake_case>
surface_id:   <surface.id trong ui.yaml>
scene_path:   <surface.scene_path — path wrapper .tscn cần ghi, relative to godot_path>
cocos_json:   <abs path đến Cocos .json>
cocos_src:    <abs path đến Cocos JS source — derive từ ui.yaml surface.cite>
tscn_path:    <abs path đến ported .tscn tại client/assets/>
tscn:         existing | converted | mismatched
kind:         composite | sprite-only | facade | variant
deps:         [...]
```

Biến môi trường sẵn có (từ Step 01):

```
{cocos_root}   # abs path đến Cocos project root
{godot_path}   # abs path đến Godot project root
{feature}      # tên feature
```

---

## Bước 1 — Kiểm tra tracker (re-run safety)

Đọc tracker. Nếu entry scene đã có `wire: done` → **SKIP** toàn bộ step 06, báo orchestrator "already wired".

---

## Bước 2 — Locate inputs cho wire

| File | Mục đích |
|------|---------|
| `client/modules/{feature}/scenes/{scene}.gd` | Controller script từ code phase (rebind target) |
| `{tscn_path}` (từ tracker) | Ported asset — source of truth, KHÔNG sửa |
| `specs/{feature}/design/ui.yaml` — section surface này | `elements[]` (name + role), `states[]` — scope gap analysis |
| `specs/{feature}/handoff/code-to-art.yml` | `ui:` + `mockup_scenes:` — layout hints từ code phase |
| Step-04 port-res manifest (JSON printed bởi `port_res_for_json.py`, recorded trong tracker cạnh `ported_res`) — `missing[]` (nếu có) | Danh sách resources referenced trong JSON nhưng KHÔNG tìm thấy trên disk — nguồn gap "missing texture" |
| `{cocos_src}` (từ tracker) | Cocos JS source — grep layout values (cell size, padding, position) |

**Kiểm tra bắt buộc:**

- `client/modules/{feature}/scenes/{scene}.gd` không có → **STOP**: "Controller `.gd` không tồn tại — code phase chưa chạy cho scene `{scene_name}`. Chạy `/zcocos:code {feature}` trước."
- `{tscn_path}` không có → **STOP**: "Ported `.tscn` không tồn tại tại `{tscn_path}` — Step 05 chưa convert. Kiểm tra lại pipeline."

**Dep verification:**

- List deps từ tracker `deps:` field.
- Mỗi dep phải có `wire: done` trước khi wire composite. Topo sort từ Step 02 đã enforce — double-check.
- Nếu dep pending → **STOP**, báo user: "Dep `{dep}` chưa `wire: done` — phải wire dep trước."

---

## Bước 3 — Đọc ui.yaml cho scene

Mở `specs/{feature}/design/ui.yaml`, tìm surface có `id: {surface_id}`:

```yaml
# Trích từ ui.yaml shape:
surfaces:
  - id: {surface_id}
    scene_path: "modules/{feature}/scenes/{scene}.tscn"   # target wrapper path
    elements:
      - { name: ..., role: ..., cite: ... }
    states:
      - { id: ..., desc: ..., shows: [...], cite: ... }
    reactions:
      - { id: ..., trigger: ..., emit: ..., cite: ... }
      # reactions có emit: → signal name = emit value
```

Thu thập:
- `scene_path` → đây là path của wrapper `.tscn` cần tạo (= `{godot_path}/{scene_path}`).
- `elements[]` → các widget/node logic cần bind (name + role) — dùng cho gap analysis.
- `states[].shows` → array tên element hiển thị ở state này — dùng cho gap analysis.
- `reactions[]` có `emit:` → connect signal; signal name = emit value.

---

## Bước 4 — Tạo wrapper .tscn (REPLACE mockup)

**Target path:** `{godot_path}/{surface.scene_path}` — đây là file mockup code-phase tạo ra. Ghi đè hoàn toàn.

```
[gd_scene load_steps=3 format=3]

[ext_resource type="Script" path="res://modules/{feature}/scenes/{scene}.gd" id="1_script"]
[ext_resource type="PackedScene" path="res://{ported_rel}" id="2_view"]

[node name="{PascalCaseName}" instance=ExtResource("2_view")]
script = ExtResource("1_script")
```

Trong đó `{ported_rel}` = relative path của `{tscn_path}` so với `{godot_path}` (vd `client/assets/features/offer/static/ui/node_base.tscn`).

**Quy tắc bất biến:**
- KHÔNG sửa ported `.tscn` tại `client/assets/` — wrapper chỉ instance nó.
- Mockup cũ tại `scene_path` là throwaway scaffold — wrapper này thay thế hoàn toàn.
- Ported asset trong `client/assets/` là source of truth và không bao giờ bị chỉnh sửa.

### Sub-pattern: Facade

Design `ui.yaml` ghi `kind: facade` / surface thuộc cross-feature owner / không cần subclass riêng cho feature này.

> `kind: facade` đã được classify ở step 03 và ghi vào tracker — step 06 đọc `kind: facade` từ tracker và áp sub-pattern trực tiếp, không re-detect. Mô tả "cross-feature owner / không cần subclass" là lý do phân loại, không phải chỉ dẫn re-detection.

- KHÔNG tạo wrapper `.tscn` riêng — controller `.gd` chỉ là facade delegate sang cross-feature service (autoload hoặc module khác).
- Grep project cho autoload có method tương ứng (toast/popup/error/loading service phổ biến ở framework layer).
- Nếu cross-feature service chưa port: emit terminal signal ngay qua `call_deferred("emit_signal", "<name>")` để upstream flow không hang, log warning, ghi TODO `re-wire when <X> ported`.

### Sub-pattern: Variant

Cocos source có `XxxClass.extend({})` thin override (cùng UI template, config khác, < 50 lines, không override visual).

> `kind: variant` đã được classify ở step 03 và ghi vào tracker — step 06 đọc `kind: variant` từ tracker và áp sub-pattern trực tiếp, không re-detect. Mô tả `XxxClass.extend({})` là lý do phân loại, không phải chỉ dẫn re-detection lại ở step 06.

- Wrapper `.tscn` cho variant instance **cùng ported asset** như base scene, attach `variant_scene.gd`.
- `variant_scene.gd` `extends BaseSceneClass` (match Cocos extend hierarchy).
- Override methods cho config differences.

### Sub-pattern: Composite

Scene chứa sub-scene deps:

- **Static dep** (luôn hiện) → instance trong wrapper `.tscn`:
  ```
  [ext_resource type="PackedScene" path="res://modules/{feature}/scenes/{dep}.tscn" id="3_dep"]
  [node name="{DepName}" parent="." instance=ExtResource("3_dep")]
  ```
- **Dynamic dep** (spawn runtime) → `preload` trong `.gd` (xem Bước 8–9):
  ```gdscript
  const DEP_SCENE: PackedScene = preload("res://modules/{feature}/scenes/{dep}.tscn")
  ```

---

## Bước 5 — Update controller .gd (rebind @onready + signals)

Pattern chuẩn:

```gdscript
## Brief purpose. Bound to ported .tscn ({ported_rel}).
class_name {PascalCaseName}
extends {RootType}

# signals giữ từ stub code phase

@onready var {snake_name}: {Type} = ${snake_name_in_tscn}
# ... một @onready per node mà script cần access

func _ready() -> void:
    # wire signals
    # vd: btn_confirm.pressed.connect(_on_btn_confirm_pressed)
    ShowcaseOverlay.attach_if_standalone(self)  # cuối _ready, bắt buộc
```

**Quy tắc:**

- Var name = **snake_case của node name trong ported `.tscn`** — KHÔNG đổi tên theo design spec. Đọc node names từ `{tscn_path}` trước khi viết `@onready`.
- Type khớp `[node type=...]` trong ported `.tscn`.
- Connect signals trong code — KHÔNG dùng `.tscn` signal binding.
- `ShowcaseOverlay.attach_if_standalone(self)` phải nằm cuối `_ready()`.

---

## Bước 6 — Phân tích gap vs ui.yaml (FORCING FUNCTION)

**BẮT BUỘC:** trước khi mark `wire: done`, scan **TỪNG NODE** trong ported `.tscn` + cross-check với `ui.yaml` `elements[]`, `states[].shows`, và `missing[]` từ step-04 port-res manifest (JSON printed bởi `port_res_for_json.py` — nếu có). KHÔNG skip dù scene "đơn giản".

> **Nguồn gap analysis:** `ui.yaml` `elements[]` và `states[].shows` — đây là nguồn duy nhất, không đọc GDD hay bất kỳ file ngoài scope design+tracker. `shows` là array tên element (`["btn_confirm", "lbl_title"]`). `elements[].name` là node name cần bind.

### Bảng phân loại gap

| Type | Block wire? | Khi solve | Ví dụ |
|------|-------------|-----------|-------|
| **Wire-blocking** — production logic không work | YES — block `wire: done` | NGAY (Bước 7–9) | List spawn không có layout (items stack 0,0); `bind_pack()` body rỗng nhưng cần populate; `LineEdit` thay vì `Label` cho input state |
| **Showcase-blocking** — production work, showcase test không chạy | NO — block `showcase: done` | Khi viết showcase | Thiếu `ShowcaseOverlay.attach_if_standalone(self)`; thiếu signal expose method |
| **Visual-polish** — logic work, mỹ thuật chưa đúng | NO | Defer | Hardcoded placeholder text; texture chưa swap; spacing cosmetic |
| **Dead UI** — node có trong ported `.tscn` nhưng Cocos source không ref | NO | KHÔNG solve | Grep confirm dead → document only |
| **Framework chrome** — close/OK button thiếu hoàn toàn | Hỏi user | — | `btn_close` không có trong `.tscn` lẫn outer chrome |

### Wire-blocking checklist (PHẢI pass trước khi mark `wire: done`)

- [ ] Mọi `@onready var` đều có node tương ứng trong ported `.tscn` (không null)
- [ ] Mọi signal handler đã connect (`button.pressed`, `gui_input`, v.v.)
- [ ] Mọi `show_*` / `bind_*` method body **không rỗng** — populate state đúng `ui.yaml elements[]`
- [ ] List/carousel/grid spawn có **layout logic** (position formula, không stack 0,0)
- [ ] Toggle state methods có visual response — không placeholder `# TODO`
- [ ] Sub-component containers (tab strip, panel host) có **spacing/direction** khi spawn children

Fail bất kỳ item nào → gap là **wire-blocking** → KHÔNG mark `wire: done`.

### Common patterns

| Gap | Why | Action |
|-----|-----|--------|
| `ui.yaml elements` có `role: list` | Cocos `CustomTableView` runtime | Critical → spawn (Bước 7–9) |
| `ui.yaml` ghi `LineEdit`, ported `.tscn` có `Label` | Cocos native EditBox bridge | Critical nếu state cần input; Cosmetic nếu display-only |
| Empty container node trong ported `.tscn` | Cells spawn runtime | Critical → add layout + populate |
| Logo/texture path placeholder | Texture chưa map | Cosmetic — deferred |

---

## Bước 7 — Đọc Cocos source cho layout values (khi cần spawn runtime)

```bash
# {cocos_src} từ tracker (derive từ ui.yaml surface.cite trong step 03) — KHÔNG hardcode path
grep -n "cellSize\|setCellSize\|paddingX\|originPos\|setPosition\|NodeX.size" \
  "{cocos_src}"
```

Mở rộng sang parent dir nếu cần:

```bash
grep -rn "cellSize\|paddingX\|originPos" "$(dirname '{cocos_src}')/"
```

Extract:
- Cell size từ `cc.size(W, H)` hoặc `NodeX.size`
- Padding từ `paddingX`, `paddingY`, `separator`
- Container offset từ `nodeContainer.y = N`, `originPos = cc.p(x, y)`
- Layout rules (rows by count, columns formula)

Đưa vào `const` trong `.gd` — **KHÔNG hardcode giá trị trực tiếp** trong skill này.

---

## Bước 8 — Y-flip + position rules

| Cocos (Y-up) | Godot (Y-down) |
|--------------|----------------|
| `node.y = -N` (below origin) | `node.position.y = +N` |
| `posY = (rows/2 - row) * H` | `posY = (row - rows/2) * H` |
| `setPosition(cx, cy)` cell center (anchor 0.5) | `position = Vector2(cx, cy) - size * 0.5` |

**Bắt buộc:** đảo dấu Y bất kỳ khi nào copy coords từ Cocos sang Godot.

---

## Bước 9 — Spawn runtime nodes (nếu cần)

Dùng khi `ui.yaml elements[]` có `role: list` / `role: container` và ported `.tscn` chỉ có container rỗng.

Pattern (values từ Cocos source — bước 7, không hardcode):

```gdscript
const CELL_SCENE: PackedScene = preload("res://...")
const CELL_SIZE := Vector2(W, H)         # <- từ Cocos NodeX.size
const CELL_SPACING := P                   # <- từ Cocos paddingX
const CONTAINER_Y := Y                    # <- Cocos originPos.y (Y-flip áp dụng)

var _cells_root: Control = null


func _ensure_cells_root() -> void:
    if _cells_root != null:
        return
    _cells_root = Control.new()
    _cells_root.set_anchors_preset(Control.PRESET_CENTER)
    _cells_root.position = Vector2(0.0, CONTAINER_Y)
    _cells_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(_cells_root)


func show_for_items(items: Array) -> void:
    _ensure_cells_root()
    for child in _cells_root.get_children():
        child.queue_free()
    for i in range(items.size()):
        var cell := CELL_SCENE.instantiate()
        _cells_root.add_child(cell)    # FIRST — @onready chỉ set khi vào tree
        cell.bind(items[i])             # SECOND — sau khi node enter tree
```

**Bắt buộc thứ tự:** `add_child` TRƯỚC `bind()`/init SAU. Đảo thứ tự → `@onready` null.

---

## Bước 10 — Cell .gd (nếu spawn cells)

```gdscript
class_name {Cell}
extends {RootType}

const CELL_SIZE := Vector2(W, H)   # từ Cocos source (bước 7)

@onready var ...   # refs theo node names trong ported .tscn cell


func _ready() -> void:
    # anchor center matches Cocos default (0.5, 0.5)
    anchor_left = 0.5
    anchor_right = 0.5
    anchor_top = 0.5
    anchor_bottom = 0.5
    offset_left = -CELL_SIZE.x * 0.5
    offset_right = CELL_SIZE.x * 0.5
    offset_top = -CELL_SIZE.y * 0.5
    offset_bottom = CELL_SIZE.y * 0.5


func set_center_position(p: Vector2) -> void:
    position = p - CELL_SIZE * 0.5
```

---

## Bước 11 — Gate `wire: done`

Trước khi mark wire done, verify wire-blocking checklist (Bước 6) pass đủ:

- Còn wire-blocking gap → **KHÔNG mark `wire: done`**, để `wire: pending`. Ghi gap vào `wire-gap-report.md` + notes.
- Showcase-blocking / visual-polish / dead-UI gaps **KHÔNG block wire** — ghi vào gap report với label tương ứng (`SHOWCASE-BLOCKING`, `VISUAL-POLISH`, `DEAD-UI`), defer sang step 07 hoặc sau. Showcase-blocking gaps tìm thấy ở bước này được ghi vào gap report và truyền forward sang step 07 (showcase) — chúng KHÔNG block `wire: done`.

Khi pass:

```yaml
# wire-progress.yml entry cập nhật
{scene_name}:
  wire: done      # CHỈ set khi wire-blocking checklist pass
  showcase: ~     # step 07 sẽ set
  verify: pending # user set sau khi run editor
  notes: "summary of gaps fixed / unresolved"
```

---

## Quy tắc bất biến

1. **Ported `.tscn` tại `client/assets/` = source of truth** — KHÔNG SỬA dù bất kỳ lý do gì. Script adapt theo node names trong đó.
2. **Wrapper ghi đúng `scene_path`** — đây là path mockup code-phase đã tạo; art phase ghi đè hoàn toàn.
3. **`@onready` var name = snake_case node name trong ported `.tscn`** — KHÔNG rename theo design spec.
4. **Grep Cocos source cho values** — KHÔNG hardcode cell size, padding, position. Dùng `{cocos_src}` từ tracker.
5. **`add_child` TRƯỚC `bind()`** — bắt buộc, không ngoại lệ.
6. **Y-flip bắt buộc** khi copy bất kỳ coord Cocos nào.

---

## Red flags — STOP

- Sửa ported `.tscn` tại `client/assets/` (bất kỳ lý do gì)
- Hardcode layout value không grep từ `{cocos_src}`
- Var name trong `.gd` khác node name trong ported `.tscn`
- `bind()` trước `add_child()`
- Quên Y-flip khi copy Cocos coord
- `position = (cx, cy)` mà mong là center (Godot position = top-left)
- Mark `wire: done` chưa pass wire-blocking checklist (Bước 6)
- Method body rỗng `pass` / `# TODO` cho `show_*`/`bind_*` cần logic — wire-blocking
- Spawn child mà container không có layout logic (items stack 0,0) — wire-blocking
- Đọc scope từ GDD hay file ngoài `ui.yaml` + tracker — art chỉ đọc `specs/{feature}/design/ui.yaml` + `wire-progress.yml`

---

## Exit condition

Step 06 kết thúc thành công khi:

- Wrapper `.tscn` đã ghi tại `{godot_path}/{surface.scene_path}` (mockup replaced).
- Controller `.gd` đã rebind `@onready` + signals.
- Wire-blocking checklist pass (hoặc gap report ghi rõ lý do pending).
- Tracker updated với `wire: done` (hoặc `wire: pending` kèm notes).
- Gap report (`specs/{feature}/art/wire-gap-report.md`) updated với mọi gap được phân loại.

→ Báo orchestrator: "Step 06 (wire-rebind) done cho `{scene_name}` — wire: {done|pending}. Tiếp tục Step 07 (showcase)."
