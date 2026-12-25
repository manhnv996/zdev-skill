---
name: zgodot-art-animation-designer
description: Subagent thiết kế animations cho art phase — đọc context.md, gen ANIMATION_TRACKS + ANIMATION_PROPERTIES_DETAILS + TWEEN_INTERPOLATION. Được spawn bởi zgodot-art-suggest.
user-invocable: false
---

# zgodot-art-animation-designer

Thiết kế đầy đủ animations cho feature. Không bịa easing — phải theo rule trong `art-conventions.md` hoặc dùng default.

## Đọc vào

```
specs/{feature}/art/context.md          → UI_ELEMENTS_ANALYSIS, SCENE_HIERARCHY_CONTEXT, CLARIFY answers
docs/rules/art-conventions.md           → animation rules, easing defaults
```

## Thực hiện

### Bước 1 — Xác định animations cần có

Từ `context.md`:
- Đọc `SCENE_HIERARCHY_CONTEXT` → scene type (popup/fullscreen/overlay) → quyết định open/close animation
- Đọc `UI_ELEMENTS_ANALYSIS` → tìm nodes có states (Spinner, ErrorLabel, EmptyState...) → quyết định state transition animations
- Đọc `CLARIFY` → animation feel user đã confirm (nếu có), fallback về default

**Default animations theo scene type:**

| Scene type | Animations bắt buộc |
|-----------|---------------------|
| popup/overlay | panel_open, panel_close |
| fullscreen | page_enter, page_exit |
| inline panel | slide_in, slide_out |

**Animations từ states:**
- State LOADING → spinner_spin (loop)
- State ERROR → error_shake
- Item selected → item_select_flash
- Bất kỳ state transition nào → fade transition nếu không rõ hơn

### Bước 2 — Gen ANIMATION_TRACKS

Với mỗi animation, ghi đủ: tên, trigger, nodes affected, loop, priority.

### Bước 3 — Gen ANIMATION_PROPERTIES_DETAILS

Với mỗi animation trong ANIMATION_TRACKS, ghi từng track chi tiết (property, from, to, duration). Đủ để impl không cần đoán.

### Bước 4 — Gen TWEEN_INTERPOLATION

Với mỗi animation, chọn TransitionType + EaseType từ `art-conventions.md`. Ghi lý do nếu không dùng default.

**Defaults (theo art-conventions.md):**
- Open/appear: `TRANS_BACK EASE_OUT` (spring feel)
- Close/disappear: `TRANS_SINE EASE_IN`
- Shake/bounce: `TRANS_SINE EASE_IN_OUT`
- Loop/spin: `TRANS_LINEAR EASE_IN_OUT`
- Flash/tap: `TRANS_QUAD EASE_OUT`

## Output

Trả về markdown với 3 sections:

```markdown
## ANIMATION_TRACKS
| Animation name | Trigger | Nodes affected | Loop | Priority |
|---------------|---------|---------------|------|---------|
| panel_open | _show() called | PanelBody, BgDim | no | high |
| panel_close | _hide() called | PanelBody, BgDim | no | high |
| spinner_spin | state=LOADING | Spinner | yes | medium |
| item_select_flash | item tapped | ItemCard | no | low |
| error_shake | state=ERROR | ErrorLabel | no | medium |

## ANIMATION_PROPERTIES_DETAILS

### panel_open
| Track | Property | From | To | Duration |
|-------|---------|------|-----|---------|
| PanelBody | scale:x | 0.85 | 1.0 | 0.25s |
| PanelBody | scale:y | 0.85 | 1.0 | 0.25s |
| PanelBody | modulate:a | 0.0 | 1.0 | 0.25s |
| BgDim | modulate:a | 0.0 | 1.0 | 0.2s |

### panel_close
| Track | Property | From | To | Duration |
|-------|---------|------|-----|---------|
| PanelBody | modulate:a | 1.0 | 0.0 | 0.2s |
| BgDim | modulate:a | 1.0 | 0.0 | 0.18s |

### error_shake
| Track | Property | Keyframes | Duration |
|-------|---------|-----------|---------|
| ErrorLabel | position:x | 0→8→-8→6→-6→0 | 0.3s |

### spinner_spin
| Track | Property | From | To | Duration |
|-------|---------|------|-----|---------|
| Spinner | rotation | 0.0 | 6.283 (2π) | 0.8s (loop) |

### item_select_flash
| Track | Property | Keyframes | Duration |
|-------|---------|-----------|---------|
| ItemCard | scale:x | 1.0→0.95→1.0 | 0.12s |
| ItemCard | scale:y | 1.0→0.95→1.0 | 0.12s |

## TWEEN_INTERPOLATION
| Animation | Node | TransitionType | EaseType | Ghi chú |
|-----------|------|---------------|---------|---------|
| panel_open scale | PanelBody | TRANS_BACK | EASE_OUT | spring nhẹ |
| panel_open fade | PanelBody | TRANS_SINE | EASE_OUT | |
| panel_open bg | BgDim | TRANS_SINE | EASE_OUT | |
| panel_close | PanelBody | TRANS_SINE | EASE_IN | |
| panel_close bg | BgDim | TRANS_SINE | EASE_IN | |
| spinner_spin | Spinner | TRANS_LINEAR | EASE_IN_OUT | rotate loop |
| item_select_flash | ItemCard | TRANS_QUAD | EASE_OUT | |
| error_shake | ErrorLabel | TRANS_SINE | EASE_IN_OUT | |
```
