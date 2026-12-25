# ShopPanel — Code Spec

## File structure

```
client/modules/shop/
  shop.gd               → main logic, state machine, server protocol
  shop_ui.gd            → UI controller: bind nodes, tab switching, scroll
  shop_data.gd          → ShopItem, PurchaseRequest, PurchaseResult data classes
  shop_item_card.gd     → reusable item card component script
  shop_panel.tscn       → scene chính ShopPanel
  shop_item_card.tscn   → scene riêng ShopItemCard
client/tests/shop/
  unit/
    test_shop.gd        → unit tests cho shop.gd (state machine, gold validation)
    test_shop_data.gd   → unit tests cho shop_data.gd (data classes)
```

## Classes & signals

```gdscript
class_name ShopPanel
extends Control

signal item_purchased(item_id: String, quantity: int)
signal panel_closed()
signal gold_updated(new_gold: int)
signal state_changed(new_state: State)

enum State {
    IDLE,
    LOADING,
    CONFIRMING,
    PURCHASING,
    SUCCESS,
    EMPTY,
    ERROR
}

@export var categories: Array[String] = ["weapons", "armor", "potions"]
@export var max_items_per_page: int = 12
```

## Public API

| Function | Params | Return | Mô tả |
|----------|--------|--------|-------|
| initialize | config: Dictionary | void | Setup user_id, default_category trước khi show |
| show_panel | — | void | Hiện panel, chuyển LOADING, gửi shop_load_items |
| hide_panel | — | void | Ẩn panel, emit panel_closed, clear selection |
| set_category | category: String | void | Chuyển tab, load items mới theo category |
| select_item | item_id: String | void | Chọn item theo ID, cập nhật Footer |

## Dependencies

- `res://modules/wallet/wallet.gd` → đọc gold balance hiện tại để validate BtnBuy
- `res://modules/inventory/inventory.gd` → check item đã owned chưa

## Protocol mapping

| Event server | Handler | Action |
|-------------|---------|--------|
| `shop_items_loaded` | `_on_shop_items_loaded` | render ItemGrid, cập nhật LblGold, → IDLE hoặc EMPTY |
| `shop_purchase_success` | `_on_shop_purchase_success` | emit item_purchased, gold_updated, → SUCCESS |
| `shop_purchase_failed` | `_on_shop_purchase_failed` | xử lý error_code, → IDLE hoặc ERROR |

## State machine logic

```gdscript
func _set_state(new_state: State) -> void:
    _current_state = new_state
    emit_signal("state_changed", new_state)
    match new_state:
        State.IDLE:
            _show_nodes([panel_body])
            _hide_nodes([spinner, empty_state, error_panel])
        State.LOADING:
            _show_nodes([spinner])
            _hide_nodes([panel_body, empty_state, error_panel])
        State.CONFIRMING:
            _show_nodes([panel_body])  # dialog overlay riêng
        State.PURCHASING:
            btn_buy.disabled = true
        State.SUCCESS:
            _flash_gold_label()
            await get_tree().create_timer(1.5).timeout
            _set_state(State.IDLE)
        State.EMPTY:
            _show_nodes([empty_state])
            _hide_nodes([spinner, panel_body, error_panel])
        State.ERROR:
            _show_nodes([error_panel])
            _hide_nodes([spinner, panel_body, empty_state])
```

## BtnBuy enable logic

```gdscript
func _update_buy_button() -> void:
    if _selected_item == null:
        btn_buy.disabled = true
        btn_buy.text = "Mua"
        return
    if _selected_item.owned:
        btn_buy.disabled = true
        btn_buy.text = "Đã sở hữu"
        return
    var wallet: Wallet = get_node("/root/Wallet")
    if wallet.gold < _selected_item.price:
        btn_buy.disabled = true
        btn_buy.text = "Mua"
        return
    btn_buy.disabled = false
    btn_buy.text = "Mua"
```
