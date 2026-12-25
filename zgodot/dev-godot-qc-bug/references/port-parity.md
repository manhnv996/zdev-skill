# Bug của phần port: đối chiếu với client gốc

Chỉ đọc file này khi bug thuộc tính năng port (`source_mode: port` trong `dev-status.md`, hoặc phần lõi của game: lobby, trong bàn, shop, kho, mạng xã hội, CLB). Tính năng mới không có bản gốc; đáp án của nó là spec và GDD.

## Đáp án là client gốc

- Tiêu chí của bản port: hình ảnh, flow, hành vi, animation, âm thanh, effect giống client gốc. Khác gốc mà không nằm trong danh sách có chủ ý là bug. Giống gốc thì không sửa, kể cả khi QC thấy chưa hợp lý; muốn đổi thì đó là việc của design.
- Repo gốc lấy theo mục "Preflight và shell" của `../../dev-godot-pipeline-feature/references/runtime.md`: path user đưa, `BIDA_LEGACY_CLIENT`, `BIDA_LEGACY_SERVER`, rồi `legacy/client`, `legacy/server_dev`. Không có thì hỏi user. Chỉ đọc. Ghi repo, nhánh và SHA vào dòng "Đáp án đối chiếu" ở đầu sổ.
- Bằng chứng "giống gốc" là `file:dòng` của code **live**. Không tính: code bị comment, module không được khởi tạo, GUI không được đăng ký, và luật chơi JS trong `src/game/table/logic/` (code chết; luật nằm ở server). Trace đường gọi thật, kể cả qua config và registry, rồi mới trích.
- Physics đối chiếu bản Java của server, không phải JS của client.
- Doc kỹ thuật cũ của bản port (`docs/tech/ux-ingame.md`, `ux-parity-ingame.md`, `online-match.md`, phần trong bàn và một số tính
  năng làm trước pipeline) không phải đáp án: có chỗ ghi sai hành vi gốc (ví dụ ghi `showTableShootControl` thân rỗng, thanh lực
  đứng yên suốt ván, trong khi code gốc ẩn hiện theo lượt từ 2017). Chỉ dùng doc để tìm chỗ trong code gốc, rồi đối chiếu code live
  và ảnh chạy hai bên; thấy doc sai thì sửa doc cùng commit.
- Có công cụ chạy client gốc thì chụp ảnh bản gốc với cùng loại tài khoản. Với bug về hình ảnh, nhịp hay thứ tự lớp, ảnh chạy thật mạnh hơn đọc code.
- Chưa chạy được bản gốc: ghi "chưa chạy bản gốc" trong sổ. Kết luận về thứ tự vẽ, z-order hay animation chỉ từ đọc code thì ghi rõ mức chắc chắn.

## Danh sách khác có chủ ý và chưa làm của bản port

- `docs/qc/design-godot.md` mục 15 (15.1 giữ nguyên lỗi của bản gốc, 15.2 cố ý khác bản gốc) và mục 16 (chưa làm, đang ẩn, cần môi trường khác).
- `docs/qc/diff-js-godot.md` và `docs/decisions.md`.
- QC ghi "Mục tài liệu §x" trong bug: đó là mục của `docs/qc/design-godot.md`. Tài liệu này do dev viết. Nó ghi khác bản gốc trong khi Godot đúng theo gốc thì sửa tài liệu (`design-godot.md` và mục tương ứng của `design-js.md`), bug thuộc loại Đúng thiết kế.

## Khi sửa và khi trả lời

- Bản sửa vẫn phải giống gốc: nhịp, số, câu chữ lấy từ gốc và ghi nguồn `file:dòng` trong code như quy tắc dự án.
- Lỗi có sẵn ở bản gốc mà nặng (kẹt, mất tiền hay vật phẩm, crash): loại Cần user chốt. Không tự sửa khác gốc, cũng không tự bỏ qua.
- Comment loại Đúng thiết kế của phần port ghi "bản gốc (Cocos) cũng hành vi này" kèm bằng chứng, và dòng "QC đối chiếu" là các bước làm trên bản Cocos.
