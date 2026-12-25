# Format file UI `.json` (Cocos Studio, Version 2.3.4)

Mọi điều dưới đây đều **đo trên file thật của repo**, không phải suy đoán. Số liệu: 738 file `2.3.4`, 14.044 node.
Phần máy đọc nằm ở `scripts/format-profile.json` (sinh bằng lệnh `profile`); file này là bản cho người đọc.

## Khung file

```json
{
  "ID": "<guid chữ thường>",
  "Version": "2.3.4",
  "Name": "<đúng tên file, không đuôi>",
  "Content": {
    "Content": {
      "Animation": { "Duration": 0, "Speed": 1.0, "Timelines": [], "ctype": "TimelineActionData" },
      "AnimationList": [],
      "ObjectData": { … cây node … },
      "UsedResources": [ … ],
      "ctype": "GameFileData"
    }
  },
  "Type": "Scene | Layer | Node"
}
```

| `Type` | Node gốc | Cỡ node gốc |
|---|---|---|
| `Scene` | `SingleNodeObjectData`, tên `Scene` | 1136×640 |
| `Layer` | `LayerObjectData`, tên `Layer` | cỡ của layer |
| `Node` | `SingleNodeObjectData`, tên `Node` | 0×0 |

Chữ: UTF-8 không BOM, xuống dòng CRLF, thụt 2 dấu cách, `{}` và `[]` rỗng viết liền, **không** có dòng trống cuối file.
Repo còn 67 file cũ `2.3.2.3` — công cụ không sửa các file đó.

## Thứ tự key

Mỗi loại node (`ctype`) có một thứ tự key cố định: 0 xung đột trên 14.044 node, 15 loại. Thứ tự nằm trong `format-profile.json` → `keyOrder`.
Key mang **giá trị mặc định thì không có mặt** trong file:

| Key | Vắng mặt nghĩa là |
|---|---|
| `Scale9Enable`, `TouchEnable`, `IsCustomSize`, `PositionPercentXEnabled`, `PositionPercentYEnabled` | `false` |
| `VisibleForFrame` | `true` (node hiện) |
| `Alpha` | 255 |
| `Scale9OriginX`, `Scale9OriginY`, `RotationSkewX`, `RotationSkewY`, 4 lề | 0 |
| `Children` | không có con |
| `CColor: {}` | trắng (luôn có mặt, rỗng khi trắng) |

Thành phần của object con cũng bị lược khi mang giá trị mặc định (`subDefaults` trong hồ sơ): thành phần neo bằng 0 (`"AnchorPoint": { "ScaleY": 0.5 }` nghĩa là neo (0, 0.5)), thành phần màu bằng 255 ở **mọi** thẻ màu (đối chiếu với file nguồn: 44.957 lần lược, 0 lần ghi). `Position`, `Size`, `Scale`, `PrePosition`, `PreSize` luôn ghi đủ.

## Số

- **Số nguyên**: `Tag`, `ActionTag`, `FontSize`, `Scale9*`, `Alpha`, thành phần màu… (danh sách `intKeys` trong hồ sơ).
- **Số thực**: Cocos Studio giữ số thực 32-bit và ghi **tối đa 4 chữ số thập phân, luôn có ít nhất 1** — `23.0`, `0.5`, `0.6522`.
  Đúng nửa ở chữ số thứ 5 (`0.15625`), chỉ gặp ở `PrePosition` / `PreSize`: **tùy phiên Cocos Studio đã publish file** — file không bị sửa trong phiên thì chép số của file nguồn (ra xa 0, `0.1563`), file bị sửa + lưu thì cả file được tính lại về số chẵn (`0.1562`); không file nào lẫn cả hai. Đo bằng Cocos Studio thật ngày 2026-11-20 và đối chiếu trên 522 cặp file — xem [csd.md](csd.md) mục Làm tròn.
  Công cụ: file mới dựng và file chưa có giá trị đúng nửa nào → ra xa 0; sửa file có sẵn → số mới theo kiểu của file đó.
  Trình soạn giữ số gốc chính xác hơn bản ghi ra, nên tính lại có thể lệch 1 đơn vị cuối → công cụ **giữ nguyên giá trị cũ khi lệch không quá 0.00016**.

## Trường trình soạn tự sinh

Với node con có `Position (x, y)`, `Size (w, h)`, `AnchorPoint (ax, ay)`, cha cỡ `(pw, ph)`:

| Trường | Công thức | Khớp trên 6 feature gần đây |
|---|---|---|
| `PrePosition.X / .Y` | `x / pw`, `y / ph` (cha cỡ 0 → 0) | 956/956 |
| `PreSize.X / .Y` | `w / pw`, `h / ph` | 952–956/956 |
| `LeftMargin` | `x − ax·w` | 851/854 |
| `BottomMargin` | `y − ay·h` | 862/862 |
| `RightMargin` | `pw − LeftMargin − w` | 851/854 |
| `TopMargin` | `ph − BottomMargin − h` | 852/852 |

Tính lại toàn bộ 14.044 node rồi so từng byte: 708/738 file không đổi. Phần lệch là giá trị cũ còn sót trong file.

- **Xoay và scale không ảnh hưởng 4 lề**: công thức trên khớp 580/581 node có `RotationSkew` và 94/94 node vừa xoay vừa scale.
- **Vùng đặt con không phải lúc nào cũng là `Size` của cha**: `PageView` xếp các trang nối nhau nên `(pw, ph)` = (số trang × bề ngang, chiều cao) — thêm / bớt trang thì mọi trang được tính lại; `ScrollView` dùng `InnerNodeSize`; `ListView` tự sắp con → công cụ để nguyên.
- **Neo có số lẻ dài** (vd 8/19 ghi thành `0.4211`): trình soạn tính lề bằng số gốc, nên lề tính lại từ số đã làm tròn lệch tới vài phần nghìn. Không sửa được từ file; hiếm.

**Vị trí theo phần trăm**: node có `PositionPercentXEnabled` / `YEnabled` thì khi cha đổi cỡ, `PrePosition` giữ nguyên và `Position` được dời (lúc chạy `ccui.Helper.doLayout` cũng làm vậy). Node có `HorizontalEdge` / `VerticalEdge` / `PercentWidthEnable` (ghim mép, cỡ theo %) → công cụ không tự đổi, chỉ nhắc xem lại.

## Ảnh và 9-slice

Tham chiếu ảnh là object `{ "Type", "Path", "Plist" }`:

| `Type` | `Path` | `Plist` |
|---|---|---|
| `Normal` | đường dẫn tính từ thư mục chứa file UI, vd `textures/x.png` | `""` |
| `PlistSubImage` | tên frame, vd `common_btn_close.png` | tên file plist, vd `CommonContent.plist` |
| `Default` | `Default/ImageFile.png` (ô 46×46) hoặc `Default/Button_*.png` | `""` |

Key chứa ảnh: `FileData` (ImageView, Sprite, Panel), `ImageFileData` (LoadingBar), `NormalFileData` / `PressedFileData` / `DisabledFileData` (Button).

`ImageView` luôn có `Scale9Width` / `Scale9Height`, kể cả khi không bật 9-slice:

| Trạng thái | Quy tắc | Khớp |
|---|---|---|
| Không 9-slice | `Size` = cỡ ảnh (trừ khi cố ý kéo) | 245/255 |
| Không 9-slice | `Scale9Width = cỡ ảnh − 2 × Scale9OriginX` (tương tự chiều cao); `Origin` là giá trị cũ của trình soạn, **giữ nguyên khi đổi ảnh** | 509/509 |
| Node mới nhận ảnh lần đầu | `Origin = floor(0.33 × cỡ ảnh)` | theo các node chưa từng đổi ảnh |
| Bật 9-slice | `Scale9OriginX` = mép trái, `Scale9OriginY` = mép trên, `Scale9Width/Height` = vùng giữa; `Size` do người dựng đặt | 103/103 nằm trong ảnh |

Cỡ ảnh trong plist lấy theo `sourceSize` / `spriteSourceSize` (cỡ gốc, chưa cắt viền trong suốt).

## `Tag`, `ActionTag`

Cocos Studio cấp `Tag` tăng dần và `ActionTag` ngẫu nhiên; cả hai **không** bảo đảm duy nhất trong file (282 `Tag` trùng trong repo do copy node). Node mới của công cụ: `Tag` = lớn nhất trong file + 1; `ActionTag` băm từ tên file + tên node để chạy lại ra đúng số cũ.

## `UsedResources`

Tập tài nguyên file dùng, sắp **không phân biệt hoa thường**:

- ảnh lẻ và ảnh `Default/…` đang được trỏ tới;
- mỗi plist kèm ảnh atlas cùng tên (`X.plist` + `X.png`);
- font `.ttf`; font bitmap `.fnt` kèm ảnh cùng tên.

Đường dẫn ghi **tương đối so với thư mục chứa file nguồn `.csd`** trong project Cocos Studio. Hầu hết file nguồn nằm ngay gốc project nên trùng với `Path` của node; 4 file `zScreenDL*` nằm ở `content/update/` nên có dạng `../../Default/ImageFile.png`. Công cụ suy thư mục đó từ danh sách đang có.

Tính lại khớp 735/738 file (3 file còn sót mục không dùng nữa). Công cụ chỉ gỡ mục không còn dùng và chèn mục mới vào đúng chỗ, không sắp lại cả danh sách.

## Đo độ giống Cocos Studio

Các script đo dùng dữ liệu thật, chạy từ gốc repo:

| Script | Cách đo | Kết quả (2026-11-19) |
|---|---|---|
| `scripts/rebuild_check.js <feature…>` | dựng lại từng file thật từ con số 0 bằng `create` + `add`, so từng node với file gốc (không so `ID`, `Tag`, `ActionTag`) | 6 feature gần đây: 942/945 node, 56/58 file, khung file 58/58, `UsedResources` 58/58. 3 feature cũ hơn (relichunt, treasurehunt, colorfulpath): 459/462 node |
| `scripts/replay_history.js <feature…>` | lấy bản trước mỗi lần file bị sửa trong git, áp lại ý định sửa, so với bản Cocos Studio xuất | 149 lần sửa: 123 file giống từng byte, 317/349 node bị đổi, `UsedResources` 149/149 |
| `scripts/csd_check.js <ui_studio> res/content` | chuyển giữa file nguồn `.csd` và bản publish trên các cặp file thật, cả hai chiều + khứ hồi + đăng ký vào `.ccs` | xem [csd.md](csd.md) mục Số đo |

Phần chưa khớp và vì sao:

- `Scale9OriginX/Y`, `Scale9Width/Height` của ảnh **không** bật 9-slice: trình soạn có lúc đặt lại `Origin` theo `floor(0.33 × cỡ ảnh)`, có lúc giữ giá trị cũ, tùy thao tác trước đó. Các trường này không có tác dụng lúc chạy. `rebuild_check` đếm riêng (trùng 130/478).
- Node `Text` tự co cỡ theo nội dung: công cụ không đo được cỡ chữ → khi tạo node chữ nên ghi `size` rõ ràng.
- Lịch sử git có vài file từng bị sửa bằng công cụ khác (số viết `568`, `0.040493`) — `replay_history` bỏ qua các lần đó.

## Khi Cocos Studio đổi version

1. `node scripts/ui_layout.js profile res/content --templates <các feature mới nhất> --studio <ui_studio> --version <version mới>` (bỏ `--studio` thì giữ phần `.csd` đã học lần trước).
2. `node scripts/test_ui_layout.js`, `node scripts/replay_history.js <vài feature>` và `node scripts/csd_check.js <ui_studio> res/content` — số liệu ở file này và csd.md phải được đo lại, không chép lại.
3. Cập nhật số trong file này theo kết quả đo.
