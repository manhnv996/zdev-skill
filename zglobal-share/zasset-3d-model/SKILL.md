---
name: zasset-3d-model
description: Use when a game or prototype needs a 3D model (prop, vehicle, building, item, character) generated with the team's ZPS services (zps-ai image + 3d), or when a ZPS-3D model came out distorted, lopsided, wrongly scaled or off-colour compared with its concept. Vietnamese triggers - tạo model 3D, gen 3D từ ảnh, model 3D bị méo, lệch, sai màu.
---

# zasset-3d-model: model 3D bằng ZPS Image + ZPS-3D

Đưa một ảnh 3/4 vào ZPS-3D (SingleView) thì nửa còn lại do AI đoán, sinh ra méo, lệch hai bên, sai tỉ lệ. Cách làm
đúng: duyệt concept, dựng **4 góc thẳng** (trước/trái/sau/phải; dịch vụ nhận tối đa 4) của đúng vật đó, chạy
MultiView, rồi hậu kỳ bằng script. Người dùng duyệt **trước** mỗi bước tốn GPU.

**REQUIRED:** skill `zps-ai` (đọc `zps-ai guide image|3d` trước khi gọi, không in token, hỏi trước việc GPU nặng).
Scripts ở `~/.claude/skills/zasset-3d-model/scripts/` (`$K`), chỉ cần Python 3 + numpy + Pillow (`--help` cho tham
số). Không cần Blender hay trình duyệt.
Thư mục `assets/models/<id>/`:
- `concept/` (`chosen.png`)
- `views/raw/` (mọi ảnh sinh ra)
- `views/white/` (front/left/back đã duyệt, nền trắng: đầu vào của `mv_views`)
- `views/mv/` (đầu ra của `mv_views`)
- `candidates/` (GLB thô, không commit)

## Quy trình

0. Hỏi những gì đổi cách dựng: có bộ phận nào phải chuyển động không (mesh ra là một khối kín), kích thước thật, màu.
1. **Concept, cổng duyệt 1.** `image /send` batch 2–4, góc 3/4 hơi từ trên, nền trơn, style của project. Người dùng
   chọn → `concept/chosen.png`. Ảnh 3/4 chỉ để duyệt thiết kế, không đưa vào 3D.
2. **Các góc thẳng.** Prompt viết tiếng Anh, cuối prompt luôn thêm: *"Exactly the same object as image 1: same shape,
   proportions, colours, details and style. Flat pure white background, no floor, no shadow, lights off with no glow,
   whole object in frame with margin."*
   - front, back: `/send-reference images[]@=concept/chosen.png batch_size:=2`, nội dung *"Shown from directly in
     front (behind), camera level at mid height, perfectly symmetric view."* Cho người dùng duyệt front trước, vì
     left dựng từ nó.
   - left: `/send-reference` với **2 ảnh** (concept + front đã duyệt), nội dung *"A flat side elevation of the object from
     image 1 (image 2 shows its front). Camera exactly perpendicular to its left side; the front faces the left edge
     of the image."* Chỉ 1 ảnh thì kết quả vẫn ra góc 3/4.
   - right: vật đối xứng trái–phải thì để `mv_views.py` lật gương left. Không đối xứng thì tạo như left với "front faces
     the right edge", lưu thành `white/right.png`.
   - Phần game gắn riêng (bánh xe…) hoặc chi tiết thừa: `/send-edit` + mask (trắng = vẽ lại, `mask_feather:=32`,
     `batch_size:=2`). Nền xám hoặc có bóng: `/send-edit` *"flat pure white background, no shadow, keep the object
     exactly the same"*.
3. **Kiểm 4 góc, cổng duyệt 2.** Chạy `python $K/mv_views.py views/white views/mv --expect W,H,D` (~45 s mỗi
   vật vì flood fill của Pillow: mỗi lệnh một vật, đặt timeout dài). Script dừng nếu nền
   không trắng hoặc vật chạm mép, và cảnh báo góc nào lệch tỉ lệ thật quá 30%. Mở `mv/sheet.png`: khung đỏ phải ôm sát vật
   (không có tấm bóng), các khung có cùng cạnh lớn nhất. Cho người dùng xem sheet này rồi mới chạy 3D.
4. **3D.** `zps-ai call 3d /send-multiview views.front@=…/mv/front.png views.left@=… views.back@=… views.right@=… remove_background:=false face_count:=40000 texture_size:=2048 seed:=42 --wait -o candidates/mv42 --json`.
   Mỗi job 70–125 s. 40k là mức đã duyệt cho xe đồ chơi (~2 MB). Đã thử 700k (mặc định) + resolution 2048: trên điện
   thoại không đẹp hơn (độ nét do texture quyết định, không do số tam giác) mà nặng 6.4 MB. Thêm 2 seed nếu chi tiết texture sai
   (hỏi trước). Seed đổi chi tiết, gần như không đổi hình dáng.
5. **Hậu kỳ, cổng duyệt 3.**

| Bước | Lệnh | Để làm gì |
|---|---|---|
| Xem | `python $K/render_glb.py <glb> sheet.png` | hướng (mặt trước = +Z), đối xứng, mảnh rời, màu |
| Texture | `python $K/project_views.py raw.glb views/mv raw-proj.glb` | thay texture của ZPS-3D bằng màu chiếu từ 4 ảnh góc: nét, đúng màu, không tự bịa chi tiết (làm trước normalize) |
| Chuẩn hoá | `python $K/normalize_glb.py raw.glb n.glb --footprint W,D [--symmetry]` | mét, pivot đáy giữa, loại mesh sai tỉ lệ |
| Theo loại | xe: rig bánh của project; nhân vật: service `autorig` (tư thế A); đồ tĩnh: bỏ qua | |
| Texture | `python $K/jpeg_textures.py in.glb out.glb [--paint R,G,B]` | PNG→JPEG (~½), tô lại màu nhạt bị bạc |
| Kiểm | nạp bằng loader của engine (three.js: `GLTFLoader` + `Box3`), so kích thước/dung lượng; render cạnh concept | |

Chọn chế độ normalize:
- `--footprint W,D`: rộng × sâu chuẩn, chiều cao giữ dáng cách điệu (vật chơi được: va chạm, ô đỗ, ô lưới).
- `--size W,H,D`: cả ba kích thước phải chuẩn. **Thứ tự là rộng, cao, sâu.**
- `--height H`: chỉ cần đúng chiều cao.

`--symmetry` chỉ dùng cho vật đối xứng trái–phải. `--paint` chỉ dùng cho vật có một màu sơn chính, vì nó tô mọi vùng
sáng ít màu.

Ghi `provenance.json`: prompt, seed, uid từng job, ảnh đã chọn, báo cáo normalize, sha file ship (ZPS chỉ giữ 24 h).

## Duyệt bằng số, không chỉ bằng mắt

Trước khi ship, đo: bóng 3D thô chồng lên từng ảnh vào (IoU ≥ 0.9), đối xứng nhìn từ trên (≥ 0.98 với vật đối xứng),
kích thước/khoảng hở thật của vật (ví dụ khe lốp–vòm, gầm xe). Lần đầu duyệt bằng mắt đã lọt: kính trong thấy nội thất,
huy hiệu, ảnh trước/sau không khớp nhau → model méo, lệch, mất chi tiết.

Vật có tỉ lệ thật quan trọng (xe: vòm bánh, gầm): vẽ góc hông lên một **bản phác tỉ lệ** (khung + đường viền vị trí bộ
phận, chỉ nét viền, không tô đặc) làm ảnh tham chiếu thứ 2. Tô đặc thì model ảnh chép thành đĩa đặc, ZPS-3D dựng thành
khối. Ví dụ hoàn chỉnh: Park It Right `tools/vehicles/` (`side_guide.py`, `open_arches.py`, `rig_vehicle.py --guided`).

## Bẫy đã gặp

| Triệu chứng | Nguyên nhân | Sửa |
|---|---|---|
| Mesh bè/dẹt, xe rộng bằng dài, normalize báo lệch >40% | ZPS cắt mỗi góc theo cạnh lớn nhất của riêng góc đó | `mv_views.py` (chấm vô hình) + `remove_background:=false` |
| Góc hông vẫn ra 3/4 | reference chỉ có 1 ảnh | 2 ảnh tham chiếu |
| Lốp/chi tiết lạ ở ảnh trước/sau | model ảnh tự thêm | `/send-edit` + mask |
| Một mảng bị tô cam/vàng | đèn sáng trong ảnh | edit "lights off, no glow" |
| Một bên phình, chắn bùn lệch chéo | mesh xoay lệch 1–3° (căn bằng hộp nhỏ nhất làm tệ hơn) | `--symmetry` |
| Màu nhạt thành xám, chi tiết lem, tự vẽ thêm (dải đèn đỏ) | ZPS-3D tự tô lại texture | `project_views.py` (chiếu từ ảnh góc); `--paint` chỉ để chỉnh tông, và chạy sau khi chiếu (trước đó nó tô cả đèn trắng) |
| Tấm thừa dưới vật | bóng sàn dính vật | edit sang nền trắng không bóng |
| Kính lổn nhổn, hình lạ trên kính | ảnh vào thấy nội thất qua kính | prompt + edit "opaque dark tinted glass, nothing inside visible" |
| Hình tam giác/vệt đen lạ trên mũi | huy hiệu, logo trong ảnh vào | prompt "no badge, no emblem, no logo"; chọn ảnh không có |
| Thân cong, một bên to hơn, mất gương một bên | ảnh trước/sau lệch hai bên hoặc không khớp nhau | `mv_views.py --symmetric`; tạo ảnh sau từ concept + ảnh hông; vật đối xứng thì lật gương nửa tốt của mesh |
| Đĩa đen trong vòm thành khối/lốp giả | ảnh hông tô vòm đặc hoặc vẽ vòng giống lốp | bản phác chỉ vẽ viền; edit có mask "empty wheel wells, no tyre" |

**Blender:** quy trình này không cần (ZPS-3D đã giảm poly theo `face_count`). Chỉ dùng Blender khi phải tách bộ phận
chuyển động (cửa, nắp), sửa UV/topology tay, làm LOD hoặc cắt boolean.

Project mẫu: Park It Right `tools/vehicles/` (thêm rig bánh xe từ spec sau normalize).
