# Login — E2E Testcases

| ID | Testcase | Steps | Verify |
|----|---------|-------|--------|
| P-01 | Panel open animation | 1. Gọi `show_panel()` | modulate.a: 0→1, scale: 0.9→1, ~0.3s TRANS_BACK EASE_OUT |
| P-02 | Panel close animation | 1. Gọi `hide_panel()` | modulate.a: 1→0, ~0.2s, queue_free sau khi tween xong |
| P-03 | BtnLogin press feedback | 1. Nhập credentials hợp lệ 2. Nhấn BtnLogin | scale 1→0.95→1, sfx_tap.ogg plays |
| P-04 | BtnClose press feedback | 1. Nhấn BtnClose | scale 1→0.9→1, sfx_tap.ogg plays, panel close bắt đầu |
| P-05 | Server login_success flow | 1. Mock `_on_server_login_success({user_id: "u123", token: "tok", username: "hero"})` | sfx_login_success.ogg plays, green flash, close animation chạy |
| P-06 | Server login_failed flow | 1. Mock `_on_server_login_failed({error_code: "ERR_INVALID_CREDENTIALS"})` | sfx_login_failed.ogg plays, LblError hiện "Tên đăng nhập hoặc mật khẩu không đúng", shake animation |
| P-07 | LOADING state | 1. `_set_state(State.LOADING)` | Spinner fade in 0.15s, BtnLogin disabled, Body dim |
| P-08 | IDLE state sau LOADING | 1. `_set_state(State.LOADING)` 2. `_set_state(State.IDLE)` | Spinner fade out, BtnLogin enable (nếu input valid), Body restore |
| P-09 | BtnLogin disabled không play sfx | 1. Xoá InputPassword 2. Click BtnLogin | BtnLogin không respond, sfx_tap không play |
| P-10 | Full flow không overlap | 1. `show_panel()` 2. Nhập credentials 3. Nhấn BtnLogin 4. Mock login_success | Mỗi animation chạy tuần tự, không có audio chồng chéo, panel đóng sạch |
