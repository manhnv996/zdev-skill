# Senior Art Review — shop

## Overall: APPROVE

## Score: 86/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Visual fidelity | 26/30 | Theme gold&brown nhất quán, palette #2d1b00/#ffd700 đúng, merchant style rõ |
| Asset completeness | 22/25 | 16 assets cover đủ, tab textures cần verify với designer |
| Polish feel | 22/25 | Coin shower là điểm sáng, BtnBuy pulse tốt, item select TRANS_ELASTIC thú vị |
| Performance & reuse | 16/20 | Object pool chưa implement, preload đủ, NinePatchRect đúng |

## Critical issues

- [ShopItemCard/item_card_selected.png]: Border highlight vàng cần đủ contrast — tối thiểu 3px border với glow effect để dễ phân biệt với normal state trên màn hình nhỏ hoặc độ sáng thấp.
- [Spinner/spinner_shop.png]: Cần confirm xem asset là sprite sheet 8 frames hay single image cho Tween rotate. Nếu Tween rotate thì không cần SpriteFrames resource, nhưng cần đảm bảo origin point là center.

## Warnings

- [TabBar]: Custom StyleBox cho wooden tab khó implement nếu chỉ dùng Godot built-in TabContainer. Cân nhắc dùng 3 custom Button thay vì TabContainer nếu muốn hoàn toàn control visual.
- [PanelBody/panel_shop_body.png]: `patch_margin_*` phải đo từ file thực tế. Nếu frame gỗ có corner phức tạp, margin có thể lên đến 32-40px — cần test với NinePatchRect thực tế.
- [Footer]: Background #1a0d00 là dark brown, cần đảm bảo LblSelectedName (#f5deb3) đủ contrast ratio ≥ 4.5:1 theo WCAG AA.

## Suggestions

- Thêm hover state cho ShopItemCard (border glow nhẹ) để feedback tốt hơn trước khi tap — đặc biệt hữu ích trên PC.
- LblTitle "Cửa hàng" nên có drop shadow nhẹ (offset 1-2px) để nổi bật hơn trên wooden frame texture.
- Coin shower GPUParticles2D nên dùng màu #ffd700 với slight variation (±10% hue) để trông tự nhiên hơn.

## Questions senior art sẽ hỏi

- Tab icons (tab_weapons.png, tab_armor.png, tab_potions.png): là text label hay có icon hình ảnh kèm theo? Nếu có icon thì cần thêm asset riêng cho icon từng category.
- Empty state illustration (empty_shop.png): cần specific concept không (ví dụ: hình giỏ hàng trống, rương kho trống, hay thương nhân nhún vai)?
- Confirm dialog: dùng theme gỗ như PanelBody hay dùng darker overlay modal? Cần thống nhất trước khi art implement.
