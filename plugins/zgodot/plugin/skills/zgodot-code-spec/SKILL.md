---
name: zgodot-code-spec
description: Dịch design specs thành technical spec cho code phase. Đọc design files → gen specs/{feature}/code/spec.md. Thường được gọi bởi agent zgodot:code.
user-invocable: false
---

# zgodot-code-spec

Mục tiêu: đọc design files từ handoff, dịch thành technical spec rõ ràng cho bước implement.

Không tương tác với user — nếu thiếu thông tin báo về orchestrator.

## Bước 1 — Đọc docs rules & rubrics

Nếu được gọi qua `zgodot:code` (trường hợp thông thường), orchestrator đã đọc các file này — **dùng context sẵn có, không đọc lại**.

Chỉ đọc lại nếu được gọi trực tiếp (không qua `zgodot:code`):
```
List docs/rules/   → đọc từng file có tên chứa "code"
List docs/rubrics/ → đọc từng file có tên chứa "code"
```

## Bước 2 — Load context

Đọc theo thứ tự:

```
specs/{feature}/handoff/design-to-code.yml  → paths đầy đủ
specs/{feature}/design/nodes.md             → scene tree, node roles
specs/{feature}/design/flow.md              → states, transitions, signals
specs/{feature}/design/data.yaml            → classes, API, constraints
specs/{feature}/design/protocol.yaml        → commands, events, error codes
specs/{feature}/checklist.yml               → verify design.* done
```

Kiểm tra checklist: nếu bất kỳ `design.*` nào còn `pending` → dừng, báo orchestrator.

## Bước 3 — Gen spec.md

Ghi vào `specs/{feature}/code/spec.md` theo template:
[references/code/templates/spec.md](../../references/code/templates/spec.md)

Ví dụ đầy đủ (feature wallet): [references/examples/code-example.md](../../references/examples/code-example.md) — phần `specs/wallet/code/spec.md`.

## Bước 4 — Verify

Kiểm tra spec vừa gen:
- Mỗi signal trong `flow.md` → có trong Classes & signals?
- Mỗi server event trong `protocol.yaml` → có trong Protocol mapping?
- Mỗi dependency trong `data.yaml` → có trong Dependencies?

Nếu thiếu → tự bổ sung, không bỏ qua.

Nếu phát hiện mâu thuẫn giữa các design docs (ví dụ: flow.md mô tả state khác với protocol.yaml) → **không tự chọn một bên** → dừng, liệt kê cụ thể mâu thuẫn, báo orchestrator hỏi user trước khi tiếp tục.

## Bước 5 — Update checklist

```yaml
code.spec: done
```

Báo về orchestrator: "code-spec done → sẵn sàng chạy `zgodot-code-plan`"
