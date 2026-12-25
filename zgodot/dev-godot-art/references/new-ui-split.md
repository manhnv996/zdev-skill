# Phase 1: GDD + mockup → danh sách file UI và cây node (feature mới)

Dùng khi feature **mới** chỉ có GDD và mockup, chưa có art. Kết quả là bảng file `.tscn`, cây node từng file và graybox dựng được ngay. Art về sau thì sang `art-intake.md` (Phase 2).

**Mục 3 Tên file** dùng chung cả port/new (user chốt 22/10). Port chọn UI live và mapping theo `port-ui.md`, rồi converter theo SKILL.md; các rule suy UI từ GDD dưới đây dành cho feature mới, không dùng để tạo thêm màn không có trong hành vi nguồn.

Rule rút từ cách lead dev Cocos cắt Streak Championship (nhánh client `build182_update_streakchampionshipevent`), đối chiếu `monthlygratitude` (MG), `royalstickcollection` (RSC), `rankingsessionevent` (RSE) trên `master`. Bằng chứng ghi `Layout:node` (layout `res/content/<event>/`, bỏ tiền tố `SCEvent`) hoặc `File.js:dòng`.

Dựng scene, đặt chữ, ảnh, pivot và kiểm theo `godot-ui-rules.md`.

User đã chốt (2026-10-20):
- Tên file: "tên feature ngắn thì dùng đủ id (`ui/<id>_main_gui.tscn`); tên dài (như streak championship event) thì viết tắt chữ cái đầu như tiền tố class (`StreakChampionshipEvent` → `SCEvent` → `ui/sc_event_main_gui.tscn`)".
- Tên node: "Cocos t đang đặt tên dựa trên loại node, thường dùng là image_ (ImageView/Sprite), btn_ (Button), label_/text_ (Label/RichText/Font bitmap) → nếu loại node trong godot kiểu khác thì có thể đổi lại nhưng vẫn chung format tiền tố (2 loại btn_ và label_/text_ nên giữ)".
- Popup có art riêng thì dựng theo khuôn nhóm nền của Cocos (nền + nhóm con); chưa có art thì graybox bằng `PopupFrame`, `PopupButton` của base.
- Port feature cũ vẫn theo converter; file này chỉ cho feature mới dev thẳng trên Godot.

## 1. Đọc GDD

| Nguồn | Cách đọc |
|---|---|
| `.docx` | Chữ và vị trí ảnh: script dưới. Ảnh nhúng ra `.local/tmp/<id>/gdd/`, rồi **Read từng ảnh**. Ảnh giữ làm mockup thì `dev-godot-feature` A1 chép vào `docs/features/[<nhóm>/]<id>/design/mockups/` |
| `.html` mockup | Read source: mỗi màn thường là một khối (`data-s="..."`, `<section>`). Cần nhìn thì chụp bằng trình duyệt headless. Mockup HTML là phác: bố cục cuối theo art (Streak: mockup vẽ title giữa trên, bản thật bám góc trái) |
| Ảnh mockup rời | Read ảnh |

```sh
python -B - "<gdd.docx>" .local/tmp/<id>/gdd <<'EOF'
import os, sys, docx
sys.stdout.reconfigure(encoding="utf-8")  # Windows: chữ Việt ra cp1252 thì lỗi
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = docx.Document(src)
rels = {k: r for k, r in d.part.rels.items() if "image" in r.reltype}
n = 0
for p in d.paragraphs:
    for blip in p._p.xpath(".//a:blip/@r:embed"):
        n += 1
        name = "img%02d_%s" % (n, os.path.basename(rels[blip].target_ref))
        open(os.path.join(out, name), "wb").write(rels[blip].target_part.blob)
        print("[ẢNH %s]" % name)
    if p.text.strip():
        print(p.text)
EOF
```

Script in chữ theo thứ tự, chèn `[ẢNH imgNN_...]` đúng chỗ ảnh nằm, nên biết ảnh thuộc mục nào. Một ảnh dùng hai lần thì ra hai file (GDD Streak: 14 chỗ, 12 file trong `word/media/`). Ảnh trong bảng (table) không nằm trong `d.paragraphs`: thiếu ảnh so với `word/media/` thì lặp thêm qua `d.tables` → `cell.paragraphs`.

Ghi mỗi ảnh một dòng: mục GDD, là GUI hay sơ đồ, màn nào, trạng thái nào. Bỏ flowchart, sơ đồ luật.

## 2. Tách file

| # | Rule | Bằng chứng |
|---|---|---|
| A1 | Mỗi màn hoặc popup tự mở được (có nút đóng riêng, mở đè màn khác, có điều kiện mở riêng) là một file `Gui` | Module có đúng 4 cặp `SHOW_/HIDE_` cho 4 Gui (`StreakChampionshipEventModule.js:22-29`) |
| A2 | Màn có từ hai vùng nội dung độc lập (dữ liệu, nhịp cập nhật riêng; thường là cột hoặc tab) thì mỗi vùng một file `Layer`. Gui giữ khung: nền, title, help, đóng, dải thời gian, và một placeholder rỗng cho mỗi Layer. Màn một vùng thì không tách | `MainGui:image_BgLayerStreak`, `image_BgLayerLeaderboard`; MG, RSC cùng khuôn; RSE một vùng không có Layer |
| A3 | Các trạng thái của một vùng (đang chạy / kết thúc, có / không có khiên) nằm trong **cùng file**, mỗi trạng thái một nhóm anh em, code bật `visible`. Không tách file theo trạng thái dù GDD vẽ thành ảnh riêng | `LayerStreak:image_BgStateInProgress`, `image_BgStateFinish` |
| A4 | Mỗi phần tử lặp (hàng, ô, thẻ) là một file `Slot`, kể cả khi số lượng cố định. Hàng "của mình" ghim dưới list dùng lại chính Slot | Thang 9 ô cố định vẫn là `NodeStreakSlot` (`SCEventNodeStreakSlot.js:56-104`); hàng của mình `SCEventLayerLeaderboard.js:46-66` |
| A5 | Luôn có file `LobbyIcon`, kể cả khi GDD không vẽ | `SCEventLobbyIcon` (GDD không có mockup); MG, RSC, RSE đều có |
| A6 | Popup phụ (mua, hướng dẫn, kết quả) mỗi cái một Gui, tên theo việc. Một popup dùng ở nhiều chỗ vẫn một file, khác nhau bằng tham số mở | `SCEventBuyShieldGui.showGui(isFromRoom)` (`SCEventBuyShieldGui.js:59-76`) |
| A7 | Popup tự bật (đăng nhập, lần đầu vào) dùng lại Gui có sẵn; chỉ tách `PopupGui` riêng khi GDD vẽ nó khác màn chính | Streak mở lại MainGui (`StreakChampionshipEventModule.js:53-80`); MG có `MonthlyGratitudePopupGui` |

**Không tạo file** khi:
- thứ nằm trên màn của hệ khác (bàn chơi, endgame, avatar): ghi hook (G9 của `dev-godot-feature`). Bằng chứng: khiên trên avatar gắn bằng code (`StreakChampionshipEventUtil.attachShieldIconToAvatar`), ô bonus endgame dùng node chung `room/guiResultVersusBonusNode.json`;
- popup hệ thống (nhận quà, xác nhận, thanh toán): ghi dùng lại (`PoolFunction.SYSTEM_SHOW_RECEIVE_GIFT`, `StreakChampionshipEventModule.js:149-153`; Godot: `GuiService.show_ok`, `show_confirm`);
- animation (spine, particle): ghi effect gắn vào node `node_<Role>Effect` (`StreakChampionshipEventUtil.createFlameSpine`, `SCEventLayerStreak.js:100-107`);
- trạng thái khác của màn đã có (A3).

## 3. Tên file

`game/scripts/[<nhóm>/]<id>/ui/<tên>.tscn` + `.gd` cùng tên, `class_name` là PascalCase của tên file.

**Tiền tố tên file:**

| id | Tiền tố | Ví dụ |
|---|---|---|
| 1–2 từ (`heist_event`, `monthly_gratitude`) | đủ id | `heist_event_main_gui.tscn`, `HeistEventMainGui` |
| **từ 3 từ** (`streak_championship_event`, `royal_stick_collection`) | chữ cái đầu mỗi từ; từ `event` ở cuối giữ nguyên | `sc_event_main_gui.tscn`, `SCEventMainGui`; `rsc_main_gui.tscn`, `RSCMainGui` |

Ngưỡng 3 từ: id 3 từ ghép hậu tố dài (`_node_<role>_slot`) thường quá 40 ký tự (`streak_championship_event_node_leaderboard_slot` 47). Viết tắt không được trùng tiền tố của feature khác trong `game/scripts/*/ui/`; trùng thì thêm chữ (`scp_`). Module, gói, config, key chữ vẫn dùng đủ id (`streak_championship_event_module.gd`, key `streak_championship_event_*`), như Cocos chỉ viết tắt class UI (`SCEvent*`) còn `StreakChampionshipEventModule` đủ tên.

**Hậu tố theo loại** (thứ tự từ như Cocos, đổi snake_case):

| Loại | Cocos | Godot |
|---|---|---|
| Màn chính | `<P>MainGui` | `<p>_main_gui` |
| Popup | `<P><Việc>Gui` | `<p>_<việc>_gui` (`sc_event_buy_shield_gui`) |
| Vùng con | `<P>Layer<Role>` | `<p>_layer_<role>` |
| Phần tử lặp | `<P>Node<Role>Slot` | `<p>_node_<role>_slot` |
| Icon lobby | `<P>LobbyIcon` | `<p>_lobby_icon` |
| Khối trong bàn | `<P><Role>InRoom` | `<p>_<role>_in_room` |

`<Role>` là danh từ tiếng Anh ngắn của khái niệm GDD: Streak, Leaderboard, BuyShield, Guide, Result.

## 4. Tên node

Khuôn `<tiền tố>_<PascalCase>`, **đúng một dấu `_`**. Tiền tố theo loại node Godot:

| Node Godot | Tiền tố | Cocos tương ứng |
|---|---|---|
| `TextureRect`, `NinePatchRect`, `ColorRect` | `image_` | ImageView, Sprite |
| `Button`, `TextureButton`, instance `PopupButton` | `btn_` | Button |
| `Label` (cả font bitmap) | `label_` | Text, TextBMFont |
| `RichTextLabel` (chữ nhiều màu, câu localize có tham số) | `text_` | Text → `CustomRichText` |
| `Control` nhóm rỗng: nhóm nền, nhóm trạng thái, placeholder của Layer | `node_` | `image_` rỗng (Cocos không có kiểu nhóm riêng) |
| `Control` cỡ 0 làm chỗ gắn effect hoặc node code tạo | `node_<Role>Effect`, `node_<Role>` | gắn thẳng vào `image_` |
| `ScrollContainer` | `scroll_` | ScrollView |
| `CellTableView` (danh sách theo dữ liệu, code tạo trong `node_<Role>List`), hoặc `HBoxContainer`, `VBoxContainer`, `GridContainer` chứa Slot (danh sách ngắn, cố định) | `list_` | `cc.TableView` code tạo |
| `TextureProgressBar` | `bar_` | LoadingBar (`progress_`) |
| `LineEdit` | `field_` | TextField |
| Instance `.tscn` Layer, Slot đặt sẵn | `layer_<Role>`, `slot_<Role>` | code tạo |

Ngoại lệ: node theo hợp đồng của base giữ tên base (`%Body` là instance `PopupFrame`, `sample_event_popup.tscn`).

Phần sau tiền tố:
- tên theo vai trò thật, không theo template (`btn_Receive` cho nút "Nhận"; bản Cocos đặt `btn_Skip` vì chép template, `SCEventResultGui.js:178-179`);
- con của nhóm lặp lại tên nhóm: `node_ShieldInfo` → `image_ShieldIcon`, `label_ShieldName`;
- con của nút: `btn_Buy` → `image_BtnBuy`, `label_BtnBuy`;
- hậu tố quen dùng: `Icon` (biểu tượng), `Name` (chữ tên), `Info` (dòng mô tả), `Dis` (bản xám đặt sẵn), `Mine` (bản của mình), `State<X>` (nhóm trạng thái), `List` (chỗ đặt list), `Effect` (chỗ gắn effect); phần tử tĩnh lặp đánh số `image_Step1..3`;
- node code dùng bật `unique_name_in_owner`, bind `@onready var _btn_buy: Button = %btn_Buy`. Tên duy nhất trong file.

## 5. Cấu trúc trong file

**Root theo loại:**

| Loại | Root | Script | Ai tạo |
|---|---|---|---|
| Gui | `Control` full rect, tên = class | `extends BaseScreen`, mở qua `GuiService` | module |
| Layer | `Control`, cỡ = placeholder | `extends BaseView`, `set_info()`, `reload_data()` để Gui gọi xuống, `localize()` tự chạy | instance `layer_<Role>` trong `.tscn` của Gui, con của `%node_Layer<Role>` |
| Slot | `Control`, `custom_minimum_size` = cỡ một ô, con đặt theo góc trên trái | `extends BaseView`, `set_info(data)` | số ô cố định: code nhân vào `list_<Role>`; số ô theo dữ liệu: `CellTableView` tạo và dùng lại (`set_info` đặt lại hết trạng thái, `godot-ui-rules.md` mục 1) |
| LobbyIcon | `Control` 67,5x67,5 (60x60 gốc) | `extends BaseView` | chưa nối lobby (framework mục 11) |

Layer, Slot, LobbyIcon kế thừa `BaseView`, không phải `Control` trần, cũng không phải `BaseScreen` (`BaseScreen._init` ép full rect, vòng đời đi qua `GuiService`). `BaseView` cho sẵn `bind_button()` (tiếng bấm, tối dần) và `localize()` tự gọi sau `_ready` và khi đổi ngôn ngữ (`docs/framework/README.md` mục "BaseView").

**Khuôn Gui có art** (Cocos: `image_Bg` rỗng → `image_Bg2`, có ở 8/9 file Streak):

```
<Class> (Control full rect, BaseScreen)
├ %btn_Hide (Button flat, full rect)          chỉ popup chạm ngoài để đóng; đặt TRƯỚC node_Bg (ResultGui:btn_Close)
└ %node_Bg (Control 1278x720, anchor 0.5, offset ±639 / ±360)   đích ActionGame.do_zoom_in
  ├ image_Bg (TextureRect | NinePatchRect)    nền
  ├ node_Title └ %image_Title                 ảnh chữ; label_Title khi art không có ảnh chữ (MG:label_Title)
  ├ %node_Layer<Role> └ %layer_<Role> [inst]  A2
  ├ node_<Nhóm> ├ image_<Nhóm> └ ...          nhóm nội dung
  ├ %node_State<X> ...                        A3, anh em, code bật visible
  ├ node_Time ├ image_Time (NinePatchRect) ├ image_Clock └ %text_Time    bám mép dưới (MainGui:image_BgTime)
  ├ %btn_Help └ image_BtnHelp                 góc trên trái
  └ %btn_Close └ image_BtnClose               góc trên phải, sprite chung common_btn_close_black
```

Bấm đóng và back Android cùng một hàm (`SCEventMainGui.js:166-180`): `bind_button(_btn_close, hide_gui)`, `on_keyboard_press()` gọi `hide_gui()`.

**Graybox khi chưa có art** (khuôn `sample_event_popup.tscn`):

```
<Class> (Control full rect, BaseScreen)
└ %Body [inst framework/ui/popup_frame.tscn]  title, nút đóng của khung; đích do_zoom_in
  └ node_Content ├ node_<Nhóm> ... └ %btn_<Việc> [inst popup_button.tscn]
```

Nhóm nội dung (`node_*`, `label_*`, `list_*`) đặt tên y như bản có art, để Phase 2 chỉ thay phần khung: `%Body` → `%node_Bg` + `image_Bg`, `_frame.close_button()` → `%btn_Close`, `PopupButton` → `btn_` + `image_Btn` + `label_Btn` khi art có nút riêng. Node ảnh chưa có art để `TextureRect` không texture, cỡ ước từ mockup.

**List:**

```
%node_<Role>List (Control, cỡ vùng nhìn)
└ %scroll_<Role>List (ScrollContainer, full rect)
  └ %list_<Role> (VBoxContainer | HBoxContainer | GridContainer)   code nhân Slot: danh sách ngắn, cố định
```

Danh sách theo dữ liệu (xếp hạng, bạn bè, lịch sử): `%node_<Role>List` để trống trong `.tscn`, code tạo `CellTableView` cỡ vùng nhìn làm con của nó (`godot-ui-rules.md` mục 1), không đặt `scroll_`/`list_` sẵn:

```
%node_<Role>List (Control, cỡ vùng nhìn)        code thêm CellTableView, slot tạo theo khung
%slot_Mine [inst <p>_node_<role>_slot]        hàng của mình, ngoài list (A4)
```

Thang cố định không cuộn: bỏ `scroll_`, đặt thẳng `list_<Role>` (HBox) trong placeholder.

**Nút có chữ:** `btn_<Role>` (Button flat trong suốt) chứa `image_Btn<Role>` + `label_Btn<Role>`. Nút xanh, đỏ, vàng chuẩn thì instance `PopupButton`. Nhãn trên nút: `image_<Role>Tag` + `label_<Role>Tag`.

**Chữ:** chữ art vẽ sẵn (tên event, "HŨ VÀNG") là `image_`; chữ đổi theo dữ liệu hoặc localize là `label_` / `text_`, chữ thật qua `Localization.text` trong `localize()`.

**Không mang theo** node thừa của template (`GuideGui:page_View/panel_Page1`, `image_Note1..4` ẩn): Cocos có vì lead dev chép layout event gần giống rồi đổi tên.

## 6. Bảng phải ra

Agent ra hai bảng này trước khi dựng `.tscn` (ghi vào `docs/features/[<nhóm>/]<id>/design/`):

```markdown
| # | File (`game/scripts/[<nhóm>/]<id>/ui/`) | Loại | Root | Class | Mockup nguồn | Rule |
|---|---|---|---|---|---|---|
| 1 | `<p>_main_gui.tscn` | Gui | `Control` full rect, `BaseScreen` | `<P>MainGui` | GDD 3.2 `img03` | A1, A2 |

| Không tạo file | Vì sao | Xử lý |
|---|---|---|
| GDD 4 `img07` khiên trên avatar | màn hệ khác | hook G9 |
```

Kèm cây node mỗi file (khuôn mục 5, `%` = unique name, `[inst]` = instance, `{code}` = code tạo lúc chạy) và danh sách **cần hỏi**: chỗ GDD không nói (nút có hay không, flow server như nút "Tiếp tục" chốt kết quả).

## 7. Ví dụ: Streak Championship (rút gọn)

id `streak_championship_event` (3 từ) → tiền tố `sc_event`.

| # | File | Loại | Root | Class | Mockup | Rule |
|---|---|---|---|---|---|---|
| 1 | `sc_event_main_gui.tscn` | Gui | `Control` full rect | `SCEventMainGui` | 3.2 `img03`, 5.2 `img02` | A1, A2 |
| 2 | `sc_event_layer_streak.tscn` | Layer | `Control` 540x596 | `SCEventLayerStreak` | `img03` vùng 1, 2, 3, 6, 7; `img11`; `img02` | A2, A3 |
| 3 | `sc_event_layer_leaderboard.tscn` | Layer | `Control` 540x596 | `SCEventLayerLeaderboard` | `img03` vùng 4, 5 | A2 |
| 4 | `sc_event_node_streak_slot.tscn` | Slot | `Control` ~52x90 | `SCEventNodeStreakSlot` | `img03` vùng 2 (9 ô) | A4 |
| 5 | `sc_event_node_leaderboard_slot.tscn` | Slot | `Control` ~515x81 | `SCEventNodeLeaderboardSlot` | `img03` vùng 5, hàng "--" của mình | A4 |
| 6 | `sc_event_buy_shield_gui.tscn` | Gui | `Control` full rect | `SCEventBuyShieldGui` | 4 `img10` (từ BXH và tự bật trong bàn) | A1, A6 |
| 7 | `sc_event_guide_gui.tscn` | Gui | `Control` full rect | `SCEventGuideGui` | 6.2 `img09` | A1, A6 |
| 8 | `sc_event_result_gui.tscn` | Gui | `Control` full rect | `SCEventResultGui` | 5.2 `img04` | A1, A6 |
| 9 | `sc_event_lobby_icon.tscn` | LobbyIcon | `Control` 67,5x67,5 | `SCEventLobbyIcon` | không có, art folder `Icon` | A5 |

Không tạo file: `img07` khiên trên avatar (hook bàn chơi), `img12` điểm endgame (hook endgame), `img05` lửa (spine gắn `%node_FlameEffect`), nhận khiên (popup nhận quà hệ thống), popup lần đầu đăng nhập (mở lại file 1, 7). Cần hỏi: nút X của popup khiên (GDD vẽ, bản Cocos ẩn), nút "Tiếp tục" khi event kết thúc (chỉ có trong flow server).

```
SCEventMainGui (Control, BaseScreen)
└ %node_Bg (Control 1278x720 giữa màn)
  ├ %image_Bg (TextureRect)                 đổi theo bảng Long / Phượng
  ├ node_Title └ %image_Title               ảnh chữ tên event
  ├ node_LayerStreak └ %layer_Streak [inst sc_event_layer_streak]
  ├ node_LayerLeaderboard └ %layer_Leaderboard [inst sc_event_layer_leaderboard]
  ├ node_Time ├ image_Time ├ image_Clock └ %text_Time
  ├ %btn_Help └ image_BtnHelp
  └ %btn_Close └ image_BtnClose

SCEventLayerStreak (Control 540x596)
├ node_GoldJar ├ image_GoldJar ├ image_GoldJarName └ %label_GoldJar        mọi trạng thái
├ %node_StateInProgress
│ ├ node_StreakList └ %list_Streak (HBoxContainer)                         {code} 9 × slot
│ ├ node_StreakInfo ├ %node_FlameEffect ├ %image_StreakInfoDis └ %label_Streak
│ ├ node_ShieldInfo ├ %image_ShieldIcon ├ %label_ShieldName └ %btn_BuyShield
│ └ node_Play ├ %btn_Play8Ball ├ image_BtnPlay8Ball └ label_BtnPlay8Ball
│             └ %btn_PlayCard ├ image_BtnPlayCard ├ label_BtnPlayCard └ image_PlayCardTag └ label_PlayCardTag
└ %node_StateFinish ├ %text_StateFinishGuide ├ node_StreakFinish ... └ %label_StateFinishInfo
```
