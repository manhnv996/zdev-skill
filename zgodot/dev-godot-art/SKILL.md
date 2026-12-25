---
name: dev-godot-art
description: "Use when building or syncing a feature screen of the BidaMobile Godot client: porting a screen from an original Cocos Studio layout (.json), splitting a new feature's GDD mockups into .tscn files and node trees, or taking in an art folder (demo images plus split sprites) to rename assets and wire them into .tscn, including rotation and skew, 9-slice buttons, text images per language, state textures and screen animations."
---

# dev-godot-art

**Mặc định `mode: auto` trên cả Claude và Codex:** AI tự chọn theo gate, ghi quyết định và tiếp tục; chỉ chờ duyệt khi user yêu cầu `interactive` rõ ràng. Quyền/phạm vi user đã cấp thắng gate mặc định: làm đúng phần đã cho phép, không hỏi lại. Chưa có quyền hoặc thiếu nguồn thì giữ phương án an toàn, ghi task bị hoãn và làm phần độc lập. Áp dụng `AGENTS.md` đã có trong ngữ cảnh; chỉ mở khi chưa biết hoặc đã đổi. Skill/reference cùng bộ lấy từ skill root thực đang đọc.

Dựng hoặc đồng bộ UI `.tscn` từ layout legacy, mockup hoặc bộ art được cung cấp. Khi port theo art legacy, giữ sprite và số layout gốc: `layout_to_tscn.py` sinh khung, đối chiếu `layout_table.py` rồi sửa phần converter chưa hỗ trợ. Contract đã chốt art thay thế thì dùng đầu vào đó, không tự ép sprite legacy. Quy ước UI của base: `docs/framework/README.md` mục 4.

**Phạm vi:** node tree, sprite, vị trí, ẩn hiện, ảnh chữ, texture theo trạng thái, nút, hiệu ứng mở/đóng và animation của chính màn. Logic (module, gói, data) là việc của `dev-godot-feature`.

## Chọn đường

Mọi đường (port, mockup, art) và code đổi chữ/ảnh/vị trí lúc chạy theo `references/godot-ui-rules.md`; port đối chiếu thêm `references/cocos-widget-parity.md`. Chụp xong thì so từng vùng với ảnh nguồn theo `references/shot-review.md` trước khi báo xong.

Tự nhận diện đầu vào trong prompt/contract/checkpoint theo `../dev-godot-pipeline-feature/references/input-routing.md`. Art đã có thì ghép cùng nhóm UI; Phase 1/2 không bắt buộc hai phiên hay user gọi lại. Art thiếu/partial thì ghi phần chờ; art giao sau chỉ resume phần bị ảnh hưởng.

| Có gì | Đường | Đọc |
|---|---|---|
| Layout `.json` của client Cocos gốc (port) | Truy vết UI live, chọn port/reuse/skip, chuẩn hóa tên rồi converter và sửa tay | `references/port-ui.md`, `references/cocos-widget-parity.md`, `references/godot-ui-rules.md`, sau đó skill này |
| Feature mới, mới có GDD + mockup | **Phase 1:** tách mockup thành danh sách file `.tscn`, cây node, dựng graybox bằng UI chung của base | `references/new-ui-split.md` |
| Feature mới, art gửi folder (ảnh demo + ảnh tách) | **Phase 2:** kiểm kê, đổi tên ảnh, đặt vào `game/assets/features/[<nhóm>/]<id>/`, gắn vào `.tscn` đã có từ Phase 1, rồi ảnh theo trạng thái, theo ngôn ngữ | `references/art-intake.md` |

Tên file/class/root của **cả port và new** dùng chuẩn feature-first: `ui/<prefix>_<vai_trò>.tscn` + `.gd`, class/root tương ứng; id dài viết tắt theo mục 3 của `references/new-ui-split.md`. Port không bắt buộc 1-1, không giữ tên `gui...` hoặc class Cocos lệch layout chỉ để giống nguồn; bảng mapping theo `references/port-ui.md`. Node con mặc định giữ tên gốc khi port để đối chiếu, đổi có lý do thì cập nhật bind và ghi mapping.

## Chế độ

| Chế độ | Khi nào | Làm gì |
|---|---|---|
| `interactive` | user yêu cầu rõ ràng | Làm ngay phần đồng bộ an toàn (node, sprite, toạ độ theo bảng), rồi trình đề xuất có mã `A1` (chắc), `B1` (cần chốt), `C1` (user thêm), chờ trả lời theo mã |
| `auto` | mặc định, hoặc prompt có `mode: auto` | Tự chọn theo bảng gate, ghi `## Quyết định của agent` và bảng "Khác bản gốc" vào `docs/features/[<nhóm>/]<id>/dev-status.md` (chưa có thì tạo theo `dev-godot-feature/references/doc-templates.md`) |
| `audit` | prompt nói "chỉ audit", "chưa sửa" | Không sửa file, chỉ báo việc sẽ làm và đề xuất |

## Gate

| ID | Quyết định | Tự chọn khi auto | Bằng chứng | Rủi ro |
|---|---|---|---|---|
| R1 | Tên node con, không gồm root | Mặc định giữ tên node con gốc (`btn_Close`, `image_Bgr`, `label_Time`) để đối chiếu; đổi loại/vai trò có lý do thì ghi mapping và sửa bind. Root theo class Godot đã chuẩn hóa. Bật unique_name_in_owner cho node code dùng, biến `_btn_close`; node thêm như skew/patch có hậu tố tương ứng | layout, mapping | thấp |
| R2 | Layout/node bỏ hoặc reuse | Theo trace ở `references/port-ui.md`: chỉ bỏ UI/subtree không dùng có bằng chứng, không loại do ẩn ban đầu hay grep thiếu literal. Reuse/gộp/tách có lý do, giữ đủ flow/state; ghi mapping và "Khác bản gốc" | call chain/config/layout tại SHA cố định | thấp |
| R3 | Ảnh chữ theo ngôn ngữ (`x.png` có `x_en.png`, `x_th.png`…; gốc gọi `fr.Localization.resByLang`) | Chép đủ bản ngôn ngữ (thêm vào list `tools/art/legacy/<id>.txt`), `.tscn` gắn bản Việt; code nạp qua `LegacyArt.frame_by_lang` / `file_by_lang` (ảnh feature mới: `load(LegacyArt.path_by_lang(path))`) ở chỗ gốc gọi `resByLang`, ảnh khác cỡ thì đổi cỡ node quanh điểm neo. Không tự viết hàm chọn riêng trong feature | call `resByLang` trong code gốc, plist, folder textures | thấp |
| R4 | Texture đổi theo trạng thái (`_active/_done/_lock`…) | Làm khi code GUI gốc có đổi theo state; không có bằng chứng thì không làm, ghi đề xuất | code GUI gốc | thấp |
| R5 | Nút màu hay kiểu chưa có trong `PopupButton` | `Button` flat + `NinePatchRect` con dùng sprite gốc, chữ là `Label` con. Không sửa base | layout | thấp |
| R6 | Hiệu ứng mở/đóng, animation lặp (`runAction` trong GUI gốc), helper định dạng (`Utility.milToRemainTimeFormat2`) mà base chưa có | Port bằng `Tween` trong script màn, đúng thời gian và giá trị gốc. Helper định dạng lấy ở `Utility` (đã đủ hàm thuần của `Utility.js`). Hiệu ứng chưa có trong `ActionGame` thì viết trong feature, ghi đề xuất cho base (G8 của `dev-godot-feature`: không sửa ngoài folder feature) | code GUI gốc `file:dòng` | thấp |
| R7 | Màn gốc khác hẳn khung mẫu (không có `PopupFrame`, không có nút của mẫu) | Theo layout gốc, bỏ phần của mẫu. Test đang bấm nút của mẫu: sửa theo màn mới. Key chữ chỉ màn mẫu dùng: xoá khỏi `vi.json`. Doc mock tả màn mẫu: sửa cột "Màn mong đợi". Logic mẫu trong module: không sửa, báo cho task module | layout | thấp |
| R9 | Logic dựa vào phần game Godot chưa có (vị trí icon lobby, `PoolFunction` của hệ khác) | Giá trị tạm có comment nguồn gốc, ghi gap G9 (`dev-godot-feature`) | code gốc | thấp |
| R8 | Lệch không tránh được (font, hiệu ứng chưa có) | Cách gần nhất, ghi "Khác bản gốc" kèm ảnh so | ảnh chụp | trung bình |

## Cách làm

1. **Phạm vi:** đọc `references/port-ui.md`, lập mapping entry point/controller/layout → quyết định → tên Godot trước. Đọc layout và controller thực tại ref/SHA đã chốt; không suy file JSON từ class hoặc ngược lại. Chỉ layout đã chọn port mới chạy tool; reuse dùng scene có sẵn, skip không tạo scene/task/asset. File đích là `game/scripts/[<nhóm>/]<id>/ui/<prefix>_<vai_trò>.tscn` + `.gd`, không lấy tên class Cocos làm chuẩn.
2. **Bảng node:**

   ```sh
   python -B tools/feature/layout_table.py <layout.json> > .local/tmp/<Gui>.md
   ```

   Bảng có left, top, cỡ, pivot (px Godot, trong cha), xoay hoặc skew, ảnh, chữ (cỡ đã nhân k), cờ (giữa theo %, bám mép, chạm, ẩn, 9-slice), và frame còn THIẾU. Dựng theo số trong bảng, không tính tay.
3. **Frame:** thêm các frame THIẾU vào `tools/art/legacy/<id>.txt` (mỗi dòng một frame, comment node dùng), rồi:

   ```sh
   python -B tools/feature/pull_frames.py --list tools/art/legacy/<id>.txt [--client "$BIDA_LEGACY_CLIENT"] [--branch-res .local/tmp/legacy/<nhánh>]
   $G --headless --path game --import
   ```

   Chỉ frame layout dùng. Frame chỉ có ở nhánh feature: `git -C <C> archive <nhánh> res/content/<x> | tar -x -C .local/tmp/legacy/<nhánh>` rồi truyền `--branch-res`. Tool cần pillow, numpy: chạy `python` thường (không `-I`, vì `-I` bỏ qua package cài ở user site), hoặc `uv run --with pillow --with numpy python`.
4. **Dựng `.tscn`.** Port: sinh khung bằng converter rồi sửa theo các dòng `SỬA TAY` nó in ra; quy tắc dưới đây là thứ converter đã làm, dùng để kiểm và sửa tay:

   ```sh
   python -B tools/feature/layout_to_tscn.py <layout.json> --name <ClassGodotĐãChuẩnHóa> -o game/scripts/[<nhóm>/]<id>/ui/<tên_đích_đã_chốt>.tscn
   ```

   - **Root:** tên khớp class Godot. Gui: Control full rect, script extends BaseScreen; Layer/Slot/Icon: sửa khung converter theo vai trò/cỡ, script extends BaseView. Không giữ root full rect của tool cho mọi component.
   - **Thu theo bề ngang màn:** grep cả thư mục tính năng gốc (`scaleBgrTo|checkFitScreen|winSize`), mỗi chỗ một dòng đối chiếu (đã port bằng `HudStyle.fit_to_width` ở `file:dòng`, hay bỏ kèm lý do) trong spec, gồm popup, màn hướng dẫn, lớp con; node bám mép dời ở cả màn hẹp (`references/cocos-widget-parity.md` dòng "Thu theo bề ngang màn"); converter không tự làm.
   - **Layer gốc 1136x640** thành `Control` 1278x720 đặt giữa màn (anchor 0.5, offset ±639, ±360), vì màn Godot rộng hơn (canvas cao 720, rộng 1080..1440 theo tỉ lệ máy, `App.fit_screen_ratio`). Node cờ "bám mép" dùng anchor mép tương ứng của màn, không đặt toạ độ tuyệt đối.
   - **Node con của Layer có cờ "cỡ theo % cha"** (nút phủ cả màn `btn_Hide`, nền tối): bản gốc giãn theo cả màn, nên đặt thẳng dưới root với anchor theo đúng % đó (1, 1 là full rect), không đặt trong Layer giữa màn.
   - **Vị trí:** `offset_left/top` = left/top của bảng, `offset_right/bottom` = left + w, top + h; `pivot_offset` = pivot của bảng.
   - **Xoay:** `rotation` = độ gốc đổi radian, cùng dấu. `RotationSkewX`/`Y` lệch dưới 0,01° (Cocos Studio lưu `31.3039`/`31.3033`) vẫn là xoay; `layout_table.py`/`layout_to_tscn.py` đã dùng ngưỡng này (`is_rotation`), node sửa tay cũng theo.
   - **Skew** (bảng ghi "skew"): `Node2D` cha `<tên>_Skew` đặt ở tâm node, `rotation` = độ Y, `skew` = độ (X − Y), đổi radian cùng dấu (Cocos quay trục x theo RotationSkewY, trục y theo RotationSkewX); node con căn giữa trên cha đó.
   - **Ảnh:** `TextureRect`, `expand_mode = 1`, texture `res://assets/legacy/frames/<tên>`.
   - **9-slice:** `NinePatchRect` cỡ px gốc, `scale` = (1.125, 1.125); margin trái = `Scale9OriginX`, trên = `Scale9OriginY`, phải = rộng ảnh − OriginX − Width, dưới = cao ảnh − OriginY − Height.
   - **Chữ:** `Label` (cỡ theo bảng, màu, `outline_size`, bóng), node `text_*` là `RichTextLabel` + `Tr.bbcode()`. Chữ trong layout gốc là chữ giữ chỗ không dấu: chữ thật lấy theo code gốc qua `Localization.text` (`dev-godot-languagetool`).
   - **Chạm:** node không có cờ "chạm" đặt `mouse_filter = 2` (IGNORE), để chạm lọt như bản gốc. Nút phủ cả màn (`btn_Hide`) giữ STOP.
   - **Ẩn:** cờ "ẩn" thì `visible = false`.

   ```sh
   $G --headless --path game res://framework/dev/resave.tscn -- res://scripts/[<nhóm>/]<id>/ui/<màn>.tscn
   ```
   - **Kiểu nút:** nút gốc có 9-slice mà cỡ node bằng cỡ ảnh thì `TextureButton` là đủ; cỡ khác ảnh thì `Button` flat + `NinePatchRect` con (R5).
5. **Script:** stem .gd/.tscn, class_name và root theo mapping chuẩn; cập nhật load/preload, ext_resource, registry, module, mock/test/launcher/docs, không để runtime trỏ tên cũ. `@onready var _btn_ok: Button = %btn_Ok` có kiểu cho node dùng; localize/bind_button theo gốc. Hiệu ứng theo R6; Gui đóng chạy tween xong mới super.hide_gui(), test chờ đủ tween. Component theo vòng đời Control phù hợp.
6. **So ảnh:**

   ```sh
   python -B tools/cocos_render/render.py <layout.json> .local/tmp/ref_<Gui>.png --res <res client> [--text label_X="chữ thật"]
   for W in 1080 1280 1440; do
     $G --path game --resolution ${W}x720 res://framework/dev/feature_runner.tscn -- --feature=<id> [--scene=res://...tscn] [--data=<dataId>] --shot=<png tuyệt đối _$W> --shot-t=1.5 --fit
   done
   ```

   **Ba bề canvas** 1080 (tỉ lệ 1,5: iPad, cửa sổ hẹp), 1280 (16:9), 1440 (2:1, cửa sổ rộng hơn chỉ thêm viền đen), vì `feature_runner` đặt khung như game thật (`App.fit_screen_ratio`); một bề duy nhất không chứng minh bố cục. `--fit` kiểm chữ tràn khung, bị cắt, ra ngoài màn, đè nhau và nhấp nháy cỡ chữ (`TextFit`), in `FEATURERUNNER FIT <ảnh>: <lỗi>` khi có lỗi và `FEATURERUNNER FIT OK <ảnh>` khi đạt (thiếu dòng OK là chưa kiểm: nhánh godot chưa có `--fit`); node cố ý vẽ chữ lố khung đặt metadata `fit_ignore = true` kèm comment lý do. Nhiều màn/trạng thái thì `--shots=res://tests/features/[<nhóm>/]<id>/shots.json --fit` (một lần mở) cho mỗi bề. **Đọc cả hai ảnh**, so vị trí, cỡ, xoay, màu chữ. Feature mới có art của `gui-art-gen`: chụp trạng thái `recompose.state` của `gui_manifest.json` ở ba bề rồi đo bằng `python -B <skill root>/scripts/art_check.py --gui <folder GUI> --shot <ảnh 1080> --shot <ảnh 1280> --shot <ảnh 1440> [--lib "$ART_REPO_DIR"]`. Script đặt ảnh ghép lại `_preview_recomposed.png` lên ảnh chụp, báo layer thiếu, khác màu, sai cỡ hoặc lệch, và ghi `<ảnh>_art.png` (khung đỏ là lỗi). Mỗi ảnh phải có dòng `ART OK`; `ART CHƯA KIỂM` (bàn giao chưa có `recompose.layers`) là chưa kiểm: xin đóng gói lại art. Mock của ảnh chụp phải cùng dữ liệu với ảnh ghép (icon nhiệm vụ, phần thanh tiến độ, số); layer đổi theo dữ liệu mà mock không dựng lại được, hoặc layer cố ý khác art, dùng `--skip <asset>=<lý do>`. Trạng thái khác so bằng mắt với `_preview_<state>.png`, không so với mockup của design. Script không bắt được thành phần art không xuất sprite (việc của `_recompose_compare.png` bên art). Lệch thì sửa rồi chụp lại.

   **So từng vùng (bắt buộc, mọi đường):** sau các kiểm trên, cắt từng vùng (tiêu đề, ô, nút, chữ trên ảnh nền) của ảnh nguồn và ảnh chụp bằng `python -B <skill root>/scripts/shot_compare.py pair` (phóng to, lưới 10 px), lập bảng Phần tử | Nguồn | Trong game | Lệch | Xử lý, sửa và chụp lại tới hết dòng lệch; ảnh art nghi sai cỡ thì `shot_compare.py bbox` so vùng có hình, không so canvas; đặt node vào màn có sẵn thì soát node đang ẩn cùng vùng bằng `tools/feature/node_overlap.gd`. Cách làm và danh sách soát: `references/shot-review.md`. Không kết luận "giống nguồn" từ ảnh toàn màn.

   **Gallery cho user soát nhanh (bắt buộc, trong chính task):** mỗi trạng thái của màn vừa dựng/sửa có mục trong `shots.json` (chỗ cắm vào màn của tính năng khác như shop, lobby, popup event: mục `capture` chạy script cảnh của `capture_run.gd`; hiệu ứng chuyển động có đường đi/thời gian/số lượng: mục `gif`), rồi `python -B tools/feature/screens.py <id> --only "<mục>" --fit --widths 1080,1440,1280` ghi ảnh vào `docs/features/[<nhóm>/]<id>/screens/` (gitignore, ghi đè; `../dev-godot-mock/references/screens.md`). Ảnh so chỉ nằm ở `.local/tmp` là task chưa xong.
   Sửa theo góp ý chơi thử: tái hiện trước ở đúng cỡ cửa sổ người chơi báo, rồi kiểm lại ở ba bề. Test xanh hay một ảnh chụp không chứng minh đã sửa.
   Đổi font, theme, frame hay helper vẽ dùng chung (kể cả chép font mới từ bản gốc): chụp lại feature đang làm; màn của feature khác
   chỉ chụp khi phần vừa đổi thật sự vẽ trên đó (`python -B tools/feature/screens.py --all --check` để tìm, rồi kiểm đúng hàm/tài
   nguyên đã đổi; `../dev-godot-mock/references/screens.md`).

   Ngưỡng: sprite trùng (lệch ≤ 2 px). Chữ dùng font Godot nên rộng lệch ≤ 10 %, cao lệch ≤ 3 px là được, không bù offset tay. Lớn hơn thì kiểm lại cỡ chữ, font, căn lề.
7. **Test:** màn mở được với mock, mọi `%` node có mặt (sai tên thì lỗi lúc load), mỗi nút gọi đúng việc, hiệu ứng mở chạy xong thì màn ở trạng thái cuối.
8. **Báo lại:** file đã đổi, frame đã tách, ảnh `new`/`changed` trong gallery (`screens.md`), bảng so từng vùng với nguồn (`references/shot-review.md` bước 4), bảng "Khác bản gốc", quyết định (auto) hoặc đề xuất có mã (interactive).

## Đồng bộ khi layout gốc đổi

Chạy lại `layout_table.py` trên bản mới và bản cũ (`git show <commit cũ>:...`), so node thêm/xoá/đổi tên/đổi số qua mapping nguồn → đích. Sửa đúng scene đã chuẩn hóa, không dựng lại cả màn hoặc đổi file/class theo tên legacy mới. Node đã đổi tên có chủ ý giữ mapping; node cần đổi cập nhật cả bind/@onready và test. Rà lại đường dùng trước khi thêm layout mới vào phạm vi port.

## Verify

```sh
$G --headless --path game --import
$G --headless --path game --script res://tests/features/run.gd -- --only=<id>
grep -c "unique_name_in_owner" game/scripts/[<nhóm>/]<id>/ui/<màn>.tscn
$G --headless --path game -s <repo>/tools/feature/font_probe.gd -- --scenes=res://scripts/[<nhóm>/]<id>/ui/<màn>.tscn,...
python -I tools/feature/stretch_probe.py --scenes=game/scripts/[<nhóm>/]<id>
python -I tools/feature/label_grow_probe.py --scenes=game/scripts/[<nhóm>/]<id>
python -I tools/feature/label_align_audit.py --scenes=game/scripts/[<nhóm>/]<id>
python -I tools/feature/list_probe.py --scripts=game/scripts/[<nhóm>/]<id> [--cocos-repo=<repo Cocos> --cocos-ref=<SHA> --cocos-path=<thư mục feature>]
```

`git status`: chỉ `game/scripts/[<nhóm>/]<id>/`, `game/tests/features/[<nhóm>/]<id>/`, ảnh feature mới trong `game/assets/features/[<nhóm>/]<id>/`, `game/devmock/[<nhóm>/]<id>/` (doc mock, `.uid` do `--import` sinh), frame **mới** trong `game/assets/legacy/frames/` (không sửa frame có sẵn), `tools/art/legacy/<id>.txt`, `docs/features/[<nhóm>/]<id>/` (ảnh màn hình trong `screens/` không track). Tool Python chạy bằng `python -B` để không sinh `__pycache__`.

## Lỗi thường gặp

| Lỗi | Đúng |
|---|---|
| Giữ file/class UI lệch chuẩn vì legacy đặt vậy, hoặc convert cả folder | Trace UI live rồi đặt tên feature-first, có bảng nguồn → đích; chỉ convert layout đã chọn |
| Đổi mọi node con chỉ cho đẹp (`btn_Close` → `Close`) | Mặc định giữ tên node để so số/bind; đổi loại/vai trò có lý do thì ghi mapping và cập nhật bind |
| Tính toạ độ tay, viết script tạm để sinh `.tscn` | Port: `layout_to_tscn.py`; sửa tay theo bảng `layout_table.py` |
| Tách cả plist | Chỉ frame bảng ghi THIẾU |
| Toạ độ tuyệt đối cho node giữa theo % hay bám mép | Anchor |
| Đổi skew thành xoay, hoặc bỏ | `Node2D` cha có `skew` |
| Để chữ giữ chỗ không dấu của layout | Chữ thật qua `Localization.text` |
| Node ảnh chặn chạm của nút bên dưới | `mouse_filter = 2` cho node không chạm |
| So `RotationSkewX == RotationSkewY` tuyệt đối, ra `_Skew` cho node chỉ xoay lệch chữ số lẻ | Lệch dưới 0,01° là xoay (`layout_table.is_rotation`) |
| Giữ thứ tự vẽ theo zOrder gốc mà để Control vùng nhấn rộng (vùng chạm bản đồ, nền) nằm trên nút; test chỉ gọi `pressed.emit()` nên không thấy | Cocos chỉ chặn chạm ở widget bật touch, Godot thì Control nào trên cùng có `mouse_filter` STOP/PASS nhận trước: đặt nút sau lớp đó hoặc thu vùng nhấn; test bấm thật bằng `push_input` (godot-ui-rules mục 4) |
| Sửa `PopupButton`, `ActionGame` của base cho đủ kiểu | Dựng trong feature, ghi đề xuất |
| Quên `resave.tscn`, `--import` | Chạy cả hai trước khi test |
| Chụp ảnh nhưng không mở ra xem | Đọc ảnh, so với ảnh dựng lại màn gốc |
| Xem ảnh toàn màn rồi báo "giống nguồn"; thu ảnh art theo tỉ lệ canvas; đặt nút vào màn có sẵn chỉ nhìn ảnh lúc đó (Cocos IAA update 4: chữ trong nút cao 5 px, thẻ hụt 10 %, nút đè thanh nhiệm vụ đang ẩn) | Cắt từng vùng, lập bảng lệch, `bbox` vùng có hình, `node_overlap` cả node ẩn (`references/shot-review.md`) |
| Ảnh mới chưa `git add` trong khi `.tscn` (kể cả node đang ẩn) trỏ tới: máy khác nạp lỗi | `git status` trước commit: mọi `ext_resource` của scene đổi có trong git |
| Ảnh so để ở `.local/tmp` rồi báo xong task UI, gallery `screens/` trống tới B-QA | Mục `shots.json` + `screens.py --only` trong chính task (bước 6) |
| Tự nhích chữ trên nhãn/pill/nút 1 px "cho cân" khi chưa đo; đặt chữ theo tâm cả ảnh nền có mũi nhọn/gờ | Tâm thân nền, bù dấu chỉ sau khi đo ảnh chụp (`references/godot-ui-rules.md` mục 3) |
| Khung co giãn (nền, viền sáng, nút dài) làm bằng `TextureRect` đổi `size`/`scale`, hoặc `NinePatchRect` lề 0 (port: `setCapInsets(cc.rect(0, 0, 0, 0))` chép thành lề 0): ảnh méo, góc bo bị kéo | 9-slice đủ bốn lề (capInsets rỗng của Cocos là 1/3 ảnh), viền ở scale K, khung nhỏ hơn tổng hai lề thì co lề như Cocos (`HudStyle.nine`); `tools/feature/stretch_probe.py`, crop phóng to góc ảnh chụp (`references/godot-ui-rules.md` mục 2, 4) |
| Chữ thật dài hơn chữ giữ chỗ, hay dòng chữ cao hơn khung chữ của layout: Label nở sang phải, xuống dưới, chữ trong nút lệch (BIDA-898) | `grow_*` theo căn dọc hoặc điểm neo, `tools/feature/label_grow_probe.py` (`references/godot-ui-rules.md` mục 3, 4) |
| Chữ nằm lệch lên mép trên khung (dải ngày, giờ đếm ngược) trong khi gốc căn giữa | RichTextLabel bỏ `fit_content`, `vertical_alignment` theo `VerticalAlignmentType`; `tools/feature/label_align_audit.py` (`references/godot-ui-rules.md` mục 3, 4) |
| Chữ một dòng tụt xuống mép dưới khung (bong bóng dải lobby Quà Tích Lũy, user 2026-12-15): port `Utility.setTextLabel(label, text, true, ...)` (`ignoreContentAdaptWithSize(true)`) mà giữ `autowrap` của label layout; chữ dài hơn bề ngang layout làm Godot nới cao label theo số dòng ngắt và không tự thu lại, khung một dòng giữ chiều cao đã nới | Tắt `autowrap` trước khi gán chữ, giữ chiều cao layout (`ATSEventView.fit_label`); test chiều cao, tâm dọc, số dòng sau khi gán chữ dài nhất (`references/godot-ui-rules.md` mục 3) |
| Chữ hiện dần (alpha của màu chữ 0 → 1) mà viền, bóng vẫn đục: viền hiện trước nội dung (bảng tên bản đồ CLB, user 2026-12-15) | Opacity Cocos áp cho cả chữ, viền, bóng: helper vẽ chữ nhân alpha viền theo alpha chữ (`HudStyle.faded_outline`, đã có trong `HudStyle.text`, `OnlineStyle.line`, `ShopArt.text`); helper mới làm như vậy |
| Port ảnh layout có Size khác ảnh (không Scale9) mà đổi về cỡ ảnh cho "khỏi méo" | Cocos cũng kéo theo Size: giữ Size, ghi lý do cho `STRETCH RECT` (`references/cocos-widget-parity.md` mục Ảnh) |
| Gán `texture` khác cỡ mà giữ khung cũ; pivot mặc định (0, 0) cho node có scale; chữ dưới Node2D/CanvasLayer không có theme; căn chữ hay vị trí bằng mắt; `z_index` trong UI | Theo `references/godot-ui-rules.md`, kiểm bằng `font_probe.gd` và test vị trí |
| Sửa tay offset của node có `scale` khác 1 mà trừ `pivot × scale` (bù scale hai lần): icon lệch khỏi ô `(scale − 1) × pivot` | Offset theo khung chưa scale, kiểm tâm toàn cục (`references/godot-ui-rules.md` mục 1) |
| Danh sách theo dữ liệu dựng hết mọi slot trong `VBoxContainer` (port `cc.TableView` thành VBox): màn đứng khi mở, tốn bộ nhớ | `CellTableView`, chỉ dựng ô trong khung (`references/godot-ui-rules.md` mục 1, `docs/framework/README.md` mục 4a) |
