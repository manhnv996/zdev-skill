# /help

In ra hướng dẫn sử dụng plugin zgodot: danh sách commands, agents, và workflow.

## Hành động

Hiển thị nội dung sau cho user:

---

## zgodot — Hướng dẫn sử dụng

Plugin hỗ trợ phát triển game Godot theo pipeline: **Design → Code → Art → Polish → Review → Bugs**

---

### Cài đặt / Nâng cấp / Gỡ bỏ

Xem hướng dẫn đầy đủ (cài đặt, đổi provider, cấu hình settings.json):  
→ Đọc file `{plugin_dir}/references/install.md`

Tóm tắt nhanh:

```bash
# Cài đặt
claude plugin install https://gitlab.zingplay.com/gd/claude-plugin.git#main

# Nâng cấp
claude plugin update https://gitlab.zingplay.com/gd/claude-plugin.git#main

# Gỡ bỏ
claude plugin remove zgodot
```

Sau khi cài, cấu hình `~/.claude/settings.json` với API key và provider (Zingplay internal, Ollama, Kimi, hoặc Anthropic official).  
Chi tiết cấu hình từng provider → `{plugin_dir}/references/install.md`

---

### Bước 0 — Setup (lần đầu bắt buộc)

```
/zgodot-setup
```

Đọc codebase → suy ra conventions → ghi `docs/rules/`, `docs/rubrics/`, `docs/designs/architecture.md`.  
Chạy lại bất cứ lúc nào khi đổi naming convention hoặc thêm module mới.

---

### Bước 1 — Design phase

```
/zgodot-design {feature}
```

**Sub-skills chạy theo thứ tự:**

| Sub-skill | Tác dụng | Dừng hỏi user? |
|-----------|---------|----------------|
| `design-clarify` | Hỏi làm rõ yêu cầu, flows, edge cases, constraints | Có — tương tác với user |
| `design-gen` | Tự sinh PDG: nodes, flow, data, scenarios | Không — tự chạy |

**Output:** `specs/{feature}/design/` — nodes / flow / data / scenarios  
**Qua tiếp:** khi grader PASS (không có TBD quan trọng)

> Nếu `docs/designs/{feature}/` đã đủ thông tin → bỏ qua `design-clarify`, gen thẳng.

---

### Bước 2 — Code phase

```
/zgodot-code {feature}
```

**Sub-skills chạy theo thứ tự:**

| Sub-skill | Tác dụng | Dừng hỏi user? |
|-----------|---------|----------------|
| `code-spec` | Sinh technical spec từ design | Không |
| `code-plan` | Lập danh sách tasks + file cần tạo | **Có** — user phải approve plan |
| `code-impl` | Implement toàn bộ code (spawn subagent) | Dừng nếu dependency ngoài spec |
| `code-tdd` | Chạy tests, fix nếu fail (tối đa 3 vòng) | Dừng nếu fail sau 3 vòng |
| `code-testcase` | Ghi test coverage matrix | Không |
| `code-review` | Review code, flag Critical issues | Quay lại impl nếu có Critical |
| `code-grader` | Chấm điểm (tối đa 3 vòng) | Dừng nếu score < 95 sau 3 vòng |

**Output:** `specs/{feature}/code/` + `client/modules/{feature}/` + `client/tests/{feature}/`  
**Qua tiếp:** khi grader **score ≥ 95**, blockers = 0

---

### Bước 2.5 — Showcase (sau mỗi scene/node code xong)

```
/zgodot-showcase {scene}
```

Viết file `.showcase.gd` đúng chuẩn dự án. Skill hỏi loại showcase rồi sinh code:

| Loại | Khi nào dùng | Cách viết |
|------|-------------|-----------|
| **Node-level** | Test visual 1 node riêng lẻ | Gọi method/property trực tiếp |
| **Scene-level** | Test full flow signal chain | Đi qua `GameService.board_xxx.emit(data)` |

**Rules bắt buộc:**
- Không dùng `@onready` trong `.showcase.gd` (dùng refs từ production class)
- `extends` đúng production class, không extends base
- `class_name` theo pattern `{ProductionClass}Showcase`
- Production script không chứa `_test_*` nào
- `ShowcaseOverlay.attach_if_standalone(self)` ở cuối `_ready()` của production script

**Pass threshold: 95/100** — rubric tại `docs/rubrics/showcase.md`

---

### Bước 3 — Art phase

```
/zgodot-art {feature}              → phase 1 (preview) + hỏi trước phase 2
/zgodot-art {feature} --full       → chạy cả phase 1 + 2 liên tiếp
/zgodot-art {feature} --phase2     → bỏ qua phase 1, chạy thẳng phase 2
```

**Sub-skills chạy theo thứ tự:**

| Sub-skill | Tác dụng | Phase |
|-----------|---------|-------|
| `art-importer` | Auto: hỏi path `metadata.jsonl` + `sprites/`, rename, copy PNG → `previews/{feature}/` | Phase 1 — tự động nếu previews chưa có |
| `art-preview` | Copy textures → `client/assets/{feature}/`, gen scene skeleton | Phase 1 |
| `art-explore` | Đọc design docs, xác định art gaps | Phase 1 |
| `art-suggest` | Đề xuất art approach cho user | Phase 1 — **dừng hỏi user** |
| `art-plan` | Lập plan ghép từng scene | Phase 2 |
| `art-impl` | Thực hiện ghép art vào scenes | Phase 2 |
| `art-showcase` | Chụp screenshot / showcase scene | Phase 2 |
| `art-review` | Review visual output | Phase 2 |
| `art-grader` | Chấm điểm art phase | Phase 2 |

**Output:** `specs/{feature}/art/` + `client/assets/{feature}/`  
**Qua tiếp:** khi grader PASS

---

### Bước 4 — Polish phase

```
/zgodot-polish {feature}
```

**Sub-skills chạy theo thứ tự:**

| Sub-skill | Tác dụng |
|-----------|---------|
| `polish-spec` | Xác định animations, audio, visual feedback cần thêm |
| `polish-e2e` | Định nghĩa E2E test scenarios |
| `polish-test` | Chạy E2E tests |
| `polish-review` | Review polish quality |
| `polish-grader` | Chấm điểm, nếu PASS → ghi logchange |

**Output:** `specs/{feature}/polish/` + entry trong `specs/logchange/`  
**Điều kiện:** Art phase phải done trước

---

### Bước 5 — Review

```
/zgodot-review {feature}             → review cả art + code
/zgodot-review {feature} --code      → chỉ review code
/zgodot-review {feature} --art       → chỉ review art
```

Chạy song song 4 reviewers:

```
senior-art  ─┐
senior-dev  ─┤→ lead-art  ─┐
              │             ├→ consolidated report
              └→ lead-dev  ─┘
```

Lead validate output của senior trước khi user thấy report cuối.

---

### Khi gặp bug

```
/zgodot-bugs {feature} "{mô tả bug}"
```

**Pipeline bắt buộc theo thứ tự:**

| Bước | Sub-skill | Tác dụng |
|------|-----------|---------|
| 1 | `bugs-think` | Phân tích root cause, định nghĩa success criteria (≥ 2 criteria) |
| 2 | `bugs-simplicity` | Xác định surgical scope — fix đúng phạm vi, không lan rộng |
| 3 | `bugs-test` | **Viết test TRƯỚC** — test phải FAIL với code hiện tại |
| 4 | `bugs-impl` | Fix bug, chỉ trong scope từ simplicity.md |
| 5 | `bugs-review` | Review fix bằng subagent context sạch |

**HARD GATE:** Nếu test PASS ngay sau bước 3 → bug chưa reproduce được → quay lại `bugs-think`.  
**Bug ID:** `BUG-{YYYYMMDD}-{N}` — output tại `specs/{feature}/bugs/{bug-id}/`

---

### Cocos → Godot port

```
/cocos port-res                          → copy toàn bộ resources (image/audio/font/particle)
/cocos ui {file.json}                    → convert CocosStudio JSON → .tscn
/cocos port-file {path/to/file.js}       → port 1 file JS → GDScript (strict 1:1 path mirror)
/cocos bind {file.gd}                    → bind @export var → @onready $NodePath
/cocos shader {file.fsh}                 → convert GLSL shader → .gdshader
/cocos spine {key}                       → convert Spine animation assets
/cocos spritesheet {file.plist}          → convert .plist + .png → SpriteFrames
/cocos localize                          → convert lang_xx.txt → Godot CSV i18n
```

**Thứ tự port cả project:**
```
1. /cocos port-res     → resources trước
2. /cocos ui           → scenes
3. /cocos port-file    → code từng file
4. /cocos bind         → bind nodes sau khi convert
5. /cocos localize     → i18n cuối cùng
```

---

### Tóm tắt điều kiện pass để qua phase tiếp theo

| Phase | Điều kiện pass |
|-------|---------------|
| Design | Grader PASS (không TBD quan trọng) |
| Code | Score ≥ 95/100, blockers = 0 |
| Showcase | Score ≥ 95/100 (rubric showcase.md) |
| Art | Grader PASS |
| Polish | Grader PASS |

`/zgodot-review` có thể chạy sau **bất kỳ phase nào** đã done.

---

*Chi tiết từng command: `{plugin_dir}/commands/`*  
*Chi tiết từng skill: `{plugin_dir}/skills/`*
