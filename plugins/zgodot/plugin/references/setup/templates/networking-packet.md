# Network Conventions
<!-- Template: networking-packet — dùng khi project có *_send.gd / *_recv.gd pattern -->

## Packet classes

- Send packet: `class_name {Cmd}Send extends SendPacket` — ghi vào `{feature}/packets/{cmd}_send.gd`
- Recv packet: `class_name {Cmd}Recv extends RecvPacket` — ghi vào `{feature}/packets/{cmd}_recv.gd`
- `_init()` set `cmd_id = CmdDefine.{CMD}`
- Send: implement `build() -> PackedByteArray` dùng `PacketBuffer`
- Recv: implement `parse(cmd, err, buf)` — gọi `super()` trước, rồi đọc từng field

```gdscript
# ĐÚNG — send
class_name QuickPlayByModeSend
extends SendPacket

func _init() -> void:
    cmd_id = CmdDefine.LOBBY_QUICK_PLAY_BY_MODE

var mode: int = 0

func build() -> PackedByteArray:
    var buf := PacketBuffer.new()
    buf.put_byte(mode)
    return buf.get_data()

# ĐÚNG — recv
class_name QuickPlayByModeRecv
extends RecvPacket

func _init() -> void:
    cmd_id = CmdDefine.LOBBY_QUICK_PLAY_BY_MODE

var room_id: int = 0

func parse(cmd: int, err: int, buf: PacketBuffer) -> void:
    super(cmd, err, buf)
    room_id = buf.get_int("room_id")
```

## Gửi packet

```gdscript
# ĐÚNG
var pkt := QuickPlayByModeSend.new()
pkt.mode = mode_id
NetworkService.send_packet(pkt)

# SAI — không tạo packet object trực tiếp trong UI, không gọi socket trực tiếp
```

## Nhận packet — handler trong Service, không trong UI

```gdscript
# ĐÚNG — handler trong *Service autoload
func _on_quick_play_recv(pkt: QuickPlayByModeRecv) -> void:
    if pkt.error_code != ErrorCode.OK:
        quickplay_failed.emit(pkt.error_code)
        return
    room_joined.emit(pkt)

# SAI — xử lý packet trực tiếp trong scene
```

## Error codes

Mỗi error_code từ server phải được xử lý riêng — không gộp chung:

```gdscript
# ĐÚNG
match error_code:
    ErrorCode.NOT_ENOUGH_GOLD:
        _show_toast(tr("ERROR_NOT_ENOUGH_GOLD"))
    ErrorCode.ROOM_IS_FULL:
        _show_toast(tr("ERROR_ROOM_FULL"))
    _:
        _show_toast(tr("ERROR_GENERIC").format({"code": error_code}))

# SAI — gộp tất cả error vào 1 handler
```

## Ghi chú thêm
<!-- Bổ sung quy tắc networking riêng của project tại đây -->
