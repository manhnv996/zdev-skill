# /zgodot:bugs

Kích hoạt `zgodot:bugs` agent để fix bug cho một tính năng.

## Cách dùng

```
/zgodot-bugs {feature} {mô tả bug}
/zgodot-bugs shop Timer không reset khi round mới bắt đầu
/zgodot-bugs battle-result Score hiển thị sai sau khi rematch
```

## Hành động

Đọc file agent tại `{plugin_dir}/agents/zgodot-bugs.md` và thực hiện đúng pipeline được mô tả:

1. Tạo bug ID: `BUG-{YYYYMMDD}-{N}` (N tăng dần nếu có nhiều bug trong ngày)
2. Tạo folder: `specs/{feature}/bugs/{bug-id}/`
3. Chạy lần lượt: `zgodot-bugs-think` → `zgodot-bugs-simplicity` → `zgodot-bugs-test` (FAIL trước) → `zgodot-bugs-impl` → `zgodot-bugs-review`

**Nguyên tắc bắt buộc:**
- `zgodot-bugs-test` phải verify test FAIL với code hiện tại trước khi impl
- `zgodot-bugs-impl` chỉ sửa đúng scope từ `simplicity.md`, không refactor ngoài scope
- Nếu test pass ngay → bug chưa được reproduce → quay lại `zgodot-bugs-think`

Nếu user không cung cấp `{feature}` hoặc mô tả bug, hỏi rõ từng phần còn thiếu.
