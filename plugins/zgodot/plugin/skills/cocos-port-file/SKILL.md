---
name: cocos-port-file
description: Port đúng 1 file Cocos2d-JSB v3.x (.js) sang Godot GDScript (.gd). Strict 1:1 mirror path, không sửa cấu trúc, không split, không refactor. Dùng khi user nói "port file X", "convert file Y Cocos sang Godot". Khác với cocos-port-file: KHÔNG có pipeline P1-P7, KHÔNG dừng hỏi, chạy thẳng đến xong.
user-invocable: false

---

# cocos-port-file

> Port 1 file .js → 1 file .gd. Thẳng. Không hỏi. Không sửa cấu trúc.

## B0 — Project Root Discovery (PHẢI làm trước B1)

Trước khi làm bất cứ gì, xác định `COCOS_ROOT` và `GODOT_ROOT`:

```
1. Glob "client-cocos/src/**/*.js" trong CWD
   - Tìm thấy → COCOS_ROOT = CWD, GODOT_ROOT = CWD/client
   - Không thấy → chuyển sang bước 2

2. Hỏi user:
   "Không tìm thấy client-cocos/ trong project hiện tại.
    - Đường dẫn tới Cocos2d-JSB project là gì? (ví dụ: /path/to/game-client-1-1)
    - Đường dẫn tới Godot project là gì? (ví dụ: /path/to/godot-client)"

3. Dùng path user cung cấp cho tất cả bước sau.
   - COCOS_ROOT/client-cocos/src/... thay vì client-cocos/src/...
   - GODOT_ROOT/client/src/... thay vì client/src/...
```

**Lưu COCOS_ROOT và GODOT_ROOT** vào context — dùng nhất quán trong toàn bộ session.

## Nguyên tắc CỨNG

| Rule | Chi tiết |
|------|---------|
| **1:1 path** | `client-cocos/src/foo/Bar.js` → `client/src/foo/bar.gd` — KHÔNG tự đặt path khác |
| **1:1 structure** | Giữ nguyên thứ tự class, method, section — KHÔNG đảo, KHÔNG gộp |
| **1 file in → 1 file out** | KHÔNG split dù file >300 lines |
| **Không refactor** | Chỉ convert syntax. Issue → ghi `# REVIEW:`, bỏ qua |
| **Không stub function** | Port đầy đủ body. Gọi thẳng mọi class/dep — xem như tất cả đã tồn tại |
| **Không hỏi giữa chừng** | Chạy thẳng từ đầu đến cuối |

## Bước thực hiện (chạy thẳng, không dừng)

### B1 — Đọc reference (bắt buộc, không skip)

```
Read .claude/skills/cocos-port-file/reference/cocos-gotchas.md
Read .claude/skills/cocos-port-file/reference/action-to-tween.md
Read .claude/skills/cocos-port-file/rule/lint-rules.md
```

### B2 — Đọc file gốc toàn bộ

```
Read {cocos_file_path}
```

Đọc hết kể cả file dài. Không skim.

### B3 — Xác định mirror path

```
client-cocos/src/{path}/FooBar.js  →  client/src/{path}/foo_bar.gd
```

Rules:
- `PascalCase.js` → `snake_case.gd`
- Folder phải tồn tại → tạo nếu chưa có
- KHÔNG dùng path khác dù tưởng hợp lý hơn

### B4 — Viết file .gd

Header bắt buộc:
```gdscript
# COCOS-REF: client-cocos/src/{path}/FooBar.js
# Port: {date} by cocos-port-file skill

class_name FooBar
extends {BaseClass}
```

Sections theo thứ tự gốc:
```gdscript
# ============ CONST ============
# ============ SIGNALS ============  
# ============ MEMBERS ============
# ============ LIFECYCLE ============
# ============ PUBLIC ============
# ============ PRIVATE ============
```

Mỗi method:
```gdscript
func foo_bar(param: Type) -> ReturnType:  # COCOS-REF: L{line} fooBar()
    # body đầy đủ
```

Rules convert:
- `camelCase` → `snake_case` (biến, method, signal)
- `this.xxx` → `self.xxx` hoặc bỏ `self.`
- `cc.sequence(...)` → xem `reference/action-to-tween.md`
- `setTimeout(fn, ms)` → `get_tree().create_timer(ms/1000.0).timeout.connect(fn)`
- `eventManager.emit(...)` → signal hoặc EventBus (tùy đã port chưa)
- `console.log(...)` → `print("[ClassName] ...")`
- Typed: `var x: int = 0` — KHÔNG `var x = 0`
- `@onready` cho node refs — KHÔNG `get_node()` trong `_ready()`

### B6 — Lint check

Chạy theo `rule/lint-rules.md` — dùng Grep tool (không bash grep):

| Check | Pattern |
|-------|---------|
| F1 | `get_tree\(\)\.create_tween` |
| F2 | `tween_property\(.*,\s*[0-9]+\.[0-9]+` |
| F6 | `cc\.` |
| F7 | `_super` |
| F8 | `require\(` |
| F9 | `^var [a-z_]+ =` (untyped) |
| F10 | `TODO port body` |

FAIL hit → fix ngay. WARN hit → ghi report, tiếp tục.

### B7 — Done report

```
✅ PORT DONE: {source_path} → {target_path}
LOC: {n} lines
Lint: PASS / FAIL [list F* hits nếu có]

REVIEW (cần xem lại):
- L{line} {method}(): {lý do không map được}
- ...
[Bỏ section này nếu không có gì cần review]
```

---

## Những gì KHÔNG làm (cấm tuyệt đối)

```
❌ Split file thành nhiều .gd
❌ Đổi tên class sang Godot idiom
❌ Extract helper class
❌ Đổi thuật toán/logic
❌ Thêm error handling không có trong gốc
❌ Dùng AppConfig / autoload alias / static var pattern trừ khi user chỉ định
❌ Stub toàn bộ function body với push_warning
❌ Để pass  # TODO port body
❌ Tự đặt path file theo "logic" — PHẢI mirror
❌ Dừng hỏi user giữa chừng (trừ khi cần input thực sự không thể đoán)
```

## Khi gặp vấn đề

| Tình huống | Xử lý |
|-----------|-------|
| File gốc >500 LOC | Vẫn port 1 file, không split |
| Dep không tìm được path | `grep -r "ClassName" client-cocos/src/ -l` để tìm |
| Logic Cocos không map được | Best-effort port, ghi vào **REVIEW list cuối B7** — không inline comment |
| cc.action phức tạp | Xem `reference/action-to-tween.md` |
| Y-axis flip nghi ngờ | Ghi `# REVIEW: Y-flip` |

## Reference files (từ cocos-port-file skill)

Tìm reference files trong plugin directory (không phải project CWD):
```
{plugin_dir}/cocos-port-file/reference/cocos-gotchas.md
{plugin_dir}/cocos-port-file/reference/action-to-tween.md
{plugin_dir}/cocos-port-file/rule/lint-rules.md
{plugin_dir}/cocos-port-file/rule/no-refactor-during-port.md
```

Trong Claude Code: skill files nằm tại `~/.claude/skills/` hoặc `.claude/skills/` của plugin project — KHÔNG phải `.claude/skills/` của project đang port.
