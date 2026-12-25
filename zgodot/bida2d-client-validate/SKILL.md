---
name: bida2d-client-validate
description: Use when checking the Godot client's outputs against a shared Bida2d feature contract; returns PASS or FAIL without fixing code or validating another plugin's implementation.
---

# Bida2d Godot client: validate

Áp dụng AGENTS và quyền đã có; không đọc lại khi ngữ cảnh còn đủ. Skill này là lớp lệnh ngoài, không thay luật các skill dev-godot-*.

## Validate — đối chiếu đầu ra

Nhận feature ID, contract/spec đã chốt và phạm vi/diff cần kiểm. Không bắt contract theo template cố định. Nếu ngữ cảnh đủ thì dùng trực tiếp; chỉ đọc thêm điều khoản và đầu ra cần đối chiếu. Kiểm phần client: cmd/field/ID, tên và mapping asset/GUI, API/hook, hành vi và bằng chứng runtime trong phạm vi được giao.

Chọn kiểm theo `../dev-godot-pipeline-feature/references/verification.md`: mặc định verification_profile=client_mock, user tạm hoãn readiness/test packet server thật/online E2E. Hai lớp này ghi NOT_RUN: user_deferred, không chặn PASS phạm vi client; không tự bật lại từ contract/quyền cũ. Chỉ khi user yêu cầu rõ kiểm online mới chạy readiness và flow đó. Full suite/Python/ảnh theo diff/rủi ro, không mặc định chạy tất cả; tái dùng log còn khớp code. Không sửa code/docs, commit hay tự tạo protocol/art; không validate thay server/art plugin. Thiếu bằng chứng client bắt buộc phải ghi rõ, không coi là đạt.

Output: feature_id, result PASS|FAIL, checks [{criterion, result, evidence}], layers {startup, mock_client, server_smoke, online_e2e}, findings, unverified và next_actions. Mỗi lớp PASS/FAIL/NOT_RUN/N/A kèm lý do. PASS tổng chỉ khi các lớp/điều khoản bắt buộc đã đạt; thiếu input/kiểm bắt buộc trả FAIL. Startup không chứng minh feature; mock không chứng minh online; PASS client không đồng nghĩa toàn pipeline Bida2d đạt.
