# Rule: Lint — P6 Anti-Pattern Checklist

## Mức độ

- **FAIL** = Crash/runtime error — PHẢI fix trước khi done
- **WARN** = Style/correctness issue — ghi REVIEW, fix Wave 5

---

## FAIL rules (crash)

| # | Pattern | Grep command | Fix |
|---|---|---|---|
| F1 | `get_tree().create_tween()` | `grep -n "get_tree()\.create_tween"` | → `create_tween()` |
| F2 | Hardcoded float duration | `grep -nE "tween_property.*\b0\.[0-9]+\b"` | → `AnimStyle.*` constant |
| F3 | Missing `class_name` | Check file header | Add `class_name Foo` |
| F4 | `get_node()` in `_ready()` | `grep -n "get_node\(\)" \| grep -v "@onready"` | → `@onready var` |
| F5 | `await` inside `_process` | `grep -n "await"` + check function context | Refactor to signal/state |
| F6 | `cc.` reference leftover | `grep -n "cc\."` | Port hoặc stub |
| F7 | `this._super` leftover | `grep -n "_super"` | → `super()` |
| F8 | `require(` leftover | `grep -n "require("` | → `preload()` hoặc `class_name` |
| F9 | Untyped var | `grep -nE "^var [a-z_]+ ="` (no type) | Add `: Type` |
| F10 | `pass  # TODO port body` remaining | `grep -n "TODO port body"` | Port missing methods |

## WARN rules (style)

| # | Pattern | Note |
|---|---|---|
| W1 | Y-flip not verified | `grep -n "# REVIEW: Y-flip"` — list for user |
| W2 | `opacity / 255` inline | Should use helper `_alpha(opacity)` |
| W3 | Hardcode node path string | `grep -n '"../'` — should use `@export` |
| W4 | Missing `# COCOS-REF:` on method | Every ported method needs ref |
| W5 | `print("test` or `print("debug` | Leftover debug print |
| W6 | `# DEPENDS:` stub not resolved | List unresolved deps |
| W7 | `modulate.a = 1` not `255` | Verify 0–1 range |
| W8 | Rotation not converted | `grep -n "rotation_degrees"` — verify deg vs rad source |

## P6 Lint checklist (run per file)

Dùng **Grep tool** (KHÔNG dùng bash grep). Chạy từng check theo thứ tự:

| Check | Grep pattern | path |
|---|---|---|
| F1 | `get_tree\(\)\.create_tween` | target .gd file |
| F2 | `tween_property\(.*,\s*[0-9]+\.[0-9]+` | target .gd file |
| F6 | `cc\.` | target .gd file |
| F7 | `_super` | target .gd file |
| F8 | `require\(` | target .gd file |
| F10 | `TODO port body` | target .gd file |
| W1 | `# REVIEW:` | target .gd file |
| W6 | `# DEPENDS:` | target .gd file |

Output format sau mỗi check:
```
=== F1: get_tree().create_tween ===
[hits hoặc "PASS — 0 hits"]
```

## Pass criteria

- **0 F* hits** → PASS (có thể mark DONE)
- **Any F* hit** → FAIL (phải fix)
- **W* hits** → list report cho user, không block DONE
