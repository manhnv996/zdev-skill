---
name: zgodot-design-clarify
description: Làm rõ yêu cầu tính năng với user và cập nhật docs/designs/{feature}/. Dùng khi docs chưa đủ để gen PDG, hoặc user muốn bổ sung/chỉnh sửa yêu cầu. Thường được gọi bởi skill `zgodot-design`, ít khi user gọi trực tiếp.
user-invocable: false

---

# zgodot-design-clarify

Mục tiêu duy nhất: làm cho `docs/designs/{feature}/` đủ thông tin để `zgodot-design-gen` chạy mà không cần hỏi thêm.

## Bước 1 — Đọc docs hiện có

Nếu được gọi từ `zgodot-design` (trường hợp thông thường), orchestrator đã đọc các file này — **dùng context sẵn có, không đọc lại**.

Chỉ đọc lại nếu được gọi trực tiếp (user tự gọi skill, không qua `zgodot-design`):
```
List thư mục docs/rules/ → đọc từng file có tên chứa "design"
List thư mục docs/rubrics/ → đọc từng file có tên chứa "design"
List thư mục docs/designs/{feature}/ → đọc tất cả file tìm thấy (kể cả rỗng)
```

Sau khi có đủ context, tự đánh giá từng nhóm — **đủ** hay **thiếu/mờ**:

| Nhóm | Câu hỏi cần trả lời được |
|------|--------------------------|
| Mục tiêu | Tính năng giải quyết vấn đề gì? Ai dùng? |
| Flows chính | User làm gì, theo thứ tự nào? |
| Edge cases | Xảy ra gì khi không có data, lỗi, thao tác nhanh? |
| Constraints | Giới hạn số lượng, performance, Godot version? |
| Dependencies | Cần module nào đã có trong project? |
| Config | Có gì cần tuning qua Inspector không? |

## Bước 2 — Hỏi user (gộp 1 lần)

Chỉ hỏi những nhóm **thực sự thiếu**. Không hỏi lại những gì đã có trong docs.

Format câu hỏi:
```
Tôi đã đọc docs về [feature]. Còn một số điểm cần làm rõ:

1. [nhóm thiếu]: [câu hỏi cụ thể]
2. [nhóm thiếu]: [câu hỏi cụ thể]

Nếu chưa có câu trả lời ngay, cứ để TBD — tôi sẽ ghi vào docs và có thể bổ sung sau.
```

Nếu docs đã đủ hết → **không hỏi gì**, báo ngay: "Docs đã đủ, tiến hành gen PDG."

## Bước 3 — Cập nhật docs/

Sau khi user trả lời, ghi vào `docs/designs/{feature}/`:

**Nếu chưa có file nào** → tạo `docs/designs/{feature}/overview.md`:
```markdown
# {Feature} — Overview

## Mục tiêu
[từ user]

## Flows chính
1. [flow 1]
2. [flow 2]

## Edge cases
- [case]: [hành vi mong đợi]

## Constraints
- [constraint]

## Dependencies
- [module đã có]

## Config
- [exported var cần tuning]

## TBD
- [điểm chưa confirm]
```

**Nếu đã có file** → append hoặc sửa đúng section, không viết lại toàn bộ.

Hỏi user trước khi ghi nếu sẽ sửa nội dung cũ:
> "Tôi thấy `docs/designs/{feature}/overview.md` đã có mô tả về [X]. Bạn có muốn tôi cập nhật lại không?"

## Bước 4 — Xác nhận và bàn giao

Sau khi ghi xong, tóm tắt ngắn:
```
Đã cập nhật docs/designs/{feature}/:
  + overview.md — flows chính, edge cases, constraints

TBD còn lại: [N điểm] — có thể bổ sung sau.

→ Sẵn sàng gen PDG.
```

Trả quyền điều phối về cho skill `zgodot-design`.

---

## Tham khảo

- [references/examples/design-clarify.md](../../references/examples/design-clarify.md) — Ví dụ đầy đủ: cấu trúc `overview.md` chuẩn, checklist "đủ để gen PDG", các điểm hay bị thiếu, và vòng hỏi-đáp mẫu với user.
