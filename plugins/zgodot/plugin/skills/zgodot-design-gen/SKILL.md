---
name: zgodot-design-gen
description: Gen design specs từ docs/designs/{feature}/ vào specs/{feature}/design/, sau đó review và grader. Chạy sau khi `zgodot-design-clarify` xong. Thường được gọi bởi skill `zgodot-design`, ít khi user gọi trực tiếp.
user-invocable: false
---

# zgodot-design-gen

Mục tiêu: đọc `docs/designs/{feature}/`, gen 5 files vào `specs/{feature}/design/`, tự review xem gen có map với docs không, chạy grader script.

Không tương tác với user trong quá trình chạy — nếu thiếu thông tin thì báo lại cho `design` orchestrator xử lý.

## Bước 1 — Đọc toàn bộ docs

Nếu được gọi từ `zgodot-design` (trường hợp thông thường), orchestrator đã đọc phần lớn docs — **dùng context sẵn có**. Chỉ đọc thêm 2 file orchestrator chưa đọc:
```
docs/designs/architecture.md        → kiến trúc tổng quan, client/server split
docs/designs/glossary.md            → term mapping: tên game → tên code
```

Nếu được gọi trực tiếp (không qua `zgodot-design`), đọc toàn bộ theo thứ tự:
```
1. List docs/rules/      → đọc từng file có tên chứa "design"
2. List docs/rubrics/    → đọc từng file có tên chứa "design"
3. Đọc docs/designs/architecture.md
4. Đọc docs/designs/glossary.md
5. List docs/designs/{feature}/  → đọc tất cả file tìm thấy
```

Nếu `docs/designs/{feature}/` rỗng hoặc còn nhiều TBD quan trọng (mục tiêu, flows chính) → **dừng**, báo về `design` orchestrator: "Docs chưa đủ, cần clarify trước."

## Bước 2 — Gen design files

Tạo thư mục nếu chưa có:
```bash
mkdir -p specs/{feature}/design
```

### 2a — Quyết định flat hay split

Trước khi gen, tự đánh giá feature dựa trên docs:

**Flat (5 file mặc định)** — nếu tất cả đều đúng:
- ≤ 2 scenes/panels
- ≤ 5 flows chính
- ≤ 8 states tổng
- ≤ 6 server commands/events
- Scenarios dự kiến ≤ 20

**Split** — nếu bất kỳ tiêu chí nào vượt ngưỡng, hoặc có subsystems độc lập rõ ràng.
Xem quy tắc chi tiết: [references/design/large-feature-split.md](../../references/design/large-feature-split.md)
Xem ví dụ đầy đủ: [references/examples/design-gen-large.md](../../references/examples/design-gen-large.md)

Khi dùng split: tạo `index.md` trước, sau đó gen từng file con vào subfolder.
`index.md` là entry point để art/code agent biết đọc file nào.

### 2b — Gen 5 files

Dùng templates tại [references/design/templates/](../../references/design/templates/) làm cấu trúc chuẩn. Điền nội dung thực từ `docs/designs/{feature}/` vào từng field — không copy nguyên template.

| File output | Template | Đọc bởi |
|-------------|----------|---------|
| `specs/{feature}/design/nodes.md` | [templates/nodes.md](../../references/design/templates/nodes.md) | `zgodot:art` |
| `specs/{feature}/design/flow.md` | [templates/flow.md](../../references/design/templates/flow.md) | `zgodot:code` |
| `specs/{feature}/design/data.yaml` | [templates/data.yaml](../../references/design/templates/data.yaml) | `zgodot:code` |
| `specs/{feature}/design/protocol.yaml` | [templates/protocol.yaml](../../references/design/templates/protocol.yaml) | `zgodot:code` |
| `specs/{feature}/design/scenarios.yaml` | [templates/scenarios.yaml](../../references/design/templates/scenarios.yaml) | `zgodot:code`, `zgodot:design` |

## Bước 3 — Self-review: gen có map với docs không?

**Không spawn subagent.** Review trong cùng context nhưng đọc theo chiều ngược — từ docs sang gen file, không phải từ gen file nhìn lại. Chiều ngược này phá vỡ confirmation bias: AI vừa gen xong theo chiều docs→output, review theo chiều docs→verify sẽ bắt được những gì bị bỏ sót.

### Cách thực hiện

**Bước 3a — Đọc lại docs (không đọc gen files trước)**

List `docs/designs/{feature}/` → đọc lần lượt từng file. Với mỗi item tìm thấy trong docs, ghi thành dòng trong bảng map:

| Docs item | Loại | Tìm trong gen file |
|-----------|------|-------------------|
| Flow: "User mở panel..." | flow | flow.md — Flows chính |
| Edge: "Không có data" | edge | scenarios.yaml S-10.. |
| Constraint: "max 20 items" | constraint | data.yaml — constraints |
| Protocol: cmd_id 6001 INFO | protocol | protocol.yaml |
| UI: "full-screen, slide phải" | node | nodes.md — Scene tree |

**Bước 3b — Mở từng gen file, tìm item đó**

Với mỗi dòng trong bảng: mở file gen tương ứng, xác nhận item có mặt. Đánh dấu ✓ hoặc ✗ MISSING.

Không đọc gen file theo chiều "từ đầu đến cuối" — chỉ tìm đúng item cần verify.

**Bước 3c — Nếu có MISSING**

Tự sửa gen file ngay. Sau đó verify lại đúng item đó (không review lại toàn bộ).

**Nếu dùng split, kiểm tra thêm:**
- `index.md` list đúng và đủ tất cả files đã gen chưa?
- Dependencies giữa các `flow-*.md` được ghi trong `index.md` chưa?
- Scenario ID không bị chồng nhau giữa các file split chưa?
- TBD còn lại trong file con có được tổng hợp vào `index.md` section TBD chưa?

Ghi kết quả bảng map vào `specs/{feature}/design/review.md` theo template:
[references/design/templates/review.md](../../references/design/templates/review.md)

Chỉ cập nhật checklist khi bảng map không còn ✗ MISSING.

Cập nhật checklist:
```yaml
design.gen:    done
design.review: done
```

## Bước 4 — Chạy grader script

```bash
bash <plugin-dir>/scripts/design-grader.sh <project-root> {feature}
```

Nếu FAIL → đọc issues, tự sửa → chạy lại. Không báo xong khi script còn exit 1.

Cập nhật checklist: `design.grader: done`

## Bước 5 — Tạo handoff

Tạo `specs/{feature}/handoff/design-to-code.yml`:
- Flat layout → dùng [templates/handoff-design-to-code.flat.yml](../../references/design/templates/handoff-design-to-code.flat.yml)
- Split layout → dùng [templates/handoff-design-to-code.split.yml](../../references/design/templates/handoff-design-to-code.split.yml)

Trả kết quả về cho `design` orchestrator.

---

## Tham khảo

- [references/design/templates/](../../references/design/templates/) — Templates chuẩn cho tất cả output files (nodes, flow, data, protocol, scenarios, review, handoff).
- [references/design/large-feature-split.md](../../references/design/large-feature-split.md) — Quy tắc quyết định flat/split, ngưỡng tiêu chí, cấu trúc thư mục, cách đặt tên và đánh số scenario.
- [references/examples/design-gen-large.md](../../references/examples/design-gen-large.md) — Ví dụ đầy đủ feature "shop" dùng split: index.md, nodes/, flow/, scenarios/ với 3 file.
