# /zgodot:art

Kích hoạt `zgodot:art` agent để thực hiện art phase cho một tính năng.

## Cách dùng

```
/zgodot-art {feature}              → phase 1 (preview) + hỏi user trước khi phase 2
/zgodot-art {feature} --full       → chạy cả phase 1 và phase 2 liên tiếp
/zgodot-art {feature} --phase2     → bỏ qua phase 1, chạy thẳng phase 2
```

## Hành động

Đọc file agent tại `{plugin_dir}/agents/zgodot-art.md` và thực hiện đúng pipeline được mô tả:

**Phase 1 — Preview setup:**
1. Nếu `previews/{feature}/metadata.jsonl` chưa tồn tại → tự gọi `zgodot-art-importer` (skill sẽ hỏi user PSD path)
2. Chạy: `zgodot-art-preview` → `zgodot-art-explore` → `zgodot-art-suggest`
3. Show art suggestion cho user, hỏi có tiếp tục phase 2 không

**Phase 2 — Full implementation (nếu user đồng ý):**
4. Chạy: `zgodot-art-plan` → `zgodot-art-impl` → `zgodot-art-showcase` → `zgodot-art-review` → `zgodot-art-grader`

Nếu user không cung cấp `{feature}`, hỏi: "Bạn muốn ghép art cho tính năng nào?"
