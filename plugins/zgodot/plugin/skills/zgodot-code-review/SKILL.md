---
name: zgodot-code-review
description: Review GDScript code vừa implement theo conventions và checklist. Gen specs/{feature}/code/review.md. Thường được gọi bởi agent zgodot:code sau `zgodot-code-testcase`.
user-invocable: false
---

# zgodot-code-review

Mục tiêu: review toàn bộ code trong `client/modules/{feature}/` và `client/tests/{feature}/` theo conventions. Ghi issues theo severity.

## Bước 0 — Spawn subagent

Context của orchestrator sau impl + tdd đầy fix attempts, test failures, intermediate states → review trong context đó sẽ bị nhiễu.

**Spawn subagent với context sạch**, truyền vào đúng những gì cần:

```
Agent(
  prompt: "Review code phase cho feature {feature}.

  Đọc và review theo thứ tự:
  1. Glob docs/rubrics/code-*.md
  2. Glob docs/rubrics/review/code-*.md
  3. Glob docs/rules/code-*.md
  4. specs/{feature}/code/spec.md
  5. specs/{feature}/design/protocol.yaml
  6. specs/{feature}/design/scenarios.yaml
  7. specs/{feature}/code/testcases.md
  8. client/modules/{feature}/ (tất cả files)
  9. client/tests/{feature}/ (tất cả files)

  Review từng file theo checklist Correctness, Code quality, Test coverage, Performance.
  Ghi kết quả vào specs/{feature}/code/review.md theo template references/code/templates/review.md.
  Trả về: status PASS/NEEDS REVISION + danh sách Critical issues nếu có (file, line, lý do, hướng fix)."
)
```

Nhận kết quả từ subagent → orchestrator quyết định tiếp tục hay quay lại impl.

## Bước 1 — Đọc docs rules & rubrics (fallback nếu không có Agent tool)

> Fallback khi không có Agent tool. Đọc lại từ disk — không tin context conversation.

```
Glob docs/rubrics/code-*.md
Glob docs/rubrics/review/code-*.md
Glob docs/rules/code-*.md
```

## Bước 2 — Load context

```
client/modules/{feature}/            → code cần review
client/tests/{feature}/              → test code
specs/{feature}/code/spec.md         → so sánh impl với spec
specs/{feature}/design/protocol.yaml → verify handlers đủ
specs/{feature}/code/testcases.md    → verify coverage đủ
specs/{feature}/checklist.yml        → verify code.testcases: done
```

## Bước 3 — List tất cả files cần review

Trước khi review, liệt kê toàn bộ files từ `client/modules/{feature}/` và `client/tests/{feature}/`.
Ghi danh sách này vào `review.md` — mỗi file phải được tick ✓ sau khi review xong.

**Không được bỏ qua file nào.** Nếu file quá ngắn (< 20 lines) vẫn phải đọc và ghi `✓ trivial — no issues`.

## Bước 4 — Review từng file theo checklist

Áp dụng checklist này cho **từng file riêng biệt**, không review chung:

### Correctness (chặn pipeline nếu sai)
- [ ] Logic đúng với `flow.md` (state transitions đủ, đúng thứ tự)?
- [ ] Tất cả protocol events trong `protocol.yaml` có handler — không bỏ sót cmd nào?
- [ ] Mỗi error_code trong `protocol.yaml` được xử lý riêng (không gộp chung)?
- [ ] Signals emit đúng payload type theo spec?

### Code quality
- [ ] Type hints đầy đủ trên mọi var, param, return?
- [ ] Naming đúng convention (snake_case var/func, PascalCase class, SCREAMING const)?
- [ ] Không hardcode magic string/number — dùng const hoặc enum?
- [ ] `@onready` thay vì `get_node()` trong `_ready()`?
- [ ] Null check trước khi access node hoặc optional reference?
- [ ] Signals thay vì direct method calls giữa nodes?

### Test coverage
- [ ] Mỗi scenario trong `scenarios.yaml` có đúng 1 test function?
- [ ] Test cover happy path, edge cases, error cases — không bỏ nhóm nào?
- [ ] Feature có network: test gọi đúng handler entry point (`_on_*_recv(pkt)` / `_handle_*(buf)`)?
- [ ] Có test S-12 late response (packet đến sau khi panel đóng → state không đổi)?
- [ ] Có test S-13 duplicate response (cùng cmd 2 lần → không double-render)?
- [ ] Mỗi error_code có test riêng — không chỉ 1 generic error test?
- [ ] Có test unknown error_code → fallback không crash?
- [ ] Test assert behavior (state, signal, output) — không chỉ assert "không crash"?

### Performance
- [ ] Không có loop nặng trong `_process()`?
- [ ] Resource được load một lần, không load lại nhiều lần?
- [ ] `queue_free()` được gọi đúng chỗ?

## Pass condition

Review đạt **PASS** khi thỏa mãn **tất cả**:
- Không còn Critical issue nào trong bất kỳ file nào
- Tất cả items Correctness đều ✓
- Test coverage: mọi scenario trong `scenarios.yaml` có test, không có nhóm nào bị bỏ
- Tất cả files trong danh sách Bước 3 đã được tick ✓

Review là **NEEDS REVISION** nếu:
- Còn bất kỳ Critical issue nào (dù chỉ 1 file nhỏ)
- Có scenario trong `scenarios.yaml` chưa có test
- Có file trong danh sách chưa được review (chưa tick ✓)

**Warning và Suggestion không chặn PASS** — ghi lại để cải thiện sau.

## Bước 6 — Ghi review.md

Ghi vào `specs/{feature}/code/review.md` theo template:
[references/code/templates/review.md](../../references/code/templates/review.md)

Ví dụ đầy đủ: [references/examples/code-example.md](../../references/examples/code-example.md) — phần `specs/wallet/code/review.md`.

Nếu có **Critical** → **không tự sửa** → báo orchestrator kèm danh sách đầy đủ:
- File và line number của từng issue
- Lý do tại sao là Critical (không phải Warning)
- Hướng fix gợi ý (để impl agent làm nhanh hơn)

Orchestrator sẽ quyết định:
- Issue thuần logic (1 file, rõ ràng) → quay lại `zgodot-code-impl` fix → chạy lại `zgodot-code-tdd` → review lại
- Issue ảnh hưởng nhiều file hoặc cần redesign → báo user trước khi tiếp tục

**Lý do không tự sửa:** fix code mới phải có test verify — review skill không chạy được GUT test, bypass impl+tdd pipeline sẽ để lại fix không có coverage.

## Bước 7 — Update checklist

```yaml
code.review: done
```

Báo về orchestrator: "`zgodot-code-review` done, status: PASS/NEEDS REVISION → sẵn sàng chạy `zgodot-code-grader`"
