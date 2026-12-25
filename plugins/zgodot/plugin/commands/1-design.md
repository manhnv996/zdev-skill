# /zgodot:design

Kích hoạt `zgodot:design` agent để thực hiện design phase cho một tính năng.

## Cách dùng

```
/zgodot-design {feature}
/zgodot-design shop
/zgodot-design battle-result
```

## Hành động

Đọc file agent tại `{plugin_dir}/agents/zgodot-design.md` và thực hiện đúng pipeline được mô tả:

1. Load context từ `specs/{feature}/checklist.yml` (nếu có)
2. Chạy lần lượt các skills: `zgodot-design-clarify` → `zgodot-design` → `zgodot-design-review` → `zgodot-design-grader`
3. Ghi output vào `specs/{feature}/design/` và cập nhật `checklist.yml`

Nếu user không cung cấp `{feature}`, hỏi: "Bạn muốn design tính năng nào?"
