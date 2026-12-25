# ShopPanel — Art Preview

## PreviewShop.tscn

`client/preview/shop/PreviewShop.tscn` — pending

### Mock data cho preview

- **Gold**: 500 🪙
- **Category**: weapons (default tab)
- **Items** (6 mock items):

| ID | Tên | Giá | Owned |
|----|-----|-----|-------|
| sword_01 | Kiếm Sắt | 80 | false |
| sword_02 | Kiếm Vàng | 250 | false |
| bow_01 | Cung Gỗ | 60 | true |
| axe_01 | Rìu Chiến | 150 | false |
| staff_01 | Gậy Phép | 200 | false |
| dagger_01 | Dao Găm | 45 | false |

### Scene setup

```
PreviewShop (Node2D)
└── ShopPanel — initialize({user_id: "preview_user"})
    [mock items injected via _on_shop_items_loaded()]
    [gold = 500 injected]
```

## Assets copied

| File | Destination | Status |
|------|------------|--------|
| panel_shop_body.png | assets/shop/panel_shop_body.png | pending |
| btn_close_normal.png | assets/shop/btn_close_normal.png | pending |
| btn_buy_normal.png | assets/shop/btn_buy_normal.png | pending |
| item_card_normal.png | assets/shop/item_card_normal.png | pending |
| item_card_selected.png | assets/shop/item_card_selected.png | pending |
| item_card_owned.png | assets/shop/item_card_owned.png | pending |
| empty_shop.png | assets/shop/empty_shop.png | pending |
| owned_badge.png | assets/shop/owned_badge.png | pending |
| spinner_shop.png | assets/shop/spinner_shop.png | pending |

## Issues

- (none)
