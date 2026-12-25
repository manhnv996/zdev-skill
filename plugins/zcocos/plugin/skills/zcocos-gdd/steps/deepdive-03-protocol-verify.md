# Deep-dive Step 3 — Verify phase: cite-evidence audit (per CMD)

Bước này **đọc cite của từng CMD** và dùng cite làm bằng chứng: nếu một field/cmd được ghi mà cite KHÔNG dẫn tới source thật chứa nó → đó là **bịa**. Vì mọi field của 1 packet đến từ **một writer/reader method**, mở đúng method tại cite bắt được cả **bịa** (ghi cái không có) lẫn **sót** (method có put/get chưa ghi).

## Dispatch — 1 Explore subagent (cite-audit)

Input: `protocol.yaml` (đã viết ở Step 2) + read access `<client_path>` / `<server_path>`.

Cho **mỗi CMD** trong `protocol.yaml`:

1. **Anti-fabrication (field-level)** — mở cite của TỪNG field/group. Cited `file:line` phải chứa đúng `put<Type>`/`get<Type>` (hoặc writer/reader) khớp `name` + `type`. Không khớp / line không liên quan → `✗ FABRICATED — <field>`.
2. **Anti-omission (per-method, gần như free vì đã ở trong method)** — tại cite của writer/reader, đọc trọn method đó, liệt kê MỌI put/get call. Mỗi call phải xuất hiện trong `fields` đúng thứ tự. Method có call chưa ghi → `⚠ DROPPED-FIELD — <call> tại <file:line>`. Thứ tự lệch → `✗ ORDER — <field>`.
3. **Wiring evidence (4 đầu)** — xác minh các đầu mà `wiring` ngụ ý đều có cite thật:
   - `C2S`/`BOTH` → mở cite client send-site + server handler. Thiếu thật → `✗ WIRING-MISMATCH — c2s claimed, <đầu> missing`.
   - `S2C`/`BOTH` → mở cite server writer + client receive-handler. Thiếu thật → `✗ WIRING-MISMATCH — s2c claimed, <đầu> missing`.
   - `DEAD` → mở cite chứng cứ trong `note`; xác nhận đúng là thiếu đầu (KHÔNG bịa thành sống). Nếu thực ra có đủ đầu → `✗ WIRING-MISMATCH — should not be DEAD`.
   - `controller` (C2S/BOTH) → cite OutPacket ctor có thật; `setControllerId(0)` chỉ cho system packet.
4. **Note đủ dày** — `note` tồn tại, KHÔNG rỗng, KHÔNG chỉ lặp tên cmd / placeholder. Giải thích cmd làm gì + ý nghĩa. Rỗng/sáo → `⚠ THIN-NOTE`.

## Annotate in-place

Main agent áp kết quả, **annotate mỗi CMD section** với badge:

- `✓ CITE-OK` — mọi field cite dẫn tới source thật, không sót call trong method, wiring đủ đầu, note đủ dày.
- `✗ FABRICATED` / `✗ ORDER` / `✗ WIRING-MISMATCH` — surface chi tiết + cite để human adjudicate. Main agent sửa lại protocol.yaml theo source (không tự đoán winner), re-render, re-audit CMD đó.
- `⚠ DROPPED-FIELD` / `⚠ THIN-NOTE` — bổ sung từ source rồi re-audit. KHÔNG bịa để làm im flag.

**Human review gate**: Print "Step 3 cite-audit xong. protocol.yaml tại `<path>` đã annotate (✓ CITE-OK / ✗ / ⚠ + N issue). Reply `ok` để tiếp Step 4 (entities.yaml)." Wait.
