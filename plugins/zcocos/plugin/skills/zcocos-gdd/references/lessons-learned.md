# Lessons learned — anti-patterns đã xảy ra thật

Các case dưới đây là **lý do** tồn tại của HARD RULE trong SKILL.md (`KHÔNG suy diễn logic, BẮT BUỘC verify call chain` + `Bidirectional check` + `Multi-packet check`). Đọc khi cần hiểu **why** trước khi judge edge case.

## Case 1 — Dormant constant fooling the agent (2026-05)

**Project**: BitZero Java + Cocos2d-x JS card game.

**Triệu chứng**: Subagent thấy:
- Server folder `core/feature/bonusWebPayment/`
- Class `WebPaymentLoginTokenKeyHandler`
- Client constant `TOKEN_LOGIN_WEB_PAYMENT = 1008` trong `CmdDefine.js`

**Suy luận sai (subagent fabricate)**: "Client gửi CMD 1008 xin token, server reply, client cache, mở webview thanh toán."

**Thực tế**: Client KHÔNG handle CMD 1008 push, KHÔNG gửi CMD 1009, KHÔNG compose URL. Toàn bộ web payment client-side là **DEAD CODE / DORMANT** — có thể wired ở native layer ngoài JS hoặc legacy.

**Bài học**: Constant tồn tại ≠ feature wired. Grep id/constant của CMD khắp source để tìm **send call-site** + **receive handler** TRƯỚC khi document flow — tên class/hàm send vs receive là project-specific, tra `ARCHITECTURE.md § Network layer`, KHÔNG assume convention tên cố định. Thiếu cả 2 kênh (send+receive) → `wiring: DEAD` + `note` mang chứng cứ, KHÔNG document flow.

## Case 2 — Bidirectional CMD assumed one-way (2026-05)

**Triệu chứng**: Subagent thấy `CmdSendIAPAndroid` (CMD 8000) ở client → kết luận "CMD 8000 là C→S only" → gộp response vào CMD push generic gần đó (`CMD 8002 PAYMENT_UPDATE`).

**Thực tế**: Server reply chính CMD 8000 (cùng ID) với payload echo back `purchase + reward + transactions` để client gọi `consumePurchase` native. Tức là **cùng 1 CMD ID đi cả 2 chiều với 2 payload schema khác nhau**.

**Hậu quả nếu để lọt**: AI port code đợi response ở CMD 8002 → vô hạn. IAP flow đứng. Google Play/App Store transactions leak (pending forever, user mất tiền không nhận được).

**Bài học**: Với MỖI CMD, bắt buộc grep CẢ 2 kênh (4 đầu), không dừng ở hướng đầu tiên thấy:
- c2s: client có **send call-site** + server có **handler nhận** cùng cmd ID
- s2c: server có **response writer** (cùng ID) + client có **receive handler**

Tên class/hàm send/handler/writer/receive là project-specific — tra `ARCHITECTURE.md § Network layer`, KHÔNG assume convention tên cố định. Cả 2 kênh sống → `wiring: BOTH`, document **2 payload schema RIÊNG** (`fields_c2s` + `fields_s2c`).

## Case 3 — Multi-packet response design ignored (2026-05)

**Triệu chứng**: Server handler IAP iOS có method dài, subagent đọc lướt → document chỉ 1 response packet.

**Thực tế**: Method emit response `send<Response>` **2 lần** trong cùng 1 method:
- Packet A: `listSuccessTrans` (transactions thành công cần ACK)
- Packet B: `listFailTrans` (transactions fail cần discard)

Mỗi packet có error code khác, client callback fires 2 lần, xử lý độc lập.

**Hậu quả nếu để lọt**: Client port mới chỉ wait 1 packet → packet thứ 2 bị drop → fail transactions không được clean up → store retry vô tận.

**Bài học**: Đọc handler method body **đếm số lần emit response**. Nếu > 1 → document **split-packet design**: list từng packet, điều kiện trigger, payload riêng, note client callback fires N lần.

## Case 5 — Trigger source fan-in bị miss (server push CMD)

**Triệu chứng**: Với CMD `S→C only` (hoặc nửa S→C của bidirectional), trace subagent tìm response writer, grep ngược 1 cấp → thấy 1 callsite duy nhất gọi writer (vd 1 admin/cheat helper, hoặc 1 internal route) → ghi callsite đó là "Server trigger" và dừng.

**Thực tế**: Response writer được dispatch theo pattern **fan-in qua event bus**:

1. N nguồn dispatch cùng 1 event type (vd 1 production source + 1 admin/test source + 1 internal scheduled source).
2. 1 event handler subscribe event type đó → handle xong gọi response writer.
3. Subagent đi xuôi từ writer → thấy event handler → thấy 1 dispatch callsite gần nhất → miss các source khác.

Source production thường là **external service callback** wrapped bởi data class trong **framework namespace** (không thuộc project namespace) — dễ skip vì subagent chỉ scan project folder.

**Nguyên nhân lọt**:
- Đi xuôi 1 chiều từ writer → handler → dispatch callsite đầu tiên thấy. Không fan-out.
- Bỏ qua framework data class (out-of-project namespace) wrap external callback → "production source vô hình" trong project source tree.
- Không phân biệt **production vs cheat/QA vs internal** trong cùng 1 list dispatch sites.

**Hậu quả nếu để lọt**: AI port engine mới chỉ implement nhánh đã ghi (vd cheat path) → production flow chết hoàn toàn → user trigger từ ngoài (callback, external service) nhận nothing.

**Bài học**: Với MỖI CMD `S→C only` hoặc bidirectional có response writer, BẮT BUỘC:

1. **Liệt kê TẤT CẢ callsite của response writer**, không chỉ cái đầu tiên gặp. Nếu writer được gọi bên trong 1 event handler / listener:
2. **Fan-in scan**: grep tất cả `dispatchEvent` / `dispatchImmediateEvent` / `fire` / `emit` cho cùng event type → mỗi callsite là 1 trigger source độc lập.
3. **Framework-namespace sweep**: cho event handler subscribe 1 event type, grep cả data class wrap event param. Nếu data class nằm trong namespace framework/library (không phải project) mà KHÔNG có constructor callsite trong project → flag "external callback wrapped by framework" và document như production source.
4. **Phân loại rõ trigger sources** trong trace: `(production)` / `(cheat/QA)` / `(internal scheduled)` / `(external callback)`. Không gộp chung 1 dòng "Server trigger".

**Pattern liên quan**: Pattern 17 "Event-driven response trigger (fan-in)" — server push CMD có thể bị trigger bởi N source khác nhau qua event bus; thiếu fan-in scan = miss production path.

---

## Case 6 — Opaque Object trong payload schema → packet wire format lệch (2026-05-18)

**Project**: laviuda-client / offer_system (CMD 4123 `RESPONSE_OFFER_BUY_COMBO_ITEM`).

**Triệu chứng**: Trace subagent ghi payload S→C của CMD 4123 dạng:

```json
{
  "data": {
    "listOffer": [
      {
        "index": "int",
        "parentId": "string",
        "(nested OfferComboItemData fields)": "see entities.yaml"
      }
    ],
    ...
  }
}
```

→ Object `OfferComboItemData` được reference như opaque type, không enumerate từng `put<Type>` call thực tế của `OfferComboItemData.pack(buf)`.

**Hậu quả khi LLM downstream consume schema**:

- Step 4 (entities.yaml) và Step port engine mới đọc schema này, KHÔNG biết `OfferComboItemData.pack()` thực sự put gì → LLM fabricate structure từ field declaration của class (training-style inference).
- Field declaration ≠ wire format: class có thể có field không put, có thể put field theo thứ tự khác declaration, có thể put computed value, có thể conditional put.
- Port output → encoder/decoder lệch byte order với server gốc → **packet client/server desync** → CMD 4123 broken hoàn toàn. Lỗi NGHIÊM TRỌNG vì silent: server vẫn send, client vẫn nhận bytes, decode "thành công" nhưng field values rác.

**Nguyên nhân lọt**:

- Subagent thấy `obj.pack(buf)` call trong writer parent → kết luận "Object đã được document elsewhere, link sang đó là đủ".
- Không nhận ra: wire format = SEQUENCE OF PUT CALLS, không phải class shape. Hai thông tin orthogonal.
- "see entities.yaml" là escape hatch dễ dùng → subagent default về đó khi gặp nested writer.

**Bài học**:

- Payload schema BẮT BUỘC là enumeration raw API calls (`putInt` / `putUTF` / `putLong` / `writeShort` / ...) của writer method body, theo đúng thứ tự call.
- Mỗi nested `obj.pack(buf)` / `obj.writeTo(out)` / `MsgService.write<X>(buf, obj)` → MỞ method ra, inline recursively các put call vào schema parent. Lặp đến khi chỉ còn primitive.
- Helper dùng chung nhiều CMD vẫn inline (kèm note `(via XxxData.pack — cite path:line)`) để porter biết refactor sau, nhưng schema phải tự đủ cho porter implement encoder/decoder mà không cần đọc file khác.
- "see entities.yaml" CẤM dùng trong Payload schemas. entities.yaml document **runtime entity shape** (class field set, persistence, semantics) — khác hoàn toàn wire format.
- Loop / size-prefix / conditional write phải note inline (prefix encoding, condition expression).

**Pattern liên quan**: Pattern 18 "Raw-wire payload trace" — schema = sequence of put/get calls; nested writer = inline recursively; class shape ≠ wire format.

---

## Case 7 — controllerId bỏ trống / đoán từ cmd_id → server im (2026-05-21)

**Triệu chứng**: Port login chạy được tới handshake (CMD 0) nhưng gửi CMD 1 USER_LOGIN xong server KHÔNG phản hồi. Probe live: login trên controller SYSTEM(0) → im; trên EXTENSION(1) → server trả login OK 2152 bytes.

**Thực tế**: `protocol.yaml` GDD KHÔNG ghi `controller` (template để "optional"). Step trace cũng không yêu cầu lấy controllerId. Người port thấy CMD 1 là số nhỏ nên suy "system" → gửi controller 0. Nhưng Cocos `CmdSendLogin` **không gọi `setControllerId()`** → fr.OutPacket default = **EXTENSION(1)**. Chỉ handshake/reconnect/logout/ping mới `setControllerId(0)`; login + mọi game cmd (CmdSendGetPlayerInfo...) dùng default 1.

**Verify**: grep `setControllerId` toàn client — 4 callsite `(0)` (đều system cmd), game packet không gọi. Probe TCP thẳng vào server: cùng payload, EXTENSION(1) được nhận, SYSTEM(0) bị drop.

**Bài học**:
- `controller` (controllerId) là field WIRE bắt buộc cho mọi CMD client GỬI — KHÔNG suy được từ cmd_id range.
- Lấy từ OutPacket ctor: `setControllerId(N)` → N; không gọi → **1 (EXTENSION default)**.
- Wrong controller = server drop im lặng (không error, không response) → cực khó debug downstream.

**Pattern liên quan**: Pattern 19 "ControllerId routing" — trace OutPacket ctor's `setControllerId`/absence; schema bắt `controller` required cho `wiring` C2S/BOTH; cite-audit (Step 3) mở cite ctor xác minh controller.

---

## Case 8 — Fabricated live flow (2026-05)

**Triệu chứng**: ui.yaml liệt kê 1 surface là live + reaction emit 1 command; protocol/flows/wiring/code/art nhân theo.

**Thực tế**: surface đó **không bao giờ được tạo/`new`** ở đâu (chỉ có file source + listener) → dead UI; command đó **không có chỗ client gửi** (chỉ là constant trong bảng id) → dormant. Cả 2 bị model như live.

**Nguyên nhân lọt**:
- ui-trace enumerate surface theo "file source tồn tại + có listener", KHÔNG xác minh có instantiate.
- `cite` trỏ dòng có thật (declaration/listener) → cite-resolve PASS → tưởng đã verify. **cite resolve ≠ liveness; file tồn tại ≠ live.**
- ui step không reconcile với `wiring` protocol (command `DEAD`/không-gửi-được nhưng ui vẫn emit như gửi).
- downstream chỉ enforce fidelity-1:1 với GDD → nhân bản nguyên xi.

**Hậu quả nếu để lọt**: port sinh packet/wiring/scene/test cho UI + command CHẾT — code xanh, review pass, runtime không bao giờ chạy → đánh lừa người port rằng feature đã có.

**Bài học**:
- UI step: chỉ liệt kê surface khi đọc source xác minh có chỗ instantiate/hiển thị thật (lần cả alias/factory); không có → `dropped[]`.
- Protocol step: `wiring` chốt bằng đối chiếu 4 đầu A+B; chỉ `C2S`/`BOTH` khi có chỗ client gửi thật; thiếu cả 2 kênh → `DEAD`.
- UI step đối chiếu mỗi reaction-giống-gửi với `wiring` thật trong protocol.yaml.
- Liveness = ĐỌC SOURCE (agent phán vì hiểu engine), KHÔNG suy từ tồn tại file/constant, KHÔNG dựa cite-resolve.

---

## Case 4 — Mockup HTML fabricate field từ training (2026-05-11)

**Triệu chứng**: Main agent render flow IAP CMD 8000 thành HTML mockup. HTML hiển thị field `transactions[]` trong payload với cấu trúc plausible.

**Thực tế**: Doc nguồn KHÔNG có field `transactions[]`. Field này được fabricate từ training knowledge của LLM về IAP flow chung.

**Verify**: Đọc source `<client>` và `<server>` → confirm doc đã đúng (field thực tế là `purchaseData`, không phải `transactions[]`).

**Bài học**:
- Mockup gen TÁCH thành subagent isolated, không inherit context conversation → ngăn fabrication.
- Subagent CHỈ Read 2 file (guideline + doc), Write 1 file (output). Không Read source code, không Read doc khác.
- Self-check mandatory: extract identifiers trong `<code>` tag, grep ngược trong markdown nguồn, remove/flag identifier không tìm thấy.

---

## Pattern xuyên suốt: LLM fabricate khi gặp domain quen

Cả 4 case đều cùng 1 nguyên nhân gốc: **Khi gặp domain LLM có training (IAP/auth/payment/socket protocol), agent có xu hướng fill bằng kiến thức chung thay vì verify từ source.**

→ Defensive design của skill:
- HARD RULE verify call chain (counter Case 1, 2)
- Multi-packet check (counter Case 3)
- Subagent isolated cho mockup gen (counter Case 4)
- Controller check + `controller` required cho C2S/BOTH (counter Case 7)
- "KHÔNG suy diễn từ tên/số CMD + tên handler + controllerId từ cmd_id" (counter all)

Khi extend skill cho stack mới, áp dụng cùng nguyên tắc: **identify nơi LLM dễ fabricate** (auth flow, payment, well-known protocol, framework convention) → add explicit verify checklist tương ứng.
