# File nguồn Cocos Studio (`.csd`) và file project (`.ccs`)

Mọi điều dưới đây **đo trên dữ liệu thật**: 106 project trong `D:\workspace\BidaMobile\ui_studio` (1.437 file `.csd` bản `3.10.0.0`, 24.746 node),
ghép được 811 cặp file nguồn / bản publish trùng `ID` và trùng cây node. Phần máy đọc nằm ở `scripts/format-profile.json` → `csd`
(sinh bằng `profile … --studio <ui_studio>`). Máy dev không cài Cocos Studio; file công cụ dựng đã được mở và Publish bằng Cocos Studio 3.10 trên máy khác ngày 2026-11-20 — xem mục cuối.

## Project Cocos Studio

```
ui_studio/<Feature>Content/
├── UI.ccs            file project: danh sách mọi file nguồn + tài nguyên (tên có thể khác, mỗi project đúng 1 file .ccs)
├── UI.cfg, UI.udf    cấu hình publish và trạng thái người dùng — công cụ không đụng tới
├── cocosstudio/      GỐC project: file .csd, ảnh lẻ (textures/…), atlas (.plist + .png), font
│   └── .CommonContent_PList.Dir/   khung ảnh Cocos Studio tự tách ra khi thêm atlas
└── res/              nơi Cocos Studio publish ra
```

`Path` của ảnh trong file UI tính từ `cocosstudio/`. File trong `cocosstudio/` mà không được ghi trong `.ccs` thì không thuộc project.

## Format `.csd`

XML không khai báo `<?xml?>`, UTF-8 không BOM, CRLF, thụt 2 dấu cách, thẻ không con viết `<X a="1" />`, không dòng trống cuối file.
Đọc → ghi lại bằng `lib/xml.js`: 1.455/1.455 file `.csd` và 106/106 file `.ccs` giống từng byte.

```xml
<GameFile>
  <PropertyGroup Name="XxxMainGui" Type="Scene" ID="<guid>" Version="3.10.0.0" />
  <Content ctype="GameProjectContent">
    <Content>
      <Animation Duration="0" Speed="1.0000" />
      <ObjectData Name="Scene" Tag="12" ctype="GameNodeObjectData">
        <Size X="1136.0000" Y="640.0000" />
        <Children>
          <AbstractNodeData Name="image_Bg" ActionTag="…" Tag="13" … ctype="ImageViewObjectData">
            <Size X="46.0000" Y="46.0000" />
            <AnchorPoint ScaleX="0.5000" ScaleY="0.5000" />
            <Position X="568.0000" Y="320.0000" />
            …
```

Giá trị đơn là **thuộc tính**, object con (`Size`, `Position`, `CColor`, `FileData`…) là **thẻ con**. Thứ tự thuộc tính và thứ tự thẻ con cố định theo loại node: 0 xung đột trên 24.746 node.

## Khác nhau giữa file nguồn và bản publish

| | `.csd` | `.json` |
|---|---|---|
| Số thực | luôn đủ 4 chữ số thập phân: `23.0000` | tối đa 4, ít nhất 1: `23.0` |
| Bool | `True` / `False` | `true` / `false` |
| Loại node gốc | `GameNodeObjectData` (Scene, Node), `GameLayerObjectData` (Layer) | `SingleNodeObjectData`, `LayerObjectData` |
| Màu | ghi đủ `A R G B` | bỏ `A`; thành phần bằng 255 bị lược (44.957 lần lược, 0 lần ghi) |
| `Position`, `PrePosition` | thành phần đúng bằng 0 bị lược: `<Position />` | luôn ghi đủ `X`, `Y` |
| `PreSize`, `Size` | luôn ghi đủ | luôn ghi đủ |
| `ButtonText` rỗng | không ghi | luôn ghi `""` |
| Chỉ file nguồn có | `LeftEage`, `RightEage`, `TopEage`, `BottomEage`, `ColorAngle`, `Visible`, `CanEdit`, `CustomSizeEnabled` | — |
| Chỉ bản publish có | — | `UsedResources`, `AnimationList`, `Version` 2.3.4 |
| Tên file | `PropertyGroup Name` có thể là tên cũ của file được chép ra | `Name` luôn = tên file |

Chi tiết từng điểm:

- **`PrePosition` rất nhỏ khác 0** (vị trí `0.0001` trên cha cao 640): bản publish ghi `0.0`, file nguồn ghi `"0.0000"` chứ không lược (13 node). Công cụ phân biệt bằng giá trị gốc tính lại từ `Position`.
- **`ColorVector`** (hướng đổ màu của panel): file nguồn luôn ghi `ScaleY`, lược `ScaleX` khi bằng 0; kèm `ColorAngle`. Bản publish chỉ giữ vector đã làm tròn → công cụ lấy góc gọn nhất cho ra đúng vector đó (0, 90, 122, 270…).
- **Node nhúng file khác** (`ProjectNodeObjectData`): file nguồn luôn có `CustomSizeEnabled="False"` (5/5).
- **`UsedResources`** ghi đường dẫn **tương đối so với thư mục chứa file nguồn**, còn `Path` của node tính từ gốc project. Hầu hết file nguồn nằm ngay gốc nên hai cách ghi trùng nhau; 4 file `zScreenDL*` nằm ở `cocosstudio/content/update/` nên danh sách của chúng có dạng `../../Default/ImageFile.png`, `font_default_bold.ttf`.

## Làm tròn ở giá trị "đúng nửa"

Chỉ gặp ở `PrePosition` và `PreSize`, khi chữ số thập phân thứ 5 đúng bằng 5 — vd `100 / 640 = 0.15625`.

- **File nguồn**: luôn làm tròn ra xa 0 → `0.1563`.
- **Bản publish**: tùy việc file có bị sửa trong phiên Cocos Studio đang Publish hay không. Cả file theo một kiểu:

  | File trong phiên Publish | Bản publish ghi | Giá trị đúng nửa |
  |---|---|---|
  | không bị sửa — kể cả khi đang mở tab | chép nguyên số của file nguồn ("kiểu chép số") | `0.1563` |
  | bị sửa + lưu, dù chỉ một node | mọi node được tính lại từ số gốc, làm tròn về số chẵn ("kiểu tính lại") | `0.1562` |

Căn cứ:

- **Đo bằng Cocos Studio 3.10, ngày 2026-11-20**, trên file công cụ dựng (node `image_Tie` cỡ 100 trên cha cao 640): Publish khi chưa mở file → `0.1563`; Publish khi đang mở file, không sửa → `0.1563`; đổi vị trí một node **khác** rồi lưu, Publish → `0.1562`, trong khi file nguồn vẫn ghi `0.1563`.
- **Đối chiếu trên 522 cặp file thật** (`csd_check.js` mục E): 17 file kiểu chép số có 1.591 giá trị tự tính, **0** chỗ khác số file nguồn; 23 file kiểu tính lại có 5.158 giá trị, 28 chỗ khác, cả 28 là giá trị đúng nửa. Trên toàn bộ 811 cặp: 82 file có giá trị đúng nửa (47 kiểu tính lại, 35 kiểu chép số), không file nào lẫn hai kiểu.

Chưa đo trực tiếp, và công cụ không dựa vào: sửa mà chưa lưu thì ra kiểu nào; đóng rồi mở lại project sau khi lưu thì sao. Về ý sau, 35 file thật kiểu chép số đều là file Cocos Studio từng lưu — tức file đã lưu vẫn được publish theo kiểu chép số ở một phiên về sau.
Vì vậy một file đang ở kiểu tính lại (`0.1562`) có thể đổi sang `0.1563` ở một lần Publish sau mà không ai sửa nó. Thấy file UI chỉ đổi `…2` ↔ `…3` ở `PrePosition` / `PreSize` sau khi Publish thì đó là Cocos Studio, không phải lỗi của công cụ hay của người dựng.

Công cụ xử lý:

- **File mới dựng, và file chưa có giá trị đúng nửa nào**: ghi ra xa 0, trùng số file nguồn — đúng tình huống mở project rồi Publish mà không sửa file. Ở bài kiểm 2026-11-20, hai giá trị duy nhất lệch (lúc đó công cụ còn ghi về số chẵn) nay trùng số Cocos Studio đã publish.
- **Sửa file có sẵn**: số mới theo kiểu của chính file đó (`core.detectTieMode`), số cũ giữ nguyên → file không bị lẫn hai kiểu.
- **`publish`**: mặc định ra bản như khi file không bị sửa (chép số file nguồn); thêm `--edited` để ra bản như ngay sau khi sửa + lưu.
- **4 lề** chép nguyên số giữa hai định dạng: cả repo chỉ có 2 ca lề đúng nửa và chúng trái nhau, không đủ căn cứ để áp quy tắc.
- Hai script đo `rebuild_check.js`, `replay_history.js` so với bản Cocos Studio xuất sau một phiên sửa, nên chúng dựng theo kiểu của bản gốc (kiểu của phiên không suy được từ nội dung).

## 4 mép 9-slice (`LeftEage` / `RightEage` / `TopEage` / `BottomEage`)

Bản publish chỉ có vùng giữa (`Scale9OriginX/Y`, `Scale9Width/Height`); file nguồn có thêm 4 mép. Mỗi trục:

```
mép đầu  = Scale9Origin
mép cuối = cỡ ảnh − Scale9Origin − vùng giữa
```

| Ngoại lệ | Xử lý | Căn cứ |
|---|---|---|
| `Scale9Origin` âm (mép cũ lớn hơn cả ảnh hiện tại) | hai mép = `cỡ ảnh − Scale9Origin` | trình soạn ghi `Origin = cỡ ảnh − mép` |
| Vùng giữa = 1 và ảnh = 2 × `Origin` (hai mép ăn hết ảnh, vùng giữa bị kẹp lên 1) | hai mép bằng nhau | đúng 185/191 |
| Không đọc được cỡ ảnh, hoặc ra mép âm | coi hai mép đối xứng | — |

Ảnh mặc định: `Default/ImageFile.png` 46×46, `Default/Button_*.png` 46×36. Mép bằng 0 không ghi.
Khớp 9.487/9.728 node có vùng giữa. Trong 241 node lệch: 224 node có **ảnh đã bị thay sau lần lưu cuối** (mép cũ + vùng giữa không còn bằng cỡ ảnh — Cocos Studio cũng tính lại khi mở), 10 node thuộc ca kẹp không phân biệt được, 7 node không đọc được cỡ ảnh.

## Trạng thái chỉ trình soạn biết

| Thuộc tính | Nghĩa | Tần suất |
|---|---|---|
| `Visible="False"` | ẩn bằng nút con mắt trong trình soạn (khác `VisibleForFrame` là ẩn lúc chạy) | 883/14.717 node |
| `CanEdit="False"` | node bị khóa | 759/14.717 node |

Bản publish không có hai thuộc tính này. Khi đồng bộ đè lên file nguồn đã có, `to-studio` ghép node theo đường dẫn tên và **giữ lại** chúng; giữ luôn 4 mép cũ nếu vùng giữa và ảnh của node không đổi, và giữ tên ghi trong `PropertyGroup`. File nguồn dựng mới thì không có.

## File project `.ccs`

```xml
<Solution>
  <PropertyGroup Name="UI" Version="3.10.0.0" Type="CocosStudio" />
  <SolutionFolder>
    <Group ctype="ResourceGroup">
      <RootFolder Name=".">
        <PlistImageFolder Image="CommonContent.png" PListFile="CommonContent.plist" Name=".CommonContent_PList.Dir">
          <PlistImageFile Name="common_add.png" Key="common_add.png" />
        </PlistImageFolder>
        <Folder Name="textures">
          <Image Name="xxx_bg.png" />
        </Folder>
        <Fnt Name="font_gold.fnt" />
        <TTF Name="font_default_bold.ttf" />
        <Project Name="XxxMainGui.csd" Type="Scene" />
      </RootFolder>
    </Group>
  </SolutionFolder>
</Solution>
```

| Loại file | Thẻ |
|---|---|
| `.csd` | `<Project Name Type>` — `Type` = Scene / Layer / Node |
| `.png`, `.jpg` | `<Image Name>` |
| `.fnt` | `<Fnt Name>` — ảnh của font không đăng ký riêng |
| `.ttf` | `<TTF Name>` |
| `.plist` + `.png` (atlas) | `<PlistImageFolder>` chứa một `<PlistImageFile>` cho mỗi khung ảnh — **Cocos Studio tự tạo khi thêm atlas** |
| thư mục | `<Folder Name>` lồng nhau |

Thứ tự trong một thư mục: thư mục trước, file sau (220/221); mỗi nhóm sắp theo **tên bỏ đuôi**, kiểu từ điển (ký hiệu < chữ số < chữ cái, không phân biệt hoa thường, gạch nối không tính); tên bỏ đuôi trùng nhau thì so cả tên (`a.fnt` trước `a.png`). Một số project có file thêm sau nằm cuối danh sách chưa sắp lại.

## Công cụ

```bash
node <skill>/scripts/ui_layout.js to-csd  <file.json> [--out file.csd]     # 1 file: bản publish → file nguồn
node <skill>/scripts/ui_layout.js publish <file.csd>  [--out file.json] [--edited]   # 1 file: mô phỏng lệnh Publish
node <skill>/scripts/ui_layout.js to-studio <thư mục UI của feature> --project <project Cocos Studio> [--only A,B] [--dry-run]
```

`to-studio` làm trọn một feature: ghi `cocosstudio/<tên>.csd` cho từng file UI, chép ảnh lẻ / font còn thiếu hoặc khác nội dung vào `cocosstudio/<Path>`, đăng ký file mới vào `.ccs`. Chạy lại khi không có gì đổi thì không ghi gì.

Không làm, chỉ báo ở mục `CẦN XEM`:

- **Atlas chưa có trong project**: cần Cocos Studio tách khung ảnh → thêm bằng Cocos Studio.
- **Project chưa tồn tại**: chép một project có sẵn rồi đổi tên thư mục (cách tạo project của team) rồi mới chạy `to-studio`.
- **File có animation timeline** (12 cặp trong repo): bộ chuyển dừng với thông báo, không ghi file — sửa các file này bằng Cocos Studio.

## Số đo (`scripts/csd_check.js <ui_studio> res/content`, 2026-11-20)

811 cặp trùng cây node; bỏ 12 cặp có timeline và 277 cặp file nguồn đã lệch bản publish (một bên được sửa sau lần publish cuối) → đo trên 522 cặp.

| Phép thử | Kết quả |
|---|---|
| A. Publish: `csd → json` so với bản publish thật | 512/522 file giống từng byte; 7.364/7.385 node |
| B. Dựng nguồn: `json → csd` so với file nguồn thật, không có file cũ để tham khảo | 252/522 file; không kể `Visible` / `CanEdit`: 455/522 file, 7.296/7.385 node |
| C. Khứ hồi: `json → csd → json` ra đúng bản gốc | 518/522 cặp; trên **mọi** file UI của repo: 721/728 |
| D. Đồng bộ: `json → csd` + giữ trạng thái của file nguồn cũ, so với file nguồn thật | 511/522 file giống từng byte |
| E. Làm tròn: trường tự tính của bản publish so với số file nguồn ghi | file kiểu chép số: 17 file, 1.591 giá trị, lệch 0 · file kiểu tính lại: 23 file, 5.158 giá trị, lệch 28 — cả 28 là giá trị đúng nửa |
| File `.ccs`: gỡ 1/3 số file đã đăng ký (1.201 file) rồi đăng ký lại | 100/106 project ra đúng file gốc |

Phần chưa khớp, đều là trạng thái không nằm trong file kia:

- 4 file `PerfectPartner*`: bản publish ghi `"ScaleY": 0.0` trong `ColorVector` (chỗ khác lược) và node gốc file nguồn là `SingleNodeObjectData`.
- 4 lề ở 4 file (11 giá trị) khác nhau giữa bản publish và file nguồn: hai file được ghi ở hai thời điểm, số gốc trong trình soạn đã đổi ở giữa.
- 3 file có `UsedResources` cũ còn sót mục không dùng nữa — publish lại sẽ dọn.
- 6 project `.ccs` có file thêm sau chưa được sắp lại.

Chạy lại `csd_check.js` sau mỗi lần đổi quy tắc chuyển hoặc học lại hồ sơ.

## Đã kiểm bằng Cocos Studio thật (2026-11-20, Cocos Studio 3.10)

Bài kiểm ở [../handoff/cocos-studio-check.md](../handoff/cocos-studio-check.md), kết quả ở [../handoff/cocos-studio-result.md](../handoff/cocos-studio-result.md) và `handoff/result/`. Project thử gồm 3 nhóm file: 13 file `HeistEvent` do Cocos Studio lưu (đối chứng), 4 file Quà Tích Lũy dựng lại từ bản publish, 2 file công cụ dựng từ đầu.

| Điều được kiểm | Kết quả |
|---|---|
| Mở project có file nguồn do công cụ dựng và đăng ký vào `.ccs` | mở được, không lỗi / cảnh báo; file và ảnh hiện đủ trong khung Resources |
| Bố cục, cây node, màu chữ, viền chữ, ảnh nút, panel | đúng như công cụ ghi; 4 file dựng lại giống bản dựng tay |
| 4 mép 9-slice của ảnh công cụ đặt Trái 20, Phải 40, Trên 10, Dưới 30 | Cocos Studio đọc đúng từng mép, không đảo chiều |
| Publish không sửa gì (2 lượt: chưa mở file, và đang mở file) | 18/19 file giống từng byte: đối chứng 13/13, dựng lại 4/4, dựng từ đầu 1/2. File còn lại chỉ khác 2 giá trị đúng nửa — đã sửa quy tắc, xem mục Làm tròn |
| Sửa vị trí một node, lưu, Publish | Cocos Studio chỉ ghi lại đúng 3 dòng của node đó trong file nguồn; `.ccs` không đổi; bản publish chỉ khác ở node đó (và 2 giá trị đúng nửa chuyển về số chẵn) |
| File Cocos Studio tự tạo thêm | `cocosstudio/<tên>.udf` cạnh file nguồn khi lưu — trạng thái người dùng, công cụ không cần tạo |
| `to-studio` ghi đè file nguồn có sẵn (Quà Tích Lũy, 4 file, có file user đã sửa dở trong Cocos Studio) | mở được, phần user đã làm còn nguyên, bố cục khớp sau khi chỉnh theo mockup |
| Ảnh dựng bằng `stretch-image` gắn vào LoadingBar | hiện đúng, nằm gọn trong rãnh |
| Node TextBMFont do công cụ tạo (file demo, `label_Bonus`) | hiện đúng chữ bằng font ảnh |
| Node trỏ vào khung của plist project chưa có, sau khi user import plist đó | hiện đúng ảnh |

Loại node đã được xác nhận: ImageView (ảnh lẻ, ảnh trong atlas, ảnh mặc định, 9-slice), Text, TextBMFont, Button, LoadingBar, Panel, Layer, Node.

Chưa kiểm bằng Cocos Studio thật:

- Loại node khác: Sprite (có trong file demo, chưa được user xác nhận riêng), ScrollView, ListView, PageView, node nhúng file khác — mới chỉ có bằng chứng gián tiếp (phép thử D); ba loại sau ít dùng.
- File bị sửa mà chưa lưu, và đóng rồi mở lại project sau khi lưu (xem mục Làm tròn).

Kiểm lại khi Cocos Studio đổi phiên bản hoặc khi sửa quy tắc trong `lib/csd.js` / `lib/studio.js`: chạy lại đúng bài kiểm trên (cần máy có Cocos Studio). Gặp điểm khác với mô tả ở file này → ghi lại ca cụ thể, sửa quy tắc kèm số đo `csd_check.js` trước / sau.
