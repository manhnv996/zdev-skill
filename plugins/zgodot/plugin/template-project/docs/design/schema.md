# Data Schema

> Mô tả các data model dùng chung toàn project — user viết và maintain.  
> Đọc bởi: `zgodot:design` — để gen `data.yaml` nhất quán, không tạo duplicate model.  
> Chỉ ghi model dùng ở 2+ feature. Model riêng của 1 feature để trong `specs/{feature}/design/`.

## Shared data models

### [ModelName]

> Nguồn: [server packet / local config / v.v.]  
> Dùng ở: [feature A, feature B, ...]

```gdscript
# GDScript class hoặc typed Dictionary
class_name ModelName

var id: int = 0
var name: String = ""
# ...
```

| Field | Type | Mô tả | Nullable |
|-------|------|-------|---------|
| id | int | Server-assigned ID | No |
| name | String | Display name | No |

<!-- Ví dụ model phổ biến:

### PlayerInfo
> Nguồn: GET_USER_INFO recv packet  
> Dùng ở: lobby, leaderboard, profile

| Field | Type | Mô tả |
|-------|------|-------|
| uid | int | User ID từ server |
| display_name | String | Tên hiển thị |
| gold | int | Số coin hiện tại |
| avatar | String | URL hoặc asset key |

### StakeLevel
> Nguồn: local config (SceneChooseMode.STAKES)  
> Dùng ở: lobby/choose_mode, lobby/room_waiting

| Field | Type | Mô tả |
|-------|------|-------|
| id | int | Stake tier ID gửi lên server |
| min | int | Số gold tối thiểu để vào |
| label | String | Hiển thị UI |

-->

## Server error codes

> Error codes dùng chung — định nghĩa trong `ErrorCode` class.  
> Feature-specific error codes ghi trong `specs/{feature}/design/protocol.yaml`.

| Code | Tên | Ý nghĩa | Client action |
|------|-----|---------|--------------|
| 0 | OK | Thành công | Xử lý bình thường |
| [code] | [ErrorCode.NAME] | [Ý nghĩa] | [Action UI] |

<!-- Ví dụ:
| 1001 | NOT_ENOUGH_GOLD | Không đủ gold | Hiện toast tr("ERROR_NOT_ENOUGH_GOLD") |
| 1002 | ROOM_IS_FULL | Phòng đã đủ người | Hiện toast, back về lobby |
| 9999 | UNKNOWN | Lỗi không xác định | Hiện toast generic + error code |
-->

## Autoload data ownership

> Mỗi dữ liệu chỉ được own bởi 1 autoload — tránh duplicate state.

| Data | Owner | Signal khi thay đổi |
|------|-------|-------------------|
| player_info | LobbyService | `user_info_received(info: GetUserInfoRecv)` |
| session_key | SessionStore | — |

<!-- Thêm ownership mapping khi thêm autoload mới -->

## Ghi chú thêm
<!-- Deprecated models, migration notes, data versioning -->
