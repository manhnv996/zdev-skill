# Format báo cáo và plan

Nguyên tắc chung: phần user phải quyết đặt ở cuối, mỗi mục có mã để reply ngắn (`OK`, `đổi N3 thành …`, `bỏ L2`).
Bảng dùng tên file thật, không viết tắt.
**Bảng chờ duyệt và báo cáo in ra chat dạng markdown thường** để hiển thị thành bảng; các khối ```text trong skill chỉ là khuôn mẫu. Chỉ cây node, lệnh và JSON mới để trong khối code. Không lặp lại nội dung manifest mà user không cần để quyết.

## Gate 1 — khung đặt tên

```text
dev-art-intake: {feature} — Gate 1 (khung đặt tên)

Gói art: {đường dẫn} · {ngày manifest} · {n} ảnh khác nhau ({m} file), {k} sprite dùng lại
File UI: {danh sách .json}

K1. Tiền tố: `{prefix}_`        ← {nguồn: ảnh đang có / dev-status / đề xuất mới}
K2. Biến thể:
      {th của art}  → `{token}`   ← {key trong code}
      {rh của art}  → `{token}`
K3. Sub folder: {gốc + bg/ …}   ← {theo cấu trúc đang có / theo số lượng ảnh}
K4. Ảnh chữ: {không có — chữ đều render bằng font | danh sách ảnh có chữ + ngôn ngữ art giao}

Cần bạn chốt: {chỉ các mục K chưa có bằng chứng rõ}. Các mục còn lại mình làm theo như trên.
```

Mục nào đã rõ từ code / docs thì ghi kèm nguồn và không hỏi.
Mọi mục K đều có căn cứ → không dừng riêng: đặt khối K1–K4 (bỏ dòng "Cần bạn chốt") lên đầu Gate 2 và dừng một lần ở đó.

## Gate 2 — bảng đổi tên và chỗ lệch

```text
dev-art-intake: {feature} — Gate 2 (bảng đổi tên)

### Ảnh sẽ copy ({n})
| Mã | Ảnh của art | Tên mới trong textures/ | Kích thước | 9-slice L/R/T/B | Node dùng | Loại |
|---|---|---|---|---|---|---|
| N1 | qtl_panel_th.png | bg/atsevent_th_bg.png | 1156×600 | — | ATSEventMainGui.image_Bg2 | gắn |
| N2 | qtl_card_th_claimable.png | atsevent_th_slot_bg_claimable.png | 142×172 | — | ATSEventNodeRewardSlot.image_BtnReward | đổi lúc chạy |

### Sprite dùng lại ({n})
| Mã | Art ghi | File UI đang dùng | Kết luận |
|---|---|---|---|
| R1 | common_green_btn (CommonContent) | plist: common_new_btn_green.png | giữ theo file UI |

### Không dùng ({n}) — không copy
| Ảnh của art | Lý do |
|---|---|
| qtl_card_claimable.png | design: `ready` = ảnh mặc định + viền sáng (node riêng); gần trùng ảnh mặc định |

### Chỗ lệch cần bạn quyết
| Mã | Loại | Chi tiết | Đề xuất |
|---|---|---|---|
| L1 | Ảnh chưa có node | qtl_sparkle.png — 4 sao ở góc ô nhận được | thêm node trong ATSEventNodeRewardSlot, hoặc bỏ hiệu ứng |
| L2 | Node có thể thừa | ATSEventMainGui.image_BgTitle2 — biển tiêu đề đã nằm trong panel | ẩn / bỏ node |
| L3 | Node thiếu art | … | báo art / giữ ảnh tạm |
| L4 | Thiếu biến thể | art giao 2 / 6 theme | fallback theme nào |
| L5 | Kích thước | ô claimable 142×172, locked 124×150 | node canh giữa, không ép size |
| L6 | Bố cục | mockup: panel 1156×600 gần kín màn; file UI: panel 803×481 | dàn lại MainGui theo mockup |

### Cần báo art
- {ảnh thiếu bản ngôn ngữ, cùng tên khác nội dung, manifest thiếu file, kích thước lệch manifest…}

Reply: `OK` để copy theo bảng, hoặc ghi mã cần sửa (vd `N2 đổi tên …`, `L1 bỏ`).
```

Quy tắc:

- Mỗi ảnh của art xuất hiện đúng một lần: ở bảng đầu (kể cả ảnh loại "chưa có node" — vẫn copy, vì user sẽ thêm node), hoặc ở mục "Không dùng" khi design + code không cần trạng thái đó.
- Nhóm trạng thái của cùng một node gộp một dòng: `x_{locked, claimable, claimed}.png`, kích thước ghi theo cùng thứ tự. Loại ghi cho ảnh mặc định, vd `gắn (locked)`.
- Cột "Loại" dùng đúng 4 từ: `gắn`, `đổi lúc chạy`, `code dựng`, `chưa có node`.
- Mỗi dòng L kết bằng một đề xuất cụ thể, không để trống.
- Mục nào không có dòng thì bỏ cả mục.
- User sửa bảng → in lại phần đã đổi và hỏi lại; chỉ copy khi user reply `OK` cho bảng hiện tại.

## Plan (`art-plan.json`)

Viết sau khi Gate 2 được duyệt. Đường dẫn tính từ thư mục gốc repo; `source` tính từ `artDir`.

```json
{
  "feature": "accumulatetokenspendinevent",
  "prefix": "atsevent",
  "artPrefix": "qtl",
  "artDir": "D:/…/repositories/art/qua_tich_luy",
  "texturesDir": "res/content/event/accumulatetokenspendinevent/textures",
  "mapFile": "docs/modules/accumulatetokenspendinevent/art/art-map.json",
  "langs": ["en", "th", "mm"],
  "entries": [
    {
      "source": "GUI_01_QuaTichLuySanKhoBau/qtl_card_th_claimable.png",
      "target": "atsevent_th_slot_bg_claimable.png",
      "assetId": "qtl_card_th",
      "kind": "sprite",
      "variant": "th",
      "state": "claimable",
      "lang": "",
      "nineSlice": null,
      "nodes": ["ATSEventNodeRewardSlot.image_BtnReward"],
      "note": "to hơn bản locked 18×22 do viền sáng"
    },
    {
      "source": "repo:res/content/bpcustom/textures/bp_icon_tick.png",
      "target": "atsevent_icon_tick.png",
      "kind": "sprite",
      "nodes": ["ATSEventNodeRewardSlot.image_RewardTick"]
    }
  ]
}
```

| Trường | Ghi chú |
|---|---|
| `source` | Ảnh dùng chung nằm ở nhiều folder GUI: lấy đường dẫn `rel` mà `scan-art` in ra. `repo:` + đường dẫn = file trong repo client |
| `target` | Tính từ `texturesDir`, gồm cả sub folder |
| `kind` | `sprite` · `bg` · `text` — `text` để `lint` soát đủ bản ngôn ngữ |
| `lang` | Bắt buộc khi tên kết thúc bằng mã ngôn ngữ; ảnh gốc tiếng Việt để trống |
| `nineSlice` | `{ "l", "r", "t", "b" }` lấy từ manifest của art |
| `nodes` | `{FileUI}.{tên node}` dự kiến dùng ảnh |
| `overwrite` | `true` chỉ khi user đồng ý ghi đè một file không do skill tạo |
| `notUsed` (cấp plan) | `[{ "source", "reason" }]` — ảnh của art không copy vì design + code không cần; `apply` lưu vào `art-map.json` để `diff` lần sau không báo lại là ảnh mới |

## Báo cáo sau khi copy

Ghi vào `docs/modules/{feature}/art/art-intake.md` và in ra chat.

```text
dev-art-intake xong: {feature}
Đã copy {n} ảnh vào {texturesDir} ({a} mới, {b} ghi đè). lint: 0 lỗi, {c} cảnh báo.

### 1. Bảng gắn ảnh (dev-ui-layout áp, hoặc bạn gắn trong Cocos Studio)
#### ATSEventMainGui
| Node | Đang dùng | Gắn ảnh | Ảnh / node | 9-slice L/R/T/B | Ghi chú |
|---|---|---|---|---|---|
| image_Bg2 | textures/bp_bg_rare.png | textures/bg/atsevent_th_bg.png | 1156×600 / 803×481 | — | ảnh lớn hơn node, chỉnh size node |

### 2. Việc khác với file UI
- Thêm node: {…}
- Node có thể bỏ / ẩn: {…}

### 3. Cần báo art
- {…}

### 4. Gợi ý cho dev-art (chưa làm ở bước này)
- Nhóm trạng thái: `atsevent_{theme}_slot_bg_` + {locked, claimable, claimed} → node …
- Nhóm theo theme: {th, rh} → `bg/atsevent_{theme}_bg.png`, node …; code ánh xạ key event → theme bằng `switch` tường minh, không ghép tên file từ key
- Ảnh theo ngôn ngữ: {… | không có}
- Hiệu ứng art mô tả: {… — thuộc dev-feature nếu cần logic}

### 5. Ảnh cũ trong textures/
- File UI còn trỏ tới (giữ tới khi gắn xong): {…}
- Không ai dùng (xóa được sau khi bạn confirm): {…}

Bước tiếp: gắn ảnh theo mục 1–2, export lại .json, báo mình để kiểm tra rồi chạy dev-art.
```

Quy tắc bảng gắn ảnh:

- Chia theo file UI; chỉ liệt kê node cần đổi ảnh, theo thứ tự node tree.
- Cột "Gắn ảnh" là ảnh **mặc định** đặt trong `.json` (trạng thái đầu, theme đầu, tiếng Việt). Các bản khác nằm ở mục 4.
- "Ảnh / node": kích thước ảnh mới so với `Size` hiện tại của node; lệch thì ghi chú cần làm gì.
- 9-slice lấy từ manifest của art; node chưa bật Scale9 thì ghi "bật Scale9".

## Báo cáo lần cập nhật

```text
dev-art-intake cập nhật: {feature} — gói {ngày manifest mới}

| Ảnh | Kết quả | Việc của bạn |
|---|---|---|
| atsevent_th_slot_bg_locked.png | đổi nội dung, giữ tên | không — file UI đã trỏ sẵn |
| atsevent_popup_bg.png | mới | gắn vào {node} (bảng dưới) |
| atsevent_icon_old.png | art đã bỏ | quyết giữ hay gỡ |

Không đổi: {n} ảnh.
```

Sau bảng này: phần ảnh mới đi qua Gate 2 như lần đầu (chỉ gồm dòng mới), rồi báo cáo sau khi copy chỉ gồm các mục có thay đổi.
