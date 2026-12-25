# Step 4 — TDD (RED: viết test, watch fail)

Mục tiêu: viết test functions theo test plan (`testcases.md`), chạy → **xác nhận ĐỎ** (fail đúng lý do: chưa có impl). Đây là pha RED của TDD — chứng minh test thật sự kiểm tra cái gì đó trước khi viết code. **Chưa viết logic impl** ở bước này.

> Vì sao watch RED: test viết xong mà pass ngay (do code đã có) không chứng minh gì — có thể test sai, test theo impl thay vì theo yêu cầu. Thấy test fail đúng lý do mới biết nó bắt được lỗi.

## Bước 1 — Load context

```
specs/{feature}/code/testcases.md          → test plan (mỗi dòng = 1 test cần viết + assert intent)
specs/{feature}/design/usecases.yaml       → UCs (main_flow/alt_flows.kind) — chi tiết case
specs/{feature}/code/spec.md               → classes, API, signals (gồm section Native bridges nếu có)
specs/{feature}/design/bridges.yaml        → bridge contracts để mock (khi bridges: non-empty)
specs/{feature}/design/wiring.yaml         → seam connections → viết integration smoke test (xem dưới)
.zcocos.local.json                         → godot_path để chạy test (Bước 4)
specs/{feature}/checklist.yml              → verify code.testcases: done
```

Nếu `code.testcases` chưa `done` → dừng, báo orchestrator quay lại Step 3 (steps/03-testcases.md) trước.

Nếu API trong `spec.md` chưa đủ để viết assertion cho 1 dòng plan → dừng, nêu rõ điểm chưa rõ, hỏi orchestrator. Không tự diễn giải.

## Bước 2 — Tạo skeleton SUT (đủ để test load, KHÔNG có logic)

GUT cần class SUT tồn tại thì mới load được test file. Tạo skeleton tối thiểu trong `client/modules/{feature}/`:
- class + `class_name`/extends đúng `spec.md`
- mọi method/signal trong Public API của `spec.md`, **body rỗng** (`pass`) hoặc `return` default (`return State.IDLE`, `return ""`, ...)
- KHÔNG viết logic — logic là việc Step 5 (impl GREEN).
- UI controller: khai báo signal + state method trả default; **KHÔNG `@onready`**, không scene/.tscn.
- (nếu có `wiring.yaml`) Composition/wiring entry point (vd hàm `_wire_feature` hoặc `_ready` connect block) — **stub rỗng** đủ để integration smoke test load; connect thật là việc Step 5.

**Phạm vi skeleton = TẤT CẢ class/file trong plan** (kể cả plan split nhiều wave). Lý do: full test suite tham chiếu mọi SUT; thiếu 1 class → cả file test load lỗi (ERROR) thay vì fail sạch ở assertion. Tests vẫn viết hết ở đây; Step 5 mới điền logic (flat 1 lần / split theo từng wave).

Mục đích duy nhất: test load được và **fail ở assertion** (vì method trả default), không fail ở parse/load.

## Bước 3 — Viết test file theo plan

Tạo `client/tests/{feature}/unit/test_{feature}.gd`. Mỗi dòng `planned` trong `testcases.md` → 1 test function đúng tên đã plan. Cấu trúc chuẩn:
- `before_each` / `after_each` setup/teardown SUT
- Một test function per UC main_flow / alt_flow, comment `# {gdd_ref}: mô tả`
- Nhóm: happy path → edge cases → error cases

Mỗi test function chỉ cover đúng 1 scenario — không thêm assertion ngoài scope, không tạo helper class/utility chưa được yêu cầu.

**Không viết test cho scenario `N/A — dormant per design`** (Step 3 đã loại khỏi plan).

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

### Checklist scenarios bắt buộc — CHỈ áp dụng nếu feature có network

Xác định "có network": `spec.md` hoặc `protocol.yaml` có `server_to_client` / `client_to_server` entry. Nếu không có → bỏ qua toàn bộ section này, NET-late/NET-dup không bắt buộc.

Ngoài happy path và error cases thông thường, PHẢI có test cho:

| Scenario | Pattern |
|----------|---------|
| **NET-late** Late response sau khi panel đóng | `show_panel() → hide_panel() → call handler` → assert state không đổi |
| **NET-dup** Duplicate response | `call handler × 2` → assert không crash, không double-render |
| **NET-err-{code}** Mỗi error_code trong `protocol.yaml` | `pkt.error_code = N` → assert đúng UI message/action |
| **NET-err-unknown** Unknown error_code | `pkt.error_code = 999` → assert fallback, không crash |

Nếu impl dùng timeout timer: mock timer bằng `get_tree().create_timer(0.0)` hoặc gọi `_on_timeout()` trực tiếp.

### Mock native bridge flow (bắt buộc cho feature có native)

Xác định "có native": `bridges.yaml` có `bridges:` non-empty và `spec.md` có section Native bridges. Nếu không → bỏ qua section này.

Native bridge giao tiếp qua **signal** (native-plugin) hoặc **callback dict** (HTTP flow) — test phải drive flow đó mà KHÔNG gọi SDK/HTTP thật:

**native-plugin** — mock bằng cách emit signal trực tiếp từ một double, hoặc gọi thẳng signal của bridge stub, rồi assert module phản ứng đúng:
```gdscript
# Module subscribe signal của bridge → test giả lập bridge emit để verify nhánh xử lý
func test_social_sign_in_success_triggers_exchange() -> void:
    _sut.start_login("{provider}")
    _bridge.signed_in.emit("fake_token")        # giả lập SDK trả token
    assert_eq(_sut.get_state(), {Feature}.State.EXCHANGING)

func test_social_cancelled_returns_to_idle() -> void:
    _sut.start_login("{provider}")
    _bridge.cancelled.emit()                     # giả lập user huỷ
    assert_eq(_sut.get_state(), {Feature}.State.IDLE)
```

**HTTP flow** — mock response dict (không bắn HTTPRequest thật); gọi đúng completion handler module expose:
```gdscript
func test_http_login_success_sets_session() -> void:
    _sut._on_{gateway}_complete({ "status": 0, "session_key": "sk_123" })
    assert_eq(_sut.get_session_key(), "sk_123")
```

Bắt buộc cover, cho **mỗi bridge**: success path, failure/`*_failed`, và cancel (`cancelled()`) **nếu** `bridges.yaml` khai báo provider có cancel code. Provider không có cancel code → không bịa test cancel. Bridge đánh dấu STUB/placeholder → test assert nó emit `"not_implemented"` (hoặc reason đúng contract), không test logic SDK thật.

### Test UI controller (headless, không scene/.tscn)

> Mockup `.tscn` được sinh ở Step 5 (impl), không phải bước này. Test UI controller vẫn chạy **headless** kể cả khi mockup tồn tại — controller `has_node`-safe nên không cần load scene.

UI controller test chạy không cần scene tree: khởi tạo bằng `.new()` + `add_child_autofree`, gọi thẳng handler/transition method, assert state + signal. Service phụ thuộc bật `mock_mode`.
```gdscript
func before_each() -> void:
    _scene = {Scene}.new()
    add_child_autofree(_scene)
    ToastService.mock_mode = true        # service nào controller gọi → bật mock
    UserData.mock_mode = true

func test_button_emits_signal() -> void:
    watch_signals(_scene)
    _scene._on_{btn}_pressed()
    assert_signal_emitted(_scene, "{signal}")   # assert hành vi controller

func test_transition() -> void:
    _scene._on_enter_transition_finished()
    assert_eq(_scene.get_ui_state(), {Scene}.UiState.ANIMATING_IN)
```
KHÔNG load `.tscn`, KHÔNG assert node hiển thị (UI render là việc art/showcase) — chỉ assert state machine + signal controller emit.

### Test wiring (integration smoke — bắt buộc nếu có wiring.yaml)

Unit test gọi thẳng từng method → **không** bắt được lỗi "signal phát ra không ai nghe" (orphan). Phải có integration smoke test cho **mỗi `connections[]` trong wiring.yaml**: dựng composition (instantiate emitter + handler-owner, gọi đúng hàm composition/wiring mà impl tạo), **emit signal nguồn**, assert **handler chạy** (hiệu ứng quan sát được: state đổi / signal module emit / service gọi).
```gdscript
func test_wire_login_requested_runs_do_login() -> void:
    # dựng đúng composition wiring.yaml mô tả (vd scene + module, wire trong _ready/composition)
    _wire_feature(_scene, _module)
    _scene.login_requested.emit(SocialName.FACEBOOK)
    assert_eq(_module.get_state(), {Module}.State.CONNECTING)   # handler do_login đã chạy
```
Tối thiểu (nếu khó dựng end-state): assert `source.signal.is_connected(target.handler)` sau composition. Connection `deferred` → skip (target chưa ported). Test này ở RED sẽ ĐỎ (chưa wire) → Step 5 wire xong → XANH. Đây là test chặn orphan.

### Anti-pattern guard — test phải kiểm tra hành vi thật, không phải mock

Mock chỉ để cô lập boundary (network/native), KHÔNG phải thứ để test. Soát 4 gate trước khi xong mỗi test:

1. **Assert hành vi module, không assert mock.** Sau khi emit signal / gọi handler / đưa response dict, assert **module phản ứng** (state đổi, signal module emit, UI effect) — KHÔNG assert "double đã emit" hay "packet có field X" (tự kiểm tra cái mình vừa dựng → vô nghĩa).
   - ❌ `_bridge.signed_in.emit("t"); assert_signal_emitted(_bridge, "signed_in")` — mình tự bắn, không test gì.
   - ✅ `_bridge.signed_in.emit("t"); assert_eq(_sut.get_state(), State.EXCHANGING)` — test module xử lý.
2. **Mock đủ field như wire/contract thật, không partial.** PacketBuffer / typed packet / response dict phải có **mọi field** handler đọc, đúng thứ tự — không chỉ field test này cần. Partial mock pass giả, vỡ khi code thật đọc field bị bỏ.
3. **Chỉ mock ở boundary.** Mock packet / bridge signal / HTTP response (ranh giới ra ngoài) là hợp lệ — đây là "unavoidable". KHÔNG mock logic nội bộ module (state machine, handler) — đó chính là thứ cần test thật.
4. **Đừng thêm method vào impl chỉ để test.** Cần biết trạng thái nội bộ → ưu tiên assert qua **hành vi quan sát được** (signal module emit, UI effect, return của API sẵn có) thay vì đẻ getter phục vụ test. (Accessor read-only sẵn có như `get_state()` của state machine thì OK — API domain hợp lệ; chỉ tránh tạo method MỚI chỉ vì test.)

## Bước 4 — Chạy test, xác nhận ĐỎ (BẮT BUỘC, không bypass)

### 4a. Đọc Godot path từ `.zcocos.local.json`

Godot CLI đã được `/zcocos:start` setup sẵn — **không tự tìm PATH, không tự cache**. Đọc field `godot_path` trong `<project_root>/.zcocos.local.json`:
```json
{ "godot_path": "/path/to/godot", "client_path": "...", "server_path": "..." }
```

Chạy GUT headless với path đó:
```bash
"<godot_path>" --headless --path {project_root} \
  -s addons/gut/gut_cmdln.gd \
  -gtest=res://client/tests/{feature}/unit/test_{feature}.gd \
  -gexit
```

Parse stdout tìm dòng `Totals` của GUT:
```
Totals  ─ Scripts: 1   Tests: X   Passing: P   Failing: F
```

### 4b. Thiếu `godot_path` → return BLOCKED (không tự hỏi user)

Step này chạy như **subagent** — không tương tác user trực tiếp được. Nếu `.zcocos.local.json` không tồn tại, thiếu `godot_path`, hoặc path không chạy được:
- **return `BLOCKER: no-runner`** cho orchestrator. KHÔNG set `code.test: done`. KHÔNG fabricate kết quả.
- Đây là dấu hiệu bootstrap (`/zcocos:start`) chưa hoàn tất — orchestrator sẽ xử lý (yêu cầu user sửa `godot_path` trong `.zcocos.local.json`), rồi re-dispatch. KHÔNG tự cache path ở nơi khác.

## Bước 5 — Verify ĐỎ đúng cách

RED hợp lệ khi:
- `Failing: F` với **F > 0** — phần lớn/tất cả test fail (vì skeleton trả default, chưa có logic).
- Fail là do **assertion** (vd `expected IN_GAME got IDLE`), KHÔNG phải parse/load error (vd `Identifier "Wallet" not found`).

Nếu test **ERROR** (load fail, không phải assertion fail) → sửa skeleton/test cho compile được rồi chạy lại, đến khi fail sạch ở assertion.

Nếu test **PASS ngay** (Failing: 0) khi chưa có logic → test sai (đang test default value / không assert gì thật) → sửa test, không tiếp tục.

## Bước 6 — Update checklist (CHỈ khi có evidence RED)

**Tiền điều kiện bắt buộc** (fail bất kỳ → KHÔNG set done):
- [ ] Đã chạy được Bước 4 (Godot từ `.zcocos.local.json godot_path`), KHÔNG bypass.
- [ ] Có dòng `Totals  ─ Scripts: N   Tests: X   Passing: P   Failing: F` paste vào báo cáo.
- [ ] `Failing: > 0` và các fail là assertion failure (không phải load error).

Đạt cả 3 → set:
```yaml
code.test: done
```

Return cho orchestrator đúng format:
```
STATUS: done
FILES: <skeleton + test files>
TOTALS: <paste literal dòng "Totals ─ ... Failing: F" (F > 0)>
BLOCKER: none
```
(Nếu không chạy được runner → `STATUS: blocked` + `BLOCKER: no-runner`. Nếu test pass ngay khi chưa có logic → `BLOCKER: test-pass-ngay`.)

## Red flags — STOP, đừng mark done

- Skip Bước 4 vì "runner phức tạp"
- Set `code.test: done` dù chưa chạy được test
- Fabricate output (paste dòng Totals không có thật)
- Test PASS ngay khi chưa có logic (test giả) mà vẫn mark done
- Viết luôn logic impl trong skeleton (đó là việc Step 5) — skeleton chỉ được trả default
