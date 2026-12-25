# Step 1 — Spec

Mục tiêu: đọc design files từ handoff, dịch thành technical spec rõ ràng cho bước implement.

Không tương tác với user — nếu thiếu thông tin báo về orchestrator.

## Bước 1 — Load context

Đọc theo thứ tự:

```
specs/{feature}/handoff/design-to-code.yml  → paths đầy đủ
specs/{feature}/design/ui.yaml              → UI surfaces, node roles, scene_path
specs/{feature}/design/flows.yaml           → states, state changes, signals
specs/{feature}/design/entities.yaml        → classes, API, constraints
specs/{feature}/design/protocol.yaml        → commands, events, error codes
specs/{feature}/design/bridges.yaml         → native bridges (luôn tồn tại; xử lý khi bridges: non-empty)
specs/{feature}/checklist.yml               → verify design.* done
```

Kiểm tra checklist: nếu bất kỳ `design.*` nào còn `pending` → dừng, báo orchestrator.

**Note framing (QUAN TRỌNG)**: trường `note` trên entity/surface/procedure/bridge mô tả **cocos source** (GDD reverse-engineer cocos → design passthrough verbatim). Dùng làm **intent reference** (cocos làm gì + để làm gì) — KHÔNG copy API/class name/method cocos vào Godot spec. Tên class/method/API Godot tra `ARCHITECTURE.md` + `ENGINE.md`. Khi condense vào `spec.md`, viết lại note theo intent thuần (vd note "BaseModule.extend với setListenerValue(0,998)" → spec ghi "module quản lý CMD 0-998, register listener khi boot").

**Native bridges** — `bridges.yaml` LUÔN tồn tại (design gen kể cả khi rỗng). Feature có tương tác native (social SDK, IAP, push, OAuth, HTTP auth gateway, device-info SDK...) khi `bridges:` list non-empty → đọc + capture. Nếu `bridges: []` → feature thuần GDScript/network, bỏ qua toàn bộ phần native bên dưới. (`handoff.design.bridges` trỏ tới file.)

## Bước 2 — Gen spec.md

Ghi vào `specs/{feature}/code/spec.md` theo template:
[templates/spec.template.md](../templates/spec.template.md)

**Nếu `bridges:` non-empty** — section "Native bridges" trong spec.md phải capture từng entry trong `bridges:`:
- Tên bridge + autoload/file path (`plugin_path`).
- Phân loại: **native-plugin** (có `plugin_path`, là plugin/autoload, giao tiếp qua signal) vs **HTTP flow** (`plugin_path: null`, implement bằng HTTPRequest, không phải plugin). Hai loại này impl khác nhau hoàn toàn — ghi rõ.
- Invoke API: method app gọi vào bridge (từ `invoke_api`), kèm params + `returns_via` (signal/callback/sync).
- Contract trả về: signals/callback fields app phải xử lý (từ `callback_shape` + locked signal contract nêu trong `notes`).
- TBD/divergence từ `notes` + `porter_action` (vd provider không có cancel code, field thừa không có slot trong contract).

Không suy diễn signal/method ngoài những gì `bridges.yaml` khai báo. Nếu `bridges.yaml` để `plugin_path: null` và đánh dấu TBD → ghi vào spec là "cần author/chờ design", không tự bịa contract.

**UI surfaces (mockup scenes)** — đọc `ui.yaml`. Mỗi surface non-dropped → 1 dòng trong section "UI surfaces" của spec.md: `id`, `scene_path`, `controller`, danh sách node từ `elements[]` (name + role, đánh dấu node tương tác: role button/input/toggle/list), và danh sách reactions (mỗi reaction: trigger → effect + cite). Đây là scope để Step 5 build mockup `.tscn` + wire handlers. Spec chỉ liệt kê (name+role) + reactions — layout phỏng đoán do Step 5 tự suy, KHÔNG mô tả 1:1 ở đây (layout 1:1 là việc art-phase).

## Bước 3 — Verify

Kiểm tra spec vừa gen:
- Mỗi signal trong `flows.yaml` → có trong Classes & signals?
- Mỗi server event trong `protocol.yaml` → có trong Protocol mapping?
- Mỗi dependency trong `entities.yaml` → có trong Dependencies?
- (nếu `bridges:` non-empty) Mỗi entry trong `bridges:` → có trong section Native bridges, đúng phân loại plugin vs HTTP flow?

Nếu thiếu → tự bổ sung, không bỏ qua.

Nếu phát hiện mâu thuẫn giữa các design docs (ví dụ: flows.yaml mô tả state khác với protocol.yaml) → **không tự chọn một bên** → dừng, liệt kê cụ thể mâu thuẫn, báo orchestrator hỏi user trước khi tiếp tục.

## Bước 4 — Update checklist

```yaml
code.spec: done
```

Báo về orchestrator: "Step 1 (spec) done → sẵn sàng sang Step 2 (steps/02-plan.md)"
