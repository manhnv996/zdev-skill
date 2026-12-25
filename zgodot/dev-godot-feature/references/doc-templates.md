# Template doc Phase A

Thay mọi placeholder bằng dữ liệu thật. Mục không áp dụng thì ghi "Không có" kèm lý do, không xoá mục. Doc viết tiếng Việt, thuật ngữ kỹ thuật giữ tiếng Anh.

## Design: `docs/features/[<nhóm>/]<id>/design/<id>-design.md`

```markdown
# <Tên hiển thị>: design

> Spec: `../spec/<id>-spec.md` · Status: `../dev-status.md`

## 0. Nguồn
Port: repo client, nhánh, commit đã đọc; repo server, nhánh. Feature mới: design doc của user.

## 1. Feature làm gì
Loại (event giới hạn thời gian / feature thường), mục đích, entry point, điều kiện hiện. Port: kèm `C/<file>:<dòng>`.

### Luồng màn hình
[Entry] → <Màn chính> → [hành động] → [kết quả] (sơ đồ chữ)

### Luồng gói
Ai gửi gì lúc nào, server trả gì, server có tự đẩy gói không.

## 2. Luật chi tiết
Từng luật, điều kiện, công thức, mốc thời gian (theo giờ server).

## 3. Phạm vi bản Godot
Làm gì trong lượt này, bỏ gì và vì sao (code gốc đã tắt, mode chưa có…).

## 4. Khác bản gốc có chủ ý
Mỗi dòng: khác gì, vì sao.

## 5. Phụ thuộc chưa có trong base
Mỗi dòng: hệ gốc (`C/<file>:<dòng>`), feature cần gì từ nó, cách xử lý tạm (đọc thẳng dữ liệu có sẵn / bỏ qua / chờ).

## 6. Hook chờ nối vào code cũ (G9)
Chỗ cần nối (icon lobby, HUD, bàn chơi…), API module đã có sẵn cho hook đó.

## 7. Đề xuất cho base (G8)
Thứ nên đưa vào `game/framework/`, đang tạm viết trong folder feature.

## 8. Edge case
Event hết giờ khi đang mở màn, mất mạng, server trả lỗi, chưa có giờ server, gói tới trước khi màn mở…

## 9. Tiêu chí nghiệm thu
- [ ] [máy] … (kiểm được bằng test hoặc ảnh chụp)
- [ ] [người] … (cảm giác UI, animation, thiết bị)

## 10. Rủi ro và chỗ chưa kiểm

## Chờ user
Gate rủi ro cao chưa chốt (G3x, G7, G8, G9): đề xuất và phương án an toàn đang dùng.

## Quyết định của agent
| Gate | Chọn | Vì sao | Bằng chứng | Rủi ro |
|---|---|---|---|---|
```

## Dev status: `docs/features/[<nhóm>/]<id>/dev-status.md`

Nguồn tiến độ duy nhất của feature. Chỉ liệt kê file có trong spec.

Pipeline chạy trên Claude hoặc Codex phải thêm checkpoint bên dưới. Quyền và nguồn đọc từ checkpoint phải đối chiếu Git/file thực trước resume; không hỏi lại quyền đã được cấp.

```markdown
# <Tên hiển thị>: dev status

> Spec: `spec/<id>-spec.md` · Plan: `plans/<date>-<id>-plan.md`

## Pipeline checkpoint

Resume: đọc bảng này, bảng Task log, `git log --oneline -5`, `git status --short` và thẻ task đang làm trong plan. Không đọc design/spec trừ mục thẻ task dẫn tới.

| Field | Giá trị |
|---|---|
| source_mode, goal | port/new; phạm vi goal |
| repo, branch, base_sha | checkout tuyệt đối, branch `port/<id>` hoặc `feature/<id>`, commit trước pipeline |
| sources | GDD/mockup hoặc repo/ref/SHA client/server |
| skill_root, runtime | đường dẫn/version skill, Claude/Codex, shell |
| approved_scope | quyền đã cấp, nguồn chỉ dẫn, file/hook; phần chưa có quyền |
| phase, task, next_task | phase/task hiện tại và bước tiếp theo |
| last_verified_commit | commit, các kiểm đã đạt; chưa có thì ghi chưa có |
| verification | lệnh/cwd/exit code/log/ảnh; chưa chạy + lý do |
| blockers | lỗi → task phụ thuộc bị hoãn |
| uncommitted_files | file đang dở và task sở hữu |

### Task log

Mỗi task một dòng, cập nhật trong cùng commit với code của task. Task 🔄 có file dở thì resume làm tiếp đúng task đó.

| Task | Trạng thái | Commit | Kiểm (lệnh → exit, log) |
|---|---|---|---|
| T1 Khung | ✅ | `<sha>` | runner `--only=<id>` → 0, `.local/tmp/<id>/t1.log` |
| T2 net | 🔄 | | |

## Tóm tắt
| File | Trạng thái | Ghi chú |
|---|---|---|
| `game/scripts/[<nhóm>/]<id>/<id>_module.gd` | ⬜ Todo | |

Ký hiệu: ⬜ Todo · 🔄 Đang làm · ✅ Xong · ❌ Chặn

## Chi tiết
### `<file>` ⬜
(điền khi làm: đã làm gì, còn gì, vấn đề)

## Known issues / gap
| ID | Mô tả | Mức | Trạng thái |
|---|---|---|---|

## Localization Keys
Bảng do `dev-godot-languagetool` ghi: phần key dùng lại (`N/A`) ở trên, key mới ở dưới.

## User Verify
Việc cần người kiểm (máy không kiểm được), cập nhật sau mỗi task.

## Quyết định của agent
(chế độ `auto`) Quyết định lúc làm Phase B, cùng cột với bảng ở design.
```

## Plan: `docs/features/[<nhóm>/]<id>/plans/<YYYY-MM-DD>-<id>-plan.md`

Task sinh từ spec, theo thứ tự ở mục Phase B của SKILL.md. Bỏ task không áp dụng.

Mỗi task là một thẻ tự đủ để phiên mới làm được mà không đọc lại cả design/spec: nguồn legacy (file:dòng tại SHA), mục spec cần đọc, file tạo/sửa, việc làm, lệnh verify, điều kiện xong. Một task = một commit, cỡ chừng một màn, một nhóm handler/gói hoặc dưới khoảng 8 file; task lớn hơn thì tách (UI mỗi màn một task, module tách nhận gói / gửi gói / hook).

```markdown
# <Tên hiển thị>: plan Phase B

> Design · Spec · Status (đường dẫn)

## Task 1: Khung
- Nguồn: `C/<Prefix>Module.js` (tên class) · Spec: mục 1 cây file
- File: `game/scripts/[<nhóm>/]<id>/`, `game/devmock/[<nhóm>/]<id>/`, `game/tests/features/[<nhóm>/]<id>/`
- [ ] `python -B tools/feature/new_feature.py <id> --title "<tên>"`
- [ ] Xoá phần mẫu không dùng, đổi tên theo spec
- Verify: runner `--only=<id>` xanh
- Xong khi: verify xanh, commit, dòng T1 trong Task log ✅

## Task 2: net
- [ ] `net/<id>_cmd.gd`, class gói theo bảng protocol
- Verify: test parse từng gói (thân dựng bằng `PacketWriter` theo đúng kiểu)

## Task 3: Module
## Task 4: Config (dev-godot-config)
## Task 5: Mock (dev-godot-mock)
## Task 6: UI <màn> (dev-godot-art), mỗi màn một task
- [ ] Dựng/sửa màn, so với nguồn ở ba bề
- [ ] Mục `shots.json` cho mọi trạng thái của màn (`capture` khi cần màn chủ, `gif` khi có hiệu ứng chuyển động); `screens.py <id> --only "<mục>" --fit --widths 1080,1440,1280`, mở xem
- Xong khi: test xanh, ảnh trạng thái của màn có trong gallery `docs/features/[<nhóm>/]<id>/screens/`, commit, dòng Task log ✅
## Task 7: Chữ (dev-godot-languagetool)
## Task 8: Tracking (dev-godot-tracking)
## Task 9: B-QA
- [ ] Đối chiếu tiêu chí goal/contract; chọn kiểm theo diff/rủi ro trong verification.md, tái dùng log khớp code; ảnh cho màn/trạng thái khác biệt hình ảnh, không nhân mọi bộ data
- [ ] Gallery: `screens.py <id> --fit --widths 1080,1440,1280` cả bộ, mở xem ảnh new/changed, `screens.py <id> --check` exit 0
```
