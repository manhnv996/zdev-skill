---
name: zgodot-design
description: Orchestrate toàn bộ design phase cho một tính năng Godot. Trigger khi user nói "design tính năng X", "làm PDG cho X", "phase 1 cho X", "bắt đầu tính năng X". Tự quyết định chạy design-clarify và/hoặc design-gen tùy trạng thái docs hiện tại.
user-invocable: false
---

# zgodot:design

Entry point cho design phase. Tự đánh giá trạng thái docs và điều phối giữa 2 sub-skills:

- **`design-clarify`** — tương tác với user, làm rõ yêu cầu, update `docs/designs/{feature}/`
- **`design-gen`** — tự chạy, gen PDG từ docs vào `specs/{feature}/design/`

## Bước 0 — Chuẩn bị

Xác định `{feature}` từ yêu cầu user.

Kiểm tra project đã setup:
```
Glob docs/rules/*.md
Glob docs/rubrics/*.md
```
Nếu thiếu → nhắc user chạy `/zgodot-setup` trước, dừng.

Tạo folder và checklist nếu chưa có:
```bash
mkdir -p specs/{feature}/design specs/{feature}/handoff
```

Nếu `specs/{feature}/checklist.yml` chưa tồn tại → copy từ schema chuẩn và thay `{feature}`:
```bash
cp <plugin-dir>/references/checklist-schema.yml specs/{feature}/checklist.yml
# sau đó sửa dòng feature: "{feature}" thành tên feature thực tế
```

Schema đầy đủ và chú thích từng key: [references/checklist-schema.yml](../../references/checklist-schema.yml)

## Bước 1 — Đánh giá trạng thái docs

Đọc các file sau để có đủ context trước khi đánh giá:
```
1. List docs/rubrics/   → đọc từng file có tên chứa "design"
2. List docs/rules/     → đọc từng file có tên chứa "design"
3. List docs/designs/{feature}/  → đọc tất cả file tìm thấy (kể cả thư mục rỗng)
```

Sau khi đọc xong, tự hỏi:

> "Nếu tôi phải gen PDG ngay bây giờ, tôi có đủ thông tin không?"

**Docs đủ** khi trả lời được tất cả:
- Mục tiêu tính năng là gì?
- Flows chính: user làm gì, theo thứ tự nào?
- Edge cases quan trọng?
- Constraints kỹ thuật?
- Dependencies với module nào?

## Bước 2 — Quyết định luồng

```
docs/designs/{feature}/ chưa có hoặc thiếu nhiều
    → chạy design-clarify → sau đó chạy design-gen

docs/ đã có nhưng còn một vài điểm mờ
    → chạy design-clarify (chỉ hỏi phần thiếu) → sau đó chạy design-gen

docs/ đã đủ (user confirm hoặc tự đánh giá đủ)
    → bỏ qua design-clarify, chạy thẳng design-gen

design-gen đã chạy trước đó (specs/ đã có)
nhưng docs/ vừa được cập nhật
    → chạy lại design-gen để sync
```

Thông báo user trước khi chạy:
```
[Docs: đủ / thiếu X điểm]
→ Sẽ [clarify rồi gen / gen thẳng / gen lại].
```

## Bước 3 — Chạy design-clarify (nếu cần)

Gọi skill `zgodot-design-clarify` với context `{feature}`.

Sau khi clarify xong:
- Cập nhật checklist: `design.clarify: done`
- Tiếp tục Bước 4.

## Bước 4 — Chạy design-gen

Gọi skill `zgodot-design-gen` với context `{feature}`.

`zgodot-design-gen` sẽ tự xử lý: gen files → self-review → grader script → handoff.

Sau khi gen xong:
- Cập nhật checklist: `design.gen: done`, `design.review: done`, `design.grader: done`

## Bước 5 — Tổng kết cho user

```
✓ Design phase hoàn tất — {feature}

docs/designs/{feature}/
  [danh sách files đã có/cập nhật]

specs/{feature}/design/
  gen-nodes.md      → node structure cho art agent
  gen-flow.md       → state machine cho code agent
  gen-data.md       → classes & API cho code agent
  gen-scenarios.md  → behavior scenarios cho test

Grader: PASS

[Nếu còn TBD]:
⚠ Còn [N] điểm TBD trong docs — agents sau sẽ cần bổ sung trước khi xử lý.

Bước tiếp theo:
  "Implement tính năng {feature}, sử dụng skill `zgodot-code`"
```

## Vòng lặp sửa chữa

Nếu user sau khi xem kết quả muốn chỉnh:

- "Thiếu flow X" → chạy lại `zgodot-design-clarify` để update docs → chạy lại `zgodot-design-gen`
- "Gen sai Y" → nếu docs đúng thì chỉ chạy lại `zgodot-design-gen`; nếu docs cũng sai thì clarify trước
- "Đổi constraint Z" → update docs trực tiếp → chạy lại `zgodot-design-gen`
