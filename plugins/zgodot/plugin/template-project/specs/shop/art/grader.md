# ShopPanel — Art Grade

## Score: pending/100

| Dimension | Score | Ghi chú |
|-----------|-------|---------|
| Completeness | /30 | 7 states, tất cả signals, không placeholder, 16 assets |
| Fidelity | /30 | layout match preview, màu gold&brown đúng theme, z-order đúng |
| Performance | /20 | preloaded textures, NinePatchRect đúng, card reuse pool |
| Reuse | /20 | shared assets (btn_close), ShopItemCard reusable scene |

## Automated checks
- Assets expected/actual: 16/?
- States showcased: 7/?
- Placeholder count: ?
- Hardcoded texture paths trong _process: ?

## Ghi chú chi tiết

### Completeness (30%)
- 7 states: IDLE, LOADING, CONFIRMING, PURCHASING, SUCCESS, EMPTY, ERROR
- 16 assets cover đủ tất cả nodes
- Showcase có tất cả states + extra edge cases (NoGold, Owned)

### Fidelity (30%)
- Màu #2d1b00 (primary) và #ffd700 (accent) nhất quán toàn bộ UI
- Panel wooden merchant stall frame phù hợp theme fantasy RPG
- LblGold luôn màu vàng, text item màu wheat (#f5deb3)

### Performance (20%)
- preload() tất cả textures trong _ready()
- NinePatchRect thay vì TextureRect scale
- ShopItemCard object pool: tạo sẵn 12 card, ẩn/hiện thay vì queue_free

### Reuse (20%)
- btn_close_*.png dùng chung với các panel khác trong project
- ShopItemCard.tscn là reusable component độc lập

## Pass/Fail: pending
