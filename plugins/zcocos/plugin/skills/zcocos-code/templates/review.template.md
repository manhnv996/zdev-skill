# {Feature} — Code Review

## Status

- **Tầng 1 — Spec compliance:** PASS / NEEDS REVISION
- **Tầng 2 — Code quality:** PASS / NEEDS REVISION / skipped (Tầng 1 chưa pass)
- **Overall:** PASS / NEEDS REVISION

<!-- Tầng 1 phải PASS thì Tầng 2 mới chạy. Overall PASS = cả 2 tầng PASS + mọi file tick ✓.
     Tầng 1 fail = sai/thiếu/thừa so spec → ưu tiên fix trước, Tầng 2 bị skip. -->

## Files reviewed

<!-- Liệt kê TOÀN BỘ files trong client/modules/{feature}/ và client/tests/{feature}/
     Mỗi file phải tick ✓ sau khi review. Không được bỏ file nào. -->

| File | Lines | Status |
|------|-------|--------|
| `client/modules/{feature}/{feature}.gd` | N | ✓ reviewed |
| `client/modules/{feature}/{feature}_ui.gd` | N | ✓ reviewed |
| `client/modules/{feature}/{feature}_data.gd` | N | ✓ trivial — no issues |
| `client/tests/{feature}/unit/test_{feature}.gd` | N | ✓ reviewed |

## Critical
<!-- issue phải fix trước khi pipeline tiếp tục — không tự sửa, báo orchestrator -->
<!-- Format: [file:line] mô tả → hướng fix gợi ý -->
- (none)

## Warning
<!-- nên fix, không chặn pipeline -->
- (none)

## Suggestion
<!-- optional, ghi chú cho lần sau -->
- (none)

## Checklist tổng hợp

### Tầng 1 — Spec compliance (gate)

| Item | Status |
|------|--------|
| State transitions đúng với flows.yaml | ✓ / ✗ |
| Tất cả protocol handlers đủ | ✓ / ✗ |
| Từng error_code xử lý riêng | ✓ / ✗ |
| Signals đúng payload type | ✓ / ✗ |
| Native* mỗi bridge có impl, đúng loại (plugin vs HTTP), emit đủ locked signal, stub đúng reason | ✓ / ✗ / n/a |
| cross_module_signals / cross_feature_calls wire đúng | ✓ / ✗ / n/a |
| Wiring*: mỗi `connections[]` được connect; mỗi `lifecycle[]` có caller | ✓ / ✗ / n/a |
| Wiring*: **không orphan public method** (method nào cũng có caller hoặc trong deferred) | ✓ / ✗ / n/a |
| **Over-build: không class/method/signal/CMD nào ngoài spec+design** | ✓ / ✗ |
| Required coverage tồn tại (mọi UC main_flow+alt_flow có test theo gdd_ref; network NET-late/NET-dup/NET-err-*; native bridge success+failure; wiring integration smoke) | ✓ / ✗ |
| Mockup* .tscn tồn tại per surface với node tương tác đúng tên `elements[]` + layout phỏng đoán (render được, không stack 0,0; KHÔNG cần 1:1) | ✓ / ✗ / n/a |
| Reactions*: mỗi reaction có handler (emit→wire, listen→connect event-bus, **recv:CMD→hook response dispatch theo `case`**, to_state→state machine, local→impl, animate→TODO effect, navigate→scene transition (headless-guarded), sfx→TODO effect) | ✓ / ✗ / n/a |

### Tầng 2 — Code quality (chỉ khi Tầng 1 PASS)

| Item | Status |
|------|--------|
| Type hints đầy đủ | ✓ / ✗ |
| Naming convention đúng | ✓ / ✗ |
| Không hardcode | ✓ / ✗ |
| UI controller headless-safe (has_node guard, KHÔNG @onready hard-bind mockup) / null checks | ✓ / ✗ |
| Test assert behavior, không chỉ "không crash" | ✓ / ✗ |
| Assert hành vi module, không assert mock; mock đủ field; chỉ mock boundary; không method test-only | ✓ / ✗ |
| Không loop nặng trong _process | ✓ / ✗ |
| Resource load đúng chỗ | ✓ / ✗ |

<!-- Native*: chỉ áp dụng nếu bridges: non-empty; feature thuần GDScript/network → n/a.
     Wiring*: chỉ áp dụng nếu wiring.yaml tồn tại → n/a nếu không có.
     Mockup*: chỉ áp dụng nếu ui.yaml có surface non-dropped → n/a nếu không.
     Reactions*: chỉ áp dụng nếu ui.yaml surface non-dropped có reactions[] → n/a nếu không. -->


## Pass condition verdict

- [ ] Không còn Critical issue
- [ ] Tất cả N files đã tick ✓ trong bảng Files reviewed
- [ ] Tất cả UC (main_flow+alt_flow) có test theo gdd_ref (X/X)
- [ ] Tất cả Correctness items ✓
