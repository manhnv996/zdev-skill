---
name: dev-ui-layout
description: Creates, edits and checks BidaMobile Cocos Studio UI layout files (.json under res/content) without opening Cocos Studio - builds new UI files from a design (file split, node tree, naming), swaps node images, adds or removes nodes, sets size, position and 9-slice, and keeps every editor-generated field (key order, number format, PrePosition, PreSize, margins, Scale9 fields, UsedResources) the way Cocos Studio writes it. Also converts between the published .json and the Cocos Studio source .csd and syncs a feature into its Cocos Studio project (.ccs). Use when UI .json files must be created or changed - the UI file list of a new feature, applying a dev-art-intake attach table, adding nodes a design needs, fixing image paths or sizes, checking a UI file's format - or when UI files must be brought into or out of a Cocos Studio project ("tạo file ui", "dựng ui", "list file ui", "gắn ảnh vào file ui", "thêm node ui", "sửa file ui", "update ui json", "check file ui", "chuyển csd", "đồng bộ cocos studio", "publish csd").
---

# dev-ui-layout - BidaMobile UI Layout Files

Tạo, sửa và soát file UI `.json` (đúng bản Cocos Studio xuất) bằng công cụ, giữ format đến từng ký tự.

```
design / spec của dev-feature ─► TẠO ─┐
dev-art-intake (bảng gắn ảnh) ─► SỬA ─┼─► file UI .json ─► dev-feature (code) / dev-art (bind node, đổi ảnh lúc chạy)
yêu cầu thêm / bỏ node ───────► SỬA ─┘                │
                                             ĐỒNG BỘ ─► project Cocos Studio (.csd + ảnh + .ccs) ─► user mở / chỉnh tiếp bằng Cocos Studio
```

## Phạm vi hiện tại

| Việc | Trạng thái |
|---|---|
| **Tạo** file UI mới từ design: tách file, dựng cây node | có |
| **Sửa** file có sẵn: đổi ảnh, thêm / bỏ node, chỉnh cỡ, vị trí, 9-slice | có |
| **Soát** format một file / một thư mục | có |
| **Đồng bộ** sang project Cocos Studio: `.json` → `.csd`, chép ảnh, đăng ký vào `.ccs`; và `publish` ngược `.csd` → `.json` | có — đã kiểm bằng Cocos Studio 3.10 ngày 2026-11-20 |
| File có animation timeline | chưa — sửa bằng Cocos Studio |
| Xuất `.tscn` cho Godot | chưa |

## Khung chung và phần theo engine

File này là khung làm việc, không phụ thuộc engine. Mọi thứ chỉ đúng với Cocos2d-x JS + Cocos Studio nằm ở `references/` và `scripts/`: [engine-notes.md](references/engine-notes.md) (giới hạn của engine, kèm bảng "khi làm bản cho engine khác"), format.md, csd.md, conventions.md, ops.md. Gặp một giới hạn mới của engine → ghi vào engine-notes.md, không thêm vào file này.

## Core Contract

- **Chỉ tạo / sửa file UI qua `scripts/ui_layout.js apply`.** Không viết tay, không `JSON.parse` rồi `JSON.stringify`: mất cách viết số (`1.0` thành `1`) và các trường trình soạn tự sinh sẽ lệch.
- **Mỗi file UI một nơi sửa tại một thời điểm.** Trước khi sửa file có sẵn, hỏi user file đó có đang được dựng dở trong Cocos Studio không (thay đổi chưa publish / chưa đẩy lên); nếu có → dừng, đưa bảng cho user làm.
- **Sửa `.json` xong thì project Cocos Studio phải được đồng bộ theo** (mục C), nếu không lần publish sau từ Cocos Studio sẽ đè mất phần skill làm. Không đồng bộ được (chưa có project, user chưa cho đụng `ui_studio`) → ghi rõ trong báo cáo.
- **Không commit / đẩy trong `ui_studio`.** Đó là repo riêng; skill chỉ ghi file, user xem lại rồi tự đẩy.
- **Bảng chờ duyệt và báo cáo in ra chat dạng markdown thường** để hiển thị thành bảng; các khối ```text trong skill chỉ là khuôn mẫu. Chỉ cây node, lệnh và JSON mới để trong khối code.
- **Plan phải được duyệt trước khi áp.** Tạo: duyệt danh sách file + cây node. Sửa: duyệt bảng thay đổi.
- **Áp xong chưa phải xong: chụp trong game và so với mockup theo [references/shot-review.md](references/shot-review.md)** (cắt từng vùng, phóng to, bảng lệch), sửa chỗ lệch rồi chụp lại — trước khi báo xong hay gửi ảnh cho user. Không kết luận "đúng" từ ảnh toàn màn.
- **Không tự thêm node mà design / bảng gắn ảnh không có.** Thấy thiếu thì đề xuất.
- **Thêm, bỏ, đổi tên node là đổi giao kèo với code** (bind theo tên). Luôn ghi vào báo cáo; không sửa JS ở skill này.
- **Chỉ làm việc với file đúng `Version` của hồ sơ format** (hiện `2.3.4`).

## Công cụ

Chạy từ thư mục gốc repo; `<skill>` là thư mục của skill này.

```bash
node <skill>/scripts/ui_layout.js show  <file | thư mục UI>     # cây node: loại, vị trí, cỡ, neo, 9-slice, ảnh
node <skill>/scripts/ui_layout.js check <file | thư mục UI>     # soát format
node <skill>/scripts/ui_layout.js apply <plan.json> [--dry-run] # tạo / sửa theo plan
node <skill>/scripts/ui_layout.js to-studio <thư mục UI> --project <project Cocos Studio> [--only A,B] [--dry-run]   # đồng bộ sang Cocos Studio
node <skill>/scripts/ui_layout.js to-csd <file.json> | publish <file.csd> [--edited]                              # chuyển 1 file
py -3 <skill>/scripts/shot_compare.py pair | bbox | scale ...   # so ảnh chụp với mockup (references/shot-review.md)
py -3 <skill>/scripts/node_overlap.py --gui <GUI> --node <node> | --rect x0,y0,x1,y1   # node chồng vùng, kể cả đang ẩn (simulator đang mở)
```

Plan và 6 thao tác (`create`, `copy`, `setImage`, `set`, `add`, `remove`): **bắt buộc đọc** [references/ops.md](references/ops.md) trước khi viết plan.

---

## A. Tạo file UI mới

### A1. Đọc đầu vào

- Design doc của feature (`docs/modules/{feature}/`), và spec nếu đã có — được gọi từ `dev-feature` Step A2 thì spec chưa viết, design doc (hoặc design ghi ngay trong yêu cầu) là đủ: có những màn nào, mỗi màn hiện gì, cái gì lặp lại, cái gì đổi theo dữ liệu, vào / ra bằng nút nào.
- **Bắt buộc đọc** [references/conventions.md](references/conventions.md): quy ước tách file, tên node, cách dựng node.
- Mockup của art nếu có (gói `dev-art-intake`): vị trí, kích thước. Có nhiều bản demo cho cùng một màn → hỏi user bản nào đúng, không chọn theo giờ file.

### A2. Tách file và chọn file mẫu

Lập danh sách file theo conventions.md (màn chính, popup, layer chứa table, node slot, icon sảnh). Với mỗi file, tìm **file mẫu**: màn cùng kiểu của một feature gần đây — `show` nó để xem cây.

| Nên | Khi |
|---|---|
| `copy` từ file mẫu rồi bỏ / thêm / đổi | màn có khung chuẩn giống mẫu: MainGui dạng Scene, GuideGui, PopupGui, icon sảnh |
| `create` rồi `add` từng node | cây nhỏ hoặc riêng của feature: node slot, layer, thanh nhúng |

Dù cách nào, node mới ưu tiên `like` một node cùng kiểu của feature mẫu (chữ, nút, thanh tiến độ) để cùng font, viền, màu với phần còn lại của game. Được `like` node từ nhiều feature khác nhau.
User chọn ảnh mặc định (A3) thì dùng `create`: `copy` kéo theo ảnh riêng của feature mẫu.

### A3. Dựng cây node

Hai quy tắc cấu trúc không được bỏ qua dù đã đọc conventions.md:

- **`image_Bg` ngoài cùng là ô chứa không ảnh, giữ cỡ 46×46.** Nền thật là node con `image_Bg2` (thêm `image_Bg2s`, `image_Bg3` khi nền nhiều lớp). Không đặt ảnh, 9-slice hay cỡ lên `image_Bg`.
- **Node cùng phạm vi gom dưới một ô chứa riêng `image_Bg{X}`** (nhãn + giá trị + icon + nền của cụm), để code ẩn / hiện / chạy action trên một node. Không rải nhãn của một cụm trực tiếp dưới `image_Bg`.
- **Chữ nằm trên ảnh nền:** tâm dọc = tâm phần thân ảnh nền (bỏ mũi nhọn / gờ / bóng đổ), chữ hoa có dấu hạ thêm ≈ 0,08 × cỡ chữ; không tự nhích khi chưa đo — [references/engine-notes.md](references/engine-notes.md) mục 8.

Với từng file, viết cây node: tên (đúng tiền tố), loại, vai trò, và đánh dấu:

- node code sẽ đổi lúc chạy (chữ, ảnh theo trạng thái) — vẫn cần giá trị mặc định hợp lý;
- ô giữ chỗ cho layer con (`image_BgLayer{X}`, cỡ = cỡ file Layer) và vùng table (`image_BgList`);
- cụm lặp → **không** dựng N bản; tách file `Node…Slot`.

Ảnh khi art chưa có — hỏi user chọn một cách, không tự quyết:

| Cách | Ý nghĩa |
|---|---|
| Mượn tạm ảnh của feature mẫu | copy ảnh vào `textures/` của feature mới (giữ tên cũ để nhận ra là ảnh mượn); nhìn được ngay trong game. Về sau `dev-art-intake` thay và dọn |
| Ảnh mặc định + cỡ | `"image": "default", "size": [w, h]` — node đúng chỗ, đúng cỡ nhưng không hiện gì |

Ảnh chung của game (khung trong `CommonContent.plist`: nút đóng, nền nút chuẩn, icon đồng hồ…) không phải ảnh mượn — dùng được ở cả hai cách, nhưng nêu rõ ở Gate A node nào dùng ảnh chung nào.
Chưa có mockup thì tọa độ, cỡ chữ, cỡ nút là số tự đặt: ghi rõ điều đó ở Gate A và ở mục "cần nhìn lại trong game" của báo cáo.

### Gate A: duyệt danh sách file và cây node

```text
dev-ui-layout: {feature} — đề xuất file UI

| File | Loại | Cỡ | Mẫu | Dùng cho |
|---|---|---|---|---|
| XxxMainGui | Scene | 1136×640 | copy MonthlyGratitudeMainGui | màn chính |
| XxxLayerReward | Layer | 700×400 | create | vùng danh sách quà (table) |
| XxxNodeRewardSlot | Node | — | create | 1 ô quà |

XxxNodeRewardSlot
  image_Bg                      ô chứa gốc 46×46, không ảnh
    btn_Reward                  vùng bấm ô quà
      image_BtnReward           nền ô — đổi theo trạng thái
      image_RewardIcon          icon quà — đổi theo dữ liệu
      image_RewardTick          dấu đã nhận, mặc định ẩn
    image_BgMilestone           cụm mốc — ẩn / hiện cả cụm
      image_BgMilestone2        nền mốc
      label_Milestone           số mốc

Ảnh: {mượn tạm của feature nào / mặc định}
Reply `OK`, hoặc ghi chỗ cần sửa.
```

In cây của **mọi** file trong bảng, gồm cả node con trực tiếp của node gốc nằm ngoài `image_Bg`. Ghi cỡ ở node có cỡ đáng kể (nền, ô giữ chỗ, nút) để user thấy được bố cục. Thứ design không nhắc mà màn cùng kiểu thường có (nút đóng, nền mờ kín màn) → đưa thành câu hỏi ngay dưới cây, không tự thêm.
Đây cũng là "danh sách UI files" mà `dev-feature` Step A2 cần. User sửa gì → cập nhật và hỏi lại.

### A4. Viết plan, áp, kiểm

1. Plan ở `docs/modules/{feature}/ui/ui-plan.json`. Tọa độ theo [references/ops.md](references/ops.md) mục Tọa độ.
2. `apply --dry-run` → đọc ghi chú → `apply`.
3. `check` thư mục: 0 lỗi.
4. Chụp trong game (ảnh màn của `dev-mock`, hoặc skill `cocos-sim`: nạp file bằng `ccs.load`, thêm vào scene, `shot --window`) và **so với mockup theo [references/shot-review.md](references/shot-review.md)**: cắt từng vùng, bảng lệch, sửa rồi chụp lại tới khi hết lệch. Format đúng chưa chắc bố cục đúng. Chưa chụp được (GUI cần dữ liệu thật) → ghi rõ trong báo cáo, màn đó chưa xong.
5. Đồng bộ sang Cocos Studio theo mục C, rồi báo cáo theo mục D.

---

## B. Sửa file có sẵn

### B1. Xác định scope

1. Thư mục UI của feature.
2. Nguồn thay đổi: bảng gắn ảnh của `dev-art-intake` (`docs/modules/{feature}/art/art-intake.md`), yêu cầu của user, hoặc design. Nhiều bản demo / mockup cho cùng một màn → hỏi user bản nào đúng trước khi viết plan.
3. File nào user đang dựng trong Cocos Studio (xem Core Contract).

### B2. Đọc hiện trạng

`show` và `check` thư mục UI **trước khi sửa** — để sau không nhận nhầm vấn đề có sẵn là lỗi do mình gây ra. `rg` tên field trong JS cho mọi node sắp bỏ hoặc đổi tên (`image_BgTitle2` → `imageBgTitle2`).

### B3. Viết plan

Các guard không được bỏ qua dù đã đọc ops.md:

- 9-slice của art (`L/R/T/B`) chép thẳng vào `scale9`; node đang bật 9-slice mà đổi ảnh thì phải ghi `scale9` mới hoặc `false`.
- Tọa độ lấy theo **độ lệch so với tâm một node mốc** trong mockup, đổi sang hệ của node cha. Không chép tọa độ tuyệt đối của mockup.
- Ảnh gắn vào `.json` là bản mặc định (trạng thái đầu, theme đầu, tiếng Việt).
- **Gắn art là dàn theo mockup trong cùng một plan, không để lại "lượt sau".** Với từng màn, đối chiếu `box` của các lớp và vị trí `texts` trong `gui_manifest.json` của art với file UI: nền, cụm thông tin, nút đóng, nút chính, tiêu đề, vùng danh sách. Cái nào lệch thì đưa vào plan (vị trí, cỡ, cỡ chữ); thứ mockup có mà file UI thiếu (icon cạnh số liệu…) thì thêm thành một dòng `+ node` trong bảng Gate B. Chỗ nào không lấy được số từ mockup thì ghi rõ trong báo cáo, không lặng lẽ bỏ qua.
- **Giới hạn của engine và trình soạn** — **bắt buộc đọc** [references/engine-notes.md](references/engine-notes.md) trước khi viết plan gắn art: loại node không kéo giãn 9-slice được và cách dựng ảnh thay thế, ảnh nằm trong atlas của feature khác, vùng danh sách đổi theo ô, file nguồn mới hơn bản publish, trình soạn giữ trạng thái theo phiên.
- Thêm một cụm node mới → cho cụm một ô chứa riêng `image_Bg{X}` (quy tắc 2 của conventions.md). Không gom lại node có sẵn nếu không được yêu cầu.
- Gắn art thì soát luôn **chữ** trong cùng plan: màu, viền, bóng, cỡ của từng node chữ theo mockup (references/engine-notes.md).
- **Vị trí dọc của chữ trên ảnh nền** (nhãn, pill, nút, chấm đỏ, bong bóng): theo engine-notes.md mục 8 — tâm thân ảnh nền + bù dấu
  tiếng Việt, không tự nhích khi chưa đo; sau khi áp, chụp trong game và đo tâm nét chữ so với thân nền.

### Gate B: duyệt bảng thay đổi

Chạy `apply --dry-run` trước để cột "Thay đổi" là số công cụ tính ra, rồi in bảng và dừng:

```text
dev-ui-layout: {feature} — plan sửa file UI

| Mã | File | Node | Thay đổi | Ghi chú |
|---|---|---|---|---|
| U1 | ATSEventMainGui | image_Bg2 | ảnh → textures/bg/atsevent_th_bg.png; cỡ 803×481 → 1162×606 | node con giữ vị trí |
| U2 | ATSEventNodeRewardSlot | + image_Sparkle1 (dưới btn_Reward) | node mới, ẩn, tại (28, 139) | code bật khi READY |
| U3 | ATSEventLobbyIcon | − image_BgReward2 | bỏ node | field imageBgReward2 còn trong JS → dev-art gỡ |

Reply `OK`, hoặc ghi mã cần sửa.
```

### B4. Áp và kiểm

`apply` → đọc từng ghi chú ("vị trí theo % của cha, dời…", "có ghim mép — xem lại…", "9-slice: giữ cỡ node…") → `check` 0 lỗi, cảnh báo mới so với B2 phải giải thích được → `git diff` một file: chỉ node trong plan và con trực tiếp của node đổi cỡ được phép khác → chụp trong game và so với mockup theo [references/shot-review.md](references/shot-review.md) (như A4 bước 4) → đồng bộ sang Cocos Studio (mục C).

---

## C. Đồng bộ sang project Cocos Studio

Làm sau mỗi lần tạo / sửa file UI (A4, B4), hoặc khi user muốn mở file của skill bằng Cocos Studio. Chi tiết format và giới hạn: [references/csd.md](references/csd.md) — **bắt buộc đọc** trước lần chạy đầu.

1. **Tìm project**: `D:\workspace\BidaMobile\ui_studio\<Feature>Content\` (thư mục có đúng 1 file `.ccs` và `cocosstudio/`). Hỏi user nếu không chắc project nào. Feature mới chưa có project → user chép một project có sẵn rồi đổi tên thư mục (hoặc đồng ý để skill chép); skill không tự dựng project từ con số 0.
2. **Chạy thử**: `to-studio <thư mục UI> --project <project> --dry-run`. Đọc từng dòng:

   | Dòng | Nghĩa |
   |---|---|
   | `mới` | file nguồn chưa có → sẽ tạo và đăng ký vào `.ccs` |
   | `đổi` | file nguồn đã có, khác bản publish → sẽ ghi đè, giữ `Visible` / `CanEdit` và 4 mép 9-slice cũ |
   | `không đổi` | file nguồn đã khớp |
   | `chép tài nguyên` | ảnh lẻ / font còn thiếu hoặc khác nội dung |
   | `CẦN XEM` | việc công cụ không làm: atlas chưa có trong project, file có animation timeline, tài nguyên không tìm thấy |

   File báo `đổi` mà skill không hề sửa → file nguồn và bản publish đã lệch nhau từ trước (ai đó sửa trong Cocos Studio chưa publish, hoặc ngược lại). **Dừng, hỏi user bên nào đúng** — ghi đè là mất phần bên kia.
   User chốt file nguồn mới hơn (đã sửa trong Cocos Studio, chưa publish) → `publish` file `.csd` đó đè lên `.json` trong thư mục UI, chạy thử lại cho ra `không đổi`, rồi mới sửa tiếp trên `.json`.
3. **Chạy thật**, rồi chạy lại lần nữa: phải ra `project đã khớp với file UI`.
4. **Kiểm ngược**: `publish` từng file `.csd` vừa ghi ra thư mục tạm, so với file UI của game — phải giống từng byte.
5. Báo user danh sách file đã ghi trong `ui_studio` và các mục `CẦN XEM`, kèm lời nhắc **đóng project trong trình soạn trước khi pull / nhận file mới** (engine-notes.md mục 4).

Chiều ngược lại — user sửa trong Cocos Studio rồi publish — vẫn như cũ: bản publish về repo client qua git. `publish <file.csd>` của công cụ chỉ dùng khi cần bản `.json` mà không có Cocos Studio: mặc định ra bản như Cocos Studio publish khi không sửa file, `--edited` ra bản như ngay sau khi sửa + lưu (hai bản chỉ khác ở giá trị đúng nửa — csd.md mục Làm tròn).

---

## D. Báo cáo

```text
dev-ui-layout xong: {feature}
{Tạo n file | Sửa n file} ({a} đổi ảnh, {b} node mới, {c} node bỏ). check: 0 lỗi.

Cho dev-feature / dev-art: file mới {…} · node mới {…} · node bỏ {…} · node đổi tên {…}
Ảnh mượn tạm: {…}
So với mockup: {bảng so theo references/shot-review.md — dòng còn lệch và lý do | màn chưa chụp được}
Cần nhìn lại trong game: {node đổi cỡ nhiều, node con bị dời, màn chưa xem}
Cocos Studio: {đã đồng bộ n file vào <project> (m file mới, k ảnh chép) | CHƯA đồng bộ: lý do — đừng publish đè từ Cocos Studio} · cần xem: {atlas thiếu, file có timeline…}
```

Không commit. Nếu feature có `dev-status.md`: ghi file UI nào do skill tạo / sửa.

## Độ tin cậy của công cụ

Công cụ chỉ đáng tin khi được đo trên file thật: đọc → ghi lại không đổi byte nào, dựng lại file thật từ con số 0, lặp lại các lần sửa trong lịch sử git, chuyển qua lại với file nguồn của trình soạn, và mở bằng trình soạn thật. Số đo hiện tại và phần chưa khớp: [references/measurements.md](references/measurements.md).
Đổi quy tắc tính hoặc trình soạn đổi phiên bản → chạy lại các script đo và cập nhật file đó; không sửa số bằng tay.

## Common Mistakes

- Viết / sửa `.json` bằng Edit hay script riêng "cho nhanh" → sai thứ tự key, sai dạng số, `UsedResources` lệch.
- Rải nhãn, giá trị, icon của một cụm trực tiếp dưới `image_Bg` → gom dưới ô chứa riêng `image_Bg{X}`.
- Dựng thanh tiến độ theo cỡ thanh cũ (ngắn hơn và thụt vào so với rãnh) → thanh lệch khỏi rãnh mới; lấy mép trái và chiều dài theo rãnh trong mockup.
- Gắn art cho ô mà quên vùng table (file `Layer{X}`, `image_BgList`, `image_BgLayer{X}`) → dãy ô không khớp mockup, bị cắt hoặc thừa khoảng trống.
- Dựng sẵn N ô lặp trong file cha thay vì tách file `Node…Slot`.
- Tạo node mới từ mẫu chung trong khi feature mẫu đã có node cùng kiểu → chữ, nút lệch kiểu với phần còn lại; dùng `like`.
- Chép tọa độ tuyệt đối từ mockup (canvas art 1280×640, y hướng xuống) vào `position`.
- Bỏ node mà không dò JS → `syncAllChild` bind ra `null`.
- Để lại một ảnh không commit (coi là thừa) trong khi file UI vẫn còn node trỏ tới nó — thường là node **đang ẩn** (cụm bị tắt
  nhưng chưa bỏ) → máy khác pull về thiếu ảnh. Trước khi bỏ một ảnh khỏi commit: `rg <tên ảnh> res/content src` phải ra trống;
  trước khi commit file UI: mọi `textures/...` nó trỏ tới đều có trong `git ls-files`.
- Thêm node tên trùng node khác trong file → code bind theo tên sẽ lẫn.
- Coi `check` 0 lỗi là xong → phải nhìn trong game.
- Read ảnh chụp toàn màn rồi báo "giống mockup" → chữ lệch 5 px, chữ to hơn 15 %, nút nhỏ hơn, node bị đè đều lọt (IAA update 4, 2026-12-22). Cắt từng vùng bằng `shot_compare.py pair`, lập bảng lệch (references/shot-review.md).
- Thu ảnh art theo cỡ canvas vì "to hơn mockup" → canvas có lề trong suốt, phần có hình bị nhỏ đi. So vùng có hình (`shot_compare.py bbox`) với mockup.
- Tự nhích label lên / xuống 1 px "cho cân" mà không đo → user phải chỉnh lại cả loạt (engine-notes.md mục 8).
- Dời một node theo mockup mà không dời các node cùng vùng (dòng chữ ngay trên nút, vùng danh sách ngay trên dòng chữ) → đè lên nhau. Dời cả vùng trong một lượt; node mockup không có thì đặt vào khoảng trống giữa hai node đã dời.
- Thấy `to-studio --dry-run` báo `đổi` ở file mình không sửa mà vẫn chạy thật → ghi đè thay đổi user chưa publish.
- Bỏ qua mục "Lỗi thường gặp" của [references/engine-notes.md](references/engine-notes.md): các lỗi gắn với engine và trình soạn nằm ở đó.
