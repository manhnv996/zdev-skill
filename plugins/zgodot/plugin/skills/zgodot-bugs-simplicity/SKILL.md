---
name: zgodot-bugs-simplicity
description: Đánh giá fix approach: chọn solution đơn giản nhất, không overengineer. Đọc think.md → propose fix plan tối giản. Thường được gọi bởi agent zgodot:bugs.
user-invocable: false
---

# zgodot-bugs-simplicity

Mục tiêu: chọn cách fix đơn giản nhất có thể. Combat overengineering.

**Nguyên tắc:** Minimum code that solves the problem. Nothing speculative.

## Bước 1 — Load context

```
specs/{feature}/bugs/{bug-id}/think.md   → root cause, files cần đụng
client/modules/{feature}/                → code hiện tại
```

## Bước 2 — Propose fix approaches

List 2-3 cách fix khác nhau, so sánh complexity:

```markdown
## Fix approaches

**Option A — Minimal (recommended)**
- Thay đổi: [1-2 lines trong file X]
- Không ảnh hưởng: [các component khác]
- Lines changed: ~N

**Option B — Moderate**
- Thay đổi: [refactor function X + update caller]
- Rủi ro: [có thể ảnh hưởng Y]
- Lines changed: ~N

**Option C — Overkill**
- Thay đổi: [restructure toàn bộ module]
- Không cần thiết vì: [lý do]
- Lines changed: ~N
```

## Bước 3 — Apply Simplicity checklist

Với option được chọn, verify:

```markdown
## Simplicity check

- [ ] Không thêm feature ngoài những gì được yêu cầu?
- [ ] Không tạo abstraction cho single-use code?
- [ ] Không thêm error handling cho impossible scenarios?
- [ ] Nếu 200 lines có thể là 50 → đã viết lại chưa?
- [ ] Một senior engineer có nói "overcomplicated" không?
```

Nếu answer bất kỳ câu nào là "có" → chọn option đơn giản hơn.

## Bước 4 — Define surgical scope

List chính xác những gì sẽ thay đổi và **không thay đổi**:

```markdown
## Surgical scope

### SẼ thay đổi
- `client/modules/{feature}/{file}.gd` line X-Y: [lý do trực tiếp từ bug]

### KHÔNG thay đổi (dù có thể improve)
- [file adjacent]: không liên quan đến bug
- [comment/format]: không phải bug

### Orphans do fix tạo ra (sẽ clean up)
- [import/var/func nào trở nên unused SAU fix này]
```

**Không xóa pre-existing dead code** — chỉ clean up những gì fix này tạo ra.

## Bước 5 — Ghi simplicity report

Ghi vào `specs/{feature}/bugs/{bug-id}/simplicity.md`:

```markdown
# Bug {bug-id} — Simplicity

## Chosen approach
[Option A/B/C] — [1 câu lý do]

## Changes
- [{file}:{line range}]: [thay đổi gì]

## Not changing
- [{file}]: [lý do không đụng]

## Orphans to clean
- [{symbol}] trong [{file}]: unused sau fix
```

Báo về orchestrator: "bugs-simplicity done → sẵn sàng chạy bugs-test rồi bugs-impl"
