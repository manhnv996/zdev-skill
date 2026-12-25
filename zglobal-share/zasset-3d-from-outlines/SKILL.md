---
name: zasset-3d-from-outlines
description: Use when a 3D model must match its concept pictures closely in shape and size (a vehicle or other symmetric object with straight front, side and rear views), when an image-to-3D model came out lumpy, too slim or unlike the concept, or when a car must be rebuilt as smooth toy style or as toy bricks by script. Vietnamese triggers - dựng lại xe theo concept, dựng model bằng script, trace đường bao, model không giống concept, xe bị thon, dựng xe gạch.
---

# zasset-3d-from-outlines: dựng model từ đường bao của concept

Ảnh concept là bản vẽ: đo viền trên ảnh, dựng bằng script (Python + numpy + Pillow), đè lên ảnh, sửa. Không dùng AI ảnh → 3D.
Đã chạy với bốn xe (mini, hatchback, EV nhỏ, van dài), mỗi xe hai kiểu (trơn mềm và gạch), khớp viền 0,955–0,99.

Cần đồ hữu cơ, lệch hai bên, hay chỉ cần "gần giống": dùng `zasset-3d-model`. Chưa có 4 góc thẳng: tạo ảnh theo bước 1–3 của skill đó.

**Trong Park It Right** dùng `vehicle-art/experiments/kit/` và README ở đó (mới hơn bản chép ở đây). Project khác, xếp thư mục
như sau rồi sửa số trong ví dụ (ví dụ là Hatchback của Park It Right, ảnh và bánh không kèm ở đây):

```
<thư mục làm việc>/kit/                 <- chép từ scripts/
<thư mục làm việc>/<xe>-<kiểu>/tools/   <- chép từ example/car-cozy hoặc car-bricks: normalize_views.py (SPEC, mốc), parts.py, body.py / bricks.py
<thư mục làm việc>/<xe>-<kiểu>/concept/ front.png, side.png (mũi quay trái), rear.png, nền trắng
<thư mục làm việc>/<xe>-<kiểu>/model/   thư mục trống, phải tạo trước
<thư mục làm việc>/<xe>-<kiểu>/wheels.glb  GLB có Steer_* / Wheel_*, vật liệu lốp tên rubber
```

Chạy trong `tools/`: `normalize_views.py`, rồi `body.py draft` hoặc `bricks.py`; ở ngoài: `kit/check.py <xe>-<kiểu>`. Chỉ `render.py` cần Blender.
Mỗi kiểu có bộ ảnh riêng nên đo riêng, chỉ dùng chung SPEC.

`shell.py` chỉ hợp thân kín kiểu ô tô (mỗi cao độ một điểm mũi, một điểm đuôi). **Thùng hở (bán tải)**: thân dưới và cabin là hai vỏ,
khoét miệng thùng, lòng thùng là khối riêng. Vật khác: theo đủ các bước nhưng viết khối riêng.

## Các bước

1. **Chốt trước khi dựng:** kích thước thật (dài, rộng, cao, trục bánh lấy từ spec, không đổi vì va chạm dựa vào đó), và **chất** người
   duyệt muốn: phình bao nhiêu, theo concept hay theo đồ thật (chưa hỏi được thì theo concept và nói rõ). Người duyệt thường so cả với xe ngoài đời.
2. **Nắn ảnh về đúng cỡ (`views.py`).** Ba góc luôn mâu thuẫn nhau (đã gặp ảnh hông cao hơn thật 27%). Kéo giãn từng ảnh để các mốc
   (gầm, vòm, đèn, chân kính, nóc) nằm chung cao độ. Chỉ neo trục bánh và hai đầu xe theo chiều dài; neo mép vòm sẽ làm méo mũi và
   đuôi. Từ đây mọi số đo và điểm so đều lấy trên ảnh đã nắn.
3. **Đo viền** từng mảnh bằng mét.
4. **Dựng.**
   - *Trơn:* **một** vỏ công thức liền (`shell.py`), rồi cắt tam giác đúng theo viền, nâng hoặc dìm từng mảnh theo pháp tuyến
     (`skin.py`). Đừng ghép thân từ nhiều lát cắt: gợn hiện thành vệt trong phản chiếu. Đèn, gương, khung là khối riêng (`pieces.py`).
   - *Gạch:* mỗi viên là khối vát cạnh đặt đúng khe **vẽ trong concept** (`solids.py`), khe ở mảng hông 12 mm (`WALL`; chỗ khác mặc định 5 mm), sau khe có lõi tối.
     Đừng ép theo lưới nút, đừng chẻ mảng lớn thành gạch nhỏ.
5. **Kiểm (`check.py`, `render.py`).** Viền ≥ 0,95 chỉ nói dáng ngoài đúng: vẫn có thể lệch vài cm và không thấy chỗ lõm. Render **gần** đầu, đuôi, cột kính để thấy răng cưa, khe
   hở, chi tiết lún. Đo khe lốp và bánh quay hết lái (`rig_glb.py` ghi vào GLB): `fullLockOverlapM` phải bằng 0, `tyreArchClearanceM` lớn hơn 0.
6. **Trang so sánh** mới / cũ / concept cho người duyệt. Ưng rồi mới thay model trong game, và giữ model cũ. Mẫu trang: Park It Right `scripts/carPreview.ts` + `publish_preview.py`.

## Nghe góp ý

| Họ nói | Nghĩa đã gặp | Đừng |
|---|---|---|
| "xe thon, không giống ngoài đời" | đo ảnh chụp xe thật: bụng cửa, vai bánh, chiều cao thân sơn | chỉnh bằng mắt, nới bề rộng spec |
| "rõ khối gạch hơn" | vẫn mảng lớn, khe rộng và cạnh vát hơn | chẻ thành nhiều hàng gạch |
| "đầu xe thon" | so bề rộng ở má đèn với ảnh trước | chỉ sửa ảnh 3/4 |

Câu hiểu được hai cách: nói rõ mình chọn cách nào khi đưa bản mới.

## Lỗi hay gặp

| Triệu chứng | Sửa |
|---|---|
| Mép màu răng cưa | đường đổi màu phải là một mức cắt (`knots` chứa 0), chia mịn quanh góc bo |
| Chấm đen quanh khung, phản quang lún | thân dưới nó đã phình: truyền `lift` |
| Vết nứt mảnh như sợi tóc cạnh vai bánh | `skin(..., sealed=True)`; xe dài thì tăng `around` |
| Đèn góc bị kéo dài dọc hông | giảm `edge` của `corner_lamp`, hoặc làm góc đuôi vuông hơn |
| Vệt sáng ở mép vát mái gạch | `loft()` bỏ đáy vì coi là khuất: để `hidden=False` |
| Lõi tối thò ra ở góc đầu, góc đuôi | thu lõi vào sau mặt cong; phần giữa hai bánh trước hẹp hơn mép trong của lốp khi hết lái |
| Khe sáng ở mép vòm | hốc bánh đi theo pháp tuyến: `wells(..., flush=True)` |
| Nhìn xuyên cả xe qua kính (người duyệt chê, dù concept vẽ kính trong) | kính tối, sau kính một khối đặc rộng tới sát cột, hẹp hơn là lọt khe sáng; miếng tối sau hàng khe cột |
| Vách nhìn từ trong bị thủng khi vào game | `check.py` và Blender vẽ cả hai mặt nên không lộ; `side()`/`end()` không có mặt sau. Xem bằng three.js, hoặc dùng `loft(..., hidden=False)` |
| Đổi công cụ chung | dựng lại xe cũ, so sha256 |

Dựng thử thì bỏ `thin.py` cho nhanh. Render mỗi lần 2–3 góc, một tiến trình Blender.
