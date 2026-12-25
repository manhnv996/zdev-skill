---
name: dev-godot-tracking
description: Use when adding client tracking logs to a feature or event in the BidaMobile Godot client (TrackingService.log_client, TrackingDefine, have_event, enter_event, click_lobby, popup_show), or when porting SYSTEM_LOG_CLIENT calls of a Cocos feature.
---

# dev-godot-tracking

**Mặc định `mode: auto` trên cả Claude và Codex:** AI tự chọn theo gate, ghi quyết định và tiếp tục; chỉ chờ duyệt khi user yêu cầu `interactive` rõ ràng. Quyền/phạm vi user đã cấp thắng gate mặc định: làm đúng phần đã cho phép, không hỏi lại. Chưa có quyền hoặc thiếu nguồn thì giữ phương án an toàn, ghi task bị hoãn và làm phần độc lập. Áp dụng `AGENTS.md` đã có trong ngữ cảnh; chỉ mở khi chưa biết hoặc đã đổi. Skill/reference cùng bộ lấy từ skill root thực đang đọc.

Thêm hoặc port tracking bằng `TrackingService.log_client` + `TrackingDefine` (`docs/framework/README.md` mục TrackingService). Chỉ gắn log vào luồng hiện có, không đổi hành vi. Tự áp dụng khi contract yêu cầu hoặc nguồn/loại feature có tracking theo `../dev-godot-pipeline-feature/references/input-routing.md`; không chờ user gọi riêng.

## Chế độ

`interactive` (chỉ khi user yêu cầu): Gate 1 (tên) và Gate 2 (bảng action) trình rồi chờ chốt, như bản gốc. `auto` (mặc định, hoặc prompt có `mode: auto`): tự chọn theo bảng dưới, ghi bảng action (mục `## Tracking`) và `## Quyết định của agent` vào `docs/features/[<nhóm>/]<id>/dev-status.md`; chưa có file thì tạo file chỉ có tiêu đề và hai mục đó. Không để câu hỏi bỏ ngỏ.

## Gate

| ID | Quyết định | Tự chọn khi auto | Bằng chứng | Rủi ro |
|---|---|---|---|---|
| T1 | Group và feature key | Event: `TrackingDefine.GROUP_EVENT_ACTION_LOG`. Feature key theo mục "Tên feature" | `GroupLogDefine.js` (master và nhánh feature), log gốc của feature | thấp |
| T2 | Bảng action | Theo bảng loại action. Port: đúng các action gốc đang log | `SYSTEM_LOG_CLIENT` trong feature gốc | thấp |
| T3 | Sửa file ngoài folder feature (`TrackingDefine`, tool, README) | **Không.** Hằng để trong module | — | cao |

## Tên feature (T1)

Module khai một hằng, mọi log của feature dùng hằng này. **Không thêm hằng vào `TrackingDefine`** (file framework dùng chung):

```gdscript
## Feature key của log client (gc.FEATURE_NAME gốc).
const TRACKING_FEATURE := TrackingDefine.FEATURE_MONTHLY_GRATITUDE
```

- Port, key có trong `TrackingDefine`: dùng hằng đó.
- Port, key chỉ có trong `GroupLogDefine.js` của nhánh feature (`TrackingDefine` chép từ master, cũ hơn): chuỗi đúng giá trị gốc, comment nguồn: `git -C <C> show <nhánh>:src/game/system/logic/GroupLogDefine.js | grep -n <key>`.
- Feature mới: chuỗi snake_case, thường là id. `new_feature.py` đổi id trong chuỗi nên feature sinh từ mẫu tự đúng.

## Bảng action (T2)

Port: liệt kê `SYSTEM_LOG_CLIENT` live và wrapper tracking tương đương tại SHA cố định, giữ action/param ở chỗ tương ứng. Không tính commented/dead code. Không có log live thì không tự thêm log, trừ contract/user yêu cầu rõ; ghi N/A có căn cứ. Không kết luận chỉ từ grep literal khi có wrapper. Feature mới áp dụng bảng dưới cho các flow thực có, trừ contract chốt khác:

| Loại | Khi nào log | Action | Bắt buộc |
|---|---|---|---|
| Event đang mở | Gói info về thành công và event còn mở (`is_available()`) | `have_event` | event có gói info |
| Bấm icon lobby | Người chơi bấm icon | `click_lobby` | có icon |
| Mở màn chính | Màn chính thật sự hiện | `enter_event` | có màn chính |
| Popup hiện | Popup tự hiện hoặc người chơi mở | `popup_show` | có popup phụ |
| CTA của popup | Nút chính của popup | `popup_click_<cta>` | có CTA |
| Mua, nâng cấp | Bắt đầu luồng thanh toán | `<màn>_click_buy` | có thanh toán |

**Loại ra** (ghi lý do trong bảng): hành động gửi gói feature mà server log được (nhận thưởng, claim), nút đóng (trừ khi được yêu cầu).

Khi hai dòng cùng khớp:
- Nút CTA mà bấm là gửi gói nhận thưởng: luật loại ra thắng, không log.
- Màn chính có dạng popup: là `enter_event`, không phải `popup_show`. `popup_show` dành cho popup phụ (giới thiệu, kết quả, mua).
- `have_event` đặt ở chỗ gói info về. Feature chỉ hỏi info khi mở màn (không hỏi lúc đăng nhập) thì `have_event` ra cùng lúc `enter_event`: giữ nguyên, ghi gap, không tự thêm việc hỏi info lúc đăng nhập.

## Đặt log

```gdscript
func show_gui() -> void:
	show_disable()
	super.show_gui()
	ActionGame.do_zoom_in(_frame)

	TrackingService.log_client(TrackingDefine.GROUP_EVENT_ACTION_LOG, _module.TRACKING_FEATURE, "enter_event")
```

- **Sau guard** có thể `return` sớm: luồng bị chặn thì không log.
- **Sau chính hành động**, không đặt trước.
- **Cuối block, có một dòng trống phía trên**: tách phần tracking khỏi logic.
- **Trong class sở hữu hành vi:** `enter_event` ở `show_gui()` của màn chính, `have_event` ở handler gói info của module. Chỉ đưa lên module khi màn không thấy dữ liệu cần thiết.
- `event_action_log` và `stick_enhance_log` chỉ ghi mỗi bộ (group + feature + action) một lần trong phiên (`TrackingDefine.ONCE_PER_SESSION`), nên log ở chỗ chạy nhiều lần vẫn đúng.
- Feature mẫu `sample_event` là khuôn của `new_feature.py`: log thêm vào nó sẽ sang mọi feature sinh sau, nên chỉ dùng `TRACKING_FEATURE`, không dùng hằng có tên feature.

## Test

Mỗi action một test, đọc `TrackingService.history` (payload có `groupName`, `featureName`, `actionName`):
- action có log sau hành động;
- nhánh guard không log (ví dụ event hết giờ thì không có `have_event`);
- action bị loại không log (nhận thưởng).

Không cần tự gọi `TrackingService.reset()`: runner reset mọi service trước mỗi test (`Framework.SERVICE_GROUP`).

## Verify

```sh
$G --headless --path game --script res://tests/features/run.gd -- --only=<id>
grep -rn "log_client" game/scripts/[<nhóm>/]<id>/     # mỗi action đúng một chỗ như bảng
```

`git status`: chỉ `game/scripts/[<nhóm>/]<id>/`, `game/tests/features/[<nhóm>/]<id>/`, `docs/features/[<nhóm>/]<id>/dev-status.md`.

Sửa feature mẫu `sample_event` thì chạy thêm `python -B -m unittest tools/feature/test_new_feature.py`, `--selftest`, `tests/test_i18n.gd`, và sinh thử một feature (`new_feature.py <id tạm>`, `--import`, chạy test của nó, rồi xoá).

## Lỗi thường gặp

| Lỗi | Đúng |
|---|---|
| Thêm `FEATURE_*` vào `TrackingDefine`, sửa `new_feature.py` cho khớp | `const TRACKING_FEATURE` trong module |
| Log trước guard hoặc trước hành động | Sau cả hai |
| Log chen giữa block, không dòng trống | Cuối block, dòng trống phía trên |
| `enter_event` trong module vì tiện | Trong `show_gui()` của màn |
| Log nhận thưởng | Server log, loại ra |
| `have_event` khi server báo event đã hết | Chỉ khi `is_available()` |
| Chép action của feature khác làm bắt buộc | Theo bảng loại action và log gốc của chính feature |
