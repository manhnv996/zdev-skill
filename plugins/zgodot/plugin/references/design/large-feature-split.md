# Quy tắc split file khi feature lớn

## Khi nào dùng flat (5 file mặc định)?

Feature nhỏ/trung bình — đáp ứng **tất cả** điều kiện sau:

| Tiêu chí | Ngưỡng flat |
|----------|-------------|
| Số scenes/panels | ≤ 2 |
| Số flows chính | ≤ 5 |
| Số states trong state machine | ≤ 8 |
| Số server commands/events | ≤ 6 |
| Số classes/resources | ≤ 4 |

Ví dụ: panel ví, popup xác nhận, màn hình setting đơn giản.

---

## Khi nào cần split?

Nếu **bất kỳ** tiêu chí nào vượt ngưỡng, hoặc feature có nhiều hơn 1 trong các dấu hiệu:

- Có nhiều **scenes riêng biệt** (vd: lobby panel + detail popup + confirm dialog)
- Có nhiều **phases/steps** rõ ràng (vd: onboarding 4 bước, tutorial có checkpoint)
- Có **subsystems độc lập** (vd: shop có tab vật phẩm + tab skin + tab bundle)
- **Flow cho art** và **flow cho code** quá khác nhau để gộp chung `flow.md`
- `scenarios.yaml` > 20 scenarios → khó đọc, test agent bị lạc

---

## Cấu trúc thư mục khi split

```
specs/{feature}/design/
├── index.md              ← bắt buộc: map tổng quan, ai đọc file nào
│
├── nodes/                ← split theo scene
│   ├── nodes-main.md
│   ├── nodes-detail.md
│   └── nodes-confirm.md
│
├── flow/                 ← split theo subsystem hoặc phase
│   ├── flow-main.md
│   ├── flow-purchase.md
│   └── flow-tutorial.md
│
├── data.yaml             ← thường không cần split (classes là flat list)
├── protocol.yaml         ← thường không cần split
│
├── scenarios/            ← split theo happy/edge/error hoặc theo flow
│   ├── scenarios-happy.yaml
│   ├── scenarios-edge.yaml
│   └── scenarios-error.yaml
│
└── review.md
```

**Quy tắc đặt tên:** `{type}-{scope}.{ext}`
- `{type}`: nodes / flow / scenarios
- `{scope}`: tên scene, subsystem, hoặc phase (lowercase-kebab)

---

## index.md — bắt buộc khi split

Khi dùng split, `index.md` thay thế vai trò "entry point" của 5 file flat.
Code agent và art agent đọc `index.md` trước để biết cần đọc file nào.

```markdown
# {Feature} — Design Index

## Scope
[Mô tả ngắn feature: gồm mấy scene, mấy phase, mấy subsystem]

## Files cho Art agent (zgodot:art)
| File | Scope | Đọc khi |
|------|-------|---------|
| nodes/nodes-main.md | Scene chính | Luôn đọc |
| nodes/nodes-detail.md | Detail popup | Impl detail scene |
| nodes/nodes-confirm.md | Confirm dialog | Impl confirm flow |

## Files cho Code agent (zgodot:code)
| File | Scope | Đọc khi |
|------|-------|---------|
| flow/flow-main.md | State machine chính | Luôn đọc |
| flow/flow-purchase.md | Purchase flow | Impl purchase |
| data.yaml | Classes & API | Luôn đọc |
| protocol.yaml | Server protocol | Impl network |
| scenarios/scenarios-happy.yaml | Happy path | Test phase |
| scenarios/scenarios-edge.yaml | Edge cases | Test phase |

## Dependencies giữa files
- `flow-purchase.md` phụ thuộc state IDLE trong `flow-main.md`
- `nodes-confirm.md` được trigger từ flow trong `flow-purchase.md`

## TBD còn lại
- [điểm chưa confirm] → chặn file nào
```

---

## Quy tắc split từng loại file

### nodes — split theo scene
Mỗi scene/panel riêng biệt = 1 file. Không split theo component nhỏ.

```
nodes-main.md      → MainPanel (Control) và các con trực tiếp
nodes-detail.md    → DetailPopup (Control) và các con trực tiếp
nodes-confirm.md   → ConfirmDialog (Control) và các con trực tiếp
```

### flow — split theo subsystem hoặc phase
Split khi state machine có > 8 states HOẶC có 2+ subsystems không liên quan.

```
flow-main.md       → states: IDLE, LOADING, EMPTY, ERROR (shared)
flow-purchase.md   → states: SELECT, CONFIRM, PAYING, SUCCESS, FAIL
flow-tutorial.md   → states: STEP_1..STEP_N, COMPLETE
```

Mỗi `flow-*.md` phải ghi rõ **entry state** và **exit state** để các file liên kết nhau.

### data.yaml — hiếm khi cần split
Chỉ split nếu > 8 classes. Khi split, dùng `data-{domain}.yaml`.

### protocol.yaml — hiếm khi cần split
Chỉ split nếu có > 2 server endpoints khác nhau hoàn toàn (vd: REST + WebSocket).

### scenarios — split theo loại
Luôn split theo 3 nhóm khi tổng > 20 scenarios:
```
scenarios-happy.yaml   → S-01..S-09
scenarios-edge.yaml    → S-10..S-19
scenarios-error.yaml   → S-20..S-29
```

---

## Quy tắc đánh số scenario khi split

| File | Range ID |
|------|----------|
| scenarios-happy.yaml | S-01 → S-09 |
| scenarios-edge.yaml | S-10 → S-19 |
| scenarios-error.yaml | S-20 → S-29 |

Nếu split theo flow thay vì theo loại:

| File | Range ID |
|------|----------|
| scenarios-main.yaml | S-01 → S-19 |
| scenarios-purchase.yaml | S-20 → S-39 |
| scenarios-tutorial.yaml | S-40 → S-59 |

Không dùng cả 2 cách cùng lúc trong 1 feature.

---

## Self-review khi split

Bước 3 (self-review) cần kiểm tra thêm:

- `index.md` có liệt kê đúng tất cả files đã gen không?
- Mỗi file có ghi rõ scope và ai đọc không?
- Dependencies giữa flow files có được ghi trong `index.md` không?
- Không có scenario nào bị bỏ sót do split nhầm bucket không?
- Art agent có thể đọc `index.md` → biết chính xác đọc `nodes-*.md` nào không?
