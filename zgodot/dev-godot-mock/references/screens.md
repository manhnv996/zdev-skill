# Ảnh màn hình (screens): mục lục và cách chụp

Mỗi feature giữ **ảnh mới nhất của từng trạng thái màn** (và GIF của hiệu ứng chuyển động) trong `docs/features/[<nhóm>/]<id>/screens/`,
dựng bằng mock. User xem thư mục này để **soát nhanh giao diện trước khi test** và nhắn sửa theo tên ảnh, không phải tự đổi
`dataId`/`flowId` trong `mock-current.json`. Thư mục bị gitignore (`docs/features/*/screens/`): ảnh chỉ nằm trên máy, chụp lại là ghi đè,
không tốn chỗ trong lịch sử git (`docs/decisions.md` mục 58).

## Cấu trúc

```
game/tests/features/[<nhóm>/]<id>/shots.json    ← mục lục (track): mỗi ảnh/GIF dựng thế nào; feature_runner --shots đọc thẳng
docs/features/[<nhóm>/]<id>/screens/            ← gitignore
├── screens.md                         ← gallery do tools/feature/screens.py sinh, đừng sửa tay
├── .screens-state.json                ← script ghi: ngày, commit, kết quả lần chụp cuối của từng mục
├── <nhóm>/<tên>.png                   ← nhóm theo bề mặt: main/, popup/, leaderboard/, table/, lobby/, shop/...
└── video/<bề mặt>-<thao tác>.gif      ← GIF hiệu ứng + bản chậm <tên>-slow3x.gif do script sinh
```

- **Không chia thư mục theo bản update.** Ảnh là trạng thái *hiện tại* của code; ảnh v2 của màn mà v3 đã sửa không còn dựng lại
  được, giữ chỉ gây nhầm. Bản update (feature có nhiều đợt như IAA v1→v3, hoặc build `185`) là trường `update` để lọc
  (`--update v3`) và hiện trong gallery.
- **Tên ảnh cố định theo trạng thái** (`popup/buy_shield.png`, `main/finish_win.png`), chụp lại là ghi đè. Không thêm ngày, số thứ
  tự, tên feature vào tên (thư mục đã là của feature).
- Feature ít màn (dưới khoảng 8 ảnh) để phẳng, không cần nhóm.
- Nhóm theo bề mặt người chơi thấy: màn chính, từng popup, bảng xếp hạng, icon lobby, trong bàn, chỗ cắm vào màn của tính năng khác
  (shop, Battle Pass). Màn có nhiều trạng thái thì nhiều ảnh trong cùng nhóm (`main/in_progress.png`, `main/finish_win.png`); ô, nút
  có nhiều trạng thái thì mỗi trạng thái một ảnh (`shop/stick_ad.png`, `shop/stick_claimed.png`, `shop/stick_old.png`).

## shots.json

```json
[
 {
  "png": "main/in_progress.png",
  "title": "Màn chính: kỳ đang chạy, bảng Phượng, chuỗi 4",
  "how": "dataId `in_progress`, flow `flow_open_no_guide`",
  "data": "in_progress",
  "flow": "flow_open_no_guide",
  "t": 2.0,
  "diffBox": [240, 60, 800, 600]
 },
 {
  "png": "shop/stick_ad.png",
  "title": "Shop Mua Gậy: ô miễn phí chờ xem quảng cáo",
  "update": "v3",
  "capture": "res://tests/features/iaa/capture_iaa_scenes.gd",
  "case": "stick_ad",
  "how": "ShopScreen thật, 5660 bộ v3_stick"
 },
 {
  "gif": "video/main-claim.gif",
  "title": "Nhận quà: 3 túi bay vào icon túi đồ",
  "data": "claimable",
  "flow": "flow_open_no_guide",
  "t": 2.0,
  "trigger": "flow_claim_ok",
  "frames": 30
 },
 {
  "png": "table/shield.png",
  "title": "Khiên trên avatar ghế mình",
  "manual": true,
  "how": "ván online session giả (harness như test_<id>_table.gd), chụp rồi chép vào đúng png"
 }
]
```

| Trường | Ý nghĩa |
|---|---|
| `png` / `gif` | Đường dẫn trong `screens/`; phần thư mục là nhóm. Đường dẫn tuyệt đối thì runner ghi đúng chỗ đó (ngoài gallery) |
| `title`, `how` | Tên màn + trạng thái, cách dựng lại bằng lời; hiện trong gallery. Thiếu `how` thì gallery ghi `data`/`flow`/`scene`/`trigger`, script và case |
| `update` | Bản update đã tạo / sửa màn này |
| `data`, `flow`, `scene`, `t`, `options` | Như `feature_runner --shots` (`docs/framework/README.md` mục 8): runner đăng nhập mock lại giữa hai ảnh, mở màn chính của feature (hoặc `scene`), chạy `flow`, chờ `t` giây rồi chụp |
| `capture`, `case` | Ảnh harness: `capture` là script cảnh (`extends Node`, `func run(case, out) -> Array[String]`, ghi `out + ".png"`) của `res://tests/features/capture_run.gd`, `case` là tên cảnh. Dùng cho màn cần màn chủ của tính năng khác (shop, lobby, bảng cài đặt, popup event, Battle Pass) mà `feature_runner` không mở được. `screens.py` chạy mọi cảnh cùng script trong một lần mở, ở bề cuối của `--widths` |
| `diffBox` | `[x, y, w, h]` (pixel ảnh bề cuối, gốc trên trái): chỉ đếm khác biệt trong vùng: khung popup, vùng nội dung (bỏ nền lobby, đồng hồ đếm giờ, Spine chạy). Có `diffBox` thì `same` khi số điểm ảnh đổi ≤ `--min-pixels` |
| `manual` | `true`: harness cũng không dựng được (ván online thật). Script bỏ qua, in `how`; chụp tay rồi chép vào đúng `png`, sau đó `--md-only` |
| `blocked` | Lý do chưa chụp được ở máy dev (cần lib quảng cáo / máy thật báo trạng thái). `--check` chỉ cảnh báo; report đưa mục vào User Verify. Không dùng `blocked` cho màn mà harness dựng được bằng state giả |

Màn hay trạng thái chưa có flow để mở thì thêm flow hiển thị `flow_show_<màn>` trong mock (luật 11: cùng lượt mock, `mock-default.json`,
doc tester, test). Trạng thái chỉ cần đổi state module (lượt còn 0, cờ lib) thì đặt state trong script cảnh, không thêm flow.

## Video hiệu ứng (mục `gif`)

Mục giống ảnh `feature_runner` (`data`, `flow`, `scene`, `t`, `title`, `how`, `update`) và thêm:

| Trường | Ý nghĩa |
|---|---|
| `trigger` | Flow mock chạy ở khung 0, sau `t` giây: giả lập gói tin làm chạy hiệu ứng (`flow_claim_ok`, `cmd_receive_update_point`). Không bấm nút thật khi bấm thật gửi lượt chơi lên server |
| `frames` | Số khung (mặc định 34 ≈ 3,4 giây game). Hiệu ứng dài hơn thì tăng |
| `step_ms` | Khoảng cách hai khung theo thời gian game (mặc định 100 ≈ 10 khung/giây). Hiệu ứng rất nhanh thì 50 |
| `time_scale` | Game chạy chậm bao nhiêu lúc quay (mặc định 0,2): đọc ảnh viewport mất vài chục ms, game chậm thì không lệch nhịp khung |
| `scale` | Thu nhỏ GIF (mặc định 0,75: 1280×720 → 960×540) |
| `crop` | `[x, y, w, h]`: chỉ giữ vùng hiệu ứng, GIF nhẹ hơn |
| `slow` | Bản chậm thêm (mặc định 3 → `<tên>-slow3x.gif`; 0 = không) |

- Runner (`feature_runner --shots`) ghi khung vào `.local/tmp/screens/<id>/video/<tên>/NNN.png` kèm `frames.json` (thời gian game của
  từng khung, đã tính `time_scale`), in `FEATURERUNNER VIDEO <gif> <số khung>`; `screens.py` ghép GIF bằng Pillow, mỗi khung dài bằng
  thời gian game giữa hai lần chụp, nên GIF chạy đúng tốc độ trong game. Kết quả `recorded <n> khung` (không so ảnh cũ). Pillow gộp
  các khung giống hệt nhau liền kề, nên GIF có thể ít khung hơn `frames`.
- GIF chỉ quay ở bề cuối của `--widths`. `--no-video` để chỉ chụp ảnh.
- Tween, `AnimationPlayer`, `create_timer` mặc định theo `Engine.time_scale`; hiệu ứng tự đếm giờ bằng `Time.get_ticks_*` hay tween
  `set_ignore_time_scale(true)` sẽ chạy nhanh hơn trong GIF: sửa hiệu ứng dùng delta của frame, không chỉnh GIF.
- Soát: mở khung đầu, giữa, cuối ở thư mục khung: vật đè khít điểm xuất phát, cùng cỡ/góc; khung giữa vật nằm trên mọi lớp, không bị nút
  hay panel che; khung cuối đúng đích, đúng trạng thái sau hiệu ứng; đúng số vật bay. Đánh giá đường đi, không đánh giá độ mượt.

## Script

```sh
GODOT="$G" python -B tools/feature/screens.py <id>                        # mọi mục tự động (feature_runner, harness, GIF), bề 1280
GODOT="$G" python -B tools/feature/screens.py <id> --only "popup/*,main/finish_*"   # glob trên png/gif hoặc title
GODOT="$G" python -B tools/feature/screens.py <id> --update v3
GODOT="$G" python -B tools/feature/screens.py <id> --fit --widths 1080,1440,1280   # kiểm chữ ba bề; ảnh giữ lại là bề cuối
GODOT="$G" python -B tools/feature/screens.py <id> --only "video/*"      # chỉ quay GIF
GODOT="$G" python -B tools/feature/screens.py <id> --no-video            # bỏ GIF
python -B tools/feature/screens.py <id> --check                           # không chụp: thiếu ảnh (exit 1), ảnh có thể cũ
python -B tools/feature/screens.py --all --check                          # như trên cho mọi feature có shots.json
python -B tools/feature/screens.py <id> --list                            # xem mục lục, không chụp
python -B tools/feature/screens.py <id> --md-only                         # chỉ sinh lại screens.md (sau khi chép ảnh chụp tay)
```

Script chép ảnh cũ ra `.local/tmp/screens/<id>/prev/`, chạy `feature_runner --shots` (một lần mở mỗi bề) cho mục ảnh và GIF, chạy
`capture_run.gd` (một lần mở mỗi script cảnh) cho mục harness, rồi so từng ảnh với ảnh cũ (Pillow; không có Pillow thì so byte) và ghi
kết quả:

| Kết quả | Nghĩa |
|---|---|
| `new` | Chưa có ảnh trước |
| `same` | Không `diffBox`: khác dưới `--same` (mặc định 0,05%) số điểm ảnh. Có `diffBox`: số điểm ảnh đổi trong vùng ≤ `--min-pixels` (mặc định 20). Chênh màu dưới `--tolerance` là nhiễu |
| `changed x%` / `changed n px` | Khác ảnh cũ; ảnh diff (nền xám mờ, chỗ khác tô đỏ, `diffBox` viền vàng) ở `.local/tmp/screens/<id>/diff/` |
| `recorded n khung` | GIF đã quay và ghép |
| `failed` | Không dựng được (không mở được feature, harness báo FAIL, lỗi ghi); ảnh cũ giữ nguyên |

Mã thoát 1 khi có mục `failed` hoặc dòng `FEATURERUNNER FIT` lỗi. Log ở `.local/tmp/screens/<id>/runner_<bề>.log`,
`capture_<script>.log`.

`--check` sinh lại gallery rồi in `thiếu <mục>` cho mục chưa có ảnh (mã thoát 1), `chặn <mục>: <lý do>` cho mục `blocked` (cảnh báo),
`có thể cũ <mục>` khi một file mà ảnh phụ thuộc đã đổi so với lúc chụp (cảnh báo: chụp lại mục đó). File phụ thuộc gồm:

- giao diện trong folder của feature (scene, ảnh, theme, script `ui/`);
- tài nguyên ngoài folder mà giao diện đó dùng tới, dò sâu 2 tầng: đường dẫn `res://` trong scene, theme, script (font, frame, theme
  dùng chung, scene của mục `scene`/`capture`; font `.fnt` kéo theo trang PNG cùng tên) và class vẽ dùng chung trong
  `game/scripts/shared/common`, `game/framework/ui`, `game/framework/base` mà script gọi (`HudStyle`, `BmText`, `BmFont`, `LegacyArt`...;
  hook và service như `AdHooks` không tính).

"Lúc chụp" là working tree khi chụp (`screens.py` ghi `tree` = `git stash create` vào `.screens-state.json`), nên thay đổi chưa commit đã
nằm trong ảnh không bị báo cũ; chưa có `tree` (ảnh chụp bằng bản tool cũ) thì so với commit HEAD lúc chụp. So tới working tree hiện tại,
kể cả thay đổi chưa commit. Phụ thuộc chỉ ở dạng gọi hàm nối chuỗi đường dẫn hay class ngoài các folder trên thì tool không thấy: vẫn tự
nhớ chụp lại.

**Ngưỡng `same`**: so cả màn thì theo tỉ lệ (≤ 0,05%): một nút dời chỗ chỉ khoảng 0,3% số điểm ảnh. Có `diffBox` thì theo **số điểm
ảnh** trong vùng: trong vùng gần như không có nhiễu, còn chữ badge đổi cỡ chỉ vài chục điểm ảnh, tỉ lệ trên vùng lớn sẽ bỏ sót. Nhiễu
(nền lobby động, đồng hồ đếm giờ, Spine) loại bằng `diffBox`, không nới ngưỡng. `changed` thì luôn mở ảnh diff trước khi kết luận.

Thời gian (máy dev 2026-12-08): mở Godot khoảng 25 giây, mỗi ảnh 2–4 giây cộng `t`; so ảnh dưới 1 giây mỗi ảnh. GIF chạy khoảng thời
gian game ÷ `time_scale` (34 khung × 100 ms ở 0,2 ≈ 17 giây thật). Mục harness thêm một lần mở cho mỗi script cảnh.

## Khi nào chụp (trigger)

Gallery là thứ user xem đầu tiên khi review UI, nên agent tự chụp, không chờ được gọi:

| Lúc | Việc |
|---|---|
| Task dựng / sửa màn (`dev-godot-art`, task UI của plan) | Thêm mục cho mọi trạng thái của màn (kể cả chỗ cắm vào màn tính năng khác: mục `capture`; hiệu ứng chuyển động: mục `gif`), `screens.py <id> --only "<mục>"`, mở xem ảnh, cùng commit với task. Ảnh chỉ ở `.local/tmp` là task chưa xong |
| Sửa một màn có trong mục lục (bug QC, art, góp ý) | `--only` đúng mục đó, so `changed` với ảnh trước |
| Đổi tài nguyên dùng chung: font (`.fnt`, `.ttf`, `FontVariation`), theme, frame/ảnh dùng chung, helper vẽ (`HudStyle`, `BmText`, `BmFont`, `LegacyArt`, `game/framework/ui`) | Chụp lại feature đang làm/đang test. Feature khác chỉ chụp khi phần vừa đổi thật sự vẽ trên màn của nó: `screens.py --all --check` chỉ ra feature có dùng file đó (theo file, không theo hàm), rồi `git grep` đúng hàm/tài nguyên đã đổi trong màn của feature đó; không dùng tới thì không chụp, ghi tên vào tin bàn giao (user 2026-12-14: đang test IAA thì chụp IAA). Ảnh `changed` phải mở xem |
| B-QA | Cả bộ `screens.py <id> [--fit --widths 1080,1440,1280]`, rồi `--check` |
| Trước CODE_READY / báo xong (pipeline P4) | `screens.py <id> --check` exit 0; report có mục "Review nhanh UI" dẫn tới `screens.md` |
| User gọi "chụp lại" | Theo tên ảnh / nhóm / `--update` user nói |

## Quy tắc khi dùng

- **Mở xem mọi ảnh `new` / `changed`** trước khi báo xong: runner chụp được chỉ chứng minh màn mở được, không chứng minh đúng chỗ.
  Ảnh sai thì sửa flow / `t` / cảnh rồi chụp lại, không để ảnh sai trong thư mục.
- `changed` sau một sửa đổi không đụng màn đó: báo user kèm ảnh diff, có thể là ảnh hưởng ngoài ý muốn.
- Màn mới / trạng thái mới: thêm mục cùng lượt với code; màn bỏ đi: xoá mục và ảnh.
- Feature port có gallery bên Cocos (`docs/modules/<feature>/screens/screens.json` của client gốc, chỉ trên máy dev): đối chiếu danh sách
  trạng thái, mỗi ảnh Cocos có một mục tương ứng (trừ màn Godot không port, ghi lý do trong dev-status).
- Ảnh bằng chứng của report, grader đọc ở thư mục này (cùng máy). Nêu đường dẫn gallery trong report kèm lệnh chụp lại.
- Kiểm bố cục ba bề (1080, 1280, 1440) vẫn theo `dev-godot-art` bước 6: `--fit --widths 1080,1440,1280`; gallery giữ ảnh bề cuối.
