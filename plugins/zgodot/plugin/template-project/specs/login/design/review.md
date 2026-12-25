# Login — Design Review

## Status: PASS

## Map docs → design

| Docs item | Covered trong | Status |
|-----------|--------------|--------|
| Flow: mở panel → IDLE | flow.md#Flows chính, Flow 1 | ✓ |
| Flow: đăng nhập thành công | flow.md#Flow 1, scenarios S-01 | ✓ |
| Flow: đăng nhập thất bại | flow.md#Flow 2, scenarios S-20, S-21 | ✓ |
| Flow: đóng panel thủ công | flow.md#Flow 3, scenarios S-02 | ✓ |
| Flow: validation inline | flow.md#Flow 4, scenarios S-10, S-11 | ✓ |
| Constraint: username min 3 chars | data.yaml#constraints | ✓ |
| Constraint: password min 6 chars | data.yaml#constraints | ✓ |
| Constraint: không lưu password | data.yaml#constraints | ✓ |
| Timeout handling | flow.md#Transitions, scenarios S-22 | ✓ |
| Protocol: login_request | protocol.yaml#client_to_server | ✓ |
| Protocol: login_cancel | protocol.yaml#client_to_server | ✓ |
| Protocol: login_success event | protocol.yaml#server_to_client | ✓ |
| Protocol: login_failed event | protocol.yaml#server_to_client | ✓ |
| Error codes: 3 mã lỗi | protocol.yaml#error_codes | ✓ |
| Nodes: toàn bộ scene tree | nodes.md | ✓ |
| Signals: 4 signals | flow.md#Signals | ✓ |

## Issues

- (không có)

## TBD chưa được resolve

- (không có — login là feature tự chứa, không cần clarify thêm với các module khác)
