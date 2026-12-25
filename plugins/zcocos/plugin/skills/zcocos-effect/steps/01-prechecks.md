# Step 01 — Prechecks

Mục tiêu: xác minh art phase đã xong, resolve `cocos_root`, init tracker. Chạy **1 lần** mỗi lần gọi effect phase.

Không tương tác ngoài các trường hợp STOP. Pass hết → báo orchestrator sang Step 02.

---

## Bước 1 — Kiểm tra design artifact

Đọc `specs/{feature}/design/ui.yaml`.

- **Không tồn tại** → STOP:
  > "Thiếu `specs/{feature}/design/ui.yaml`. Chạy `/zcocos:design` (mode feature) trước."

---

## Bước 2 — Kiểm tra art đã xong

Đọc `specs/{feature}/art/wire-progress.yml`.

- **Không tồn tại** → STOP:
  > "Thiếu `specs/{feature}/art/wire-progress.yml`. Chạy `/zcocos:art {feature}` trước — effect phase chạy sau art."

- Với mỗi scene trong `scenes:` mà surface tương ứng KHÔNG dropped: kiểm tra `wire: done` VÀ `showcase: done`.
  - Nếu có scene chưa done → STOP, liệt kê:
    > "Các scene sau chưa hoàn tất art (`wire`/`showcase` != done): … Chạy lại `/zcocos:art {feature}` trước khi effect."

---

## Bước 3 — Đọc `.zcocos.local.json`

Đọc `.zcocos.local.json` tại root. Lấy `client_path` (Godot project root) + `godot_path`.

- **Không tồn tại** hoặc `client_path` rỗng → STOP:
  > "Thiếu `.zcocos.local.json` hoặc `client_path`. Chạy `/zcocos:start`."

---

## Bước 4 — Verify controller `.gd` cho từng surface

Parse `ui.yaml` surfaces non-dropped. Với mỗi surface:

1. Tính controller path: stem của `scene_path`, đổi `.tscn`→`.gd`, cùng thư mục module.
2. Kiểm tra file `.gd` tồn tại trong `{client_path}/`.
   - Thiếu → ghi lỗi: `surface.id` thiếu controller `.gd`.

Có lỗi → STOP, liệt kê:
> "Các surface sau chưa có controller `.gd` (`/zcocos:code` + `/zcocos:art` chưa xong): … "

---

## Bước 5 — Resolve `{cocos_root}`

Default `{cocos_root}` = `{client_path}/client-cocos`. Kiểm tra `{cocos_root}/src/` tồn tại.

- **Có** → resolved.
- **Không** → ASK user đường dẫn Cocos root (chứa `src/` và `res/`). Re-check; vẫn sai → STOP.

> Sub-layout của `src/` derive từ `surface.cite` (dirname) ở Step 03 — KHÔNG giả định.

---

## Bước 6 — Init tracker

Đọc `specs/{feature}/effect/effect-progress.yml`:
- **Đã tồn tại** → load, giữ entries (re-run: step sau skip scene `apply: done` + `showcase: done`).
- **Chưa** → tạo từ `plugins/zcocos/skills/zcocos-effect/templates/effect-progress.template.yml`. Tạo `specs/{feature}/effect/` nếu chưa có.

---

## Bước 6b — Spine runtime check (informational, không block)

Đọc `specs/ARCHITECTURE.md` § Spine animation pattern bullet "Runtime addon" — bullet document addon path + availability guard idiom cho project này. Verify addon files tồn tại trên disk (`.gdextension` + binary cho platform hiện tại). § Spine animation pattern absent (project chưa dùng spine, hoặc design overview chưa chạy) → skip check này.

- **Có** → spine sẽ convert + wire ở step 04/05.
- **Thiếu / binary rỗng** → ghi nhận `spine_runtime: missing`. Spine asset vẫn convert được nhưng wiring sẽ defer (báo user cài addon theo path documented trong § Spine animation pattern rồi chạy lại nếu muốn wire spine).

> Không block phase: thiếu runtime vẫn chạy được effect cho tween/swap/spawn; chỉ spine wiring defer.

---

## Exit condition

Tất cả bước 1–6 pass:
- `ui.yaml` tồn tại; art `wire+showcase` done cho mọi scene.
- `client_path` resolved; mọi surface có controller `.gd`.
- `cocos_root` resolved (có `src/`).
- Tracker ready.
- `spine_runtime` present/missing đã ghi nhận (Bước 6b).

→ Báo orchestrator: "Step 01 done — cocos_root: `{cocos_root}`, tracker ready → Step 02."
