---
name: zgodot-code-impl
description: Implement GDScript theo plan. Đọc specs/{feature}/code/plan.md → viết code vào client/modules/{feature}/. Thường được gọi bởi agent zgodot:code sau `zgodot-code-plan`.
user-invocable: false
---

# zgodot-code-impl

Mục tiêu: implement từng task trong plan theo thứ tự, validate qua MCP sau mỗi file, đảm bảo 0 errors trước khi báo done.

Không tương tác với user trong quá trình chạy — nếu gặp dependency ngoài spec thì dừng hỏi.

## Bước 1 — Đọc docs rules & rubrics

Nếu được gọi qua `zgodot:code` (trường hợp thông thường), orchestrator đã đọc các file này — **dùng context sẵn có, không đọc lại**.

Chỉ đọc lại nếu được gọi trực tiếp (không qua `zgodot:code`):
```
List docs/rules/   → đọc từng file có tên chứa "code"
List docs/rubrics/ → đọc từng file có tên chứa "code"
```

## Bước 2 — Load context (một lần, trước khi bắt đầu)

```
specs/{feature}/code/plan.md         → task list, thứ tự, files cần tạo
specs/{feature}/code/spec.md         → classes, API, protocol mapping
specs/{feature}/design/flow.md       → state machine chi tiết
specs/{feature}/design/data.yaml     → types, constraints
specs/{feature}/design/protocol.yaml → server events và handlers
specs/{feature}/checklist.yml        → verify code.plan: done
```

Nếu `code.plan` chưa `done` → dừng, báo orchestrator chạy `zgodot-code-plan` trước.

**Sau bước này không đọc lại toàn bộ design/spec.** Nếu cần tra cứu trong lúc impl, đọc đúng file cụ thể, không đọc lại hết.

## Bước 3 — Implement từng task

Lặp qua từng task trong plan.md theo thứ tự. Với **mỗi task**:

### 3a — Chuẩn bị: lấy node names từ scene (nếu cần)

Nếu task liên quan đến UI / node binding:
```
scene_get_tree {scene_path}
```
Dùng node names thực tế từ MCP — không đoán. Nếu scene chưa tồn tại → bỏ qua, ghi `# TODO: bind sau khi scene tạo xong`.

### 3b — Viết code

Public API (method, signal, class) phải match đúng `spec.md` — không thêm ngoài spec. Private helper bên trong implementation chỉ OK khi: logic đó được gọi ≥ 2 lần trong cùng file **và** không cần export ra ngoài module. Nếu không đủ cả hai điều kiện → inline, không tạo helper riêng.

Chọn cách viết theo mức độ tự tin:

**Tự tin (code đơn giản, structure rõ)** → Write file trực tiếp — nhanh hơn, không overhead:
- `.gd`: Write tool với đường dẫn tuyệt đối
- `.tscn`: Write tool — chú ý format đúng GodotScene header và uid

**Không chắc (logic phức tạp, cần editor parse)** → dùng MCP:
```
script_create {path} {content}   → tạo .gd mới qua editor
script_edit   {path} {content}   → sửa .gd có sẵn qua editor
```

MCP chậm hơn nhưng editor validate ngay khi write, bắt lỗi encoding/UID sớm hơn.

### 3c — Validate ngay sau khi viết

```
script_validate {path}
```

- **Pass** → đánh dấu `[x]` task trong plan.md, tiếp tục task tiếp theo.
- **Fail** → đọc error, sửa ngay trong cùng vòng lặp, validate lại. **Không chuyển sang task mới khi còn syntax error.**

### 3d — Reload & check errors sau mỗi 3 tasks

```
editor_clear_output
editor_reload_project
editor_get_errors
```

Nếu có error mới → fix ngay trước khi tiếp tục. Không để errors tích lũy.

---

**Self-check trước khi validate mỗi file:**
- Type hints đầy đủ trên var, param, return?
- Null check trước khi access node/resource?
- Không hardcode string/number — dùng const?
- Signals thay vì direct method calls giữa nodes?
- Có class/method nào trong file này không có trong spec.md? → Giải thích lý do hoặc xóa.

---

Nếu gặp dependency ngoài spec (class/module chưa tồn tại) → **dừng ngay, hỏi user** trước khi tiếp tục.

Ví dụ impl đầy đủ (wallet.gd, wallet_ui.gd, wallet_data.gd):
[references/examples/code-example.md](../../references/examples/code-example.md)

## Bước 4 — Reload cuối & verify 0 errors

Sau khi tất cả tasks xong:

```
editor_clear_output
editor_reload_project
editor_get_errors
```

Chỉ tiếp tục khi không còn error nào liên quan đến `{feature}`. Warnings không chặn.

Nếu còn error → fix file đó, `script_validate`, reload lại.

## Bước 5 — Update checklist

```yaml
code.impl: done
```

Báo về orchestrator: "`zgodot-code-impl` done, N tasks, 0 errors → sẵn sàng chạy `zgodot-code-tdd`"
