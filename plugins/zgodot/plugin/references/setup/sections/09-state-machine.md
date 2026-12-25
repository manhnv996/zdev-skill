# Section 09 — State Machine

## Detect hints

```
Grep "enum State {"          → tìm files dùng state machine
Grep "func set_state("       → confirm pattern đang dùng
Grep "func _update_state("   → confirm variant
Grep "var _state"            → confirm private state var
```

## Infer from code

- Đọc 1–2 files có pattern → xác nhận đang dùng đúng pattern hay variant khác
- Nếu pattern khác chuẩn → infer convention thực tế đang dùng
- Đọc template tại `references/setup/templates/state-machine.md`

## Questions

Chỉ hỏi nếu pattern không nhất quán:

1. State machine dùng ở scene nào? (tất cả scenes hay chỉ complex ones?)
2. Có variant nào khác (nested states, parallel states)?

## Proposal template

Đề xuất append vào `docs/rules/code-conventions.md`. Đọc template tại:
`references/setup/templates/state-machine.md`

## Write target

`docs/rules/code-conventions.md` — section `## State Machine`
