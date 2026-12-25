---
name: bida2d-client-status
description: Use when reporting the current Godot client feature progress and handoff from existing context, checkpoint and Git; read-only, no tests or resumed implementation.
---

# Bida2d Godot client: status

Áp dụng AGENTS và quyền đã có; không đọc lại khi ngữ cảnh còn đủ. Skill này là lớp lệnh ngoài, không thay luật các skill dev-godot-*.

## Status — chỉ báo trạng thái

Nhận feature ID. Dùng ngữ cảnh/checkpoint hiện có; đọc Git và đúng phần trạng thái còn thiếu/đã đổi khi cần xác nhận branch/commit/diff. Không đọc lại toàn bộ spec/contract, không chạy test/import, không sửa file hay tự tiếp tục implementation.

Output: feature_id, repo/branch/HEAD nếu biết, phase, code_done/code_remaining, validation_passed/failed/unverified (tách khỏi code), contract/ref, changed_or_uncommitted_paths, blockers, next_action. Nếu dữ kiện chỉ từ checkpoint cũ thì ghi chưa đối chiếu Git, không mô tả là trạng thái live. Phạm vi chỉ plugin client; không suy ra server/art hoặc goal toàn pipeline đã hoàn tất.
