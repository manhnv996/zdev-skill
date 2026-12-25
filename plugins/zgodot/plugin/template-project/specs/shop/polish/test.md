# ShopPanel — Polish Test

## Results

| ID | Testcase | Status | Note |
|----|---------|--------|------|
| P-01 | Panel open animation (scale + fade 0.35s) | pending | |
| P-02 | Panel close animation (fade + hide 0.2s) | pending | |
| P-03 | Item card select animation (scale flash) | pending | |
| P-04 | BtnBuy press feedback (scale 0.93) | pending | |
| P-05 | BtnBuy pulse loop khi enabled | pending | |
| P-06 | Purchase success: coin shower + gold flash | pending | |
| P-07 | Purchase failed: toast slide in/out | pending | |
| P-08 | Tab switch: slide transition + sfx | pending | |
| P-09 | LOADING state: Spinner fade in | pending | |
| P-10 | IDLE state: ItemGrid + Footer fade in | pending | |
| P-11 | Error shake animation | pending | |
| P-12 | Full purchase flow không glitch | pending | |

## Summary: 0/12 pass

## Audio checklist

| Audio file | Node | Bus | Status |
|-----------|------|-----|--------|
| sfx_tap.ogg | SfxPlayer | SFX | pending |
| sfx_purchase_success.ogg | SfxPlayer | SFX | pending |
| sfx_purchase_failed.ogg | SfxPlayer | SFX | pending |
| sfx_tab_switch.ogg | SfxPlayer | SFX | pending |
| sfx_panel_open.ogg | SfxPlayer | SFX | pending |

## Animation constants checklist

| Constant | Value | Dùng ở | Status |
|---------|-------|--------|--------|
| ANIM_PANEL_OPEN_DURATION | 0.35 | show_panel() | pending |
| ANIM_PANEL_CLOSE_DURATION | 0.2 | hide_panel() | pending |
| ANIM_CARD_SELECT_DURATION | 0.15 | _on_card_selected() | pending |
| ANIM_GOLD_FLASH_DURATION | 0.4 | _on_gold_updated() | pending |
| ANIM_ERROR_SHAKE_DURATION | 0.4 | _set_state(ERROR) | pending |
| ANIM_TAB_SWITCH_DURATION | 0.2 | _on_tab_changed() | pending |
