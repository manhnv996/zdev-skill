---
name: dev-godot-pipeline-feature
description: Use when asked to build or port a whole feature or event in the BidaMobile Godot client autonomously ("tự làm tới khi xong", "port event X sang Godot", "chạy pipeline"), or resume or grade that pipeline ("chấm <feature>", "tiếp từ CODE_READY") in Claude or Codex.
---

# dev-godot-pipeline-feature

AI tự quyết thay user trong phạm vi được giao: goal → docs → review → code → mock → art → chữ → tracking → grade → report. **Mọi skill con chạy `mode: auto`; không chờ user duyệt từng bước.** Chỉ `confirm-goal` hoặc yêu cầu interactive rõ ràng mới thêm điểm chờ.

**Điểm dừng `stop_after: docs | code | none`, mặc định `code` (user chốt 2026-10-28).** Trục này nói làm tới đâu, độc lập với `mode` (có chờ duyệt hay không); không gọi điểm dừng là auto/manual. Đọc từ prompt: "chỉ docs" → `docs`; "chạy hết", "tới khi xong", "chấm luôn" → `none`; không nói → `code`. Resume "chấm <id>" hoặc "tiếp từ CODE_READY" vào thẳng P3 từ checkpoint.

| `stop_after` | Chạy | Kết thúc |
|---|---|---|
| `docs` | P0, P1, P1-R | DOCS_READY |
| `code` | P0 → P2, rồi P4 bàn giao | CODE_READY |
| `none` | P0 → P4 | PASS / FAIL / … |

Áp dụng `AGENTS.md` ở repo làm việc đã có trong ngữ cảnh; chỉ mở khi chưa biết hoặc đã đổi. Nguồn chuẩn: `plugins/bida2d-godot-skill-client/skills/`; `.agents/skills/` và `.claude/skills/` là bản đồng bộ. Chỉ mở skill chuyên môn cần cho phần đang làm: `dev-godot-feature`, `-config`, `-mock`, `-art`, `-languagetool`, `-tracking`.

## Hợp đồng hoàn thành goal

**Mặc định kiểm `verification_profile: client_mock` theo quyết định user 2026-10-27.** Tạm tắt mọi test packet/server runtime, readiness và online E2E; vẫn đối chiếu source protocol và tự động grader độc lập. Chỉ bật `online` khi user yêu cầu rõ kiểm server/online thật, không suy từ goal "port hoàn chỉnh/chạy được" hoặc quyền cũ. Báo PASS theo phạm vi client, server/online `NOT_RUN: user_deferred`. Chi tiết và điều kiện nghiệm thu: `references/verification.md`; quyết định hoãn này ưu tiên các yêu cầu kiểm online cũ bên dưới.

User giao kết quả, AI chịu trách nhiệm triển khai → chạy → test → sửa → kiểm lại cho tới khi đạt kết quả đó. Tiến độ, code đã viết, test unit xanh, điểm grader hay report được tạo chưa đủ để tự nhận goal đã đạt.

- Chuyển goal thành tiêu chí nghiệm thu kiểm chứng được và môi trường chạy cụ thể. Giữ đủ yêu cầu; không tự hạ goal thành MVP, docs, graybox, mock hoặc dev launcher nếu user cần feature hoàn chỉnh/tích hợp thật.
- Với profile online được user bật lại, goal yêu cầu luồng lobby/server thật thì phải kiểm chính luồng đó. Hook/client integration cần thiết trong repo vẫn thuộc phạm vi goal: ghi file và kiểm hồi quy bằng mock khi profile client_mock, không hỏi lại chỉ vì file nằm ngoài folder feature. Không suy ra quyền sửa server legacy, push/deploy, giao dịch thật hoặc quyết định gameplay còn thiếu.
- Mock giúp phát triển và kiểm lỗi; không thay bằng chứng luồng thật khi goal đòi luồng thật. Goal chỉ offline/mock/docs thì hoàn tất đúng phạm vi đó, không mở rộng ngoài yêu cầu.
- Chỉ báo hoàn thành khi mọi tiêu chí bắt buộc của goal đã đạt, code được kiểm ở môi trường yêu cầu và output/report có bằng chứng cùng cách chạy lại. Grader PASS là một điều kiện kiểm chất lượng, không thay tiêu chí goal.
- Còn lỗi tự sửa được thì tiếp tục. Thiếu môi trường: tự tìm/cấu hình/cài công cụ trong quyền hiện có, rồi chạy lại; không dừng ngay ở preflight. Chỉ bàn giao chưa đạt khi user dừng/đặt giới hạn, hoặc có blocker thực sự cần thông tin/quyền/tài nguyên bên ngoài sau khi đã làm hết việc độc lập. Nêu rõ goal chưa đạt và việc cần để tiếp tục.

## Phạm vi và quyền

- Quyền và quyết định user đã cấp trong phiên hoặc checkpoint tiếp tục có hiệu lực. Ghi phạm vi được phép, nguồn chỉ dẫn và file/hook liên quan vào `dev-status.md`; không hỏi lại quyền đã có.
- Chưa được phép: giữ `dev_only = true`, không nối lobby/HUD/bàn chơi, không sửa base; ghi phương án an toàn và phần chờ tích hợp. Được phép cụ thể thì thực hiện, thêm file vào phạm vi review/grade. Không suy rộng một hook được phép thành quyền sửa mọi base.
- G3n thiếu số gameplay: không tự đặt thưởng/giá/mốc như số thật; dùng config tạm có nhãn, mock, ghi gap. G3x lệch protocol port: chặn đường net phụ thuộc, tiếp tục phần độc lập. Cmd giả 327xx chỉ dành cho feature mới chưa có protocol, không thay packet thật đang thiếu nguồn hoặc bị lệch.
- Không tự push/deploy; không checkout, sửa hay commit repo legacy. Không ghi secret vào doc/log.
- Blocker làm hoãn task phụ thuộc, không buộc hỏi user hoặc dừng toàn pipeline. Chỉ hỏi ngắn khi cần thông tin/quyền chưa có và hết việc độc lập có ích; vẫn ghi checkpoint/report trước khi kết thúc.

## Agent: chỉ cho review và chấm độc lập

**Phiên chính tự viết docs (Phase A), code (Phase B), sửa theo finding và ghi report.** Không tạo implementer agent, kể cả khi feature lớn: agent mới phải nạp lại AGENTS, skill và đọc lại nguồn mà phiên chính đã có, và mỗi lượt gọi tiếp gửi lại cả context của nó. Đo ở pipeline battle_pass_custom (2026-10-28): implementer Phase A khoảng 464k token, gọi tiếp để sửa docs khoảng 535k, Phase B khoảng 872k; gọi tiếp reviewer vòng 2 chỉ 6 tool call vẫn khoảng 304k.

| Agent | Khi nào | Cách |
|---|---|---|
| Reviewer docs | P1-R vòng 1 | Tạo mới theo `references/reviewer-brief.md` |
| Grader | P3 vòng 1 | Tạo mới theo `references/grader-rubric.md` |
| Reviewer/grader vòng sau | Chỉ khi sửa đụng protocol/luật/logic lớn, phản biện một finding, hoặc chốt PASS sau vòng FAIL có finding logic | Tạo agent mới, brief gồm file review/grade vòng trước, diff từ commit đã chấm và đúng các mục cần kiểm. Không gọi tiếp agent đã xong |

Finding máy móc (sửa doc, con số, thêm test, chỉnh vị trí có ảnh) thì phiên chính tự đối chiếu từng mục với diff và lệnh kiểm, ghi vào `review-<n>.md`/`grade-<n>.md`. Chỉ delegate phần code khi user yêu cầu rõ. Hết ngữ cảnh thì ghi checkpoint rồi tiếp từ checkpoint (compact hoặc phiên mới), không chuyển sang agent. Harness chặn subagent ghi file tên report, nên `report.md` luôn do phiên chính ghi.

## Task nhỏ, checkpoint từng task, resume rẻ

Hết quota giữa chừng thì phiên sau chỉ nên nạp checkpoint và task đang làm, không nạp lại cả quá trình.

- **Plan (A4):** mỗi task là thẻ tự đủ theo template plan (`dev-godot-feature/references/doc-templates.md`): nguồn file:dòng, mục spec, file, verify, điều kiện xong. Một task = một commit, cỡ một màn hoặc một nhóm handler. Không gộp nhiều task vào một commit lớn.
- **Vòng mỗi task ở P2:** đặt dòng task 🔄 trong Task log của `dev-status.md` → code → verify → commit code cùng dòng Task log ✅ (commit, lệnh, exit, log) → sang task kế. Bị ngắt giữa task thì file dở nằm trong working tree, task vẫn 🔄.
- **Resume ("tiếp <id>"):** mở phiên mới thay vì gọi tiếp phiên cũ: phiên cũ sau vài giờ hết cache, nạp lại cả transcript. Bước đầu là `python -B tools/feature/resume.py <id>`: một lệnh in bảng Pipeline checkpoint, Task log, git log/status và thẻ task 🔄 (hoặc task đầu còn `- [ ]`). Exit 1 kèm CẢNH BÁO thì bổ sung checkpoint/thẻ trước khi code. Sau đó chỉ xem thêm `git diff` của file dở. Mở design/spec/nguồn legacy đúng mục thẻ dẫn tới. Không đọc lại review/grade cũ, không chạy lại preflight đầy đủ khi môi trường không đổi (chỉ kiểm binary Godot còn đúng).
- Giữ bảng Pipeline checkpoint ngắn (khoảng 30 dòng); chi tiết lịch sử ghi bên dưới hoặc trong report. Việc phát sinh sau CODE_READY (bug user báo, sửa sau test) cũng thành thẻ task mới trong plan và dòng Task log, không chỉ nằm trong chat.

## P0: môi trường, nguồn và goal

1. Chọn `source_mode: port | new`. Port: cố định ref và SHA client/server. New: GDD + mockup, server có thì cố định ref/SHA; chưa có ghi protocol đề xuất, chỉ mock. Không tìm Cocos đáp án cho bài GDD-only.

   Port UI: đọc `dev-godot-art/references/port-ui.md` từ skill root; spec phải có trace UI live và mapping tên chuẩn trước convert. Không ép 1 JSON = 1 scene hay giữ tên GUI/class lệch chuẩn.
2. Đọc `references/runtime.md`: repo, skill root tuyệt đối, shell, agent, preflight và resume. Mặc định code ở checkout chính trên nhánh `port/<id>` (port) hoặc `feature/<id>` (mới) tạo từ nhánh đang checkout (user chốt 2026-10-28), không tạo worktree trong `.local/tmp/wt/`; giữ nguyên file dirty có sẵn của user, không stage. `.local/tmp/<id>/` chỉ chứa snapshot nguồn legacy và log.
3. Chạy preflight `--phase docs` với mode/repo/ref được chọn. Trước P2 chạy `--phase runtime`. Chưa đủ runtime thì làm docs/review độc lập, không nhận đã kiểm runtime.
4. Ghi base SHA (`git rev-parse HEAD`), trạng thái ban đầu (`git status --short`), quyền đã cấp và phạm vi file vào checkpoint. Không gộp thay đổi có sẵn của user vào commit pipeline.
5. Design mục 9: `[máy]` có test/ảnh chứng minh, `[người]` có hướng dẫn kiểm. Port so code/layout cố định; new so luật/mockup GDD. Mặc định làm tiếp; `confirm-goal` thì chờ duyệt một lần.
6. Theo `references/input-routing.md`, xác định tracking/art từ prompt/contract/nguồn đã biết: tracking required/N/A/unresolved; art legacy/provided/partial/missing. Đưa task và dependency vào plan. Art đã có thì dùng ở nhóm UI, không chờ giao lại; tracking áp dụng thì tự gọi skill. Resume chỉ xét đầu vào mới/phần đổi.

## P1 và P1-R: docs và review

- Gọi `dev-godot-feature` Phase A, `mode: auto`. Reviewer ngữ cảnh mới theo `references/reviewer-brief.md`, nhận `source_mode`, nguồn và quyền đã có. Người viết không tự review docs của mình.
- Phiên chính sửa theo finding rồi tự đối chiếu từng mục (diff, nguồn file:dòng reviewer đã dẫn), ghi `review-<n>.md`. Chỉ tạo reviewer mới theo bảng mục "Agent". Sau hai vòng sửa vẫn còn lỗi chặn: kiểm lại nguyên nhân/nguồn, không chỉ lặp cùng cách sửa. Ghi lỗi → task phụ thuộc; **không code task phụ thuộc spec/protocol đang sai**. Tiếp tục giải quyết lỗi và làm task độc lập có hợp đồng đã review. Số vòng không phải lý do kết thúc goal; chỉ chuyển P4 chưa đạt khi có blocker thực theo hợp đồng trên.
- `stop_after: docs` thì P4 sau P1-R, ghi DOCS_READY khi review đạt; không chạy grader code hay tự bắt đầu Phase B.

## P2: code theo nhóm liên quan

Phiên chính code tuần tự theo plan, từng task theo vòng ở mục "Task nhỏ, checkpoint từng task, resume rẻ"; task là đơn vị công việc và commit, không phải lý do tạo agent (mục "Agent"). Theo chính sách đọc, kiểm và chi phí tại `references/runtime.md`.

**Gallery UI trong lúc dev:** task dựng/sửa màn (kể cả chỗ cắm vào màn tính năng khác) chỉ ✅ khi mọi trạng thái của màn đó đã có ảnh (hiệu ứng chuyển động: GIF) trong `docs/features/[<nhóm>/]<id>/screens/` qua `shots.json` + `python -B tools/feature/screens.py <id> --only "<mục>"`, ảnh đã mở xem, cùng commit với task (`dev-godot-mock` mục "Ảnh màn hình"). User soát UI ở đó trong lúc dev, không đợi B-QA.

Sau nhóm task: xem diff/commit, working tree và log kiểm thực. Test chọn bằng `python -B tools/feature/test_affected.py` (`references/verification.md` mục "Chọn test theo file đổi"): mức gần sau mỗi lượt sửa, mức đủ khi xong nhóm. Không chạy lại cùng runner nếu log đã khớp code hiện tại; chạy lại khi code đổi, kết quả không rõ hoặc có lỗi mới. Bị chặn thì làm phần độc lập; task phụ thuộc chưa tick.

## P3: grade

`stop_after: code` thì bỏ P3: sang P4 ghi CODE_READY, kèm gói bằng chứng cho grader trong `dev-status.md` (mục "Tiết kiệm token" của `references/grader-rubric.md`), không tạo grader. Phiên "chấm <id>" sau đó đọc checkpoint và gói này, kiểm lại log còn khớp HEAD rồi chấm.

- Grader ngữ cảnh mới theo `references/grader-rubric.md`: B1–B8 rồi điểm 100; `source_mode` quyết định nguồn đối chiếu. Không lỗi chặn và ≥90 mới PASS.
- Brief grader kèm gói bằng chứng; grader ghi grade dần; chia việc các vòng chấm và gọi tiếp hay tạo grader mới theo mục "Tiết kiệm token" của `references/grader-rubric.md`. Reviewer docs làm tương tự với `review-<vòng>.md`.
- Vòng sau theo bảng mục "Agent": finding máy móc thì phiên chính tự kiểm và ghi bằng chứng; cần grader thì tạo mới với brief gọn, không gọi tiếp grader cũ. Sau ba vòng chưa đạt, xem lại nguyên nhân và cách tiếp cận rồi tiếp tục; số vòng không phải lý do dừng goal. Không lặp thao tác thất bại khi không có giả thuyết/bằng chứng mới. Chưa kiểm được thì ghi chưa kiểm, không test pass.
- Sửa runtime/code sau grade cuối phải chạy lại kiểm bị ảnh hưởng và grade lại. Chỉ sửa câu chữ báo cáo thì kiểm diff, không cần chạy game lại.

## P4: report và checkpoint

Mọi đường kết thúc đều cập nhật checkpoint và `report.md` theo `references/report-template.md`: PASS, FAIL, BLOCKED, PARTIAL, CODE_READY hoặc DOCS_READY. Ghi task tiếp theo, lỗi, lệnh đã/chưa chạy, ảnh thực có và quyền có sẵn để runtime khác tiếp tục.

**Tin bàn giao cho user:** phần review UI đặt trước: đường dẫn gallery `screens.md`, ảnh/GIF mới hoặc đổi, điểm cần nhìn; sau đó mới tới cách test logic bằng mock (panel, flow, dataId), kết quả kiểm và việc tiếp theo (`dev-godot-feature` B-QA bước 4a).

**Cổng gallery trước CODE_READY/PASS** (feature có màn): `python -B tools/feature/screens.py <id> --check` exit 0 (mọi mục của `shots.json` có ảnh/GIF; mục `blocked` có lý do và nằm trong User Verify), không còn dòng "có thể cũ" chưa chụp lại, và report có mục "Review nhanh UI" dẫn tới `docs/features/[<nhóm>/]<id>/screens/screens.md`. Chưa đạt thì chưa ghi CODE_READY: chụp bổ sung (mục `capture` cho màn chủ) rồi kiểm lại.

Thiếu ngữ cảnh thì lưu checkpoint và tiếp tục từ checkpoint (compact hoặc phiên mới); không tự coi đó là hoàn thành hoặc yêu cầu user giao lại goal. Report giữa chừng chỉ là tiến độ. Cuối pipeline phải ghi rõ `goal_met: true | false`; chỉ true khi từng tiêu chí bắt buộc có bằng chứng đạt. FAIL/BLOCKED/PARTIAL không kết thúc trách nhiệm xử lý phần còn tự làm được.

Commit review/grade/report bằng file cụ thể. **Commit chỉ docs/checkpoint**: kiểm diff, link và Git; ghi runtime chưa kiểm nếu thiếu tool, không cần giả vờ game xanh. **Commit code**: kiểm liên quan bên dưới phải đạt; code chưa verify giữ uncommitted, ghi danh sách và `last_verified_commit`, không reset/xoá để quay về commit xanh.

Pipeline chỉ hoàn thành khi `report.md` đã commit và phạm vi goal đạt. CODE_READY và DOCS_READY là kết thúc đúng điểm dừng user chọn, `goal_met: false` tới khi chấm đạt. Report PARTIAL/BLOCKED là bàn giao việc dở, không phải hoàn thành feature. Thiếu quyền commit thì để artifact và báo rõ.

## Verify code

Áp dụng `references/verification.md`: mặc định client_mock; chỉ profile online được user bật mới có readiness check. Không chạy toàn bộ danh sách dưới theo mặc định. Chọn kiểm theo diff/rủi ro, tái dùng log khớp code; test Godot lấy theo lệnh `test_affected.py` in ra; trước build QC chạy `--base <commit build QC trước> --level build` (mức đủ từ build trước; cả bộ, tức ba dòng Godot dưới, chỉ khi file cấu hình toàn cục đổi), còn trước merge sang nhánh chung chạy `--into <nhánh đích> --level merge`: nhánh đích không có commit mới từ chỗ tách nhánh thì không chạy thêm (cây sau merge giống hệt nhánh đã kiểm ở mức đủ), có commit mới thì merge rồi chạy mức đủ của phần nhánh mang vào trên cây sau merge; mốc merge không chạy cả bộ. Mức đủ chỉ lấy test của nơi dùng có nhắc tên khai báo vừa thêm, bỏ, đổi; file `.po` chỉ kéo `test_i18n` và test của file dùng key đổi (user 2026-12-15). PowerShell gọi binary bằng `& $G`; Bash dùng `"$G"`.

```sh
"$G" --headless --path game --import
python -B tools/feature/test_affected.py [--base <base_sha>] [--level du]
"$G" --headless --path game --script res://tests/features/run.gd
"$G" --headless --path game -- --selftest
"$G" --headless --path game --script res://tests/test_i18n.gd
python -B -m unittest discover -s tools/feature -p "test_*.py"
git status --short
```

Ảnh chỉ cho màn/bố cục và trạng thái khác biệt hình ảnh cần chứng minh; không nhân mọi data/flow. Python tools chỉ khi tool/đầu ra liên quan bị ảnh hưởng. Report tách startup, mock/client, server smoke và online E2E; preflight READY không thay bằng chứng các lớp này.
