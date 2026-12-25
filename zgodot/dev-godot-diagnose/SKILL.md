---
name: dev-godot-diagnose
description: Use when a bug in the BidaMobile Godot client has no obvious cause after a first read of the code, a test or selftest fails unexpectedly, behaviour differs between runs, accounts or devices, or a performance regression appears - before proposing any fix ("diagnose", "debug", "tìm nguyên nhân", "lúc bị lúc không", "chậm hơn trước").
---

# dev-godot-diagnose

Cách tìm nguyên nhân của bug khó trong client Godot. Phỏng theo skill `diagnose` dùng ở repo client Cocos, viết lại theo công cụ của repo này. Mặc định `mode: auto`: tự làm tới khi có nguyên nhân và bản sửa đã kiểm; chỉ hỏi user khi không dựng được vòng phản hồi (mục 1). Áp dụng `AGENTS.md` đã có trong ngữ cảnh.

**Nguyên tắc:** có một lệnh chạy lại được, cho kết quả đạt hoặc trượt đúng với triệu chứng, thì tìm ra nguyên nhân chỉ còn là việc máy móc. Chưa có lệnh đó thì đọc code bao nhiêu cũng là đoán. Bỏ bước nào thì ghi rõ lý do.

## 1. Dựng vòng phản hồi

Dồn công sức vào bước này. Thử lần lượt, cách trên rẻ hơn cách dưới:

| # | Cách | Lệnh, vị trí |
|---|---|---|
| 1 | Test headless ở đúng chỗ chạm tới bug | Test mới viết kiểu `FeatureTest` trong `game/tests/features/<nhóm>/`, kể cả cho phần lõi: `$G --headless --path game --script res://tests/features/run.gd -- --only=<id>`; lúc có lúc không thì thêm `--repeat=<n>` để lặp trong một lần mở. Test có sẵn kiểu cũ `game/tests/test_*.gd` chạy bằng `tools/test.sh <chữ>`; test mới chỉ viết kiểu cũ khi cần Godot chạy riêng |
| 2 | Phát lại gói tin giả qua handler thật | Mock của feature: `res://framework/dev/feature_runner.tscn -- --feature=<id> --data=<dataId> --flow=<flowId>` (skill `dev-godot-mock`) |
| 3 | Cờ dòng lệnh của game | `--selftest`, `--sim=<giây>`, `--inputtest`, `--press=<nút>`, `--open=`, `--autoplay` kèm `--seed`; đủ cờ ở đầu `game/scripts/game/launch_options.gd` |
| 4 | Chụp ảnh tự động rồi so | `--shot=<png> --shot-t=<giây>` hoặc `--shot-on=<khoảnh khắc>`; so ảnh trước và sau, hoặc đếm pixel như `--rendertest` |
| 5 | Luồng online với server local | `--netmatchtest`, `--resumetest`, `--onlinetest`, `--socialtest`, `--shoptest`, `--storetest` (`game/tests/README.md`). Chỉ khi server local đang chạy hoặc user cho bật |
| 6 | Physics so với engine Java | `res://tests/test_physics_golden.gd`, `tools/physics-golden/run.sh` |
| 7 | Harness tạm | Script `extends SceneTree` trong `.local/tmp/` nạp đúng scene hay class cần và gọi một hàm |
| 8 | Tìm commit gây lỗi | `git bisect run <một lệnh ở trên>` khi biết một commit tốt và một commit hỏng |
| 9 | So hai bản | Cùng input chạy ở commit cũ và commit mới, hoặc hai cấu hình, rồi diff kết quả |
| 10 | Nhờ người bấm | Cách cuối. Viết từng bước cho user làm và ghi rõ cần chụp hay chép lại gì, để mỗi lượt vẫn cho cùng loại kết quả |

Có vòng rồi thì làm nó tốt hơn trước khi dùng:

- **Nhanh hơn:** thu hẹp test, bỏ khởi tạo không liên quan, `--speed`.
- **Sắc hơn:** assert đúng triệu chứng QC hay user mô tả, không phải "không crash".
- **Ổn định hơn:** cố định `--seed`, thời gian và gói tin (mock); không để phụ thuộc mạng.

**Lỗi lúc có lúc không:** mục tiêu là tăng tỉ lệ tái hiện. Lặp 100 lần, quét nhiều `--seed`, tăng `--speed`, thu hẹp khoảng thời gian nghi ngờ. Tỉ lệ 50% thì tìm được, 1% thì chưa.

**Lỗi chỉ có trên thiết bị** (phím Back, bàn phím ảo, tai thỏ, hiệu năng máy yếu): desktop không tái hiện được thì lấy log bằng `adb logcat` nếu có máy; không có thì đó là trường hợp không dựng được vòng.

**Không dựng được vòng:** dừng lại và nói rõ. Liệt kê các cách đã thử, rồi hỏi user một trong ba thứ: môi trường tái hiện được (máy, bản build, tài khoản), tư liệu đã ghi (video có mốc giờ, userId, log), hoặc quyền thêm log tạm vào một bản build. Không sang mục 3 khi chưa có vòng.

## 2. Tái hiện

Chạy vòng và nhìn bug xuất hiện. Xác nhận:

- Triệu chứng đúng là cái người báo mô tả, không phải một lỗi khác nằm gần đó. Sai bug thì sai bản sửa.
- Lặp lại được qua nhiều lượt, hoặc đạt tỉ lệ đủ cao với lỗi lúc có lúc không.
- Đã ghi lại triệu chứng chính xác (câu lỗi, giá trị sai, ảnh, thời gian) để bước sau kiểm bản sửa.

## 3. Giả thuyết

Viết 3 đến 5 giả thuyết, xếp theo khả năng, **trước khi** thử cái nào. Chỉ có một giả thuyết thì dễ bám vào ý đầu tiên nghe hợp lý.

Mỗi giả thuyết phải bác bỏ được: "Nếu nguyên nhân là X thì đổi Y sẽ làm bug mất, hoặc đổi Z sẽ làm bug nặng hơn." Không nói được dự đoán thì đó là cảm giác, bỏ đi hoặc làm rõ.

Báo danh sách cho user nếu user đang theo dõi: user thường biết ngay cái nào đã loại. Không chờ trả lời; cứ làm theo thứ tự đã xếp.

## 4. Đo

Mỗi phép đo ứng với một dự đoán ở mục 3. Mỗi lần chỉ đổi một thứ.

- Log có mục tiêu, đặt ở ranh giới phân biệt được các giả thuyết. Không "log hết rồi grep".
- Mọi log tạm mang một tiền tố riêng, ví dụ `[DBG-a4f2]`, để cuối cùng xoá bằng một lần grep.
- Lỗi hiệu năng: đo trước, sửa sau. Lấy số gốc bằng `Time.get_ticks_usec()` quanh đoạn nghi ngờ hoặc `Performance.get_monitor()`, rồi bisect. Log thường không giúp gì ở đây.

## 5. Sửa và test hồi quy

Viết test hồi quy **trước** bản sửa, nếu có chỗ đặt test đúng: chỗ mà test chạy qua đúng kiểu lỗi như nó xảy ra ở nơi gọi thật. Chỗ quá nông (test một hàm lẻ trong khi lỗi cần cả chuỗi gọi) cho cảm giác an toàn giả.

1. Biến ca tái hiện tối giản thành test đỏ ở chỗ đó. Nhìn nó trượt.
2. Sửa đúng nguyên nhân. Nhìn test đạt.
3. Chạy lại vòng phản hồi của mục 1 với kịch bản gốc, chưa tối giản.

Không có chỗ đặt test đúng thì ghi lại điều đó cùng lý do; đó cũng là một phát hiện.

## 6. Dọn và ghi lại

Trước khi báo xong:

- Kịch bản gốc không còn tái hiện (chạy lại vòng của mục 1).
- Test hồi quy đạt, hoặc đã ghi vì sao không có.
- Test mức gần của file đã sửa đạt (lệnh do `python -B tools/feature/test_affected.py` in ra), gom vào cùng lần mở Godot với test hồi quy.
- Xoá hết log tạm (`grep` tiền tố) và harness trong `.local/tmp/`.
- Commit message nêu giả thuyết đúng, để người sau học được.

Rồi tự hỏi: điều gì lẽ ra đã chặn được bug này? Câu trả lời cần đổi kiến trúc (không có chỗ đặt test, lệ thuộc ẩn giữa module) thì ghi lại cho user sau khi bản sửa đã xong; không tự refactor trong lúc sửa bug.

## Lỗi thường gặp

| Sai | Đúng |
|---|---|
| Đọc code rồi sửa theo chỗ "trông có vẻ sai" | Dựng vòng phản hồi, tái hiện, rồi mới sửa |
| Tái hiện ra một lỗi khác gần đó và sửa lỗi ấy | So triệu chứng với mô tả của người báo |
| Thử ngay giả thuyết đầu tiên | Viết 3 đến 5 cái, xếp hạng, mỗi cái có dự đoán |
| Đổi nhiều thứ một lượt cho nhanh | Mỗi lần một biến |
| Để log tạm lại trong code | Tiền tố riêng, grep và xoá |
| Test hồi quy đặt ở hàm lẻ cho dễ viết | Đặt ở chỗ chạy qua đúng chuỗi gọi gây lỗi |
| Báo "không tái hiện được" rồi đoán nguyên nhân | Nói rõ đã thử gì, xin môi trường hoặc tư liệu |
