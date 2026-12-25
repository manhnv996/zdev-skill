# Template: P7 Port Done Report

> Điền sau khi hoàn thành port + lint pass.

---

## Port DONE — {FileName}.js → {file_name}.gd

- **Source:** `client-cocos/src/{module}/{FileName}.js` ({N} LOC)
- **Target:** `client/src/{module}/{file_name}.gd` ({M} LOC)
- **Wave:** {1/2/3/4/5}
- **Classes:** {N} ({list class names})
- **Methods:** {N} ported, {M} skipped (list skipped + reason)

## Lint P6 Result

| Check | Result |
|---|---|
| F1 get_tree().create_tween | {PASS / FAIL: N hits} |
| F2 Hardcoded duration | {PASS / FAIL} |
| F3 Missing class_name | {PASS / FAIL} |
| F4 get_node() in _ready | {PASS / FAIL} |
| F5 await in _process | {PASS / FAIL} |
| F6 cc. leftover | {PASS / FAIL} |
| F7 _super leftover | {PASS / FAIL} |
| F8 require( leftover | {PASS / FAIL} |
| F9 Untyped var | {PASS / FAIL} |
| F10 TODO port body remaining | {PASS / FAIL} |
| **Overall** | **{PASS / FAIL}** |

## REVIEW Flags (cần user confirm)

| Flag | Line | Description |
|---|---|---|
| Y-flip | L{n} | {description — cần verify position conversion} |
| async | L{n} | {description — setTimeout converted, check behavior} |
| global state | L{n} | {description — gv.xxx cần confirm autoload path} |
| logic | L{n} | {description — logic phức tạp, cần verify} |

## DEPENDS (unresolved stubs)

| Dependency | Status | Note |
|---|---|---|
| {ClassName} | {DONE/WIP/TODO} | {stub at L{n}} |

## Script Validate

```
{PASS / FAIL — paste error nếu fail}
```

## Tracker Updated

`specs/port/per-file-status.md` → `{FileName}.js: WIP → DONE`

## Next Step

- [ ] Viết showcase: `client/src/{module}/{file_name}.showcase.gd`
- [ ] Test cases: `_test_lifecycle()`, `_test_{main_method}()`
- [ ] Resolve {N} REVIEW flags (Wave 5)
