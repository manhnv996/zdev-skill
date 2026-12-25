# Quy tắc split plan khi feature lớn

## Khi nào dùng flat (plan.md đơn)?

Feature nhỏ/trung bình — đáp ứng **tất cả** điều kiện sau:

| Tiêu chí | Ngưỡng flat |
|----------|-------------|
| Số tasks | ≤ 10 |
| Số files impl | ≤ 6 |
| Waves/phases rõ ràng | < 2 |

Ví dụ: panel thông báo, popup confirm, setting đơn giản.

---

## Khi nào cần split?

Nếu **bất kỳ** tiêu chí nào vượt ngưỡng:

- Số tasks > 10
- Số files impl > 6
- Có ≥ 2 waves/phases độc lập nhau rõ ràng (vd: core → UI → network)

---

## Cấu trúc khi split

```
specs/{feature}/code/
├── plan.md              ← luôn là entry point, không đổi tên
└── plan/                ← chỉ tạo khi split
    ├── wave-1-{scope}.md
    ├── wave-2-{scope}.md
    └── wave-3-{scope}.md
```

**Quy tắc đặt tên sub-file:** `wave-{n}-{scope}.md`
- `{n}`: số thứ tự wave (1, 2, 3...)
- `{scope}`: tên nhóm công việc (lowercase-kebab), vd: `core`, `ui`, `network`, `protocol`

---

## plan.md khi split — format tổng quát

`plan.md` luôn giữ vai trò entry point. Khi split, nội dung rút gọn thành summary + bảng wave:

```markdown
# {Feature} — Code Plan

## Summary
Tổng X tasks, Y waves. Parallelize: [mô tả ngắn chỗ nào chạy song song được].

## Waves
| Wave | File | Tasks | Dep |
|------|------|-------|-----|
| 1 | plan/wave-1-core.md | task 1–4 | — |
| 2 | plan/wave-2-ui.md | task 5–7 | wave 1 |
| 3 | plan/wave-3-network.md | task 8–10 | wave 1 |

## Files sẽ tạo/sửa (tổng hợp)
| File | Action | Wave |
|------|--------|------|
| client/modules/{feature}/{feature}_data.gd | tạo mới | 1 |
| client/modules/{feature}/{feature}.gd | tạo mới | 1 |
| client/modules/{feature}/{feature}_ui.gd | tạo mới | 2 |
| client/tests/{feature}/unit/test_{feature}.gd | tạo mới | 2 |
```

---

## Sub-file wave — format

Mỗi `wave-{n}-{scope}.md` chứa task list chi tiết của wave đó:

```markdown
# {Feature} — Wave {n}: {Scope}

## Entry condition
[Điều kiện để bắt đầu wave này, vd: "wave 1 done"]

## Tasks
- [ ] 1. [tên task] — [file liên quan] — không dep / dep: task X
- [ ] 2. ...

## Parallelize
- Task A và task B độc lập → chạy song song được

## Exit condition
[Điều kiện để coi wave này done, vd: "tất cả tests pass"]
```

---

## Quy tắc dependencies giữa waves

- Wave N+1 chỉ bắt đầu sau khi wave N **exit condition** đạt.
- Trong cùng 1 wave, tasks có thể parallelize nếu không có data dependency.
- Ghi rõ dependency trong `plan.md` bảng Waves cột `Dep`.
