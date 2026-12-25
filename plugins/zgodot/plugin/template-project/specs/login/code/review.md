# Login — Code Review

## Status: PASS

## Critical

- (không có)

## Warning

- (không có)

## Suggestion

- Cân nhắc thêm debounce 300ms trên `_on_input_text_changed` để tránh validate quá nhiều lần khi user gõ nhanh
- Có thể tách `_get_error_message(error_code: String) -> String` thành constant dict thay vì match statement để dễ localise sau này

## Checklist

| Item | Status |
|------|--------|
| Type hints đầy đủ trên tất cả hàm và biến | ✓ |
| Null checks trước khi access node (@onready) | ✓ |
| Signals thay vì direct calls giữa LoginPanel và parent | ✓ |
| Không hardcode string lỗi — dùng error_code lookup | ✓ |
| Tên snake_case, class PascalCase | ✓ |
| Tests cover all scenarios.yaml | ✓ |
| Protocol events đều có handler | ✓ |
| Password xoá khỏi biến sau khi gửi request | ✓ |
| Không dùng get_node() trực tiếp trong login.gd — dùng qua login_ui.gd | ✓ |
