# step 0 — kiểm tra điều kiện

## mục tiêu

Xác minh rằng code phase đã hoàn thành và previews đã sẵn sàng trước khi bắt đầu art phase. Nếu thiếu bất kỳ điều kiện nào, dừng sớm và hướng dẫn rõ ràng.

## đọc vào

```
specs/{feature}/handoff/code-to-art.yml   → xác nhận code phase đã tạo handoff
specs/{feature}/checklist.yml             → kiểm tra trạng thái code.* items
previews/{feature}/metadata.jsonl         → kiểm tra previews đã được import
```

## thực hiện

### 0a. kiểm tra code phase hoàn thành

Đọc `specs/{feature}/checklist.yml`. Tìm tất cả entries có prefix `code.*`.

Nếu **bất kỳ** `code.*` nào còn `pending` → **dừng ngay**, báo:

> "Code phase chưa hoàn thành. Các items sau còn pending: [list]. Vui lòng chạy `/zgodot:code` trước."

Nếu tất cả `code.*` đều `done` → tiếp tục.

### 0b. kiểm tra previews folder

Kiểm tra `previews/{feature}/metadata.jsonl` có tồn tại không.

**Nếu không tồn tại:**

Thông báo user và tự gọi skill `zgodot-art-importer`:
> "`previews/{feature}/` chưa có metadata.jsonl. Gọi `zgodot-art-importer` để tạo từ PSD — skill sẽ hỏi bạn path đến file PSD."

Sau khi importer báo done:
- Verify lại `previews/{feature}/metadata.jsonl` đã tồn tại
- Nếu importer fail → **dừng**, không tiếp tục art phase, báo rõ lỗi từ importer

**Nếu tồn tại:**

Đọc nhanh dòng đầu tiên, verify đây là document header đúng format:
```json
{"type":"document","name":"{feature}","width":XXXX,"height":XXXX}
```

Nếu format sai → dừng, báo:
> "metadata.jsonl sai format. Dòng đầu phải là document header. Chạy lại `zgodot-art-importer`."

## verify

- [ ] Tất cả `code.*` items trong checklist.yml đều `done`
- [ ] `previews/{feature}/metadata.jsonl` tồn tại
- [ ] Dòng đầu metadata.jsonl là document header hợp lệ

## dừng nếu

- Bất kỳ `code.*` nào còn `pending`
- `zgodot-art-importer` fail sau khi gọi
- `metadata.jsonl` sai format

---

**→ Nếu flag `--phase2`**: bỏ qua step 1, đọc tiếp `steps/02-explore.md`

**→ Các trường hợp còn lại**: đọc tiếp `steps/01-preview.md`
