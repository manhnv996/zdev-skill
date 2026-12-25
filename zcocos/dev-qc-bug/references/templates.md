# Mẫu: sổ, comment, handoff, báo cáo

## Sổ `docs/qc/bugs/cycle-<số>.md`

File local: thư mục `docs/` của repo không nằm trong git. Không commit sổ.

```markdown
# Bug QC cycle <số> (<tên sprint>)

| | |
|---|---|
| Nguồn | <link cycle> |
| Project / sprint | <KEY> `<uuid project>` / cycle <số> "<tên sprint>" `<uuid sprint>` (user xác nhận <ngày>) |
| Build QC đang test | <tên build QC ghi trong bug>; commit `<sha user cho>`, chưa có thì ghi "chưa xác định" và hỏi user |
| Nhánh build | `build<số>_<tên>` (user xác nhận <ngày>; không suy từ số của sprint) |
| Đáp án đối chiếu | tính năng của build: `docs/modules/<feature>/` (design, spec) hoặc design doc user đưa; phần còn lại: `master` tại `<sha>` |
| reply | review |
| scope | client |
| Lần lấy list gần nhất | <ngày giờ>: <n> bug (<đếm theo trạng thái>) |

## Bảng

| Bug | Tính năng | Tóm tắt | Loại | Tiến độ | Commit | Người nhận |
|---|---|---|---|---|---|---|
| BIDA-865 | iaa | Bấm Back lúc xem quảng cáo: xem hết vẫn mất thưởng | Sửa | Đã đăng 2026-11-09 | `abc1234` | |
| BIDA-866 | iaa | Đề xuất đổi chữ nút nhận thưởng | Cần design | Nháp: assign design | | |
| BIDA-867 | heistevent | Quà mốc 3 cộng thiếu vàng | Server | Đã chuyển server 2026-11-10 | | <tài khoản> |
| BIDA-868 | newshop | Giá gói sai sau khi đổi ngôn ngữ | Có sẵn trên master | Chờ user | | |
| BIDA-869 | iaa | Task ghép SDK quảng cáo | Không phải bug | Đã phân loại | | |
| BIDA-870 | <thư mục trong src/game hoặc id trong docs/modules> | <tóm tắt tự viết từ tiêu đề> | | Chưa xem | | |

## Cần user chốt

### Câu hỏi chung

- <câu hỏi không gắn với một bug: nhánh của cycle, commit của build QC đang test, vai trò chưa có người trong roles.md>

### BIDA-<n>: <câu hỏi một dòng>

- QC báo: ...
- Đáp án: ... (mục design hoặc spec, hoặc `file:dòng` trên `master`)
- Phương án: A) ... B) ...
- Dev đề xuất: ...
- Quyết định: <để trống tới khi user chốt; ghi nguyên văn và ngày>

## Chi tiết

### BIDA-865

- Phân loại: Sửa. Bằng chứng: ...
- Nguyên nhân: ... (`file:dòng`; chỗ tương ứng trong đáp án: mục spec, hoặc `file:dòng` trên `master`)
- Sửa: ... Cùng nguyên nhân, sửa chung: ...
- Kiểm: Agent Verify <nhóm>; test node <lệnh, kết quả>; simulator <agent tự chạy | User Verify, user xác nhận ngày ...>; ảnh trước/sau: <đường dẫn>. Chưa kiểm: ...
- ZTask: nháp | đã đăng <ngày giờ> (comment, Done)

    <nguyên văn comment, thụt 4 dấu cách>

- Lịch sử: <ngày> đã đăng, Done. <ngày> QC mở lại lần 1: "<trích comment>". <ngày> sửa tiếp ở commit `<sha>`, đăng lại.

## Phát hiện thêm

- <lỗi thấy trong lúc sửa mà QC không báo>: chờ user quyết

## Nhật ký

- <ngày>: triage lần 1, <n> bug: <đếm theo loại>
```

Quy tắc của sổ:

- Dòng đầu bảng giữ đúng tên cột `Bug` và `Tiến độ`: script `list` đọc hai cột này.
- `Tiến độ` bắt đầu bằng đúng một trong các chữ sau (script dựa vào chữ đầu):

  | Tiến độ | Nghĩa |
  |---|---|
  | `Chưa xem` | Có trong list, chưa phân loại |
  | `Đã phân loại` | Đã có loại và bằng chứng, chưa làm bước kế |
  | `Đang sửa` | Đang ở lệnh `fix` |
  | `Nháp: <Done hoặc assign vai trò>` | Đã soạn comment, chờ user duyệt |
  | `Chờ <design, QC, user>` | Đã hỏi, cần câu trả lời mới làm tiếp. `Chờ user verify` là đã sửa, đang chờ user chạy simulator |
  | `Đã chuyển <server, art> <ngày>` | Đã handoff và assign; phía kia tự chuyển Done khi sửa xong |
  | `Xong ở <vai trò> <ngày>` | Phía nhận đã chuyển Done hoặc QC đã Close; mình không còn việc |
  | `Của <tài khoản>` | Người khác đang giữ bug và không phải do mình chuyển; không nhận sửa |
  | `Đã đăng <ngày>` | Đã comment và chuyển Done; chờ QC kiểm rồi Close |

  Script coi `Đã đăng` và `Xong ở` là đã xong: bug như vậy mà quay lại chưa Done/Close thì được báo `MỞ LẠI`.

- Cột `Người nhận` ghi đúng tài khoản ZTask mình đã assign (ví dụ `anhbv`), để trống khi chưa assign cho ai. Script so cột này với người đang giữ bug.
- Bug bị mở lại, được trả lời hay trả về: không xoá nội dung cũ trong mục Chi tiết. Thêm dòng "Lịch sử" theo ngày: đã đăng gì, ai trả lời gì, mở lại lần mấy và lý do.
- Cột `Tính năng` ghi tên thư mục trong `src/game/` hoặc id trong `docs/modules/`, điền ở lượt gom nhóm. Chưa xác định được thì ghi `chưa rõ` kèm lý do ngắn.
- Issue là task công việc của dev, không phải báo lỗi: cột Loại ghi `Không phải bug`, tiến độ `Đã phân loại`, không có mục Chi tiết.
- Cột `Tóm tắt` tự viết ngắn, không chép nguyên tiêu đề. Không dùng dấu `|` trong ô (bắt buộc thì viết `\|`); thẻ dạng `<color>` bọc trong backtick.
- Cột `Loại` của bug trùng ghi `Trùng BIDA-<n>` (bug chính).
- Bảng gồm mọi bug từng nằm trong danh sách việc. Bug đã Done/Close từ trước lần triage đầu thì không đưa vào.
- Mục "Chi tiết" chỉ ghi bug đã phân loại. Bug `Chưa xem` chỉ có dòng trong bảng.
- Quyết định của user (reply: auto, scope, xác nhận sprint, chốt bug) ghi nguyên văn kèm ngày. Phiên không nghe trực tiếp từ user thì ghi nguồn (brief, sổ cũ).
- Không ghi token, không chép secret từ source server.

## Comment

Dòng đầu luôn là `[Dev client]` cộng kết luận. Viết lời thường cho người không đọc code; tên class hay file chỉ ghi khi người nhận cần (server, design không cần tên GUI hay node). Bỏ dòng không áp dụng, không để dòng trống nội dung.
Không ghi số commit hay tên nhánh trong comment (user 2026-11-26: không cần chi tiết tới vậy); commit chỉ ghi trong sổ, dùng cho `report`.

Đã sửa (chuyển Done):

```text
[Dev client] Đã sửa.
Nguyên nhân: <một hai câu>.
Đã sửa: <thay đổi nhìn từ phía người chơi>. Cùng nguyên nhân, đã sửa luôn: <màn khác>.
Đã kiểm: <simulator Windows, mock hay server nào>. Chưa kiểm: <ví dụ máy Android, iOS thật>.
QC kiểm lại: <các bước>. Mong đợi: <kết quả>.
```

Đúng thiết kế (chuyển Done). Tính năng của build dùng dòng "Thiết kế", phần build không đổi dùng dòng "Bản đang live":

```text
[Dev client] Không sửa: hành vi này đúng thiết kế.
Thiết kế: <tài liệu, mục> ghi "<trích>".
Bản đang live cũng hành vi này và build này không đổi phần đó: <hành vi>.
Muốn đổi thì cần design chốt.
QC đối chiếu: <mục tài liệu, hoặc các bước trên bản đang live>. Mong đợi: <cùng hành vi>.
```

Có chủ ý hoặc chưa làm (chuyển Done):

```text
[Dev client] Không sửa: <khác thiết kế có chủ ý | phần chưa làm trong build này>.
Căn cứ: <design doc mục ..., hoặc quyết định của ai ngày nào>, "<trích>".
```

Không tái hiện (chuyển Done):

```text
[Dev client] Không tái hiện được.
Đã thử: simulator Windows, server <...>, tài khoản <...>, <n> lần đúng các bước trong bug.
Kết quả: <thấy gì>.
Khác môi trường QC: <ví dụ dev chạy simulator Windows, QC chạy máy Android>.
Nếu QC còn gặp: nhờ gửi <video từ lúc mở app, userId, giờ xảy ra> rồi chuyển lại To Do.
```

Trùng (soạn khi bug chính đã có commit sửa, chuyển Done cùng lúc bug chính):

```text
[Dev client] Cùng nguyên nhân với BIDA-<n>, đã sửa chung.
QC kiểm lại: <bước riêng của bug này>. Mong đợi: <kết quả>.
```

Không sửa theo quyết định (chuyển Done):

```text
[Dev client] Không sửa theo quyết định của <tên> (<vai trò>) ngày <ngày>: "<trích câu chốt>".
```

Server (assign server, giữ trạng thái):

```text
[Dev client] Nguyên nhân ở server, chuyển <tên> (server).
Hiện tượng: <...>.
Client nhận: gói <id, tên>, field <...> = <giá trị>, mong đợi <...>. Client hiện đúng giá trị nhận được.
Chỗ nghi ở server: <file:dòng, hoặc "chưa xác định">.
Hướng sửa đề xuất: <...>.
Kiểm sau khi sửa: <các bước>.
Handoff đầy đủ: file đính kèm <KEY>-server.md.
```

Art (assign art, giữ trạng thái):

```text
[Dev client] Thiếu hoặc sai asset, chuyển <tên> (art).
Cần: <tên asset, kích thước, trạng thái>. Nguồn hiện có: <mockup, asset đang dùng, hoặc "không có">.
Nơi dùng: <màn, vị trí>.
Có asset thì client ghép và báo lại ở đây.
```

Cần design (assign design, giữ trạng thái):

```text
[Dev client] Cần design chốt, chuyển <tên> (design). Chưa sửa.
QC báo: <...>.
Thiết kế hiện có: <design hoặc spec mục nào ghi gì | tài liệu không nói tới | bản đang live làm gì> (<bằng chứng>). Build này hiện <...>.
Phương án: A) giữ như hiện tại. B) <theo đề xuất>: <ảnh hưởng, công sửa ước lượng>.
Dev đề xuất: <A hoặc B>, vì <...>.
```

Thiếu thông tin (assign người báo, giữ trạng thái):

```text
[Dev client] Cần thêm thông tin để tái hiện, chuyển lại <tên người báo>.
Đã xem: mô tả và <n> file đính kèm. Đã thử: <...>.
Cần biết: 1) <...> 2) <...>
```

## Handoff `docs/qc/bugs/handoff/<KEY>-<vai trò>.md`

Handoff tới khoảng 25 dòng thì viết thẳng trong comment. Dài hơn: ghi file này (file local, không commit), comment tóm tắt 5 đến 8 dòng rồi đính kèm file vào bug.

```markdown
# <KEY>: <tiêu đề> (handoff cho <vai trò>)

| | |
|---|---|
| Bug | <link> |
| Build | <build QC ghi>; nhánh `<nhánh build>`, client commit `<sha>` |
| Người viết | dev client, <ngày> |

## Hiện tượng
## Bằng chứng
<gói tin, log, ảnh; cách lấy lại>
## Phân tích phía client
<client làm gì với dữ liệu: file:dòng; vì sao nguyên nhân không ở client>
## Chỗ nghi ở <server | ...>
<file:dòng tại SHA nào; mức chắc chắn>
## Hướng sửa đề xuất
## Kiểm sau khi sửa
<các bước, kết quả mong đợi, client có phải đổi gì không>
```

## Báo trong chat

Sau lượt gom nhóm:

```markdown
Nguồn: cycle <số> "<tên sprint>", <n> bug chưa Done/Close (<m> mới, <k> mở lại).

| Tính năng | Số bug | Bug | Ghi chú |
|---|---|---|---|
| iaa | 4 | BIDA-865, 866, 868, 871 | có bug QC ghi Major |
| (không phải bug) | 2 | BIDA-869, 870 | task công việc của dev, bỏ qua |

Đề xuất thứ tự phân loại: <nhóm>, <nhóm>, ...
```

Sau khi phân loại xong một nhóm:

```markdown
Nhóm <tính năng>: <n> bug.

| Loại | Số | Bug |
|---|---|---|
| Sửa | | |
| Không sửa (đúng thiết kế, có chủ ý, chưa làm, không tái hiện, trùng) | | |
| Chuyển người khác (server, art, design, QC) | | |
| Cần user chốt (có sẵn trên master, native, khác) | | |

Cần user chốt: <từng bug: câu hỏi, bằng chứng, phương án, đề xuất>
Nháp chờ duyệt: <từng bug: hành động và nguyên văn comment>
Vai trò chưa có người trong roles.md: <...>
```

## Báo cáo `report`

```markdown
# Bug đã xử lý từ <build QC đang test> tới commit <sha HEAD>

## Đã sửa (QC kiểm lại)
| Bug | Tóm tắt | Commit | Kiểm lại |
|---|---|---|---|

## Không sửa (đã trả lời)
| Bug | Lý do |
|---|---|

## Đã chuyển hoặc đang chờ
| Bug | Ở ai | Từ ngày |
|---|---|---|

## Chưa xử lý
| Bug | Tiến độ |
|---|---|

Lệch giữa sổ và git: <commit có key mà sổ chưa ghi; sổ ghi đã sửa mà không có commit>
```
