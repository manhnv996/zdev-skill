# Kết quả kiểm bằng Cocos Studio

Ngày: 2026-11-19 (Bước 0 – 3a) và 2026-11-20 (Q5 – Q8, Bước 3 – 4) · Cocos Studio: 3.10 (user báo; file `.udf` Cocos Studio ghi ra có `Version="3.10.0.0"`) · Node: v25.8.2 · Commit client: `d6f411cfc` · Commit ui_studio: `97832ff0` (`D:\workspace\BidaMobile\ui_studio`, có sẵn thay đổi chưa commit của user ở `SystemContent/` và `AccumulateTokenSpendInEvent/`; `git status` của repo này giống hệt nhau trước `prepare` và sau lượt Publish cuối)

## Trả lời 4 câu

1. Mở được không: **mở được**, không có hộp thoại lỗi / cảnh báo. Ảnh và bố cục: hiện đúng — user xác nhận Q2 – Q8 đều đúng mong đợi (4 mép 9-slice đúng chiều; 4 file `ATSEvent*` bố cục giống bản dựng tay, không file nào mở lỗi, không node nào thiếu ảnh).
2. Publish không sửa gì: đối chứng **13/13**, dựng lại **4/4**, dựng từ đầu **1/2** giống từng byte — ở cả lượt 1 và lượt 2. File khác duy nhất là `DevUiLayoutDemoGui`, chỉ ở 2 giá trị đúng nửa của `image_Tie` (câu 3).
3. Giá trị đúng nửa (`Scene/image_Tie`, `PrePosition.Y` và `PreSize.Y`; file mong đợi ghi `0.1562`, file nguồn `.csd` ghi `0.1563`):
   - lượt 1 (chưa mở file nào): **0.1563**
   - lượt 2 (đang mở file, không sửa không lưu): **0.1563**
   - lượt 3 (sau khi sửa `panel_Box`, Ctrl+S, rồi Publish): **0.1562**

   Tức là mở file không làm đổi cách làm tròn; số chỉ đổi sau khi file được sửa + lưu trong trình soạn. Về điều kiện "đang mở" của lượt 2, user trả lời: "nếu mở từ trước thì vẫn mở" — tức các tab đã mở ở Bước 3a không bị đóng trước khi Publish; user không nói rõ Cocos Studio có bị đóng / mở lại qua đêm hay không.
4. Sau khi sửa + lưu, file nguồn khác ngoài `panel_Box`: **không có**. `DevUiLayoutDemoGui.csd` vẫn 111 dòng, chỉ khác 3 dòng, đều của `panel_Box` (dòng 36 `LeftMargin` / `RightMargin`, dòng 39 `Position`, dòng 42 `PrePosition`). Bản publish cũng chỉ khác ở `panel_Box`. Ngoài file `.csd`, Cocos Studio tạo thêm `cocosstudio/DevUiLayoutDemoGui.udf` (153 byte) lúc lưu; `UI.ccs` không đổi.

## Kết quả từng bước

| Bước | Kết quả | File |
|---|---|---|
| 0 — môi trường | Node v25.8.2; `test_ui_layout.js` dòng cuối `29 test đạt`, exit 0 | — |
| 1 — `prepare` | đối chứng 13/13 `không đổi`; 4 + 2 file `mới`; tự kiểm 6/6 `khớp`; không có `CẦN XEM` / `LƯU Ý` / `LỖI` | `result/0-prepare.md` |
| 2 — Publish lần 1, chưa mở file | giống từng byte 18 · khác 1 · chưa có 0 · chưa được ghi lại 0; file nguồn và `UI.ccs` không đổi | `result/1-publish-chua-mo-file.md` |
| 3 — Publish lần 2, đang mở file | giống từng byte 18 · khác 1 · chưa có 0 · chưa được ghi lại 0; file nguồn và `UI.ccs` không đổi; chỗ khác y hệt lượt 1 | `result/2-publish-dang-mo-file.md` |
| 4 — sửa, lưu, Publish lần 3 | giống từng byte 18 · khác 1 (chỉ `panel_Box`, đúng mong đợi); `DevUiLayoutDemoGui.csd` bị ghi lại, 3 dòng khác; `UI.ccs` không đổi | `result/3-sua-luu-publish.md` |

Thư mục publish của project thử: `UI.cfg` ghi `<PublishDirectory Value="res" />` (tương đối, tức `docs/dev-ui-layout-test/project/res`). Sau lượt 3, cả 19 file `.json` trong `project/res` có giờ ghi 2026-11-20 08:30:19.

## Câu trả lời của user

| Mã | Trả lời |
|---|---|
| Q1 | "mở được và k có cảnh báo gì" |
| Q2 | "chắc là đủ các phần như b nói" |
| Tab tự mở | "K tự mở sẵn tab nào" |
| Q3 | "chắc oke đó" (trả lời chung cho Q3 và Q4) |
| Q4 | "chắc oke đó" (như trên) |
| Q5 | "có bật, trên 10, trái 20, dưới 30, phải 40" — đúng mong đợi (Trái 20, Phải 40, Trên 10, Dưới 30), không mép nào bị đảo |
| Q6 | "đều đúng" |
| Q7 | "đúng" |
| Q8 | "chắc là k" |
| Xác nhận lại Q2, Q3, Q4, Q8 (hỏi lại cuối phiên vì các câu trên có chữ "chắc") | "Q2, Q3, Q4, Q8 đều là đúng đó, t rep thế là đúng" |
| Lượt 2: tab `DevUiLayoutDemoGui` có đang mở lúc Publish không | "t k thấy lỗi gì cả, nếu mở từ trước thì vẫn mở" |
| Lỗi / cảnh báo lúc Publish lần 2, lần 3 và lúc lưu | không thấy lỗi gì (câu trả lời trên) |

## Bất thường và lỗi (nguyên văn)

Không có lỗi. Ba điểm khác mong đợi hoặc đáng ghi:

**a. Lượt 1 và lượt 2 — giá trị đúng nửa ra `0.1563`** (y hệt nhau ở hai lượt):

```text
Scene/image_Tie · PrePosition: mong đợi { "X": 0.088, "Y": 0.1562 } | Cocos Studio { "X": 0.088, "Y": 0.1563 }
Scene/image_Tie · PreSize: mong đợi { "X": 0.088, "Y": 0.1562 } | Cocos Studio { "X": 0.088, "Y": 0.1563 }
```

**b. Lượt 3 — hai giá trị trên tự trở về `0.1562`.** Báo cáo lượt 3 không còn liệt kê `image_Tie`; đã đọc trực tiếp `project/res/DevUiLayoutDemoGui.json` dòng 447 và 451: `"Y": 0.1562`. Trong khi đó `project/cocosstudio/DevUiLayoutDemoGui.csd` dòng 103 – 104 vẫn ghi `Y="0.1563"` như lúc prepare — user không đụng tới `image_Tie`. Chỗ khác của bản publish lượt 3:

```text
Scene/image_Bg/panel_Box · Position: mong đợi { "X": 40.0, "Y": 40.0 } | Cocos Studio { "X": 50.0, "Y": 40.0 }
Scene/image_Bg/panel_Box · PrePosition: mong đợi { "X": 0.0667, "Y": 0.1 } | Cocos Studio { "X": 0.0833, "Y": 0.1 }
Scene/image_Bg/panel_Box · LeftMargin: mong đợi 40.0 | Cocos Studio 50.0
Scene/image_Bg/panel_Box · RightMargin: mong đợi 440.0 | Cocos Studio 430.0
```

Phỏng đoán của agent chạy bài kiểm (chưa kiểm chứng): khi file chưa bị sửa trong phiên, Publish lấy số đã làm tròn sẵn trong `.csd` (`0.1563`); sau khi sửa + lưu, Publish tính lại từ giá trị gốc (100 / 640 = 0.15625) và làm tròn kiểu khác (`0.1562`). Bài kiểm này không tách được "sửa" khỏi "lưu", cũng không thử đóng rồi mở lại project sau khi lưu.

**c. File nguồn sau khi lưu** (`-` bản lúc prepare, `+` bản Cocos Studio ghi; toàn bộ các dòng khác):

```diff
@@ dòng 36 @@
-<AbstractNodeData Name="panel_Box" ActionTag="-973376579" Tag="726" IconVisible="False" LeftMargin="40.0000" RightMargin="440.0000" TopMargin="280.0000" BottomMargin="40.0000" TouchEnable="True" ClipAble="False" BackColorAlpha="102" ColorAngle="90.0000" Scale9Width="1" Scale9Height="1" ctype="PanelObjectData">
+<AbstractNodeData Name="panel_Box" ActionTag="-973376579" Tag="726" IconVisible="False" LeftMargin="50.0000" RightMargin="430.0000" TopMargin="280.0000" BottomMargin="40.0000" TouchEnable="True" ClipAble="False" BackColorAlpha="102" ColorAngle="90.0000" Scale9Width="1" Scale9Height="1" ctype="PanelObjectData">
@@ dòng 39 @@
-<Position X="40.0000" Y="40.0000" />
+<Position X="50.0000" Y="40.0000" />
@@ dòng 42 @@
-<PrePosition X="0.0667" Y="0.1000" />
+<PrePosition X="0.0833" Y="0.1000" />
```

File Cocos Studio tạo thêm lúc lưu, `cocosstudio/DevUiLayoutDemoGui.udf`:

```xml
<UserData Version="3.10.0.0">
  <Properties>
    <Item Key="GuidesList">
      <Value ctype="GuidesData" />
    </Item>
  </Properties>
</UserData>
```

## Bước nào chưa làm được, vì sao

Mọi bước đều đã chạy. Một chỗ chưa rõ: phiên làm việc bị ngắt qua đêm giữa Bước 3a và 3b, không biết Cocos Studio có bị đóng và mở lại không (user chỉ xác nhận các tab đã mở thì vẫn mở lúc Publish lần 2).

Không sửa code của skill, không ghi vào `ui_studio`, không sửa file nào trong `res/` hay `src/` của client. Thư mục `docs/dev-ui-layout-test/` còn nguyên trên máy này.
