# ShopPanel — Test Cases

## Mapping scenarios → test functions

| Scenario ID | Test function | File | Status |
|-------------|--------------|------|--------|
| S-01 | `test_open_panel_loads_items` | unit/test_shop.gd | pending |
| S-01 | `test_gold_label_updated_on_load` | unit/test_shop.gd | pending |
| S-02 | `test_select_item_updates_footer` | unit/test_shop.gd | pending |
| S-02 | `test_select_item_enables_buy_button` | unit/test_shop.gd | pending |
| S-03 | `test_purchase_emits_item_purchased_signal` | unit/test_shop.gd | pending |
| S-03 | `test_purchase_success_updates_gold` | unit/test_shop.gd | pending |
| S-03 | `test_purchase_success_marks_item_owned` | unit/test_shop.gd | pending |
| S-04 | `test_switch_tab_sends_load_items_with_category` | unit/test_shop.gd | pending |
| S-04 | `test_switch_tab_clears_previous_items` | unit/test_shop.gd | pending |
| S-05 | `test_close_panel_emits_panel_closed` | unit/test_shop.gd | pending |
| S-05 | `test_close_bgdim_emits_panel_closed` | unit/test_shop.gd | pending |
| S-10 | `test_empty_items_shows_empty_state` | unit/test_shop.gd | pending |
| S-11 | `test_not_enough_gold_disables_buy_button` | unit/test_shop.gd | pending |
| S-12 | `test_owned_item_disables_buy_button` | unit/test_shop.gd | pending |
| S-12 | `test_owned_item_shows_already_owned_text` | unit/test_shop.gd | pending |
| S-13 | `test_rapid_open_close_no_crash` | unit/test_shop.gd | pending |
| S-13 | `test_rapid_open_close_no_duplicate_requests` | unit/test_shop.gd | pending |
| S-14 | `test_scroll_12_items_all_visible` | unit/test_shop.gd | pending |
| S-20 | `test_load_failed_shows_error_state` | unit/test_shop.gd | pending |
| S-20 | `test_retry_button_sends_load_items` | unit/test_shop.gd | pending |
| S-21 | `test_purchase_failed_not_enough_gold_shows_toast` | unit/test_shop.gd | pending |
| S-22 | `test_purchase_timeout_shows_error_state` | unit/test_shop.gd | pending |
| S-23 | `test_purchase_failed_item_not_found_reloads` | unit/test_shop.gd | pending |

## Data model tests

| Test function | File | Status |
|--------------|------|--------|
| `test_shop_item_from_dict` | unit/test_shop_data.gd | pending |
| `test_shop_item_price_must_be_positive` | unit/test_shop_data.gd | pending |
| `test_purchase_request_quantity_default_one` | unit/test_shop_data.gd | pending |
| `test_purchase_result_success_fields` | unit/test_shop_data.gd | pending |

## Coverage summary

- Happy path: 0/11 pass
- Edge cases: 0/7 pass
- Error cases: 0/5 pass
- Data model: 0/4 pass
- **Total: 0/27 pass**
