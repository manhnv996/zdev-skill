# Pattern code Godot cho feature mới

Bản đầy đủ chạy được: `game/scripts/event/sample_event/`. Đây là các mẫu hay dùng, tương ứng `reference-ui-patterns.md` của bản Cocos.

## Class gói nhận

```gdscript
class_name HawkEyesInfo
extends RefCounted
## Gói HawkEyesCmd.GET_INFO server trả (C/src/game/hawkeyes/cmd/HawkEyesReceivePacket.js:12-17,
## S/src/modules/user/cmd/ResponseHawkEyesInfo.java:21-24).

var last_time_active := 0
var expired_time := 0
var is_create := false
var length_rate := ""


static func read(r: PacketReader) -> HawkEyesInfo:
	var info := HawkEyesInfo.new()
	info.last_time_active = r.get_long()   # server putLong: double 8 byte
	info.expired_time = r.get_long()
	info.is_create = r.get_bool()
	info.length_rate = r.get_string()
	return info
```

## Module: nhận gói, gửi gói có màn chờ, báo lỗi

```gdscript
func on_init() -> void:
	listen(XxxCmd.CLAIM, cmd_receive_claim)


## Người chơi bấm và phải chờ kết quả: hiện màn chờ (SHOW_DISABLE_SCREEN gốc).
func send_claim(slot: int) -> void:
	GuiService.show_waiting()
	send(XxxCmd.CLAIM, PacketWriter.new().put_int(slot).bytes())


func cmd_receive_claim(p: BzPacket) -> void:
	GuiService.hide_waiting()
	match p.error:
		ErrorDefine.SUCCESS:
			var result := XxxClaimResult.read(p.reader())
			claimed.emit(result)
		ErrorDefine.EXPIRE_TIME:
			GuiService.show_ok(Localization.text("globale_event_end_text"), _close_all)
		_:
			GuiService.show_ok("%s (%d)" % [Localization.text("club_notify_err_normal"), p.error])
```

Gói tự tải hay đồng bộ nền (load info khi đăng nhập) thì không gọi `show_waiting`. Màn không đụng `BzPacket`: module phát signal, màn nghe signal.

## Popup

```gdscript
class_name XxxPopup
extends BaseScreen

@onready var _frame: PopupFrame = %Body
@onready var _claim: PopupButton = %Claim

var _module: XxxModule


func setup(module: XxxModule) -> XxxPopup:
	_module = module
	return self


func _ready() -> void:
	bind_button(_frame.close_button(), hide_gui)
	bind_button(_claim, _on_claim)
	_module.info_changed.connect(_on_info_changed)


func show_gui() -> void:
	show_disable()                       # BaseScreen.showDisable gốc, tối 50%
	super.show_gui()                     # gọi localize()
	ActionGame.do_zoom_in(_frame)        # ActionGame.doZoomIn gốc


func localize() -> void:
	_frame.title = Localization.text("xxx_title")
	_render()
```

Module mở popup đúng một instance (GUI gốc chỉ có một instance):

```gdscript
func open(owner_node: Node = null) -> void:
	if _popup == null or not is_instance_valid(_popup) or not _popup.is_running():
		_popup = (load(POPUP) as PackedScene).instantiate()
		GuiService.open(_popup.setup(self), owner_node)
	request_info()
```

## Đếm ngược theo giờ server

```gdscript
var _shown := -1


func _process(_delta: float) -> void:
	var now := NetworkService.server_time()
	if now < 0 or _module.end_time <= 0:
		return
	var left := maxi(0, (_module.end_time - now) / 1000)
	if left == _shown:
		return
	_shown = left
	_time.text = Utility.mil_to_remain_time_format_two_units_2s(left)
	if left == 0:
		_module.on_expired()
```

Ngày giờ hiện ra màn: `Utility.millis_to_date_time(ms)`, `Utility.mill_to_date_hour_minute(ms)`. Ngày cuối của event: `end_time - 1`.

## Danh sách, slot

Slot là sub-scene `ui/<id>_<slot>.tscn` (root Control, script riêng), có `set_info(data)` đặt lại mọi thứ phụ thuộc dữ liệu.

**Danh sách theo dữ liệu** (số dòng do server hay config quyết định: xếp hạng, bạn bè, lịch sử, thành viên) dùng `CellTableView` (`docs/framework/README.md` mục 4a). Bảng chỉ dựng slot đang chạm khung và dùng lại khi cuộn:

```gdscript
const SLOT := preload("res://scripts/[<nhóm>/]<id>/ui/<id>_slot.tscn")

var _items: Array[XxxItem] = []
var _list: CellTableView


func _ready() -> void:
	_list = CellTableView.new().setup(CellTableView.Direction.VERTICAL, SLOT_SIZE, _make_slot, _bind_slot)
	_list.size = _panel_list.size
	_panel_list.add_child(_list)


func _make_slot() -> Control:
	var slot := SLOT.instantiate() as XxxSlot
	slot.pressed.connect(_on_slot_pressed)
	return slot


func _bind_slot(cell: Control, index: int) -> void:
	(cell as XxxSlot).set_info(_items[index])


func _fill(items: Array[XxxItem]) -> void:
	_items = items
	_list.reload_data(_items.size())
```

Slot được dùng lại cho dòng khác: `set_info` phải tắt cả những thứ dòng trước đã bật (huy chương, nền dòng của mình, quà, effect), signal nối một lần trong `_make_slot` và slot phát kèm dữ liệu đang giữ, việc tải bất đồng bộ về muộn phải kiểm slot còn giữ đúng dữ liệu. Không giữ tham chiếu slot qua lần cuộn, hỏi `_list.cell_at(index)`.

**Danh sách ngắn, cố định** (vài ô tới khoảng 20 ô nhẹ, không effect) mới dựng hết trong `ScrollContainer` > `VBoxContainer` hoặc `GridContainer` có `%List`:

```gdscript
func _fill(items: Array[XxxItem]) -> void:
	for c in _list.get_children():
		c.queue_free()
	for item in items:
		var slot: XxxSlot = SLOT.instantiate()
		_list.add_child(slot)
		slot.set_info(item)
```

Nút trong slot: slot `extends BaseView`, tự `bind_button(_btn, ...)` rồi phát signal có kiểu cho màn chính. `btn.pressed.connect` trực tiếp làm mất tiếng bấm và hiệu ứng tối (lỗi 23 file, 2026-12-25).

Popup có nền riêng (không phải khung chung `PopupFrame`): root vẫn là `BaseScreen`, nền là `TextureRect` theo layout gốc, `show_gui()` gọi `show_disable()` rồi chạy đúng hiệu ứng mở của bản gốc bằng `Tween` (`ActionGame` chưa có hiệu ứng đó thì viết trong feature, ghi đề xuất G8). Nút màu chưa có trong `PopupButton` (`look`) thì dùng `TextureButton` với sprite gốc.

## Icon lobby

Lobby cũ chưa có chỗ gắn feature mới (gate G9). Module vẫn có `can_show_icon()` và `open()`. Icon dựng thành `.tscn` riêng, root là `Control` cỡ đúng icon, script `extends BaseView` (không phải `BaseScreen`: `BaseScreen` tự phủ cả màn). Hook gắn vào lobby ghi trong design mục "Hook chờ nối vào code cũ".

Xem và chụp icon khi chưa có hook: dev launcher `--scene=res://scripts/[<nhóm>/]<id>/ui/<id>_lobby_icon.tscn` (icon có `setup(module)` thì launcher gọi). Test kiểm logic hiện/ẩn của icon qua `can_show_icon()`, không cần chụp.

### Gắn host/icon qua LobbyHooks

`LobbyOnline._ready` gọi `LobbyHooks.attach(lobby)` khi lobby còn đang dựng con (`App.show_lobby_online` gắn LobbyOnline vào lobby rồi mới `add_child(lobby)`). Lúc đó `lobby.add_child(x)` bị Godot từ chối ("Parent node is busy setting up children"), node không vào cây, icon không hiện, còn host mồ côi bị rò. Feature runner và test dựng lobby xong mới attach nên không lộ lỗi.

- Handler chỉ nghe LobbyHooks: `lobby.add_child.call_deferred(host)` (mẫu `BattlePassCustomModule.attach_lobby`).
- Handler nghe cả ScreenHooks: bỏ qua khi `not screen.is_node_ready()`, `App._swap` gọi `ScreenHooks.screen_shown` ngay sau `add_child(lobby)` sẽ gắn lại (mẫu `OfferDynamicModule.attach_screen`).
- Kiểm bằng app thật (`--user=<id>` với server local, hoặc probe nạp `app.tscn` rồi `NetworkService.inject` gói info), đọc log tìm lỗi `add_child` và chụp lobby. Không chỉ dựa vào ảnh feature runner.
