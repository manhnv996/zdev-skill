# Step 03 — Detect JSON (Grep-and-Follow)

Mục tiêu: với mỗi scene trong ordered list từ Step 02, xác định đường dẫn Cocos UI `.json` tương ứng bằng cách trace `ccs.load(...)` qua grep-and-follow, sau đó tính mirror `.tscn` path trong Godot. Chạy **per scene**, sequential.

> **Đây là quy tắc hành vi quan trọng nhất của toàn skill.** Không fabricate, không guess — chỉ trace thực sự. Nếu không resolve được → ASK user.

---

## Input từ Step 02 (per scene)

```
scene_name:   <tên scene, snake_case>
surface_id:   <surface.id trong ui.yaml>
cite:         <surface.cite — vd "OfferSystemGuiBase.js:42">
scene_path:   <surface.scene_path trong godot project>
kind:         <scene|popup|component|overlay>
```

Biến môi trường sẵn có (từ Step 01):

```
{cocos_root}   # abs path đến Cocos project root (có res/ và src/)
{godot_path}   # abs path đến Godot project root
{feature}      # tên feature
```

---

## Bước 1 — Kiểm tra tracker (re-run safety)

Đọc `specs/{feature}/art/wire-progress.yml`. Nếu entry cho scene này đã có cả `cocos_json` lẫn `cocos_src` (non-empty) → **SKIP** toàn bộ bước 2–5, đọc giá trị từ tracker, chuyển thẳng sang **Bước 6** (kiểm tra mirror `.tscn`).

---

## Bước 2 — Mở file tại `surface.cite`

Parse `surface.cite` theo format `{filename}:{line}` (vd `OfferSystemGuiBase.js:42`).

1. Tìm file JS tương ứng trong `{cocos_root}`:
   ```
   grep -rl "{filename}" {cocos_root}/src/
   ```
   - **1 match** → đó là `{cocos_src}`. Ghi nhận.
   - **0 match** → tìm rộng hơn trong toàn `{cocos_root}`:
     ```
     grep -rl "{filename}" {cocos_root}/
     ```
     Nếu vẫn 0 → STOP: "Không tìm thấy `{filename}` trong `{cocos_root}`. Kiểm tra lại `surface.cite` trong `ui.yaml`."
   - **Nhiều match** → chọn match nằm gần nhất với `src/` (ưu tiên `src/modules/`), hoặc ASK user nếu không phân biệt được.

2. Đọc `{cocos_src}` tại vùng dòng `{line}` (±10 dòng để lấy context).

---

## Bước 3 — Locate `ccs.load(...)` call

> **Chỉ trace `ccs.load(...)`.** Đây là tín hiệu loader duy nhất đáng tin cậy để định vị Cocos UI JSON.
> **KHÔNG hardcode** các hàm khác (`setUIJson`, `getUIRes`, `loadCCS`, `require`) làm primary trace pattern — chúng có thể xuất hiện trong codebase nhưng không phải anchor chính cho bước này.

Trong vùng dòng `{line}` ±10:

```
grep -n "ccs\.load" {cocos_src}
```

- **1 match trong vùng** → đó là call cần trace. Lấy toàn bộ argument bên trong `ccs.load(...)` — gọi là **`{token}`**. Treat `{token}` là opaque string, không assume shape.
- **0 match trong vùng** → mở rộng scan toàn file: `grep -n "ccs\.load" {cocos_src}`. Lấy match gần `{line}` nhất.
- **Vẫn 0 match** → chuyển sang **Bước 4 (Fallback)**.
- **Nhiều match** → lấy match có line number gần `{line}` nhất; nếu đồng đều → ưu tiên match có context (comment, tên function gần) liên quan đến scene.

---

## Bước 4 — Grep-and-follow resolve `{token}` → `.json` path

Sau khi có `{token}`, thực hiện resolve chain:

### 4a — Direct `.json` path

Nếu `{token}` trông như một path chứa `.json` (vd `"features/offer/static/ui/node_base.json"`) → đây là path trực tiếp.

```
json_path = {cocos_root}/res/{token}
```

Kiểm tra file tồn tại. Nếu có → **done**, ghi nhận `{cocos_json}`.

### 4b — Symbol resolve (vd `res.offerBase`, `RESOURCES.panelA`)

Nếu `{token}` là một symbol (không chứa `/`, không kết thúc `.json`):

1. Lấy tên field cuối: `{basename}` = phần sau dấu `.` cuối (vd `offerBase` từ `res.offerBase`).
2. Grep trong `{cocos_root}`:
   ```
   grep -rn "{basename}" {cocos_root}/src/
   ```
3. Tìm dòng có pattern `{basename}\s*=\s*"..."` hoặc `{basename}:\s*"..."` → extract value bên trong quotes → gọi là `{resolved}`.
4. Nếu `{resolved}` kết thúc `.json` → `json_path = {cocos_root}/res/{resolved}`. Kiểm tra tồn tại → done.
5. Nếu `{resolved}` lại là một symbol khác → **lặp lại bước grep-and-follow, tối đa thêm 2 lần nữa (tổng 3 cấp)** (grep `{resolved}` → lấy value → kiểm tra `.json`).
6. Sau 3 cấp vẫn chưa ra `.json` → **Fallback**.

### 4c — Relative path (không có `.json` suffix rõ ràng)

Nếu `{token}` trông như path tương đối nhưng không có extension:

1. Thử append `.json`: `{cocos_root}/res/{token}.json` — kiểm tra tồn tại → done nếu có.
2. Glob `{cocos_root}/res/**/{basename}.json` (với `{basename}` = filename cuối của token) → nếu 1 match → done.
3. Nếu 0 hoặc nhiều match → **Fallback**.

---

## Bước 5 — Fallback (chỉ khi Bước 3–4 không resolve được)

Thực hiện theo thứ tự:

### 5a — Parent class trace

Tìm class cha trong `{cocos_src}`:

```
grep -n "extends\|\.extend(" {cocos_src}
```

Lấy tên class cha → tìm file JS tương ứng trong `{cocos_root}/src/` → retry từ **Bước 3** trên file cha.

Tối đa **3 cấp** parent. Nếu vẫn không resolve → sang 5b.

### 5b — Glob by scene-name variants

Tạo các biến thể tên từ `scene_name`:

- snake_case: `{scene_name}` (vd `offer_popup`)
- camelCase: `offerPopup`
- PascalCase: `OfferPopup`
- với prefix `node_`: `node_{scene_name}`

Glob:

```
glob {cocos_root}/res/**/<variant>.json   # thử từng variant
```

- **0 match** → sang 5c.
- **1 match** → dùng path đó. Ghi cảnh báo: "Fallback glob match — xác nhận lại với user nếu scene này là scene chính."
- **Nhiều match** → sang 5c.

### 5c — ASK user

```
STOP + hỏi user:
"Không tìm thấy Cocos UI JSON cho scene `{scene_name}` (surface: {surface_id}).
Đã trace ccs.load tại {cocos_src}:{line}, grep token `{token}`, thử parent classes + glob variants — không resolve.
Vui lòng cung cấp đường dẫn tuyệt đối (hoặc relative đến {cocos_root}/res/) đến file .json."
```

**KHÔNG fabricate path.** Chờ user cung cấp → validate file tồn tại → tiếp tục.

---

## Bước 6 — Tính mirror `.tscn` path

Sau khi có `{cocos_json}` (abs path):

```
rel      = relative path của {cocos_json} so với {cocos_root}/res/
           vd "features/offer/static/ui/node_base.json"

mirror   = {godot_path}/client/assets/{rel với .json → .tscn}
           vd "{godot_path}/client/assets/features/offer/static/ui/node_base.tscn"
```

Ghi nhận `{mirror_tscn}`.

---

## Bước 7 — Cache vào tracker

Ghi vào `specs/{feature}/art/wire-progress.yml`, entry cho scene này:

```yaml
{scene_name}:
  cocos_json: "{cocos_json}"   # abs path đến .json
  cocos_src:  "{cocos_src}"    # abs path đến JS source file
  tscn_path:  "{mirror_tscn}"  # mirror path (cập nhật lại ở Bước 8 nếu mismatched)
  tscn:       ~                # điền sau Bước 8: existing | mismatched | missing
```

(Giữ nguyên các field khác đã có trong entry nếu re-run.)

---

## Bước 8 — Kiểm tra mirror `.tscn`

### 8a — Exact mirror path

Kiểm tra `{mirror_tscn}` tồn tại:

- **Có** → ported `.tscn` đã tồn tại. Ghi vào tracker: `tscn_path: "{mirror_tscn}"`, `tscn: existing`. **Skip** Step 04 (port-res) và Step 05 (convert). Báo orchestrator → chuyển sang **Step 06 (wire-rebind)**.
- **Không có** → sang 8b.

### 8b — Fallback glob

Glob `{godot_path}/client/assets/**/{basename}.tscn` (với `{basename}` = stem của `cocos_json`):

- **1 match** → file tồn tại nhưng ở path khác (đã di chuyển). Dùng match đó làm `tscn_path`. Ghi tracker: `tscn_path: "{match_path}"`, `tscn: mismatched`. Log cảnh báo:
  > "Cảnh báo: `.tscn` tìm thấy tại path khác với mirror — `{match_path}` thay vì `{mirror_tscn}`. Kiểm tra xem file đã bị move chưa."
  Skip Step 04 + 05. Chuyển sang Step 06.
- **0 match** → `.tscn` chưa có. Ghi tracker: `tscn: missing`. Tiếp tục **Step 04 (port-res)** rồi **Step 05 (convert)**.
- **Nhiều match** → ASK user:
  > "Glob tìm thấy nhiều `.tscn` cho `{basename}`: {danh sách}. Vui lòng chọn file đúng."

---

## Worked Example

```
Input:
  scene_name  = offer_popup
  cite        = OfferSystemGuiBase.js:42
  cocos_root  = /project/client-cocos
  godot_path  = /project

Bước 2: grep "OfferSystemGuiBase.js" trong /project/client-cocos/src/
  → /project/client-cocos/src/modules/features/offer_system/graphics/OfferSystemGuiBase.js

Bước 3: grep "ccs\.load" tại vùng dòng 42 ±10
  → line 44: this.loadUI = ccs.load(res.offerBase);
  token = res.offerBase

Bước 4b — Symbol resolve:
  basename = "offerBase"
  grep "offerBase" trong /project/client-cocos/src/
  → res.js line 18: offerBase: "features/offer/static/ui/node_base.json"
  resolved = "features/offer/static/ui/node_base.json"  → kết thúc .json ✓

Kết quả:
  cocos_json  = /project/client-cocos/res/features/offer/static/ui/node_base.json
  cocos_src   = /project/client-cocos/src/modules/features/offer_system/graphics/OfferSystemGuiBase.js

Bước 6 — Mirror:
  rel         = features/offer/static/ui/node_base.json
  mirror_tscn = /project/client/assets/features/offer/static/ui/node_base.tscn

Bước 8a: kiểm tra /project/client/assets/features/offer/static/ui/node_base.tscn
  → không tồn tại → tiếp tục Step 04 (port-res) rồi Step 05 (convert)
```

---

## Exit condition

Step 03 kết thúc thành công khi:

- `{cocos_json}` đã được resolve (path tồn tại, không fabricated).
- `{cocos_src}` đã được ghi nhận.
- `{mirror_tscn}` đã được tính.
- Tracker (`wire-progress.yml`) đã cache `cocos_json` + `cocos_src`.
- Tình trạng mirror xác định rõ hướng tiếp theo:
  - `tscn: existing` hoặc `tscn: mismatched` → **Step 06 (steps/06-wire-rebind.md)**
  - `tscn: missing` → **Step 04 (steps/04-port-res.md)** → Step 05 → Step 06

→ Báo orchestrator: "Step 03 (detect-json) done cho `{scene_name}` — `cocos_json`: `{cocos_json}`, mirror: `{mirror_tscn}`, tscn: {existing|mismatched|missing} → tiếp tục Step {04|06}."
