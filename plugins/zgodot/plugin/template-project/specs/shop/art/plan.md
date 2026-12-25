# ShopPanel — Art Plan

## Tasks (theo thứ tự)

- [ ] 1. Chuẩn bị assets: verify đủ states, rename đúng convention, copy vào `client/assets/shop/`
- [ ] 2. Setup root scene: ShopPanel Control, anchor full rect, BgDim ColorRect
- [ ] 3. PanelBody: NinePatchRect với panel_shop_body.png, đo patch margins
- [ ] 4. Header: LblTitle (font merchant_bold, #ffd700), LblGold, BtnClose (3 texture states)
- [ ] 5. TabBar: TabContainer với 3 tabs, custom StyleBox wooden tab
- [ ] 6. ScrollContainer + ItemGrid: GridContainer columns=3, separation=8
- [ ] 7. ShopItemCard scene riêng: icon 64x64, tên 2 dòng, giá, owned badge
- [ ] 8. Footer: HBoxContainer, LblSelectedName, LblSelectedPrice, BtnBuy (3 states + disabled)
- [ ] 9. State nodes: Spinner (AnimatedSprite2D rotate), EmptyState, ErrorPanel — setup visibility
- [ ] 10. Wire signals → visual: `_update_visibility()`, `_on_item_purchased()`, gold flash
- [ ] 11. Showcase scene: `ShowcaseShop.tscn` — toolbar buttons trigger từng state

## Node chi tiết

| Node | Type | Parent | Texture | Ghi chú |
|------|------|--------|---------|---------|
| ShopPanel | Control | — | — | anchor full rect |
| BgDim | ColorRect | ShopPanel | — | color #00000088, full rect |
| PanelBody | NinePatchRect | ShopPanel | panel_shop_body.png | patch: 24px all sides |
| LblTitle | Label | Header | — | "Cửa hàng", color #ffd700 |
| LblGold | Label | Header/HBox | — | "🪙 0", color #ffd700 |
| BtnClose | TextureButton | Header/HBox | btn_close_*.png | 3 states |
| TabBar | TabContainer | VBoxContainer | — | custom StyleBox |
| ScrollContainer | ScrollContainer | VBoxContainer | — | clip_contents: true |
| ItemGrid | GridContainer | ScrollContainer | — | columns: 3, sep: 8 |
| LblSelectedName | Label | Footer | — | color #f5deb3 |
| LblSelectedPrice | Label | Footer | — | color #ffd700 |
| BtnBuy | Button | Footer | btn_buy_*.png | 3 states + disabled |
| Spinner | AnimatedSprite2D | ShopPanel | spinner_shop.png | visible: LOADING |
| ImgEmpty | TextureRect | EmptyState | empty_shop.png | 128x128 |
| LblEmptyMsg | Label | EmptyState | — | color #c8a46e |
| LblErrorMsg | Label | ErrorPanel | — | color #ff6b6b |
| BtnRetry | Button | ErrorPanel | — | "Thử lại" |

## Asset checklist

| File | Convention name | State | Status |
|------|----------------|-------|--------|
| panel_shop_body.png | panel_shop_body.png | — | pending |
| btn_close_normal.png | btn_close_normal.png | normal | pending |
| btn_close_pressed.png | btn_close_pressed.png | pressed | pending |
| btn_close_hover.png | btn_close_hover.png | hover | pending |
| btn_buy_normal.png | btn_buy_normal.png | normal | pending |
| btn_buy_pressed.png | btn_buy_pressed.png | pressed | pending |
| btn_buy_disabled.png | btn_buy_disabled.png | disabled | pending |
| item_card_normal.png | item_card_normal.png | normal | pending |
| item_card_selected.png | item_card_selected.png | selected | pending |
| item_card_owned.png | item_card_owned.png | owned | pending |
| tab_weapons.png | tab_weapons.png | — | pending |
| tab_armor.png | tab_armor.png | — | pending |
| tab_potions.png | tab_potions.png | — | pending |
| empty_shop.png | empty_shop.png | — | pending |
| owned_badge.png | owned_badge.png | — | pending |
| spinner_shop.png | spinner_shop.png | animated | pending |

## Test checklist (cho art-showcase)

- [ ] State IDLE: ItemGrid visible, Footer visible, không có Spinner/EmptyState/ErrorPanel
- [ ] State LOADING: Spinner visible và quay, body content ẩn
- [ ] State EMPTY: EmptyState visible với illustration và text, không có ItemGrid
- [ ] State ERROR: ErrorPanel visible với thông báo lỗi và BtnRetry
- [ ] State CONFIRMING: dim overlay trên PanelBody, dialog hiện rõ
- [ ] State SUCCESS: gold flash animation chạy, owned badge xuất hiện
- [ ] BtnClose: normal/hover/pressed textures đều đúng
- [ ] BtnBuy: normal/pressed/disabled textures đều đúng
- [ ] BtnBuy pulse animation khi enabled
- [ ] ShopItemCard: normal/selected/owned states rõ ràng
- [ ] Tab switch: slide transition mượt
- [ ] Scroll: ItemGrid scroll được khi có 12 items
