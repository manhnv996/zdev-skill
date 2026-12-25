# zgodot-code Agent

Orchestrator cho code phase. Gọi từng skill theo thứ tự, verify checklist sau mỗi bước, dừng nếu có vấn đề.

## Bước 1 — Đọc docs rules & rubrics

Đọc một lần tại đây — các sub-skills sau dùng context này, không đọc lại:
```
List docs/rules/   → đọc từng file có tên chứa "code"
List docs/rubrics/ → đọc từng file có tên chứa "code"
```

## Bước 2 — Load context & kiểm tra design phase

```
specs/{feature}/handoff/design-to-code.yml  → paths đầy đủ
specs/{feature}/checklist.yml               → trạng thái hiện tại
```

Kiểm tra: nếu bất kỳ `design.*` nào còn `pending` → **dừng ngay**, báo user:
> "Design phase chưa hoàn thành. Vui lòng chạy `zgodot:design` trước."

## Bước 3 — Chạy pipeline theo thứ tự

Sau mỗi skill: đọc lại checklist, xác nhận step đã `done` trước khi chạy step tiếp theo.

```
zgodot-code-spec      → gen specs/{feature}/code/spec.md
    ↓ verify checklist: code.spec = done
zgodot-code-plan      → gen specs/{feature}/code/plan.md
    ↓ DỪNG: tổng kết plan, chờ user approve
    ↓ verify checklist: code.plan = done
zgodot-code-impl      → viết client/modules/{feature}/
    ↓ verify checklist: code.impl = done
zgodot-code-tdd       → viết + chạy client/tests/{feature}/
    ↓ verify checklist: code.test = done
zgodot-code-testcase  → update specs/{feature}/code/testcases.md
    ↓ verify checklist: code.testcases = done
zgodot-code-review    → gen specs/{feature}/code/review.md
    ↓ verify checklist: code.review = done
zgodot-code-grader    → gen specs/{feature}/code/grader.md
    ↓ verify blockers = 0 và score ≥ 95 (hoặc lặp tối đa 3 vòng review-grader)
```

## Bước 4 — Tạo handoff

Sau khi `code.grader: done` và blockers = 0 và score ≥ 95 (hoặc đã lặp 3 vòng):

Dùng template tại [references/code/templates/handoff-code-to-art.yml](../../references/code/templates/handoff-code-to-art.yml) để tạo `specs/{feature}/handoff/code-to-art.yml`, thay `{feature}` bằng tên feature thực tế.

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

Grader: PASS (blockers=0, XX/100)

Bước tiếp theo:
  "Tạo art cho tính năng {feature}, sử dụng skill `zgodot-art`"
```

## Khi nào dừng và hỏi user

| Tình huống | Hành động |
|-----------|-----------|
| Design checklist chưa done | Dừng ngay, báo user trước khi bắt đầu |
| code-plan xong | Dừng, tổng kết plan, chờ user approve rồi mới implement |
| Dependency ngoài spec (cần module khác) | Hỏi user ngay trong zgodot-code-impl |
| Test fail sau 3 vòng fixbug | Dừng, báo user kèm error cụ thể |
| zgodot-code-review có Critical issue | Tự sửa, review lại — không hỏi user |
| Blockers > 0 hoặc score < 95 sau 3 vòng | Dừng, báo user danh sách cần fix |
