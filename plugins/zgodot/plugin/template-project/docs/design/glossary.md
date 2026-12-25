# Glossary

> Định nghĩa thuật ngữ riêng của project. User viết và maintain.  
> Đọc bởi: `zgodot:design` — để dùng đúng tên khi gen spec, tránh nhầm lẫn khái niệm.  
> Quan trọng nhất: tên server-side entity vs client-side entity, tên màn hình, tên flow.

## Game terms

| Thuật ngữ | Định nghĩa | Ghi chú |
|-----------|-----------|---------|
| [term] | [định nghĩa rõ ràng] | [alias hoặc lưu ý nếu có] |

<!-- Ví dụ:
| Room | Phòng chờ trước khi game bắt đầu | Server gọi là "room", client hiển thị là "Phòng chờ" |
| Stake | Mức cược để vào bàn | Có các tier: 1k, 5k, 10k, 50k |
| Quick Play | Matchmaking tự động — server tìm bàn phù hợp | Khác với Create Room (tự tạo) |
| Board | Bàn chơi game đang diễn ra | Sau khi vào room và game start |
-->

## UI screens

| Tên màn hình | Mô tả | File |
|-------------|-------|------|
| [SceneName] | [hiển thị gì] | `client/modules/{feature}/{scene}.tscn` |

<!-- Ví dụ:
| SceneLogin | Màn hình đăng nhập | client/modules/login/SceneLogin.tscn |
| SceneLobby | Hub chính — chọn mode, thấy info player | client/modules/lobby/SceneLobby.tscn |
| SceneRoomWaiting | Phòng chờ trước khi game start | client/modules/lobby/room_waiting/ |
-->

## Server entities vs client display

> Ghi lại những chỗ tên server và tên UI khác nhau — dễ gây nhầm khi spec.

| Server gọi là | Client hiển thị là | Ghi chú |
|--------------|-------------------|---------|
| [server_field] | [UI label] | |

## Abbreviations

| Viết tắt | Nghĩa đầy đủ |
|---------|-------------|
| | |

## Ghi chú thêm
<!-- Thuật ngữ domain riêng của game, lịch sử rename -->
