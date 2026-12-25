# So ảnh chụp trong game với mockup

Làm sau mỗi lần tạo / sửa file UI, gắn art, hoặc sửa code đặt chữ / ảnh / cỡ / vị trí lúc chạy — **trước khi báo xong và
trước khi gửi ảnh cho user**. Bước này thuộc chính lượt sửa đó, không phải việc để user làm.

## Vì sao

Xem cả màn 1136×640 bằng mắt không thấy được chữ lệch 3–5 px, chữ to hơn 15 %, nút nhỏ hơn mockup, một góc node bị đè.
IAA update 4 (2026-12-22): agent xem ảnh toàn màn rồi báo "đúng". User chỉ ra 6 lỗi, đều đo được trên ảnh:
- chữ trong nút cao hơn tâm nền 5 px;
- "ĐÃ NHẬN" dính mép trái;
- vòng "Hoặc" bị ô offer đè;
- số vàng to hơn demo;
- nút giá nhỏ hơn nút bên cạnh;
- hai thẻ hụt 10 %, do thu ảnh theo cỡ canvas trong khi canvas có lề trong suốt.

## Công cụ

```bash
py -3 <skill>/scripts/shot_compare.py scale --mock-span 263,1018 --shot-span 190,946      # tỉ lệ mockup → game
py -3 <skill>/scripts/shot_compare.py pair --mock demo.png --mock-box 300,370,980,545 \
      --shot shot.png --shot-box 228,370,908,545 --out cmp.png --zoom 3                   # cắt cùng vùng, chồng, lưới 10 px
py -3 <skill>/scripts/shot_compare.py bbox textures/x.png art/x.png                       # vùng có hình + lề trong suốt
py -3 <skill>/scripts/node_overlap.py --gui CrackShellMainGui --node btn_Watch           # node nào nằm cùng vùng, kể cả đang ẩn
py -3 <skill>/scripts/node_overlap.py --gui CrackShellMainGui --rect 395,545,615,632     # vùng trống định đặt node vào
```

`node_overlap.py` chạy trên simulator đang mở (skill `cocos-sim`), màn cần soát phải đang hiện.

Ảnh chụp lấy từ `dev-mock` (`docs/modules/{feature}/screens/`) hoặc `cocos-sim shot --window`.

## Cách làm

1. **Nguồn so:** ảnh demo / mockup của art (`popup.png`, `btn.png`, `_preview_*.png`), ảnh mockup trong design. Không có mockup
   thì vẫn soát các mục chung ở bước 4 theo design. Có **nhiều bản demo** cho cùng một màn (vd `demo/popup.png` và
   `<gói khác>/popup.png`) → hỏi user bản nào đúng, không tự chọn theo giờ file (IAA update 4: chọn bản mới hơn theo giờ là sai,
   phải dựng lại cả popup).
2. **Tỉ lệ:** chọn một phần tử có ở cả hai (khung nền) → `scale`. Canvas art 1280 và màn 1136 thường cùng tỉ lệ 1:1 theo khung,
   chỉ khác gốc tọa độ.
3. **Cắt từng vùng** (tiêu đề, từng ô, từng nút, từng chữ nằm trên ảnh nền) bằng `pair`, zoom 3–4, Read ảnh ghép và đọc số
   trên lưới. Không kết luận từ ảnh toàn màn.
4. **Lập bảng so** (in vào báo cáo):

   | Phần tử | Mockup | Trong game | Lệch | Xử lý |
   |---|---|---|---|---|

   Soát đủ:
   - vị trí và cỡ: lệch > 3 px là sửa; các nút cùng hàng cùng cỡ như mockup;
   - chữ: cỡ (đo bề rộng / chiều cao nét), loại font (BMFont hay TTF), màu, viền, bóng, góc nghiêng;
   - chữ trên ảnh nền: tâm nét chữ so với tâm thân nền theo [engine-notes.md](engine-notes.md) mục 8 (lệch ≤ 1 px);
     khoảng cách icon – chữ như mockup; lề tới mép nền ≥ 6 px;
   - chữ dài nhất không chạm mép, không xuống dòng: trạng thái có chữ dài nhất ("Đã Nhận" so với "NHẬN"), bản ngôn ngữ dài nhất;
   - thứ tự vẽ: node nào đè node nào đúng như mockup;
   - đặt node vào màn có sẵn (nút quảng cáo trong màn event, badge cạnh logo): soát cả node **đang ẩn** mà lúc chạy có thể
     hiện — icon offer, icon nhúng của event khác (Tri Ân Tháng, Quà Tích Lũy), lớp hướng dẫn lần đầu, thanh nhiệm vụ — bằng
     `node_overlap.py`. Node `HIDDEN` thì đọc code xem có lúc nào được bật; chỉ coi là trống khi code không bao giờ bật nó;
   - đổi ảnh cho node có sẵn: soát `Scale` của node — node cũ giữ scale của ảnh trước (vd 0,9) làm ảnh mới nhỏ đi; so cỡ
     vẽ ra với cỡ ảnh art;
   - ảnh tạm khi chưa có art: co vào đúng vùng mockup dành cho nó, không tràn sang node khác;
   - mọi trạng thái và biến thể do code đổi lúc chạy (có quảng cáo / hết lượt / ẩn; từng event; có / không có offer).
5. **Sửa, chụp lại, so lại** tới khi hết dòng lệch.
   - File vừa tạo / vừa sửa trong lượt này: chỉnh vị trí, cỡ, cỡ chữ, viền, màu, thứ tự vẽ của node có sẵn cho khớp mockup là
     một phần của bước áp. Làm luôn (qua `apply`) và ghi vào báo cáo.
   - Thêm / bỏ / đổi tên / đổi loại node, hoặc chỗ design và mockup khác nhau: đưa lên user.
   - Còn lệch có chủ ý (thiếu art, user chốt khác mockup): ghi ở cột Xử lý.
6. **Nghi art xuất sai cỡ:** chạy `bbox`, so **vùng có hình** với cỡ trong mockup, không so cỡ canvas. Lề trong suốt (bóng,
   glow, chừa cho hiệu ứng) không phải sai cỡ. Chỉ thu ảnh khi vùng có hình lệch mockup và user đã chốt cách xử lý.

## Dấu hiệu đang làm sai

- "Nhìn tổng thể thấy ổn / giống mockup" mà chưa có bảng so.
- Báo "đã soát ảnh" chỉ sau khi Read ảnh toàn màn.
- Thấy ảnh art lớn hơn node rồi thu theo tỉ lệ canvas.
- Chụp một trạng thái của nút / ô có nhiều trạng thái.
- Để user là người đầu tiên chỉ ra chữ lệch.
- Đặt nút vào màn event chỉ nhìn ảnh lúc đó: node đang ẩn (offer, icon nhúng) hoặc thanh mà mockup không vẽ sẽ đè lên sau
  (IAA update 4: nút RW6 đè thanh nhiệm vụ Đập Trứng mà mockup không có; nút Con Đường Đa Sắc nằm dưới vòng quay).
- Ảnh art đặt vào node cũ trông nhỏ hơn mockup mà không kiểm `Scale` của node.
