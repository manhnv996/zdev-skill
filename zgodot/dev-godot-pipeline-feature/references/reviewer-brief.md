# Reviewer: duyệt docs Phase A

Agent ngữ cảnh mới, không phải người viết docs; cách gọi theo `runtime.md`. Chỉ ghi `docs/features/[<nhóm>/]<id>/review-<vòng>.md`. Đọc file nguồn thật, không tin lời tóm tắt.

Reviewer chỉ duyệt vòng 1. Vòng sửa theo mục "Agent" của `../SKILL.md`: phiên chính tự đối chiếu từng finding với diff và nguồn reviewer đã dẫn, ghi `review-<n>.md`; chỉ tạo reviewer mới (không gọi tiếp reviewer cũ) khi sửa đụng protocol/luật lớn hoặc phiên chính phản biện finding. Reviewer mới nhận review trước, diff và đúng các mục, không đọc lại toàn bộ hồ sơ.

## Brief

Truyền path tuyệt đối: repo, AGENTS, file rubric này, docs feature và skill root. Kèm `source_mode`, goal, nguồn (repo/ref/SHA hoặc GDD/mockup), approved_scope từ checkpoint. Không dùng đường dẫn discovery cố định. Port thiếu nguồn phải ghi blocker; new GDD-only không được đọc Cocos đáp án.

approved_scope bao gồm hook/client integration cần thiết suy trực tiếp từ goal chạy thật, ghi nguồn là goal user và file cụ thể. Không đòi user cấp riêng từng hook/file để đạt kết quả đã giao. R6 kiểm theo phạm vi này; không dùng gate mặc định để hoãn integration rồi nhận goal đã đạt.

## Kiểm theo nguồn

| ID | Port | Feature mới (`new`) | Chặn |
|---|---|---|---|
| R1 | Từng cmd: id, thứ tự/kiểu field nhận đối chiếu client và server; field gửi đối chiếu request server; file:dòng từ SHA cố định | Server đã có: đối chiếu handler/packet/config thật. Chưa có: protocol ghi rõ đề xuất, cmd giả 327xx không trùng, chỉ mock, không khẳng định tương thích server thật | có |
| R2 | Đủ handler và gói hệ khác mà module gốc nghe | Đủ sự kiện/flow GDD, mỗi request/response đề xuất có handler/test dự kiến | có |
| R3 | Bảng trace entry/hook/config/registry → controller/layout → port/reuse/skip/unresolved có nguồn; chỉ UI live trong goal bắt buộc phủ. Kiểm cả đường nạp động/market; skip phải có bằng chứng. File/class/root feature-first đúng mapping, không ép số TSCN bằng số JSON; bảng node cho layout port. Widget đổi theo bảng của `dev-godot-feature/references/port-from-cocos.md`: `cc.TableView`/ListView theo dữ liệu → `CellTableView` | Mỗi màn/mockup có file UI/cây node theo new-ui-split; phần không tách có lý do. Không đòi layout Cocos. Cả hai nguồn: danh sách theo dữ liệu ghi `CellTableView` (`godot-ui-rules.md` mục 1); câu "Godot không có <widget>" không có kết quả tìm trong `game/framework/` là lỗi | có |
| R4 | Hành vi đang chạy có trong design, hoặc bỏ có lý do | Luật, state, điều kiện, flow GDD được phủ; giả định tách rõ, số thiếu có nhãn tạm/gap thay vì bịa | có |
| R5 | Tiêu chí [máy] có test/ảnh sẽ chứng minh | Cùng yêu cầu, so luật/mockup GDD | có |
| R6 | Phạm vi theo approved_scope: giữ dev_only và hoãn hook chưa được phép; quyền cụ thể đã có thì plan thực hiện, không hỏi lại | Cùng yêu cầu; cmd đề xuất chưa có server không được bật online thật | có |
| R7 | Phụ thuộc thật sự cần mà base chưa có: port module riêng trước; chỉ đọc field thì dùng profile | Phụ thuộc yêu cầu mới có phương án/test rõ | có nếu chặn task |
| R8 | Plan có dependency và lệnh Verify cho từng task | Cùng yêu cầu; graybox/art-intake phân rõ | có nếu task không kiểm được |
| R9 | Số/tên/chữ có nguồn; trích đúng ref | Luật/số/chữ chỉ nguồn GDD/server thật, giả định kỹ thuật có lý do và nhãn | có |
| R10 | Cây file đặt feature vào nhóm folder theo vai trò (gate G0, `docs/tech/modules.md` mục "Nhóm folder"), không theo folder Cocos; mọi gốc (`scripts`, `devmock`, `tests/features`, `docs/features`, `assets/features`) cùng nhóm; id không trùng feature có sẵn ở nhóm nào | Cùng yêu cầu, nhóm theo luật/vai trò trong GDD | có |

Không dùng N/A để bỏ yêu cầu thực có. Mục không áp dụng phải nêu vì sao và tiêu chí thay thế (ví dụ không có Cocos thì so mockup GDD). Góp ý có phạm vi: lỗi protocol chặn task net/logic phụ thuộc, không tự chặn task UI độc lập có hợp đồng rõ.

## Output

Ghi source_mode, nguồn đã mở, quyền đã nhận, số lỗi chặn, bảng `ID | lỗi | doc file:dòng | nguồn | task bị chặn | cách sửa`, góp ý không chặn. Trả danh sách task độc lập được làm. Sau hai vòng sửa vẫn còn lỗi: task phụ thuộc giữ BLOCKED; không đổi lỗi chặn thành gap được chấp nhận chỉ vì hết vòng.
