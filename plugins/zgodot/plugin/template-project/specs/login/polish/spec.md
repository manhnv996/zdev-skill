# Login — Polish Spec

## Protocol hooks

| Event | Trigger | Polish cần |
|-------|---------|-----------|
| `login_request` gửi | Client → Server (BtnLogin pressed) | Button press anim (scale 0.95) + state LOADING bắt đầu |
| `login_success` nhận | Server → Client | sfx_login_success + flash green + close animation |
| `login_failed` nhận | Server → Client | sfx_login_failed + LblError shake + hiện error text |
| State → LOADING | Internal | Spinner fade in 0.15s, Body dim |
| State → IDLE | Internal | Spinner fade out, Body restore, update BtnLogin |
| State → ERROR | Internal | LblError fade in + shake ±3px horizontal |
| State → SUCCESS | Internal | Green flash tween → close animation |

## Polish items

### Animations

- [ ] Panel open: scale 0.9→1 + modulate.a 0→1, 0.3s TRANS_BACK EASE_OUT
- [ ] Panel close: modulate.a 1→0, 0.2s TRANS_SINE EASE_IN → queue_free
- [ ] BtnLogin press: scale 1→0.95→1, 0.05s per step (TRANS_SINE EASE_IN_OUT)
- [ ] BtnClose press: scale 1→0.9→1, 0.05s per step
- [ ] Error shake: LblError vị trí ±3px horizontal, 3 cycles, 0.3s tổng (TRANS_SINE)
- [ ] Success flash: modulate tint xanh lá 0.15s → rồi fade out + close
- [ ] Spinner appear: modulate.a 0→1, 0.15s khi vào LOADING
- [ ] Spinner disappear: modulate.a 1→0, 0.1s khi rời LOADING

### Audio

- [ ] BtnLogin pressed: `sfx_tap.ogg` — bus: SFX
- [ ] BtnClose pressed: `sfx_tap.ogg` — bus: SFX
- [ ] Server login_success: `sfx_login_success.ogg` — bus: SFX
- [ ] Server login_failed: `sfx_login_failed.ogg` — bus: SFX
- [ ] Panel open: `sfx_panel_open.ogg` — bus: SFX

### Visual feedback

- [ ] BtnLogin disabled: opacity 0.5, cursor thay đổi (không pointer)
- [ ] InputUsername/InputPassword focus: border sáng lên (accent color #e94560)
- [ ] LblError hiện tức thì (không fade) nhưng text rõ ràng với màu #e94560
- [ ] Spinner xoay liên tục không nhấp nháy khi loop

## Testcases

| ID | Testcase | Verify |
|----|---------|--------|
| P-01 | Panel open animation | scale 0.9→1 + modulate.a 0→1, ~0.3s, TRANS_BACK EASE_OUT |
| P-02 | Panel close animation | modulate.a 1→0, ~0.2s, queue_free sau tween |
| P-03 | BtnLogin press feedback | scale 1→0.95→1 visible, sfx_tap plays |
| P-04 | BtnClose press feedback | scale 1→0.9→1 visible, sfx_tap plays |
| P-05 | Server login_success | sfx_login_success plays + green flash + close animation |
| P-06 | Server login_failed | sfx_login_failed plays + LblError hiện + shake animation |
| P-07 | State LOADING | Spinner fade in, Body dim, BtnLogin disabled |
| P-08 | State IDLE sau LOADING | Spinner fade out, Body restore |
| P-09 | BtnLogin disabled state | opacity 0.5, sfx không play khi click |
| P-10 | Full flow: open→login→success→close | animations không overlap, audio không bị cut |
