# {Feature} — Art Plan

## Tasks (theo thứ tự)

- [ ] 1. Chuẩn bị assets: verify đủ states, rename đúng convention
- [ ] 2. Setup root scene: {FeatureName} Control, anchor full rect
- [ ] 3. Background + Panel: BgMain, PanelBody NinePatchRect
- [ ] 4. Header: HBoxContainer, LblTitle, BtnClose (3 texture states)
- [ ] 5. Scroll + Grid: ScrollContainer, ItemGrid (columns=3)
- [ ] 6. Item card template: ItemCard scene riêng, normal + selected state
- [ ] 7. State nodes: Spinner, EmptyState, ErrorLabel — setup visibility
- [ ] 8. Wire signals → visual: _update_visibility(), _on_item_selected()
- [ ] 9. Showcase scene: Showcase{Feature}.tscn

## Node chi tiết

| Node | Type | Parent | Texture | Ghi chú |
|------|------|--------|---------|---------|
| {FeatureName} | Control | — | — | anchor full rect |
| BgMain | TextureRect | root | bg_main.png | expand ignore size |
| PanelBody | NinePatchRect | root | panel_body.png | patch: 20px all sides |
| Header | HBoxContainer | PanelBody | — | |
| LblTitle | Label | Header | — | |
| BtnClose | TextureButton | Header | btn_close_*.png | 3 states |
| ScrollContainer | ScrollContainer | PanelBody | — | |
| ItemGrid | GridContainer | ScrollContainer | — | columns: 3 |
| Spinner | AnimatedSprite2D | root | spinner.png | visible: LOADING |
| EmptyState | VBoxContainer | root | — | visible: EMPTY |
| ErrorLabel | Label | root | — | visible: ERROR |

## Asset checklist

| File | Convention name | State | Status |
|------|----------------|-------|--------|
| bg_main.png | bg_{feature}_main.png | — | pending |
| panel_body.png | panel_{feature}_body.png | — | pending |
| btn_close_normal.png | btn_close_normal.png | normal | pending |
| btn_close_pressed.png | btn_close_pressed.png | pressed | pending |
| btn_close_hover.png | btn_close_hover.png | hover | pending |
| item_card_normal.png | item_card_normal.png | normal | pending |
| item_card_selected.png | item_card_selected.png | selected | pending |
| empty_state.png | empty_state.png | — | pending |
| spinner.png | spinner.png | — | pending |

## Test checklist (cho art-showcase)

- [ ] State IDLE: items visible, no spinner/empty/error
- [ ] State LOADING: spinner visible, body hidden
- [ ] State EMPTY: empty_state visible, no items
- [ ] State ERROR: error_label visible, correct message
- [ ] BtnClose: normal/hover/pressed textures đều đúng
- [ ] ItemCard: selected vs unselected rõ ràng
- [ ] Scroll: list scroll được khi nhiều items
