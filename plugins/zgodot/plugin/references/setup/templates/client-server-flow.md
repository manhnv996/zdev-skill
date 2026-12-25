# Client/Server Flow
<!-- Template: client-server-flow — điền vào docs/designs/architecture.md ## Client/Server Flow -->

## Topology

<!-- Điền: connection type, server address, auth method -->
```
Client ──[TCP native / WebSocket Web]──▶ GameServer
                                             └── Auth: [session token / custom handshake]
```

Nếu nhiều servers:
```
Client ──▶ LobbyServer   (matchmaking, room management)
       └──▶ GameServer   (gameplay, real-time)
```

## Request/Response Lifecycle

```
[1] UI action (button press / user gesture)
      │
      ▼
[2] Service.some_action(params)             ← KHÔNG gọi network trực tiếp từ UI
      │  tạo packet, set fields
      ▼
[3] XxxSend.new() → fields → build()        ← serialize binary
      │
      ▼
[4] NetworkService.send_packet(pkt)         ← duy nhất 1 nơi write socket
      │
      ▼  [network round-trip]
      │
[5] NetworkService nhận raw bytes           ← route theo cmd_id
      │
      ▼
[6] XxxRecv.parse(cmd, err, buf)            ← deserialize typed fields
      │
      ▼
[7] Service._on_xxx_recv(pkt: XxxRecv)      ← handler đăng ký qua subscribe()
      │  pkt.is_ok() check
      ▼
[8] emit signal (success / error)           ← Service → scene lắng nghe
      │
      ▼
[9] UI._on_signal(...)                      ← update UI, navigate scene
```

## Subscribe Pattern (typed — preferred)

```gdscript
# Đăng ký trong _ready() hoặc khi scene active
func _ready() -> void:
    NetworkService.subscribe(CmdDefine.GET_USER_INFO, GetUserInfoRecv, _on_user_info)
    NetworkService.subscribe(CmdDefine.ROOM_JOINED, RoomJoinedRecv, _on_room_joined)

# Cleanup bắt buộc trong _exit_tree — tránh memory leak + stale handler
func _exit_tree() -> void:
    NetworkService.unsubscribe_all(self)

# Handler
func _on_user_info(pkt: GetUserInfoRecv) -> void:
    if not pkt.is_ok():
        Log.p("[LobbyService] GET_USER_INFO error: %d" % pkt.error_code)
        return
    player_info = pkt
    user_info_received.emit(pkt)
```

```gdscript
# SAI — legacy signal, chỉ dùng khi cmd chưa có typed recv class
NetworkService.packet_received.connect(_on_packet_received)
```

## Packet Classes

```gdscript
# SendPacket — client → server
class_name PlayCardSend
extends SendPacket

func _init() -> void:
    cmd_id = CmdDefine.PLAY_CARD

var cards: Array[int] = []

func build() -> PackedByteArray:
    var buf := PacketBuffer.new()
    buf.put_byte(cards.size())
    for c in cards:
        buf.put_int(c)
    return buf.get_data()
```

```gdscript
# RecvPacket — server → client
class_name DrawCardRecv
extends RecvPacket

func _init() -> void:
    cmd_id = CmdDefine.DRAW_CARD

var card_id: int = 0
var new_hand_size: int = 0

func parse(cmd: int, err: int, buf: PacketBuffer) -> void:
    super(cmd, err, buf)
    card_id = buf.get_int("card_id")
    new_hand_size = buf.get_int("new_hand_size")
```

## Auth Flow

<!-- Điền auth flow thực tế -->
```
Connect → Handshake (SYSTEM controller)
       → Login packet (EXTENSION controller)
       → Server trả session_token
       → Token lưu trong SessionStore / AppConfig
       → Mất kết nối → ReconnectService tự reconnect + gửi lại token
```

## Error Handling

```gdscript
# Pattern chuẩn — check pkt.is_ok() trước, emit signal sau
func _on_xxx_recv(pkt: XxxRecv) -> void:
    if not pkt.is_ok():
        xxx_failed.emit(pkt.error_code)
        return
    xxx_succeeded.emit(pkt)
```

Mỗi `error_code` xử lý riêng trong UI — không gộp chung:

```gdscript
# ĐÚNG — match từng case
match error_code:
    ErrorCode.NOT_ENOUGH_GOLD:
        ToastService.show(tr("ERROR_NOT_ENOUGH_GOLD"))
    ErrorCode.ROOM_IS_FULL:
        ToastService.show(tr("ERROR_ROOM_FULL"))
    _:
        ToastService.show(tr("ERROR_GENERIC").format({"code": error_code}))

# SAI — gộp hết vào 1 handler
```

## Timeout & Reconnect

<!-- Điền timeout policy và reconnect strategy -->
- Request timeout: [X] giây (`NetworkService.RECV_TIMEOUT`)
- Heartbeat ping: mỗi [N] giây (`NetworkService.PING_INTERVAL`)
- Reconnect: `ReconnectService` tự xử lý — không cần logic ở scene
- Khi reconnect thành công → `NetworkService.login_success` emit lại

## Packets có trong project

<!-- Điền CmdDefine và packet files thực tế -->
| CmdDefine | Send file | Recv file | Feature |
|-----------|-----------|-----------|---------|
| `GET_USER_INFO` | — | `user_info_recv.gd` | Lobby |
| `QUICK_PLAY_BY_MODE` | `quick_play_send.gd` | `quick_play_recv.gd` | Matchmaking |

## Ghi chú thêm
<!-- Controller IDs, compression, binary format details, v.v. -->
