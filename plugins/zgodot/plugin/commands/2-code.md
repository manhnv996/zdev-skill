# /zgodot:code

Kích hoạt `zgodot:code` agent để thực hiện code phase cho một tính năng.

## Cách dùng

```
/zgodot-code {feature}
/zgodot-code shop
/zgodot-code battle-result
```

## Hành động

Đọc file agent tại `{plugin_dir}/agents/zgodot-code.md` và thực hiện đúng pipeline được mô tả:

1. Kiểm tra `specs/{feature}/checklist.yml` — design phase phải done trước
2. Chạy lần lượt: `zgodot-code-spec` → `zgodot-code-plan` → `zgodot-code-impl` → `zgodot-code-tdd` → `zgodot-code-testcase` → `zgodot-code-review` → `zgodot-code-grader`
3. Ghi output vào `specs/{feature}/code/` và `client/modules/{feature}/`

Nếu user không cung cấp `{feature}`, hỏi: "Bạn muốn implement tính năng nào?"
Nếu design chưa done, báo: "Design phase chưa hoàn thành. Hãy chạy `/zgodot-design {feature}` trước."
