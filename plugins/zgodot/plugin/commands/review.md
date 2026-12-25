# /zgodot:review

Kích hoạt `zgodot:review` agent để review tính năng sau khi hoàn thành các phase.

## Cách dùng

```
/zgodot-review {feature}             → review cả art + code (nếu cả hai đã done)
/zgodot-review {feature} --code      → chỉ review code (review-senior-dev + review-lead-dev)
/zgodot-review {feature} --art       → chỉ review art (review-senior-art + review-lead-art)
```

## Hành động

Đọc file agent tại `{plugin_dir}/agents/zgodot-review.md` và thực hiện đúng pipeline được mô tả:

1. Kiểm tra `specs/{feature}/checklist.yml` — xác định phase nào đã done
2. Tạo `specs/{feature}/review/` nếu chưa có
3. Chạy song song (nếu cả hai done): `zgodot-review-senior-art` + `zgodot-review-senior-dev`
4. Sau khi senior xong, chạy: `zgodot-review-lead-art` + `zgodot-review-lead-dev`
5. Tổng hợp và show report cho user

Pipeline lead → senior đảm bảo user chỉ thấy report đã được validate, không phải raw senior output.

Nếu user không cung cấp `{feature}`, hỏi: "Bạn muốn review tính năng nào?"
