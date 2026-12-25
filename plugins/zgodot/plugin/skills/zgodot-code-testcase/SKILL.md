---
name: zgodot-code-testcase
description: Cập nhật mapping scenarios → test functions và coverage summary vào testcases.md. Chạy sau `zgodot-code-tdd` khi tests đã pass.
user-invocable: false
---

# zgodot-code-testcase

Mục tiêu: ghi lại traceability giữa `scenarios.yaml` và test functions thực tế. Đảm bảo không scenario nào bị miss.

## Bước 1 — Load context

```
specs/{feature}/design/scenarios.yaml              → danh sách scenario IDs
client/tests/{feature}/unit/test_{feature}.gd      → test functions thực tế
specs/{feature}/code/testcases.md                  → file sẽ update
specs/{feature}/checklist.yml                      → verify code.test: done
```

Nếu `code.test` chưa `done` → dừng, báo orchestrator chạy code-tdd trước.

## Bước 2 — Build mapping

Đọc từng scenario ID trong `scenarios.yaml`, tìm test function tương ứng trong test file.

Ghi vào `specs/{feature}/code/testcases.md` theo template:
[references/code/templates/testcases.md](../../references/code/templates/testcases.md)

Ví dụ đầy đủ: [references/examples/code-example.md](../../references/examples/code-example.md) — phần `specs/wallet/code/testcases.md`.

## Bước 3 — Verify coverage

Mỗi scenario trong `scenarios.yaml` phải có đúng 1 dòng trong bảng mapping.

Nếu có scenario chưa có test → **không được bỏ qua** → báo orchestrator, yêu cầu bổ sung vào `zgodot-code-tdd`.

## Bước 4 — Update checklist

```yaml
code.testcases: done
```

Báo về orchestrator: "`zgodot-code-testcase` done, coverage X/Y → sẵn sàng chạy `zgodot-code-review`"
