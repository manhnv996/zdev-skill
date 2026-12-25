# Deep-dive Step 2 — Trace phase: generate protocol.yaml

## Mô hình `wiring` (đọc trước khi trace)

Mỗi CMD có tối đa **2 kênh độc lập**, mỗi kênh chỉ "sống" khi ĐỦ 2 ĐẦU (mỗi đầu cite path:line):

- **c2s** (uplink) sống ⟺ **client có send-site** ∧ **server có handler nhận**.
- **s2c** (downlink) sống ⟺ **server có response-writer** ∧ **client có receive-handler**.

`wiring` (1 field, NGUỒN SỰ THẬT DUY NHẤT, viết HOA) = kênh nào sống:

| `wiring` | Điều kiện |
|---|---|
| `C2S`  | chỉ c2s sống |
| `S2C`  | chỉ s2c sống |
| `BOTH` | c2s sống ∧ s2c sống |
| `DEAD` | 0 kênh sống (thiếu ≥1 đầu ở mọi kênh) |

**KHÔNG suy `wiring` từ một phía.** Server đọc request KHÔNG đồng nghĩa client này gửi (có thể client cũ / native layer / dead). `wiring` chỉ chốt khi **đối chiếu A (client) + B (server)** ở bước merge — đây là điểm dễ sai nhất (xem Case 7).

`fields` RỖNG (vd ping không tham số) vẫn là SỐNG → `wiring: C2S, fields: []`. KHÁC với `DEAD`.

## Dispatch — 2 Explore subagents song song

Mỗi subagent ghi lại **các đầu kênh quan sát được + cite**, KHÔNG tự kết luận wiring (merge mới chốt).

- **Subagent A — client trace** (`<client_path>`, range `<lo>–<hi>`):
  - Discover CMD enum file(s) client-side, filter to feature's range.
  - Cho MỖI CMD trong range, tìm + cite:
    - **send-site**: chỗ client thật sự build + gửi packet (callsite + OutPacket subclass). KHÔNG có → c2s thiếu đầu client.
    - **receive-handler**: chỗ client đăng ký nhận + decode. KHÔNG có → s2c thiếu đầu client.
    - payload schema request (nếu có send) — JSON data, no executable code fences.
  - **Controller (Pattern 19 — controllerId routing)**: với mọi CMD client GỬI, mở OutPacket ctor, ghi `controller:`. Rule: `setControllerId(N)` → `N`; **KHÔNG gọi → `1` (EXTENSION, framework default)**. Chỉ system packet set `(0)` (handshake/reconnect/logout/ping). Cite ctor line. KHÔNG suy từ cmd_id.
  - **RAW-WIRE (Pattern 18)** cho payload schema — full rule + format ở `protocol.template.yaml` mục Payload schemas; lý do ở Case 6 `references/lessons-learned.md`.
  - Cross-range CMD → ghi `⚠ cross-range — owner: <range>`, KHÔNG follow.

- **Subagent B — server trace** (`<server_path>`, range `<lo>–<hi>`):
  - Discover CMD enum file(s) server-side, filter to feature's range.
  - Cho MỖI CMD trong range, tìm + cite:
    - **handler dispatch**: CMD → handler class (chứng cứ server NHẬN request). KHÔNG có → c2s thiếu đầu server.
    - **response-writer**: chỗ server viết response (chứng cứ server GỬI). KHÔNG có → s2c thiếu đầu server.
    - payload schema response (nếu có writer) — JSON data.
  - **Multi-packet (Pattern 6)**: handler emit response > 1 lần → ghi split-packet design (per-packet shape + trigger + order).
  - **Fan-in (Pattern 17)**: với response-writer, liệt kê TẤT CẢ callsite + phân loại `(production)`/`(cheat/QA)`/`(internal scheduled)`/`(external callback)`. Writer trong event handler → grep `dispatchEvent`/`fire`/`emit` cùng event type. Data class wrap event param ở namespace framework → check như external-callback source.
  - **RAW-WIRE (Pattern 18)** cho response payload — same rule.
  - Cross-range CMD → ghi `⚠ cross-range — owner: <range>`, KHÔNG follow.

## Merge — chốt `wiring` bằng cách đối chiếu A + B (ĐIỂM SỬA BUG)

Main agent gộp record A + B theo CMD ID. Với mỗi CMD, tính 4 đầu rồi suy `wiring`:

```
c2s_live = (A có send-site) AND (B có handler dispatch)
s2c_live = (B có response-writer) AND (A có receive-handler)
```

| c2s_live | s2c_live | `wiring` |
|---|---|---|
| ✓ | ✓ | `BOTH` |
| ✓ | ✗ | `C2S` |
| ✗ | ✓ | `S2C` |
| ✗ | ✗ | `DEAD` |

- **CẤM** lấy `wiring` từ một phía. Vd B thấy handler + writer nhưng A KHÔNG thấy send + KHÔNG thấy receive → `c2s_live=✗`, `s2c_live=✗` → **`DEAD`**, KHÔNG phải `BOTH`. (Đây là Case 7: server wired nhưng client dormant.)
- `DEAD` → KHÔNG ghi fields/controller. `note` mang chứng cứ: kênh nào thiếu đầu nào + cite + giả thuyết (vd "client lấy bằng cmd khác?").
- Render `templates/protocol.template.yaml` per CMD → write `<output_dir>/<feature>/protocol.yaml`.

## `note` — BẮT BUỘC mọi CMD, KHÔNG để trống

Mỗi CMD ghi `note` 1–2 câu: cmd LÀM GÌ + Ý NGHĨA nghiệp vụ (để downstream port/AI không thiếu context). KHÔNG chỉ lặp lại tên cmd. `DEAD` → note = chứng cứ chết.

## HARD RULE — Verify call chain (xem `references/lessons-learned.md`)

Mỗi CMD, BẮT BUỘC xác định + cite đủ 4 đầu để merge tính wiring:

- [ ] CMD constant có trong client enum + server enum?
- [ ] **Đầu client-send**: client có build+gửi packet + callsite path:line? (chứng cứ c2s phía client)
- [ ] **Controller** (Pattern 19): với CMD có client-send, đã ghi `controller:` từ OutPacket ctor? (`setControllerId(N)`→N; không gọi→1 EXTENSION). KHÔNG suy từ cmd_id.
- [ ] **Đầu client-receive**: client có register receive-handler path:line? (chứng cứ s2c phía client)
- [ ] **Đầu server-handler**: server có dispatch CMD này path:line? (chứng cứ c2s phía server)
- [ ] **Đầu server-writer**: server có response-writer path:line? (chứng cứ s2c phía server)
- [ ] **Merge wiring**: áp bảng 4-đầu ở trên. Thiếu đủ 2 kênh → `DEAD`. KHÔNG document flow assumed.
- [ ] **Multi-packet** (Pattern 6): handler emit response > 1 lần?
- [ ] **Fan-in** (Pattern 17): response-writer đã liệt kê TẤT CẢ callsite + phân loại nguồn?
- [ ] **Raw-wire** (Pattern 18): payload = enumeration `put<Type>`/`get<Type>` đúng thứ tự, nested writer inline xuống primitive, KHÔNG Object/DTO placeholder?
- [ ] `note` đã có, KHÔNG rỗng, giải thích ý nghĩa cmd?

Anti-pattern (chi tiết: `references/lessons-learned.md`):

- **Case 1 — Dormant CMD**: constant tồn tại ≠ flow wired. Verify đủ 4 đầu → thiếu → `DEAD`.
- **Case 2 — Two-way CMD missed**: cùng ID 2 chiều, 2 schema khác → c2s_live ∧ s2c_live → `BOTH` với fields_c2s + fields_s2c riêng.
- **Case 3 — Multi-packet dropped**: 1 handler emit nhiều lần → Pattern 6.
- **Case 4 — Mockup fabricate**: render bịa field → self-check mockup-guideline.
- **Case 5 — Fan-in miss**: response-writer chỉ thấy 1 callsite đầu → miss production source → Pattern 17.
- **Case 6 — Opaque Object payload**: trace dừng ở nested writer → Pattern 18 RAW-WIRE.
- **Case 7 — controllerId missed / assumed từ cmd_id**: GDD bỏ trống `controller` → port đoán "cmd nhỏ = system" → gửi sai controller → server im, login chết. Thực tế Cocos: chỉ handshake/logout/ping/reconnect `setControllerId(0)`; login + mọi game cmd KHÔNG gọi → default EXTENSION(1). Counter: Pattern 19 controller check + `controller` required cho C2S/BOTH.
- **Case 8 — wiring suy từ một phía**: server wired (handler+writer) → đoán `BOTH`, nhưng client KHÔNG send + KHÔNG receive → thực tế `DEAD`. Constant tồn tại / server đọc request ≠ client này gửi. Counter: merge bắt buộc đối chiếu 4 đầu A+B, không cho một phía quyết.

## Helper reader complexity (Pattern 9)

Mọi reader trong payload classify 6 dimensions (Param dep / Conditional reads / Side effects / Helper chain / Determinism / Encoding):
- 6/6 trivial → flatten inline vào `fields[]`, không ghi chú.
- ≥ 1 non-trivial → vẫn flatten primitive put-call vào `fields[]`, nhưng ghi điểm non-trivial (conditional/side-effect/encoding) vào `note` của đúng field. KHÔNG tạo sub-section/table.

## Output contract (YAML)

Emit `<feature>/protocol.yaml` per `templates/protocol.template.yaml` + `schemas/protocol.schema.json`. Hard rules:
- required mỗi CMD: `id`, `cmd_id`, `wiring`, `note`. CHỈ các ô trong schema — thêm ô lạ = verifier L1 fail.
- `wiring` ∈ `{C2S, S2C, BOTH, DEAD}` (HOA, case-sensitive).
- `wiring: C2S|BOTH` → bắt buộc `controller`. `BOTH` → `fields_c2s` + `fields_s2c`. `C2S|S2C` → `fields` (cho rỗng).
- `wiring: DEAD` → CẤM fields*/controller; `note` mang chứng cứ + cite.
- **cite nằm TRONG từng field/group** (mỗi field/group có `cite` riêng), KHÔNG có cite ngoài cùng cho CMD.
- KHÔNG bịa id/field không có trong source → `[⚠ UNCERTAIN]` trong `cite` nếu chưa chắc, không tự fill.
- **Leaf type primitive-only** (`int|long|short|byte|float|double|string|bool`). `putFloat`→`float` (4B), `putDouble`→`double` (8B) — KHÔNG gán nhầm sang int/long (lệch byte width = desync silent). Không có Object/DTO/list type.
- **Struct/list/conditional → dùng `group`, KHÔNG nhét vào `note`**:
  - Object/struct lồng KHÔNG lặp → inline leaf thẳng vào `fields[]` cha.
  - List 1 vòng → count (size-prefix) đứng trước + `group {repeat: <count_field>, fields:[...]}`.
  - Nested loop → group lồng group, mỗi tầng 1 count + `repeat`.
  - Conditional block → `group {when: <condition>, fields:[...]}`. Nhiều gate lồng → group lồng group.
  - `note` field-level chỉ cho encoding đặc biệt / provenance (`via <helper>`), KHÔNG mang structure.
