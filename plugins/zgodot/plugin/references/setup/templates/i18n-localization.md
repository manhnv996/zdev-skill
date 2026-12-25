# Localization Conventions
<!-- Template: i18n-localization — dùng khi project có tr() + LocaleService -->

## Quy tắc bắt buộc

Mọi string hiển thị trên UI **phải** qua `tr("KEY")` — không hardcode text.  
Vi phạm → code review FAIL.

```gdscript
# ĐÚNG
_label.text = tr("LOBBY_FEATURE_WIP")
_show_toast(tr("LOBBY_ERROR_NOT_ENOUGH_GOLD"))
tr("ERROR_GENERIC").format({"code": error_code})

# SAI — hardcode string
_label.text = "Tính năng đang phát triển"
_show_toast("Not enough gold")
```

## Key naming

Format: `{FEATURE}_{TYPE}_{DESCRIPTION}` — SCREAMING_SNAKE_CASE

```
LOBBY_ERROR_NOT_ENOUGH_GOLD   ← error message
LOBBY_STATUS_RECONNECTING     ← status/feedback
LOBBY_LOGOUT_TITLE            ← dialog title
LOBBY_LOGOUT_CONFIRM          ← button label
LOADING_STATUS_CONNECTING     ← loading state
```

## Thay đổi locale

Dùng `LocaleService` — không gọi `TranslationServer` trực tiếp:

```gdscript
# ĐÚNG
LocaleService.set_language(locale_code)
LocaleService.populate_option_button(option_btn)

# SAI
TranslationServer.set_locale("vi")
```

## Ghi chú thêm
<!-- Key prefix riêng của project, file .csv location, v.v. -->
