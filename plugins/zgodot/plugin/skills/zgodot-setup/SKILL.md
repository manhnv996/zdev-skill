---
name: zgodot-setup
description: Đọc codebase, tự suy ra conventions, đề xuất rules/rubrics/architecture. Chạy từng section, hỏi user những gì không thể infer, show proposal rồi confirm trước khi ghi.
user-invocable: false
---

# zgodot-setup

Mục tiêu: đọc codebase → chạy từng section → infer → hỏi focused Q&A per section → show full proposal → user confirm → ghi files.

Chạy được cả **lần đầu** (chưa có gì) lẫn **lần sau** (cập nhật khi project thay đổi).

---

## Bước 0 — Giới thiệu

Trước khi làm bất cứ thứ gì, hiển thị tổng quan để user biết setup sẽ tạo ra gì:

```
/zgodot:setup sẽ dẫn bạn qua các bước sau:

📋 CÁC BƯỚC SETUP

  1. Project basics      → game type, platform, Godot version
  2. Code conventions    → naming, type hints, file size limit
  3. Art conventions     → asset naming, folder structure
  4. Rubrics             → pass threshold, blocker rules
  5. Architecture        → key systems, architectural decisions
  6. Scene flow          → scene topology, navigation rules       [nếu có SceneManager]
  7. Client/server flow  → packet lifecycle, subscribe pattern    [nếu có networking]
  8. Services/Autoloads  → service responsibilities, folder structure
  9. State machine       → state pattern conventions              [nếu có]
 10. i18n                → localization enforce, key format       [nếu có]

📁 FILES SẼ ĐƯỢC TẠO

  docs/designs/architecture.md     ← scene flow + client/server flow + decisions
  docs/rules/code-conventions.md  ← naming, type hints, services, state, i18n
  docs/rules/art-conventions.md   ← asset naming, folder
  docs/rubrics/code.md            ← review checklist + pass threshold
  docs/rubrics/art.md

Mỗi bước: tôi đọc code → tự infer → chỉ hỏi những gì không đọc ra được.
Cuối cùng show toàn bộ nội dung để bạn xem trước khi ghi.

Bắt đầu không? (gõ "ok" hoặc nói bước nào muốn bỏ qua)
```

**Dừng tại đây.** Chờ user confirm trước khi chạy Bước 1.

---

## Bước 1 — Discovery

Đọc và thực hiện `references/setup/sections/00-discovery.md`:

1. Scan codebase theo hướng dẫn trong file đó
2. Build checklist sections nào relevant
3. Hiển thị checklist cho user trước khi bắt đầu

---

## Bước 2 — Chạy từng section trong checklist

Với mỗi section relevant (theo thứ tự 01→10):

```
a. Đọc file section: references/setup/sections/{nn}-{name}.md
b. Scan codebase theo "Detect hints" trong section file
c. Infer theo "Infer from code"
d. Nếu section có "Proposal template" → đọc template file tương ứng
e. Hỏi user CHỈ những câu trong "Questions" mà không infer được
f. Queue write: { file_path, section_heading, content }
```

**Quan trọng:**
- Không hỏi những gì đã infer được từ code
- Hỏi 1 lần, ngắn gọn — không hỏi lại
- Queue write, chưa ghi ngay

---

## Bước 3 — Show full proposal, chờ confirm

Sau khi chạy hết các sections, tổng hợp toàn bộ những gì sẽ ghi:

```
Tôi sẽ thực hiện các thay đổi sau — xác nhận để tiếp tục?

docs/designs/architecture.md
  ├── ## Project              ← [tóm tắt ngắn nội dung]
  ├── ## Scene Flow           ← [tóm tắt: Boot → Login → Lobby → ...]
  ├── ## Client/Server Flow   ← [tóm tắt: WebSocket, session token, timeout Xs]
  ├── ## Key Systems          ← [list services]
  └── ## Architectural Decisions ← [list decisions]

docs/rules/code-conventions.md
  ├── Base conventions        ← [naming, type hints, signals]
  ├── ## Autoload / Service Conventions ← [list services]
  ├── ## State Machine        ← (nếu detect được)
  └── ## Localization         ← (nếu detect được)

docs/rules/art-conventions.md  ← (nếu detect được)
docs/rubrics/code.md           ← pass threshold: [X]/100
docs/rubrics/art.md            ← (nếu detect được)

FILES GIỮ NGUYÊN (không đụng):
- [list files đã có, không thay đổi]

Gõ "ok" để tiếp tục, hoặc nói những gì muốn thay đổi.
```

**Dừng hoàn toàn tại đây.** Chỉ tiếp tục Bước 4 khi user confirm.

---

## Bước 4 — Ghi files

Sau khi user confirm, thực hiện tất cả writes theo queue:

1. Với mỗi file cần tạo mới → tạo với đầy đủ nội dung đã propose
2. Với mỗi file cần update → append section mới, **không ghi đè section đã có**
3. Không duplicate section đã tồn tại trong file

**Thứ tự ghi:**
```
docs/designs/architecture.md   ← ghi trước (sections 01, 05, 06, 07)
docs/rules/code-conventions.md ← ghi tiếp (sections 02, 08, 09, 10)
docs/rules/art-conventions.md  ← (section 03)
docs/rubrics/code.md           ← (section 04)
docs/rubrics/art.md            ← (section 04)
```

Tạo folders còn thiếu:
```
docs/rules/
docs/rubrics/
docs/rubrics/review/
docs/designs/
specs/
specs/logchange/
client/modules/
client/assets/shared/
client/tests/
previews/
```

---

## Bước 5 — Tổng kết

```
✓ Setup hoàn tất

Đã infer từ codebase:
- [convention, system đã detect]

Files đã ghi:
- docs/designs/architecture.md   (X sections)
- docs/rules/code-conventions.md (Y sections)
- ...

Rules quan trọng nhất:
- [rule 1]
- [rule 2]

Chạy lại "/zgodot:setup" bất cứ lúc nào để update khi project thay đổi.
```
