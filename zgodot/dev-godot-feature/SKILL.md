---
name: dev-godot-feature
description: Use when building a new feature or event in the BidaMobile Godot client, porting a feature or event from Cocos to Godot, or changing feature runtime code on the framework base (module, packets, BaseScreen UI, mock, dev-status, plan).
---

# dev-godot-feature

**Mặc định `mode: auto` trên cả Claude và Codex:** AI tự chọn theo gate, ghi quyết định và tiếp tục; chỉ chờ duyệt khi user yêu cầu `interactive` rõ ràng. Quyền/phạm vi user đã cấp thắng gate mặc định: làm đúng phần đã cho phép, không hỏi lại. Chưa có quyền hoặc thiếu nguồn thì giữ phương án an toàn, ghi task bị hoãn và làm phần độc lập. Áp dụng `AGENTS.md` đã có trong ngữ cảnh; chỉ mở khi chưa biết hoặc đã đổi. Skill/reference cùng bộ lấy từ skill root thực đang đọc.

Xây dựng hoặc port feature/event trên framework Godot. **Phase A viết docs** (design → spec → dev-status → plan), rồi **Phase B code theo plan**, kiểm theo phạm vi thay đổi.

Quy ước code của base nằm ở `docs/framework/README.md`. Skill này chỉ dẫn mục, không chép lại. Code mẫu đầy đủ là `game/scripts/event/sample_event/` + `game/devmock/event/sample_event/` + `game/tests/features/event/sample_event/`.

**Đường dẫn feature:** `[<nhóm>/]<id>` là folder của feature dưới mỗi gốc (`game/scripts/`, `game/devmock/`, `game/tests/features/`, `docs/features/`, `game/assets/features/`): `event/heist_event`, `offer/piggy_bank`, hoặc chỉ `iaa` khi là tính năng chính ở gốc. Nhóm chọn theo gate G0, mọi gốc cùng một nhóm. Id là tên folder, không kèm nhóm (`ModuleService.get_module(&"<id>")`, mock id, tracking, `--only=<id>`). Bảng nhóm và luật xếp: `docs/tech/modules.md` mục "Nhóm folder"; tìm folder bằng `FeatureDirs.dir(gốc, id)`, tool dùng `tools/feature/feature_paths.py`.

## Chế độ

| Chế độ | Khi nào | Gate |
|---|---|---|
| `interactive` | user yêu cầu `interactive` rõ ràng | Trình đề xuất kèm khuyến nghị, chờ user chốt |
| `auto` | mặc định, hoặc prompt có `mode: auto` (skill pipeline gọi) | Tự chọn theo cột "Tự chọn khi auto", ghi vào mục `## Quyết định của agent` ở cuối doc đang viết |

Gate cao: đã có quyền cụ thể thì làm trong phạm vi đó; chưa có thì giữ phương án an toàn, ghi vào "Chờ user" và làm tiếp phần không phụ thuộc. Không tự chuyển sang interactive.

Goal yêu cầu feature chạy/tích hợp thật đã bao gồm hook/client integration cần thiết trong repo. Ghi các file này vào approved_scope và plan, kiểm hồi quy; không hỏi lại chỉ vì ngoài folder feature. Không tự thu goal thành mock/MVP/docs. Hoàn thành theo hợp đồng goal của `dev-godot-pipeline-feature`, không theo số task đã viết hoặc số vòng đã chạy.

Phạm vi trong prompt thắng bảng gate: prompt nói "chỉ Phase A" thì dừng sau A4 dù G6 mặc định là "Có".

Mục `## Quyết định của agent` là một bảng `| Gate | Chọn | Vì sao | Bằng chứng (file:dòng) | Rủi ro |`. Có thêm dòng nào thì không xoá dòng cũ.

## Gate

| ID | Quyết định | Tự chọn khi auto | Bằng chứng | Rủi ro |
|---|---|---|---|---|
| G0 | id, prefix class, nhóm folder, nguồn | Port: id = snake_case của prefix class gốc (`HawkEyesModule` → `hawk_eyes`), prefix = prefix gốc. Mới: id = snake_case tên tiếng Anh trong GDD; tên dài (từ 3 từ) thì class và file UI dùng chữ viết tắt (`StreakChampionshipEvent` → `SCEvent`, `sc_event_*`). Nhóm theo **vai trò** ở bảng `docs/tech/modules.md` mục "Nhóm folder", không theo folder Cocos: event có hạn giờ (cả UI dùng chung của event) `event`, gói ưu đãi `offer`, popup hay tiện ích hệ thống nhỏ `system`, cấp độ, thành tựu, nhiệm vụ, mở khoá `progression`, hướng dẫn, tra cứu cách chơi `guide`; tính năng lớn đứng riêng ở gốc. Không khớp nhóm nào thì gốc, ghi lý do. Id không trùng với feature nào ở mọi nhóm | class gốc, GDD, bảng nhóm | thấp |
| G1 | Phạm vi, MVP, entry point | Port: đủ mọi hành vi đang chạy của bản gốc, bỏ code đã tắt. Mới: phương án nhỏ nhất khớp yêu cầu | code gốc, design doc | thấp |
| G2 | Danh sách file, tên class | UI port/new: chuẩn feature-first cho file/class/root, chọn UI live/reuse/skip bằng trace, không ép 1-1; theo `dev-godot-art/references/port-ui.md`. Class không phải UI như JSONConfig/Util/Model giữ quy tắc hiện có; không dùng quy tắc đó để giữ tên GUI lệch chuẩn | nguồn code/layout/config, bảng mapping | thấp |
| G3 | Protocol (cmd, field, mã lỗi) | Port: đúng client + server gốc (mục "Protocol"). Mới: server đã có handler thì đọc như port; chưa có thì spec ghi "Đề xuất protocol cho server", code dùng cmd giả 327xx + mock | `CmdDefine.js`, `*Packet.js`, `Response*.java`, GDD | trung bình |
| G3n | Feature mới: luật, số (thưởng, giá, mốc, trần, lượt/ngày, ngưỡng) GDD không ghi hoặc ghi "config được" | Tra config server trước (mục "Số design ghi config được"): server có key thì chép file về, đọc qua class config, không hardcode, không xin server thêm field gói tin. Server chưa có: không bịa số; config dùng giá trị GDD có, thiếu thì ghi giá trị tạm và nguồn/lý do vào dev-status, dùng metadata nếu schema cho phép. Giữ JSON hợp lệ, không chèn comment JSON; ghi "Chờ user" (server thêm key) nhưng làm phần độc lập | GDD, `Server/conf/json/` | **cao** |
| G3x | Client và server gốc lệch nhau về field | — | hai file:dòng | **cao** |
| G4 | Method của từng class | Suy từ hàm gốc, đổi tên snake_case | Module/GUI gốc | thấp |
| G5 | Duyệt spec (A2), plan (A4) | Làm tiếp. Pipeline có reviewer riêng | — | thấp |
| G6 | Bắt đầu Phase B | Có | — | thấp |
| G7 | **Bật feature trong game thật**: gỡ `dev_only = true`, gửi gói thật lúc đăng nhập/vào lobby | Goal yêu cầu chạy thật và protocol đã đối chiếu: làm trong phạm vi goal rồi kiểm luồng thật. Chưa được phép/chưa có protocol thật: giữ dev_only, ghi blocker; không nhận goal thật đã đạt | goal, nguồn protocol | **cao** |
| G8 | **Sửa file ngoài folder feature**: code cũ, base `game/framework/`, `project.godot`, `export_presets.cfg`, tool chung | File cần thiết để đạt goal hoặc đã được user cho phép: ghi approved_scope rồi sửa và kiểm hồi quy. Cải tiến ngoài goal chỉ đề xuất cho base | goal, dependency, file cụ thể | **cao** |
| G9 | Nối vào lobby, HUD, bàn chơi cũ | Goal cần luồng này: nối hook tối thiểu và kiểm qua chính entry point đó. Goal chỉ dev/mock: giữ module/API độc lập, ghi phần chưa tích hợp | goal, entry point | **cao** |

## Nguồn code gốc

- **Client:** path user/checkpoint đã chỉ định, rồi `BIDA_LEGACY_CLIENT`, rồi `legacy/client/`. Thiếu thì tra cấu hình/bản đồ repo có sẵn, không quét ổ đĩa vô hạn. Không tìm được: ghi blocker nguồn cho task port phụ thuộc và làm phần độc lập.
- **Server:** path user/checkpoint, rồi `BIDA_LEGACY_SERVER`, rồi `legacy/server_dev/`. Thiếu thì cùng cách xử lý client; new chưa có server dùng protocol đề xuất/mock, không đòi repo legacy. Chỉ hỏi khi thực sự cần nguồn chưa có và hết việc độc lập có ích.
- **Nhánh khác:** feature có thể nằm ở nhánh khác nhánh đang checkout (tra `git branch -a | grep -i <tên>`). Đọc bằng `git -C <repo> show <nhánh>:<file>`, hoặc `git archive <nhánh> <thư mục>` giải ra `.local/tmp/legacy/<nhánh>/`.
- **Đọc từ một ref cố định** (`master`, hoặc nhánh feature), bằng `git -C <repo> show <ref>:<file>` và `git grep <ref>`, ghi sha của ref vào design. Không đọc working tree: repo gốc có thể đang checkout nhánh khác, số dòng sẽ lệch với ref đã ghi. Tool đọc working tree (`legacy_pull.py`, `render.py`) thì kiểm `git -C <repo> diff --quiet <ref> -- res/content/<x>`; khác thì `git archive <ref>` ra `.local/tmp/legacy/<ref>/` và dùng `--branch-res`, `--res`.
- **Tuyệt đối không** checkout, không sửa, không commit trong repo gốc.
- Ghi repo, nhánh, commit đã đọc vào design mục "Nguồn".
- Tool có sẵn (`tools/art/legacy_pull.py`) đọc cứng `legacy/client/res`. Thiếu `legacy/client` thì tạo junction (folder `legacy/` bị gitignore): `cmd //c mklink /J legacy\\client <repo client>`. Asset chỉ có ở nhánh khác thì `git archive` ra `.local/tmp/legacy/<nhánh>/`, `tools/cocos_render/render.py` nhận `--res`.

## Feature mới (không có code gốc)

Nguồn là GDD user đưa (`.docx`, `.md`, mockup `.html`/ảnh). Khác port ở:
- **A1:** chép, chuẩn hoá GDD vào design doc theo template. Ảnh mockup tách ra `docs/features/[<nhóm>/]<id>/design/mockups/` (docx: `python-docx`), design trỏ tới từng ảnh. Câu hỏi về luật GDD bỏ ngỏ: `auto` thì chọn cách đơn giản nhất khớp GDD, ghi giả định; số thì theo G3n.
- **A2 UI:** danh sách file `.tscn` và cây node suy từ mockup theo `dev-godot-art/references/new-ui-split.md` (Phase 1). Chưa có art thì dựng graybox bằng `PopupFrame`, `PopupButton`; art gửi folder thì `dev-godot-art` Phase 2 (`../dev-godot-art/references/art-intake.md`).
- **A2 protocol:** theo G3. Server có nhánh của feature thì tra `Response*.java` như port.
- **Chữ:** key mới lấy chữ trong GDD và mockup (`dev-godot-languagetool`). **Tracking:** bảng action chuẩn (`dev-godot-tracking`, feature mới).
- **Tiêu chí nghiệm thu:** từ luật và màn của GDD; `[máy]` gồm mỗi luật có test, mỗi màn chụp so với mockup.

### Số design ghi "config được": đọc từ config server

Trần, lượt/ngày, mức thưởng, giá, ngưỡng... mà client cần **trước khi** hỏi server (ví dụ để quyết định có hiện nút không): tìm key, giá trị trong config server (`<server>/conf/json/`, repo server theo mục "Nguồn code gốc") trước. Áp dụng cho feature mới và cho port khi bản gốc bắt đầu đọc key mới của file config.

| Config server | Làm gì |
|---|---|
| Có, client đã có file đó | `dev-godot-config` nguồn server: chép lại nguyên file từ server (Flow B) rồi thêm getter cho key mới; code đọc qua class config |
| Có, client chưa có file | `auto`: tự quyết, thường là chép file về rồi tạo class config (`dev-godot-config` Flow A), ghi vào `## Quyết định của agent`. `interactive`: hỏi user trước |
| Không có | Ghi "Chờ user": server thêm key vào config hoặc gửi trong gói tin; trong lúc chờ theo G3n (giá trị tạm có nguồn) |

Không làm:
- Hardcode số đó trong Util, module hay UI (kể cả "tạm") khi server đã có key.
- Nhờ server thêm field vào gói tin chỉ để gửi một số đã có trong config.
- Bỏ quy tắc này vì doc server ghi "client không tải file config này, số lấy từ gói tin": client chép file về theo quy tắc client.

Số theo người chơi hay lúc chạy (lượt còn lại, vàng còn thiếu, trạng thái) vẫn lấy từ gói tin.

## Đọc gì (đủ, đừng lan man)

1. `docs/framework/README.md`: chỉ mục về API/pattern chưa biết và có dùng trong task; giữ phần đã hiểu trong ngữ cảnh.
2. `game/scripts/event/sample_event/`: chỉ file mẫu cùng loại đang viết; mở mock/test mẫu khi thực hiện phần đó, không đọc cả cây mặc định.
3. Port: đọc theo `references/port-from-cocos.md`. Feature mới: GDD user đưa và mục "Feature mới" ở trên.
4. Không cần đọc doc của code cũ (`docs/tech/*`) trừ khi feature đụng tới phần đó.

## Phase A: Docs

Doc nằm ở `docs/features/[<nhóm>/]<id>/`. Template ở `references/doc-templates.md` (design, dev-status, plan) và `references/spec-template.md`.

Khi lập plan, áp dụng `../dev-godot-pipeline-feature/references/input-routing.md`: tự xác định tracking và art từ contract/prompt/nguồn đã biết, không chờ user nhắc skill. Đủ đầu vào thì đưa vào plan và thực hiện; art thiếu chỉ hoãn phần ghép art, không bỏ task hay nhận nghiệm thu đã đạt.

| Bước | File | Ghi chú |
|---|---|---|
| A1 | `design/<id>-design.md` | Port: feature gốc làm gì, luồng gói, phụ thuộc. **Phụ thuộc chưa có trong base** (thanh toán, mở khoá tính năng, tutorial…): feature thật sự cần thì plan có task port hệ đó thành module riêng trước (`references/port-from-cocos.md` mục "Phụ thuộc") |
| A2 | `spec/<id>-spec.md` | Cây file, protocol, data shape/module; UI port: trace controller/layout/entry/config → port/reuse/skip/unresolved → tên file/class/root chuẩn, bảng node chỉ cho layout port; chữ/mock/test |
| A3 | `dev-status.md` | Chỉ file có trong spec |
| A4 | `plans/<YYYY-MM-DD>-<id>-plan.md` | Task theo thứ tự ở mục Phase B |

`interactive`: sau A1, A2, A4 trình user rồi chờ. `auto`: làm liền, mỗi doc có mục "Quyết định của agent".

### Protocol (G3)

- **Mỗi cmd:**
  - id lấy từ `CmdDefine.js` của client;
  - field gửi lấy từ `*SendPacket.js` (`putData`);
  - field nhận lấy từ `*ReceivePacket.js` (`readData`);
  - **đối chiếu với server:** class `Response<Tên>.java` (dò bằng `grep -rl <CMD_NAME> <server>/src`), đọc hàm ghi (`putLong`/`putInt`/`putStr`…);
  - ghi `file:dòng` cả hai phía.
- **Thứ tự và kiểu field phải giống hệt bản gốc**, để nối được server cũ. Bảng đổi kiểu: `references/port-from-cocos.md` mục "Kiểu field".
- **Lệch nhau:** client và server lệch → G3x, ghi blocker cho task net/logic phụ thuộc; không tự thay packet thật bằng cmd giả. Tiếp tục phần độc lập, chỉ hỏi khi cần nguồn/quyền chưa có và hết việc có ích.
- **Gói của phần khác mà module gốc cũng nghe** (hết ván, giờ server…): ghi cùng bảng, kèm cmd gốc. Dùng hằng có sẵn (`NetCmd` của code cũ, `NetworkService.REQUEST_GET_SERVER_TIME`); chưa có thì khai trong `<id>_cmd.gd` kèm nguồn.
- **Mã lỗi** theo `ErrorDefine`: bảng xử lý cho từng handler (`SUCCESS`, `EXPIRE_TIME`, từng mã riêng, mặc định).

## Phase B: Code

**Execution Guard:** trước task, xác định việc tiếp theo, trạng thái và tiêu chí kiểm từ ngữ cảnh hiện có. Chỉ đọc đúng phần còn thiếu/đã đổi. Sau compact/resume dùng checkpoint và Git để chọn nhóm việc tiếp; không mặc định đọc lại toàn bộ Phase B/plan/spec. Nếu chưa rõ kiểm trước còn khớp code không, đối chiếu log và diff trước; chỉ chạy lại phần không xác minh được.

Thứ tự task thường gặp:
1. Khung: `python -B tools/feature/new_feature.py <id> --group <nhóm> --title "<tên>"` (bỏ `--group` khi feature ở gốc; nhóm theo G0), đổi tên class sinh ra cho khớp prefix (G0), xoá phần mẫu không dùng.
2. `net/`: `<id>_cmd.gd`, class gói (`static func read`).
3. Module: state, signal, `listen` từng cmd (`cmd_receive_<tên>`), `send_*`, `on_login` / `on_reset`, `is_available`, `open`.
4. Config: **dùng `dev-godot-config`**.
5. Mock: **dùng `dev-godot-mock`**: mỗi handler một flow, bộ data theo tiêu chí nghiệm thu.
6. UI: **tự dùng `dev-godot-art`** theo đầu vào đã chọn: layout legacy, mockup hoặc folder art. Art có sẵn thì dựng/bind art trong nhóm UI; không tạo mốc chờ art giả định. Mỗi task UI (kể cả chỗ cắm vào màn của tính năng khác) tự ghi ảnh mọi trạng thái của màn vào gallery `docs/features/[<nhóm>/]<id>/screens/` (`shots.json` + `screens.py --only`, mục `capture` cho màn chủ, mục `gif` cho hiệu ứng chuyển động) trong cùng commit, để user soát UI trong lúc dev; ảnh chỉ ở `.local/tmp` thì task chưa ✅.
7. Chữ: **dùng `dev-godot-languagetool`** (`status-draft`).
8. Tracking: **tự dùng `dev-godot-tracking`** khi required theo input-routing; nếu không áp dụng ghi N/A có căn cứ, không bỏ qua chỉ vì user không gọi skill.
9. B-QA.

Sau nhóm task liên quan: kiểm phần bị ảnh hưởng theo **Agent Verify**, ghi lệnh/kết quả vào `dev-status.md` → chỉ tick task khi kiểm đạt → ghi **User Verify** cho phần máy không kiểm được. Một implementer giữ ngữ cảnh xuyên nhóm; task không đồng nghĩa agent mới. Thiếu tool hay kiểm chưa đạt thì chưa tick; không coi code đã viết là đã xong.

**Lightweight Mode:** sửa nhỏ trên feature có sẵn, không thuộc plan nào. Không bắt buộc cập nhật doc, nhưng vẫn đọc file liên quan trước, chạy verify tương ứng, và nói rõ phần chưa verify runtime. Sửa đụng màn có trong `shots.json` thì chụp lại đúng các mục đó (`screens.py <id> --only`) và báo ảnh nào đổi; đụng hiệu ứng có mục `gif` thì quay lại GIF đó (`--only "video/..."`). Sửa đụng tài nguyên dùng chung (font, theme, frame, helper vẽ) thì
chụp lại feature đang làm; feature khác chỉ khi phần vừa đổi thật sự vẽ trên màn của nó (`screens.py --all --check` để tìm).

Code pattern Godot (popup, gói, chờ server, báo lỗi, đếm ngược, danh sách): `references/godot-patterns.md`.

### Agent Verify

Các lệnh kiểm (G = binary Godot 4.6, chạy từ gốc repo). Chọn theo `../dev-godot-pipeline-feature/references/verification.md`, không chạy cả danh sách mặc định: import khi cần cache/asset, test do `python -B tools/feature/test_affected.py` chọn theo file đổi (mức gần sau mỗi lượt sửa, `--level du` khi xong nhóm task, cả bộ ở mốc tích hợp), i18n khi chữ đổi. Tái dùng log khớp code. Mock/client và online là lớp nghiệm thu riêng; trước online kiểm readiness ngắn.

```sh
$G --headless --path game --import
python -B tools/feature/test_affected.py [--base <ref>] [--level du]    # in lệnh test theo file đổi
$G --headless --path game --script res://tests/features/run.gd -- --only=<id>[,<id>...]
$G --headless --path game --script res://tests/features/run.gd    # cả bộ: chỉ khi test_affected báo (file cấu hình toàn cục); build QC: `--base <commit build trước> --level build`
$G --headless --path game -- --selftest
$G --headless --path game --script res://tests/test_i18n.gd
$G --path game --resolution 1280x720 res://framework/dev/feature_runner.tscn -- --feature=<id> --data=<dataId> --shot=<png tuyệt đối> --fit    # UI: chạy ở 1080, 1280, 1440 (dev-godot-art bước 6)
$G --path game --resolution 1280x720 res://framework/dev/feature_runner.tscn -- --feature=<id> --fit --shots=res://tests/features/[<nhóm>/]<id>/shots.json [--only=<tên>]    # nhiều ảnh, một lần mở
GODOT="$G" python -B tools/feature/screens.py <id> [--only "glob"] [--fit --widths 1080,1440,1280]    # như trên + so ảnh cũ, gallery docs/features/[<nhóm>/]<id>/screens/
```

Kiểm theo lớp:

| Lớp | Kiểm |
|---|---|
| Khung | File trong spec đều có, folder đúng nhóm của G0 ở mọi gốc. `git status` chỉ có: `game/scripts/[<nhóm>/]<id>/` (và `game/scripts/[<nhóm>/]<hệ>/` của task port hệ phụ thuộc), `game/devmock/[<nhóm>/]<id>/`, `game/tests/features/[<nhóm>/]<id>/`, `docs/features/[<nhóm>/]<id>/`, `tools/art/legacy/<id>.txt`, frame **mới** trong `game/assets/legacy/`, ảnh feature mới trong `game/assets/features/[<nhóm>/]<id>/` (ảnh màn hình ở `docs/features/[<nhóm>/]<id>/screens/` không track). Thứ khác là G8 |
| net | Mỗi cmd đúng id; `read` đúng thứ tự và kiểu như bảng protocol; test parse dựng thân bằng `PacketWriter` theo đúng kiểu |
| Module | Mỗi cmd nhận đúng một `cmd_receive_*`; mỗi mã lỗi trong spec có nhánh; `on_reset` xoá state phiên; giờ chỉ từ `NetworkService.server_time()` (grep `Time.get_unix_time` / `get_datetime` trong folder feature phải rỗng); số design ghi "config được" mà config server có thì đọc qua class config (file chép từ server), không hardcode, không chờ field gói tin; file config chép từ nguồn (client Cocos khi port, server khi feature mới) khớp bản mới nhất của nhánh nguồn trước khi push hay bàn giao QA (`dev-godot-config` mục "Khi nào chép lại") |
| UI | File/class/root theo mapping chuẩn. Gui root Control, script BaseScreen; Layer/Slot/Icon root Control, script BaseView. Bind `%Ten` + `@onready` có kiểu; chữ qua Localization.text đặt trong `localize()`; mọi nút (cả trong slot, layer, icon) nối bằng `bind_button`, không `pressed.connect` (`test_base_view.gd` quét); theo `../dev-godot-art/references/godot-ui-rules.md` (`font_probe.gd` 0 sai, `stretch_probe.py` không dòng `STRETCH NINE`, `label_grow_probe.py` không dòng `LABEL GROW`, `list_probe.py` không dòng `LIST DATA`/`LIST PORT` (danh sách theo dữ liệu dùng `CellTableView`, port lẫn feature mới), test vị trí cho bố cục tính bằng code; port đối chiếu thêm `cocos-widget-parity.md`); chụp và đọc ảnh màn live, kiểm cả component/state được dùng |
| Hành động | Gửi gói chờ kết quả: `GuiService.show_waiting()` trước, `hide_waiting()` đầu handler; lỗi báo bằng `GuiService.show_ok` theo bảng mã lỗi; mock có data group cho từng mã lỗi và test cho từng mã |

### B-QA

1. Đối chiếu từng tiêu chí nghiệm thu trong design với code và test.
2. Đủ bằng chứng cho tiêu chí bắt buộc và các kiểm được chọn theo diff/rủi ro; ghi lý do N/A, không che kiểm chưa chạy. Mức đủ của cả feature (`test_affected.py --base <base_sha> --level du`); cả bộ ở mốc tích hợp; tái dùng log khớp code.
3. Gallery ảnh màn hình `docs/features/[<nhóm>/]<id>/screens/` (gitignore, ảnh mới nhất, chụp lại là ghi đè; user soát nhanh UI ở đây trước khi test): mục lục `game/tests/features/[<nhóm>/]<id>/shots.json` đủ mọi màn và trạng thái khác biệt hình ảnh (mỗi trạng thái của ô/nút một ảnh; chỗ cắm vào màn tính năng khác là mục `capture`; hiệu ứng chuyển động là mục `gif`), `png`/`gif` theo nhóm bề mặt, `title`, `how`, `update`. Chụp cả bộ `python -B tools/feature/screens.py <id> --fit --widths 1080,1440,1280` (so ảnh cũ, sinh `screens.md`), mở xem ảnh `new`/`changed`, rồi `python -B tools/feature/screens.py <id> --check` phải exit 0. Không nhân mọi bộ data/flow. `"manual": true` chỉ cho màn harness cũng không dựng được; mục `blocked` (cần lib/máy thật) đưa vào User Verify. Port có gallery Cocos thì đối chiếu danh sách trạng thái. Chi tiết: `../dev-godot-mock/references/screens.md`.
4. Panel chạy mock: feature đang dev giữ `"panel": true` (`dev-godot-mock` M5) để user chạy client là test; report ghi panel đang bật, chỉ tắt khi user báo build QC.
4a. **Gửi user soát UI trước, test logic sau.** Ảnh/GIF xong thì tự soát từng ảnh `new`/`changed` và từng GIF (mở xem) theo nguồn/design, ảnh tĩnh so từng vùng với ảnh nguồn và lập bảng lệch (`../dev-godot-art/references/shot-review.md`), sửa chỗ sai rồi chụp lại. Tin bàn giao đặt phần UI **trước**: đường dẫn gallery `docs/features/[<nhóm>/]<id>/screens/screens.md`, danh sách ảnh/GIF mới hoặc đổi, điểm cần nhìn (chữ, vị trí, trạng thái, hiệu ứng); sau đó mới tới hướng dẫn test logic bằng mock (panel, flow, dataId). Không chờ user duyệt UI mới làm tiếp: đây là báo cáo để user xem song song. Ghi đường dẫn gallery vào `dev-status.md`.
5. Cập nhật `dev-status.md`. Ghi quyền/phạm vi goal đã thực hiện, blocker thật còn thiếu và User Verify; không đẩy G7–G9 cho user nếu goal đã bao gồm các việc đó. Goal còn tiêu chí bắt buộc chưa đạt thì tiếp tục hoàn thiện.
6. Commit theo task (message tiếng Anh). Không push.

## Lỗi thường gặp

| Lỗi | Đúng |
|---|---|
| Đọc hết `docs/` và code cũ cho chắc | Đọc theo danh sách ở mục "Đọc gì" |
| Chỉ đọc client gốc rồi tin thứ tự field | Đối chiếu `Response*.java` của server, ghi cả hai `file:dòng` |
| Tự gỡ `dev_only` chỉ vì cmd là cmd thật | Cần goal/quyền chạy thật và protocol đã đối chiếu; goal chỉ mock thì giữ true |
| Sửa base/code cũ chỉ cho tiện, ngoài goal | G8: đề xuất thay vì tự mở phạm vi; hook/client integration cần để đạt goal thì ghi whitelist, làm và kiểm |
| Viết tạm hệ phụ thuộc (thanh toán, mở khoá) bên trong folder feature | Port hệ đó thành module riêng `game/scripts/[<nhóm>/]<hệ>/` trong một task trước; chỉ cần vài field thì đọc thẳng `NetworkService.profile()` |
| UI dựng bằng code, vẽ `_draw()` như code cũ bên cạnh | `.tscn` + `BaseScreen`, học theo `sample_event` |
| Danh sách theo dữ liệu (bảng xếp hạng, lịch sử, quà theo config) dựng hết slot trong `ScrollContainer`/Box hoặc tự viết pool; spec ghi "Godot không có TableView" | `CellTableView` cho cả port lẫn feature mới (`godot-ui-rules.md` mục 1), kiểm bằng `list_probe.py`; lấy feature trước làm khuôn không thay cho đọc `dev-godot-art` |
| Mở màn code cũ (con của lobby) từ nút của màn GuiService, hoặc khi màn GuiService đang hiện: màn mới nằm dưới | Popup mở sau nằm trên: gọi `GuiService.cover(node)` sau khi thêm node (`../dev-godot-art/references/godot-ui-rules.md` mục 1) |
| Đổi cỡ khung ảnh bằng `size`/`scale` lúc chạy, hoặc `NinePatchRect` tạo bằng code mà không đặt lề: ảnh méo | Giữ tỉ lệ ảnh hoặc 9-slice đủ bốn lề theo `../dev-godot-art/references/godot-ui-rules.md` mục 2 (khung nhỏ hơn tổng hai lề: co lề, vẽ tay qua `HudStyle.nine`); test kiểm `patch_margin_*`, `scale` |
| `Tr.t`, `tr()`, giờ máy, `Time.get_unix_time_from_system()` | `Localization.text`, `NetworkService.server_time()`, `Utility` |
| Checkout nhánh trong repo gốc để đọc | `git show` / `git archive` |

## Runtime và tiếp tục giữa hai công cụ

Pipeline checkpoint, preflight, agent và shell: `../dev-godot-pipeline-feature/references/runtime.md`. Resume phải so checkpoint với Git thực tế; giữ quyền và ref nguồn, không hỏi lại. Gate G7–G9 là mặc định khi chưa được phép; file/hook được user cho phép thêm vào whitelist của plan/reviewer/grader.
