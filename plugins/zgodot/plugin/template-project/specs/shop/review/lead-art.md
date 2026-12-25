# Lead Art Review — shop

## Overall: APPROVE

## Score: 84/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Visual consistency | 30/35 | Palette gold&brown nhất quán, merchant theme rõ ràng, font merchant_bold phù hợp |
| Asset management | 26/30 | 16 assets có tên convention đúng, folder structure clean, reuse btn_close |
| UX & accessibility | 16/20 | BtnBuy disable state rõ, owned badge rõ, cần verify contrast ratio Footer |
| Scalability | 12/15 | ShopItemCard reusable scene tốt, object pool chưa implement |

## Senior Art Review — Validation

- Senior findings confirmed: ["border highlight contrast", "spinner origin point", "tab StyleBox complexity", "patch_margin verify", "Footer contrast ratio"]
- Senior findings disputed: []
- Senior findings missed: ["empty state illustration concept cần được approve trước khi implement để tránh redo — thêm vào pending user decision"]

## Issues fixed in this review

- (none — pre-implementation review)

## Issues escalated to zgodot:bugs

- (none — pre-implementation review)

## Issues pending user decision

- **Tab design**: 3 Button custom vs TabContainer built-in — Button cho phép hoàn toàn control visual nhưng cần implement tab logic thủ công. Cần quyết định trước khi art implement task 5.
- **Empty state illustration**: Concept (giỏ hàng trống / rương trống / thương nhân nhún vai)? Cần approve concept sketch trước khi vẽ full asset.
- **Confirm dialog style**: Dùng wooden frame theme giống PanelBody hay dark modal overlay? Ảnh hưởng đến asset list.
- **Coin shower particle**: Dùng hình coin 2D sprite hay geometric diamond? Cần quyết định trước khi tạo GPUParticles2D.

## Tech debt created

- Object pool ShopItemCard — priority: medium (chấp nhận GC spike nhỏ cho MVP, optimize sau)
- Tab icons từng category (weapons/armor/potions hình ảnh) — priority: low (text label đủ cho MVP)

## Must fix before show to user

- Verify `patch_margin_*` của panel_shop_body.png với asset thực tế trước khi demo
- Verify contrast ratio LblSelectedName (#f5deb3) trên Footer background (#1a0d00)

## Final summary for user

ShopPanel art direction nhất quán và phù hợp fantasy RPG merchant theme. Palette gold&brown (#2d1b00/#ffd700) tạo cảm giác ấm và inviting đúng mood. Coin shower và BtnBuy pulse là điểm highlight tốt cho UX. Cần user quyết định về tab design và empty state concept trước khi bắt đầu art implementation để tránh redo asset.
