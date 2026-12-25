---
name: zgodot-code-plan
description: Tạo ordered task list cho code phase từ spec. Đọc specs/{feature}/code/spec.md → gen specs/{feature}/code/plan.md. Thường được gọi bởi agent zgodot:code sau `zgodot-code-spec`.
user-invocable: false
---

# zgodot-code-plan

Mục tiêu: phân tích spec, tạo task list có thứ tự rõ ràng, đánh dấu task có thể parallelize.

Tương tác với user **một lần duy nhất** ở cuối để xác nhận plan trước khi implement.

## Bước 1 — Load context

```
specs/{feature}/code/spec.md        → technical spec vừa gen
specs/{feature}/design/flow.md      → state machine để hiểu dependencies
specs/{feature}/design/protocol.yaml → protocol để biết cần implement gì
specs/{feature}/checklist.yml       → verify code.spec: done
```

Nếu `code.spec` chưa `done` → dừng, báo orchestrator chạy code-spec trước.

## Bước 2 — Đánh giá flat vs split

Đếm từ spec.md:
- Số tasks dự kiến
- Số files impl cần tạo/sửa
- Có wave/phase độc lập không?

Nếu bất kỳ điều kiện nào đúng → dùng split:
- Tasks > 10, hoặc files impl > 6, hoặc có ≥ 2 waves độc lập

Quy tắc chi tiết: [references/code/large-feature-split.md](../../references/code/large-feature-split.md)

## Bước 3 — Gen plan.md

**Flat** — ghi vào `specs/{feature}/code/plan.md` theo template:
[references/code/templates/plan.md](../../references/code/templates/plan.md)

**Split** — `plan.md` là summary, task list chi tiết nằm trong `plan/wave-{n}-{scope}.md`.
Format cụ thể: [references/code/large-feature-split.md](../../references/code/large-feature-split.md)

Ví dụ đầy đủ (feature wallet, flat): [references/examples/code-example.md](../../references/examples/code-example.md) — phần `specs/wallet/code/plan.md`.

## Bước 4 — Verify

- Tất cả files trong spec.md đều có trong plan?
- Dependencies logic (không có circular dep)?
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

Tiếp tục implement? (y / điều chỉnh)
```

**Dừng, chờ user trả lời.**

- User confirm (y, ok, tiếp tục...) → update checklist, báo orchestrator chạy `zgodot-code-impl`
- User muốn điều chỉnh → cập nhật plan.md theo yêu cầu, hiện lại tổng kết, chờ confirm lần nữa

## Bước 6 — Update checklist

```yaml
code.plan: done
```

Báo về orchestrator: "code-plan done, user đã approve → sẵn sàng chạy `zgodot-code-impl`"
