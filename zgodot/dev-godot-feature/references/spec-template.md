# Template spec: `docs/features/[<nhóm>/]<id>/spec/<id>-spec.md`

Spec là hợp đồng của Phase B: đủ để code không phải đoán. Thay mọi placeholder bằng dữ liệu thật. Port thì mỗi dòng có nguồn `C/` hoặc `S/` kèm dòng.

Ghi `source_mode: port | new` và nguồn ở đầu spec. New: nguồn là GDD/mockup và server thật nếu có; không đòi layout/class Cocos. Chưa có server thì ghi protocol đề xuất + cmd giả/mock và giới hạn online. UI mới theo `dev-godot-art/references/new-ui-split.md`: root Gui là BaseScreen, Layer/Slot/Icon là Control. Tên class/file mới theo rule viết tắt của skill art, không áp dụng máy móc prefix đầy đủ bên dưới. Danh sách file gồm phạm vi/hook user đã cho phép, reviewer/grader dùng cùng danh sách.

## Cây file chuẩn

```
game/scripts/[<nhóm>/]<id>/
  <id>_module.gd            <Prefix>Module extends BaseModule
  net/<id>_cmd.gd           <Prefix>Cmd: hằng cmd
  net/<id>_<gói>.gd         class gói nhận: static func read(r: PacketReader)
  data/config.json          (nếu có config, dev-godot-config)
  data/<id>_config.gd       <Prefix>Config extends BaseJSONConfig
  i18n/vi.json              key riêng tiền tố <id>_
  ui/<id>_<màn>.tscn + .gd  <Prefix><Màn> extends BaseScreen
  ui/<id>_<slot>.tscn + .gd slot, item lặp lại (sub-scene)
game/devmock/[<nhóm>/]<id>/          mock (dev-godot-mock)
game/tests/features/[<nhóm>/]<id>/   test_<id>.gd
```

Prefix module theo id (`hawk_eyes` → `HawkEyes`). UI có prefix chuẩn feature theo mục 6 và rule viết tắt của skill art; không bắt prefix/class UI trùng tên legacy.

```markdown
# <Tên hiển thị>: spec kỹ thuật

## 1. Cây file
Nhóm folder: `<event | offer | system | progression | guide | gốc>` (gate G0, `docs/tech/modules.md` mục "Nhóm folder"), lý do một
câu; mọi gốc cùng nhóm.
(cây thật, chỉ file sẽ có)

## 2. Protocol
| cmd | Tên gốc | Hướng | Thân (thứ tự, kiểu) | Handler / hàm gửi | Client gốc | Server gốc |
|---|---|---|---|---|---|---|

Gói của phần khác mà module nghe: ghi cùng bảng.

### Mã lỗi
#### cmd_receive_<tên>
| Mã (ErrorDefine) | Xử lý |
|---|---|
| SUCCESS | |
| EXPIRE_TIME | `GuiService.show_ok(Localization.text("globale_event_end_text"))`, ẩn màn và icon |
| (mã riêng) | |
| mặc định | `GuiService.show_ok(Localization.text("club_notify_err_normal") + " (%d)" % p.error)` |

Gửi gói người chơi phải chờ kết quả: `show_waiting` trước khi gửi, `hide_waiting` đầu handler. Gói tự tải hay đồng bộ nền thì không hiện màn chờ.

## 3. Data shape
Mỗi class gói và class dữ liệu: field, kiểu, nguồn, ý nghĩa.

## 4. Module
### State và signal
| Tên | Kiểu | Mặc định | Nguồn | Ý nghĩa |
### Hàm
| Hàm | Làm gì | Hàm gốc |
### Vòng đời
`on_init` (listen, đọc config) · `on_login` · `on_reset` (xoá state phiên) · `is_available` · `open`

## 5. Thời gian
"Bây giờ" = `NetworkService.server_time()`; -1 thì xử lý thế nào. Mốc kết thúc là mốc đóng.

## 6. UI
Port bắt buộc có bảng theo `dev-godot-art/references/port-ui.md` trước các màn:

| Layout Cocos (ref/SHA) | Class/controller Cocos | Entry point/config/điều kiện (file:dòng) | port/reuse/skip/unresolved | Scene/script Godot | Class/root Godot | Lý do/kiểm chứng |
|---|---|---|---|---|---|---|

**Vùng danh sách** (port: `cc.TableView`, `ccui.ListView`, `ccui.ScrollView` thêm con theo dữ liệu; mới: danh sách trong GDD/mockup) ghi widget Godot ở cột Class/root hoặc ghi chú: số dòng do server, config, dữ liệu quyết định thì `CellTableView` (`dev-godot-art/references/godot-ui-rules.md` mục 1, port đối chiếu bảng widget của `port-from-cocos.md`); `ScrollContainer`/Box dựng hết chỉ cho danh sách ngắn cố định, kèm lý do. Câu "Godot không có <widget>" phải kèm kết quả tìm trong `game/framework/`.

Chỉ UI live trong goal có task port/reuse; skip có bằng chứng, unresolved cần tra tiếp. Không bắt một JSON thành một TSCN. Tên UI port/new theo chuẩn feature-first/viết tắt của skill art: stem .gd/.tscn khớp class/root, không sao chép tên gui... hoặc class template lệch vai trò. Gui extends BaseScreen, Layer/Slot/Icon extends BaseView. Mỗi quan hệ gộp/tách/reuse phải phủ đủ state/flow.

### <màn> `ui/<id>_<màn>.tscn`
Layout gốc thực theo mapping: `C/res/content/<x>/<layout>.json`, không suy tên từ class. Gui: root Control, script BaseScreen; popup dùng show_disable + ActionGame.do_zoom_in. Layer/Slot/Icon: root/script Control, cỡ và vòng đời theo vai trò.

| Node (`%`) | Kiểu Godot | Node gốc | left, top, w, h (px Godot) | Sprite / chữ | Ghi chú |
|---|---|---|---|---|---|

| Nút | Handler | Làm gì |
|---|---|---|

### Sprite gốc
Frame cần tách (`tools/art/legacy/<id>.txt`).

## 7. Chữ
| Key | Chữ VI | Dùng ở | Riêng / dùng lại (vi.po) |

## 8. Mock `game/devmock/[<nhóm>/]<id>/`
| flowId | Nhóm | Làm gì |
| dataId | Màn mong đợi |
responses: cmd client gửi → flow.

## 9. Test `game/tests/features/[<nhóm>/]<id>/test_<id>.gd`
| Test | Kiểm gì |
Tối thiểu: parse từng gói, mở màn hiện đúng data, mỗi nút với thành công và từng mã lỗi, đăng xuất xoá state, đóng theo owner, đủ chữ.

## 10. Kiểm
Lệnh Agent Verify, danh sách ảnh chụp, User Verify.

## Quyết định của agent
| Gate | Chọn | Vì sao | Bằng chứng | Rủi ro |
```
