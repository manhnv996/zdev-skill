# Ảnh màn hình (screens) — mục lục và cách chụp

Mỗi feature giữ **ảnh mới nhất của từng trạng thái màn hình** trong `docs/modules/{feature}/screens/`, dựng bằng các case
của mock. User xem thư mục này để soát giao diện và nhắn sửa theo tên ảnh, không phải tự đổi `flowId` / `dataId` để mở lại.
`docs/` bị gitignore: ảnh chỉ nằm trên máy, không commit.

## Cấu trúc

```
docs/modules/{feature}/screens/
├── screens.json          ← mục lục (người / agent viết): mỗi ảnh dựng thế nào
├── screens.md            ← gallery do script sinh, đừng sửa tay
├── .screens-state.json   ← script ghi: ngày, commit, kết quả lần chụp cuối của từng ảnh
├── {group}/{tên}.png     ← group theo bề mặt: popup/, shop/, battlepass/, event/, table/...
└── video/{tên}.gif       ← GIF hiệu ứng (mảng `videos`) + bản chậm {tên}-slow3x.gif do script sinh
```

- **Không chia thư mục theo bản update.** Ảnh là trạng thái *hiện tại* của code; ảnh v2 của màn mà v3 đã sửa không còn
  dựng lại được, giữ chỉ gây nhầm. Bản update là trường `update` để lọc (`--update v3`).
- **Tên ảnh cố định theo trạng thái** (`rw4-gem-popup`, `shop-stick-tile-claimed`), chụp lại là ghi đè. Không thêm ngày /
  số thứ tự vào tên.
- Feature ít màn (≤ 6–8 ảnh) để phẳng, không cần group.

## screens.json

```json
{
  "feature": "iaa",
  "title": "IAA",
  "login": {"userId": 11},
  "reset": "var ch = ScreenMgr.getCurrScreen().getChildren(); for (var i = 0; i < ch.length; i++) { var g = ch[i]; if (g._isShowing && g.btnBack && g.labelTitle && g.hideGui) g.hideGui(); } return true;",
  "groups": {"popup": "Popup Quà Tặng / Hỗ trợ", "shop": "Shop (RW4)"},
  "shots": [
    {
      "file": "popup/rw3-popup.png",
      "title": "Popup Quà Tặng RW3 — 50 Điểm Bida Pass",
      "update": "v3",
      "how": "mock iaa `flow_reward_v3`, dataId `v3_ready`, `rewardFlow: rw3`",
      "setup": "DevMockLoader.run('iaa', null, 'flow_reward_v3', {flowId: 'flow_reward_v3', dataId: 'v3_ready', rewardFlow: 'rw3'}); return true;",
      "wait": "--name btn_PlayIAA",
      "delayMs": 800,
      "cleanup": "IAAMock.run(null, 'flow_restore', {}); return true;"
    }
  ]
}
```

| Trường | Ý nghĩa |
|---|---|
| `login.userId` | Nick đăng nhập khi ảnh cần Lobby thật (server local / private, `isDevMod` lấy sessionKey làm userId). Không có thì ảnh `needs: "login"` báo lỗi |
| `settleSec` | Sau khi đăng nhập, chờ chừng này giây cho game tự bật xong popup rồi chạy `reset` một lần (mặc định 12) |
| `reset` | JS chạy trước mỗi ảnh: đóng thứ game tự bật giữa chừng (vd màn Nhiệm vụ hằng ngày), để ảnh nào cũng chụp trên nền sạch. Lỗi thì bỏ qua |
| `file` | Đường dẫn ảnh trong `screens/`; phần thư mục là group |
| `title` / `how` | Tên màn + trạng thái, và cách dựng lại bằng lời (hiện trong gallery) |
| `update` | Bản update đã tạo / sửa màn này |
| `needs` | `login` (mặc định) hoặc `none` (màn đăng nhập, mock đặt giờ server giả) |
| `setup` | JS chạy trong game (SM33: được `var` / `function`, dùng `return`). Dựng bằng `DevMockLoader.run(feature, null, flowId, {silent: true, flowId, dataId, ...})` — **truyền thẳng option, không đụng `mock-current.json`**; `silent` để mock không hiện toast đè lên ảnh (mock nào có `_notify` thì nên hỗ trợ option này) — rồi mở GUI bằng hàm thật nếu mock không tự mở |
| `wait` | Selector của cocos-sim (`--name btn_X`) phải hiện thì mới chụp — chọn node chỉ có ở đúng trạng thái đó (vd `image_IconAd` cho ô AD) |
| `diffBox` | `[x, y, w, h]` (pixel ảnh, gốc trên trái): chỉ đếm khác biệt trong vùng này — khung popup, vùng nội dung Shop (bỏ icon tab, đồng xu chạy hiệu ứng), bảng Battle Pass (bỏ dòng đếm giờ). Không có thì so cả màn: nền Lobby, đèn lồng, nhân vật động sẽ ra `changed` |
| `delayMs` | Chờ thêm sau `wait` (mặc định 800: popup zoom; Shop / màn trượt vào 1500) |
| `shot` | `"window"` (mặc định, chụp pixel cửa sổ, thấy cả node dùng camera mask) hoặc selector node để cắt riêng (`"--name image_Bg"`) |
| `cleanup` | JS trả game về trạng thái thật: đóng GUI, `flow_restore` của mock. Luôn chạy, kể cả khi chụp lỗi |
| `manual` | `true` = chụp tay (trạng thái cần ván thật, trong bàn...). Script bỏ qua, in `how` để chụp bằng `cocos_sim.py shot --window` rồi chép vào đúng `file` |

## Video hiệu ứng (mảng `videos`)

Entry giống ảnh (`file`, `title`, `update`, `how`, `setup`, `wait`, `delayMs`, `cleanup`, `needs`) và thêm:

```json
{
  "file": "video/th-roll-1.gif",
  "title": "Săn Tìm — Quay 1 lần (+20 token, 7 hạt, vượt mốc)",
  "update": "2026-12-11",
  "how": "MainGui Treasure Hunt ở 9.400/9.840; nguồn = ⚡ trong nút Quay 1 lần; mock cmdReceiveATSEventUpdatePoint addPoint 20",
  "setup": "… mock dựng dữ liệu + mở MainGui …; return true;",
  "wait": "--name image_RingBar",
  "delayMs": 3000,
  "trigger": "var g = PoolFunction.doFunc(PoolFunction.TREASURE_HUNT_GET_MAIN_GUI); AccumulateTokenSpendInEventUtil.setFlySourceButton('treasure_hunter', g.btnRoll, 'image_BtnRollIcon'); DevMockLoader.run('accumulatetokenspendinevent', null, 'cmdReceiveATSEventUpdatePoint', {silent: true, flowId: 'cmdReceiveATSEventUpdatePoint', dataId: 'all_claimed', dataOverride: true, data: {addPoint: 20}});"
}
```

| Trường | Ý nghĩa |
|---|---|
| `trigger` | JS chạy ở khung 0 (trong một function, được `var` / `return`). Làm đúng việc thao tác thật làm trước khi gói tin về (vd đặt nguồn bay như lúc bấm nút) rồi giả lập gói tin bằng mock. Không bấm nút thật khi bấm thật gửi lượt chơi lên server |
| `frames` | Số khung (mặc định 34 ≈ 3–4 giây trong game). Hiệu ứng dài hơn thì tăng |
| `timeScale` | Game chạy chậm bao nhiêu lần lúc quay (mặc định 0,2). Hiệu ứng nhanh / nhiều vật nhỏ → 0,1 |
| `scale` | Thu nhỏ khung GIF (mặc định 0,75 — 1136×640 → 852×480, ~7 MB / 34 khung) |
| `crop` | `[x, y, w, h]` (pixel ảnh, gốc trên trái) — chỉ giữ vùng hiệu ứng, GIF nhẹ hơn |
| `slow` | Bản chậm thêm (mặc định 3 → `{tên}-slow3x.gif`; 0 = không) |
| `shot` | `"window"` khi hiệu ứng có node dùng camera mask (chậm hơn); mặc định chụp render của game |
| `delayMs` | Chờ màn ổn định trước `trigger` (popup tự bật sau khi mở màn, hoạt ảnh xuất hiện): màn main event ~3000 |

- Script ghi mỗi khung dài = thời gian thật giữa 2 lần chụp × `timeScale`, nên GIF chạy đúng tốc độ game; kết quả `recorded`
  (không so ảnh cũ — mỗi lần quay khung rơi vào thời điểm khác nhau).
- `do` dài thỉnh thoảng dừng giữa chừng (`recorded n of 34 frames`) → script tự quay lại 1 lần; vẫn lỗi thì chạy lại riêng GIF đó.
- Cần Pillow (`py -3 -m pip install pillow`); thiếu thì script bỏ qua phần video, ảnh vẫn chụp.
- Thời gian (đo 11/12): ~20–25 giây / GIF 34 khung (mỗi lần chụp 450–650 ms thật ≈ 90–130 ms trong game).

## Script

```bash
py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa                 # mọi ảnh tự động
py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --only "rw4*"   # glob trên tên / đường dẫn, phẩy để nhiều mẫu
py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --update v3
py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --list          # xem mục lục, không chụp
py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --md-only       # chỉ sinh lại screens.md
py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --restart       # sau khi sửa file trong src/ (simulator chỉ nạp src lúc mở)
py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --timing        # in thời gian từng bước của từng ảnh
py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --only "video/*" # chỉ quay GIF hiệu ứng
py -3 .claude/skills/dev-mock/scripts/shoot_screens.py iaa --no-video       # chỉ chụp ảnh, bỏ GIF
```

Script dùng simulator của phiên agent (skill `cocos-sim`), không đụng simulator của user: mở / dùng lại simulator, chờ
màn đăng nhập, đăng nhập `login.userId` nếu cần, tắt dòng FPS, rồi với từng ảnh: `setup` → `wait` → `delayMs` → chụp →
`cleanup`; chụp hết rồi mới so từng ảnh với ảnh cũ (`diff`, bỏ nhiễu theo `--tolerance` / `--threshold`) và ghi đè. Không
thấy node / game không trả lời kịp thì tự thử lại 1 lần. In kết quả từng ảnh:

| Kết quả | Nghĩa |
|---|---|
| `new` | Chưa có ảnh trước |
| `same` | Khớp ảnh cũ (trong ngưỡng nhiễu) |
| `changed x%` | Khác ảnh cũ; kèm đường dẫn ảnh diff đánh dấu đỏ |
| `failed` | Không dựng được (`wait` không thấy node, eval lỗi); ảnh cũ giữ nguyên |

Mã thoát 1 khi có ảnh `failed`.

**Ngưỡng `same`**: có `diffBox` thì tính bằng **số điểm ảnh đổi trong vùng** (mặc định ≤ 20, `--min-pixels`) — trong vùng
gần như không có nhiễu, còn một chữ badge đổi cỡ chỉ vài chục điểm ảnh, tỉ lệ trên vùng lớn sẽ bỏ sót. Không có `diffBox` thì
theo tỉ lệ cả màn (≤ 0,05%, `--threshold`). Nhiễu (nền Lobby, icon động, chữ đếm giờ) loại bằng `diffBox`, không nới ngưỡng.
`changed` thì luôn mở ảnh diff (vùng đỏ) trước khi kết luận.

**Thời gian** (máy dev, đo 08/12): mở simulator mới + đăng nhập ~60–180 giây (game nạp jsList); simulator còn mở thì ~3 giây —
script không tắt simulator, lần sau dùng lại. Mỗi ảnh ~4–8 giây chụp (GUI nặng như Shop / Battle Pass mở lần đầu thêm vài giây)
+ ~2–4 giây so ảnh (giải nén PNG bằng Python). So ảnh song song với lúc chụp chậm hơn (tranh CPU với game) nên không làm.

## Quy tắc khi dùng

- **Soát bằng mắt mọi ảnh `new` / `changed`** (Read ảnh) trước khi báo xong: `wait` chỉ chứng minh node có mặt, không
  chứng minh màn đúng chỗ (ví dụ GUI còn nằm ngoài màn hình vì hiệu ứng trượt). Ảnh sai → sửa `setup` / `delayMs` rồi
  chụp lại, không để ảnh sai trong thư mục.
- `changed` sau một sửa đổi không đụng tới màn đó → báo user kèm ảnh diff: có thể là ảnh hưởng ngoài ý muốn.
- Màn mới / trạng thái mới → thêm entry trong cùng lượt với code; màn bỏ đi → xoá entry và ảnh.
- Nền Lobby có hiệu ứng động: một vài phần trăm khác biệt ở vùng nền là nhiễu, xem ảnh diff trước khi kết luận.
- Không chụp trên server live; script từ chối đăng nhập khi `SERVER_ID` không phải 0 / 1.
- Vừa sửa file trong `src/` thì chạy kèm `--restart`, nếu không ảnh vẫn là code cũ. File UI `.json` cũng vậy: simulator giữ bản
  đã nạp trong bộ nhớ, sửa `.json` mà không `--restart` thì ảnh ra `same`.
- **Simulator ghi đè config trong repo:** server gửi config xuống thì `ConfigMgr.setConfig` ghi thẳng vào `res/config/json/...`
  của project (vd `FeatureControlConfig.json` bị gộp thành 1 dòng). Sau khi chụp, file config hiện "modified" mà mình không sửa →
  so parse với `HEAD`; giống thì `git checkout -- <file>`, không commit.
- **Màn event cần event đang chạy trên server local** (server gửi dữ liệu thật, không thì màn không mở hoặc báo "Sự kiện đã kết
  thúc"). Server chọn dòng event trong `Server/conf/csv/EventConfig.csv` theo `StartTime` (cột 2) ≤ hôm nay ≤ `EndGetBonusTime`
  (cột 5) — kéo mỗi `EndTime` (cột 3) là chưa đủ — rồi khởi động lại server. Server do user chạy: nhắn user sửa / khởi động lại,
  không tự tắt tiến trình của user. Khi chưa có event: ảnh chỉ để xem vị trí thì có thể ép mở màn với dữ liệu trống trong `setup`
  (tắt cờ kết thúc + hướng dẫn lần đầu, trả lại trong `cleanup`) và ghi rõ trong `how`.
