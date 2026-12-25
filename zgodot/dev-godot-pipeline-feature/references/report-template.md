# Report và bàn giao

Ghi `docs/features/[<nhóm>/]<id>/report.md`, cập nhật checkpoint trong dev-status, commit docs riêng theo P4; trả tóm tắt cuối. Report phải đủ để người/AI mới biết cách chạy và tiếp tục.

```markdown
# <Tên>: báo cáo pipeline

## 1. Kết quả
Trạng thái: PASS / FAIL / BLOCKED / PARTIAL / CODE_READY / DOCS_READY.
goal_met: true/false; goal nguyên bản và từng tiêu chí bắt buộc đã/chưa đạt.
source_mode: port/new; phạm vi goal: docs, offline/mock hay tích hợp thật.
verification_profile: client_mock (mặc định) / online (user yêu cầu rõ); nguồn quyết định và phần online user hoãn.
Điểm grader hoặc chưa chấm + lý do; số vòng; base SHA, commit code cuối và last_verified_commit (ghi kiểm gì).
Đã làm: số màn/gói/config/data/test có thật, file chính. Chưa xong: task và dependency cụ thể.

## 2. Cách chạy và kiểm
Lệnh đầy đủ theo shell và checkout, binary/Python thực đã dùng.
Mỗi lệnh đã chạy: exit code, kết quả, path log. Chưa chạy: lý do, prerequisite thiếu.
Tách lớp startup, mock/client, server_smoke, online_e2e: PASS/FAIL/NOT_RUN/N/A và lớp nào bắt buộc theo goal/contract. Readiness server chỉ xác nhận prerequisite, không nhận thay online E2E; thiếu kiểm bắt buộc giữ goal_met=false.
Profile client_mock: server_smoke/online_e2e = NOT_RUN: user_deferred, không chặn PASS/goal_met phạm vi client; ghi rõ chưa xác minh runtime server/provider, không trình bày như online đã đạt.
Ảnh thực có: path, nguồn đối chiếu, trạng thái; ghi ảnh nào đã được mở đọc.

**Review nhanh UI:** đường dẫn gallery `docs/features/[<nhóm>/]<id>/screens/screens.md` (ảnh mọi trạng thái màn, GIF hiệu ứng), kết quả
`screens.py <id> --check` (số mục có ảnh / tổng, mục `blocked` và lý do), lệnh chụp lại. Đặt mục này trước bảng tiêu chí để user soát UI
trước khi test.

## 3. Tiêu chí nghiệm thu
| Tiêu chí | máy/người | đạt/chưa đạt/chưa kiểm | Bằng chứng hoặc cách kiểm |
|---|---|---|---|

## 4. Quyết định và phạm vi
AI đã tự quyết gì, dựa vào nguồn nào. Quyền user đã cấp và file/hook áp dụng: giữ để phiên sau không hỏi lại.
Chờ tích hợp/quyết định còn thiếu: phương án an toàn, task bị chặn. Không biến mọi gap thành câu hỏi bắt user duyệt.

## 5. Gap, rủi ro và tiếp tục
Thiếu nguồn/tool/art/server, mock tạm, khác bản gốc/GDD, lỗi còn lại.
Runtime/checkout/branch/skill version; path checkpoint; uncommitted_files và task sở hữu; lệnh resume `python -B tools/feature/resume.py <id>`.
Task tiếp theo và lệnh kiểm cụ thể; việc độc lập còn làm được; không reset code đang dở.
```

PASS chỉ trong phạm vi goal được giao; thiếu runtime không ghi commit game xanh. PARTIAL/BLOCKED là bàn giao chưa xong; DOCS_READY chỉ xác nhận Phase A đã qua reviewer. CODE_READY xác nhận code xong và kiểm của implementer đạt, chưa chấm độc lập; ghi cách chạy, ảnh, kiểm đã chạy, gap và lệnh tiếp tục "chấm <id>". Khi môi trường thiếu vẫn ghi/commit report docs được, không giả kết quả code.

Report hoàn thành chỉ khi goal_met=true và toàn bộ tiêu chí bắt buộc trong verification_profile user đã chốt có bằng chứng đạt. Grader PASS trên mock không chứng nhận runtime online; online user_deferred không chặn hoàn thành client_mock. Còn việc client tự làm được thì report chỉ là tiến độ và pipeline tiếp tục; số vòng/ngữ cảnh không phải lý do dừng. Nếu phải bàn giao chưa đạt, ghi blocker thực, các cách đã thử và thông tin/quyền/tài nguyên bên ngoài cần thêm.
