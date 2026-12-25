# /zgodot:polish

Kích hoạt `zgodot:polish` agent để thực hiện polish phase cho một tính năng.

## Cách dùng

```
/zgodot-polish {feature}
/zgodot-polish shop
/zgodot-polish battle-result
```

## Hành động

Đọc file agent tại `{plugin_dir}/agents/zgodot-polish.md` và thực hiện đúng pipeline được mô tả:

1. Kiểm tra `specs/{feature}/checklist.yml` — art phase phải done trước
2. Chạy lần lượt: `zgodot-polish-spec` → `zgodot-polish-e2e` → `zgodot-polish-test` → `zgodot-polish-review` → `zgodot-polish-grader`
3. Ghi output vào `specs/{feature}/polish/`
4. Nếu PASS: ghi `specs/logchange/` entry

Nếu user không cung cấp `{feature}`, hỏi: "Bạn muốn polish tính năng nào?"
Nếu art chưa done, báo: "Art phase chưa hoàn thành. Hãy chạy `/zgodot-art {feature}` trước."
