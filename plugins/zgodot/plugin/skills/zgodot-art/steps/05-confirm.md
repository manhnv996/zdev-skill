# step 5 — confirm (gate)

## mục tiêu

Main agent tóm tắt suggestion trong conversation, hỏi user approve trước khi lên plan. Không tạo file. Hard gate — không đi tiếp khi chưa có approve.

## đọc vào

```
specs/{feature}/art/art-suggest.md
specs/{feature}/design/flow.md
```

## thực hiện

Main agent (orchestrator) thực hiện bước này — **không gọi sub-skill, không tạo file**.

### bước 1 — hiển thị tóm tắt trong conversation

Format hiển thị gọn, dễ đọc:

```
Kế hoạch art cho `{feature}`:

Scenes: X scenes — [tên từng scene]
Nodes: Y nodes tổng — [tóm tắt cây, chỉ tên + type]
Flow: IDLE → LOADING → EMPTY/ERROR  (hoặc flow thực tế từ flow.md)
Animations: panel_open, panel_close, spinner_spin, ...

⚠️ Cần chú ý:
- [Chỉ list nếu có OPTIMIZATION_TIPS 🔴 hoặc điểm đặc biệt]
- [Bỏ qua nếu không có gì đặc biệt]

Approve để tiếp tục lên plan, hoặc cho biết cần chỉnh gì.
```

**Quy tắc hiển thị:**
- Flow states: dùng ký hiệu `→` cho dễ đọc
- Node tree: chỉ level 1-2, sub-scenes ghi `← sub-scene`
- Không show bảng, không show TWEEN details — đó là chi tiết của plan
- Chỉ highlight `⚠️` khi có 🔴 tip hoặc multi-scene phức tạp

### bước 2 — xử lý feedback

Nếu user **approve** → đọc tiếp step 06.

Nếu user **yêu cầu chỉnh** → update thẳng vào `art-suggest.md` → hiển thị lại tóm tắt → hỏi lại.

Lặp cho đến khi approve. Không giới hạn số lần chỉnh.

## dừng nếu

- User không phản hồi → chờ, không tự tiến
- User reject nhưng không nói chỉnh gì → hỏi: "Bạn muốn chỉnh điểm nào?"

**→ tiếp theo: steps/06-plan.md**
