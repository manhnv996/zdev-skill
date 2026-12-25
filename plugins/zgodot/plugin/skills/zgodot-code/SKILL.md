---
name: zgodot-code
description: Orchestrate toàn bộ code phase cho một tính năng Godot. Trigger khi user nói "code tính năng X", "implement X", "phase code cho X", "chạy zgodot:code X", "bắt đầu implement X". Gọi 7 sub-skills theo thứ tự, verify checklist sau mỗi bước, dừng nếu có vấn đề. Dùng sau khi design phase đã hoàn thành.
user-invocable: false
---

# zgodot:code

Entry point cho code phase. Điều phối 7 sub-skills theo pipeline cố định:

```
zgodot-code-spec → zgodot-code-plan → zgodot-code-impl
    → zgodot-code-tdd → zgodot-code-testcase
    → zgodot-code-review → zgodot-code-grader
```

## Bước 0 — Xác định feature

Lấy `{feature}` từ yêu cầu user.

Tạo folder nếu chưa có:
```bash
mkdir -p specs/{feature}/code specs/{feature}/handoff
```

## Bước 1 — Đọc docs rules & rubrics

Đọc một lần tại đây — các sub-skills sau sẽ dùng context này, không đọc lại:
```
List docs/rules/   → đọc từng file có tên chứa "code"
List docs/rubrics/ → đọc từng file có tên chứa "code"
```

## Bước 2 — Load context & kiểm tra design phase

Đọc theo thứ tự:

```
specs/{feature}/handoff/design-to-code.yml  → paths đầy đủ
specs/{feature}/checklist.yml               → trạng thái hiện tại
```

**Kiểm tra design phase**: nếu bất kỳ key nào trong `design.*` còn `pending` → **dừng ngay**, báo user:

> "Design phase chưa hoàn thành. Vui lòng chạy `zgodot:design` trước."

Không tiếp tục khi design chưa done.

## Bước 3 — Chạy pipeline theo thứ tự

Sau **mỗi** sub-skill: đọc lại `checklist.yml`, xác nhận step đó đã `done` rồi mới chạy step tiếp theo.

### 3.1 — zgodot-code-spec

Gọi skill `zgodot-code-spec` với context `{feature}`.

Verify: `code.spec: done` → tiếp tục.

### 3.2 — zgodot-code-plan

Gọi skill `zgodot-code-plan` với context `{feature}`.

Skill này sẽ **dừng và hỏi user approve** plan trước khi báo done — đây là điểm dừng duy nhất giữa pipeline để user có thể can thiệp trước khi code được viết.

Verify: `code.plan: done` (sau khi user approve) → tiếp tục.

### 3.3 — zgodot-code-impl

**Spawn subagent** để tránh context impl làm nhiễu orchestrator. Subagent tự đọc tất cả files cần thiết — orchestrator không cần truyền thêm gì ngoài 2 biến bên dưới.

Prompt cho subagent — điền `{feature}` và `{project_root}` trước khi spawn:

```
Bạn là impl agent cho feature "{feature}".

Chạy skill `zgodot-code-impl` theo đúng SKILL.md của nó (đọc tại
{project_root}/plugins/zgodot/skills/zgodot-code-impl/SKILL.md).

Files cần đọc (theo thứ tự, tự đọc không cần hỏi):
  {project_root}/docs/rules/        → file nào chứa "code"
  {project_root}/docs/rubrics/      → file nào chứa "code"
  {project_root}/specs/{feature}/code/plan.md
  {project_root}/specs/{feature}/code/spec.md
  {project_root}/specs/{feature}/design/flow.md
  {project_root}/specs/{feature}/design/data.yaml
  {project_root}/specs/{feature}/design/protocol.yaml
  {project_root}/specs/{feature}/checklist.yml

Implement toàn bộ tasks trong plan.md. Validate từng file sau khi viết.
Nếu gặp dependency ngoài spec → dừng ngay, ghi vào BLOCKER bên dưới.

Kết quả trả về đúng format sau, không thêm gì khác:
STATUS: done | blocked
FILES: <các file đã tạo/sửa, cách nhau dấu phẩy>
BLOCKER: <mô tả ngắn nếu blocked, hoặc none>
```

Orchestrator đọc 3 dòng kết quả:
- `STATUS: done` → verify `code.impl: done` trong checklist → tiếp tục
- `STATUS: blocked` → đọc `BLOCKER`, hỏi user ngay, không tiếp tục pipeline

Verify: `code.impl: done` → tiếp tục.

### 3.4 — zgodot-code-tdd

Gọi skill `zgodot-code-tdd` với context `{feature}`.

Nếu test fail sau 3 vòng fix → **dừng, báo user** kèm error cụ thể.

Verify: `code.test: done` → tiếp tục.

### 3.5 — zgodot-code-testcase

Gọi skill `zgodot-code-testcase` với context `{feature}`.

Verify: `code.testcases: done` → tiếp tục.

### 3.6 — zgodot-code-review

Gọi skill `zgodot-code-review` với context `{feature}`.

Nếu có **Critical issue** → **không tự sửa** → quay lại `zgodot-code-impl` fix → chạy lại `zgodot-code-tdd` → chạy lại `zgodot-code-review`.

Verify: `code.review: done` → tiếp tục.

### 3.7 — zgodot-code-grader (lặp tối đa 3 vòng)

Gọi skill `zgodot-code-grader` với context `{feature}`.

- **Blockers = 0 và score ≥ 95** → tiếp tục Bước 4.
- **Blockers > 0 hoặc score < 95** → đọc grader.md, tự sửa issues, chạy lại `zgodot-code-review` rồi `zgodot-code-grader`.
- Lặp tối đa **3 vòng**. Sau vòng 3 mà vẫn fail → **dừng, báo user** danh sách blockers + items cần fix.

Verify: `code.grader: done` và (blockers = 0 và score ≥ 95, hoặc đã lặp đủ 3 vòng) → tiếp tục.

## Bước 4 — Tạo handoff code-to-art

Sau khi toàn bộ pipeline pass (blockers = 0 và score ≥ 95, hoặc đã lặp đủ 3 vòng review-grader), tạo file `specs/{feature}/handoff/code-to-art.yml` từ template:

```
<plugin-dir>/references/code/templates/handoff-code-to-art.yml
```

Thay toàn bộ `{feature}` bằng tên feature thực tế.

Schema đầy đủ và chú thích từng key: [references/code/templates/handoff-code-to-art.yml](../../references/code/templates/handoff-code-to-art.yml)

## Bước 5 — Tổng kết cho user

```
✓ Code phase hoàn tất — {feature}

specs/{feature}/code/
  spec.md        → technical spec
  plan.md        → task list
  testcases.md   → test coverage
  review.md      → code review
  grader.md      → score: XX/100

client/modules/{feature}/
  [danh sách files đã tạo]

client/tests/{feature}/
  [danh sách test files]

Grader: PASS (XX/100)

Bước tiếp theo:
  "Tạo art cho tính năng {feature}, sử dụng skill `zgodot-art`"
```

## Bảng quyết định — khi nào dừng và hỏi user

| Tình huống | Hành động |
|-----------|-----------|
| Design checklist chưa done | Dừng ngay, báo user trước khi bắt đầu |
| `zgodot-code-plan` xong | Dừng, tổng kết plan, chờ user approve rồi mới implement |
| Dependency ngoài spec (cần module khác) | Hỏi user ngay trong bước `zgodot-code-impl` |
| Test fail sau 3 vòng fix | Dừng, báo user kèm error cụ thể |
| `zgodot-code-review` có Critical issue | Spawn subagent impl fix → TDD lại → review lại |
| Score < 95 sau 3 vòng review-grader | Dừng, báo user danh sách cần fix |
