# Step 05 — Convert JSON → ported `.tscn`

Mục tiêu: chuyển đổi Cocos UI `.json` đã detect (Step 03) thành file `.tscn` Godot 4 tại mirror path trong `client/assets/`, sử dụng converter script đã được clone vào skill. Chạy **per scene**, chỉ khi Step 03 xác định `tscn: missing`.

---

## Gating — Chỉ chạy khi `tscn: missing`

Đọc `specs/{feature}/art/wire-progress.yml`, entry cho scene hiện tại:

- `tscn: existing` → **SKIP** toàn bộ step này. Báo orchestrator → chuyển sang **Step 06 (wire-rebind)**.
- `tscn: mismatched` → **SKIP** toàn bộ step này. Báo orchestrator → chuyển sang **Step 06 (wire-rebind)**.
- `tscn: missing` → tiếp tục.

---

## Input từ tracker (đã ghi bởi Step 03 + Step 04)

```
cocos_json:   <abs path đến Cocos .json>
tscn_path:    <abs path mirror .tscn — chưa tồn tại>
tscn:         missing
ported_res:   <đã ghi bởi Step 04>
```

Biến môi trường sẵn có (từ Step 01):

```
{cocos_root}          # abs path đến Cocos project root
{godot_path}          # abs path đến Godot project root
{feature}             # tên feature
{cocos_json_abs}      # = cocos_json từ tracker (abs path)
{ported_tscn_abs}     # = tscn_path từ tracker (abs mirror path)
{skill_root}          # abs path đến thư mục skill zcocos-art
```

---

## Bước 1 — Kiểm tra an toàn (không overwrite)

**Trước khi convert**, kiểm tra `{ported_tscn_abs}` tồn tại trên disk:

- **Tồn tại** → STOP:
  > "File `{ported_tscn_abs}` đã tồn tại nhưng tracker ghi `tscn: missing` — trạng thái không nhất quán. Kiểm tra lại tracker, hoặc set `reconvert: true` cho scene (quyết định từ Step 01) nếu muốn convert lại. Không overwrite tự động."

  Re-convert chỉ được phép khi entry scene trong tracker có `reconvert: true` (set ở Step 01 — Bước 7). Nếu có → tiếp tục (overwrite được phép).

- **Không tồn tại** → tiếp tục bình thường.

---

## Bước 2 — Chạy converter script

```
py -3 <skill-root>/scripts/cocos_ui_to_tscn.py {cocos_json_abs} \
  --output {ported_tscn_abs} --godot-root {godot_path}/client
```

- **`{cocos_json_abs}`** — path tuyệt đối đến Cocos `.json` nguồn.
- **`--output {ported_tscn_abs}`** — path tuyệt đối đến file `.tscn` cần tạo (mirror path từ tracker).
- **`--godot-root {godot_path}/client`** — bắt buộc (xem giải thích bên dưới).

### Tại sao `--godot-root` là bắt buộc — đây là footgun số 1

Converter dùng `PathMapper` để kiểm tra texture có tồn tại trên disk trước khi emit `ext_resource`. Nếu **không truyền `--godot-root`**, `PathMapper` fallback về path tương đối từ vị trí script (trong plugin cache) — không liên quan gì đến dự án thực. Hậu quả:

- **Mọi texture check đều trả về `False`** (file không tìm thấy ở sai root).
- Converter **silently bỏ qua** toàn bộ texture/font — không emit bất kỳ `ext_resource` nào.
- File `.tscn` được tạo ra trông hợp lệ về mặt cú pháp nhưng **không có texture nào được reference** — dù Step 04 đã port đầy đủ resource vào `client/assets/`.
- Lỗi này không xuất hiện trong stderr, không có exit code khác 0 → **khó phát hiện**.

Luôn truyền `--godot-root {godot_path}/client` — đây là `client/` root của Godot project (thư mục chứa `assets/`, `modules/`, v.v.).

### Sprite-sheet sub-image → frame PNG đã extract

Sprite dùng frame trong atlas (`FileData` có key `Plist`) được converter trỏ tới PNG mà Step 04 đã extract tại `res://assets/{plist_dir}/{plist_stem}/{frame}.png` (mapping chung `cocos_plist_atlas.extracted_assets_relpath` — cùng logic với Step 04). Vì existence check chạy với `--godot-root`, **Step 04 phải chạy trước Step 05** để frame PNG tồn tại trên disk; nếu không, converter sẽ silently skip texture (giống footgun trên).

---

## Bước 3 — Kiểm tra kết quả

Sau khi script chạy:

### 3a — Exit code

- **Exit code 0** → tiếp tục.
- **Exit code non-zero** → STOP:
  > "cocos_ui_to_tscn.py thất bại cho `{scene_name}` (exit code: {code}). Stderr: {stderr}. Kiểm tra lại JSON source và --godot-root."

### 3b — Xác nhận file tồn tại

Kiểm tra `{ported_tscn_abs}` tồn tại trên disk sau khi script chạy:

- **Có** → thành công.
- **Không có** (script exit 0 nhưng không tạo file) → STOP:
  > "cocos_ui_to_tscn.py exit 0 nhưng file `{ported_tscn_abs}` không được tạo. Có thể `--output` path không hợp lệ. Kiểm tra lại."

### 3c — Kiểm tra sơ bộ nội dung

Đọc nhanh vài dòng đầu của file `.tscn` vừa tạo:

- Phải bắt đầu bằng `[gd_scene load_steps=...` → hợp lệ.
- Nếu không có dòng `[ext_resource` nào dù `ported_res.count > 0` → cảnh báo (không fatal):
  > "Cảnh báo: `.tscn` được tạo nhưng không có ext_resource — texture có thể bị skip. Kiểm tra lại --godot-root và đường dẫn asset."
  Ghi cảnh báo này vào gap report.

---

## Bước 4 — Ghi stderr warnings vào gap report

Converter in warnings ra stderr (ví dụ: skew approximation, missing texture tại convert time). **Đây không phải lỗi fatal** — chỉ ghi nhận vào gap report.

Ghi vào `specs/{feature}/art/wire-gap-report.md`, section **Ported resources**:

```markdown
### Convert warnings — {scene_name}

| Warning | Ghi chú |
|---|---|
| {warning_text} | Skew approximation / missing texture / ... |
```

Phân loại: **visual-polish** (không wire-blocking) trừ khi warning liên quan đến node được `elements[]` reference (khi đó escalate lên wire-blocking và đánh dấu trong gap report).

---

## Bước 5 — Cập nhật tracker

Ghi vào `specs/{feature}/art/wire-progress.yml`, entry cho scene này:

```yaml
{scene_name}:
  cocos_json:   "..."     # giữ nguyên
  cocos_src:    "..."     # giữ nguyên
  tscn_path:    "{ported_tscn_abs}"   # giữ nguyên
  tscn:         converted             # cập nhật từ missing → converted
  ported_res:   ...       # giữ nguyên từ Step 04
```

Chỉ thay đổi field `tscn: converted`. Không chạm vào `wire`, `showcase`, `verify` (chưa set ở bước này).

---

## Exit condition

Step 05 kết thúc thành công khi:

- `cocos_ui_to_tscn.py` đã chạy thành công (exit 0).
- File `.tscn` tồn tại tại `{ported_tscn_abs}`.
- Tracker đã ghi `tscn: converted`.
- Stderr warnings (nếu có) đã được fold vào gap report.

→ Báo orchestrator: "Step 05 (convert) done cho `{scene_name}` — ported `.tscn` tại `{ported_tscn_abs}`, tscn: converted → tiếp tục Step 06 (steps/06-wire-rebind.md)."
