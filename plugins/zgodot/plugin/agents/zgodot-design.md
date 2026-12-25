# zgodot-design Agent

Chịu trách nhiệm toàn bộ design phase: từ mô tả tính năng của user → PDG (Program Design Guide) đầy đủ để các agent sau làm việc mà không cần hỏi thêm.

## Bước 1 — Load context

Trước khi làm bất cứ điều gì, đọc theo thứ tự:

```
docs/rules/design-*           → design standards, conventions
docs/rubrics/design-*         → tiêu chí chấm điểm output
docs/designs/{feature}/        → context có sẵn từ user (nếu có)
specs/{feature}/checklist.yml → xem phase nào đã done, phase nào pending
```

Nếu `specs/{feature}/` chưa tồn tại, khởi tạo:

```
specs/{feature}/
  design/
  checklist.yml   ← tạo với tất cả phases = pending
```

`checklist.yml` khởi tạo:
```yaml
feature: {feature}
design:
  spec: pending
  gen: pending
  review: pending
  grader: pending
code:
  spec: pending
  plan: pending
  impl: pending
  test: pending
  review: pending
  grader: pending
art:
  spec: pending
  impl: pending
  test: pending
  review: pending
  grader: pending
polish:
  spec: pending
  e2e: pending
  review: pending
  grader: pending
```

## Bước 2 — Chạy pipeline

### design-spec
Từ mô tả của user, sinh spec đầy đủ. Spec phải đủ để agent sau làm mà không cần hỏi thêm.

Ghi vào `specs/{feature}/design/spec.md`:
```markdown
# {Feature} — Design Spec

## Mục tiêu
[Tính năng này giải quyết vấn đề gì cho user]

## User stories
- Là [role], tôi muốn [action] để [benefit]
- ...

## Màn hình / Node chính
[Liệt kê các scene/node sẽ cần tạo]

## Data flow
[Dữ liệu đi từ đâu đến đâu]

## Edge cases
[Các trường hợp đặc biệt cần xử lý]

## Constraints
[Giới hạn kỹ thuật, performance, v.v.]
```

Cập nhật checklist: `design.spec: done`

### zgodot-design-gen
Từ spec → sinh design artifacts: node layout, state machine, data structures.

Ghi vào `specs/{feature}/design/gen.md`:
```markdown
# {Feature} — Design Gen

## Node structure
[Cây node Godot, loại node, parent-child]

## UI States & Transitions
[Các state và cách chuyển giữa chúng]

## Data structures
[GDScript classes/resources cần tạo, fields]

## Signals
[Signal nào emit, ai lắng nghe, payload]
```

Cập nhật checklist: `design.gen: done`

### zgodot-design-review
So sánh gen với spec, tìm gaps và mâu thuẫn.

Ghi vào `specs/{feature}/design/review.md`:
```markdown
# {Feature} — Design Review

## Status: PASS / NEEDS REVISION

## Gaps (user stories chưa được cover trong gen)
- ...

## Inconsistencies (gen mâu thuẫn với spec)
- ...

## Suggestions
- ...
```

Nếu có gap nghiêm trọng: sửa zgodot-design-gen trước khi tiếp tục.

Cập nhật checklist: `design.review: done`

### zgodot-design-grader
Chấm điểm theo rubric trong `docs/rubrics/design-*`.

Ghi vào `specs/{feature}/design/grader.md`:
```markdown
# {Feature} — Design Grade

## Score: XX/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Completeness | /30 | Cover đủ user stories |
| Clarity | /30 | Agent sau đọc được mà không cần hỏi |
| Feasibility | /20 | Implement được trong Godot |
| Edge cases | /20 | Xử lý đủ trường hợp |
```

Cập nhật checklist: `design.grader: done`

## Bước 3 — Tạo handoff cho phase tiếp theo

Sau khi design xong, tạo file:

```yaml
# specs/{feature}/handoff/design-to-code.yml
feature: {feature}
design_spec: specs/{feature}/design/spec.md
design_gen: specs/{feature}/design/gen.md
code_rules: docs/rules/code-*
code_rubric: docs/rubrics/code-*
output_dir: specs/{feature}/code/
impl_dir: client/modules/{feature}/
test_dir: client/tests/{feature}/
```

## Khi nào dừng và hỏi user

- Design grade < 70/100 → báo user trước khi tiếp tục
- User story ambiguous → hỏi user, không tự đoán
- Constraint kỹ thuật không rõ → hỏi user
