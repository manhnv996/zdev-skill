# Giới hạn và mẹo riêng của engine: Cocos2d-x JS + Cocos Studio

`SKILL.md` là khung làm việc chung (tạo / sửa / soát / đồng bộ, các điểm chờ duyệt, quy tắc về plan). File này gom những điều **chỉ đúng với Cocos2d-x JS và Cocos Studio** mà người viết plan phải biết. Làm bản cho engine khác thì giữ khung, viết lại file này cùng các file ở bảng cuối.

Mọi mục dưới đây đều đã gặp thật khi ghép art cho Quà Tích Lũy (2026-11-20).

## 1. LoadingBar không kéo giãn 9-slice được

Cả Cocos Studio lẫn bộ đọc file UI của game (`parser.initLoadingBar` trong `timelineParser-2.x.js`) đều không đọc 9-slice cho LoadingBar. Gắn thẳng mẩu 9-slice ngắn của art vào là ảnh bị kéo méo.

- Dựng sẵn ảnh đúng cỡ bằng `stretch-image` (ops.md), đặt tên theo chỗ dùng: `{tiền tố}_{nhóm}_progress_bar.png`; mỗi chiều dài một ảnh. Mẩu gốc của art giữ nguyên.
- Chiều dài và vị trí lấy theo **rãnh** trong mockup: thường thanh cùng mép trái và cùng chiều dài với rãnh — phần đệm trong suốt của ảnh tự làm thanh lọt vào lòng rãnh. Không giữ khoảng thụt của bộ ảnh cũ.
- `check` cảnh báo khi LoadingBar có ảnh khác cỡ node.

## 2. Ảnh nằm trong plist (atlas) có sẵn

**Dùng thẳng khung trong plist có sẵn của game** — `{ "plist": "X.plist", "frame": "y.png" }` — kể cả plist của feature khác; không tách ra ảnh lẻ, không đóng plist mới.

- Plist đã có trong project Cocos Studio (thường là `CommonContent`, `iconStickContent`, `lobbyContent`… do project được chép từ project cũ): không phải làm gì thêm.
- Plist **chưa có trong project**: công cụ không tự thêm được, vì Cocos Studio phải tự tách khung ảnh lúc import. `to-studio` in `CẦN XEM: Atlas … chưa có trong project`. Vẫn gắn khung đó vào file UI, rồi **nhắn user import**: kéo đúng file `.plist` + `.png` trong `res` của game (ghi rõ đường dẫn) vào khung Resources. Cho tới lúc đó node hiện không có ảnh trong Cocos Studio — ghi điều này trong báo cáo, không coi là lỗi.
- Lúc chạy, plist của feature khác phải được nạp sẵn. Icon đổi theo event thì code đặt lại theo event đang chạy; ảnh trong file UI chỉ là bản mặc định để xem trước.
- `extract-frame` (ops.md) tách một khung thành ảnh lẻ — chỉ dùng khi user chủ động muốn ảnh riêng cho feature, vì nó nhân đôi tài nguyên đã có.

## 3. Vùng table đổi theo ô

Table view lấy vùng hiển thị từ ba chỗ phải bằng nhau: node gốc của file `{Prefix}Layer{X}`, `image_BgList` bên trong, và ô giữ chỗ `image_BgLayer{X}` ở file cha. Sau khi gắn art, lấy cỡ ô và độ dài dãy ô từ mockup rồi chỉnh cả ba:

- table cuộn ngang: bề ngang theo dãy ô, chiều cao theo ô;
- table cuộn dọc: ngược lại.
- nền có khung viền: vùng table rộng tới **mép trong của khung**, đo trên ảnh nền (cột px nơi viền kết thúc), không ước theo dải ô trong mockup.

Mỗi bộ ảnh theo theme có thể rộng hẹp khác nhau — lấy số của bộ đang là mặc định trong file, và kiểm vùng đó không tràn viền nền của bộ hẹp nhất. Khung các theme cũng dày mỏng khác nhau (Quà Tích Lũy: mép trong đáy khung Truy Lùng thấp hơn Cổ Vật 20 px) — file UI dàn theo theme mặc định; cụm nằm sát mép khung (chữ chân màn + nút) do code dời theo theme, ghi vào báo cáo cho `dev-art`. Khoảng cách giữa các ô do code của table quyết định, không nằm trong file UI.

## 4. Cocos Studio giữ danh sách tài nguyên theo phiên

Cocos Studio đọc `.ccs` một lần lúc mở project và ghi lại file theo danh sách đang giữ trong bộ nhớ. Pull hoặc đồng bộ lúc project đang mở thì đăng ký mới biến mất, dù file ảnh vẫn nằm trong thư mục.

- Luôn nhắc user đóng project trước khi pull / nhận file mới.
- Lỡ rồi: đóng Cocos Studio, `git checkout -- <project>/<tên>.ccs`, mở lại.
- Thấy ảnh có trong thư mục mà không được import → kiểm `git status` của `.ccs` ở máy có Cocos Studio trước khi nghi file ảnh.

## 5. File nguồn `.csd` mới hơn bản publish `.json`

User sửa trong Cocos Studio mà chưa publish thì `to-studio --dry-run` báo `đổi` ở file skill chưa đụng. Hỏi user bên nào đúng; nếu là file nguồn → `publish` file `.csd` đó đè lên `.json`, chạy thử lại cho ra `không đổi`, rồi mới sửa tiếp. Bỏ qua bước này là ghi đè mất phần user đã làm.

## 6. Ảnh không được file UI trỏ tới

`to-studio` chép ảnh mà file UI trỏ tới, và làm mới ảnh đã có trong project nếu nội dung đổi (ảnh đổi theo theme / trạng thái lúc chạy mà art vừa cập nhật). Ảnh chưa có trong project và không ai trỏ tới thì để yên; cần đưa hết sang để người dựng thử trong Cocos Studio → thêm `--all-textures`.

## 7. Art vẽ theo màn 1280, file UI vẫn 1136×640

Màn thiết kế của client là 1136×640; art mới xuất theo canvas 1280×640 (`canvas` trong manifest).

- File UI giữ node gốc 1136×640, `image_Bg` ở tâm (568, 320). Ảnh nền rộng hơn 1136 là bình thường; tọa độ node con giữ 1:1 theo mockup, tính bằng độ lệch so với tâm khung (ops.md mục Tọa độ).
- Lúc chạy code thu cả `image_Bg` bằng `Utility.scaleBgrToFitScreen2` (canvas 1280) thay cho `scaleBgrToFitScreen` (canvas 1136). Thấy canvas 1280 → ghi vào báo cáo cho `dev-feature` / `dev-art`; xem trong game mà khung tràn mép màn là code còn gọi bản 1136.
- Chữ: cỡ, màu, viền lấy từ `texts[]` của manifest (cùng hệ 1280 nên chép thẳng). Node chữ mượn từ feature khác thường mang màu và bóng cũ — chữ mockup không viền thì gỡ `ShadowEnabled` / `OutlineEnabled`, nếu không chữ tối trên nền sáng bị loang.
- Chữ trên biển / nút (tiêu đề): Text căn giữa theo chiều cao dòng của font, nên chữ tiếng Việt có dấu trông **cao hơn** tâm node (cỡ 40: nét chữ lệch lên ~6–8 px). Đo tâm biển trên ảnh nền (cột giữa, từ viền trên tới hết mép dưới, không tính bóng đổ), đặt tâm node thấp hơn tâm biển chừng đó, rồi xem trong game. Số `y` của chữ trong manifest là tâm theo cách công cụ của art vẽ, không chép thẳng được. Chữ cỡ nhỏ trên nhãn / pill / chấm: mục 8.

## 8. Chữ nằm trên một ảnh nền (nhãn, pill, nút, chấm đỏ, bong bóng)

Áp dụng cho **mọi** label đặt lên một ảnh nền, không riêng tiêu đề cỡ lớn. Đo 11/12 trong game (`font_default_bold`,
`VerticalAlignmentType` VT_Center, khung label cao hơn chữ), lệch của **nét chữ** so với tâm khung label (dương = cao hơn):

| Chữ | Lệch | Cỡ 10–16 |
|---|---|---|
| Chữ số (`9.400/10.200`, `3`) | 0 | 0 px |
| Chữ hoa không dấu (`NHAN QUA`, `MOI`) | +0,05–0,06 × cỡ | 0–0,5 px |
| Chữ hoa có dấu, tính cả dấu (`QUÀ TÍCH LŨY`) | +0,175 × cỡ | +1,8–2,8 px |
| Có viền | lệch giảm (cỡ 40 viền 4: +0,04 × cỡ) | — |

Engine gần như không làm lệch chữ; lệch trông thấy đến từ **dấu tiếng Việt** và từ **hình ảnh nền**. Quà Tích Lũy (update
2026-12-11): agent tự nhích mọi label lên +1 px so với tâm nền mà không đo → user hạ lại cả loạt. Vị trí user chốt (so với tâm
ảnh nền cùng ô): chữ hoa có dấu cỡ 14–16 (`QUÀ TÍCH LŨY`, `NHẬN QUÀ`) −1 đến −1,4 px (≈ −0,07 đến −0,1 × cỡ); chữ số, `MỚI`
0 đến −0,2 px; bong bóng có mũi nhọn ở đáy +1 px; ô điểm có gờ dưới +1,8 px.

Cách đặt:

1. **Tâm dọc của label = tâm phần thân ảnh nền**, không phải tâm cả ảnh: thân = vùng alpha > 200, bỏ mũi nhọn, gờ, bóng đổ.
   Ảnh cân (dải tiêu đề, nhãn bo tròn, chấm đỏ) thì trùng tâm ảnh; bong bóng có mũi / pill có gờ thì lệch 1–3 px — đo bằng
   alpha của ảnh (hoặc lấy từ bảng gắn ảnh của `dev-art-intake`).
2. **Chữ hoa có dấu tiếng Việt: hạ thêm ≈ 0,08 × cỡ chữ** (cỡ 14–16 ≈ 1–1,5 px; tiêu đề cỡ lớn xem mục 7). Chữ số / chữ không
   dấu: không bù. Chữ đổi lúc chạy (vd "QUÀ TÍCH LŨY" ↔ "NHẬN QUÀ") bù theo chữ có dấu.
3. **Không tự nhích lên / xuống khi chưa đo.** Không có số đo thì để đúng tâm thân nền theo 1 + 2.
4. **Chữ có viền vẽ lệch trái ~1 px** (viền 2, cỡ 10–18; tắt viền thì hết): ô nhỏ như chấm đỏ 15 px nhìn ra — nhích `x` +1 px hoặc
   giảm viền.
5. **Kiểm trong game:** chụp (`cocos-sim shot`), lấy hàng / cột điểm ảnh có nét chữ trong khung nền: tâm nét (không tính dấu)
   lệch tâm thân nền ≤ 0,5 px; chữ hoa có dấu thì tâm cả khối (gồm dấu) cao hơn tâm thân nền 0–1 px.

## 9. Những điều khác đã có chỗ riêng

| Chủ đề | Xem |
|---|---|
| Thứ tự key, cách viết số, trường trình soạn tự sinh, `UsedResources` | format.md |
| File nguồn `.csd`, file project `.ccs`, làm tròn "đúng nửa" theo phiên, 4 mép 9-slice | csd.md |
| Ô chứa 46×46 ảnh mặc định, tên node theo tiền tố, cách tách file | conventions.md |
| Cú pháp plan và các lệnh dựng ảnh | ops.md |

## Lỗi thường gặp

- Sửa file user đang dựng trong Cocos Studio → lần export sau đè mất, hoặc hai bản lệch nhau.
- Đặt ảnh nền / 9-slice / cỡ thẳng lên `image_Bg` ngoài cùng → `image_Bg` là ô chứa 46×46 không ảnh, nền nằm ở `image_Bg2`.
- Gắn mẩu 9-slice ngắn của art thẳng vào LoadingBar → thanh tiến độ bị kéo méo; dựng ảnh đúng cỡ bằng `stretch-image`.
- Tách ảnh trong plist có sẵn ra ảnh lẻ để Cocos Studio hiện được → nhân đôi tài nguyên. Dùng thẳng khung trong plist; project chưa có plist đó thì nhắn user import, node tạm thời không có ảnh.
- Đổi ảnh node đang bật 9-slice mà giữ 4 mép cũ.
- Gắn ảnh xong mà để nguyên màu / bóng chữ của node mượn → chữ lệch mockup, chữ tối trên nền sáng bị loang vì bóng chữ.
- Lấy bề ngang vùng table theo dải ô vẽ trong mockup thay vì mép trong của khung nền → table hụt so với khung.
- Đặt tâm chữ tiêu đề đúng bằng tâm biển → chữ có dấu trông lệch lên trên.
- Tự nhích label lên +1 px "cho cân" khi chưa đo → chữ trên nhãn / pill nằm cao (Quà Tích Lũy 2026-12-11: user hạ lại cả loạt). Theo mục 8.
- Đặt chữ theo tâm cả ảnh nền có mũi nhọn / gờ / bóng đổ (bong bóng, pill) → lệch khỏi thân nền 1–3 px; đo thân ảnh (mục 8).
- Sửa `.json` rồi quên đồng bộ project Cocos Studio → lần publish sau từ Cocos Studio đè mất.
- Tự viết / sửa `.csd`, `.ccs` bằng tay, hoặc tự chép `.plist` vào project thay cho việc thêm atlas bằng Cocos Studio.
- Commit / đẩy trong `ui_studio` thay user.
- Thấy ảnh mới có trong thư mục mà Cocos Studio không import rồi nghi file ảnh hỏng → kiểm trước xem `.ccs` có bị Cocos Studio ghi đè do pull lúc project đang mở không (`git status` ở máy có Cocos Studio).
- Thấy file UI chỉ đổi `0.1562` ↔ `0.1563` ở `PrePosition` / `PreSize` sau khi Publish từ Cocos Studio rồi đi tìm lỗi → đó là cách Cocos Studio làm tròn theo phiên (csd.md mục Làm tròn).

## Khi làm bản cho engine khác

Giữ nguyên trong `SKILL.md`: luồng tạo / sửa / soát / đồng bộ, hai điểm chờ duyệt, quy tắc "chỉ sửa qua công cụ", "một nơi sửa tại một thời điểm", "gắn art là dàn theo mockup trong cùng lượt", hai quy tắc cấu trúc (node cha ngoài cùng không mang ảnh, node cùng phạm vi chung một cha), và mục báo cáo.

Viết lại theo engine mới:

| Phần | Bản Cocos | Câu hỏi bản mới phải trả lời |
|---|---|---|
| Format file UI | format.md, `scripts/lib/lossless.js`, `core.js`, `format-profile.json` | file cảnh lưu thế nào, trường nào do trình soạn tự sinh, làm sao ghi lại không sinh diff |
| File nguồn của trình soạn | csd.md, `scripts/lib/csd.js`, `studio.js` | có tách "file nguồn" và "bản xuất" không; nếu không thì bỏ cả mục đồng bộ |
| Quy ước dựng node | conventions.md | loại node nào làm ô chứa, tên node bind với code ra sao |
| Thao tác của plan | ops.md, `scripts/lib/ops.js` | node mẫu lấy từ đâu, ảnh và 9-slice khai báo thế nào |
| Giới hạn của engine | file này | node nào không kéo giãn được, atlas dùng chung ra sao, trình soạn giữ trạng thái gì theo phiên |
| Số đo độ tin cậy | bảng trong `SKILL.md`, `rebuild_check.js`, `replay_history.js`, `csd_check.js` | đo lại trên file thật của project mới, không chép số |
