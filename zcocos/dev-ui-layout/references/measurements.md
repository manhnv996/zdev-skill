# Số đo độ tin cậy của công cụ (bản Cocos2d-x JS + Cocos Studio)

Các số dưới đây đo trên file thật của repo BidaMobile; làm bản cho engine khác thì đo lại, không chép.

Số đo đầy đủ ở [references/format.md](references/format.md).

| Phép thử | Kết quả |
|---|---|
| Đọc → ghi lại, không sửa | 805/805 file UI của repo giống từng byte |
| Dựng lại từng file thật từ con số 0 (`rebuild_check.js`) | 942/945 node giống từng ký tự ở 6 feature gần đây; 459/462 ở 3 feature cũ hơn |
| Chạy lại 149 lần đổi ảnh thật trong lịch sử git (`replay_history.js`) | 123 file giống từng byte, 317/349 node bị đổi đúng từng ký tự, `UsedResources` 149/149 |
| `json → csd → json` trên mọi file UI của repo | 721/728 file ra đúng bản gốc từng byte |
| Publish: `csd → json` so với bản publish thật (`csd_check.js`, 522 cặp còn đồng bộ) | 512/522 file giống từng byte |
| Đồng bộ: `json → csd` đè lên file nguồn có sẵn, so với file nguồn thật | 511/522 file giống từng byte |
| Đăng ký lại 1.201 file vào 106 file project `.ccs` | 100/106 ra đúng file gốc |
| Mở project do công cụ dựng bằng Cocos Studio 3.10 thật (2026-11-20, 19 file) | mở không lỗi, bố cục và 4 mép 9-slice đúng; Publish không sửa gì: 18/19 file giống từng byte, file còn lại lệch 2 giá trị đúng nửa — quy tắc đã sửa theo số đo đó; sửa + lưu một node: Cocos Studio chỉ ghi lại đúng 3 dòng của node đó |

Phần chưa khớp: trường `Scale9*` của ảnh không bật 9-slice (trạng thái trình soạn, không ảnh hưởng lúc chạy), node chữ tự co cỡ theo nội dung, và neo có số lẻ dài hơn 4 chữ số.
Phần `.csd` chưa khớp đều là trạng thái chỉ một bên có (xem csd.md mục Số đo). Phần chưa kiểm bằng Cocos Studio thật: csd.md mục cuối.
Cocos Studio đổi phiên bản → chạy lại bài kiểm ở `handoff/cocos-studio-check.md` trên máy có Cocos Studio.
Chạy lại ba script đo (`rebuild_check.js`, `replay_history.js`, `csd_check.js`) sau mỗi lần đổi quy tắc tính; Cocos Studio đổi version → mục cuối của format.md.
