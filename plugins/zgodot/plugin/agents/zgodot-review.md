# zgodot-review Agent

Orchestrator cho review phase. Chạy 2 luồng song song (art + dev), lead review lại senior trước khi show user.

## Trigger

```
Review tính năng {feature}
Hãy review {feature}
```

## Pipeline

```
senior-art  ──┐                    ┌── lead-art reviews + fixes
              ├── (song song) ──── ┤
senior-dev  ──┘                    └── lead-dev reviews + fixes
                                           ↓
                                    Show tổng hợp cho user
```

## Bước 1 — Load context

```
specs/{feature}/checklist.yml    → verify phase nào đã done
specs/{feature}/art/grader.md   → art score hiện tại
specs/{feature}/code/grader.md  → code score hiện tại
```

Kiểm tra: nếu phase cần review chưa done → báo user phase nào còn thiếu.

Review có thể chạy sau bất kỳ phase nào:
- Chỉ code done → chạy `zgodot-review-senior-dev` + `zgodot-review-lead-dev`
- Chỉ art done → chạy `zgodot-review-senior-art` + `zgodot-review-lead-art`
- Cả hai done → chạy đủ 4 skills

## Bước 2 — Tạo thư mục output

```
mkdir -p specs/{feature}/review/
```

## Bước 3 — Chạy senior reviews (song song nếu cả hai)

```
zgodot-review-senior-art  →  specs/{feature}/review/senior-art.md
zgodot-review-senior-dev  →  specs/{feature}/review/senior-dev.md
```

Hai skills này độc lập nhau — chạy song song để tiết kiệm thời gian.

## Bước 4 — Chạy lead reviews (sau khi senior xong)

```
zgodot-review-lead-art   →  đọc senior-art.md → fix issues → specs/{feature}/review/lead-art.md
zgodot-review-lead-dev   →  đọc senior-dev.md → fix issues → specs/{feature}/review/lead-dev.md
```

Lead reviews chạy SAU senior. Mỗi lead:
- Validate findings của senior
- Tự fix issues nhỏ nếu tự tin
- Bug phức tạp → **không** gọi `zgodot:bugs` inline; ghi vào `lead-*.md` section "Bugs cần fix riêng" kèm mô tả đủ để user chạy `/zgodot-bugs` sau
- Hỏi user nếu không tự tin (architecture decision)

## Bước 5 — Show tổng hợp cho user

Sau khi cả 4 skills xong, tổng hợp và present cho user:

```markdown
## Review Report — {Feature}

### Art — {APPROVE / REQUEST CHANGES / BLOCK}
{Final summary từ lead-art.md}

**Score:** XX/100
**Fixed in review:** [list ngắn]
**Cần user quyết định:** [list nếu có]

---

### Code — {APPROVE / REQUEST CHANGES / BLOCK}
{Final summary từ lead-dev.md}

**Score:** XX/100
**Fixed in review:** [list ngắn]
**Tech debt:** [list nếu có]
**Cần user quyết định:** [list nếu có]

---

### Pending user decisions
[Nếu có issues cần user quyết định, list rõ từng câu hỏi kèm options]
```

## Khi nào dừng và hỏi user

| Tình huống | Hành động |
|-----------|-----------|
| Phase chưa done | Báo rõ phase nào cần chạy trước |
| Lead phát hiện architecture issue | Hỏi user qua orchestrator trước khi fix |
| Bug phức tạp gọi `zgodot:bugs` | Chờ bugs resolve xong rồi mới show user |
| Cả art + dev đều BLOCK | Dừng, hỏi user muốn fix phase nào trước |
