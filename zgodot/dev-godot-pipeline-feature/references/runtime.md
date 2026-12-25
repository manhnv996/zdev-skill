# Runtime Claude và Codex

## Discovery và gọi skill

- Nguồn chuẩn: `plugins/bida2d-godot-skill-client/skills/<name>/SKILL.md` trong repo.
- Đồng bộ từ repo root: `python -B tools/feature/sync_skills.py`; kiểm chỉ đọc: thêm `--check`. Không sửa hai bản sinh. Tool báo EXTRA thì đọc nội dung trước khi xử lý thủ công.
- Codex nhận `.agents/skills/`, gọi `$dev-godot-pipeline-feature` trong phiên mới. Claude nhận `.claude/skills/`, gọi `/dev-godot-pipeline-feature`. Plugin Claude đã cài: `/bida2d-godot-skill-client:dev-godot-pipeline-feature`; chọn một cách gọi, không chạy hai bản cùng task.
- Skill cùng bộ lấy từ skill root tuyệt đối đang đọc. Reference tương đối tính từ thư mục chứa SKILL.md. Task agent luôn nhận path thật tới skill/reference và repo, không phụ thuộc slash command hay namespace được kế thừa.
- Claude gọi công cụ `Agent`; Codex gọi `collaboration.spawn_agent` hoặc công cụ subagent phiên cung cấp. Đọc schema công cụ thực có và chờ kết quả bằng đúng runtime; không bịa tool. Không có subagent: làm phần độc lập và ghi thiếu independent review; không tự review rồi gọi là độc lập hoặc PASS.

## Ngữ cảnh và chi phí

**Chi phí agent đến từ cỡ context, không chỉ từ việc nó làm.** Mỗi lượt gọi tool gửi lại toàn bộ context của agent; agent mới còn nạp system prompt, CLAUDE/AGENTS, skill và brief; báo cáo cuối của agent dán vào context của bên gọi. Vì vậy:

- **Ít agent, ít lượt:** pipeline chỉ tạo agent cho review/chấm độc lập (mục "Agent" của `../SKILL.md`); phiên chính tự viết docs, code, sửa finding và report. Gộp nhiều lệnh shell vào một lượt; đọc đúng đoạn cần (`git show ... | sed -n a,bp`, grep) thay vì cả file; chỉ mở ảnh khi phải nhìn, mỗi ảnh tốn nhiều token.
- **Brief gọn:** đường dẫn tuyệt đối, đúng các mục phải làm hay phải kiểm, gói bằng chứng dạng bảng. Không dán lịch sử phiên, không yêu cầu đọc toàn bộ spec/design khi chỉ cần một mục.
- **Báo cáo gọn:** dặn agent trả kết quả ngắn (kết luận, file, lệnh, việc còn lại; vài chục dòng); chi tiết ghi vào file (`grade-*.md`, `dev-status.md`) để bên gọi đọc khi cần.
- **Không gọi tiếp agent đã xong:** reviewer/grader đã đọc nguồn thường có context vài trăm nghìn token, mỗi lượt gọi tiếp gửi lại toàn bộ. Cần kiểm thêm thì tạo agent mới với brief gọn (file kết quả vòng trước, diff, log, đúng các mục), hoặc phiên chính tự kiểm khi là finding máy móc.
- **Phiên ngắn, resume bằng phiên mới:** mỗi feature (hoặc mỗi phase của feature lớn) một phiên. Hết quota, hết việc hay context đã dài thì checkpoint đã có sẵn từ Task log; sang phiên mới với "tiếp <id>" thay vì gọi tiếp phiên cũ (sau vài giờ hết cache, gọi tiếp phiên cũ nạp lại cả transcript, đo được khoảng 20% quota phiên mới).
- **Model:** reviewer, grader dùng model mạnh. Không tách agent chỉ để dùng model rẻ hơn cho việc nhỏ (chép asset, chạy lệnh): chi phí nạp context agent mới lớn hơn phần tiết kiệm.

- Trước mỗi lượt đọc, xác định thông tin còn thiếu/đã đổi và nguồn nhỏ nhất trả lời được. Đã rõ từ ngữ cảnh/bằng chứng còn hiệu lực thì không đọc lại chỉ để tuân thủ một checklist. Không cần tạo nhật ký riêng cho từng lượt đọc; khi đụng invariant chưa chắc, vẫn mở nguồn cần thiết để tránh đoán.
- Phiên chính tự triển khai mọi task, không tạo implementer agent; chỉ delegate code khi user yêu cầu rõ. Có thể gộp protocol/config, runtime/payment, UI hoặc integration theo dependency thực.
- Reviewer/grader độc lập với người viết: tạo ngữ cảnh riêng cho vòng 1; vòng sau theo mục "Agent" của `../SKILL.md`.
- Agent đã đọc nguồn/skill thì chỉ đọc lại khi nội dung đổi hoặc có điểm chưa rõ. Brief truyền API, quyết định, file/mục spec và bằng chứng liên quan; không mặc định yêu cầu đọc toàn bộ spec/design/history. Reviewer vẫn tự đối chiếu nguồn cho claim cần kiểm, không lấy tóm tắt làm bằng chứng.
- `dev-status.md` là checkpoint trạng thái chuẩn: bảng Pipeline checkpoint, Task log (task, trạng thái, commit, kiểm), API/quyết định, file sở hữu. Resume theo mục "Task nhỏ, checkpoint từng task, resume rẻ" của `../SKILL.md`, không khảo sát lại từ đầu.
- Chỉ song song phần độc lập đã rõ hợp đồng và file sở hữu. Không mở agent phụ thuộc chỉ để đọc/chờ; không xuất script/scene dở vào lượt import/test của writer khác. Một lượt Godot import/runtime và một writer index tại một thời điểm.
- Khi chỉ chờ công cụ/agent, dùng session/event completion hoặc lượt chờ phù hợp; không liên tục gọi status/poll trong vòng vài giây. Không gửi lại cùng brief hoặc chạy lại lệnh lỗi nếu chưa có dữ kiện/cách xử lý mới.
- Kiểm phần bị ảnh hưởng theo `verification.md`; hồi quy rộng tại tích hợp/B-QA khi diff/rủi ro cần, không chạy mọi bộ theo mặc định. Log ghi lệnh, exit, code/commit/diff đã kiểm; orchestrator đọc log thay vì chạy lặp. Chỉ kiểm lại khi code liên quan đổi, log không chắc khớp hoặc có lỗi mới. Không giảm tiêu chí goal để tiết kiệm token.
- User đặt ngân sách hoặc yêu cầu dừng thì chốt checkpoint/phần chưa đạt theo giới hạn đó. Ghi chi phí/token nếu runtime có số đo; không tự suy tỷ lệ token từ thời gian chờ hoặc số agent.

## Preflight và shell

Python >=3.12, Git; runtime cần Godot 4.6.x, Pillow, numpy. Lệnh chạy ở repo root, bằng cùng Python. GDD `.docx` cần thêm `python-docx` khi trích nội dung/ảnh; chỉ cài khi bài cần.

```sh
python -B tools/feature/sync_skills.py --check
python -B tools/feature/preflight.py --mode new --phase docs
python -B tools/feature/preflight.py --mode port --phase runtime --client <repo> --client-ref <ref> --server <repo> --server-ref <ref> --godot <binary>
python -m pip install -r tools/feature/requirements.txt
```

Repo legacy: path user/checkpoint, rồi `BIDA_LEGACY_CLIENT`, `BIDA_LEGACY_SERVER`, hoặc `legacy/client`, `legacy/server_dev`. Truyền path vào brief. New có server thì truyền `--server` và `--server-ref`; không có không đòi legacy. Cố định SHA sau resolve ref. Preflight không tự cài/download/sửa nguồn. AI có thể cài dependency trong môi trường task khi quyền cho phép; sandbox/network cần approval thì dùng cơ chế approval. Thiếu Godot: tìm cấu hình/PATH trước, không quét ổ vô hạn.

PowerShell:
```powershell
$G = $env:GODOT  # hoặc đường dẫn binary đã xác minh qua --godot
& $G --headless --path game --import
& $G --headless --path game --script res://tests/features/run.gd -- --only=<id>
```

Bash:
```sh
G="$GODOT"
"$G" --headless --path game --import
```

Windows PowerShell `git show ... > file` có thể đổi encoding: xuất JSON qua Python `subprocess.run(..., stdout=file_mở_binary)` hoặc Git Bash để giữ byte. Copy art bằng `shutil.copyfile`/`Copy-Item`, so SHA256; không chạy vòng Bash `while`, `cp`, `cmp` bằng PowerShell. Đọc ảnh bằng tool ảnh thực có (`Read` trên Claude, `view_image` trên Codex), không suy từ tên ảnh.

Khi viết doc/code có tiếng Việt trên Windows, dùng apply_patch hoặc file/script UTF-8; PowerShell pipe here-string có Unicode vào Python có thể biến chữ thành `?` trước khi script chạy. Chỉ pipe khi đã cấu hình OutputEncoding UTF-8 và kiểm bytes đầu ra. Mở đọc lại file sau ghi, không chỉ kiểm diff/exit code để kết luận encoding đúng. Với git show, ghi stdout vào file mở binary qua subprocess để không đi qua chuyển mã shell.

## Hai phiên cùng làm và resume

Mặc định code ở checkout chính trên nhánh `port/<id>` hoặc `feature/<id>` (user chốt 2026-10-28, không worktree). Hai phiên Codex/Claude không cùng ghi một checkout: phiên thứ hai đợi phiên đang ghi kết thúc, hoặc user chỉ định checkout khác. Legacy chỉ đọc SHA cố định. Trước chuyển phiên, đợi writer kết thúc rồi ghi checkpoint; checkpoint không cấp quyền ghi đồng thời.

`dev-status.md` có `## Pipeline checkpoint`:

| Field | Phải ghi |
|---|---|
| source_mode, goal | port/new; phạm vi goal/phase |
| repo, branch, base_sha | checkout, nhánh `port/<id>` hoặc `feature/<id>` và commit trước pipeline |
| sources | GDD/mockup hoặc repo/ref/SHA client/server |
| skill_root, runtime | path/version bộ skill; Claude/Codex; shell |
| approved_scope | việc/file/hook được phép và nguồn chỉ dẫn, gồm client integration cần thiết suy từ goal user chạy thật; chỗ chưa có quyền |
| phase, task, next_task | task đang làm, dependency, hành động tiếp theo |
| last_verified_commit | commit đã qua kiểm gì; docs-only không phải runtime xanh |
| verification | lệnh, cwd, exit code, log/ảnh, phần chưa chạy và lý do |
| blockers | lỗi → task bị hoãn; phần độc lập còn làm được |
| uncommitted_files | file đang dở, thuộc task nào; không reset/xoá |

Resume theo mục "Task nhỏ, checkpoint từng task, resume rẻ" của `../SKILL.md`: phiên mới, chạy `python -B tools/feature/resume.py <id>` (checkpoint, Task log, git, thẻ task đang làm) rồi xem diff file dở. Dùng API/quyết định đã ghi; mở plan/spec đúng mục thẻ task dẫn. Không chắc verify thuộc code hiện tại thì chạy lại phần đó. Giữ quyền/quyết định đã cấp, không hỏi lại. Cập nhật Task log sau mỗi task và trước bàn giao/đổi runtime.
