---
name: dev-godot-mock
description: Use when creating or updating dev-only mock data, fake server packets, mock flows or tester scenarios (dataId, flowId) for a feature in the BidaMobile Godot client (BaseMock, mock-default.json, key M, feature_runner --data/--flow), including after handlers or packets change. Also turns features on or off in the in-game mock panel (on while in dev, off before a QC build) and shoots and keeps the latest screenshot of every mock screen in docs/features/[<nhóm>/]<id>/screens/ (overwrite, gallery, diff against the previous shot) and records effect GIFs (fly / count-up / sequence animations a still image cannot show) in screens/video/ - use when asked to shoot / re-shoot UI screenshots or record an effect ("chụp lại giao diện", "ảnh màn hình feature", "quay gif hiệu ứng"), and on its own after building or changing a screen, so the gallery is ready for a quick UI review before testing. Also takes features off the panel for a QC build.
---

# dev-godot-mock

**Mặc định `mode: auto` trên cả Claude và Codex:** AI tự chọn theo gate, ghi quyết định và tiếp tục; chỉ chờ duyệt khi user yêu cầu `interactive` rõ ràng. Quyền/phạm vi user đã cấp thắng gate mặc định: làm đúng phần đã cho phép, không hỏi lại. Chưa có quyền hoặc thiếu nguồn thì giữ phương án an toàn, ghi task bị hoãn và làm phần độc lập. Áp dụng `AGENTS.md` đã có trong ngữ cảnh; chỉ mở khi chưa biết hoặc đã đổi. Skill/reference cùng bộ lấy từ skill root thực đang đọc.

Tạo hoặc cập nhật mock data/flow cho feature Godot. Hợp đồng chung (3 mục đích, 4 tầng data, `flowId`, quy tắc nạp lại) đã có trong `BaseMock` (`game/framework/dev/base_mock.gd`) và `docs/framework/README.md` mục 5a, 8. Skill này hướng dẫn sử dụng và các bẫy.

Mẫu đầy đủ: `game/devmock/event/sample_event/` (mock, `mock-default.json`, doc tester) và test dùng mock `game/tests/features/event/sample_event/test_sample_event.gd`.

## Chế độ

| Chế độ | Khi nào | Gate |
|---|---|---|
| `interactive` | user yêu cầu `interactive` rõ ràng | Trình scenario matrix, chờ user chốt rồi mới code |
| `auto` | mặc định, hoặc prompt có `mode: auto` (skill pipeline hoặc `dev-godot-feature` gọi) | Tự chọn theo cột "Tự chọn khi auto", ghi bảng `## Quyết định của agent` vào `docs/features/[<nhóm>/]<id>/dev-status.md` nếu có, không thì vào báo cáo. Doc tester chỉ dành cho tester. Không để câu hỏi bỏ ngỏ: chỗ nào cần chọn thì chọn theo gate và ghi lại |

## Gate

| ID | Quyết định | Tự chọn khi auto | Bằng chứng | Rủi ro |
|---|---|---|---|---|
| M1 | Scenario matrix: `dataId`, `flowId`, màn mong đợi | Spec mục Mock nếu có. Không có thì một bộ cho mỗi trạng thái UI khác nhau và mỗi mã lỗi trong bảng mã lỗi; tên theo trạng thái (`expired`, `claim_fail`) | spec, bảng mã lỗi, tiêu chí nghiệm thu | thấp |
| M2 | Field nào vào `data` | Theo bảng "Chọn field cho data" | — | thấp |
| M3 | `flow_force` | Chỉ giá trị cố định mà bản chất flow quy định | tên handler, nghĩa của gói | thấp |
| M4 | Kịch bản cần thứ feature chưa xử lý (mã lỗi chưa có nhánh, thiếu hook) | **Không sửa code feature.** Mock vẫn dựng đúng gói, ghi giới hạn vào `_knownLimitations` và doc tester, báo lại cho bên gọi | module, UI | trung bình |
| M5 | Panel chạy mock trong game (`DevMockPanel`, `docs/framework/README.md` mục 8) | Feature đang dev/port: `"panel": true` trong `mock-default.json` để user chạy client là test được qua icon M (`docs/decisions.md` mục 58; `new_feature.py` bật sẵn, mock có từ trước thì bật bằng `mock_panel.py on <id>`). Trước build QC chỉ tắt khi user báo (mục "Panel"). Mock công cụ (`log_check`) luôn bật. Không sửa `dev_mock_panel.gd` cho từng feature: panel đọc `_validDataIds`, `_dataIdNotes`, `_validFlowIds`, `data`, `_dataNotes`, `_dataOptions` | config mock | thấp |

## File

```
game/devmock/[<nhóm>/]<id>/
  <id>_mock.gd        extends BaseMock (không class_name), khung sinh từ sample_event
  mock-default.json   track, viết tay, giữ dòng trống phân nhóm
  <id>-mock.md        doc tester
  mock-current.json   KHÔNG track (devmock/.gitignore), tester chép từ default
```

Không có index, không đăng ký ở đâu: dev launcher và `DevMockLoader` tìm theo `BaseMock.script_path(id)`. Không đặt mock trong `scripts/[<nhóm>/]<id>/` hay `docs/`.

- **Bản build:** `devmock/` chỉ vào bản dev (preset `Android`, `iOS`: APK và gói CDN dev) để chạy panel trên máy thật; preset `Android Live`, `iOS Live`, `Web` loại `devmock/*` (`test_mock_contract` kiểm). Bản nhận `devmock/` qua CDN chỉ có nó trong Overlay của engine: mock đọc file (`FileAccess`, `load`), không liệt kê `res://devmock` bằng `DirAccess`.
- **Mock công cụ:** mock không đi cùng module (không giả gói tin, không có bộ data, flow chạy với state thật), ví dụ `log_check` lấy log tổng của một luồng trên máy thật. Khai tên ở `tools` của `game/devmock/devmock.json`; chỉ có nhóm `3_flow`, flow đặt tiền tố theo luồng (`flow_payment_iap_*`); không có `data`, `_validDataIds`, `dataOverride` (panel ẩn hàng dataId). Báo cáo gọi `DevMockPanel.show_report(title, tóm tắt, chi tiết)`: panel hiện tóm tắt cho người test, chi tiết chép clipboard; logcat của app lấy bằng `DevLogcat.read(<tag>)`. Thêm luồng: một file helper và một tiền tố flow trong `game/devmock/log_check/`.

## Panel

Panel (icon M sau đăng nhập) liệt kê feature có `"panel": true` (đọc `mock-current.json` trước nếu có, không thì `mock-default.json`)
và mock công cụ. Bản dev (APK, gói CDN dev) mang `devmock/` nên panel hiện cả trên máy của QC.

```sh
python -B tools/feature/mock_panel.py list                # feature đang bật, báo khi mock-current.json khác bản default
python -B tools/feature/mock_panel.py on <id> [<id>...]   # feature đang dev/port
python -B tools/feature/mock_panel.py off <id> [<id>...]  # user báo build QC (chỉ feature user nói)
python -B tools/feature/mock_panel.py off --all           # user báo tắt hết; mock công cụ giữ nguyên
```

Script chỉ sửa dòng `"panel"` của `mock-default.json` (giữ định dạng). Mock mới thiếu `_dataOptions` vẫn chạy được trên panel
(field số, chữ, bool); thêm `_dataOptions` khi field có danh sách giá trị cố định.

## Ảnh màn hình (screens)

Mỗi feature giữ **ảnh mới nhất của từng trạng thái màn** trong `docs/features/[<nhóm>/]<id>/screens/` (gitignore, chỉ trên máy): user
**soát nhanh giao diện ở đó trước khi test** và nhắn sửa theo tên ảnh, không phải tự đổi `dataId`/`flowId`. **Đọc
[references/screens.md](references/screens.md)** trước khi tạo / sửa mục lục.

- Mục lục `game/tests/features/[<nhóm>/]<id>/shots.json`, ba loại mục: ảnh `feature_runner` (`png` + `data`/`flow`/`scene`), ảnh harness
  (`png` + `capture` script cảnh của `tests/features/capture_run.gd` + `case`: chỗ cắm vào màn của tính năng khác như shop, lobby, bảng
  cài đặt, popup event, Battle Pass) và GIF hiệu ứng (`gif`, mục "Video hiệu ứng"). Mỗi mục có `title`, `how`, `update` nếu thuộc một
  bản update, `diffBox` khi màn có nền động. `"manual": true` chỉ khi harness cũng không dựng được (ván online thật); chưa chụp được ở máy
  dev (cần lib/máy thật) thì `blocked` ghi lý do.
- Chụp: `python -B tools/feature/screens.py <id> [--only "glob"] [--update vN] [--fit --widths 1080,1440,1280]`: một lệnh cho cả ba loại;
  so ảnh cũ trước khi ghi đè, báo `new` / `same` / `changed` (kèm ảnh diff) / `recorded n khung` / `failed`, sinh lại `screens.md`.
  `--check` (không chụp): mục chưa có ảnh (exit 1), ảnh có thể cũ (file của màn hay tài nguyên dùng chung nó dùng tới đã đổi so với
  lúc chụp); `--all --check` cho mọi feature có `shots.json`.
- **Khi nào chụp (tự làm, không chờ user gọi):**
  - **trong task dựng hoặc sửa màn** (`dev-godot-art`, task UI của plan): thêm mục cho mọi trạng thái của màn và chạy
    `screens.py <id> --only "<mục>"` trong cùng task, cùng commit. Ảnh chỉ để ở `.local/tmp` là chưa xong: task UI chỉ ✅ khi ảnh nằm trong
    gallery, đã mở xem và đã so từng vùng với ảnh nguồn (`../dev-godot-art/references/shot-review.md`);
  - sau khi sửa một màn có trong mục lục (bug, art, góp ý);
  - **sau khi đổi tài nguyên dùng chung** (font, theme, frame dùng chung, helper vẽ như `HudStyle`, `BmText`): chụp lại feature đang
    làm/đang test; feature khác chỉ khi phần vừa đổi thật sự vẽ trên màn của nó (`screens.py --all --check` để tìm, rồi kiểm đúng
    hàm/tài nguyên đã đổi; references/screens.md mục "Khi nào chụp");
  - B-QA và trước CODE_READY: cả bộ `screens.py <id>` rồi `screens.py <id> --check` exit 0 (pipeline P4 chặn khi thiếu);
  - khi user gọi chụp lại.
- Ảnh `new` / `changed` phải mở xem trước khi báo xong; `changed` ở màn không hề sửa thì báo user kèm ảnh diff.

## Video hiệu ứng (GIF)

Ảnh tĩnh không cho thấy chuyển động. Khi design hay code gốc (`runAction`, tween) mô tả hiệu ứng bằng **đường đi, thời gian, số lượng hay
thứ tự** thì quay GIF cùng mục lục (mục `gif`), cùng `screens.py`, cùng gallery. **Đọc mục "Video hiệu ứng" của
[references/screens.md](references/screens.md)** trước khi thêm mục.

| Quay GIF khi | Ví dụ |
|---|---|
| Vật bay từ A tới B (điểm đầu / cuối, cỡ, góc xoay, lớp vẽ) | hạt token bay từ nút chơi vào icon, quà bay vào túi |
| Số lượng / nhịp đổi theo dữ liệu | số hạt theo số token, số lần lóe khi qua nhiều mốc |
| Chuỗi nhiều bước có thứ tự | hạt bay → vòng chạy → qua mốc lóe → nút đổi sang "NHẬN QUÀ" |
| Thời gian ghi bằng số | "0,6 giây", "chậm dần", "nhún 1,2–1,6 giây / nhịp" |

Không quay: trạng thái tĩnh (đã có ảnh), hiệu ứng lặp mãi không đổi (tia sáng xoay), zoom mở popup chuẩn của base.

- Tên `video/<bề mặt>-<thao tác>.gif`; mỗi trường hợp design phân biệt (thao tác, nguồn, số lượng khác) một GIF; tên cố định, quay lại là
  ghi đè; script thêm bản chậm `<tên>-slow3x.gif`.
- Runner dựng như ảnh, đặt `Engine.time_scale` 0,2, chạy flow `trigger` (giả gói tin bằng mock, không bấm nút gửi lượt thật), chụp khung
  theo thời gian game; `screens.py` ghép GIF đúng tốc độ game bằng Pillow.
- Soát khung đầu, giữa, cuối: vật đè khít điểm xuất phát, nằm trên mọi lớp, tới đúng đích, đúng số vật. GIF khoảng 10 khung/giây nên
  giật hơn trong game: đánh giá đường đi, không đánh giá độ mượt.

## Luật

1. **Flow gói tin trùng tên handler.** Mỗi `listen(cmd, cmd_receive_x)` của module có đúng một hàm `cmd_receive_x` trong mock và một dòng trong `_validFlowIds.1_receive_packet`.
2. **Không chép bước của handler.** Flow chỉ dựng thân gói bằng `PacketWriter` đúng thứ tự, kiểu của class gói, rồi `deliver(cmd, body, error)`. Không gán state của module, không emit signal của module, không gọi hàm UI. Server trả lỗi: `deliver(cmd, PackedByteArray(), mã)`, mã lấy từ `ErrorDefine`.
3. **Kiểu field như gói thật.** Server ghi "long" thì mock `put_double(float(v))` (bảng kiểu ở `dev-godot-feature/references/port-from-cocos.md`).
4. **Giờ theo server.**
   - "Bây giờ" là `NetworkService.server_time()`; -1 thì `note()` rồi bỏ qua.
   - Không dùng `Time.get_unix_time_from_system()`, `Time.get_ticks_msec()`, `Time.get_datetime_*`.
   - Mốc theo ngày (0h, cuối ngày) tính UTC+7 bằng `Utility`.
   - Gói mang số giây còn lại (tương đối) thì đặt thẳng số giây trong data: hết giờ là `0`, sắp hết là vài chục giây.
   - Dev launcher đặt giờ server bằng giờ máy lúc mở. Game thật chạy `--devmock=<id>` dùng giờ server thật.
5. **Bộ data là bộ hoàn chỉnh.** Mỗi nhóm trong `data_groups` chỉ ghi field khác `defaults`. Đổi `dataId` là thấy đổi.
6. **`flow_force` chỉ chứa giá trị cố định.** `BaseMock` tự log khi ép. Điều chỉnh có điều kiện để trong hàm flow.
7. **`responses`:** mỗi gói client gửi mà server thật có trả lời thì có một dòng `cmd → flow`, để dev launcher và test chạy trọn vòng.
8. **Cảnh "server trả lỗi khi người chơi bấm":** flow mở màn rồi tự `deliver` gói trả lời (như `flow_claim_ok`), không chờ người chơi bấm thật. `BaseMock.respond()` cho lần bấm thật chỉ theo bộ data, không mang `flow_force` của flow đang chạy. Cần lần bấm thật ra lỗi thì làm bộ data có mã lỗi đó.
9. **Hồ sơ người chơi:** feature đọc `NetworkService.profile()` (cấp, số ván, vàng…) thì mock đặt field của `NetworkService.mock_profile` (override `apply_data` gọi `super` rồi gán theo `cfg`), không giả lập cả hệ khác.
10. **Flow nhiều bước có `await`:** chụp `cfg.duplicate()` trước khi chờ, vì `respond()` trong lúc chờ gộp lại `cfg` theo bộ data (xem `flow_claim_ok`).
11. **Thêm `dataId` hay `flowId` thì sửa cùng lượt 4 nơi:**
   - mock: `data_groups` hoặc hàm flow;
   - `mock-default.json`: `_validDataIds` + `_dataIdNotes`, hoặc `_validFlowIds` (`_flowNotes` ghi theo nhóm, chỉ sửa khi thêm nhóm mới);
   - doc tester: bảng Flow, bảng Scenario;
   - test feature: một test cho mỗi bộ data mới.
12. **`mock-default.json` viết tay**, chỉ sửa đúng chuỗi cần đổi. Không sinh lại bằng `JSON.stringify`/`json.dumps` vì sẽ mất dòng trống phân nhóm. Field điều khiển ở trên, note `_*` ở dưới. Không để `reloadScript` hay `dataOverride: true` trong bản default.

## Chọn field cho `data`

| Loại field | Đặt ở đâu |
|---|---|
| Giá trị liên tục cần quét ngưỡng (điểm, giây, số lượng) | `data` |
| 2–3 trạng thái rời rạc (bật/tắt, enum) | một `dataId` riêng |
| Hai field là hai mặt của cùng dữ liệu | chỉ một field sửa được, field kia suy ra |

Bỏ field khỏi `data` không mất khả năng ghi đè: `defaults` vẫn đủ, tester thêm tay rồi bật `dataOverride`. Ghi điều này trong `_dataNotesAdvanced`.

## Cách làm

1. **Đọc module:**
   - liệt kê `listen(` (danh sách flow nhóm 1);
   - liệt kê `send(` (bảng `responses`);
   - đọc `on_reset`, `open`, state và signal;
   - đọc bảng mã lỗi trong spec nếu có.
2. **Scenario matrix (M1):** `dataId` · `flowId` · màn mong đợi. `interactive` thì trình rồi chờ.
3. **Code:**
   - Mock mới: khung đã sinh bởi `tools/feature/new_feature.py`, sửa theo feature.
   - Mock có sẵn: thêm theo luật 11.
4. **Test:** mỗi bộ data hay flow mới có một test trong `game/tests/features/[<nhóm>/]<id>/test_<id>.gd`. Test chọn bộ bằng `mock.use({"dataId": "<id>"})`, mở màn hoặc `mock.run("<flowId>")`, rồi kiểm UI hoặc state đúng như cột "Màn mong đợi". Flow có `flow_force` thì test với một bộ data trái với giá trị ép, để chắc giá trị ép thắng. Đây là phần máy chấm thay tester.
5. **Verify** (mục dưới).
6. **Ảnh màn hình:** màn mới / trạng thái mới thêm mục vào `shots.json` cùng lượt với flow (mục `capture` khi cần màn chủ, mục `gif` khi
   có hiệu ứng chuyển động), chụp bằng `screens.py --only`, mở xem (mục "Ảnh màn hình", "Video hiệu ứng").
7. **Báo lại:** file đã đổi, matrix, giới hạn M4, `panel` bật hay tắt (M5), ảnh `new`/`changed`.

## Verify

```sh
$G --headless --path game --script res://tests/features/run.gd -- --only=mock_contract,<id>    # một lần mở cho cả hai
$G --path game --resolution 1280x720 res://framework/dev/feature_runner.tscn -- --feature=<id> --data=<dataId> [--flow=<flowId>] --shot=<png tuyệt đối> --shot-t=1.5
GODOT="$G" python -B tools/feature/screens.py <id> [--only "popup/*"]    # mục lục shots.json, một lần mở, ghi đè docs/features/[<nhóm>/]<id>/screens/
python -B tools/feature/screens.py <id> --check                           # gallery đủ ảnh: exit 0
```

Chỉ chụp ảnh của màn/trạng thái bị thay đổi: `--only` lọc glob theo png hoặc title của `shots.json`; cả bộ chỉ khi đổi dùng chung hoặc B-QA. Màn hay trạng thái chưa có flow để mở thì thêm flow hiển thị riêng `flow_show_<màn>` trong mock của feature (chỉ dựng màn với data cần), không trộn vào flow test handler; chỉ thêm khi flow có sẵn không mở được. Mở game là phần tốn thời gian (khoảng 25 giây khởi động, vài giây mỗi ảnh); token gần như không đổi, tốn token là số lượt gọi tool và số ảnh đọc.


- `test_mock_contract` kiểm:
  - mỗi handler đúng một flow;
  - `_validDataIds` khớp `data_groups`;
  - `data` khớp `defaults` và `_dataNotes`;
  - flow khai báo có hàm thật;
  - `flow_force` và `responses` trỏ tới flow hợp lệ;
  - có doc tester;
  - `mock-current.json` bị ignore, `devmock/` chỉ vào preset dev;
  - mock công cụ ở `tools` của `devmock.json` có thư mục, không trùng module, không có data hay flow gói tin.
- Tự kiểm thêm:
  - mỗi `dataId` có `_dataIdNotes` và một dòng Scenario trong doc;
  - grep giờ máy trong `game/devmock/[<nhóm>/]<id>/` phải rỗng.
- Mỗi data/flow mới cần bằng chứng hành vi phù hợp (assertion handler/service/state hoặc launcher). Chỉ chụp/đọc ảnh khi có khác biệt hình ảnh cần chứng minh; tái dùng ảnh cùng bố cục/state, không chụp mọi dataId. Theo `../dev-godot-pipeline-feature/references/verification.md`; ảnh tạm để `.local/tmp/`.
- `git status`: chỉ `game/devmock/[<nhóm>/]<id>/` và `game/tests/features/[<nhóm>/]<id>/` đổi (ảnh trong `docs/features/[<nhóm>/]<id>/screens/` không track).

## Lỗi thường gặp

| Lỗi | Đúng |
|---|---|
| Flow gán `module.info`, emit signal hay gọi hàm UI | Dựng gói rồi `deliver()` tới handler thật |
| Sửa module/UI để kịch bản mock chạy được | M4: ghi giới hạn, báo lại. Sửa feature là việc của task code |
| Lấy giờ máy để dựng mốc hết giờ | `NetworkService.server_time()`, hoặc số giây tương đối nếu gói gửi tương đối |
| Thêm `data_groups` nhưng quên `_dataIdNotes`, doc tester, test | Luật 11: cùng lượt 4 nơi |
| `put_long` cho field server ghi "long" | `put_double(float(v))` |
| Sinh lại `mock-default.json` bằng `JSON.stringify` | Sửa đúng chuỗi, giữ dòng trống |
| Commit `mock-current.json`, để `reloadScript` trong default | Chỉ track default, cờ tạm để ở bản current |
| Bắt tester đánh ván thật để thấy một màn | Giả lập gói là đủ |
| Để `"panel": false` cho feature đang dev, bắt user sửa `mock-current.json` | M5: bật panel; chỉ tắt khi user báo build QC |
| Tự tắt panel khi chưa được báo build QC | Giữ bật; tắt theo đúng danh sách user nói |
| Chia thư mục ảnh theo bản update (`v2/`, `v3/`), thêm ngày vào tên ảnh | Nhóm theo bề mặt màn, `update` là trường để lọc, tên cố định, chụp lại là ghi đè |
| Task UI chỉ chụp vào `.local/tmp`, gallery chỉ sinh ở B-QA (IAA đợt 2, 2026-12-11: user không có chỗ soát UI trong lúc dev) | Mục `shots.json` + `screens.py --only` trong chính task UI; CODE_READY cần `--check` exit 0 |
| Để `"manual": true` cho màn cần màn chủ (shop, lobby, popup event) rồi chụp bằng lệnh riêng, gallery thiếu ảnh | Mục `capture` + `case`: `screens.py` chạy harness trong cùng lệnh |
| Một ảnh cho ô / nút có nhiều trạng thái | Mỗi trạng thái một ảnh (`stick_ad`, `stick_claimed`, `stick_old`) |
| Tả hiệu ứng bằng lời hay ảnh tĩnh khi design ghi chuyển động | Mục `gif` (mục "Video hiệu ứng") |
| Quay GIF ở tốc độ thật | Runner chạy chậm (`time_scale`), khung theo thời gian game |
| Nới `--same` cho màn có nền động | `diffBox` quanh phần đang kiểm |
