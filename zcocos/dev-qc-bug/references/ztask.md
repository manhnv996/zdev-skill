# ZTask: đọc bug list và ghi trả lời

Đọc bằng script `<skill>/scripts/ztask_bugs.py` (chỉ gửi GET; `<skill>` là thư mục skill đang đọc, ví dụ `.claude/skills/dev-qc-bug`). Ghi bằng MCP `ztask` (tool ghi có bước xác nhận của runtime). Không ghi bằng script, curl hay đường nào khác, trừ lệnh tải file mà chính tool `update_issue` trả về.

## Cài đặt (một lần mỗi máy)

- Token cá nhân (PAT): trang ZTask, Cài đặt, Tokens (`https://ztask.zingplay.com/account/tokens`). Token mang đúng quyền của người tạo; muốn ghi thì token phải có quyền ghi.
- MCP `ztask`:

  ```sh
  claude mcp add ztask --scope user --env ZTASK_PAT=<token> -- uv run https://ztask.zingplay.com/ztask-mcp.py
  ```

  `uv` chưa có: `python -m pip install --user uv`. `uv` không nằm trong PATH thì ghi đường dẫn đầy đủ tới `uv` trong lệnh trên. Codex: khai `[mcp_servers.ztask]` cùng command và `env.ZTASK_PAT` trong `~/.codex/config.toml`. Mở phiên mới để runtime nạp MCP.
- Script đọc token từ biến môi trường `ZTASK_PAT`, không có thì từ env của MCP `ztask` trong `~/.claude.json` hoặc `~/.codex/config.toml`.
- Token không vào repo, sổ, comment, log, brief cho agent. User tự chạy lệnh cài; không yêu cầu user dán token vào chat.
- Chưa có MCP: vẫn đọc và phân loại được bằng script. Các bước ghi dừng ở nháp trong sổ; báo user cài MCP.

## Đọc bằng script

```sh
python -B <skill>/scripts/ztask_bugs.py list    <nguồn> [--all]
python -B <skill>/scripts/ztask_bugs.py fetch   <nguồn> <KEY>... [--frames] [--fps 2]
python -B <skill>/scripts/ztask_bugs.py members <nguồn>
python -B <skill>/scripts/ztask_bugs.py frames  <video>... [--fps 2] [--at <giây>...]
python -B <skill>/scripts/test_ztask_bugs.py        # test của script, không gọi mạng
```

Chạy từ gốc repo. `<nguồn>` là link cycle (`https://ztask.zingplay.com/projects/BIDA/cycle/20/tasklist`) hoặc `BIDA/20`. Số sau `cycle/` là số thứ tự build (`sequenceId` của sprint), không phải id và không phải số trong tên nhánh.

| Lệnh | In ra | Dừng khi |
|---|---|---|
| `list` | Dòng `NGUỒN` (project, số cycle, tên và uuid sprint), dòng `NGƯỜI CHẠY` (chủ token), dòng `TỔNG` theo trạng thái, bảng issue chưa Done/Close: key, loại issue, trạng thái, ưu tiên, người báo, người nhận, giờ sửa, cột `Sổ`, uuid, tiêu đề. `--all` in cả issue đã Done/Close | Không có đúng một sprint mang số đó; server trả issue ngoài sprint |
| `fetch` | Với mỗi key: `.tmp/qc/<PROJECT>-cycle-<số>/<KEY>/issue.md` (mô tả, người nhận, comment) và `files/`. `--frames` tách video thành ảnh lưới `files/frames/<tên video>/sheet_NN.jpg` | Key không thuộc sprint của nguồn |
| `members` | Dòng `TOKEN ĐANG DÙNG CỦA` (comment và assign sẽ đăng dưới tên người này), rồi tài khoản, tên trên ZTask, user id, quyền trong project | |
| `frames` | Ảnh lưới cho video có sẵn trên máy. `--at 1.5 2.0` thì xuất khung nguyên cỡ `at_<giây>s.png` tại các giây đó, không dựng lại ảnh lưới | Thiếu ffmpeg |

- Cột `Loại` và `Người báo` để tách bug QC báo khỏi task công việc của dev nằm chung cycle.
- Cột `Sổ`: `mới` là bug chưa có trong `docs/qc/bugs/cycle-<số>.md` (file local, `docs/` không nằm trong git); `MỞ LẠI` là bug sổ ghi `Đã đăng` hoặc `Xong ở` mà trạng thái không còn Done/Close. Bug sổ ghi `Chờ ...` hay `Đã chuyển ...` có thêm số comment, comment mới nhất, và hai dấu: `CÓ TRẢ LỜI` khi comment mới nhất không phải của người chạy, `ĐỔI NGƯỜI NHẬN: a → b` khi bug không còn ở tài khoản ghi trong cột `Người nhận` của sổ.
- Mục `ĐÃ RA KHỎI DANH SÁCH VIỆC NHƯNG CẦN XEM LẠI` ở cuối: bug mình đã đăng, đang Done, có comment mới của người khác; và bug sổ ghi đang chờ người khác mà nay đã Done hoặc Close. Bug đã Close thì không được kiểm comment nữa.
- Cách xử lý từng dấu: mục "Theo dõi tiến độ" của `../SKILL.md`.
- Dòng `CÓ TRONG SỔ NHƯNG KHÔNG CÒN TRONG SPRINT`: QC đã chuyển bug sang build khác hoặc xoá. Báo user, không tự xử lý.
- Ảnh lưới: mỗi ảnh 9 khung, góc trái mỗi khung ghi giây. Mặc định 2 khung mỗi giây; cần xem chuyển động nhanh thì `--fps 5`. Mở ảnh lưới bằng tool ảnh, chỉ mở những ảnh cần.
- Ảnh lưới thu nhỏ khung hình nên chi tiết bé (dải thông báo, chấm đỏ, chữ nhỏ) có thể không thấy. Tìm giây cần xem trên ảnh lưới rồi xuất khung nguyên cỡ: `frames "<video>" --at <giây>`.
- Thiếu ffmpeg: `python -m pip install imageio-ffmpeg`. Không tách được video thì ghi rõ "chưa xem video" trong sổ và hỏi user; không suy nội dung từ tên file.
- Script gặp HTTP 401/403: token hết hạn hoặc thiếu quyền; báo user, không thử token khác.

## Đọc bằng MCP (chỉ khi không chạy được script)

Tên tool dưới đây là tên gốc; Claude thấy chúng với tiền tố `mcp__ztask__`.

| Chỗ dễ sai | Đúng |
|---|---|
| Truyền key (`BIDA`, `BIDA-885`) vào `projectId` hay `id` | Luôn truyền uuid. Key gây HTTP 400 "uuid is expected", dù mô tả tool ghi là nhận key. Ngoại lệ duy nhất: `get_project_by_key` |
| `get_project_by_key` để lấy uuid project | Phản hồi kèm icon base64 dài nên bị cắt. Lấy uuid project từ dòng `NGUỒN` hoặc đầu sổ |
| `search_issues` với `limit` lớn | Mỗi bug dài 4.000 đến 5.000 ký tự, MCP cắt phản hồi ở 40.000 ký tự. Dùng `limit` tối đa 5, lật trang bằng `offset` tới khi đủ `total` |
| `excludeStateGroups` để bỏ bug đã xong | Không có tác dụng qua MCP. Lọc bằng `stateGroup` từng giá trị (`UNSTARTED`, `STARTED`) hoặc tự lọc theo `state.name` |
| Coi `COMPLETED` là đã Close | Done và Close cùng group `COMPLETED`; phân biệt bằng `state.name` |
| `sprintId: "current"` | `list_sprints(projectId)` rồi lấy sprint có `sequenceId` bằng số cycle; kiểm `sprintId` của từng issue trả về |

File đính kèm: `list_attachments(ownerType: "issue", ownerId: <uuid>)`, rồi `download_attachment(id)`; file về thư mục tạm `ztask-attachments/<id>/`. Comment: `list_issue_comments(id: <uuid>)`.

## Ghi bằng MCP

Chỉ bốn việc, mỗi việc đúng một tool và đúng các tham số ghi ở đây:

| Việc | Tool | Tham số được dùng |
|---|---|---|
| Comment | `create_issue_comment` | `id`, `body`, `bodyHtml` |
| Chuyển Done | `list_issue_transitions`, rồi `run_issue_transition` | `id`, `transitionId` |
| Assign | `move_issue` | `id`, `assigneeId`. Không truyền `stateId` |
| Đính kèm handoff | `update_issue` | `id`, `attachments`. Không truyền field nào khác |

Không dùng: `bulk_update_issues`, `create_issue`, `delete_issue`, `update_sprint`, `close_sprint`, `create_sprint`, và mọi tool của wiki, service desk, personal task, assignment request.

Thứ tự cho một bug:

1. Lấy uuid từ cột uuid của bảng `list` vừa chạy. Không gõ lại bằng tay, không lấy từ trí nhớ hay từ phiên trước.
2. `create_issue_comment`: `body` là bản text đã duyệt; `bodyHtml` là cùng nội dung, chỉ dùng `<p>`, `<ul><li>`, `<b>`, `<code>`.
3. Đính kèm (nếu có): `update_issue(id, attachments: ["<tên file>"])` trả `attachmentUploads[].command` (lệnh `curl`, link dùng một lần, hết hạn sau 10 phút). Chạy lệnh đó từ thư mục chứa file.
4. Assign: user id lấy từ `ztask_bugs.py members`, khớp đúng tài khoản ghi trong `roles.md` cùng thư mục này. Tài khoản không có trong kết quả `members` thì không assign, hỏi user. `move_issue` thay toàn bộ người nhận hiện có; bug đang có người nhận khác thì nêu trong nháp ("đang assign A, đổi sang B") để user duyệt.
5. Chuyển Done: `list_issue_transitions(id)`, chọn transition có `name` là "Chuyển sang Done". Không chọn theo vị trí trong danh sách. Project chưa gán workflow nên mọi chuyển trạng thái đều được phép, kể cả Close: tool không chặn giúp.
6. Kiểm: `ztask_bugs.py list <nguồn> --all` thấy bug đúng trạng thái và người nhận; `fetch` thấy comment. Lệch thì dừng, báo user, không đăng tiếp bug khác.

Lần đăng đầu tiên của một cycle: chạy `members`, báo user dòng `TOKEN ĐANG DÙNG CỦA` (người đứng tên comment phải là vai trò `client` trong `roles.md`); rồi đăng một comment, nhờ user mở web xem hiển thị, sau đó mới đăng tiếp.

Comment đã đăng mà bước sau lỗi: không đăng lại comment. Ghi sổ "comment đã đăng, còn thiếu <bước>" rồi làm bước thiếu.
