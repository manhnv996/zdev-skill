# Chọn tracking và art từ đầu vào

Khi lập plan/Phase A hoặc resume có đầu vào mới, dùng prompt, contract, checkpoint và nguồn đã biết. Chỉ mở phần thiếu/đổi; không đọc lại cả spec hay quét repo. Ghi ngắn trong plan/checkpoint hiện có: tracking required/N/A/unresolved và art legacy/provided/partial/missing, kèm nguồn/path, task và dependency. Lệnh plan chỉ trả output; không tạo file trạng thái hoặc agent riêng cho bước này.

## Tracking

- Contract/user yêu cầu action/param: tự lập task và dùng dev-godot-tracking tại flow tương ứng. Thiếu định nghĩa thì ghi gap, không tự nhận đã có.
- Port: so đường live tại SHA đã chốt, gồm SYSTEM_LOG_CLIENT và wrapper tương đương. Có log live thì tự port, không đợi gọi skill. Không có log live và contract không bổ sung thì N/A có căn cứ; không tạo log chỉ để đủ checklist.
- Feature mới: tự dùng bảng action chuẩn của dev-godot-tracking cho flow thực có (info/event, icon, màn chính, popup, CTA), trừ contract chốt khác. Không có flow áp dụng thì N/A; không tạo UI chỉ để có log.
- Thay flow liên quan thì cập nhật tracking cùng nhóm việc. Chưa rõ call chain thì unresolved, không coi N/A hoặc xong. Không thêm vòng duyệt/agent riêng.

## Art

- Layout/resources legacy đã có và goal port: tự trace live/reuse/skip, dùng dev-godot-art theo nguồn cố định; không đòi giao lại art mới.
- Prompt/contract đã đưa folder art hoặc mapping asset→GUI: kiểm đúng path/đầu vào được chỉ định rồi dùng art-intake. Chưa có node tree thì làm phần split/tree cần thiết và ghép art trong cùng nhóm UI; không mặc định dừng ở graybox hoặc chờ phiên Phase 2 khác.
- Contract đã chốt art thay thế cho feature port thì ưu tiên bộ art đó, tái dùng mapping/flow/layout còn phù hợp; không tự ép sprite legacy hoặc tự quyết đổi style ngoài contract.
- Chỉ có GDD/mockup: split/tree và graybox khi phù hợp, ghi task ghép art chờ. Demo/mockup không tự được coi là đủ sprite tách; không bịa asset ID/mapping đã chốt.
- Art partial: ghép phần đủ, ghi asset/mapping thiếu và task bị chặn, làm tiếp phần độc lập. Không tự tạo art thay plugin art hoặc đổi contract chung.
- Art giao sau: resume task ghép art dựa trên mapping/UI hiện có, chỉ cập nhật phần bị ảnh hưởng; không làm lại Phase A/protocol/module nếu không đổi. Goal đòi UI hoàn chỉnh mà art thiếu thì chưa đạt dù graybox chạy được.
