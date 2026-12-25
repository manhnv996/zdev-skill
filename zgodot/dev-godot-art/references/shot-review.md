# So ảnh chụp trong game với ảnh nguồn, từng vùng

Làm sau mỗi lần dựng hoặc sửa scene UI, gắn art, hoặc sửa code đặt chữ, ảnh, cỡ, vị trí lúc chạy, **trước khi báo task xong và
trước khi đưa gallery cho user**. Bước này thuộc chính lượt sửa đó, không phải việc để user làm. Áp dụng cho mọi đường dựng
(port, art bàn giao, feature mới chỉ có mockup). Nguồn: skill `dev-ui-layout` của client Cocos, nhánh `build188_update_iaa4`
(`afecaa0b8`, `3c0039c7e`).

## Vì sao

Xem cả màn bằng mắt không thấy chữ lệch 3–5 px, chữ to hơn 15 %, nút nhỏ hơn nguồn, một góc node bị đè. Đợt IAA update 4 của
client Cocos (2026-12-22): agent xem ảnh toàn màn rồi báo "đúng", user chỉ ra 6 lỗi đều đo được trên ảnh:

- chữ trong nút cao hơn tâm nền 5 px;
- "ĐÃ NHẬN" dính mép trái;
- vòng "Hoặc" bị ô offer đè;
- số vàng to hơn demo;
- nút giá nhỏ hơn nút bên cạnh;
- hai thẻ hụt 10 %, do thu ảnh theo cỡ canvas trong khi canvas có lề trong suốt.

## Nguồn so

| Đường dựng | Nguồn so | Kiểm tự động đã có (vẫn phải so từng vùng) |
|---|---|---|
| Port từ layout Cocos | Ảnh render layout gốc (`tools/cocos_render/render.py`, `SKILL.md` bước 6); ảnh client Cocos chạy thật nếu có (`cocos-sim`, ảnh QC) | `label_align_audit.py`, `stretch_probe.py`, `--fit` |
| Art bàn giao (`gui-art-gen`, `art-intake.md`) | `_preview_<state>.png` của folder GUI, không so mockup của design | `art_check.py` (layer thiếu, sai cỡ, lệch) |
| Feature mới chỉ có mockup (`new-ui-split.md`) | Ảnh mockup trong GDD/design | `--fit` |

Không có nguồn nào thì vẫn soát các mục chung ở bước 4 theo design. **Nhiều bản demo/mockup cho cùng một màn** (vd
`demo/popup.png` và `<gói khác>/popup.png`): không chọn theo giờ file (IAA update 4 bên Cocos chọn bản mới hơn theo giờ là sai,
phải dựng lại cả popup). `auto`: lấy bản mà design, `gui_manifest.json` hoặc tin giao art trỏ tới; không có căn cứ thì chọn một bản,
ghi quyết định kèm cả hai ảnh vào report và User Verify. `interactive`: hỏi user bản nào đúng.

## Công cụ

```sh
python -B <skill>/scripts/shot_compare.py scale --mock-span 263,1018 --shot-span 190,946     # tỉ lệ nguồn -> ảnh chụp
python -B <skill>/scripts/shot_compare.py pair --mock demo.png --mock-box 300,370,980,545 \
    --shot shot.png --shot-box 228,370,908,545 --out .local/tmp/<id>/cmp_<vùng>.png --zoom 3  # cắt cùng vùng, chồng, lưới 10 px
python -B <skill>/scripts/shot_compare.py bbox game/assets/.../x.png <art>/x.png             # vùng có hình + lề trong suốt
"$G" --headless --path game -s <repo>/tools/feature/node_overlap.gd -- --scene=res://.../<màn>.tscn --node=btn_Watch
"$G" --headless --path game -s <repo>/tools/feature/node_overlap.gd -- --scene=res://.../<màn>.tscn --rect=395,545,615,632
```

- Ảnh chụp: gallery `docs/features/[<nhóm>/]<id>/screens/` (`screens.py`), `feature_runner --shot`, hoặc script cảnh của
  `capture_run.gd`. Chụp cao 720 thì px ảnh = px canvas (= px thiết kế × 1,125); cao H khác thì nhân H / 720.
- `node_overlap.gd` dựng scene trong khung cao 720 (`--width` 1080/1280/1440) và in mọi node có khung chạm vùng, kể cả node
  `HIDDEN`, theo thứ tự vẽ; scene đòi module trong `_ready` thì thêm `--strip-scripts` (vị trí lúc đó là vị trí của `.tscn`).
- Node do feature khác gắn **lúc chạy** không có trong `.tscn` (icon nhúng, dải event con, icon hàng trên trái lobby, icon offer):
  gọi `report()` của `tools/feature/node_overlap_node.gd` trên game đang chạy (`godot-sim eval`, hoặc trong script cảnh của
  `capture_run.gd`), và tìm nơi gắn qua hook (`LobbyHooks`, `SubEventHooks`, `*_hooks.gd`) rồi đọc điều kiện hiện.

## Cách làm

1. **Nguồn so** theo bảng trên.
2. **Tỉ lệ:** chọn một phần tử có ở cả hai ảnh (khung nền, thẻ) rồi chạy `scale`. Layout Cocos 1136×640 và canvas art 1280 thường
   ra ×1,125 so với ảnh chụp cao 720, chỉ khác gốc toạ độ theo bề màn; vẫn đo bằng `scale`, không tự nhân.
3. **Cắt từng vùng** (tiêu đề, từng ô, từng nút, từng chữ nằm trên ảnh nền) bằng `pair`, zoom 3–4, Read ảnh ghép và đọc số trên
   lưới. Không kết luận từ ảnh toàn màn. So ở bề 1280; vùng bám mép màn (neo trái/phải) so thêm ở 1080 và 1440.
4. **Lập bảng so** (in vào báo cáo task, `SKILL.md` bước 8):

   | Phần tử | Nguồn | Trong game | Lệch | Xử lý |
   |---|---|---|---|---|

   Soát đủ:
   - vị trí và cỡ: lệch > 3 px canvas là sửa (sprite port theo layout: ≤ 2 px, `SKILL.md` bước 6); các nút cùng hàng cùng cỡ như
     nguồn;
   - chữ: cỡ (đo bề rộng/chiều cao nét), font, màu, viền, bóng, góc nghiêng; font Godot khác font Cocos nên dùng ngưỡng chữ của
     `SKILL.md` bước 6;
   - chữ trên ảnh nền: tâm nét chữ so với tâm thân nền theo `godot-ui-rules.md` mục 3; khoảng cách icon – chữ như nguồn; lề tới
     mép nền ≥ 6 px canvas;
   - chữ dài nhất không chạm mép, không xuống dòng: trạng thái có chữ dài nhất ("Đã Nhận" so với "NHẬN"), bản ngôn ngữ dài nhất;
     `--fit` OK ở ba bề;
   - thứ tự vẽ: node nào đè node nào đúng như nguồn;
   - đặt node vào màn có sẵn (nút quảng cáo trong màn event, badge cạnh logo, icon trong hàng icon lobby): soát cả node **đang
     ẩn** mà lúc chạy có thể hiện bằng `node_overlap`. Node `HIDDEN` thì đọc code xem lúc nào được bật; chỉ coi là trống khi code
     không bao giờ bật nó. Node feature khác gắn lúc chạy soát trên game đang chạy như mục Công cụ;
   - đổi ảnh cho node có sẵn: soát `scale`, `size`, `expand_mode`/`stretch_mode` của node. Node cũ giữ scale và khung của ảnh
     trước (vd scale 0,9) làm ảnh mới nhỏ đi hoặc méo; `LegacyArt.reload_texture` đặt khung theo cỡ ảnh mới. So cỡ vẽ ra với
     vùng có hình của ảnh art;
   - ảnh tạm khi chưa có art: co vào đúng vùng nguồn dành cho nó, không tràn sang node khác;
   - mọi trạng thái và biến thể do code đổi lúc chạy (có quảng cáo / hết lượt / ẩn; từng event; có / không có offer; có / không
     có ô tiền tệ ẩn theo cờ server).
5. **Sửa, chụp lại, so lại** tới khi hết dòng lệch. Thử số trên game đang chạy bằng `godot-sim` (`godot-ui-rules.md` mục 4, "Căn
   chỉnh thử trên game đang chạy") rồi ghi số cuối vào `.tscn`/code một lần, kèm nguồn.
   - Scene vừa dựng/sửa trong task: chỉnh vị trí, cỡ, cỡ chữ, viền, màu, thứ tự vẽ của node có sẵn cho khớp nguồn là phần của
     task, làm luôn và ghi vào báo cáo.
   - Thêm/bỏ/đổi tên/đổi loại node, hoặc chỗ design và nguồn khác nhau: `auto` chọn theo nguồn có thẩm quyền (layout gốc khi port,
     `_preview` khi có art) và ghi quyết định; `interactive` hỏi user.
   - Còn lệch có chủ ý (thiếu art, font khác, user chốt khác nguồn): ghi ở cột Xử lý và bảng "Khác bản gốc".
6. **Nghi art xuất sai cỡ:** chạy `bbox`, so **vùng có hình** với cỡ trong nguồn, không so cỡ canvas. Lề trong suốt (bóng, glow,
   chừa cho hiệu ứng) không phải sai cỡ. Chỉ thu ảnh khi vùng có hình lệch nguồn, và ghi lý do.

## Dấu hiệu đang làm sai

- "Nhìn tổng thể thấy ổn / giống nguồn" mà chưa có bảng so.
- Báo "đã soát ảnh" chỉ sau khi Read ảnh toàn màn.
- Thấy ảnh art lớn hơn node rồi thu theo tỉ lệ canvas.
- Chụp một trạng thái của nút/ô có nhiều trạng thái.
- Để user là người đầu tiên chỉ ra chữ lệch.
- Đặt nút vào màn có sẵn chỉ nhìn ảnh lúc đó: node đang ẩn (offer, icon nhúng) hoặc thanh mà nguồn không vẽ sẽ đè lên sau
  (Cocos IAA update 4: nút RW6 đè thanh nhiệm vụ Đập Trứng mà mockup không có; nút Con Đường Đa Sắc nằm dưới vòng quay).
- Ảnh art đặt vào node cũ trông nhỏ hơn nguồn mà không kiểm `scale` và khung của node.
- So với ảnh nguồn chụp ở điều kiện khác mà không dựng lại đúng điều kiện (ô tiền tệ ẩn theo cờ server, panel bảo trì, số icon
  trong hàng): lobby 2026-12-22, ảnh QC Cocos không có ô kim cương (AB `RUBY` tắt) nên cụm bảo trì lệch 230 px so với ảnh chụp
  Godot có ô kim cương; chụp lại với ô kim cương ẩn mới so được.
