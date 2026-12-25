---
name: dev-godot-languagetool
description: Use when adding or choosing localization keys and Vietnamese text for a feature in the BidaMobile Godot client (Localization.text, feature vi.json, vi.po shared keys, dev-status Localization Keys table), including deciding whether to reuse an existing key or create a new one.
---

# dev-godot-languagetool

**Mặc định `mode: auto` trên cả Claude và Codex:** AI tự chọn theo gate, ghi quyết định và tiếp tục; chỉ chờ duyệt khi user yêu cầu `interactive` rõ ràng. Quyền/phạm vi user đã cấp thắng gate mặc định: làm đúng phần đã cho phép, không hỏi lại. Chưa có quyền hoặc thiếu nguồn thì giữ phương án an toàn, ghi task bị hoãn và làm phần độc lập. Áp dụng `AGENTS.md` đã có trong ngữ cảnh; chỉ mở khi chưa biết hoặc đã đổi. Skill/reference cùng bộ lấy từ skill root thực đang đọc.

Chọn/tạo key localization và cập nhật bảng `status-draft` cho feature Godot. Không thực hiện `excel-commit` hay ghi `language_main.xlsx`: chữ riêng feature nằm ở `vi.json`. Quy ước chữ của base: `docs/framework/README.md` mục 6.

## Chế độ

`interactive` (chỉ khi user yêu cầu): trình bảng key (dùng lại / mới) rồi chờ chốt. `auto` (mặc định, hoặc prompt có `mode: auto`): tự chọn theo bảng gate, ghi `## Quyết định của agent` vào `dev-status.md` (bảng `| Gate | Chọn | Vì sao | Bằng chứng | Rủi ro |` như `dev-godot-feature`). Không để câu hỏi bỏ ngỏ.

## Gate

| ID | Quyết định | Tự chọn khi auto | Bằng chứng | Rủi ro |
|---|---|---|---|---|
| L1 | Dùng lại key nào | Theo thứ tự ưu tiên ở mục dưới | `vi.json`, `vi.po`, đếm nơi dùng trong client gốc | thấp |
| L2 | Chữ gần giống nhưng khác (dấu câu, hoa thường, "lần"/"lượt") | Chỉ khác dấu câu ở cuối (`!`, `.`, `:`) hoặc hoa thường: dùng lại key chung, ghi chữ thật vào bảng. Khác từ: key mới | — | thấp |
| L3 | Tên key mới | `<id>_<nghĩa ngắn>` snake_case. Port: giữ phần tên key gốc (`hawk_eyes_title` → giữ nếu đã có tiền tố `<id>_`, không thì `<id>_<key gốc>`) | — | thấp |
| L4 | Gắn chữ vào UI | Không làm, trừ khi prompt yêu cầu. Báo key cho task UI | — | thấp |

## Thứ tự ưu tiên key (L1)

Tìm theo **nội dung chữ**, không theo tên key.

1. **Key riêng của feature:** `game/scripts/[<nhóm>/]<id>/i18n/vi.json` đã có chữ đó → dùng lại.
2. **Key chung trong `game/data/i18n/vi.po`:** tên không có tiền tố của feature nào (`ok_text`, `close_text`, `day_text`, `globale_event_end_text`…), hoặc được nhiều feature của client gốc dùng (`club_notify_err_normal` dùng ở 18 folder). Không chắc thì đếm số folder feature của client gốc dùng key:

   ```sh
   git -C <C> grep -l '"<key>"' master -- src/game | sed -E 's#^master:src/game/(event/)?([^/]+)/.*#\2#' | sort -u
   ```

3. **Key riêng của feature khác:** tên có tiền tố của một feature (`mg_`, `bpc_`, `rh_`, `quest_`…) và chỉ feature đó dùng (lệnh trên ra 1 folder, ví dụ `bpc_end_pass_info` chỉ ở `bpcustom`). **Không mượn**, dù chữ trùng nguyên văn: chữ đó thuộc feature kia và có thể đổi theo nó. Có key chung cùng nghĩa thì dùng key chung, không thì tạo key mới.
4. **Key mới** trong `vi.json` của feature, tên theo L3.

Repo client gốc có thể đang ở nhánh khác: đếm trên `master`. Port feature ở nhánh riêng thì tra thêm nhánh đó.

Port: tra key gốc mà code gốc gọi (`fr.Localization.text("<key>")`). Key gốc có trong `vi.po` và là key chung thì dùng lại nguyên tên. Key gốc riêng của feature thì thành key mới trong `vi.json`, chữ lấy từ `C/res/localize/lang_vi.json`.

## Chữ

- **Placeholder:** `{tên}`, giữ tên gốc: `@num@` → `{num}`. Gọi `Localization.text(key, {"num": n})`. Key chung có sẵn placeholder thì dùng đúng tên trong chữ của nó.
- **Thẻ màu** `<color = #FFFF00> {num} </color>`: chỉ dùng khi node hiện chữ là `RichTextLabel` (`bbcode_enabled`), gán `Tr.bbcode(Localization.text(...))`. `Label` sẽ in nguyên thẻ. Port: node gốc tên `text_*` (CustomRichText) → `RichTextLabel`; node `label_*` → `Label`, không thẻ màu.
- Tiếng Việt có dấu đầy đủ. Không viết chữ tiếng Việt trong `.gd` (bộ kiểm cũ bắt).

## Ghi file

- `vi.json`: **chỉ chèn dòng mới** trước `}` cuối, thêm dấu phẩy cho dòng trước, giữ tab và thứ tự. Không đọc rồi ghi lại cả file. Key đã có thì không ghi đè.
- Không sửa `game/data/i18n/vi.po`, `tools/i18n/`, `lang_vi.json` gốc. Thấy key sai, trùng trong đó thì báo, không sửa.
- Feature mẫu `sample_event` là khuôn của `new_feature.py`: key và test thêm vào nó sẽ sang mọi feature sinh sau. Chỉ thêm khi feature mẫu thật sự dùng; prompt yêu cầu thẳng thì vẫn làm, ghi rủi ro này vào bảng quyết định.

## Bảng Localization Keys

Trong `docs/features/[<nhóm>/]<id>/dev-status.md`, mục `## Localization Keys`. Chưa có file thì tạo file chỉ có tiêu đề, mục này và (ở `auto`) mục `## Quyết định của agent`. Chưa có mục thì thêm mục. Có bảng rồi thì merge theo key, không tạo mục thứ hai.

```markdown
## Localization Keys

### Key dùng lại (không thêm vào vi.json)
| Key | Chữ hiện có | Nguồn | Dùng ở |
|---|---|---|---|
| `close_text` | Đóng | `vi.po` (key chung) | nút đóng popup |

### Key mới (`scripts/[<nhóm>/]<id>/i18n/vi.json`)
| Key | Chữ VI | Dùng ở | Đã thêm |
|---|---|---|---|
| `<id>_turns_left` | Còn {num} lượt | dòng lượt còn lại | ✅ |
```

Key chung của `vi.po` được xem là `N/A` của bản gốc: không cần thêm ở đâu.

## Verify

```sh
$G --headless --path game --script res://tests/features/run.gd -- --only=<id>     # có test_feature_strings
$G --headless --path game --script res://tests/test_i18n.gd                        # bộ kiểm cũ: không có chữ Việt trong .gd
```

- Mỗi key mới có test gọi `Localization.text(key, args)` ra đúng chữ mong đợi.
- `git diff` của `vi.json` chỉ có dòng mới.

## Lỗi thường gặp

| Lỗi | Đúng |
|---|---|
| Mượn key riêng của feature khác vì chữ trùng nguyên văn | Key chung, hoặc key mới |
| Tìm key theo tên | Tìm theo nội dung chữ |
| Giữ `@num@` | `{num}` |
| Thẻ màu trên `Label` | `RichTextLabel` + `Tr.bbcode()`, hoặc bỏ thẻ |
| Ghi lại cả `vi.json` bằng `JSON.stringify`/`json.dumps` | Chèn dòng |
| Bảng key chỉ ở trong báo cáo | `dev-status.md` mục Localization Keys, chia hai phần |
| Ghi Excel | Bản Godot không có bước này |
