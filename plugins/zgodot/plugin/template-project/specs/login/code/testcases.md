# Login — Test Cases

## Mapping scenarios → test functions

| Scenario ID | Test function | File | Status |
|-------------|--------------|------|--------|
| S-01 | `test_login_success_emits_signal_and_closes` | unit/test_login.gd | pending |
| S-02 | `test_close_btn_emits_panel_closed` | unit/test_login.gd | pending |
| S-10 | `test_empty_username_disables_btn_login` | unit/test_login.gd | pending |
| S-10 | `test_empty_password_disables_btn_login` | unit/test_login.gd | pending |
| S-11 | `test_short_username_disables_btn_login_no_error_label` | unit/test_login.gd | pending |
| S-12 | `test_rapid_show_hide_no_crash` | unit/test_login.gd | pending |
| S-20 | `test_invalid_credentials_shows_error` | unit/test_login.gd | pending |
| S-21 | `test_account_locked_shows_error` | unit/test_login.gd | pending |
| S-22 | `test_server_timeout_shows_error` | unit/test_login.gd | pending |

## Validator unit tests (không map trực tiếp scenario nhưng cần thiết)

| Test function | Mô tả | File |
|--------------|-------|------|
| `test_validator_username_min_length` | username < 3 → invalid | unit/test_login.gd |
| `test_validator_username_max_length` | username > 32 → invalid | unit/test_login.gd |
| `test_validator_password_min_length` | password < 6 → invalid | unit/test_login.gd |
| `test_validator_valid_credentials` | cả hai hợp lệ → valid | unit/test_login.gd |

## Coverage summary

- Happy path: 0/2 pass
- Edge cases: 0/4 pass
- Error cases: 0/3 pass
- Validator: 0/4 pass
