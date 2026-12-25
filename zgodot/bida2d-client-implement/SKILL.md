---
name: bida2d-client-implement
description: Use when implementing or resuming the Godot client part of a shared Bida2d feature contract; not server development or changes to another plugin's outputs.
---

# Bida2d Godot client: implement

Áp dụng AGENTS và quyền đã có; không đọc lại khi ngữ cảnh còn đủ. Skill này là lớp lệnh ngoài, không thay luật các skill dev-godot-*.

## Implement — làm tiếp phần client

Nhận feature ID và contract/spec đã chốt từ ngữ cảnh/checkpoint hoặc path user/orchestrator đưa. Không đòi template contract cố định. Tái dùng API/quyết định/bằng chứng còn hiệu lực; chỉ đọc phần thiếu/đổi. Khi resume, kiểm repo/branch/diff và checkpoint trước, không khảo sát lại từ đầu.

Tiếp tục task có dependency đủ, theo dev-godot-pipeline-feature và chỉ mở skill con cần cho phần đang làm. Contract là input cho Phase A nếu cần docs; không viết lại những quyết định đã chốt. Mặc định giữ cùng implementer, không agent mới mỗi task.

Áp dụng input-routing của pipeline: tự gọi tracking khi required; art đã có thì ghép ở nhóm UI, chưa có thì ghi task chờ. Art giao sau chỉ resume phần ghép và kiểm liên quan, không làm lại docs/logic không đổi.

Chỉ ghi code/assets/docs/mock/test thuộc phần client và hook client đã được goal cho phép. Đầu ra server, contract chung hay nguồn art của plugin khác là input chỉ đọc; cần đổi thì báo dependency, không tự sửa. Thiếu cmd/field/art identity thì hoãn đường phụ thuộc, làm phần độc lập. Giữ quyền và giới hạn user đã đặt; không push/deploy/charge/sửa legacy.

Sau nhóm thay đổi, validate phần bị ảnh hưởng theo contract và verification_profile trước khi báo xong; tái dùng log khớp code, không full suite sau từng file. Mặc định client_mock, online user_deferred không chặn PASS client; không tự bật server readiness/packet thật. User hoãn kiểm client bắt buộc thì checkpoint ghi chưa kiểm, không PASS mục đó. Output: completed/remaining, changed_paths, verification_profile, validation evidence, next_task và blocker; cập nhật checkpoint theo pipeline.
