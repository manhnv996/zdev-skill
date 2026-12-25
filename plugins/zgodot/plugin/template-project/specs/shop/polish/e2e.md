# ShopPanel — E2E Testcases

| ID | Testcase | Steps | Verify |
|----|---------|-------|--------|
| P-01 | Panel open animation | 1. Gọi `show_panel()` | modulate.a: 0→1, scale: 0.85→1, ~0.35s TRANS_BACK EASE_OUT, sfx_panel_open phát |
| P-02 | Panel close animation | 1. Gọi `hide_panel()` | modulate.a: 1→0, scale: 1→0.9, ~0.2s TRANS_SINE EASE_IN, hide() gọi sau khi tween xong |
| P-03 | Item card select animation | 1. Click ShopItemCard bất kỳ | scale: 1→1.08→1, border glow #ffd700 fade in, ~0.15s TRANS_ELASTIC, sfx_tap phát |
| P-04 | BtnBuy press feedback | 1. Enable BtnBuy (item đủ điều kiện) 2. Press BtnBuy | scale: 1→0.93→1, sfx_tap phát, ~0.16s total |
| P-05 | BtnBuy pulse loop | 1. Chọn item đủ điều kiện mua (gold >= price, not owned) | BtnBuy scale: 1→1.03→1 loop mỗi 1.2s, dừng khi disable |
| P-06 | Purchase success flow | 1. Mock `_on_shop_purchase_success({item_id: "sword_01", new_gold: 450, item_data: {...}})` | sfx_purchase_success phát, GPUParticles2D coin shower chạy, LblGold flash #ffd700→#fff→#ffd700 (0.4s), owned badge scale 0→1.2→1 (0.3s) |
| P-07 | Purchase failed toast | 1. Mock `_on_shop_purchase_failed({error_code: "ERR_NOT_ENOUGH_GOLD"})` | sfx_purchase_failed phát, toast slide in từ top (0.2s), hiện 2s, slide out (0.2s) |
| P-08 | Tab switch animation | 1. Click tab "Giáp" khi đang ở tab "Vũ khí" | sfx_tab_switch phát, ItemGrid cũ slide left 20px + fade out (0.2s), ItemGrid mới slide in từ right + fade in (0.2s) |
| P-09 | LOADING state visual | 1. Gọi `_set_state(State.LOADING)` | Spinner fade in 0.15s và bắt đầu quay, ItemGrid + Footer ẩn |
| P-10 | IDLE state visual sau LOADING | 1. Mock `_on_shop_items_loaded({items: [...], current_gold: 500})` | Spinner ẩn, ItemGrid fade in 0.2s, Footer slide up 10px + fade in (0.2s) |
| P-11 | Error shake animation | 1. Gọi `_set_state(State.ERROR)` | ErrorPanel shake: position.x ±5px, 4 cycles, ~0.4s TRANS_SINE, sfx_error phát |
| P-12 | Full purchase flow | 1. `show_panel()` 2. Chờ items load 3. Click item "Kiếm Sắt" 4. Click BtnBuy 5. Confirm "Có" 6. Mock purchase_success 7. `hide_panel()` | Mỗi bước animation chạy đúng, không overlap, không audio glitch, gold cập nhật đúng, panel đóng mượt |
