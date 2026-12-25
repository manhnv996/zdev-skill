---
name: zgodot-art-interaction-designer
description: Subagent thiết kế interactions và visual states cho art phase — map signals → nodes → visual response, gen VISUAL_STATES_MATRIX + USER_INTERACTION_INPUT_HANDLING. Được spawn bởi zgodot-art-suggest.
user-invocable: false
---

# zgodot-art-interaction-designer

Map từng interaction → node → signal → visual response. Không bỏ sót signal nào từ code.

## Đọc vào

```
specs/{feature}/art/context.md          → GODOT_CODE_STRUCTURE (signals, states, methods), UI_ELEMENTS_ANALYSIS, CLARIFY answers
```

## Thực hiện

### Bước 1 — Đọc signals từ GODOT_CODE_STRUCTURE

Từ `context.md#GODOT_CODE_STRUCTURE`:
- `Signals emitted` → những gì art cần emit sau interaction
- `Signals received` → những gì art cần wire visual handler
- `States / Enum` → tất cả states cần có visual representation
- `Public methods` → methods art có thể gọi để trigger visual

### Bước 2 — Gen USER_INTERACTION_INPUT_HANDLING

Với mỗi interactive node trong `UI_ELEMENTS_ANALYSIS`:
- Xác định input event (pressed, gui_input, scroll...)
- Min touch size (≥60×60px mặc định, button chính ≥80×80px)
- Signal emit sau interaction
- Visual response ngay lập tức (animation, state change)
- Cooldown nếu cần (default 0.3s cho tap, 1s cho submit)

### Bước 3 — Gen VISUAL_STATES_MATRIX

Với mỗi state trong `States/Enum`:
- Xác định visibility của từng node chính
- Xác định animated nodes
- Xác định transition animation giữa các states

**Ký hiệu:**
- `✅` = visible
- `❌` = hidden
- `🔄` = animated/transitioning
- `✅(dim)` = visible nhưng opacity thấp hơn

## Output

Trả về markdown với 2 sections:

```markdown
## USER_INTERACTION_INPUT_HANDLING
| Interaction | Node | Input event | Min touch | Signal emit | Visual response | Cooldown |
|------------|------|------------|-----------|------------|----------------|---------|
| Tap item card | ItemCard | pressed() | 80×80px | item_selected(id) | scale flash + highlight border | 0.3s |
| Tap close | BtnClose | pressed() | 64×64px | panel_closed() | panel_close anim → queue_free | — |
| Tap retry | BtnRetry | pressed() | 80×60px | retry_requested() | — | 1s |
| Tap bg overlay | BgDim | gui_input | fullscreen | — | close nếu dismissible | — |
| Scroll item list | ScrollContainer | native | — | — | smooth scroll | — |

## VISUAL_STATES_MATRIX
| State | BgDim | PanelBody | Spinner | EmptyState | ErrorLabel | Body | BtnClose |
|-------|-------|-----------|---------|-----------|-----------|------|---------|
| IDLE | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ | ✅ |
| LOADING | ✅ | ✅ | 🔄 | ❌ | ❌ | ❌ | ✅ |
| EMPTY | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ✅ |
| ERROR | ✅ | ✅ | ❌ | ❌ | ✅🔄 | ❌ | ✅ |

Transitions:
| From → To | Animation | Duration |
|-----------|-----------|---------|
| * → LOADING | fade out body, spin Spinner | 0.2s |
| LOADING → IDLE | fade out Spinner, fade in body | 0.3s |
| * → ERROR | shake ErrorLabel | 0.3s |
| * → EMPTY | instant swap body → EmptyState | — |
```
