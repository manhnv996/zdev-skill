# Grader: chấm feature bằng bằng chứng

Agent ngữ cảnh mới theo `runtime.md`, không sửa code. Chỉ ghi `docs/features/[<nhóm>/]<id>/grade-<vòng>.md`. Brief gồm path tuyệt đối repo, AGENTS, rubric này, docs, skill root; source_mode, nguồn cố định, base_sha, approved_scope và phạm vi goal. Không lấy `.claude/skills` làm path mặc định.

Grader chỉ chấm vòng 1; vòng sau theo mục "Agent" của `../SKILL.md`: phiên chính tự kiểm finding máy móc, cần grader thì tạo mới với brief gọn. Không gọi tiếp grader đã xong. Không chạy lại game/test chỉ để lặp bằng chứng còn khớp code.

Đọc `verification_profile` theo `verification.md`: mặc định `client_mock`, grader vẫn độc lập và tự chạy. Server smoke/online E2E `NOT_RUN: user_deferred` không phải lỗi chặn, không trừ điểm, không tự bật probe/server để chấm. B2 vẫn đối chiếu protocol với source server cố định, kiểm encode/decode bằng fixture/mock; "so server thật" trong rubric không yêu cầu runtime ở profile này. B4 xét tiêu chí client còn hiệu lực sau khi user hoãn test online; chưa hoàn thiện UI/logic/client integration vẫn FAIL. PASS và goal_met chỉ nhận cho phạm vi ghi rõ, không chứng nhận online/provider thật.

## Tiết kiệm token

- **Gói bằng chứng trong brief:** orchestrator đưa base_sha, HEAD, `git diff --stat`, bảng kiểm đã chạy (lệnh, cwd, exit, đường dẫn log, commit lúc chạy), danh sách ảnh (data/flow, commit), thư mục nguồn đã trích kèm SHA, các điểm rủi ro đã biết. Grader tin log khi commit của log là HEAD hoặc file liên quan không đổi từ đó; chỉ chạy lại phần thiếu hoặc lệch, và một lượt runner `--only=<id>` ở HEAD làm mẫu kiểm chéo. Không chạy lại full suite hay chụp lại ảnh khi bằng chứng còn khớp.
- **Thứ tự rẻ trước:** B5, B6 (git, grep) → B1 (đọc log, một lượt runner) → B2, B3 (chỉ mở file nguồn của cmd đang so, dùng nguồn đã trích) → B4 → B8 (probe đúng điểm rủi ro) → B7 (chỉ ảnh của layout/state đổi) → điểm.
- **Ghi dần:** tạo `grade-<vòng>.md` khung B1–B8 ngay khi bắt đầu, xong mục nào ghi mục đó (kết quả, bằng chứng). File dở là checkpoint.
- **Vòng 1:** grader độc lập chấm toàn feature (bên viết code không tự chấm).
- **Vòng 2 trở đi, chia theo finding:**
  - Finding máy móc (đã có test mới, sửa doc, sửa con số, chỉnh vị trí đã có ảnh): orchestrator tự chạy lệnh và ghi bằng chứng (lệnh, exit, log, commit) vào `grade-<vòng>.md`, không tạo agent.
  - Sửa đụng logic, đổi lớn, và kết luận PASS cuối: grader kiểm, chỉ các mục bị ảnh hưởng.
- **Không gọi tiếp grader:** mỗi lượt gọi tiếp gửi lại cả context của nó (đo được khoảng 300k token cho 6 tool call). Cần grader vòng sau thì tạo mới, brief gồm `grade-<vòng trước>.md`, diff từ commit đã chấm, log mới và đúng các mục cần kiểm; grader mới giữ nguyên mục còn khớp, không đọc lại toàn feature. Agent treo giữa vòng thì tạo mới với "tiếp từ grade-<vòng>.md".
- **Báo cáo:** grader trả kết luận, điểm và "Cần sửa" trong vài chục dòng; chi tiết nằm trong `grade-<vòng>.md`.

## Lỗi chặn

Có lỗi chặn là FAIL; thiếu môi trường hoặc nguồn bắt buộc là BLOCKED/chưa kiểm, không PASS. Chỉ chấm điểm khi mọi mục áp dụng đã kiểm đủ. Mục không áp dụng phải có lý do và bằng chứng thay thế.

| ID | Kiểm |
|---|---|
| B1 | Áp dụng verification.md: đủ kiểm theo goal/contract và diff/rủi ro, có lý do cho N/A; ghi lệnh/cwd/exit/code đã kiểm. Không bắt selftest/Python/full suite khi ngoài ảnh hưởng; thiếu kiểm bắt buộc không tính xanh. Tách startup, mock/client, server smoke, online E2E |
| B2 | Port: từng cmd so id/field/thứ tự/kiểu với client và server tại SHA đã ghi. New có server: so server thật; chưa có: so protocol đề xuất đã review và mock, cmd không trùng, dev_only, không tuyên bố nối server thật |
| B3 | Mỗi cmd nhận có handler; mỗi mã lỗi trong spec có nhánh và test; mới từ GDD phải phủ từng flow/state |
| B4 | Từng tiêu chí [máy] trong design có test hoặc ảnh được đọc chứng minh; chưa đạt phải nêu rõ, không đánh dấu xong vì đã viết code |
| B5 | So `git diff --name-only <base_sha>` (gồm staged/unstaged), `git status --short` để kiểm cả file untracked. File của feature nằm trong folder `[<nhóm>/]<id>` đúng nhóm của design (gate G0) ở mọi gốc. Phạm vi mặc định của feature cộng đúng approved_scope; không gộp thay đổi user có sẵn. Hook UI/dev/mock đã được phép có thể làm khi chưa có server. Gỡ dev_only/gửi packet online thật cần cả quyền cụ thể và protocol thật đã đối chiếu; hook mock không cấp quyền bật online |
| B6 | Kiểm giờ máy, chữ hardcode, API cũ trong code và mock feature: dùng rg hoặc công cụ shell tương ứng. Giờ từ NetworkService; chữ từ Localization; đọc match để phân biệt comment/test với runtime |
| B7 | Màn/bố cục và trạng thái khác biệt hình ảnh bắt buộc có ảnh ở thư mục ảnh màn hình `docs/features/[<nhóm>/]<id>/screens/` (gitignore, cùng máy; mục lục `game/tests/features/[<nhóm>/]<id>/shots.json`, chụp lại bằng `tools/feature/screens.py`), grader mở so nguồn tại ref cố định. Feature làm trước khi có thư mục này có thể còn ảnh ở `game/tests/screens/`. Có thể tái dùng ảnh cùng layout/state, không nhân mọi data/flow; case không đổi hình kiểm bằng assertion phù hợp. Kiểm mapping feature-first và nhánh live; không đòi ảnh UI skip có bằng chứng. New so mockup/GDD theo goal; có art của `gui-art-gen` thì so với `_preview_<state>.png` của folder GUI và `texts` (font, cỡ, màu) trong `gui_manifest.json`: thiếu thành phần, panel khác màu hoặc sai font so với art là lỗi chặn, kể cả khi đã ghi gap. Đo bằng `dev-godot-art/scripts/art_check.py` ở ba bề trên ảnh trạng thái `recompose.state`: mỗi ảnh có dòng `ART OK`; dòng `ART <ảnh>: #<i> <asset>: …` là lỗi chặn; `--skip` cần lý do có nguồn (design, user); `ART CHƯA KIỂM` là chưa kiểm, không phải đạt. Kiểm theo mục 4 của `dev-godot-art/references/godot-ui-rules.md`: `tools/feature/font_probe.gd` trên scene của feature (0 sai), `feature_runner --fit` ở ba bề 1080, 1280, 1440 (mỗi ảnh có dòng `FEATURERUNNER FIT OK`, không dòng lỗi `FEATURERUNNER FIT <ảnh>:`; thiếu dòng OK là chưa kiểm vì runner chưa có `--fit`, không phải đạt; `fit_ignore` phải có lý do; exit code của runner không dùng làm bằng chứng), ảnh trạng thái sau đổi ảnh/chữ, test vị trí, `tools/feature/stretch_probe.py` trên scene của feature (dòng `STRETCH NINE` và ảnh méo thấy trên ảnh chụp là lỗi chặn; dòng `STRETCH RECT` không có lý do ghi lại là lỗi), `tools/feature/label_grow_probe.py` (dòng `LABEL GROW` là lỗi), `tools/feature/list_probe.py` (dòng `LIST DATA`, `LIST PORT` là lỗi chặn; `# list-ok:` phải có lý do đúng: danh sách ngắn cố định; port thêm `--cocos-repo/--cocos-ref/--cocos-path` ở SHA nguồn); port đối chiếu thêm `cocos-widget-parity.md`. Ảnh chỉ ở một bề không đủ cho B7. `tools/feature/screens.py <id> --check` phải exit 0 (thiếu ảnh của mục không `blocked` là lỗi chặn); hiệu ứng chuyển động mà design/nguồn mô tả bằng đường đi, thời gian, số lượng có GIF (mục `gif`), grader mở khung đầu, giữa, cuối |
| B8 | Thử edge case design mục 8 và API công khai bằng test/probe tạm: hết giờ, mở/đóng lặp, gói tới trước UI, reset, lỗi. Bug tái hiện được (kẹt màn, chặn chạm, crash, sai số) là lỗi chặn, ghi cách tái hiện |

## Điểm

| Mục | Điểm | Tiêu chí |
|---|---|---|
| Bám nguồn yêu cầu | 30 | Port bám hành vi/layout gốc; new bám luật/mockup GDD và giả định đã review |
| Đúng và xử lý lỗi | 25 | Edge case, hết giờ, mất mạng, thứ tự nhận gói |
| Test | 20 | Gói, mã lỗi, data mock, reset phiên, đóng theo owner, chữ |
| Code | 15 | Typed, quy ước framework, ít trùng lặp, nguồn số gameplay |
| Docs | 10 | Status/checkpoint đúng diff, quyết định và quyền rõ, gap trung thực |

PASS: không lỗi chặn, không kiểm bắt buộc nào bị bỏ qua và ≥90/100. Chỉ docs thì dùng reviewer, không chấm code. New chưa có server có thể PASS phạm vi offline/mock được giao, nhưng report phải ghi chưa kiểm tương thích server/tích hợp thật. Gap ngoài phạm vi được hoãn không biến thành PASS cho toàn bộ tích hợp.

Đối chiếu goal và các thay đổi nghiệm thu user đã chốt với phạm vi đang chấm: tự thu nhỏ implementation thành docs/MVP vẫn là B4. Chỉ profile online được user bật mới bắt bằng chứng lobby/server thật; profile client_mock kiểm client integration qua mock, giữ phần online user_deferred. Grader không được dùng điểm ≥90 để bỏ qua tiêu chí client bắt buộc còn thiếu; ghi goal_met=false và phần cần hoàn thiện.

## Output

Ghi source_mode/nguồn/approved_scope, bảng B1–B8 `PASS | FAIL | BLOCKED | N/A + lý do`, lệnh/log/ảnh đã đọc, điểm khi đủ điều kiện, kết luận và `Cần sửa` có file:dòng, bằng chứng, task phụ thuộc. Không sửa code để kết quả tự xanh. Orchestrator sửa code thì gửi diff cho grader kiểm lại phần bị ảnh hưởng trước khi nhận kết quả cuối.
