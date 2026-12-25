# ShopPanel — Polish Spec

## Protocol hooks

| Event | Trigger | Polish cần |
|-------|---------|-----------|
| `shop_load_items` gửi | Client → Server | TabBar tab pulse + Spinner fade in |
| `shop_items_loaded` nhận | Server → Client | ItemGrid slide in từ dưới + fade |
| `shop_purchase` gửi | Client → Server | BtnBuy press scale, Spinner over BtnBuy |
| `shop_purchase_success` nhận | Server → Client | sfx_purchase_success + coin shower + gold flash |
| `shop_purchase_failed` nhận | Server → Client | sfx_purchase_failed + error toast slide in |
| State → LOADING | Internal | Spinner rotate fade in 0.15s |
| State → IDLE | Internal | ItemGrid fade in 0.2s, Footer slide up |
| State → ERROR | Internal | ErrorPanel shake 0.4s + sfx_error |
| State → SUCCESS | Internal | gold flash 0.4s, owned badge scale 0→1 |
| State → CONFIRMING | Internal | PanelBody dim, dialog scale 0.9→1 |
| panel_closed emit | User action | close animation 0.2s → hide |
| tab_changed | User action | slide transition 0.2s + sfx_tab_switch |

## Polish items

### Animations
- [ ] Panel open: scale 0.85→1 + modulate.a 0→1, 0.35s TRANS_BACK EASE_OUT
- [ ] Panel close: modulate.a 1→0 + scale 1→0.9, 0.2s TRANS_SINE EASE_IN → hide()
- [ ] Item card hover: scale 1.0→1.05, border glow fade in, 0.1s TRANS_SINE
- [ ] Item card select: scale 1.0→1.08→1.0, 0.15s TRANS_ELASTIC EASE_OUT
- [ ] BtnBuy enabled pulse: scale 1.0→1.03→1.0, 1.2s loop TRANS_SINE
- [ ] BtnBuy press: scale 1.0→0.93→1.0, 0.08s per step
- [ ] Purchase success coin shower: GPUParticles2D từ item card → LblGold, 1.0s
- [ ] Gold flash: LblGold color #ffd700→#ffffff→#ffd700, 0.4s
- [ ] Owned badge appear: scale 0→1.2→1.0, 0.3s TRANS_BACK
- [ ] Tab switch: ItemGrid slide ±20px + fade, 0.2s TRANS_SINE EASE_IN_OUT
- [ ] Error shake: ErrorPanel position.x ±5px, 4 cycles, 0.4s total TRANS_SINE
- [ ] Confirm dialog open: scale 0.9→1 + fade, 0.2s TRANS_BACK EASE_OUT

### Audio
- [ ] sfx_tap.ogg — BtnClose, BtnBuy press, ShopItemCard tap — bus: SFX
- [ ] sfx_purchase_success.ogg — shop_purchase_success nhận — bus: SFX
- [ ] sfx_purchase_failed.ogg — shop_purchase_failed nhận — bus: SFX
- [ ] sfx_tab_switch.ogg — tab_changed signal — bus: SFX
- [ ] sfx_panel_open.ogg — show_panel() gọi — bus: SFX

### Visual feedback
- [ ] Gold flash animation khi gold_updated emit
- [ ] Owned badge xuất hiện khi item purchased thành công
- [ ] BtnBuy disabled style rõ ràng (grayed out + cursor change)
- [ ] Toast notification slide in từ top khi có error inline (không đủ gold)
- [ ] Item card selected: border highlight vàng #ffd700 rõ ràng
- [ ] Loading shimmer trên item card placeholders (optional, nếu UX yêu cầu)
- [ ] Coin counter increment animation khi gold giảm (số đếm ngược)

## Testcases

| ID | Testcase | Verify |
|----|---------|--------|
| P-01 | Panel open animation | scale 0.85→1, modulate.a 0→1, ~0.35s, TRANS_BACK |
| P-02 | Panel close animation | modulate.a 1→0, scale 1→0.9, ~0.2s, hide() sau tween |
| P-03 | Item card select | scale flash 1→1.08→1, border glow vàng, ~0.15s |
| P-04 | BtnBuy press | scale 1→0.93→1, sfx_tap plays, ~0.16s |
| P-05 | BtnBuy pulse khi enabled | scale 1→1.03→1 loop, dừng khi disabled |
| P-06 | Purchase success | sfx_purchase_success, coin shower, gold flash #ffd700→#fff→#ffd700 |
| P-07 | Purchase failed toast | sfx_purchase_failed, toast slide in từ top, 2s rồi slide out |
| P-08 | Tab switch | sfx_tab_switch, ItemGrid slide ±20px + fade, ~0.2s |
| P-09 | State LOADING | Spinner fade in, ItemGrid ẩn mượt |
| P-10 | State IDLE sau loading | ItemGrid fade in 0.2s, Footer slide up |
| P-11 | Error shake | ErrorPanel ±5px shake 4 cycles, ~0.4s |
| P-12 | Full flow: open → chọn item → mua → đóng | animations không overlap, không audio glitch |
