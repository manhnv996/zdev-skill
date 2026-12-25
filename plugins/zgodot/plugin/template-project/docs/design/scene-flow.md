# Scene Flow

> Mô tả luồng chuyển cảnh toàn project — user viết và maintain.  
> Đọc bởi: `zgodot:design` — để hiểu context khi gen flow cho từng feature, tránh gen sai navigation.  
> Không cần mô tả chi tiết mỗi feature — chỉ cần đủ để thấy bức tranh tổng.

## Scene map

```
[SceneLogin]
    │ login success
    ▼
[SceneLobby]  ←──────────────────────────────┐
    │ quick play / choose mode               │
    ▼                                        │
[SceneRoomWaiting]                           │
    │ game start                             │
    ▼                                        │
[SceneGame / SceneBoard]                     │
    │ game end / leave                       │
    └────────────────────────────────────────┘

[SceneLogin]
    │ logout từ bất kỳ màn hình
    ◄── clear history + replace
```

<!-- Vẽ thêm scene theo project thực tế:
- Dùng ASCII arrow → cho chuyển scene bình thường (go_to, có history)
- Dùng ◄── cho replace (không có history)
- Ghi trigger text trên mũi tên
- Popup/overlay (không thay scene): ghi tên trong ngoặc đơn kề màn hình chứa
  Ví dụ: [SceneLobby] → (SceneChooseMode popup) → quick play → [SceneRoomWaiting]
-->

## Navigation rules

| Từ | Đến | Kiểu | Trigger |
|----|-----|------|---------|
| SceneLogin | SceneLobby | `go_to` | login success |
| SceneLobby | SceneRoomWaiting | `go_to` | quick play / room join |
| SceneRoomWaiting | SceneLobby | `go_to` | leave room |
| * | SceneLogin | `replace` + clear_history | logout |

<!-- Thêm dòng theo project. Kiểu: go_to (có back) hoặc replace (không back) -->

## Persistent overlays

> UI layer luôn hiển thị trên cùng, không phụ thuộc scene.

| Overlay | Hiện khi | Tắt khi |
|---------|---------|---------|
| Toast notification | `ToastService.show_toast()` | auto 3s |
| Reconnect dialog | network disconnect | reconnect success / user dismiss |

<!-- Thêm overlay theo project -->

## Ghi chú thêm
<!-- Edge cases navigation, deep link, push notification handling -->
