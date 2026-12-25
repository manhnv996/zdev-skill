# step 1 — preview

## mục tiêu

Copy assets từ `previews/{feature}/`, build `Preview{Feature}.tscn` từ metadata.jsonl, chạy scene kiểm tra.

## nhận vào

- `previews/{feature}/metadata.jsonl`
- `previews/{feature}/*.png`

## tạo ra

- `client/assets/{feature}/*.png`
- `client/preview/{feature}/Preview{Feature}.tscn`
- `specs/{feature}/art/preview.md`

## thực hiện

**Đọc và follow `skills/zgodot-art-preview/SKILL.md`.**

## gate

Sau khi sub-skill báo done, **nếu không có flag `--full`**: dừng, hỏi user:
> "Preview đã sẵn sàng. Tiếp tục ghép art đầy đủ không?"

Chờ user confirm mới đọc bước tiếp.

**→ tiếp theo: steps/02-explore.md**
