# Handoff: kiểm file của `dev-ui-layout` bằng Cocos Studio thật

Viết ngày 2026-11-19 cho agent chạy trên **máy có cài Cocos Studio**; máy viết ra skill này không có Cocos Studio.

> **Đã chạy ngày 2026-11-20 với Cocos Studio 3.10** — kết quả ở [cocos-studio-result.md](cocos-studio-result.md) và `result/`. Giữ lại làm bài kiểm lại khi Cocos Studio đổi phiên bản hoặc khi quy tắc chuyển `.csd` bị sửa; lần chạy lại ghi kết quả đè lên các file đó.
>
> Cây node của hai file demo đã được dựng lại sau lần kiểm đó để theo đúng quy ước dựng UI (`image_Bg` là ô chứa không ảnh, nền ở `image_Bg2`, chữ gom theo cụm). Kết quả 2026-11-20 ghi theo cây cũ: lúc đó `image_Bg` là node mang ảnh 9-slice và `panel_Box` nằm ở X = 40.

## Prompt để dán cho agent ở máy có Cocos Studio

```text
Đọc file .claude/skills/dev-ui-layout/handoff/cocos-studio-check.md rồi làm đúng theo đó.
Bạn chạy lệnh và ghi kết quả; tôi thao tác trong Cocos Studio và trả lời câu hỏi của bạn.
Mỗi lần chỉ giao cho tôi một bước, chờ tôi báo xong mới làm bước tiếp.
Không sửa code của skill, không ghi gì vào repo ui_studio, không sửa file UI nào của game.
```

## Bối cảnh

Skill `dev-ui-layout` tạo / sửa file UI `.json` (bản Cocos Studio publish) bằng công cụ, và dựng ngược file nguồn `.csd` + đăng ký vào file project `.ccs` để người dựng mở tiếp bằng Cocos Studio (lệnh `to-studio`). Trên 522 cặp file thật, file nguồn công cụ dựng giống từng byte file Cocos Studio đã lưu ở hầu hết các cặp (số hiện tại ở csd.md mục Số đo); bài kiểm này bổ sung phần không đo được bằng file: mở và Publish bằng Cocos Studio thật.

Không cần đọc thêm để làm bài kiểm này. Nếu muốn hiểu sâu: [../SKILL.md](../SKILL.md) (mục C) và [../references/csd.md](../references/csd.md).

## Cần trả lời 4 câu

1. Cocos Studio có **mở được** project chứa file nguồn do công cụ dựng không, bố cục và ảnh có hiện đúng không?
2. Không sửa gì rồi **Publish** → bản publish có giống từng byte file UI mà công cụ dùng làm gốc không?
3. Giá trị "đúng nửa" có theo đúng quy tắc ở csd.md mục Làm tròn không: file **không bị sửa** trong phiên → bản publish chép số của file nguồn; file bị **sửa + lưu** → cả file được tính lại về số chẵn?
4. Sửa một node rồi **lưu** → Cocos Studio ghi lại file nguồn khác công cụ ở những dòng nào?

## Vai trò

- **Agent**: chạy lệnh, đọc kết quả, hỏi user từng câu, ghi báo cáo.
- **User**: mọi thao tác trong cửa sổ Cocos Studio (agent không tự bấm trong Cocos Studio).

## Ràng buộc

- Chạy mọi lệnh từ **thư mục gốc repo client** (nơi có `project.json`).
- Mọi file thử nằm trong `docs/dev-ui-layout-test/` (thư mục `docs` bị gitignore). **Không** ghi vào repo `ui_studio`, **không** sửa file trong `res/` hay `src/`.
- Lúc Publish: thư mục publish phải là `res` **của project thử** (`docs/dev-ui-layout-test/project/res`). Nếu Cocos Studio đang trỏ thư mục publish sang chỗ khác (ví dụ vào repo client) → dừng, hỏi user đặt lại trước khi Publish.
- Thấy kết quả khác mong đợi → **chỉ ghi lại**, không sửa quy tắc của công cụ ở máy này. Việc sửa làm ở phiên sau, có số đo đi kèm.
- Một bước lỗi (lệnh báo `LỖI`, Cocos Studio không mở được project) → ghi nguyên văn lỗi vào báo cáo rồi dừng, không tự tìm đường vòng.

## Bước 0 — Kiểm môi trường (agent)

```bash
node -v                                                        # cần Node 16.7 trở lên
node .claude/skills/dev-ui-layout/scripts/test_ui_layout.js    # dòng cuối phải là "29 test đạt"
```

Hỏi user hai thứ, ghi vào báo cáo:

- Đường dẫn repo `ui_studio` trên máy này (thư mục chứa các project như `HeistEvent/`).
- Phiên bản Cocos Studio (xem ở Help → About).

Thiếu Node hoặc test không đạt → ghi lại và dừng.

## Bước 1 — Dựng project thử (agent)

```bash
node .claude/skills/dev-ui-layout/handoff/studio_check.js prepare --studio "<đường dẫn ui_studio>"
```

Lệnh chép project `HeistEvent` thành `docs/dev-ui-layout-test/project/`, rồi đưa vào đó 3 nhóm file:

| Nhóm | File | Dùng để |
|---|---|---|
| Đối chứng | 13 file `HeistEvent*.csd` — do chính Cocos Studio lưu, công cụ không đụng tới | biết Cocos Studio trên máy này publish file của chính nó có ra đúng bản trong repo không |
| Dựng lại từ bản publish | 4 file `ATSEvent*.csd` (Quà Tích Lũy) | file nguồn công cụ dựng ngược từ `.json` |
| Công cụ dựng từ đầu | `DevUiLayoutDemoGui.csd`, `DevUiLayoutDemoNodeSlot.csd` | node do công cụ tạo: ô chứa, ảnh 9-slice, chữ, nút, panel, chữ font ảnh (TextBMFont), Sprite |

Kết quả mong đợi: nhóm đối chứng toàn `không đổi`, 6 file còn lại `mới`, dòng "Tự kiểm" toàn `khớp`. Kết quả được ghi vào `handoff/result/0-prepare.md`.
Có dòng `CẦN XEM` hoặc `LƯU Ý` → chép vào báo cáo; vẫn làm tiếp trừ khi lệnh kết thúc bằng `LỖI`.
Chạy lại từ đầu: thêm `--force` (xóa thư mục thử cũ).

## Bước 2 — Mở project, Publish lần 1 (user + agent)

User:

1. Mở Cocos Studio → mở project `docs/dev-ui-layout-test/project/UI.ccs`.
2. **Chưa mở file nào** (nếu Cocos Studio tự mở sẵn vài tab thì cứ để, báo agent tên các tab đó).
3. Trả lời Q1, Q2 ở bảng dưới.
4. Bấm Publish (lệnh xuất bản tài nguyên vẫn dùng hằng ngày), chờ xong.

Agent:

```bash
node .claude/skills/dev-ui-layout/handoff/studio_check.js compare --label 1-publish-chua-mo-file
```

## Bước 3 — Mở từng file, Publish lần 2 (user + agent)

User:

1. Mở lần lượt 6 file: `ATSEventMainGui`, `ATSEventLayerReward`, `ATSEventNodeRewardSlot`, `ATSEventLobbyIcon`, `DevUiLayoutDemoGui`, `DevUiLayoutDemoNodeSlot`; mở thêm `HeistEventMainGui`. **Không sửa gì, không lưu.**
2. Trả lời Q3 – Q8.
3. Để nguyên các tab đang mở, bấm Publish lần nữa.

Agent:

```bash
node .claude/skills/dev-ui-layout/handoff/studio_check.js compare --label 2-publish-dang-mo-file
```

Chỗ cần nhìn kỹ ở cả hai lượt: file `DevUiLayoutDemoGui`, node `image_Tie`, giá trị `PrePosition.Y` và `PreSize.Y`. Từ sau lần kiểm 2026-11-20, file mong đợi ghi `0.1563` (trùng số file nguồn): lượt 1 và lượt 2 phải ra **19/19 file giống từng byte**. Có file nào bị liệt kê là khác thì ghi rõ lượt nào ra số nào.

## Bước 4 — Sửa một node, lưu, Publish lần 3 (user + agent)

User:

1. Trong `DevUiLayoutDemoGui`, chọn node `panel_Box`, đổi vị trí **X từ -237 thành -227** ở khung thuộc tính.
2. Lưu (Ctrl+S), rồi Publish.

Agent:

```bash
node .claude/skills/dev-ui-layout/handoff/studio_check.js compare --label 3-sua-luu-publish
```

Mong đợi: file nguồn `DevUiLayoutDemoGui.csd` chỉ khác ở các dòng của `panel_Box` (vị trí, vị trí theo %, lề); bản publish khác ở `panel_Box` và ở `image_Tie` (`PrePosition.Y`, `PreSize.Y` chuyển từ `0.1563` về `0.1562` — sau khi sửa + lưu, Cocos Studio tính lại cả file). **Mọi dòng khác bị đổi đều là phát hiện quan trọng** — báo cáo đã chép sẵn, đừng lược.

## Câu hỏi cho user

Hỏi từng câu, chép câu trả lời gần nguyên văn. Không chắc thì ghi "không chắc" kèm mô tả.

| Mã | Lúc nào | Câu hỏi | Mong đợi |
|---|---|---|---|
| Q1 | sau khi mở project | Có hộp thoại lỗi / cảnh báo nào không? Nội dung? | không có |
| Q2 | sau khi mở project | Khung Resources có 4 file `ATSEvent*.csd`, 2 file `DevUiLayoutDemo*.csd`, và trong thư mục `textures` có `demo_bg.png` cùng 9 ảnh `bp_*.png` không? | có đủ |
| Q3 | bước 3 | File nào mở lỗi? Node nào báo thiếu ảnh (ô đỏ, dấu hỏi, ảnh trống)? | không có |
| Q4 | bước 3 | 4 file `ATSEvent*`: bố cục có giống bản đã dựng tay trước đó không? Khác chỗ nào? | giống |
| Q5 | bước 3 | `DevUiLayoutDemoGui` → chọn `image_Bg2`: 9-slice có bật không, 4 mép trong khung thuộc tính là bao nhiêu? Chọn `image_Bg`: có đúng là ô 46×46 không ảnh không? | `image_Bg2` bật; Trái 20, Phải 40, Trên 10, Dưới 30. `image_Bg` 46×46, không ảnh |
| Q6 | bước 3 | `DevUiLayoutDemoGui`: `label_Info` có màu vàng không? `label_Title` và `label_Ok` có viền không? `btn_Ok` có hiện ảnh nút xanh không? `panel_Box` có là ô 120×80 ở góc trái dưới của nền `image_Bg2` không? | có cả bốn |
| Q7 | bước 3 | Cây node của `DevUiLayoutDemoGui` có đúng: `image_Bg` chứa `image_Bg2`, `image_BgTitle` (chứa `label_Title`), `image_BgInfo` (chứa `label_InfoName`, `label_Info`), `panel_Box`, `btn_Ok` (chứa `image_BtnOk`, `label_Ok`); rồi `image_Tie` ngang hàng `image_Bg`? | đúng |
| Q8 | bước 3 | Còn gì lạ không: node bị khóa, bị ẩn, tên lạ, cỡ sai…? | không |
| Q9 | bước 3 | `DevUiLayoutDemoGui`, cụm `image_BgBonus`: `label_Bonus` (TextBMFont) có hiện chữ `+2.000.000` bằng font ảnh vàng không? `image_Deco` (Sprite) có hiện ảnh nút xanh ngay bên dưới không? Khung thuộc tính của hai node có báo thiếu font / thiếu ảnh không? | hiện đúng cả hai, không báo thiếu |

Q5 quan trọng nhất trong nhóm này: nếu Trên / Dưới bị đảo (10 ↔ 30) hoặc Trái / Phải bị đảo thì quy tắc 4 mép của công cụ sai chiều.
Thêm một việc cho Q6: ẩn thử `image_BgInfo` bằng nút con mắt → cả `label_InfoName` và `label_Info` phải ẩn theo (cụm gom dưới một node cha).

## Ghi kết quả

`compare` tự ghi `handoff/result/<tên lượt>.md`. Agent viết thêm `handoff/cocos-studio-result.md` theo khuôn:

```markdown
# Kết quả kiểm bằng Cocos Studio

Ngày: … · Cocos Studio: … · Node: … · Commit client: `git rev-parse --short HEAD` · Commit ui_studio: …

## Trả lời 4 câu
1. Mở được không: …
2. Publish không sửa gì: … (đối chứng n/13, dựng lại n/4, dựng từ đầu n/2 giống từng byte)
3. Giá trị đúng nửa: lượt 1 ra …, lượt 2 ra …
4. Sau khi sửa + lưu, file nguồn khác ngoài `panel_Box`: …

## Câu trả lời của user
| Mã | Trả lời |
|---|---|
| Q1 | … |

## Bất thường và lỗi (nguyên văn)
…

## Bước nào chưa làm được, vì sao
…
```

Số liệu lấy từ các file trong `handoff/result/`, không viết theo trí nhớ. Ảnh chụp màn hình chỉ thêm khi chữ không tả được, tối đa 2 ảnh, đặt trong `handoff/result/`.

## Trả handoff về

Hỏi user trước khi đẩy. Chỉ đưa thư mục handoff vào commit:

```bash
git add .claude/skills/dev-ui-layout/handoff
git status --short            # chỉ được có file dưới .claude/skills/dev-ui-layout/handoff/ ở trạng thái đã add
git commit -m "chore (skills): dev-ui-layout Cocos Studio check results"
git push
```

Thư mục `docs/dev-ui-layout-test/` giữ nguyên trên máy này cho tới khi phiên sau xác nhận đã đọc xong kết quả (không vào git, xóa lúc nào cũng được).

## Skill nên dùng

- `dev-ui-layout` — chỉ để tra thuật ngữ và ý nghĩa các dòng `to-studio` in ra. **Không** chạy luồng tạo / sửa file của skill trong phiên này.
