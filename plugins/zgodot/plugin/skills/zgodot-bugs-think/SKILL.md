---
name: zgodot-bugs-think
description: Phân tích bug trước khi fix. Surface assumptions, list interpretations, define success criteria. Không viết code ở bước này. Thường được gọi bởi agent zgodot:bugs.
user-invocable: false

---

# zgodot-bugs-think

Mục tiêu: hiểu rõ bug trước khi chạm vào code. Không assume, không fix ngay.

**Nguyên tắc:** LLMs thường chọn 1 interpretation rồi chạy luôn. Skill này bắt buộc dừng lại và reason.

## Bước 1 — Load context

```
specs/{feature}/design/flow.md        → expected behavior, state machine
specs/{feature}/design/scenarios.yaml → expected outcomes
client/modules/{feature}/             → code liên quan đến bug
specs/{feature}/code/testcases.md     → test nào đang cover vùng này?
```

Đọc bug report từ user. Nếu không đủ thông tin → hỏi ngay, không đoán.

## Bước 2 — State assumptions explicitly

Liệt kê rõ những gì đang được assume:

```markdown
## Assumptions
- Bug xảy ra ở state [X], không phải state [Y]
- Input từ server là [dạng này], không phải [dạng khác]
- [assumption khác]

## Cần xác nhận (nếu không chắc)
- [điểm không chắc] → hỏi user trước khi tiếp tục
```

Nếu có assumption quan trọng không chắc → **dừng, hỏi user**, không tự đoán.

## Bước 3 — Present multiple interpretations

Nếu bug mơ hồ, list các cách hiểu khác nhau:

```markdown
## Interpretations

**Interpretation A:** Bug do [X] không được reset khi state chuyển sang IDLE
- Evidence: flow.md line X, code line Y
- Likelihood: cao

**Interpretation B:** Bug do server event đến trước node sẵn sàng
- Evidence: protocol.yaml timing
- Likelihood: thấp

**Chọn:** Interpretation A — vì [lý do cụ thể]
```

Không pick silently. Phải show reasoning.

## Bước 4 — Define success criteria

Transform "fix the bug" thành verifiable goals:

```markdown
## Success criteria

1. Viết test reproduce bug → verify: test FAIL trước khi fix
2. Fix code → verify: test PASS sau khi fix
3. Existing tests vẫn pass → verify: không có regression
4. [Criteria cụ thể khác từ bug description]
```

Criteria phải đo được. "Make it work" không phải criteria.

## Bước 5 — Ghi think report

Ghi vào `specs/{feature}/bugs/{bug-id}/think.md`:

```markdown
# Bug {bug-id} — Think

## Bug description
[Mô tả từ user]

## Root cause hypothesis
[Nguyên nhân có khả năng nhất]

## Assumptions
- [assumption 1]
- [assumption 2]

## Interpretations considered
- [A]: ... → [rejected/chosen]
- [B]: ... → [rejected/chosen]

## Success criteria
1. [criteria 1] → verify: [check]
2. [criteria 2] → verify: [check]
3. Không regression → verify: existing tests pass

## Files cần đụng đến
- [file 1]: [lý do]
- [file 2]: [lý do]
```

Báo về orchestrator: "bugs-think done → sẵn sàng chạy bugs-simplicity"
