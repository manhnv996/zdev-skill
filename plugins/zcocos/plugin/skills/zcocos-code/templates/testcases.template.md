# {Feature} — Test Cases

<!--
  Vòng đời file này:
  - Step 3 (testcases): điền PLAN — mỗi scenario → tên test dự kiến + assert intent, status `planned`.
  - Step 5 (impl GREEN): cập nhật status `planned` → `pass` sau khi tests xanh.
-->

## Mapping scenarios → test functions

| gdd_ref | Test function (dự kiến) | Assert intent | File | Status |
|---------|------------------------|---------------|------|--------|
| UC.FacebookLogin | test_fb_login_success_sets_in_game | recv success → state IN_GAME | unit/test_login.gd | planned → pass |
| UC.FacebookLogin.cancel | test_fb_login_cancel_returns_idle | cancel → state IDLE | unit/test_login.gd | planned → pass |
| UC.ZAccountLogin.badpass | test_zacc_bad_password_shows_error | error_code → ERROR | unit/test_login.gd | planned → pass |
| NET-late | test_recv_after_close_noop | late response → state không đổi | unit/test_login.gd | planned → pass |
| UC.MaintenanceScene | — | — | — | N/A — dormant per design |

<!-- Status hợp lệ:
       planned                    (Step 3 — đã lên plan, chưa viết test)
       pass / fail                (Step 5 — sau khi chạy)
       N/A — dormant per design   (+ lý do ngắn, vd "CMD 100 dropped"; loại khỏi mẫu số coverage) -->

## Coverage summary

<!-- Mẫu số = UC main_flow / alt_flows.kind từ usecases.yaml (loại dormant). NET-* không vào mẫu số. -->
- Happy path: X/X pass
- Edge cases: X/X pass
- Error cases: X/X pass
- Dormant (N/A): Z scenarios
- **Total: X/X pass (Z dormant)**

## Missing coverage

- (none) ← hoặc list scenario IDs chưa có plan/test, lý do
