# Plan và các thao tác của `ui_layout.js apply`

Plan là một file JSON, đặt ở `docs/modules/{feature}/ui/ui-plan.json`. Chạy từ thư mục gốc repo.

```json
{
  "uiDir": "res/content/event/accumulatetokenspendinevent",
  "resRoot": "res",
  "ops": [
    { "file": "ATSEventMainGui", "op": "setImage", "node": "image_Bg2", "image": "textures/bg/atsevent_th_bg.png" }
  ]
}
```

- `file`: tên file UI, không cần `.json`.
- `node`: tên node. Tên xuất hiện nhiều lần trong file thì ghi đuôi đường dẫn `cha/con` đủ để phân biệt. Node gốc tên `Scene` / `Layer` / `Node` theo loại file.
- Thao tác chạy theo thứ tự trong `ops`. Có một thao tác lỗi → **không ghi file nào**.
- Chạy lại cùng plan lần hai không đổi gì.
- `assetDir` (tùy chọn): nơi tìm ảnh `textures/…` nếu khác `uiDir`.

## `create` — file mới chỉ có node gốc

```json
{ "file": "XxxLayerReward", "op": "create", "type": "Layer", "size": [700, 400] }
```

| `type` | Node gốc | `size` |
|---|---|---|
| `Scene` | `Scene` | mặc định 1136×640 |
| `Layer` | `Layer` | bắt buộc |
| `Node` | `Node` | mặc định 0×0 |

File đã có → giữ nguyên, không ghi đè. `ID` băm từ tên file nên tạo lại ra đúng ID cũ.

## `copy` — file mới chép từ một file mẫu

```json
{ "file": "XxxGuideGui", "op": "copy", "from": "res/content/monthlygratitude/MonthlyGratitudeGuideGui.json" }
```

Giữ nguyên cả cây node, đổi `Name` và `ID`. Sau đó dùng `remove` / `add` / `set` / `setImage` để biến thành màn của feature mới.
Công cụ liệt kê ảnh của file mẫu chưa có ở thư mục mới: mỗi ảnh hoặc được thay (`setImage`), hoặc được copy sang làm ảnh mượn tạm.
Nhớ đổi tên các node mang tên riêng của feature mẫu.

## Ảnh cho LoadingBar: `stretch-image`

LoadingBar không kéo 9-slice được, nên mẩu 9-slice của art phải được dựng thành ảnh đúng cỡ node trước khi gắn:

```bash
node <skill>/scripts/ui_layout.js stretch-image <uiDir>/textures/xxx_progress_bar.png --scale9 13,13,0,0 --size 192x25 --out <uiDir>/textures/xxx_lobby_progress_bar.png
```

- Giữ nguyên 4 mép, lặp vùng giữa cho đủ cỡ; không lọc, không làm mờ. Vùng giữa không đồng nhất thì lệnh in `CẦN XEM` — mở ảnh ra nhìn.
- Ảnh ra là **ảnh dẫn xuất của client**: đặt tên theo chỗ dùng, giữ mẩu gốc của art nguyên vẹn, ghi vào báo cáo. Art đổi mẩu gốc hoặc node đổi cỡ → dựng lại, tên giữ nguyên.
- Gắn bằng `setImage` như ảnh thường (không ghi `scale9`), cỡ node = cỡ ảnh.

## Tách một khung của plist thành ảnh lẻ: `extract-frame`

Mặc định **không dùng**: ảnh nằm trong plist có sẵn thì gắn thẳng bằng `{ "plist", "frame" }` (engine-notes.md mục 2). Chỉ tách khi user muốn ảnh riêng cho feature.

```bash
node <skill>/scripts/ui_layout.js extract-frame res/content/relichunt/RelicHuntShopContent.plist --frame rh_shop_icon_1.png --out <uiDir>/textures/xxx_rh_icon_token.png
```

Tách đúng từng điểm ảnh của khung (kể cả khung bị xoay khi đóng atlas, và viền trong suốt đã bị cắt), ra ảnh lẻ đúng cỡ gốc. Ảnh ra là ảnh dẫn xuất của client như `stretch-image`: ghi vào báo cáo; khung gốc đổi thì tách lại.

## `setImage` — đổi ảnh

| Trường | Ý nghĩa |
|---|---|
| `image` | `"textures/x.png"` (tính từ `uiDir`, hoặc từ `res` như `content/common/textures/x.png`) · `{ "plist": "CommonContent.plist", "frame": "common_x.png" }` · `"default"` (ảnh giữ chỗ, không hiện gì) |
| `scale9` | `{ "l", "r", "t", "b" }` = 4 mép theo điểm ảnh của ảnh mới → bật 9-slice. `false` → tắt. Node đang bật 9-slice thì **bắt buộc** ghi một trong hai |
| `size` | `[w, h]` đặt cỡ node; `"keep"` giữ cỡ cũ. Không ghi: ảnh thường lấy cỡ ảnh, ảnh 9-slice giữ cỡ node |
| `key` | chỉ cho Button: `NormalFileData` (mặc định) / `PressedFileData` / `DisabledFileData` |
| + mọi trường của `set` | áp sau khi đổi ảnh |

Công cụ tự làm: `Size` theo ảnh, `Scale9Width/Height` (và `Origin` khi cần), `PreSize`, 4 lề, vị trí node con đặt theo %, `UsedResources`.
9-slice của art ghi `L/R/T/B` → chép thẳng vào `l/r/t/b`.

```json
{ "file": "ATSEventLobbyIcon", "op": "setImage", "node": "image_Bg2",
  "image": "textures/atsevent_th_lobby_bg.png", "scale9": { "l": 94, "r": 52, "t": 0, "b": 0 }, "size": [324, 99] }
```

## `set` — chỉnh thuộc tính

| Trường | Key trong file |
|---|---|
| `position: [x, y]` | `Position` — gốc tọa độ là góc trái dưới của node cha |
| `size: [w, h]` | `Size` |
| `anchor: [ax, ay]` | `AnchorPoint` |
| `scale: [sx, sy]` | `Scale` |
| `visible: false` | `VisibleForFrame` |
| `alpha: 0–255` | `Alpha` |
| `text`, `fontSize` | `LabelText` / `ButtonText`, `FontSize` |
| `rename: "tên mới"` | `Name` — phải báo `dev-art` vì field JS đổi theo |
| `props: { "Key": giá trị }` | key bất kỳ có trong hồ sơ format; object con viết `{ "X": 1, "Y": 2 }`; `null` để gỡ key |

Đổi cỡ node có con: con đặt vị trí theo % được dời theo; con có ghim mép / cỡ theo % được liệt kê để xem lại.

Màu và kiểu chữ qua `props`, ví dụ chữ vàng có viền nâu:

```json
{ "file": "XxxMainGui", "op": "set", "node": "label_Title",
  "props": { "CColor": { "R": 255, "G": 214, "B": 64 }, "OutlineEnabled": true, "OutlineSize": 2, "OutlineColor": { "R": 90, "G": 46, "B": 14 } } }
```

Thành phần màu bằng 255 và thành phần neo bằng 0 tự được lược đi như Cocos Studio.

Căn chữ cũng qua `props`: `"HorizontalAlignmentType": "HT_Center"` hoặc `"HT_Right"`, `"VerticalAlignmentType": "VT_Center"` hoặc `"VT_Bottom"`. Căn trái / căn trên là **không có key** → ghi `null` để gỡ.

## `add` — thêm node

| Trường | Ý nghĩa |
|---|---|
| `parent` | node cha |
| `name` | tên node mới, đúng tiền tố (`image_`, `label_`, `text_`, `btn_`…) |
| `template` | node mẫu chung — bảng dưới |
| `like` | thay cho `template`: nhân bản một node có sẵn — `"label_Name"` (cùng file) · `"FileKhac#label_Name"` (cùng thư mục UI) · `"res/content/monthlygratitude/MonthlyGratitudeMainGui#btn_Close"` (feature khác, đường dẫn từ gốc repo) |
| `withChildren` | `true`: nhân bản cả node con; mọi node trong cụm được cấp `Tag` mới |
| `names` | `{ "tên con cũ": "tên con mới" }` — đổi tên node con trong cụm nhân bản |
| `after` / `before` | tên node anh em để chèn cạnh; không ghi thì thêm cuối (vẽ trên cùng) |
| `image` + mọi trường của `setImage` / `set` | áp cho node mới |

| `template` | Là gì |
|---|---|
| `container` | ô chứa vô hình 46×46 (ImageView ảnh mặc định), neo giữa |
| `image` | ImageView ảnh lẻ, không 9-slice. **Bắt buộc ghi `image`** (đường dẫn, khung trong plist, hoặc `"default"`) — thiếu thì công cụ báo lỗi |
| `label` | Text `font_default_bold.ttf`, chữ trơn; mẫu hiện tại cỡ chữ 26, khung 300×60 |
| `labelOutline` | Text `font_default_bold.ttf`, có viền; mẫu hiện tại cỡ chữ 15, khung 900×80, màu chữ + viền của node mẫu |
| `button` | vùng bấm vô hình (ảnh `Default/Button_*`, 9-slice, bật chạm) |
| `loadingbar` | thanh tiến độ. **Bắt buộc ghi `image`** như `image` |
| `sprite`, `bmfont`, `panel`, `pageview` | Sprite, chữ font bitmap, Panel, PageView |

Node mẫu là một node thật của feature gần đây (`scripts/format-profile.json` → `templates`), nên mang sẵn chữ, cỡ chữ, khung và màu của node đó. Với node chữ luôn ghi `text`, `fontSize`, `size` (màu qua `props`) — thiếu `text` công cụ sẽ nhắc trong ghi chú.
`like` cũng vậy: node nhân bản giữ nguyên ảnh, màu, chữ, căn lề của node nguồn; cái gì không muốn thừa hưởng thì ghi đè (`"image": "default"`, `props`).

Node đã tồn tại dưới cha đó → không tạo thêm, chỉ áp thuộc tính.
Node mẫu chung mang kiểu chữ, màu của một node điển hình; **ưu tiên `like`** khi feature mẫu đã có node cùng kiểu, hoặc ghi rõ `fontSize` / `props`.

Một nút đầy đủ là 3 node:

```json
{ "file": "XxxMainGui", "op": "add", "parent": "image_Bg", "name": "btn_Claim", "template": "button", "position": [23, -200], "size": [209, 74] },
{ "file": "XxxMainGui", "op": "add", "parent": "btn_Claim", "name": "image_BtnClaim", "template": "image",
  "image": { "plist": "CommonContent.plist", "frame": "common_new_btn_green.png" }, "position": [104.5, 37] },
{ "file": "XxxMainGui", "op": "add", "parent": "btn_Claim", "name": "label_Claim", "template": "labelOutline", "position": [104.5, 40], "text": "Nhận", "fontSize": 24 }
```

Hoặc nhân bản cả cụm từ feature mẫu:

```json
{ "file": "XxxMainGui", "op": "add", "parent": "Scene", "name": "btn_Close", "position": [0, 640],
  "like": "res/content/monthlygratitude/MonthlyGratitudeMainGui#btn_Close", "withChildren": true }
```

## `remove` — bỏ node

```json
{ "file": "ATSEventMainGui", "op": "remove", "node": "image_BgTitle2" }
```

Bỏ cả node con. Node không còn thì bỏ qua. Trước khi bỏ: `rg` tên field trong JS của feature (`image_BgTitle2` → `imageBgTitle2`) và ghi vào báo cáo để `dev-art` gỡ.

## Tọa độ

- `Position` của node con tính từ **góc trái dưới của node cha**, trục y hướng lên.
- Ô chứa 46×46 neo giữa: con đặt (23, 23) là đúng tâm ô. Vì vậy cụm đặt quanh tâm màn là: `image_Bg` tại (568, 320), con của nó tại `(23 + dx, 23 + dy)` với `dx`, `dy` là độ lệch so với tâm màn.
- Con của một nút cỡ `w×h`: tâm nút là `(w/2, h/2)`.
- Mockup của art dùng trục y hướng xuống và canvas có thể khác cỡ màn thiết kế (art 1280×640, client 1136×640) → đổi theo **độ lệch so với tâm một node mốc**, đảo dấu y, không chép tọa độ tuyệt đối.
- Con của PageView: trang thứ `i` đặt tại `x = i × bề ngang`.
