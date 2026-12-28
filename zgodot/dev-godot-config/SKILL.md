---
name: dev-godot-config
description: Use when creating or updating a typed BaseJSONConfig class for a feature's JSON config in the BidaMobile Godot client, porting a Cocos JSONConfig class or config file, or adapting an existing Godot config class to a changed JSON format.
---

# dev-godot-config

**Mặc định `mode: auto` trên cả Claude và Codex:** AI tự chọn theo gate, ghi quyết định và tiếp tục; chỉ chờ duyệt khi user yêu cầu `interactive` rõ ràng. Quyền/phạm vi user đã cấp thắng gate mặc định: làm đúng phần đã cho phép, không hỏi lại. Chưa có quyền hoặc thiếu nguồn thì giữ phương án an toàn, ghi task bị hoãn và làm phần độc lập. Áp dụng `AGENTS.md` đã có trong ngữ cảnh; chỉ mở khi chưa biết hoặc đã đổi. Skill/reference cùng bộ lấy từ skill root thực đang đọc.

Tạo hoặc cập nhật typed config bằng `BaseJSONConfig` (`game/framework/base/base_json_config.gd`, README base mục 3, 6). Godot không dùng `ConfigMgr`, `project.json`, `getInstance()`: module giữ một instance, trong `on_init` gọi `follow_server` (mặc định khi port, mục "Config server đẩy") hoặc `init_with_file` (chỉ `config.json` của feature mới). Không tự `JSON.parse_string` file config trong feature.

## Chọn flow

- Class `.gd` cho file JSON đó chưa có → **Flow A: tạo mới**.
- Đã có → **Flow B: cập nhật** theo JSON mới.

## Chế độ

`interactive` (chỉ khi user yêu cầu): trình bảng field + getter (Flow A) hoặc bảng diff (Flow B), chờ user chốt. `auto` (mặc định, hoặc prompt có `mode: auto`): tự chọn theo bảng gate, ghi `## Quyết định của agent` vào cuối `dev-status.md` của feature (chưa có thì vào báo cáo).

## Gate

| ID | Quyết định | Tự chọn khi auto | Bằng chứng | Rủi ro |
|---|---|---|---|---|
| C1 | id, tên class, chỗ đặt | id = snake_case prefix module gốc (`HawkEyesModule` → `hawk_eyes`). Port: **giữ nguyên tên class gốc** (`XxxRewardJSONConfig`), file `data/<snake_case tên class>.gd`. Feature mới: `<Prefix>Config` ở `data/<id>_config.gd` | tên class gốc | thấp |
| C2 | Field và getter | Spec mục config nếu có (không đề xuất lại). Không có spec: mỗi getter gốc một hàm snake_case cùng nghĩa, **cùng fallback** | `*JSONConfig.js`, nơi gọi getter | thấp |
| C3 | Dữ liệu sai dạng | `init` trả `ERR_INVALID_DATA` khi gốc không phải Dictionary/Array hoặc thiếu khoá mà gốc bắt buộc. Từng giá trị thì đổi kiểu và fallback như gốc (`parseFloat(x) \|\| 0` → `0.0`), không chặt hơn gốc: một giá trị lạ không được làm hỏng cả config | `readConfig` gốc | thấp |
| C4 | Phụ thuộc ngoài feature (biến toàn cục như `gc.PAYMENT_TYPE`, hằng của Util, enum của module khác như `PMSeaDefine`) | Getter nhận tham số thay cho biến toàn cục. Hằng, enum chưa có trong base thì chép vào class config hoặc Util của feature, kèm nguồn, ghi gap "thay khi base có" | `file:dòng` | thấp |
| C5 | Flow B: field bị xoá hoặc đổi kiểu | Giữ getter đang được gọi, trả default, ghi gap. Không xoá hàm khi chưa grep hết nơi gọi | grep | trung bình |
| C6 | Số design ghi "config được" có trong config server mà client chưa có file đó | `auto`: tự quyết, thường là chép file từ server về (mục "Nguồn JSON", nguồn server) rồi tạo class (Flow A), ghi quyết định. `interactive`: hỏi user trước. Client đã có file thì không cần hỏi: chép lại file rồi Flow B thêm getter. Không hardcode số đó, không xin server thêm field gói tin | `Server/conf/json/<đường>` | thấp |

## Feature chưa có folder

Chạy `python -B tools/feature/new_feature.py <id> --title "<tên>"` trước để có khung (Task 1 của plan `dev-godot-feature`), rồi mới đặt config vào. Không tạo `scripts/[<nhóm>/]<id>/` bằng tay: generator từ chối id đã có folder, vì folder có sẵn có thể là code cũ.

Khung vừa sinh còn phần mẫu (popup, cmd giả, `config.json` mẫu). Việc chỉ là config thì không dọn: module và test sinh ra đang dùng chúng. Ghi vào báo cáo phần mẫu còn lại để task khung của `dev-godot-feature` dọn.

## Nguồn JSON

- **Port:** file ở `C/res/config/json/<đường>.json` (`C/` theo mục "Nguồn code gốc" của `dev-godot-feature`). Feature ở nhánh khác thì `git -C C show <nhánh>:res/config/json/<đường>.json > game/scripts/[<nhóm>/]<id>/data/<Tên gốc>.json`. **Không checkout.**
- **Server** (feature mới, hoặc key mới mà design ghi "config được" và bản gốc chưa đọc; G3n của `dev-godot-feature`): repo server theo mục "Nguồn code gốc" của `dev-godot-feature` (path user/checkpoint, rồi `BIDA_LEGACY_SERVER`), nhánh ứng với build (không rõ thì `auto` lấy nhánh build mới nhất và ghi lại, `interactive` hỏi user). Bản chuẩn là `conf/json/<đường>`; đối chiếu thêm `buildGitlab/QC1/conf/json/<đường>`, khác thì lấy `conf/` và ghi chỗ khác vào báo cáo. `buildGitlab/LIVE` là bản đang chạy live, không làm nguồn cho build mới. Chỉ chép file client đọc.
  - Key mới của file client đã có: chép lại nguyên file từ server rồi Flow B thêm getter.
  - Server có bản A/B của file (`conf/json/abtesting/testconfig/<test>/<A|B>/<đường>`): so giá trị các key client đọc với bản chính; khác thì ghi vào báo cáo và `dev-status.md` (client chỉ có một bản, đọc bản chính).
- **Chép nguyên văn** (redirect của `git show`, hoặc copy file). Không parse rồi ghi lại.
- **Giữ tên file gốc** (`XxxReward.json`), vì file dùng chung với server và Flow B so với bản gốc. Feature mới không có file gốc thì dùng `config.json`.
- File của server: không thêm field riêng của client. Tuning hiển thị thuần client để thành hằng trong feature.
- Không có JSON thật: viết theo design, comment `## Chưa có file thật`, ghi gap.

**Khi nào chép lại:** chép một lần lúc bắt đầu feature là chưa đủ, vì nguồn còn sửa file trên cùng nhánh build (Cocos đồng bộ lại `InAppAdvertInfo.json` từ server ngày 22, 23/12/2026). Chép lại (Flow B) trong hai trường hợp: nhánh nguồn có commit mới sửa file sau commit ghi ở comment đầu class, và trước mỗi lần push hay bàn giao QA của feature dùng file đó. Kiểm sau `git fetch`:

```sh
git -C <C> log --oneline <commit ở class>..origin/<nhánh> -- res/config/json/<đường>.json   # nguồn port
git -C <server> log --oneline <commit ở class>..origin/<nhánh> -- conf/json/<đường>.json   # nguồn server
```

In ra dòng nào là có bản mới.

Đọc bản mới bằng `git show origin/<nhánh>:<file>`, không pull, không checkout repo nguồn: user có thể đang làm việc trong checkout Cocos, hoặc chạy server local từ thư mục server. Chép xong thì sửa commit trong comment đầu class.

## Viết class

Comment đầu class ghi nguồn: file JSON (repo, nhánh, commit cuối sửa file: `git -C <C> log -1 --format=%h <nhánh> -- <file>`), class gốc `file:dòng`, chỗ load trong `ConfigMgr.js` nếu có.

```gdscript
class_name XxxRewardJSONConfig
extends BaseJSONConfig
## XxxReward.json (C/res/config/json/event/xxx/XxxReward.json, nhánh build1xx_xxx, commit abc1234),
## port XxxRewardJSONConfig (C/src/game/event/xxx/logic/XxxJSONConfig.js:40-80).

## Một mốc thưởng.
class Milestone:
	var point := 0
	var gold := 0

var milestones: Array[Milestone] = []
var _by_point: Dictionary[int, Milestone] = {}


func init(data: Variant) -> Error:
	milestones.clear()
	_by_point.clear()
	if not data is Dictionary or not data.get("milestones") is Array:
		return ERR_INVALID_DATA
	for raw: Variant in data["milestones"]:
		if not raw is Dictionary:
			return ERR_INVALID_DATA
		var m := Milestone.new()
		m.point = int(raw.get("point", 0))
		m.gold = int(raw.get("gold", 0))
		milestones.append(m)
		_by_point[m.point] = m
	return OK


## getGoldByPoint gốc: 0 khi không có mốc.
func get_gold_by_point(point: int) -> int:
	var m: Milestone = _by_point.get(point)
	return m.gold if m != null else 0
```

- Reset mọi field trước khi đọc (như `readConfig` gốc), để `init` gọi lại không cộng dồn.
- Số trong JSON ra `float`: ép `int()` hay `float()` theo nghĩa, như `parseInt`/`parseFloat` gốc. Khoá của Dictionary JSON luôn là `String`.
- Dữ liệu lồng thì dùng inner class có kiểu, không trả `Dictionary` thô ra ngoài.

**Nối vào module** (file module có, kể cả khung vừa sinh). Port:

```gdscript
const REWARD := "res://scripts/[<nhóm>/]<id>/data/XxxReward.json"
## Đường dẫn trong ConfigMgr._listJSON* của gốc; server gửi tên trần hay cả đường dẫn đều khớp.
const REWARD_FILE := "event/xxx/XxxReward.json"
var reward := XxxRewardJSONConfig.new()

func on_init() -> void:
	if reward.follow_server(REWARD_FILE, REWARD) != OK:
		push_error("<id>: config hỏng %s" % REWARD)
```

Feature mới với `data/config.json` thì `config.init_with_file(CONFIG)`.

Module chưa có thì không tạo, ghi vào báo cáo để task module nối.

Feature có nhiều file: mỗi file một class như trên, thêm một class gom (`BattlePassCustomConfig`, `HeistEventConfig`) giữ các instance và nạp trong một vòng lặp.

### Config server đẩy

Lúc vào game server gửi danh sách config (1030), file nào lệch md5 thì client xin bản mới (1031). A/B test đổi config theo cách này, nên file không theo dõi sẽ chạy số của bản đóng gói dù người chơi thuộc nhóm test.

**Khi nào dùng `follow_server`:** port thì mọi file (gốc nạp lại mọi file trong `_listJSON`, `_listJSONNew*`, `_listSkillJSON` của `C/src/gamemgr/ConfigMgr.js`; `test_configs_follow_server` báo đỏ khi quên); feature mới thì khi design hay server nói có A/B test hoặc chỉnh số không cần build. Xem test đang có: `git -C <server> grep -n "<File>.json" <nhánh> -- conf/json/abtesting/testconfig`.

- Đọc giá trị theo từng lần gọi thì xong ở đây. Có giá trị tính sẵn từ config, hoặc UI đang mở cần làm mới, thì `reward.reloaded.connect(<hàm của module>)`; không dùng lambda giữ chính config (vòng tham chiếu, config không bao giờ được giải phóng).
- Config nạp trễ (static, đọc ở lần mở màn đầu) thì `on_init` gọi `ServerConfig.register(REWARD_FILE, REWARD)`, mẫu `TreasureHuntMap.register_configs()`. Nhiều nơi cùng đọc một config thì giữ một bản tĩnh `shared()` ngay trong class, mẫu `BuyGoldConfig`; class khác đọc cùng file thì gọi `follow_server` cùng tên để hai bên không lệch bản.
- Bảng dùng chung có sẵn (cơ, ngọc, kênh chơi, món trang trí, ô hòm, giá và tỉ lệ hòm, club) thì không chép file và không tạo class mới: gọi `StickCatalog`, `GemCatalog`, `ChannelCatalog`, `ShopCatalog`, hoặc `TableJSONConfig.rows("<tên file>")` với tên trong `game/scripts/shared/net/shared_config_files.gd`.
- `init` phải trả `ERR_INVALID_DATA` khi sai dạng (C3): base dựa vào đó để bỏ bản server hỏng và quay về bản đóng gói. Kiểm cả từng dòng trước khi gán vào biến `Dictionary`: dòng sai dạng làm `init` dừng giữa chừng mà vẫn trả `OK`.

## Test

`game/tests/features/[<nhóm>/]<id>/test_<id>_config.gd` (kế thừa `FeatureTest`):
- load file thật bằng `init_with_file`, ra `OK`, vài giá trị khớp JSON gốc;
- mỗi getter, kể cả nhánh fallback;
- sai dạng mà gốc không chịu (gốc đòi Dictionary mà nhận Array…): gọi thẳng `init([])` ra `ERR_INVALID_DATA`;
- thiếu khoá mà gốc bỏ qua: `init({})` ra `OK` và getter trả fallback như gốc (C3);
- config dùng `follow_server`: đẩy 1031 giả rồi kiểm getter ra số mới (mẫu `game/tests/features/framework/test_server_pushed_configs.gd`).

## Flow B: JSON đổi

1. So JSON mới với class: field mới, field đổi khoá/kiểu, field bị xoá.
2. Trình bảng `| Field | Thay đổi | Sửa class | Getter |`. `interactive` thì chờ, `auto` thì theo C5.
3. Chép JSON mới nguyên văn, sửa đúng phần đã chốt, cập nhật test.

## Verify

```sh
git -C <C> show <nhánh>:res/config/json/<đường>.json | cmp - game/scripts/[<nhóm>/]<id>/data/<Tên>.json   # không in gì là giống
git -C <server> show <nhánh>:conf/json/<đường>.json | cmp - game/scripts/[<nhóm>/]<id>/data/<Tên>.json   # nguồn server
$G --headless --path game --import        # đăng ký class_name mới, bắt buộc khi checkout chưa có game/.godot
$G --headless --path game --script res://tests/features/run.gd -- --only=<id>
```

`git status`: chỉ `game/scripts/[<nhóm>/]<id>/`, `game/tests/features/[<nhóm>/]<id>/`, và `game/devmock/[<nhóm>/]<id>/` nếu vừa chạy generator.

## Lỗi thường gặp

| Lỗi | Đúng |
|---|---|
| Checkout nhánh để lấy file | `git show <nhánh>:<file>` |
| Chỉ chép config một lần lúc bắt đầu, push hay bàn giao QA với bản cũ | Chép lại khi nhánh nguồn có commit mới sửa file và trước mỗi lần push, bàn giao QA (mục "Khi nào chép lại") |
| Parse rồi ghi lại JSON, đổi tên file thành `config.json` | Chép nguyên văn, giữ tên gốc |
| Bỏ fallback của getter gốc (trả `null`, báo lỗi) | Cùng fallback, comment hàm gốc |
| Đọc biến toàn cục của code cũ trong config | Tham số của getter |
| Đăng ký config ở autoload, `project.godot`, chỗ dùng chung | Module giữ instance, gọi trong `on_init` |
| Trả `Dictionary` thô | Field và inner class có kiểu |
| Module tự nghe `NetworkService.config_updated`, tự `ServerConfig.path_of` | `follow_server`, cần thì nối `reloaded` |
| Chép số, danh sách từ file config vào `const` trong code (giá, tỉ lệ, thứ tự ô, mốc level), kể cả khi có ghi nguồn | Đọc từ config như gốc: grep getter gốc xem số lấy từ đâu. Test quét không bắt được lỗi này, tự rà `const` có comment dẫn `*.json` không phải layout |
| Thấy gốc có bảng số viết cứng thì coi là nguồn của mọi chỗ | Xem màn đang port gọi hàm nào: `ChestData.ITEM_TOOLTIP_DATA` chỉ dùng cho ô quà, shop và Kho Hòm tính từ config |
| Đọc file config bằng `JSON.parse_string` trong map, util, module, màn | Lớp con `BaseJSONConfig`; `test_configs_use_base` quét cả `scripts/`, không thêm file mới vào `HAND_READ` |
