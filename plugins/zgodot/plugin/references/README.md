# zgodot — Shared References

Tài liệu dùng chung cho nhiều skills. Khi skill cần tham khảo, link vào đây thay vì copy vào từng skill.

## Cấu trúc

```
references/
├── checklist-schema.yml          — schema chuẩn specs/{feature}/checklist.yml
├── design/
│   ├── large-feature-split.md   — khi nào flat vs split, ngưỡng, cấu trúc thư mục
│   └── templates/               — template chuẩn cho output files của design-gen
│       ├── nodes.md             — scene tree, node roles, exported vars
│       ├── flow.md              — states, transitions, signals
│       ├── data.yaml            — classes, api, dependencies, constraints
│       ├── protocol.yaml        — client↔server commands/events, error codes
│       ├── scenarios.yaml       — happy path / edge cases / error cases
│       ├── review.md                        — self-review map docs→gen
│       ├── handoff-design-to-code.yml       — chỉ dẫn chọn template nào
│       ├── handoff-design-to-code.flat.yml  — handoff flat layout (feature nhỏ)
│       └── handoff-design-to-code.split.yml — handoff split layout (feature lớn)
├── code/
│   ├── large-feature-split.md       — khi nào split plan, ngưỡng, cấu trúc wave
│   └── templates/
│       ├── spec.md                  — template specs/{feature}/code/spec.md
│       ├── plan.md                  — template specs/{feature}/code/plan.md (flat)
│       ├── testcases.md             — template specs/{feature}/code/testcases.md
│       ├── review.md                — template specs/{feature}/code/review.md
│       ├── grader.md                — template specs/{feature}/code/grader.md
│       └── handoff-code-to-art.yml  — handoff từ code phase sang art phase
└── examples/        ← ví dụ đầy đủ để AI reference
    ├── design-clarify.md         — template overview.md, checklist, vòng hỏi-đáp mẫu
    ├── design-gen-large.md       — feature "shop" dùng split: index + nodes/ + flow/ + scenarios/
    └── code-example.md           — feature "wallet" flat: spec, plan, impl, tests, review, grader
```

## Skills đang dùng

| File | Dùng bởi |
|------|----------|
| checklist-schema.yml | `zgodot-design` (tạo file), tất cả skills (đọc/ghi key) |
| design/large-feature-split.md | `zgodot-design-gen` |
| design/templates/* | `zgodot-design-gen` |
| code/large-feature-split.md | `zgodot-code-plan` (quyết định flat vs split) |
| code/templates/spec.md | `zgodot-code-spec` (gen output) |
| code/templates/plan.md | `zgodot-code-plan` (gen output flat) |
| code/templates/testcases.md | `zgodot-code-testcase` (gen output) |
| code/templates/review.md | `zgodot-code-review` (gen output) |
| code/templates/grader.md | `zgodot-code-grader` (gen output) |
| code/templates/handoff-code-to-art.yml | `zgodot-code` (tạo file), `zgodot-art` (đọc) |
| examples/code-example.md | tất cả `zgodot-code-*` skills (reference đầy đủ) |
| examples/design-clarify.md | `zgodot-design-clarify` |
| examples/design-gen-large.md | `zgodot-design-gen` |
