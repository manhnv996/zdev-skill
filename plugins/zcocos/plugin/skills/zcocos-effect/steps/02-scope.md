# Step 02 — Scope

Mục tiêu: từ `ui.yaml surfaces[]` → danh sách scene cần xử lý, theo dep-order (leaf trước composite). Chạy **1 lần**.

---

## Bước 1 — Thu thập scenes

Parse `specs/{feature}/design/ui.yaml`. Lấy mọi entry trong `surfaces[]` KHÔNG thuộc `dropped:`.

Mỗi surface → 1 scene entry với:
- `surface_id` = `surface.id`
- `cocos_src` = dirname của `surface.cite` (vd `surface.cite: "src/modules/login/graphics/SceneLogin.js:5"` → `src/modules/login/graphics/`)
- `gd_path` = controller path (stem của `scene_path`, `.tscn`→`.gd`)

---

## Bước 2 — Dep-order

Effect edit độc lập per controller — KHÔNG có dep cứng giữa scenes như art (art convert composite cần leaf trước). Nhưng để nhất quán + ổn định re-run:

- Sắp theo thứ tự xuất hiện trong `ui.yaml surfaces[]`.
- Nếu surface có `kind: composite` và reference cell/leaf surface khác → xử lý leaf trước (giữ song song với art topo).

Ghi ordered list vào ghi chú tracker (không bắt buộc field riêng).

---

## Exit condition

- Ordered scene list sẵn sàng.
- Mỗi scene có `surface_id`, `cocos_src`, `gd_path`.

→ Báo orchestrator: "Step 02 done — N scenes: [list] → per-scene loop Step 03."
