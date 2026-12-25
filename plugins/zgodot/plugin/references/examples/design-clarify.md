# design-clarify — Example & Reference

File này minh họa:
1. Cấu trúc đầy đủ của `docs/designs/{feature}/overview.md`
2. Những điểm hay bị thiếu trước khi gen PDG
3. Vòng hỏi-đáp mẫu giữa AI và user

---

## Phần 1 — Cấu trúc đầy đủ của `overview.md`

Đây là template chuẩn. Mỗi section phải trả lời được câu hỏi cụ thể — không để trống, không ghi "TBD" ở những mục bắt buộc.

```markdown
# {Feature} — Overview

## Mục tiêu
<!-- BẮT BUỘC. Trả lời: Tính năng giải quyết vấn đề gì? Ai dùng? Khi nào? -->
<!-- Ví dụ: -->
Cho phép người chơi xem lịch sử giao dịch xu trong 30 ngày gần nhất,
kiểm tra số dư hiện tại, và nạp xu qua các kênh thanh toán.
Dùng trong lobby — người chơi tự mở, không phải flow tự động.

## Flows chính
<!-- BẮT BUỘC. Liệt kê theo thứ tự user thực hiện. Mỗi flow là 1 hành trình hoàn chỉnh. -->
<!-- Phải cover: mở → tương tác → đóng. -->
1. Mở panel → load lịch sử → hiện danh sách giao dịch (state: LOADING → IDLE)
2. Cuộn danh sách → load thêm khi scroll đến cuối (pagination)
3. Chọn giao dịch → hiện popup chi tiết
4. Nhấn "Nạp xu" → mở flow nạp (tách biệt, không xử lý trong panel này)
5. Đóng panel → trả về lobby

## Edge cases
<!-- BẮT BUỘC. Phải cover: không có data, lỗi mạng, thao tác nhanh, data cũ. -->
- Không có giao dịch nào: hiện empty state với text "Chưa có giao dịch", không blank
- Load thất bại (timeout / lỗi server): hiện error state với nút "Thử lại"
- Mở panel → đóng trước khi load xong: hủy request, không crash
- Scroll nhanh đến cuối khi đang load thêm: debounce, không gọi API 2 lần
- Số xu âm (lỗi server): hiện "—" thay vì số âm, log warning
- Panel mở khi offline: hiện cached data (nếu có) + banner "Đang offline"

## Constraints
<!-- BẮT BUỘC. Giới hạn số lượng, performance, Godot version, màn hình. -->
- Godot 4.2+, mobile-first (tỷ lệ 9:16), hỗ trợ tablet 4:3
- Hiển thị tối đa 20 item/trang, load thêm khi scroll
- Panel phải open < 300ms (data load async, skeleton hiện trước)
- Không giữ data sau khi queue_free (không cache ở node, cache ở WalletService)
- Không block main thread khi parse response

## Dependencies
<!-- BẮT BUỘC. Tên module, path, lý do dùng. -->
- `res://modules/wallet/wallet_service.gd` — đọc balance, lịch sử giao dịch
- `res://modules/network/http_client.gd` — gọi API
- `res://ui/components/scroll_list/scroll_list.tscn` — reuse component cuộn có sẵn
- `res://ui/components/popup/popup.tscn` — popup chi tiết giao dịch
- `res://modules/analytics/analytics.gd` — log event mở/đóng panel

## Config (exported vars)
<!-- Ghi những gì cần tuning qua Inspector mà không cần sửa code. -->
<!-- Nếu không có: ghi "Không có". Đừng để trống. -->
- `page_size: int = 20` — số item mỗi trang
- `load_timeout_sec: float = 10.0` — giây trước khi hiện error
- `cache_ttl_sec: float = 30.0` — thời gian cache balance (tính ở WalletService)

## Protocol (client ↔ server)
<!-- BẮT BUỘC nếu có network call. Tên command/event, payload, khi nào gửi/nhận. -->
<!-- Nếu pure client-side: ghi "Không có network call". -->
- **Request** `wallet_history_req`: `{ user_id, page, page_size }` — gửi khi mở panel hoặc load thêm
- **Response** `wallet_history_res`: `{ items: [{tx_id, type, amount, timestamp}], has_more: bool }`
- **Error** `wallet_history_err`: `{ error_code: String }` — xem bảng error_codes
- **Request** `wallet_balance_req`: `{ user_id }` — gửi khi mở panel
- **Response** `wallet_balance_res`: `{ balance: int }`

### Error codes
| Code | Nghĩa | Hành động client |
|------|-------|-----------------|
| ERR_AUTH | Token hết hạn | Redirect về login |
| ERR_RATE_LIMIT | Gọi quá nhanh | Hiện "Vui lòng chờ", retry sau 3s |
| ERR_SERVER | Lỗi server | Hiện error state, nút retry |

## UI / Visual
<!-- Mô tả ngắn layout, không cần pixel. Art agent đọc để gen scene tree. -->
<!-- BẮT BUỘC nếu có UI. Ghi rõ: full-screen hay popup, anchor, z-order. -->
- Full-screen panel (CanvasLayer layer=10), slide-in từ phải
- Header: icon ví + "Lịch sử giao dịch" + nút X
- Balance bar: số xu hiện tại (lớn) + nút "Nạp xu"
- Body: danh sách cuộn dọc, mỗi item gồm icon type + mô tả + số tiền + timestamp
- Item màu xanh nếu amount > 0 (nhận), màu đỏ nếu amount < 0 (chi)
- Footer: loading spinner khi load thêm

## TBD
<!-- Ghi những điểm chưa confirm. Gen PDG vẫn chạy được với TBD ở đây,
     nhưng TBD ở Flows/Edge cases/Protocol thì phải clarify trước. -->
- Có cho phép filter theo loại giao dịch không? (hiện tạm bỏ)
- Animation slide-in: duration bao nhiêu ms? (hỏi art team)
- Màu sắc icon từng loại giao dịch: chờ asset từ designer
```

---

## Phần 2 — Checklist "đủ để gen PDG"

Trước khi gen, AI tự kiểm tra từng mục. Chỉ cần 1 mục BẮT BUỘC còn trống/mờ thì phải clarify.

### Nhóm BẮT BUỘC (thiếu → không gen được)

| # | Mục | Câu hỏi kiểm tra |
|---|-----|-----------------|
| 1 | **Mục tiêu** | Tính năng làm gì? Ai dùng? Khi nào trigger? |
| 2 | **Flows chính** | Có ≥1 flow hoàn chỉnh từ mở đến đóng không? |
| 3 | **Edge cases** | Có xử lý: không có data, lỗi mạng, thao tác nhanh? |
| 4 | **Dependencies** | Biết cần module nào? Path đã đúng trong project chưa? |
| 5 | **Protocol** | Nếu có network: biết tên cmd/event và payload? |
| 6 | **UI layout** | Art agent có đủ để dựng scene tree sơ bộ không? |

### Nhóm CÓ THỂ TBD (không chặn gen, nhưng nên có)

| # | Mục | Ghi chú |
|---|-----|---------|
| 7 | Constraints chi tiết | Mặc định dùng convention của project |
| 8 | Config / exported vars | Gen sẽ đặt giá trị mặc định hợp lý |
| 9 | Animation, màu sắc | Art team bổ sung sau |
| 10 | Error codes đầy đủ | Gen scenario "generic error" trước, bổ sung sau |

---

## Phần 3 — Những điểm hay bị thiếu nhất

Đây là danh sách các thiếu sót thường gặp trong thực tế, kèm cách khắc phục:

### T1 — Flows mô tả kết quả, không mô tả hành trình

**Thiếu:**
```
Flow: User xem lịch sử giao dịch
```

**Đủ:**
```
1. User nhấn icon ví ở lobby → Panel slide in từ phải
2. Panel hiện skeleton loading → gọi wallet_history_req
3. Response về → render danh sách, hiện balance
4. User cuộn xuống cuối → load thêm page tiếp theo
5. User nhấn X → panel slide out → queue_free
```

### T2 — Edge cases chỉ liệt kê tình huống, không nói hành vi mong đợi

**Thiếu:**
```
- Không có data
- Lỗi mạng
```

**Đủ:**
```
- Không có data: hiện empty state với text "Chưa có giao dịch", nút "Nạp xu"
- Lỗi mạng timeout: sau 10s hiện error label + nút "Thử lại", giữ nguyên panel
```

### T3 — Dependencies ghi tên module không có trong project

**Thiếu:**
```
- WalletManager (module quản lý ví)
```

**Đủ:**
```
- `res://modules/wallet/wallet_service.gd` — đọc qua WalletService.get_history(page)
```

*Luôn dùng path thực tế trong project, không ghi tên abstract.*

### T4 — Protocol mô tả mơ hồ, thiếu payload

**Thiếu:**
```
- Gửi request lấy lịch sử
- Nhận response về danh sách
```

**Đủ:**
```
- Request: wallet_history_req { user_id: String, page: int, page_size: int }
- Response: wallet_history_res { items: Array[TxItem], has_more: bool, total: int }
```

### T5 — UI không rõ loại container, anchor, z-order

**Thiếu:**
```
- Có header, body, footer
```

**Đủ:**
```
- Full-screen Control, anchor = FULL_RECT, CanvasLayer layer=10
- Header: HBoxContainer (icon + title Label + BtnClose TextureButton)
- Body: ScrollContainer > VBoxContainer (chứa các TxItem instance)
- Footer: CenterContainer > AnimatedSprite2D (spinner, ẩn khi không load)
```

### T6 — Constraints bị nhầm với requirements

**Thiếu (đây là requirement, không phải constraint):**
```
- Phải hiện đủ thông tin giao dịch
```

**Đủ (constraints đúng nghĩa — giới hạn kỹ thuật):**
```
- Tối đa 20 item/page (pagination)
- Open time < 300ms (skeleton trước, data async)
- Godot 4.2+, mobile 9:16
- Không block main thread
```

---

## Phần 4 — Vòng hỏi-đáp mẫu

### Tình huống: docs chưa có gì, user chỉ nói "làm panel ví"

**AI hỏi (gộp 1 lần):**

```
Tôi sẽ setup docs cho tính năng wallet-panel. Cần làm rõ một số điểm:

1. [Mục tiêu] Panel này user mở khi nào? Từ đâu? Làm được gì trong đó
   (xem balance, lịch sử, nạp xu, hay cả 3)?

2. [Flows] Sau khi mở panel, user có thể làm những thao tác gì?
   Ví dụ: cuộn danh sách, lọc, chọn item, nhấn nút nào?

3. [Edge cases] Nếu không có lịch sử giao dịch → hiện gì?
   Nếu mạng chậm/lỗi → panel xử lý thế nào?

4. [Protocol] Panel có gọi server để lấy data không?
   Nếu có, đã có API spec chưa hay cần define?

5. [Dependencies] Đã có module nào xử lý ví (balance, lịch sử) chưa?
   Path trong project là gì?

6. [UI] Panel full-screen hay popup nhỏ? Slide-in từ đâu?

Nếu chưa biết → cứ để TBD, tôi ghi vào docs và bổ sung sau.
```

**User trả lời:**

```
- Full-screen, mở từ icon ví ở lobby header, slide từ phải
- Xem balance + lịch sử 30 ngày, nút nạp xu (mở flow riêng)
- Không có history → hiện "Chưa có giao dịch"
- Lỗi mạng → hiện nút retry
- Có WalletService ở res://modules/wallet/wallet_service.gd
- API chưa có, cần define
- Protocol: TBD (chờ backend)
```

**AI ghi vào `docs/designs/wallet-panel/overview.md`** — điền đủ các section đã biết, để TBD đúng chỗ:

```markdown
## Protocol
TBD — backend chưa có API spec. Gen sẽ đặt placeholder, cần confirm trước code phase.

## TBD
- Protocol: tên command/event, payload cụ thể — chờ backend
- Nạp xu flow: link sang feature nào? (wallet-topup?)
```

**AI báo xong:**

```
Đã tạo docs/designs/wallet-panel/overview.md

Đủ để gen PDG:
  ✓ Mục tiêu, flows chính, edge cases, UI, dependencies

TBD (không chặn gen):
  - Protocol (2 items) — sẽ cần confirm trước code phase

→ Tiến hành gen PDG.
```

---

## Phần 5 — Tình huống docs đã có nhưng còn mờ

**Docs có sẵn:**
```markdown
## Flows chính
1. User mở panel
2. Xem danh sách
3. Chọn item
4. Đóng panel
```

**AI nhận ra thiếu:** không rõ "mở panel" trigger từ đâu, "chọn item" dẫn đến đâu, không có loading state.

**AI hỏi (chỉ phần thiếu):**
```
Tôi đọc docs wallet-panel. Flows đã có nhưng cần làm rõ 2 điểm:

1. [Flows — trigger] "Mở panel" từ đâu? Nút gì, scene nào?

2. [Flows — kết quả] "Chọn item" → xảy ra gì tiếp theo?
   Hiện popup chi tiết? Hay dismiss panel và làm gì đó ở parent?

Những phần khác (edge cases, UI, dependencies) đã đủ.
```

---

## Tóm tắt quy tắc

| Quy tắc | Lý do |
|---------|-------|
| Chỉ hỏi 1 lần, gộp tất cả câu hỏi | Tránh back-and-forth nhiều vòng |
| Không hỏi lại những gì đã có trong docs | Gây phiền, mất thời gian user |
| TBD ở Flows/Edge cases → phải clarify | design-gen không thể gen placeholder cho behavior |
| TBD ở Config/Animation/Colors → chấp nhận | Gen sẽ đặt default hợp lý |
| Dùng path thực tế trong project cho dependencies | AI gen code dùng đúng path ngay |
| Protocol TBD → gen placeholder, flag rõ | Không chặn design phase, chặn code phase |
