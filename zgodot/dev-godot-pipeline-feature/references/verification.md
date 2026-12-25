# Chính sách kiểm theo phạm vi và rủi ro

## Phạm vi nghiệm thu

**Mặc định tạm thời theo user 2026-10-27: `verification_profile: client_mock`.** Kiểm startup khi bị ảnh hưởng và mock/client (logic, UI/input, packet encode/decode qua handler thật, lỗi, thứ tự packet, hết hạn và reset). Không tự chạy server readiness, kết nối/login/probe packet thật, tạo account/eligibility fixture, trận robot hoặc giao dịch/provider thật. Đọc source client/server tại SHA cố định để đối chiếu protocol vẫn giữ; đây là kiểm tĩnh, không phải test server runtime.

Chỉ chuyển sang `verification_profile: online` khi user yêu cầu rõ **kiểm online/server thật**. Câu "port hoàn chỉnh", "đảm bảo chạy được" hoặc contract cũ có online không tự bật lại kiểm đã tắt; ghi phần online được user hoãn vào checkpoint, không hỏi lại mỗi feature. Quyền chạy online từng cấp ở task/phiên trước không tự kích hoạt lại sau quyết định tạm tắt này. Khi user bật lại, dùng readiness/smoke có giới hạn ở dưới và chỉ kiểm flow được giao.

Ở profile `client_mock`, `server_smoke` và `online_e2e` ghi `NOT_RUN: user_deferred`, không ghi PASS/N/A cho kiểm chưa chạy. Không trừ điểm hay giữ `goal_met=false` chỉ vì hai lớp được hoãn. Client vẫn phải hoàn chỉnh theo phạm vi triển khai: nối hook/UI dùng chung đã được phép, giữ protocol thật và hành vi nguồn; không biến mock thành code production giả hay tự thu tính năng thành demo. Có thể `PASS`/`goal_met:true` **trong phạm vi client_mock**, luôn ghi rõ chưa xác minh tương thích runtime server/provider thật. Grader độc lập vẫn chạy tự động, dùng bằng chứng client và đối chiếu nguồn; không tự bật online để chấm.

Lấy phạm vi từ goal/contract đã chốt: docs, startup, mock/client, server_smoke, online_e2e. Không mặc định mỗi feature cần mua/thưởng thật hoặc online end-to-end; cũng không hạ goal chạy thật thành mock. Nếu chưa rõ, suy từ yêu cầu đã có và ghi giả định còn thiếu, chỉ hỏi khi ảnh hưởng nghiệm thu không thể xác định.

Dev mock là đường kiểm chính khi phát triển: đi qua handler/service thật của client để kiểm parser, state/UI, lỗi, hết hạn, reset/owner và thứ tự packet. Payment sandbox chỉ kiểm intent/provider lifecycle, không chứng minh giao dịch hay reward từ server thật. Mock không thay kiểm tương thích hoặc online mà goal bắt buộc.

## Chọn kiểm

| Thay đổi | Kiểm phù hợp |
|---|---|
| Chỉ docs/skill | Diff, link/metadata/sync liên quan; không chạy Godot |
| Parser/config/module | Test hành vi/branch bị ảnh hưởng; dùng fixture có nguồn, không tạo test chỉ lặp implementation |
| Mock/chữ | Mock contract hoặc i18n liên quan; không chụp mọi dataId |
| UI/asset | Import khi cần cache/asset mới; kiểm input/lifecycle và ảnh màn có thay đổi đáng kể ở ba bề canvas 1080, 1280, 1440 với `feature_runner --fit` (dev-godot-art bước 6); có art `gui-art-gen` thì thêm `art_check.py` (dòng `ART OK` mỗi ảnh). Sửa theo góp ý chơi thử: tái hiện ở cỡ cửa sổ người chơi báo trước khi sửa |
| Hook/shared framework/net | Mức đủ khi xong nhóm việc; mốc merge theo `--level merge`, trước build QC theo `--level build`; không cả bộ trừ khi file cấu hình toàn cục đổi (mục "Chọn test theo file đổi") |
| Gameplay/physics hoặc startup | Selftest/hồi quy tương ứng; startup smoke không chứng minh popup hay flow feature |
| Tools/converter/art inventory | Python test của tool/đầu ra liên quan; discover cả bộ khi thay đổi chung hoặc chưa khoanh được ảnh hưởng |

Tái dùng log còn khớp code; chỉ chạy phần thiếu/đổi. Ảnh chụp cả bộ trong một lần mở (`--shots`, `docs/framework/README.md` mục 8; cảnh ngoài feature_runner qua `capture_run.gd --case=<a>,<b>`), không mở game lại cho từng ảnh. Test các module bị đổi gom vào một lần chạy (`run.gd -- --only=<a>,<b>`); test lúc đỏ lúc xanh dùng `--repeat=<n>` trong một lần mở. Mỗi lần mở Godot tốn khoảng 30 giây trên máy dev. Ảnh chọn theo màn/bố cục và trạng thái khác biệt hình ảnh (empty/full/error/selection nếu làm đổi layout); không nhân mọi màn × mọi data/flow. Các case chỉ khác số/protocol/lifecycle kiểm bằng assertion phù hợp. Mở đọc ảnh và đối chiếu nguồn; đủ tiêu chí bắt buộc, không giảm coverage bằng cách bỏ case rủi ro.

## Chọn test theo file đổi

Không tự dò test bằng grep và không chạy cả bộ cho chắc. `python -B tools/feature/test_affected.py` đọc file đã đổi và đồ thị phụ thuộc của `game/` (class_name, autoload, đường dẫn `res://`), in sẵn lệnh cho từng mức:

| Mức | Gồm | Chạy khi |
|---|---|---|
| gần | file test bị đổi; test cùng module (`scripts/<m>`, `devmock/<m>` ứng với `tests/features/<m>/`); test cùng tên file; test nhắc thẳng tới file | sau mỗi lượt sửa. Lệnh không tham số lấy phần chưa commit |
| đủ | mức gần; mọi test nhắc thẳng; test mức gần của nơi dùng file đổi. Nơi dùng gồm cả nơi dùng scene gắn script và file gọi module theo id dạng chuỗi (`&"id"`), hai đường này luôn lấy. Lớp nơi dùng còn lại tính theo tên bị ảnh hưởng ("thừa mới bỏ", user 2026-12-15): so từng khối với base (cả thân hàm, cả hàm riêng `_`), khối đổi cùng mọi khối trong file nhắc tới nó là bị ảnh hưởng, chỉ lấy nơi dùng có nhắc một tên công khai trong đó ("Đổi hàm, khai báo"); khối bị ảnh hưởng có hàm engine gọi (`_ready`, `_init`...), hàm riêng không ai trong file gọi, hay `class_name`, `extends` đổi thì mọi nơi dùng; chỉ đổi comment thì không lấy ("Chỉ đổi comment"); chỉ thêm khai báo công khai mới, mọi khối cũ nguyên, thì bỏ cả test nhắc thẳng trừ test có nhắc tên mới ("Chỉ thêm khai báo mới"). File `.po` tính theo key thêm, sửa, xoá: `test_i18n` cùng test mức gần của file nhắc key hay chuỗi đúng bằng tiền tố của key (key ghép). Luôn kèm test quét mọi feature (`SCAN_TESTS`: `test_mock_contract`, `test_dev_mock_panel`, `test_feature_strings`, `test_feature_dirs`, `test_seams`, `test_i18n`, `test_module_deps`) | một lần khi xong nhóm việc, trước commit cuối: `--base <commit trước nhóm> --level du` |
| merge | nhánh đích không có commit mới từ chỗ tách nhánh: không chạy thêm (cây sau merge giống hệt nhánh đã kiểm ở mức đủ lúc làm); có commit mới: mức đủ của phần nhánh này mang vào, chạy trên cây sau merge. Không cả bộ, kể cả khi đụng phần dùng chung (script chỉ in để biết); file cấu hình toàn cục đổi thì cả bộ (user 2026-12-15) | trước merge sang nhánh chung: `--into <nhánh đích> --level merge` (base là chỗ tách nhánh) in kết luận và lệnh. Có conflict thì sửa xong chạy lại lệnh |
| build | mức đủ của mọi thay đổi từ build QC trước, trên đúng commit sẽ build. Đụng đường chạy toàn cục (phần dùng chung, autoload, file tên có `lobby`, `*_module.gd` có hàm vòng đời `on_*`/`attach_*`, handler truyền như Callable, hàm engine đổi): cả bộ test feature cộng test cũ của mức đủ, vì code đó chạy trong test của tính năng khác qua `ModuleService.discover`, hook, signal mà phân tích tĩnh không thấy hết | trước build cho QC: `--base <commit build QC trước> --level build` (commit ở dòng "Build QC đang test" đầu sổ `docs/qc/bugs/cycle-<n>.md`). Build nhỏ không đụng đường chạy toàn cục thì ít test (user 2026-12-15) |
| audit | cả bộ, chạy nền lúc máy rảnh (mỗi tuần) | `GODOT="$G" python -B tools/feature/test_affected.py --level audit --run`. Ghi lượt ở `.local/test_runs/audit.json`; test đỏ mới mà mức đủ kể từ lượt trước không chọn thì script báo là lỗ của tool, sửa `test_affected.py`. Mốc merge, build nhắc khi lượt gần nhất quá 7 ngày; không chặn merge hay build |
| cả bộ | `run.gd` không `--only`; `tools/test.sh` không lọc | chỉ khi file cấu hình toàn cục (`project.godot`, `override.cfg`, `run.gd`, `tools/test.sh`) đổi; script tự báo ở mọi mức |

- Test mới viết kiểu `FeatureTest` trong `game/tests/features/<nhóm>/` (chạy chung một lần mở Godot bằng `run.gd`), kể cả test cho phần lõi. Kiểu cũ (script `extends SceneTree` trong `game/tests/`, mỗi file một lần mở Godot) chỉ dùng khi test cần Godot chạy riêng: kiểm lúc khởi động, phải chạy khi chưa có autoload, hoặc trạng thái toàn cục không dọn được giữa hai test; ghi lý do ở đầu file. File kiểu cũ hiện có giữ nguyên, chuyển sang kiểu mới khi phải sửa nhiều trong chính file đó.
- Gom file đổi của cả lượt rồi chạy script một lần. Lệnh in ra đã gom mọi test feature vào một lần mở Godot; test cũ (`game/tests/test_*.gd`) mỗi file một lần mở, script ghi số lần mở để biết chi phí.
- Lượt mất nhiều phút (mức đủ có nhiều test cũ, cả bộ) thì chạy nền và làm việc độc lập trong lúc chờ. Log còn khớp code thì không chạy lại. Đo 2026-12-02 trên máy dev: cả bộ test feature (156 file, 1382 test, một lần mở) mất khoảng 18 phút; mỗi test cũ thêm khoảng 30 giây khởi động.
- Script báo "Mức gần không có test cho ..." (file dùng chung, file chưa có test riêng): chạy mức đủ ngay cho lượt đó. Báo "Không test nào chạm tới": kiểm cách khác (viết test, chụp ảnh), không coi là đã kiểm.
- "Thừa mới bỏ" (user 2026-12-15): chỉ bỏ test khi chắc chắn nó không chạy tới phần đổi. Chỗ phân tích tĩnh thấy được thì tool nghiêng về thừa (tên bị ảnh hưởng lan trong file, scene, id module, key ghép, test quét). Chỗ không thấy được (code chạy trong test của tính năng khác qua `ModuleService.discover`, hook, signal của autoload, lobby gắn icon của mọi module) thì mốc build chạy cả bộ test feature khi đụng tới. Mức gần, mức đủ lúc dev là phản hồi nhanh, có thể sót đường đó; lưới chắc là mốc build và lượt cả bộ định kỳ (lượt này còn kiểm chính tool).
- `--run` (cần `GODOT`): chạy các test của mức đã chọn mà chưa xanh trên đúng cây code này (dấu cây là hash thư mục `game/` trên đĩa, `tools/feature/test_runs.py`), ghi lượt xanh ở `.local/test_runs/stamps.json`. Cùng cây code thì không chạy lại test đã xanh (merge khi nhánh đích không đổi, build lại cùng commit, chạy tiếp sau khi bị ngắt); mốc merge, build in số test đã xanh. Lượt dài thì chạy nền.
- Test đỏ ngoài phần đang sửa: chạy lại đúng lệnh đó ở commit trước nhóm việc. Đỏ từ trước thì ghi vào "Phát hiện thêm", không sửa kèm; chỉ đỏ sau thay đổi thì là lỗi của lượt này.

## Server readiness và smoke

Mục này chỉ áp dụng khi user đã bật `verification_profile: online`; không chạy prerequisite của server trong profile `client_mock`.

Trước kiểm online, dùng checkpoint còn hiệu lực hoặc một probe có timeout với endpoint/account dev đã biết. Kiểm kết nối/login, account đủ điều kiện và protocol/runtime provenance; không quét mạng/repo, tạo account, sửa eligibility hay dựng lại server theo mặc định. Fixture riêng chỉ khi đã được phép và cần cho goal, có cleanup; không ghi secret vào log.

Readiness trả READY hoặc NOT_READY, lý do ngắn và prerequisite. Chỉ điều tra sâu/chạy lại khi có dữ kiện hoặc giả thuyết mới, không poll hay retry cùng lỗi liên tục. Thiếu môi trường thì làm phần độc lập; tiếp tục khắc phục trong quyền/phạm vi đã cấp khi có cách cụ thể. Online bắt buộc mà chưa kiểm được thì goal chưa đạt, không đổi thành PASS.

Server smoke chỉ kiểm request/response và hook cần thiết (login/info/log nếu áp dụng); không đồng nghĩa chơi/mua/nhận thưởng end-to-end. Online E2E chỉ theo flow của goal và môi trường được phép; chưa có provider/receipt thật thì ghi rõ giới hạn, không dùng sandbox để nhận hoàn thành thật.

## Bằng chứng và chi phí

Report tách startup, mock/client, server_smoke, online_e2e: mỗi lớp PASS/FAIL/NOT_RUN/N/A, lý do, lệnh/log và code đã kiểm. NOT_RUN/N/A không được che tiêu chí bắt buộc; PASS tổng chỉ khi mọi lớp bắt buộc đạt. Runner/probe có timeout và summary ngắn; chỉ mở đoạn log lỗi khi cần. Không ghi tỷ lệ tiết kiệm token nếu chưa đo.
