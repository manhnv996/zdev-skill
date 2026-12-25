# step 7 — implement

## mục tiêu

Implement từng task trong `plan.md` theo thứ tự leaf → root: tạo `.tscn`, assign textures, wire signals, setup Tween.

## nhận vào

- `specs/{feature}/art/plan.md`                   ← đọc để biết task hiện tại
- `specs/{feature}/art/plan-{scene}.md`           ← chỉ đọc scene đang implement
- `specs/{feature}/art/plan-assets.md`            ← đọc ở task chuẩn bị assets
- `client/assets/{feature}/*.png  ← từ step 1`
- `client/modules/{feature}/*.gd  ← code logic có sẵn`
- `docs/rules/art-conventions.md`

## tạo ra

- `client/modules/{feature}/{feature}.tscn`
- `client/modules/{feature}/*.tscn  ← sub-scenes (R1/R2)`

## thực hiện

**Đọc và follow `skills/zgodot-art-impl/SKILL.md`.**

**→ tiếp theo: steps/08-showcase.md**
