---
name: dev-mock
description: Use when creating or updating BidaMobile dev-only fake data, mock test cases, mock flows, Cheat.js triggers, or QA flows for Cocos2d-x JS features/events without packing mock code into project.json, CDN, or APK. Also shoots and keeps the latest screenshot of every mock case screen in docs/modules/{feature}/screens/ (overwrite, gallery, diff against the previous shot), and records effect GIFs (fly / count-up / sequence animations a still image cannot show) in screens/video/ - use when asked to shoot / re-shoot / refresh UI screenshots or record an effect ("chụp lại giao diện", "chụp màn hình mock", "ảnh màn hình feature", "quay video hiệu ứng", "quay gif").
argument-hint: "[tên feature | simulator/devmock/{feature} | docs/modules/{feature} | src feature folder]"
user-invocable: true
allowed-tools: Read, Glob, Grep, Write, Edit, Bash
model: sonnet
---

# dev-mock - BidaMobile Mock Test Flow

Tạo mock test dev-only cho feature/event để user test UI/flow bằng phím cheat, không đưa fake data vào package production.

## 3 mục đích của mock test

Mọi quyết định thiết kế phải quy về 3 mục đích này. Nhầm mục đích là ra mock không dùng được.

| # | Mục đích | Nghĩa |
|---|---|---|
| 1 | **Giả lập gói tin server về** | Bấm phím → dựng gói tin giả → gọi **đúng handler thật** trong Module. Xem client xử lý ra sao khi gói đó về |
| 2 | **Giả lập data** | Chuẩn bị sẵn các **bộ data** cho từng kịch bản, tester chỉ đổi tên bộ là xem được data đó hiển thị ra sao trong GUI |
| 3 | **Giả lập flow** | Flow cần action của user + nhận gói tin, vd màn kết quả yêu cầu bấm "Nhận" mà bấm thật thì gửi packet lên server. Ít dùng hơn 2 cái trên |

Mục 1 là **bắt buộc và đầy đủ**: feature có bao nhiêu `cmdReceive*` trong Module thì có bấy nhiêu flow giả lập gói tin, không thiếu cái nào.

## Core Contract

- Runtime mock nằm **một chỗ duy nhất** `simulator/devmock/{feature}/` (git track), không nằm trong `src/game/...` và không trong `docs/` (`docs` bị gitignore — máy build / người khác không có file).
- Đăng ký feature bằng entry trong `simulator/devmock/devmock-index.json` (`script` + `exportName`). **Không** sửa `Cheat.js` để thêm mock — `Cheat.js` chỉ giữ `DevMockLoader` + phím trigger.
- Không thêm mock runtime/config vào `project.json`.
- Config tách 2 file cùng thư mục script:
  - `mock-default.json` — **git track**: danh sách flow / dataId / field + note + giá trị mặc định hợp lý.
  - `mock-current.json` — **gitignore** (`/simulator/devmock/**/mock-current.json`), file tester sửa hằng ngày; tạo bằng cách copy `mock-default.json`. Loader đọc `mock-current.json` trước, không có thì `mock-default.json`. Bấm phím cheat sẽ đọc lại config mới nhất.
- Loader chạy khi `gc.SERVER_ID != 2` và tìm thấy index (`simulator/devmock/` trên win32, `devmock/` trong gói dev). Phím trigger hiện chỉ đăng ký ở `SERVER_ID 0`.
- Mock JS chỉ load khi object mock chưa tồn tại; muốn reload JS trong app đang chạy thì thêm `"reloadScript": true` vào config tạm thời.
- **Mock JS viết kiểu `var` + `function`**: không `const` / `let` / arrow. File được nạp bằng `eval` trên SpiderMonkey 33 của JSB — `const` có phạm vi cả hàm, 2 khối khai báo cùng tên `const` là lỗi cú pháp làm hỏng **cả file** (loader chỉ log `eval failed`, không chạy gì). Closure tạo trong vòng lặp thì tách ra hàm riêng (biến `var` trong vòng lặp dùng chung cả hàm).
- **Mock không chép lại các bước của handler.** Dựng gói tin giả rồi gọi thẳng `Module.cmdReceiveXxx()`. Chép là mỗi lần handler đổi thì mock lệch, và thứ đang test không còn là code thật.
- **Mốc thời gian trong mock cũng theo server.** "Bây giờ" lấy từ `PoolFunction.SERVER_TIME` — chưa có thì log rồi bỏ qua, **không** fallback `Date.now()`. Mốc theo ngày (0h, cuối ngày) tính theo giờ server UTC+7, không dùng `new Date().setHours()`. Code thật đọc giờ server; mock dựng theo giờ máy sẽ tự tạo ra data lệch với chính code đang test.

## When to Use

Dùng khi user muốn tạo/thêm/cập nhật fake data test case, mock flow, mock server data/load-info/action, tách mock khỏi `Cheat.js`, tạo scenario matrix, hoặc test UI flow bằng cheat key mà không đưa mock vào CDN/APK.

Cũng dùng để **chụp / chụp lại ảnh màn hình** các case của mock (mục "Ảnh màn hình" bên dưới): sau khi code UI, sau khi sửa bug UI, hoặc khi user muốn xem bản mới nhất có ảnh hưởng giao diện không.
Và để **quay GIF hiệu ứng** (mục "Video hiệu ứng"): phần design mô tả bằng chuyển động / thời gian mà ảnh tĩnh không cho thấy.

Không dùng cho unit test tự động hoặc server integration test thật.

## Baseline Failures to Prevent

| Failure | Correct shape |
|---------|---------------|
| Fake data đặt thẳng trong `Cheat.js` | Data nằm trong `{Feature}Mock.js` dưới `simulator/devmock/{feature}/` |
| Mock file đặt trong `src/` và thêm vào `project.json` | Runtime mock không đăng ký `project.json` |
| Runtime mock để trong `docs/.../mock/runtime/` | `docs` bị gitignore → build / người khác không có file. Đặt ở `simulator/devmock/{feature}/` |
| Thêm entry `_entries` trong `Cheat.js` | Thêm entry vào `simulator/devmock/devmock-index.json`; `Cheat.js` dùng chung, không sửa |
| Commit `mock-current.json` | Chỉ track `mock-default.json`; `mock-current.json` là file local đã gitignore |
| Đổi case phải restart app | Sửa `mock-current.json`, save, bấm phím cheat |
| Thiếu flow cho một số gói tin | Mỗi `cmdReceive*` trong Module phải có đúng 1 flow |
| Nhóm data chỉ chứa cờ trạng thái, số liệu để chung một bộ | Nhóm data phải là **bộ data hoàn chỉnh**, đổi tên nhóm là thấy đổi |
| Object `data` luôn thắng nhóm data | Phải có cờ `dataOverride`, mặc định `false` |
| Flow tự ép data ngầm bên trong hàm | Khai báo tường minh trong `FLOW_FORCE` và log ra khi ép |
| `data` liệt kê mọi field làm tester rối | Chỉ giữ field có **giá trị liên tục cần quét ngưỡng** |
| Mock chép lại các bước của handler | Gọi thẳng `Module.cmdReceiveXxx()` với gói tin giả |
| Mock dựng mốc thời gian bằng `Date.now()` / `new Date().setHours()` | `SERVER_TIME` + tính mốc ngày theo UTC+7, ví dụ 0h kế tiếp: `(Math.floor((t + 7h) / DAY) + 1) * DAY - 7h` |
| Mock JS dùng `const` / `let` / arrow | Kiểu `var` + `function` — `eval` trên SpiderMonkey 33 lỗi cả file khi trùng tên `const` |
| Tự làm UI device (bật `"panel"`, `_dataOptions`) khi user chưa yêu cầu | Mặc định chỉ Phase 1; Phase 2 chỉ khi được yêu cầu (mục "UI test trên device") |

## File Layout

```
simulator/devmock/
├── devmock-index.json             ← track: danh sách feature (script + exportName [+ "panel": true nếu làm Phase 2])
├── DevMockPanel.js                ← track: UI panel dùng chung mọi feature (Phase 2) — KHÔNG sửa khi tạo mock
└── {feature}/
    ├── {feature}-mock.md          ← track: doc cho tester (scenario matrix, quy tắc nạp lại)
    ├── {Feature}Mock.js           ← track: logic, KHÔNG vào project.json
    ├── mock-default.json          ← track: flow / dataId / field + note + giá trị mặc định
    └── mock-current.json          ← GITIGNORE: bản local tester sửa hằng ngày (copy từ default)
```

Doc tester nằm cùng thư mục mock (không để trong `docs/` — gitignore) để người pull code về có hướng dẫn.

`{feature}` là docs id kiêm key trong index, ví dụ `battlepass`. `{Feature}Mock` là object runtime, ví dụ `BattlePassCustomMock`.

## 4 tầng ưu tiên của data

Trên thắng dưới. Đây là phần dễ làm sai nhất.

```
FLOW_FORCE[flowId]   ← bản chất flow quy định, KHÔNG ghi đè được
data                 ← chỉ khi dataOverride: true
DATA_GROUPS[dataId]  ← bộ data đang chọn
DEFAULTS             ← nền chung
```

**Vì sao cần `dataOverride`:** object `data` trong JSON vừa là nơi ghi đè, vừa là danh sách tham khảo các field sửa được. Nếu nó luôn thắng thì các bộ `DATA_GROUPS` không bao giờ có tác dụng — đổi `dataId` cũng không thấy gì đổi. Mặc định `false`.

**Vì sao cần `FLOW_FORCE`:** một số flow có data nằm trong chính định nghĩa của nó. Ví dụ `cmdReceiveBuyShield` nghĩa là "server báo mua **thành công**", nên số khiên phải ≥ 1; để `data` set về 0 thì gói tin tự mâu thuẫn với chính nó. Phải khai báo tường minh **và log ra khi ép**, nếu không tester sửa `data` mà không ăn sẽ không hiểu vì sao.

Chỉ đặt **giá trị cố định** vào `FLOW_FORCE`. Điều chỉnh có điều kiện (vd "nâng streak lên tối thiểu N nếu đang thấp hơn") giữ trong hàm của flow đó, vì nhét vào bảng sẽ đè luôn giá trị hợp lệ của tester.

## Quy ước `flowId`

Một biến `flowId`, phân loại bằng tiền tố:

| Nhóm | Tiền tố | Số lượng | Ghi chú |
|---|---|---|---|
| 1. Giả lập gói tin | `cmdReceive*` | = số `cmdReceive*` trong Module | **Đặt đúng tên handler** — đọc `flowId` là biết chạy vào hàm nào |
| 2. Chỉ set data | `data` | 1 | Không gửi gói tin, không mở GUI. Dùng khi GUI đã mở sẵn hoặc đang trong bàn chơi |
| 3. Flow cần action user | `flow_*` | tuỳ feature | Mở GUI hoặc dựng cả bối cảnh nhiều bước |

Nhóm 1 và nhóm 3 có thể cùng đụng tới một màn hình nhưng khác nhau rõ: `cmdReceiveXxxSettle` chỉ bắn đúng gói tin; `flow_resultWin` dựng **cả bối cảnh** (mở GUI ở phase chờ, delay, rồi mới trả response).

## Chọn field cho `data`

| Loại field | Đặt ở đâu |
|---|---|
| Giá trị liên tục, cần quét ngưỡng (điểm, thời gian, số lượng) | `data` |
| 2–3 trạng thái rời rạc (bật/tắt, enum, hạng mục) | Thành một `dataId` riêng |
| Hai field là hai mặt của cùng một dữ liệu | Chỉ để **một** cái sửa được, cái kia suy ra — tránh cheat ra data mâu thuẫn |
| Field đổi đi đổi lại liên tục trong một phiên test | `data`, kể cả khi chỉ có 2 trạng thái |

Bỏ field khỏi `data` **không** mất khả năng ghi đè — `DEFAULTS` vẫn giữ đủ, ai cần thì thêm tay vào `data` rồi bật `dataOverride`. Ghi rõ điều này trong note.

## Workflow

1. Resolve scope: thư mục mock `simulator/devmock/{feature}/` (runtime + doc tester), mock object name, key trong `devmock-index.json`.
2. Đọc code thật:
   - **Liệt kê đủ `cmdReceive*` trong Module** → đây là danh sách flow nhóm 1, không được thiếu.
   - Tìm `Util.reset`, `Model.reset`, state cần set.
   - Tìm `PoolFunction.*SHOW*`, flow popup/gui/action cần test.
   - Tìm flow nào có tiền đề cố định → vào `FLOW_FORCE`.
3. Đề xuất scenario matrix trước khi code: `dataId`, `flowId`, expected UI, user verify. Hỏi confirm nếu chưa rõ.
4. **Đọc [references/file-templates.md](references/file-templates.md)**, rồi tạo `{feature}-mock.md`, `{Feature}Mock.js`, `mock-default.json` theo đúng khuôn đó; copy `mock-default.json` thành `mock-current.json` local để test ngay.
5. Wire: thêm entry `"{feature}": { "script": "{feature}/{Feature}Mock.js", "exportName": "{Feature}Mock" }` vào `simulator/devmock/devmock-index.json`. **Không** sửa `Cheat.js` — trừ khi cần đổi phím trigger (`m` / `n` gọi `DevMockLoader.runFromConfig("{feature}")`); không đổi phím thì tester chuyển feature bằng field `"feature"` trong config của feature đang gắn phím.
6. Khi thêm `dataId`/`flowId` vào mock đã có, **cập nhật đủ 3 nơi trong cùng lượt**: `{Feature}Mock.js`, `mock-default.json` (`_validDataIds`/`_validFlowIds` + note), `{feature}-mock.md` (bảng flow + scenario matrix). `mock-current.json` local của tester không cần sửa — nhắc tester copy lại từ default nếu muốn thấy note mới.
7. **Chụp ảnh màn hình** các case có GUI (mục "Ảnh màn hình"): thêm / sửa entry trong `docs/modules/{feature}/screens/screens.json` cho màn vừa làm, chạy script, soát ảnh.
   Design có hiệu ứng chuyển động (bay, đếm số, chuỗi nhiều bước) → thêm entry `videos` và quay GIF trong cùng lượt (mục "Video hiệu ứng").
8. Dừng ở Phase 1 (test bằng phím). Cuối output được **đề xuất 1 dòng** Phase 2, không tự làm — xem mục dưới.

## UI test trên device (Phase 2 — chỉ khi được yêu cầu)

Mặc định **không** làm. Chỉ làm khi prompt yêu cầu test mock trên device / dùng panel (icon `M`), hoặc user đồng ý
với đề xuất 1 dòng ở cuối output Phase 1, ví dụ:

> Muốn test trên device (icon `M` + panel trong bản dev) thì mình bật panel cho feature này — chỉ cần thêm cờ index + `_dataOptions`.

Khi làm thì **đọc [references/device-ui.md](references/device-ui.md)** (không đọc khi không có yêu cầu). Hạ tầng
(hook, loader, `DevMockPanel.js`, đóng gói `cdn.json` dev) đã có sẵn — mỗi feature chỉ thêm `"panel": true` trong
index, `_dataOptions` trong `mock-default.json` và mục doc tester; không sửa `DevMockPanel.js` / `Cheat.js` / `ScreenMgr.js`.

## Template 2 file runtime

Trước khi tạo hoặc sửa `mock-default.json` / `{Feature}Mock.js` / `devmock-index.json`, **bắt buộc đọc toàn bộ**
[references/file-templates.md](references/file-templates.md). Đó là source chuẩn cho cấu trúc
2 file đó.

Các guard không được bỏ qua dù đã đọc reference:

- `run(caseId, flowId, options)` không đổi chữ ký; đọc `dataId` từ `options` để khỏi phải sửa
  `Cheat.js` — file dùng chung với mock của feature khác.
- `_pick()` đủ 4 tầng theo đúng thứ tự, dùng `!= null` chứ không phải truthy.
- Mỗi `cmdReceive*` trong Module có đúng 1 case trong `runFlow`, đặt đúng tên handler.
- `mock-default.json` giữ dòng trống phân nhóm param; không generate bằng `json.dumps`.

## Hai quy tắc nạp lại — phải ghi trong doc

Thiếu hai dòng này là tester sửa xong không thấy gì đổi và tưởng mock hỏng.

| Sửa gì | Cần làm gì |
|---|---|
| `mock-current.json` | Không cần gì — bấm phím cheat là đọc lại |
| `mock-default.json` (máy chưa có `mock-current.json`) | Không cần gì — loader tự đọc bản default, bấm phím là có hiệu lực |
| `devmock-index.json` | Không cần gì — loader đọc lại index mỗi lần bấm |
| `{Feature}Mock.js` | Thêm tạm `"reloadScript": true`. Loader cache object mock trong bộ nhớ |
| File trong `src/` | **Khởi động lại app** — nằm trong `project.json`, nạp lúc boot |

Ngoài ra nếu mock gọi `Util.reset()` mỗi lần chạy, kiểm tra xem `reset()` có xoá state nào mà mock cần giữ không (tham chiếu node đang hiển thị, trạng thái tích luỹ...). Giữ lại quanh `reset()` giống cách giữ các giá trị tích luỹ khác.

## Ảnh màn hình (screens)

Mỗi feature giữ **ảnh mới nhất của từng trạng thái màn hình** trong `docs/modules/{feature}/screens/` (gitignore, chỉ
trên máy): user soát giao diện ở đó và nhắn sửa theo tên ảnh. **Bắt buộc đọc [references/screens.md](references/screens.md)**
trước khi tạo / sửa `screens.json`.

- Mục lục `screens.json`: mỗi ảnh = `setup` (case mock qua `DevMockLoader.run` với option tường minh + hàm mở GUI thật) →
  `wait` (node chỉ có ở trạng thái đó) → `cleanup` (`flow_restore`, đóng GUI). Trạng thái cần ván thật → `"manual": true`.
- Chụp: `py -3 .claude/skills/dev-mock/scripts/shoot_screens.py {feature} [--only "glob"] [--update vN] [--restart]`
  (`--restart` khi vừa sửa `src/`). Script so với
  ảnh cũ trước khi ghi đè và báo `new` / `changed x%` (kèm ảnh diff) / `same` / `failed`, sinh lại `screens.md`.
- **Khi nào chụp:** cuối Workflow (bước 7) cho màn vừa làm; sau khi sửa một màn có trong mục lục (fix bug, chỉnh art);
  khi user gọi chụp lại (`/dev-mock {feature} chụp lại`, có thể kèm tên ảnh / update).
- Ảnh `new` / `changed` phải được xem (Read ảnh) trước khi báo xong. `changed` ở màn không hề sửa → báo user kèm ảnh diff.
  Màn có mockup / demo của art: so từng vùng theo `references/shot-review.md` của `dev-ui-layout`, Read ảnh toàn màn không đủ.
- Tổ chức theo màn hình hiện tại, không theo bản update (update là trường để lọc); tên ảnh cố định, chụp lại là ghi đè.

## Video hiệu ứng (GIF)

Ảnh tĩnh không cho thấy chuyển động. Khi design mô tả một hiệu ứng bằng **đường đi, thời gian, số lượng hay thứ tự** thì quay
GIF song song với ảnh, cùng mục lục `screens.json` (mảng `videos`), cùng script, cùng gallery `screens.md`.
**Bắt buộc đọc mục "Video hiệu ứng" của [references/screens.md](references/screens.md)** trước khi thêm entry.

| Quay GIF khi | Ví dụ |
|---|---|
| Vật bay từ A tới B (điểm đầu / cuối, cỡ, góc xoay, lớp vẽ) | hạt token bay từ nút chơi vào icon, quà bay vào túi |
| Số lượng / nhịp đổi theo dữ liệu | số hạt theo số token, số lần lóe khi qua nhiều mốc |
| Chuỗi nhiều bước có thứ tự | hạt bay → vòng chạy → qua mốc lóe → đổi trạng thái "NHẬN QUÀ" |
| Thời gian design ghi bằng số | "0,6 giây", "chậm dần", "nhún 1,2–1,6 giây / nhịp" |

Không quay: trạng thái tĩnh (đã có ảnh), hiệu ứng lặp mãi không đổi (tia sáng xoay) — một ảnh là đủ.

- **Thư mục / tên:** `docs/modules/{feature}/screens/video/{bề mặt}-{thao tác}.gif` (vd `video/th-roll-1.gif`,
  `video/rh-dig-all.gif`); mỗi trường hợp design phân biệt (thao tác khác, nguồn khác, số lượng khác) là 1 GIF. Tên cố định,
  quay lại là ghi đè. Script tự thêm bản chậm `{tên}-slow3x.gif`.
- **Cách quay** (script làm): dựng trạng thái trước hiệu ứng (`setup` như ảnh) → `cc.director.getScheduler().setTimeScale(0.2)`
  → chạy `trigger` (thường là giả lập gói tin bằng mock) → chụp liên tục bằng cocos-sim `shot` trong một `do` → trả timeScale về 1
  → ghép GIF bằng Pillow, mỗi khung dài = thời gian thật giữa 2 lần chụp × timeScale (GIF chạy đúng tốc độ trong game).
- **Chạy:** `py -3 .claude/skills/dev-mock/scripts/shoot_screens.py {feature} --only "video/*"`; `--no-video` để chỉ chụp ảnh.
- **Soát:** mở GIF (Read từng khung) và kiểm đúng thứ design mô tả: khung đầu (vật đè khít điểm xuất phát, cùng cỡ / góc),
  khung giữa (vật nằm trên mọi lớp, không bị nút / panel che), khung cuối (đúng đích, trạng thái sau hiệu ứng), số vật bay.
  GIF ~10 khung / giây nên giật hơn trong game — đánh giá đường đi, không đánh giá độ mượt.

## Verify

- `node --check simulator/devmock/{feature}/{Feature}Mock.js` (và `src/gamemgr/Cheat.js` nếu có đổi phím).
- Mock JS không có `const` / `let` / `=>` ngoài comment — quét bằng regex (`node --check` không bắt được lỗi riêng của SpiderMonkey 33).
- Parse `mock-default.json`, `mock-current.json` (nếu có) và `devmock-index.json` bằng `JSON.parse`.
- Entry index trỏ đúng file: `simulator/devmock/` + `script` tồn tại, `exportName` khớp `var {Feature}Mock` trong file.
- `git check-ignore simulator/devmock/{feature}/mock-current.json` → bị ignore; `git check-ignore simulator/devmock/{feature}/mock-default.json` → **không** bị ignore.
- `rg "{Feature}Mock|mock-current|mock-default|devmock" project.json` phải không có match.
- **Mỗi `cmdReceive*` trong Module có đúng 1 case trong `runFlow`** — quét bằng regex, không đếm tay.
- Mọi `dataId` trong `DATA_GROUPS` có mặt trong `_validDataIds` và trong doc.
- Mọi `flowId` trong `_validFlowIds` có case thật trong `runFlow` và có trong doc.
- Mọi key trong `data` tồn tại trong `DEFAULTS`; `data` và `_dataNotes` khớp 1-1.
- Mọi flow trong `FLOW_FORCE` có case thật trong `runFlow`.
- Bấm phím cheat local dev: đổi `dataId`, save, bấm lại → thấy đổi mà không cần restart.

## Common Mistakes

- Mô tả hiệu ứng bằng lời / ảnh tĩnh cho user duyệt khi design ghi chuyển động → quay GIF (mục "Video hiệu ứng").
- Quay GIF bằng cách chụp liên tục ở tốc độ thật → chỉ được 2–3 khung / giây, mất gần hết chuyển động; phải làm chậm game (`timeScale`).
- Đặt chung một nguồn / một số lượng cho mọi thao tác khi design phân biệt (vd "Quay 1 lần" và "Quay hết vòng") → mỗi trường hợp một GIF để user so.

- Dùng comment `//` trong JSON làm `JSON.parse` lỗi. Dùng key `_help`, `_validDataIds`.
- Generate `mock-default.json` bằng `json.dumps` → mất hết dòng trống phân nhóm. Viết tay hoặc chỉ sửa đúng chuỗi cần đổi.
- Quên thêm entry vào `devmock-index.json` → bấm phím chỉ log `missing entry in devmock-index.json`.
- Viết mock JS bằng `const` / `let` / arrow như code `src/` → `eval` lỗi cả file trên JSB, bấm phím chỉ thấy `eval failed`.
- Tự bật `"panel": true` / thêm `_dataOptions` khi user chưa yêu cầu test trên device.
- Commit `mock-current.json`, hoặc để cờ tạm (`"reloadScript": true`, ghi đè cá nhân) lọt vào `mock-default.json`.
- Thêm `dataId`/`flowId` mà quên cập nhật `_validDataIds`/`_validFlowIds` hoặc doc.
- Để note trên đầu JSON làm tester khó thấy field cần sửa. Field điều khiển phải ở trên cùng, note `_*` ở dưới.
- Reload/eval mock JS mỗi lần bấm phím khi chỉ cần đổi data. Mặc định chỉ đọc lại JSON.
- Sửa feature production chỉ để mock test. Nếu thiếu hook, ưu tiên fake trong mock runtime hoặc hỏi user trước.
- Bắt tester đánh một ván thật / chờ điều kiện runtime để kiểm một thứ mà giả lập gói tin là xong. Chỉ chấp nhận khi hook thật sự không gọi được từ ngoài.
