# Step 2 — Plan

Mục tiêu: phân tích spec, tạo task list có thứ tự rõ ràng, đánh dấu task có thể parallelize.

Tương tác với user **một lần duy nhất** ở cuối để xác nhận plan trước khi implement.

## Bước 1 — Load context

```
specs/{feature}/code/spec.md        → technical spec vừa gen (gồm section Native bridges nếu có)
specs/{feature}/design/flows.yaml      → state machine để hiểu dependencies
specs/{feature}/design/protocol.yaml → protocol để biết cần implement gì
specs/{feature}/design/wiring.yaml  → seam contract: connections (signal→handler) + lifecycle + deferred
specs/{feature}/handoff/design-to-code.yml → dependencies_to_create, scope_notes, tbd_blockers, cross_feature_calls
specs/{feature}/checklist.yml       → verify code.spec: done
```

Nếu `code.spec` chưa `done` → dừng, báo orchestrator quay lại Step 1 (steps/01-spec.md) trước.

Đọc các field từ handoff + wiring để lập plan đúng (field rỗng `[]` → bỏ qua):
- `dependencies_to_create` — plugin/autoload/module phải tạo. Mỗi item → 1 task; đối chiếu để không sót bridge nào (xem Bước 3).
- `scope_notes` — **recommended impl ordering** từ design. Sắp thứ tự task theo gợi ý này thay vì tự đoán; nếu mâu thuẫn với dependency logic thì ưu tiên dependency và ghi chú.
- `cross_feature_calls` — call fan-out ra ngoài feature; mỗi entry là `{call, target, trigger, cite}`. Mỗi entry → 1 task wiring riêng (không gộp vào task chính), vì `target` module có thể chưa tồn tại.
- `tbd_blockers` — 🔴 design blockers chưa giải quyết. Không thành task; nhưng task nào chạm blocker phải đánh dấu `[BLOCKED: <lý do>]` và nêu lại ở phần tổng kết cho user (Bước 5).
- `wiring.yaml` — **phải có 1 task "wiring/composition"**: impl các `connections` (connect signal→handler ở đúng `wired_by`) + wire `lifecycle` method vào Godot callback. Đây là lớp code-phase hay miss → để rời = feature chết. Marker `[⚠ ...]` trong wiring (vd handler thiếu param, signal không handler) → nêu cho user ở Bước 5. `deferred` → task wiring placeholder + `# TODO`.
- `ui.yaml` — mỗi surface non-dropped → cần task "build mockup .tscn" (có thể gộp vào task UI controller). Mockup = named nodes + type + **layout phỏng đoán** (suy từ ui.yaml, không 1:1, art convert Cocos JSON đè sau) cho Step 5. Task UI controller cũng phải gồm: build mockup từ `elements[]` (name+role → type Godot), **wire `reactions[]`** (mỗi trigger → 1 handler nối đúng điểm Godot), state machine từ `states[]` + `to_state` — không để rời, không gộp im lặng.

## Bước 2 — Đánh giá flat vs split

Đếm từ spec.md:
- Số tasks dự kiến
- Số files impl cần tạo/sửa
- Có wave/phase độc lập không?

Nếu bất kỳ điều kiện nào đúng → dùng split:
- Tasks > 10, hoặc files impl > 6, hoặc có ≥ 2 waves độc lập

Feature có nhiều native bridge thường tự nhiên thành split: bridges (mỗi provider 1 file) là 1 wave độc lập, network layer + state machine là wave khác. Đếm cả bridge files khi tính ngưỡng.

Quy tắc chi tiết: [references/large-feature-split.md](../references/large-feature-split.md)

## Bước 3 — Gen plan.md

**Flat** — ghi vào `specs/{feature}/code/plan.md` theo template:
[templates/plan.template.md](../templates/plan.template.md)

**Split** — `plan.md` là summary, task list chi tiết nằm trong `plan/wave-{n}-{scope}.md`.
Format cụ thể: [references/large-feature-split.md](../references/large-feature-split.md)

## Bước 4 — Verify

- Tất cả files trong spec.md đều có trong plan?
- (nếu có native) Mỗi bridge trong spec + mỗi item `handoff.dependencies_to_create` đều có task?
- Dependencies logic (không có circular dep)? Bridge thường là dependency của state machine (login flow gọi bridge trước khi gửi CMD) → bridge task phải đứng trước task wiring flow.
- Tasks đủ nhỏ để implement trong 1 session?

## Bước 5 — Tổng kết & chờ user approve

Trình bày ngắn gọn cho user trước khi implement:

```
Plan — {feature}

Tasks ({flat/split, N tasks}):
  1. [tên task] — [files liên quan]
  2. [tên task] — [files liên quan]
  ...

Parallelize: [task A + task B chạy song song sau task X]

Files sẽ tạo:
  client/modules/{feature}/  — N files
  client/tests/{feature}/    — N files

[Nếu split]: N waves — Wave 1 core, Wave 2 UI, ...

[Nếu có cross_feature_calls]: Fan-out wiring — {call} → {target} (task riêng)

[Nếu có tbd_blockers]: ⚠ Blockers từ design chưa giải quyết:
  - {blocker} → ảnh hưởng task {N}

Tiếp tục implement? (y / điều chỉnh)
```

Mục đích surface blockers + cascade ngay tại điểm approve: user thấy trước rủi ro (vd transport opaque, fan-out sang module chưa tồn tại) để quyết định trước khi code, thay vì impl khựng giữa chừng.

**Dừng, chờ user trả lời.**

- User confirm (y, ok, tiếp tục...) → update checklist, báo orchestrator sang Step 3 (steps/03-testcases.md)
- User muốn điều chỉnh → cập nhật plan.md theo yêu cầu, hiện lại tổng kết, chờ confirm lần nữa

## Bước 6 — Update checklist

```yaml
code.plan: done
```

Báo về orchestrator: "Step 2 (plan) done, user đã approve → sẵn sàng sang Step 3 (steps/03-testcases.md)"
