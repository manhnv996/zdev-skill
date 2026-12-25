# Quy ước dựng UI của BidaMobile

Rút từ 61 file UI của `bpcustom`, `heistevent`, `monthlygratitude`, `streakchampionshipevent`, `royalstickcollection`, `accumulatetokenspendinevent`.
Feature đang làm đã có file UI thì **cách dựng đang có được ưu tiên** hơn bảng dưới.

## Tách file

| File | `Type` | Khi nào tách | Số file mẫu |
|---|---|---|---|
| `{Prefix}MainGui` | Scene 1136×640 | màn chính của feature | 4 |
| `{Prefix}MainGui` | Layer 1136×640 | màn chính mở đè lên GUI khác (BPCustom, Quà Tích Lũy) | 2 |
| `{Prefix}Popup{X}Gui`, `{Prefix}GuideGui`, `{Prefix}ResultGui`, `{Prefix}{X}Gui` | Scene 1136×640 | mỗi popup / màn phụ một file | 20 |
| `{Prefix}Layer{X}` | Layer, cỡ của vùng | một vùng hoặc tab của GUI có nội dung riêng — nhất là vùng chứa table view | 13 |
| `{Prefix}Node{X}Slot` | Node | ô của table view, hoặc phần tử lặp nhiều lần | 12 |
| `{Prefix}Node{X}` | Node | cụm dùng lại nhưng không phải ô danh sách (trang guide, mascot) | 4 |
| `{Prefix}LobbyIcon` | Layer 60×60 | icon ở sảnh | 4 |
| `{Prefix}LobbyIcon` | Node | thanh nhúng vào màn khác | 2 |

Nguyên tắc tách:

- Thứ gì code tạo nhiều bản (`new {Prefix}Node{X}Slot()` trong table) → file `Node` riêng. Không dựng sẵn N ô trong file cha.
- Vùng có table view → file `Layer{X}` riêng, bên trong có `image_BgList` đúng bằng cỡ layer; file cha chỉ đặt một ô giữ chỗ `image_BgLayer{X}` cùng cỡ.
- Popup không dựng chung file với màn chính.
- Đặt tên theo **vai trò** của màn, không theo số màn: màn chính của feature là `{Prefix}MainGui` kể cả khi nó hiện dưới dạng một khung nhỏ; màn kiểu offer / thông báo / mời tham gia là `{Prefix}PopupGui` (hoặc `{Prefix}Popup{X}Gui`). Feature chỉ có một màn thì vẫn xét theo vai trò đó; không rõ thì hỏi ở Gate A.
- Mỗi file UI ứng với đúng một class JS cùng tên (`extends BaseScreen`, `syncAllChild`).

## File mẫu để bắt đầu

| Cần dựng | Mẫu nên xem / chép |
|---|---|
| Màn chính dạng Scene | `res/content/monthlygratitude/MonthlyGratitudeMainGui.json`, `res/content/heistevent/HeistEventMainGui.json` |
| Màn chính mở đè (Layer) | `res/content/bpcustom/BPCustomMainGui.json`, `res/content/event/accumulatetokenspendinevent/ATSEventMainGui.json` |
| Popup mời tham gia | `res/content/heistevent/HeistEventPopupGui.json`, `res/content/monthlygratitude/MonthlyGratitudePopupGui.json` |
| Màn hướng dẫn nhiều trang | `res/content/monthlygratitude/MonthlyGratitudeGuideGui.json` |
| Màn kết quả | `res/content/heistevent/HeistEventResultGui.json` |
| Layer chứa table | `res/content/monthlygratitude/MonthlyGratitudeLayerTask.json` |
| Ô của table | `res/content/monthlygratitude/MonthlyGratitudeNodeTaskSlot.json`, `res/content/royalstickcollection/RoyalStickCollectionNodeAccumulateSlot.json` |
| Icon sảnh | `res/content/monthlygratitude/MonthlyGratitudeLobbyIcon.json` |
| Thanh nhúng vào màn khác | `res/content/bpcustom/BPCustomLobbyIcon.json` |

`show` file mẫu trước khi quyết `copy` hay `create`. Chép xong phải đổi tên các node mang tên riêng của feature mẫu và thay / mượn ảnh.

## Tên node

Code bind theo tên: `image_BgList` → field `imageBgList`. Tên gồm **tiền tố + `_` + PascalCase**, đúng một dấu gạch dưới.

| Tiền tố | Loại node | Ghi chú |
|---|---|---|
| `image_` | ImageView, LoadingBar, Sprite | 642 node |
| `label_` | Text, TextBMFont | chữ thường |
| `text_` | Text | chữ có thẻ màu (`CustomRichText`) — chỉ node `text_` mới hiện được `<color>`. Dòng ghép số liệu hay đổi màu một phần (đếm ngược, mô tả có số) thường là `text_`; không chắc chuỗi có thẻ màu hay không → hỏi ở Gate A |
| `btn_` | Button | |
| `panel_` | Panel | |
| `page_` | PageView | |

Trong 61 file: **không có** tên node trùng trong một file, **không có** node sai tiền tố. Giữ như vậy.

Tên quen dùng: `image_Bg` (ô chứa gốc, không ảnh), `image_Bg2` (nền nhìn thấy), `image_Bg2s` / `image_Bg3` (lớp nền tiếp theo), `image_BgList` (vùng table), `image_Bg{X}` + `image_Bg{X}2` (ô chứa cụm X + nền của cụm), `btn_{X}` + `image_Btn{X}` + `label_{X}`.

## Cách dựng node

### Hai quy tắc bắt buộc về cấu trúc

**1. Node cha ngoài cùng không mang ảnh.** Con trực tiếp của node gốc là ô chứa `image_Bg`: ImageView ảnh mặc định (`Default/ImageFile.png`), **giữ nguyên cỡ 46×46**, neo giữa, đặt ở tâm màn / tâm layer / (0, 0) của node slot. Ảnh thật nằm ở node con:

| Node con | Dùng cho |
|---|---|
| `image_Bg2` | nền nhìn thấy (ảnh thật, thường 9-slice). Chưa có ảnh thì vẫn để node này với ảnh mặc định |
| `image_Bg2s` | lớp nền thứ hai chồng lên `image_Bg2` (biến thể theo hạng / trạng thái, mảnh ghép thứ hai của nền) |
| `image_Bg3`, … | lớp tiếp theo khi nền cần nhiều lớp |

Không đặt ảnh, không bật 9-slice, không đổi cỡ `image_Bg`. Con của ô chứa 46×46 đặt tại (23, 23) là nằm đúng tâm.
Đo trên 6 feature gần đây: 57/57 file có `image_Bg` đều là ô chứa không ảnh cỡ 46×46 (4 file còn lại là icon sảnh, gốc là `btn_Icon`); dưới nó có `image_Bg2` ở 49 file, `image_Bg2s` ở 4 file.

**2. Các node cùng phạm vi gom chung một node cha.** Nhãn + giá trị + icon + nền riêng của cùng một cụm (điểm, thời gian, tiến độ, phần thưởng, tiêu đề…) đặt dưới một ô chứa riêng `image_Bg{X}` — cũng là ImageView ảnh mặc định 46×46 — kể cả khi cụm không có nền nhìn thấy. Nền của cụm, nếu có, là `image_Bg{X}2`.
Lý do: khi cần hiện / ẩn / chạy action cho cả cụm, hoặc design đổi và phải bỏ cụm đi, chỉ thao tác trên một node cha.

```
image_Bg                ô chứa gốc 46×46, không ảnh
  image_Bg2             nền nhìn thấy
  image_Bg2s            lớp nền thứ hai (khi cần)
  image_BgTitle         cụm tiêu đề
    image_Title
    label_Title
  image_BgScore         cụm điểm: ẩn / hiện cả cụm bằng một node
    image_BgScore2      nền cụm (khi có)
    label_ScoreName
    label_Score
  image_BgTime
    image_BgTime2
    text_Time
```

Không cần gom: node đứng một mình không thuộc cụm nào (nút đóng, nút trợ giúp), và node con của nút (`btn_X` đã là cha của `image_BtnX` + `label_X`).
Quy tắc 2 là hướng dựng đã chốt nhưng các feature có sẵn chưa theo đều (6 feature gần đây: 94/210 node chữ nằm trong ô chứa riêng của cụm, 58 nằm trên ảnh thật, 13 nằm trực tiếp dưới `image_Bg`). **File mới dựng theo quy tắc.** File có sẵn giữ cách đang có: đổi cha là đổi tọa độ và tên field code đang bind, nên chỉ gom lại khi được yêu cầu.

`check` nhắc khi `image_Bg` ngoài cùng mang ảnh hoặc khác cỡ 46×46, và khi có node chữ nằm trực tiếp dưới `image_Bg`.

Tỉ lệ chung: 292/632 ImageView của 6 feature là ô chứa (ảnh mặc định, neo giữa), dùng để gom cụm và làm gốc tọa độ.

**Nút.** 96/98 nút là vùng bấm vô hình (ảnh `Default/Button_*.png`, bật 9-slice, `TouchEnable`), phần nhìn thấy là node con:

```
btn_Receive         vùng bấm
  image_BtnReceive  ảnh nút
  label_Receive     chữ trên nút
```

**Chữ.** 201/205 Text dùng `font_default_bold.ttf`; 135 trơn, 62 có viền, 8 có bóng.
Chữ ghi trong file UI chỉ để **xem trước**: lúc chạy code đặt lại theo key ngôn ngữ (`fr.Localization.text`) hoặc theo dữ liệu. Viết tiếng Việt có dấu, đúng câu dự kiến của bản `vi`; node hiện số liệu thì ghi một giá trị mẫu có độ dài thực tế (`88.000`, `6 ngày 23:59:59`). Chữ nào trong file mà code không đặt lại sẽ hiện nguyên như vậy ở mọi ngôn ngữ — nên ở Gate A đánh dấu node chữ nào cần key ngôn ngữ để `dev-feature` làm tiếp.

**Màn Scene** (theo MonthlyGratitude / RoyalStickCollection / HeistEvent):

```
Scene 1136×640
  image_FullBg                      nền kín màn 1282×642 tại (568, 320)
  image_Bg (568, 320)               ô chứa giữa màn
    image_Bg2                       panel
    image_BgTitle                   cụm tiêu đề: image_Title / label_Title
    image_BgLayer{X}                ô giữ chỗ cho từng Layer, cỡ = cỡ file Layer
  btn_Close (0, 640) neo (0, 1)     góc trái trên → image_BtnClose
  btn_Help (1136, 640) neo (1, 1)   góc phải trên → image_BtnHelp
```

Cụm tiêu đề nằm dưới `image_Bg` ở 20/26 file (đi cùng panel); 6 file đặt nó ngang hàng `image_Bg` khi tiêu đề ghim theo mép màn. `image_FullBg`, `btn_Close`, `btn_Help` là khung thường gặp chứ không bắt buộc: design không nhắc thì hỏi ở Gate A, không tự thêm.

**Layer**: `image_Bg` tại tâm layer → `image_Bg2` (nền) + `image_BgList` (cỡ bằng layer).

**Node slot**: gốc 0×0 → `image_Bg` tại (0, 0) → nội dung ô.

**Icon sảnh**: Layer 60×60 → `btn_Icon` → `image_Bg`, `image_Icon`, `image_Name` → `label_Name`, `image_Notify`.

## Ảnh

- Ảnh riêng của feature: `textures/…` cạnh file UI, tên theo `dev-art-intake` (references/naming-rules.md của skill đó).
- Ảnh chung: frame trong plist (`CommonContent.plist`…) hoặc `content/common/textures/…` tính từ thư mục `res`.
- Ảnh trong `.json` là bản **mặc định** (trạng thái đầu, theme đầu, tiếng Việt); các bản khác do code đổi lúc chạy.
- Không thêm node ảnh mà design / art không có; thiếu thì báo.
