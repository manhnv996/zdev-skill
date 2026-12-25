# Phase 2: folder art → ảnh đã đổi tên và gắn vào .tscn (feature mới)

Dùng khi art gửi folder (ảnh demo + ảnh tách) cho feature **mới**, sau Phase 1 (`new-ui-split.md`: đã có danh sách file và cây node, có thể đang graybox). Feature port lấy ảnh từ res Cocos bằng `tools/feature/pull_frames.py` (`SKILL.md` bước 3), không đổi tên lại.

Rule rút từ Streak Championship: folder art thô so với res lead dev làm (client nhánh `build182_update_streakchampionshipevent`, `res/content/streakchampionshipevent/`). 71/71 ảnh tách khớp từng pixel với ảnh cuối, nên rule dưới là đúng cách lead dev đã làm, không phải đoán. Bằng chứng ghi `Layout:node` (bỏ tiền tố `SCEvent`) hoặc `File.js:dòng` (bỏ tiền tố `SCEvent`/`StreakChampionshipEvent`).

Gắn ảnh, đổi ảnh lúc chạy, chữ và cách kiểm theo `godot-ui-rules.md`.

User đã chốt (2026-10-20):
- Ảnh art của feature mới ở `game/assets/features/[<nhóm>/]<id>/textures/...`, cây con và tên file như quy ước Cocos (`bg/`, `popup/`, `guide/`, `result/`…). Spine ở `game/assets/fx/spine/` theo `docs/tech/fx-runtime.md`.
- Ảnh chữ theo ngôn ngữ: chép đủ các bản (`_en`, `_th`, `_mm`…), `.tscn` gắn bản tiếng Việt (không hậu tố); code nạp bản theo ngôn ngữ qua `load(LegacyArt.path_by_lang(path))` (R3 của SKILL).
- Popup có art riêng thì dựng theo khuôn nhóm nền của Cocos (nền + nhóm con); chưa có art thì graybox bằng `PopupFrame`, `PopupButton`. Graybox chỉ dùng khi **chưa nhận folder art**. Đã có art mà ảnh demo có một thành phần (panel, khung, pill) không có ảnh tách thì theo rule 6: báo xin art, ghi gap, không dựng thay bằng `PopupFrame` hay màu khác. Lý do (retro "Đường Lên Đỉnh Cao", 2026-11-12): panel đỏ rượu thiếu sprite bị thay bằng panel xanh, grader vẫn cho 90/100.
- Port giữ art gốc mặc định theo converter. Nếu contract đã chốt bộ art thay thế, dùng intake trên mapping/UI hiện có; không ép tạo lại toàn bộ node tree hoặc dùng sprite legacy trái contract. Không tự quyết đổi style ngoài phạm vi đã chốt.

## 1. Folder art nhận được

Art do `gui-art-gen` (creator) tách ở P6 nằm trong repo bàn giao art khai báo ở `.env` của creator: `ART_OUTPUT_REPO_URL`, `ART_OUTPUT_BRANCH`, bản clone trên máy `ART_OUTPUT_DIR`. Folder art của feature là `$ART_OUTPUT_DIR/<Feature>/`: mỗi GUI một folder `GUI_xx_<Tên>/`, kèm `gui_manifest.json`, `manifest.json` (tên file, state, kích thước, 9-slice) và `HANDOFF.md`. `git pull` repo đó trước khi kiểm kê; dùng `manifest.json` thay cho bước đoán tên layer bên dưới. Mục trong `gui_manifest.json` có `reuse_path` và `"files": []` (dòng "Sprite có sẵn ở bản cũ" trong `HANDOFF.md`) là sprite dùng lại từ art cũ nên không có file trong folder bàn giao: dùng sprite khớp đã có trong project Godot, chưa có thì lấy theo `reuse_path` trong thư viện sprite `ART_REPO_DIR` (`.env` của creator); không báo thiếu.

Ảnh nghiệm thu của mỗi GUI là `_preview_<state>.png` trong folder GUI (mockup art đã duyệt): ảnh chụp màn Godot so với ảnh này, không so với mockup của design, từng vùng theo `shot-review.md`. Nhiều bản demo/preview cho cùng một màn: không chọn theo giờ file (`shot-review.md` mục "Nguồn so"). Ảnh nghi lớn/nhỏ hơn demo: so vùng có hình (`shot_compare.py bbox`), lề trong suốt cho bóng/glow không phải sai cỡ. `texts` trong `gui_manifest.json` ghi font, cỡ, màu, viền và tâm của từng dòng chữ: `Label` lấy đúng các giá trị đó, không tự chọn font hay màu. `recompose.layers` ghi hộp `[x0, y0, x1, y1]` của từng asset trên khung `recompose.canvas` (ảnh `_preview_recomposed.png`): đặt node theo hộp này, không ước bằng mắt. Px Godot = px art × k, k = 720 / chiều cao canvas; node giữa màn giữ khoảng cách tới tâm khung, node bám mép giữ khoảng cách tới mép; `nine: true` là 9-slice giãn đúng hộp. Kiểm bằng `scripts/art_check.py` (SKILL bước 6). Folder art gửi tay theo khuôn Photoshop dưới đây vẫn dùng như cũ.

```
<folder art>/
  tách/
    <màn>/      ảnh demo "<tên màn>.png" + ảnh tách "Untitled-1_00NN_<tên layer>.png"
    Txt dịch/   ảnh chữ, mỗi chữ đủ 4 ngôn ngữ
  Ex/           spine (.json + .atlas + .png), có thể kèm Ex.zip trùng nội dung
```

Tên ảnh tách là tên Photoshop export: `<psd>_<STT>_<layer>.png`, `<psd>_<STT>s_<STT>_<layer>.png` (layer trong group). Tên layer không mang nghĩa (`Layer-10`, `Rectangle-2-copy-12`), trừ layer chữ (tên layer là chính chữ đó) và dấu art tự thêm (`Rectangle-2-copy _Long.png`).

## 2. Rule

| # | Rule | Bằng chứng |
|---|---|---|
| 1 | Chép **nguyên byte**: không trim, không scale, không nén lại, không ghép atlas | 70/70 ảnh trong res trùng md5 với ảnh thô |
| 2 | Ảnh **demo** không vào game. Demo khi đủ cả ba: tên không theo mẫu export, cỡ bằng cả màn (lớn nhất folder, tỉ lệ màn), viền đặc. Tên lạ một mình chưa đủ | 7 demo 1280x640 bị loại; `Chúc mừng/base.png` 884x435 là ảnh tách (`result/sc_result_bg_win.png`) |
| 3 | Tên `<prefix>_[<scope>_]<mô tả>[_số][_trạng thái][_ngôn ngữ].png`, chữ thường ASCII `[a-z0-9_]` | 73/73 tên |
| 4 | Đổi tên **mọi** ảnh tách, kể cả ảnh chưa thấy chỗ dùng (ghi "chưa dùng") | `sc_point_bar.png` không layout nào dùng vẫn có tên |
| 5 | Ảnh trùng ảnh đã có trong game thì dùng ảnh có sẵn, không chép | nút xám = `common_btn_popup_dis.png` |
| 6 | Phần tử demo có mà không có ảnh tách: **báo xin art**, không tự cắt từ demo | ô số `sc_streak_num`, lửa xám `sc_streak_flame_dis` đến ở commit art sau (`f7f424012`) |
| 7 | `_2` không cố định nghĩa: mỗi feature ghi bảng "biến thể → nghĩa" | `_2` là bảng Phượng ở `sc_bg_2`, là hàng của mình ở `sc_leaderboard_slot_bg_2` (`Util.js:976-982`) |

## 3. Tiền tố event

- Chữ cái đầu tên event tiếng Anh, chữ thường: Streak Championship → `sc`, Royal Stick Collection → `rsc`, Ranking Session Event → `rse`. Khác với tiền tố file `.tscn` (`sc_event_`, `new-ui-split.md` mục 3): tiền tố ảnh ngắn hơn, không có `_`.
- Có ở mọi ảnh của feature, kể cả ảnh chữ.
- Không trùng: không file nào trong `game/assets/` bắt đầu bằng `<prefix>_` (tool báo ở đầu bảng kiểm kê).

## 4. Folder theo màn đích

Phạm vi theo **màn đích**, không theo sub folder của art. Gốc: `game/assets/features/[<nhóm>/]<id>/textures/`.

| Màn | Folder | Tên | Ví dụ |
|---|---|---|---|
| Màn chính và Layer, Slot của nó, icon lobby | `textures/` | `<p>_…` | `sc_btn_help`, `sc_icon_lobby` |
| Nền lớn của màn chính (nhiều biến thể) | `textures/bg/` | `<p>_bg[_2]` | `bg/sc_bg`, `bg/sc_bg_2` |
| Hướng dẫn | `textures/guide/` | `<p>_guide_…` | `guide/sc_guide_bg`, `guide/sc_guide_step_1` |
| Popup | `textures/popup/` | `<p>_popup_<tên popup>[_<phần>]` | `popup/sc_popup_buy_shield`, `popup/sc_popup_buy_shield_text_title` |
| Kết quả | `textures/result/` | `<p>_result_…` | `result/sc_result_bg_win`, `result/sc_result_text_win` |
| Ảnh dùng ở nhiều màn | `textures/` | không scope | `sc_icon_shield` (popup và layer streak) |
| Ảnh chữ (`Txt dịch`) | folder của màn chứa chữ | như màn đó | tiêu đề hướng dẫn → `guide/`, tên event → gốc |

Màn phụ chỉ một ảnh thì có thể để phẳng ở gốc, vẫn giữ scope trong tên (`gemcb_popup_bg.png`). Tên folder là từ tiếng Anh ngắn, không theo tên tiếng Việt của art (`HD` → `guide/`, `Mua khiên` → `popup/`, `Chúc mừng` → `result/`).

## 5. Phần mô tả

Từ tiếng Anh tả **vai trò trong UI** (nhìn demo), không lấy tên layer.
- Phần tử đơn: loại trước, `<loại>_<cái gì>`: `sc_icon_shield`, `sc_btn_play_8ball`, `sc_text_event_name`, `sc_bar_info`.
- Phần tử thuộc một khu: khu trước, `<khu>_<phần>`: `sc_leaderboard_slot_bg`, `sc_scroll_track`, `sc_guide_step_1`.
- `bg` đứng sau thứ nó làm nền: `sc_gold_jar_bg`, `sc_guide_bg`.

| Token | Nghĩa | Ví dụ |
|---|---|---|
| `bg` | nền màn, khung, thanh, ô | `sc_bg`, `sc_point_bar_bg` |
| `btn` | ảnh nút (chữ trên nút là label) | `sc_btn_help` |
| `icon` | biểu tượng, icon lobby | `sc_icon_token`, `sc_icon_lobby` |
| `text` | ảnh chữ, có bản theo ngôn ngữ | `sc_text_gold_jar`, `sc_guide_text_title` |
| `title` | tiêu đề | `sc_class_bg_title` |
| `bar` | thanh ngang | `sc_bar_info`, `sc_leaderboard_gold_bar` |
| `slot` | ô lặp trong list | `sc_streak_slot` |
| `step`, `num`, `position` | bước hướng dẫn, ô số, thứ hạng | `sc_guide_step_num_1`, `sc_leaderboard_icon_position_1` |
| `scroll`, `track` | thanh cuộn, con trượt | `sc_scroll_bg`, `sc_scroll_track` |

Vật thể theo nghĩa game: hũ vàng `gold_jar`, khiên `shield`, chuỗi `streak`, bảng `class`, xu event `token`.

## 6. Số, trạng thái, ngôn ngữ

Thứ tự hậu tố: số → trạng thái → ngôn ngữ (như code gốc ghép, ngôn ngữ thêm sau cùng).

| Hậu tố | Khi nào | Ví dụ |
|---|---|---|
| `_1.._n` | bộ cùng vai, code chọn theo số, khớp số code dùng, bắt đầu từ 1 | `sc_leaderboard_icon_position_<hạng>`, `sc_guide_step_<bước>` |
| (không số) / `_2` | biến thể: bản mặc định không số, bản kia `_2`. Mặc định là bản demo chính hoặc bản art đánh dấu (`_Long`) | `bg/sc_bg` / `sc_bg_2` |
| `_1`, `_2` + ngôn ngữ | ảnh chữ có biến thể: đánh số tường minh từ `_1` | `sc_text_class_id_1`, `sc_text_class_id_2_en` |
| `_dis` | bản xám (chưa có, không bấm được). Nhận ra: cùng cỡ, cùng hình, xám | `sc_icon_shield_dis` |
| `_win` / `_lose` | màn theo kết quả | `result/sc_result_bg_win` |
| `_claimable`, `_claimed`, `_locked`… | trạng thái ô quà; art dùng từ nào thì giữ từ đó, chữ thường | `rsc_slot_bg_claimed` |
| (không) / `_en`, `_th`, `_mm` | ảnh chữ: bản Việt không hậu tố | `sc_text_gold_jar_en` |

Dùng `_dis`, không dùng `_disable`/`_disabled`.

**Nhận ngôn ngữ theo ký tự tên layer**, không theo thứ tự export (Streak: `Txt dịch` theo thứ tự Thái, Myanmar, Anh, Việt; `Icon` thì ngược lại):

| Ký tự trong tên layer | Ngôn ngữ | Hậu tố |
|---|---|---|
| Thái U+0E00–U+0E7F (`ไกด์`) | Thái | `_th` |
| Myanmar U+1000–U+109F (`လမ္းၫႊန္`, có bản Zawgyi) | Myanmar | `_mm` |
| Latin có dấu tiếng Việt (`HƯỚNG-DẪN`) | Việt | không |
| Chữ ASCII thật (`GUIDE`, `JACKPOT`) | Anh (tool ghi `en?`, mở ảnh xem) | `_en` |
| `Layer-N` | chưa biết: mở ảnh xem (Streak: bản Việt của tên icon lobby) | |

Tên nội dung lấy theo nghĩa tiếng Anh: "HŨ VÀNG"/"JACKPOT" → `text_gold_jar`, "HƯỚNG DẪN" → `guide/sc_guide_text_title`. Bốn bản khác cỡ (tên event: Việt 346x48, Anh 226x35, Thái 388x50, Myanmar 388x58).

## 7. Ảnh dùng chung, ảnh thiếu

- Phần tử chung art vẽ lại (nút đóng, đồng hồ, avatar): không lấy, dùng sprite chung đã có trong `game/assets/legacy/` (`common_btn_close_black.png`, `common_time.png`).
- Ảnh trùng ảnh có sẵn (cột "Trùng" của tool): dùng ảnh có sẵn.
- Ảnh chung mới chưa có trong game (nút xám): đặt trong folder feature, tên theo tiền tố feature, ghi "Đề xuất cho base" (G8 của `dev-godot-feature`: không sửa ngoài folder feature).
- Ảnh thiếu: liệt kê (phần tử, màn, demo nào thấy), báo user xin art. `auto`: node để `TextureRect` không texture, ghi gap.

## 8. Gắn vào .tscn

Tên node theo `new-ui-split.md` mục 4. Ghép node ↔ ảnh:

| Node | Ảnh | Ví dụ |
|---|---|---|
| `%node_Bg` → `image_Bg` | nền màn, popup | `bg/sc_bg`, `popup/sc_popup_buy_shield` |
| `node_Title` → `image_Title` | ảnh chữ tiêu đề | `sc_text_event_name` |
| `btn_<X>` → `image_Btn<X>` (+ `label_Btn<X>`) | ảnh nút | `sc_btn_help` |
| `image_<X>Icon` | `*_icon_*` | `sc_icon_shield` |
| `image_<X>Name` | ảnh chữ tên | `sc_text_gold_jar` |
| `image_<X>Dis`, `image_<X>Mine` | bản thứ hai đặt sẵn cùng chỗ, code bật `visible` | `sc_streak_flame_dis`, `sc_leaderboard_slot_bg_2` |

- Texture: `ext_resource type="Texture2D" path="res://assets/features/[<nhóm>/]<id>/textures/<…>.png"`. `.tscn` gắn **bản mặc định**: bản Việt, không `_dis`, không `_2`.
- `TextureRect`: `expand_mode = 1`, `mouse_filter = 2`, cỡ = cỡ ảnh × 1,125 (`GameTuning.LEGACY_PX`: art vẽ theo màn cao 640, Godot cao 720). Ảnh phải giãn (nền thanh, ô): `NinePatchRect` cỡ px gốc, `scale` 1,125 (`SKILL.md` bước 4).
- Ảnh làm **nền cho chữ** (nhãn, pill, nút, chấm đỏ, bong bóng) mà thân lệch tâm ảnh (mũi nhọn, gờ dưới, bóng đổ): ghi độ lệch dọc của
  thân (vùng alpha > 200) so với tâm ảnh vào bảng gắn ảnh, vd "bong bóng: thân cao hơn tâm ảnh 3 px"; chữ đặt theo thân nền
  (`godot-ui-rules.md` mục 3).
- Vị trí: cột "Godot left, top" của tool (tâm trong demo đã trừ lệch ngang, nhân 1,125), là toạ độ khởi đầu; chụp so với demo (demo lệch layout lead dev 4–6 px).
- **Nút:**

  | Trường hợp | Dựng |
  |---|---|
  | Nút chỉ là ảnh, cỡ node bằng cỡ ảnh, có thể có bản `_dis` | `TextureButton` `btn_<X>`: `texture_normal` = ảnh, `texture_disabled` = `_dis`, `ignore_texture_size` + `stretch_mode` giữ cỡ × 1,125 |
  | Nút có chữ (label), ảnh 9-slice, vùng chạm khác cỡ ảnh, hoặc nhãn đè lên | `Button` flat trong suốt `btn_<X>` + `image_Btn<X>` (`TextureRect`/`NinePatchRect`, `mouse_filter = 2`) + `label_Btn<X>` (Cocos: `btn_Help/image_BtnHelp`, `btn_Buy/image_BtnBuy/label_BtnBuy`) |
  | Nút xanh, đỏ, vàng chuẩn | instance `PopupButton` |

- Graybox → art: thay `%Body` (`PopupFrame`) bằng `%node_Bg` + `image_Bg` + `btn_Close`, sửa script (`do_zoom_in(_node_bg)`, `bind_button(_btn_close, hide_gui)`). Nhóm nội dung giữ tên.
- Xong: `$G --headless --path game res://framework/dev/resave.tscn -- res://scripts/[<nhóm>/]<id>/ui/<file>.tscn`, `--import`.

## 9. Ảnh đổi lúc chạy

**Trạng thái, biến thể, bộ số:** đường dẫn ở **một chỗ** `game/scripts/[<nhóm>/]<id>/data/<id>_art.gd`, mỗi hàm port đúng hàm gốc, ghi nguồn:

```gdscript
const TEXTURE_DIR := "res://assets/features/[<nhóm>/]<id>/textures/"

static func class_suffix(class_id: int) -> String:  # getClassResSuffix, Util.js:976-982
	return "_2" if class_id == ClassId.PHOENIX else ""

static func shield_icon(disabled: bool) -> String:  # getShieldIconRes, Util.js:516
	return TEXTURE_DIR + "sc_icon_shield" + ("_dis" if disabled else "") + ".png"

static func position_icon(rank: int) -> String:  # NodeLeaderboardSlot.js:108
	return TEXTURE_DIR + "sc_leaderboard_icon_position_%d.png" % rank
```

- Nạp bằng `load()` khi đổi, giữ tham chiếu ở biến thành viên (ô trắng: `docs/art/legacy-pull.md`).
- Hai node đặt sẵn (`image_Bg` / `image_BgMine`, `image_<X>Dis`) giữ thành hai node và bật `visible`, không gộp thành đổi texture (Cocos: `NodeLeaderboardSlot.js:142`).
- Texture đổi cỡ (4 bản ngôn ngữ, bộ số khác cỡ một chút): đổi cỡ node theo ảnh quanh điểm neo, `godot-ui-rules.md` mục 2.

**Ngôn ngữ:** chép đủ `_en`, `_th`, `_mm` vào cùng folder với bản Việt. `.tscn` gắn bản Việt; code nạp ảnh chữ qua `load(LegacyArt.path_by_lang(path))` (port `fr.Localization.resByLang`, `LanguageMgr.js:122`, `:438`): Việt giữ nguyên; locale khác thử hậu tố của nó (`LegacyArt.LANG_SUFFIXES`), rồi `_en`, không có file thì bản Việt. Ảnh khác cỡ thì đổi cỡ node quanh điểm neo. Không tự viết hàm chọn trong feature.

## 10. Spine

- Key `eff<PREFIX hoa><Tên CamelCase>` (`flame_levels` → `effSCFlameStreak`), chép `<key>.json`, `.atlas`, `.png` vào `game/assets/fx/spine/`, sửa dòng tên trang (dòng đầu không trống của `.atlas`) thành `<key>.png`. PNG giữ nguyên byte. Tên animation giữ của art (`lv1`…).
- Runtime port theo spine-libgdx 3.7 (`docs/tech/fx-runtime.md`): chưa có `deform`, `clipping`, `path`, nhiều track. Đọc `skeleton.spine` và các timeline trong json; thử `Fx.make(key)`, không nạp được thì dùng ảnh tĩnh và ghi gap.
- Ảnh tĩnh thay effect khi effect tắt (lửa xám) là texture riêng, không lấy từ trang atlas.

## 11. Quy trình

1. **Chép art vào chỗ làm**, không sửa folder gốc, bỏ file nén trùng:
   ```sh
   mkdir -p .local/tmp/art-intake/<id>/raw && cp -r "<folder art>/." .local/tmp/art-intake/<id>/raw/
   ```
2. **Kiểm kê** (mặc định so trùng với cả `game/assets/`; Streak 78 ảnh, 7 demo: khoảng 3,5 phút):
   ```sh
   python -B tools/feature/art_inventory.py .local/tmp/art-intake/<id>/raw/tách --prefix <p> \
       --out .local/tmp/art-intake/<id>/inventory.md
   ```
   Bảng mỗi ảnh: cỡ, `DEMO`, ngôn ngữ, dấu art, xám, trùng ảnh có sẵn, vị trí trong demo (rms < 30 chắc; 30–100 thường đúng nhưng bị chữ đè; > 100 tìm bằng mắt), toạ độ Godot, tên đề xuất, ghi chú. Cuối bảng: nhóm cùng cỡ, bộ ảnh chữ (thiếu bản nào), file đã mang tiền tố.
3. **Đọc mọi ảnh demo** (Read) và GDD. Với mỗi ảnh tách: màn, vai trò, biến thể hay trạng thái nào. Kiểm bằng mắt ảnh tên lạ không bị đánh `DEMO`.
4. **Đặt tên**: viết `.local/tmp/art-intake/<id>/rename.tsv`, mỗi dòng `<đường dẫn thô trong tách/><TAB><đường dẫn mới trong textures/>`, điền `<mô_tả>` và `<màn>/` của tên đề xuất theo mục 3–6. Ảnh dùng ảnh có sẵn, ảnh demo không có dòng.
5. **Kiểm tên** (mẫu tên, trùng, `_dis` và `_2` có bản gốc, bộ chữ đủ 4 bản):
   ```sh
   python -B tools/feature/art_inventory.py --check .local/tmp/art-intake/<id>/rename.tsv --prefix <p>
   ```
   Phải in `ART NAMES OK`.
6. **Chép và kiểm byte:**
   ```sh
   RAW=.local/tmp/art-intake/<id>/raw/tách; DST=game/assets/features/[<nhóm>/]<id>/textures
   while IFS=$'\t' read -r raw new; do mkdir -p "$DST/$(dirname "$new")"; cp "$RAW/$raw" "$DST/$new"
     cmp -s "$RAW/$raw" "$DST/$new" || echo "KHÁC $new"; done < .local/tmp/art-intake/<id>/rename.tsv
   $G --headless --path game --import
   ```
7. **Spine** theo mục 10.
8. **Gắn vào `.tscn`** theo mục 8, ảnh đổi lúc chạy theo mục 9.
9. **Chụp so:** `feature_runner` (`SKILL.md` bước 6), đặt cạnh ảnh demo cùng trạng thái, đọc cả hai ảnh.
10. **Ghi vào `docs/features/[<nhóm>/]<id>/dev-status.md`:**
    - bảng đổi tên: tên thô → tên mới → node hoặc hàm dùng;
    - bảng biến thể → nghĩa (bắt buộc khi có `_2`, bộ số, trạng thái):

      | Ảnh | Biến thể | Nghĩa | Chọn ở |
      |---|---|---|---|
      | `bg/sc_bg` | (không) / `_2` | bảng Long / bảng Phượng | `<id>_art.gd` `class_suffix()` |
      | `sc_leaderboard_slot_bg` | (không) / `_2` | hàng người khác / hàng của mình | node `image_BgMine` |
      | `sc_leaderboard_icon_position` | `_1.._3` | hạng 1–3 | `position_icon(rank)` |

    - ảnh thiếu đã báo, ảnh chưa dùng, ảnh chung đề xuất cho base, gap ngôn ngữ, gap spine.

## 12. Verify

- `python -B tools/feature/art_inventory.py --check …` in `ART NAMES OK`; vòng chép không in `KHÁC`.
- Mọi ảnh trong `game/assets/features/[<nhóm>/]<id>/` có chỗ dùng (`.tscn` hoặc `<id>_art.gd`), trừ ảnh ghi "chưa dùng" và bản ngôn ngữ.
- `git status` chỉ có `game/assets/features/[<nhóm>/]<id>/`, `game/assets/fx/spine/<key>.*`, `game/scripts/[<nhóm>/]<id>/`, `docs/features/[<nhóm>/]<id>/` (ảnh màn hình trong `screens/` không track).

## Lỗi thường gặp

| Lỗi | Đúng |
|---|---|
| Đặt tên theo tên layer (`sc_rectangle_2_copy`) | Theo vai trò nhìn trên demo |
| Đoán ngôn ngữ theo thứ tự export | Theo ký tự tên layer, `Layer-N` thì mở ảnh |
| Chép ảnh demo vào game | Demo giữ trong `.local/tmp/` để tra |
| Tự cắt phần tử thiếu từ demo | Báo xin art |
| Trim, nén lại, ghép atlas | Chép nguyên byte |
| Chỉ chép bản Việt | Chép đủ bản ngôn ngữ, `.tscn` gắn bản Việt |
| Viết đường dẫn ảnh rải trong nhiều script | Một chỗ `<id>_art.gd` |
| Không ghi nghĩa của `_2` | Bảng biến thể → nghĩa trong dev-status |
