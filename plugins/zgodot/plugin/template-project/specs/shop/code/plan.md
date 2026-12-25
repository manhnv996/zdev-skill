# ShopPanel — Code Plan

## Tasks (theo thứ tự)

- [ ] 1. Setup: tạo folder `client/modules/shop/` và `client/tests/shop/unit/`, tạo các file rỗng
- [ ] 2. Data model: `ShopItem`, `PurchaseRequest`, `PurchaseResult` trong `shop_data.gd` — không dep
- [ ] 3. ShopItemCard scene: `shop_item_card.tscn` + `shop_item_card.gd`, bind icon/name/price/owned — dep: 2
- [ ] 4. ShopPanel core logic: `shop.gd`, state machine, `_set_state()`, `_update_buy_button()` — dep: 2
- [ ] 5. Protocol: connect server events `shop_items_loaded`, `shop_purchase_success`, `shop_purchase_failed` — dep: 4
- [ ] 6. ShopPanelUI: `shop_ui.gd`, bind tất cả nodes, tab switching, scroll, Footer cập nhật — dep: 4
- [ ] 7. Gold display + BtnBuy enable logic: tích hợp wallet.gd và inventory.gd — dep: 4, wallet.gd
- [ ] 8. Unit tests: `test_shop.gd` và `test_shop_data.gd` — parallelize với task 5, 6, 7

## Files sẽ tạo/sửa

| File | Action | Dep |
|------|--------|-----|
| `client/modules/shop/shop_data.gd` | tạo mới | — |
| `client/modules/shop/shop_item_card.tscn` | tạo mới | task 2 |
| `client/modules/shop/shop_item_card.gd` | tạo mới | task 2 |
| `client/modules/shop/shop.gd` | tạo mới | task 2 |
| `client/modules/shop/shop_ui.gd` | tạo mới | task 4 |
| `client/modules/shop/shop_panel.tscn` | tạo mới | task 4 |
| `client/tests/shop/unit/test_shop.gd` | tạo mới | task 4 |
| `client/tests/shop/unit/test_shop_data.gd` | tạo mới | task 2 |

## Chi tiết từng task

### Task 2 — shop_data.gd
```gdscript
class_name ShopData

class ShopItem extends Resource:
    @export var id: String = ""
    @export var name: String = ""
    @export var description: String = ""
    @export var price: int = 0
    @export var category: String = "weapons"
    @export var icon_path: String = ""
    @export var owned: bool = false
    
    static func from_dict(d: Dictionary) -> ShopItem:
        var item := ShopItem.new()
        item.id = d.get("id", "")
        item.name = d.get("name", "")
        # ... etc
        return item
```

### Task 3 — shop_item_card.gd
```gdscript
class_name ShopItemCard
extends PanelContainer

signal card_selected(item_id: String)

@onready var img_icon: TextureRect = $VBoxContainer/ImgIcon
@onready var lbl_name: Label = $VBoxContainer/LblName
@onready var lbl_price: Label = $VBoxContainer/HBoxContainer/LblPrice
@onready var img_owned: TextureRect = $VBoxContainer/HBoxContainer/ImgOwned

func setup(item: ShopData.ShopItem) -> void:
    lbl_name.text = item.name
    lbl_price.text = "🪙 %d" % item.price
    img_owned.visible = item.owned
    if item.icon_path != "":
        img_icon.texture = load(item.icon_path)
```

### Task 4 — shop.gd state machine core
- Implement `_set_state(state: State)`
- Implement `_update_buy_button()`
- Implement `_clear_item_grid()`
- Implement `_render_items(items: Array)`
- Implement `initialize(config: Dictionary)`
- Implement `show_panel()`, `hide_panel()`

### Task 5 — protocol handlers
- `_on_shop_items_loaded(payload: Dictionary)`
- `_on_shop_purchase_success(payload: Dictionary)`
- `_on_shop_purchase_failed(payload: Dictionary)`
- Send commands: `_send_load_items()`, `_send_purchase(item_id: String)`

### Task 6 — shop_ui.gd
- `@onready` tất cả node references
- Connect `TabBar.tab_changed` → `set_category()`
- Connect `BtnBuy.pressed` → mở confirm dialog
- Connect `BtnClose.pressed` → `hide_panel()`
- Connect `BgDim.gui_input` → `hide_panel()`
- Connect `BtnRetry.pressed` → `_send_load_items()`

### Task 7 — wallet integration
- `_validate_gold(price: int) -> bool` — gọi Wallet.gold >= price
- `_check_owned(item_id: String) -> bool` — gọi Inventory.has_item(item_id)
- Gọi `_update_buy_button()` sau mỗi lần gold_updated

### Task 8 — unit tests
- test_shop_data.gd: test `ShopItem.from_dict()`, validation price > 0
- test_shop.gd: test state transitions, `_update_buy_button()` với mock wallet
