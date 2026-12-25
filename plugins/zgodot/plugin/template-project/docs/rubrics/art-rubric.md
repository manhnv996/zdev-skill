# Art Rubric

Agent `zgodot:art` dùng rubric này để chấm điểm art phase.

## Completeness (30 điểm)
- 30: Đủ tất cả assets trong art-spec, không có placeholder
- 20: Thiếu 1-2 asset phụ (không ảnh hưởng layout chính)
- 10: Thiếu asset quan trọng, vẫn còn ColorRect/Label placeholder
- 0: Còn nhiều placeholder, chưa ghép art

## Fidelity (30 điểm)
- 30: Đúng với design gen: layout, z-order, sizing
- 20: Sai nhỏ (VD: margin lệch vài px)
- 10: Sai layout rõ ràng so với design gen
- 0: Không liên quan đến design gen

## Performance (20 điểm)
- 20: Texture size hợp lý, import settings đúng (lossy/lossless), không atlas thừa
- 15: Có 1 texture quá lớn hoặc import setting chưa tối ưu
- 10: Nhiều texture oversized hoặc sai format import
- 0: Asset gây lag rõ ràng, texture chưa compress

## Scene structure (20 điểm)
- 20: Áp đúng R1/R2 (repeated → tách .tscn, has script → tách .tscn), dùng lại shared scenes nếu có, không duplicate logic giữa scenes
- 15: Áp R1/R2 nhưng bỏ sót 1 trường hợp, hoặc chưa check client/ui/common/
- 10: Bỏ sót nhiều sub-scene cần tách, hoặc có duplicate logic
- 0: Tất cả nodes nhồi vào 1 scene, không áp R1/R2

## Accessibility & UX completeness (bonus check — không tính điểm riêng, chặn PASS nếu vi phạm)
- Touch target ≥ 88×88px cho mọi button interactive
- TextureButton có đủ Normal/Hover/Pressed/Disabled texture
- Mọi data state có đủ: Loading, Empty, Error, Populated

## Ngưỡng pass: 70/100
