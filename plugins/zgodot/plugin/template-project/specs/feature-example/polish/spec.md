# {Feature} — Polish Spec

## Protocol hooks

| Event | Trigger | Polish cần |
|-------|---------|-----------|
| {feature}_request gửi | Client → Server | Button press anim + LOADING start |
| {feature}_success nhận | Server → Client | Success sfx + content fade in |
| {feature}_failed nhận | Server → Client | Error shake + error sfx |
| State → LOADING | Internal | Spinner fade in |
| State → IDLE | Internal | Content fade in |
| State → ERROR | Internal | Error shake |

## Polish items

### Animations
- [ ] Panel open: scale 0.9→1 + fade 0→1, 0.3s TRANS_BACK EASE_OUT
- [ ] Panel close: fade 1→0, 0.2s TRANS_SINE EASE_IN → queue_free
- [ ] Button press: scale 1→0.95→1, 0.05s per step
- [ ] Item select: scale 1→1.05→1, 0.1s flash
- [ ] Error shake: ±3px horizontal, 3 cycles, 0.3s total
- [ ] State LOADING: spinner fade in 0.15s
- [ ] State IDLE: body fade in 0.2s

### Audio
- [ ] Button press: sfx_tap.ogg — bus: SFX
- [ ] Server success: sfx_success.ogg — bus: SFX
- [ ] Server error: sfx_error.ogg — bus: SFX
- [ ] Panel open: sfx_panel_open.ogg — bus: SFX

### Visual feedback
- [ ] Item selected: border/glow visible immediately
- [ ] Loading shimmer trên placeholder (nếu có)
- [ ] Retry button appear animation khi error state

## Testcases

| ID | Testcase | Verify |
|----|---------|--------|
| P-01 | Panel open | animation 0.3s, scale+fade đúng |
| P-02 | Panel close | fade out, queue_free sau tween |
| P-03 | Button press | scale feedback visible |
| P-04 | Server success | sfx + content fade in |
| P-05 | Server fail | shake + error sfx |
| P-06 | State LOADING | spinner appear smooth |
| P-07 | State IDLE | body fade in |
| P-08 | Full flow: open→select→close | không glitch, không audio overlap |
