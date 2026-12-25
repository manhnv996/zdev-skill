---
name: bida2d-client-plan
description: Use when planning the Godot client part of a shared Bida2d feature contract; read-only task listing, not implementation or server/art production.
---

# Bida2d Godot client: plan

Áp dụng AGENTS và quyền đã có; không đọc lại khi ngữ cảnh còn đủ. Skill này là lớp lệnh ngoài, không thay luật các skill dev-godot-*.

## Plan — chỉ đọc

Nhận feature ID và contract/spec được truyền vào hoặc đã chốt trong ngữ cảnh/checkpoint. Contract có thể chỉ là thống nhất cmd ID/field, asset ID/folder và mapping GUI; không đòi template cố định. Ngữ cảnh đủ thì lập plan ngay; chỉ đọc đúng phần còn thiếu/đã đổi, không dò toàn bộ repo.

Liệt kê phần client cần làm, dependency, file dự kiến sở hữu, tiêu chí kiểm và gap còn thiếu. Nếu feature đang dở thì chỉ liệt kê phần còn lại. Không tạo/sửa file, không gọi Phase A để sinh docs, không chạy test, không spawn agent chỉ để lập plan. Không biến thiếu contract thành protocol/asset tự đặt.

Theo `../dev-godot-pipeline-feature/references/input-routing.md`, nêu tracking required/N/A/unresolved và art legacy/provided/partial/missing cùng task/dependency. Art có sẵn không được mặc định chờ; tracking có yêu cầu/flow áp dụng phải tự đưa vào plan.

Output: feature_id, contract/ref đã dùng, tasks còn lại, owned_paths, dependencies/gaps, acceptance và verification_profile. Mặc định client_mock theo verification.md: test packet/server thật và online E2E được user tạm hoãn; không lập task readiness/probe/trận thật, chỉ bật lại khi user yêu cầu rõ. Acceptance vẫn đủ logic/UI/protocol và client integration đã được phép. Nếu có yêu cầu triển khai tiếp thì dùng implement.
