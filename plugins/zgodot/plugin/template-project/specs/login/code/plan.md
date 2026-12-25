# Login — Code Plan

## Tasks (theo thứ tự)

- [ ] 1. Setup: tạo folder `client/modules/login/`, `client/tests/login/unit/`, tạo file rỗng
- [ ] 2. Data classes: `LoginCredentials`, `LoginResult` (extends RefCounted) — không dep
- [ ] 3. LoginValidator: validate username/password theo constraints — dep: 2
- [ ] 4. LoginPanel core: state machine, signals, _set_state(), initialize(), show_panel(), hide_panel() — dep: 2, 3
- [ ] 5. Protocol: kết nối server events `login_success`/`login_failed`, gửi `login_request`/`login_cancel` — dep: 4
- [ ] 6. LoginPanelUI: bind nodes, `update_for_state()`, wire InputUsername/InputPassword text_changed, BtnLogin pressed — dep: 4
- [ ] 7. Unit tests: test LoginValidator + state transitions + signal emissions — parallelize với 5, 6

## Files sẽ tạo/sửa

| File | Action | Dep |
|------|--------|-----|
| `client/modules/login/login_validator.gd` | tạo mới | — |
| `client/modules/login/login.gd` | tạo mới | task 2, 3 |
| `client/modules/login/login_ui.gd` | tạo mới | task 4 |
| `client/modules/login/login_main.tscn` | tạo mới | task 6 |
| `client/tests/login/unit/test_login.gd` | tạo mới | task 4 |

## Notes

- Task 5 và 6 có thể chạy song song sau task 4 hoàn thành
- Task 7 (tests) có thể viết song song với task 5 và 6 vì test chủ yếu dùng mock
- Không cần tạo scene cho LoginValidator hay LoginCredentials (pure GDScript)
- Password phải được xoá khỏi biến local ngay sau khi gửi `login_request`
