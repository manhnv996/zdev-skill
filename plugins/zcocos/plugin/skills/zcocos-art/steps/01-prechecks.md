# Step 01 — Prechecks

Mục tiêu: xác minh tất cả input tồn tại, resolve `cocos_root`, khởi tạo tracker. Chạy **1 lần** cho mỗi lần gọi art phase.

Không tương tác ngoài các trường hợp STOP liệt kê dưới — nếu pass hết → báo orchestrator tiếp tục sang Step 02.

---

## Bước 1 — Kiểm tra design artifact

Đọc `specs/{feature}/design/ui.yaml`.

- **Nếu file không tồn tại** → STOP:
  > "Thiếu `specs/{feature}/design/ui.yaml`. Chạy `/zcocos:design` (mode feature) trước, sau đó quay lại art phase."

---

## Bước 2 — Kiểm tra handoff artifact

Đọc `specs/{feature}/handoff/code-to-art.yml`.

- **Nếu file không tồn tại** → STOP:
  > "Thiếu `specs/{feature}/handoff/code-to-art.yml`. Chạy `/zcocos:code` trước (cần hoàn tất step wire-handoff), sau đó quay lại art phase."

---

## Bước 3 — Đọc `.zcocos.local.json`

Đọc `.zcocos.local.json` tại root project. Lấy `godot_path`.

- **Nếu file không tồn tại** hoặc `godot_path` rỗng/null → STOP:
  > "Thiếu `.zcocos.local.json` hoặc `godot_path` chưa được cấu hình. Chạy `/zcocos:start` để cấu hình project, sau đó thử lại."

Ghi nhận: `{godot_path}` = giá trị đọc được.

---

## Bước 4 — Verify mockup + controller cho từng surface

Parse `specs/{feature}/design/ui.yaml`. Thu thập tất cả entries trong `surfaces[]` mà **không** thuộc `dropped:` (top-level list).

Với mỗi surface non-dropped:

1. Kiểm tra `surface.scene_path` có tồn tại trong entry không. Nếu field vắng mặt → **STOP ngay**:
   > "Surface `{surface.id}` không có field `scene_path` trong `ui.yaml`. Design output chưa hoàn chỉnh — chạy lại `/zcocos:design` (mode feature) cho surface này trước."

2. Lấy `surface.scene_path` → kiểm tra file tồn tại tại `{godot_path}/{surface.scene_path}`.
   - Nếu thiếu → ghi nhận lỗi: `surface.id` thiếu mockup `.tscn`.

3. Tính đường dẫn controller: lấy stem của `scene_path`, thay extension `.tscn` → `.gd`, cùng thư mục.
   - Kiểm tra file `.gd` tồn tại.
   - Nếu thiếu → ghi nhận lỗi: `surface.id` thiếu controller `.gd`.

Sau khi kiểm tra tất cả surfaces:

- **Nếu có bất kỳ lỗi nào** → STOP, liệt kê toàn bộ:
  > "Các surface sau chưa có mockup/controller — `/zcocos:code` chưa hoàn tất:
  > - `{surface.id}`: thiếu `{path}`
  > …
  > Chạy `/zcocos:code` để gen mockup + controller trước khi art phase."

---

## Bước 5 — Resolve `{cocos_root}`

Default: `{cocos_root}` = `{godot_path}/client-cocos`.

Kiểm tra `{cocos_root}/res/` tồn tại:

- **Có** → `cocos_root` resolved, ghi nhận.
- **Không có** → ASK user:
  > "Không tìm thấy `{cocos_root}/res/`. Vui lòng cung cấp đường dẫn tuyệt đối đến Cocos project root (thư mục chứa `res/` và `src/`)."

  Nhận input từ user → ghi nhận `{cocos_root}` mới. Kiểm tra lại `{cocos_root}/res/`:
  - Vẫn không có → STOP: "Đường dẫn không hợp lệ. Kiểm tra lại Cocos project root."
  - Có → tiếp tục.

> **Lưu ý:** bước này **không** giả định sub-layout của `res/` (vd `res/ui/`, `res/scenes/`). Sub-layout sẽ được derive từ `surface.cite` tại Step 03 (detect-json).

---

## Bước 5b — Verify Pillow (cho sprite-sheet extraction)

Step 04 extract frame từ sprite-sheet atlas (`.plist` + `.png`) bằng Pillow. Kiểm tra:

```
py -3 -c "import PIL"
```

- **Exit 0** → OK, tiếp tục.
- **Non-zero (ModuleNotFoundError)** → cài trước khi tiếp:
  ```
  py -3 -m pip install Pillow
  ```
  Nếu cài thất bại → STOP, báo user: "Cần Pillow để extract sprite-sheet. Cài `py -3 -m pip install Pillow` rồi chạy lại."

> Scene không dùng sprite-sheet vẫn chạy được không cần Pillow, nhưng precheck 1 lần cho cả batch là an toàn nhất.

---

## Bước 6 — Init tracker

Đọc `specs/{feature}/art/wire-progress.yml`:

- **Nếu file đã tồn tại** → load, giữ nguyên entries đã có (re-run safety: step sau sẽ skip scenes đã `wire: done` + `showcase: done`).
- **Nếu chưa tồn tại** → tạo mới từ `plugins/zcocos/skills/zcocos-art/templates/wire-progress.template.yml`. Tạo thư mục `specs/{feature}/art/` nếu chưa có.

Ghi nhận: tracker ready.

---

## Bước 7 — Reconvert flag (mặc định OFF)

Mặc định art **KHÔNG** convert lại ported `.tscn` đã tồn tại (xem Step 05 — bảo vệ file có thể đã được user manual-edit hoặc đã wire dep).

- Nếu user truyền `reconvert: true` (toàn cục) hoặc liệt kê scene cụ thể cần convert lại → ghi `reconvert: true` vào entry scene tương ứng trong `wire-progress.yml`.
- Step 05 chỉ overwrite ported `.tscn` đang tồn tại khi entry scene có `reconvert: true`.
- Không truyền gì → bỏ qua (reconvert OFF cho mọi scene).

---

## Exit condition

Tất cả bước 1–6 pass (không có STOP nào bị trigger):

- `ui.yaml` và `code-to-art.yml` tồn tại.
- `godot_path` resolved.
- Mọi surface non-dropped có đủ mockup `.tscn` + controller `.gd`.
- `cocos_root` resolved (có `res/`).
- Pillow import được (cho sprite-sheet extraction).
- Tracker sẵn sàng.

→ Báo orchestrator: "Step 01 (prechecks) done — `cocos_root`: `{cocos_root}`, tracker ready → tiếp tục Step 02 (steps/02-scope.md)"
