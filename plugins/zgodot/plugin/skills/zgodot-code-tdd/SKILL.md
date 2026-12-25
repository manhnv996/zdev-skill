---
name: zgodot-code-tdd
description: Viết và chạy GUT tests cho feature. Đọc scenarios.yaml → viết test functions → chạy → fixbug loop. Thường được gọi bởi agent zgodot:code sau `zgodot-code-impl`.
user-invocable: false
---

# zgodot-code-tdd

Mục tiêu: mỗi scenario trong `scenarios.yaml` → 1 test function. Chạy tests, nếu fail → fixbug tối đa 3 vòng.

## Bước 1 — Load context

```
specs/{feature}/design/scenarios.yaml       → danh sách scenarios cần cover
specs/{feature}/code/spec.md               → classes, API để biết cách gọi
specs/{feature}/code/testcases.md          → file sẽ update mapping
client/modules/{feature}/                  → impl vừa viết
specs/{feature}/checklist.yml              → verify code.impl: done
```

Nếu `code.impl` chưa `done` → dừng, báo orchestrator chạy `zgodot-code-impl` trước.

Trước khi viết test: nếu scenario mơ hồ hoặc API trong `spec.md` chưa đủ để viết assertion → dừng, nêu rõ điểm chưa rõ, hỏi orchestrator. Không tự diễn giải.

## Bước 2 — Gen test file

Tạo `client/tests/{feature}/unit/test_{feature}.gd`. Cấu trúc chuẩn:
- `before_each` / `after_each` setup/teardown SUT
- Một test function per scenario, comment `# S-XX: mô tả`
- Nhóm: happy path → edge cases → error cases

Ví dụ đầy đủ (test_wallet.gd):
[references/examples/code-example.md](../../references/examples/code-example.md) — phần `client/tests/wallet/`.

Mỗi test function chỉ cover đúng 1 scenario — không thêm assertion ngoài scope, không tạo helper class/utility chưa được yêu cầu.

### Mock packet handler flow (bắt buộc cho feature có network)

Feature có network call PHẢI có test cho **full packet flow**:
`recv packet parse → handler → state transition → UI effect`

Có 2 kiểu handler trong codebase — xác định từ `spec.md` và `protocol.yaml`:

**Kiểu A — Typed RecvPacket** (server → client qua `NetworkService.subscribe`):
```gdscript
# Mock bằng cách tạo packet instance, gán fields, gọi handler trực tiếp
func _make_{feature}_recv(error_code: int, ...) -> {Feature}InfoRecv:
    var pkt := {Feature}InfoRecv.new()
    pkt.error_code = error_code
    pkt.items = [...]   # gán fields trực tiếp, không cần PacketBuffer
    return pkt

# Test gọi handler với typed packet
func test_recv_packet_success_sets_idle() -> void:
    _sut.show_panel()
    var pkt := _make_{feature}_recv(ErrorCode.SUCCESS, [...])
    _sut._on_{feature}_recv(pkt)           # gọi đúng handler trong impl
    assert_eq(_sut.get_state(), {Feature}.State.IDLE)
```

**Kiểu B — Raw PacketBuffer** (handler nhận `data: PacketBuffer`):
```gdscript
# Mock bằng cách build PacketBuffer với đúng byte order
func _make_buf_success(...) -> PacketBuffer:
    var buf := PacketBuffer.new()
    buf.put_int(item_count)                # viết theo đúng thứ tự parse() trong handler
    buf.put_string(name)
    # Sau khi put xong, seek về 0 để handler đọc từ đầu
    buf.seek(0)
    return buf

# Hoặc dùng PacketBuffer.from_bytes() nếu có raw bytes sẵn
func _make_buf_from_raw(raw: PackedByteArray) -> PacketBuffer:
    return PacketBuffer.from_bytes(raw)

# Test gọi handler với PacketBuffer
func test_recv_buffer_parsed_correctly() -> void:
    _sut.show_panel()
    var buf := _make_buf_success(...)
    _sut._handle_{feature}_data(buf)       # gọi handler với buffer
    assert_eq(_sut.get_state(), {Feature}.State.IDLE)
```

### Checklist scenarios bắt buộc cho feature có network

Ngoài happy path và error cases thông thường, PHẢI có test cho:

| Scenario | Pattern |
|----------|---------|
| **S-12** Late response sau khi panel đóng | `show_panel() → hide_panel() → call handler` → assert state không đổi |
| **S-13** Duplicate response | `call handler × 2` → assert không crash, không double-render |
| **Per error_code** Mỗi error_code trong `protocol.yaml` | `pkt.error_code = N` → assert đúng UI message/action |
| **Unknown error_code** | `pkt.error_code = 999` → assert fallback, không crash |

Nếu impl dùng timeout timer: mock timer bằng `get_tree().create_timer(0.0)` hoặc gọi `_on_timeout()` trực tiếp.

## Bước 3 — Fixbug loop (tối đa 3 vòng)

Nếu test fail, mỗi vòng phải có đủ 3 bước:
1. **Hypothesis**: "Test fail vì [lý do cụ thể]"
2. **Change**: sửa đúng dòng gây lỗi trong `client/modules/{feature}/` — không refactor code xung quanh, không "cải thiện" impl ngoài scope fix. Không sửa test trừ khi test sai logic (phải giải thích lý do nếu sửa test).
3. **Verify**: chạy lại test, so kết quả với hypothesis

Nếu vòng 2 fail với **cùng error** → dừng ngay, báo orchestrator kèm error cụ thể (tiếp tục vòng 3 sẽ không có ích nếu fix đang sai hướng). Không tự ý bỏ test.

## Bước 4 — Update checklist

```yaml
code.test: done
```

Báo về orchestrator: "`zgodot-code-tdd` done, X/Y tests pass → sẵn sàng chạy `zgodot-code-testcase`"
