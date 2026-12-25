# Step 04 — Port Resources (Deep-dive)

Mục tiêu: với mỗi Cocos UI `.json` đã resolve ở Step 03, chạy scanner script để mirror-copy toàn bộ resource được tham chiếu (png, jpg, ttf, fnt) vào `client/assets/`, **extract sprite-sheet atlas thành frame PNG riêng lẻ**, ghi kết quả vào tracker. Chạy **per scene**, chỉ khi Step 03 xác định `tscn: missing`.

## Sprite-sheet sub-image — cách Cocos tham chiếu frame

Cocos UI không trỏ trực tiếp tới file PNG khi sprite dùng frame trong atlas. `FileData` có dạng:

```json
{"Type": "PlistSubImage", "Path": "img_cs_arrow.png", "Plist": "features/.../texture/pack_cs_spin.plist"}
```

- `Path` = **tên frame** bên trong atlas (KHÔNG phải file độc lập tại `res/img_cs_arrow.png`).
- `Plist` = path tới atlas `.plist`.

Godot không có atlas kiểu Cocos → mỗi frame phải thành 1 `Texture2D` thật. Scanner (`port_res_for_json.py`) detect `Plist` key, **extract TẤT CẢ frame** của atlas vào `assets/{plist_dir}/{plist_stem}/{frame}.png` qua module `cocos_plist_atlas.py` (xử lý đúng `rotated=true`: crop swap w/h rồi xoay 90° CCW). Step 05 sẽ trỏ sprite vào frame PNG đã extract — mapping deterministic chung giữa 2 step (`cocos_plist_atlas.extracted_assets_relpath`).

> Frame name NOT thành standalone image — nếu `FileData.Path` không có `Plist` đi kèm thì mới coi là file thường.

---

## Gating — Chỉ chạy khi `tscn: missing`

Đọc `specs/{feature}/art/wire-progress.yml`, entry cho scene hiện tại:

- `tscn: existing` → **SKIP** toàn bộ step này. Báo orchestrator → chuyển sang **Step 06 (wire-rebind)**.
- `tscn: mismatched` → **SKIP** toàn bộ step này. Báo orchestrator → chuyển sang **Step 06 (wire-rebind)**.
- `tscn: missing` → tiếp tục.

---

## Input từ tracker (đã ghi bởi Step 03)

```
cocos_json:  <abs path đến Cocos .json, đã verified tồn tại>
cocos_src:   <abs path đến JS source>
tscn_path:   <mirror tscn abs path, chưa tạo>
tscn:        missing
```

Biến môi trường sẵn có (từ Step 01):

```
{cocos_root}        # abs path đến Cocos project root (chứa res/)
{godot_path}        # abs path đến Godot project root
{feature}           # tên feature
{cocos_json_abs}    # = cocos_json từ tracker (abs path)
{skill_root}        # abs path đến thư mục skill zcocos-art
```

---

## Bước 1 — Chạy scanner script

```
py -3 <skill-root>/scripts/port_res_for_json.py {cocos_json_abs} \
  --cocos-root {cocos_root} --godot-root {godot_path}/client
```

- **`{cocos_json_abs}`** — path tuyệt đối đến Cocos `.json` (từ tracker `cocos_json`).
- **`--cocos-root {cocos_root}`** — Cocos project root; script sẽ resolve tất cả resource tại `{cocos_root}/res/{rel}`.
- **`--godot-root {godot_path}/client`** — Godot `client/` root; resource được mirror vào `{godot_path}/client/assets/{rel}`.

Script in một JSON manifest ra stdout. Capture stdout vào biến `{manifest}`.

**Nếu script exit non-zero hoặc stdout không parse được JSON** → STOP:
> "port_res_for_json.py thất bại cho `{scene_name}` (exit code: {code}). Stderr: {stderr}. Kiểm tra đường dẫn và quyền truy cập."

---

## Bước 2 — Parse JSON manifest

Manifest có cấu trúc:

```json
{
  "images":     ["assets/...", ...],
  "fonts":      ["assets/...", ...],
  "plists":     ["assets/{plist_dir}/{stem}/{frame}.png", ...],
  "scene_deps": ["rel/path/to/dep.json", ...],
  "missing":    ["rel/path/...", ...]
}
```

- **`plists`** = các frame PNG **đã extract** từ sprite-sheet atlas (1 entry / frame). Một atlas `pack_cs_spin.plist` 64 frame → 64 entry. (Nếu một `FileData.Path` hiếm hoi trỏ thẳng tới `.plist` thì entry là `.plist` + `.png` raw — legacy.)
- **`missing`** chứa atlas plist nếu không tìm thấy `.plist` nguồn hoặc PNG atlas của nó.

**Tính `ported_res`:**

```
ported_list = manifest["images"] + manifest["fonts"] + manifest["plists"]
ported_count = len(ported_list)
```

(Combine images + fonts + plists thành một list duy nhất; scene_deps và missing không tính vào ported_res.)

---

## Bước 3 — Ghi `ported_res` vào tracker

Ghi vào `specs/{feature}/art/wire-progress.yml`, entry cho scene này:

```yaml
{scene_name}:
  cocos_json:   "..."    # giữ nguyên
  cocos_src:    "..."    # giữ nguyên
  tscn_path:    "..."    # giữ nguyên
  tscn:         missing  # giữ nguyên — chưa convert ở step này
  ported_res:
    count: {ported_count}
    files:
      - "assets/..."
      # ... toàn bộ ported_list
```

(Giữ nguyên các field khác đã có trong entry nếu re-run.)

---

## Bước 4 — Xử lý `missing[]`

Resource trong `manifest["missing"]` là file có trong JSON nhưng không tìm thấy trong `{cocos_root}/res/`. Đây là **visual-polish gap** (không wire-blocking).

Ghi vào gap report (`specs/{feature}/art/wire-gap-report.md`), section **Ported resources**:

```markdown
### Missing textures / fonts — {scene_name}

| Path (relative) | Loại | Ghi chú |
|---|---|---|
| {rel_path} | image/font/plist | Không tìm thấy trong cocos_root/res/ |
```

Lý do phân loại là **visual-polish** (không wire-blocking): file bị thiếu không ngăn wiring node, chỉ ảnh hưởng hiển thị texture. Step 08 (verify) sẽ tổng hợp lại.

---

## Bước 5 — Xử lý `scene_deps[]`

`scene_deps` là list các path `.json` tương đối (ví dụ `"ui/table/node_card.json"`) — đây là `ProjectNodeObjectData` sub-scene được tham chiếu từ scene hiện tại.

### 5a — So sánh với scope hiện tại

Đọc ordered scene list (từ Step 02). Với mỗi dep trong `scene_deps[]`:

1. Tính `dep_basename` = stem của path (vd `node_card`).
2. Tìm scene entry có `scene_name` khớp `dep_basename` hoặc có `cocos_json` (từ tracker) khớp path dep.
3. **Đã trong scope** → không cần làm gì — dep sẽ được port ở pass trước (topo sort đảm bảo leaves trước).
4. **Chưa trong scope** → dep hoàn toàn mới phát hiện tại bước scan JSON.

### 5b — Dep mới xuất hiện giữa loop

Nếu dep chưa trong scope và chưa được port:

1. **Thêm dep vào scope**: tạo scene entry mới với `scene_name = {dep_basename}`, `cocos_json = {cocos_root}/res/{dep_path}`, `deps = []`.
2. **Báo orchestrator** dừng loop hiện tại tạm thời:
   > "Phát hiện dep mới `{dep_basename}` (`{dep_path}`) khi scan JSON `{scene_name}`. Dep này chưa trong scope. Orchestrator cần re-order: xử lý `{dep_basename}` trước (Step 03→05→06) rồi quay lại `{scene_name}`."
3. Orchestrator chèn dep vào đầu queue, xử lý dep trước (Step 03 → 04 → 05 → 06 cho dep), sau đó tiếp tục với scene hiện tại.

---

## Bước 6 — Xử lý resource out-of-scope

Scanner chỉ xử lý **png / jpg / ttf / fnt / plist sprite-sheet**. Nếu scan JSON phát hiện các loại tài nguyên sau (xuất hiện trong warnings từ stderr hoặc detected by type), **KHÔNG** attempt port — thay vào đó log TODO:

| Loại | Phân biệt | Skill chuyên biệt |
|---|---|---|
| Particle `.plist` | Usage context là `ParticleSystemObjectData` (không phải sprite-sheet atlas) | `cocos-port-res` particle section |
| Spine (`.json` + `.atlas` + `.png`) | File animation Spine, thường có key `"skeleton"` hoặc `"bones"` | `cocos-spine-converter` |
| DragonBones (`.dbbin` / `_ske.json` + `_tex.json`) | Animation DragonBones format | `dragonbones-convert` |
| Shader (`.glsl`, `.vert`, `.frag`, `.effect`) | Custom shader effect | `cocos-shader-convert` |

> **Lưu ý phân biệt plist:** sprite-sheet `.plist` (có key `frames` và `metadata`) DO được scanner xử lý. Particle `.plist` (có key `particleLifespan`, `speed`, v.v.) thì KHÔNG — phân biệt theo usage ctype trong JSON (`ParticleSystemObjectData`).

> **BMFont màu/outline (`.fnt`):** một số bitmap font game baked màu + outline vào RGB của page, dùng channel encoding (`alphaChnl=1`) để Cocos shader tô fill/outline riêng. Godot không có shader đó → flatten thành mask đơn sắc rồi tô `font_color` → mất màu/outline (chữ trắng phẳng). `port_font` tự rewrite flag (`alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4`, `chnl=15`) để Godot render RGB của page nguyên bản. No-op cho font mono thường (`alphaChnl≠1`). Nếu `.fnt` đã port trước đó, xoá `.import` để Godot reimport.

Ghi TODO vào gap report:

```markdown
### Out-of-scope resources — {scene_name}

- [ ] TODO: `{path}` — loại {particle/Spine/DragonBones/shader}. Dùng skill `{skill-name}` để port.
```

Những TODO này là **visual-polish** (không wire-blocking) trừ khi user xác định ngược lại.

---

## Exit condition

Step 04 kết thúc thành công khi:

- `port_res_for_json.py` đã chạy thành công (exit 0, stdout là JSON hợp lệ).
- `ported_res` (count + list) đã ghi vào tracker.
- `missing[]` đã được fold vào gap report.
- `scene_deps[]` đã được kiểm tra và dep mới (nếu có) đã được xử lý.
- Resource out-of-scope (nếu có) đã được log TODO.

→ Báo orchestrator: "Step 04 (port-res) done cho `{scene_name}` — ported {ported_count} resources → tiếp tục Step 05 (steps/05-convert.md)."
