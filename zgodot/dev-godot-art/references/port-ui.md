# Port UI theo luồng đang dùng và chuẩn hóa tên

Port giữ hành vi và hình ảnh cần thiết để đạt goal, không bắt buộc một JSON Cocos thành một TSCN Godot. Converter chỉ sinh khung từ **layout đã được chọn**, không quyết định layout có cần port hay tên Godot phải là gì.

## 1. Xác định UI đang dùng trước khi convert

Đọc tại ref/SHA cố định của feature:

1. Từ entry point/module, lần theo hàm mở màn, controller/class UI, factory/registry, event/hook, rồi tới `syncAllChild`, `ccs.load` hay helper nạp resource. Tên class JS và tên file JSON có thể khác nhau; ghi cả hai, không suy ra đường dẫn từ tên class.
2. Theo cả đường nạp động: tên ghép chuỗi, config, market/mode, class kế thừa, slot tạo bằng code, layout con/ProjectNode và màn được hệ khác gọi. Không có literal tên JSON trong grep chưa chứng minh không dùng.
3. Phân loại `port`, `reuse` (scene/UI base đã đáp ứng), `skip` (code chết/comment hoặc không có đường dùng trong goal), `unresolved` (chưa đủ bằng chứng). Ghi nguồn code `file:dòng` và điều kiện. Điều kiện market/mode thuộc goal vẫn phải được phủ dù chưa mở ở lần chạy thử.
4. Với unresolved: tìm tiếp call chain/config; nếu nguồn thực thiếu thì ghi blocker đúng màn/task, không tự gán skip hoặc bịa usage. Node ẩn ban đầu nhưng được bật khi đổi state vẫn đang dùng.

Không convert cả folder chỉ vì có nhiều JSON. Không tách sprite, viết controller/mock/test cho layout skip. Chỉ skip khi có bằng chứng trong phạm vi goal; không bỏ hành vi live để giảm khối lượng. Không sửa/xóa nguồn legacy.

Có thể dùng lại scene, gộp layout tương đương hoặc tách component phù hợp Godot khi có lý do cụ thể và giữ đủ flow/state/điều kiện/hình ảnh; không biến đây thành refactor ngoài goal. Ghi quan hệ nguồn → đích nhiều/một rõ trong spec, kiểm mọi nhánh dùng chung.

## 2. Chuẩn hóa file, class và root Godot

Dùng cùng chuẩn tên UI với feature mới: mục 3 của `new-ui-split.md` áp dụng cho **cả port và new**.

- Tiền tố feature đứng trước: id 1–2 từ dùng đầy đủ; từ 3 từ dùng quy tắc viết tắt đã chốt (`streak_championship_event` → `sc_event`, class `SCEvent`). Kiểm trùng tên trong project.
- Hậu tố theo vai trò thật: `main_gui`, `reward_gui`, `guide_gui`, `layer_<role>`, `node_<role>_slot`, `lobby_icon`… Không giữ `gui_`/`Gui` đứng đầu hoặc tên template từ feature khác chỉ vì legacy đặt vậy.
- `.tscn` và `.gd` cùng stem; `class_name` và tên root scene cùng tên PascalCase có tiền tố feature tương ứng. Giữ acronym chuẩn (`SCEventMainGui`). Khi kế thừa class UI dùng chung, vẫn chuẩn hóa class/root của scene feature, không đổi class base của hệ khác.
- Ví dụ `id=lucky_wheel`, class JS `LegacyRewardDialog` nạp `guiReward.json`: đích `ui/lucky_wheel_reward_gui.tscn` + `.gd`, `class_name LuckyWheelRewardGui`, root `LuckyWheelRewardGui`. Hai tên Cocos khác nhau chỉ là cột nguồn, không làm chuẩn đặt tên Godot.
- Gui root `Control`/`BaseScreen`; Layer, Slot, LobbyIcon root `Control`, script `extends BaseView` (gốc cho cả nhóm này kế thừa `BaseScreen` để có tiếng bấm, hiệu ứng tối, dịch chữ). Converter mặc định tạo khung màn full rect: component phải sửa root/cỡ/anchor theo vai trò, không kế thừa BaseScreen chỉ vì tool sinh ra như vậy.

Tên node con mặc định giữ theo layout để so tọa độ/bind dễ; việc chuẩn hóa file/class/root không bắt buộc đổi mọi node. Node đổi loại hoặc tên sai vai trò cần sửa thì ghi mapping và cập nhật mọi bind. Không tự đổi protocol, key localize/tracking hay tên asset để khớp class mới.

## 3. Bảng spec bắt buộc

Trước code/art, ghi trong spec mục UI:

| Layout Cocos (ref/SHA) | Class/controller Cocos | Entry point/call chain và điều kiện (file:dòng) | Quyết định port/reuse/skip/unresolved | Scene/script Godot | Class/root Godot | Lý do/kiểm chứng |
|---|---|---|---|---|---|---|

Layout skip vẫn có dòng giải thích, không có task convert. Reuse ghi scene hiện có và cách kiểm. Layout không tìm được qua code cũng ghi là ứng viên đã khảo sát và kết luận có bằng chứng; không mặc định phải tạo file đích. Một layout nhiều controller/state thì đủ dòng hoặc danh sách nhánh để thấy coverage.

## 4. Convert và nối lại theo tên đã chốt

Với từng layout port, dùng chính class/root và đường dẫn đích từ bảng:

```sh
python -B tools/feature/layout_to_tscn.py <layout_nguồn.json> --name LuckyWheelRewardGui -o game/scripts/lucky_wheel/ui/lucky_wheel_reward_gui.tscn
```

Sửa khung theo bảng số, vai trò root và cảnh báo converter. Gắn `.gd`, khai class đúng tên. Cập nhật toàn bộ tham chiếu liên quan: load/preload, ext_resource/script path, instantiate, kiểu/constructor trong module/controller, registry, mock, test, launcher command và docs. Không tạo alias lớp cũ hoặc giữ scene chết chỉ để khớp một tên legacy; nếu API tương thích cần alias thì ghi lý do và test.

## 4a. Giữ hành vi runtime của widget Cocos

Converter chỉ dựng trạng thái tĩnh. Trước khi sửa tay scene và viết code đổi chữ, ảnh, vị trí, scale lúc chạy, đọc `cocos-widget-parity.md` (hàm gốc → quy tắc) và `godot-ui-rules.md` (cách làm, cách kiểm): anchor/pivot/scale, `reloadImageTexture` và 9-slice, font/theme qua Node2D, căn và xuống dòng, viền/bóng, thẻ `<color>`, xuống dòng bằng `\n`, cách kiểm (probe font, ảnh trạng thái sau đổi ảnh, test vị trí theo công thức JS).

## 5. Review và kiểm

- Mỗi flow UI live trong goal có đích port/reuse và test/ảnh phù hợp; không chấm coverage theo số JSON trong folder.
- Mỗi skip có bằng chứng, kiểm cả đường động/điều kiện. Chưa rõ không được đánh dấu coverage xong.
- File/class/root nhất quán, feature-first, không trùng; không còn tham chiếu runtime tới tên/path cũ. Giữ nguồn legacy trong comment/doc mapping là hợp lệ.
- Import, instantiate và mở từng scene port/reuse qua entry point thật (hoặc launcher khi goal chỉ dev); kiểm slot/layer, mọi nhánh/state dùng chung và đóng/mở/nút như gốc. So ảnh với layout nguồn tương ứng, không đòi ảnh hay test riêng cho UI chết đã skip.
