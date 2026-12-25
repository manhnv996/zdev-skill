# {Feature} — E2E Testcases

| ID | Testcase | Steps | Verify |
|----|---------|-------|--------|
| P-01 | Panel open animation | 1. Gọi show_panel() | modulate.a: 0→1, scale: 0.9→1, ~0.3s |
| P-02 | Panel close animation | 1. Gọi hide_panel() | modulate.a: 1→0, queue_free sau tween |
| P-03 | Button press feedback | 1. Press BtnClose | scale 1→0.95→1, ~0.1s total |
| P-04 | Server success flow | 1. Mock _on_server_success({items:[...]}) | sfx_success plays, content fade in |
| P-05 | Server fail flow | 1. Mock _on_server_failed("ERR_001") | sfx_error + shake animation |
| P-06 | LOADING state | 1. _set_state(LOADING) | spinner fade in, body hidden |
| P-07 | IDLE state | 1. _set_state(IDLE) | body fade in, spinner hidden |
| P-08 | Full flow | 1. open 2. select item 3. close | animations không overlap, no audio glitch |
