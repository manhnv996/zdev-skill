# Port UI Cocos: hành vi widget gốc → quy tắc Godot

Chỉ cho port. Cách làm phía Godot nằm ở `godot-ui-rules.md`; file này chỉ ra hàm/thuộc tính Cocos nào kéo theo quy tắc nào, và phần converter `tools/feature/layout_to_tscn.py` đã tự làm. Converter chỉ dựng trạng thái tĩnh của layout; code JS gốc đổi chữ, ảnh, cỡ, vị trí lúc chạy thì bản Godot theo đúng cách đó. Scene sinh trước khi converter có một bước thì vá theo JSON layout bằng script, không sửa tay từng node.

`C/` là client gốc tại SHA đã ghim.

## Vị trí, anchor, scale (godot-ui-rules mục 1)

| Cocos | Áp dụng | Converter |
|---|---|---|
| Gốc dưới trái của cha, y hướng lên | Công thức đổi toạ độ ở `dev-godot-feature/references/port-from-cocos.md` mục "Toạ độ"; dời theo JS thì đổi dấu dy | có |
| `AnchorPoint (ax, ay)` | `pivot_offset = (ax·w, (1−ay)·h)·K` | có |
| `setPosition` lúc chạy đặt điểm neo | `position = điểm_neo − pivot_offset` | — |
| `Scale (sx, sy)` khác 1 trong layout, `setScale` lúc chạy | `scale` giữ nguyên, offset theo khung chưa scale (godot-ui-rules mục 1): không trừ `ax·w·sx` vào offset khi đã có `pivot_offset` | có |
| `cc.TableView` (`tableCellAtIndex` + `dequeueCell`, `numberOfCellsInTableView`, `tableCellSizeForIndex`): chỉ dựng cell đang thấy | `CellTableView` (`docs/framework/README.md` mục 4a có bảng hàm gốc → hàm Godot). Không thay bằng `VBoxContainer` dựng hết ô. Gốc mặc định `FILL_BOTTOMUP` và nhiều màn đảo danh sách trước khi nạp: giữ thứ tự dữ liệu với `TOP_DOWN` (mặc định) hoặc đặt `fill = BOTTOM_UP` rồi chép nguyên. `reloadData` về đầu bảng; `setContentOffset`, `getContentOffset`, `minContainerOffset` có hàm cùng nghĩa để chép thẳng công thức cuộn. Slot gốc dùng lại cell thì bản Godot cũng dùng lại: `set_info` đặt lại hết trạng thái. TableView cắt nội dung ngoài khung (`viewSize`), kể cả bảng tắt chạm, ít ô: bảng cố định đặt tay thì bọc ô trong `Control` `clip_contents` đúng khung (thanh tiến độ ô cuối cột rương Truy Lùng lố khung vì thiếu bước này, user 2026-12-15) | — |
| `SlotGiftListDisplay` (Utility.js:2502-3051: hàng ngang/dọc, `createGiftListGrid`, `initScrollView` kiểu dòng/vòng, `setEnableSplitLine`) | `SlotGiftListDisplay` chung (`game/scripts/shared/common/slot_gift/slot_gift_list_display.gd`), cùng API, hình học theo tâm: gốc danh sách là tâm món đầu (canh trái/trên/phải/dưới) hay tâm cụm (canh giữa), ô đặt và scale quanh tâm khung (`SlotGift.place_center`). Port một màn: dựng danh sách (`create_gift_list`, `create_gift_list_grid`, `init_scroll_view`) rồi gọi `place_like_cocos(at, s, unit)` với `at` là điểm `setPosition` của gốc đổi sang toạ độ cha (y xuống), `s` là `setScale`, `unit` là số đơn vị cha cho một px gốc (cha px Godot: `LEGACY_PX`, cha tính px gốc như ô bản đồ: 1); hàm đổi một lần ra gốc theo tâm (`cocos_shift`: ô gốc neo góc dưới trái ô 120 px, tâm khung (60; 65,76)). Vạch chia dùng `set_split_line_like_cocos` với offset gốc. Màn đã đổi: Battle Pass, Quà Tích Lũy, ô bản đồ Săn Tìm, Sắc Màu, CLB, offer dynamic (`OfferDynamicView.extra_gifts`, banner); Truy Lùng tính sẵn tâm (`RelicHuntReward.GIFT_FIRST_AT`). Không tự dựng `SlotGift` rồi cộng offset theo góc, không ép `pivot_offset` của ô (user 2026-12-15: quà cột rương Truy Lùng lệch trái dưới vì tự đặt theo giả định ô canh giữa) | — |
| `ccui.ListView`, `ccui.ScrollView` thêm con bằng code (dựng hết) | Ít phần tử thì `ScrollContainer` + Box; nhiều phần tử theo dữ liệu thì vẫn `CellTableView` (godot-ui-rules mục 1) | — |
| Neo mặc định: `ccui.Widget`, `cc.Sprite`, `ccui.ImageView` tạo bằng code (0.5, 0.5); `cc.Node` (0, 0); root `syncAllChild` neo (0.5, 0.5) giữa layer (`C/src/base/screen/BaseScreen.js:57-58`) | Node tạo bằng code đặt pivot theo neo của loại gốc; scale `_rootNode` quanh tâm layer, scale node ngoài quanh góc dưới trái | — |
| `setContentSize` giữ neo; con `PositionPercentXEnabled`/`Y` giữ tỉ lệ, con thường giữ khoảng cách tới góc dưới trái | `fit_size`; con không theo % đánh `metadata/cocos_fixed_pos = true` (tra cờ trong JSON) | — |
| `setLocalZOrder`, `addChild(node, z)` | Thứ tự con. Cùng z thì node đặt z sau cùng vẽ sau (`setLocalZOrder` đổi lại `orderOfArrival`); con z âm vẽ trước hình của cha. Thứ tự lúc nghỉ và thứ tự gốc đổi lúc chạy (hướng dẫn, hiệu ứng) đều phải port | — |
| `TutorialTapGui.checkInstanceAndShowGui` (nền là con zOrder -10 của node sáng) cùng `setTutorialNodeHighlight` của màn (nâng zOrder node sáng, lớp chứa nó, lớp giữ trên nền) | `TutorialTap.open(host, node sáng, chữ, chỗ chữ, chỗ tay, on_close, above)`. Đọc từng case của `setTutorialNodeHighlight`: node vẽ sau node sáng ở case đó (zOrder lớn hơn, hoặc cùng z mà đặt sau) đưa vào `above`, node còn lại nằm dưới nền; node gốc vẫn nâng trên nền mà tô xám (`setColor(80, 80, 80)`, ví dụ thanh dưới có nút đào hết) đưa vào `dimmed`, không để dưới nền. Thiếu phần này là lỗi thứ tự lớp (Truy Lùng Cổ Vật: mọi ô sau ô cần đào vẫn sáng) | — |
| `RotationSkewX ≈ RotationSkewY` (lệch < 0,01°, Studio lưu `31.3039`/`31.3033`) | `rotation` = trung bình, không `_Skew` | có (`is_rotation`) |
| `RotationSkewX ≠ RotationSkewY` | Node2D cha `_Skew`: `rotation = Y`, `skew = X − Y` | có |
| Chạm: chỉ widget `TouchEnable` nhận, widget khác dù vẽ trên vẫn để lọt | Control trên cùng có `mouse_filter` STOP/PASS chặn mọi node vẽ dưới nó; vùng nhấn tự thêm (tooltip ô, nền bản đồ) không được phủ lên nút; test bằng `push_input` | — |
| `LayoutComponent` bám mép, `PositionPercent*` theo màn | Anchor | báo note |
| **Thu theo bề ngang màn:** `Utility.scaleBgrToFitScreen(node)` (art 1136: `min(1, winSize.width / 1136)`), `scaleBgrToFitScreen2(node)` (art 1280: `/ 1280`) trong ctor màn; `checkFitScreen()` riêng của màn hay lớp con (vd `TreasureHuntMapLayer.checkFitScreen`: bản đồ thu `winSize.width / 1280`, tối thiểu 0,7, kèm dời con); mọi biểu thức `cc.winSize.width` / `getVisibleSize` | **Bắt buộc port**, không bỏ vì "màn 16:9 nhìn vẫn được": `HudStyle.fit_to_width(node[, HudStyle.FIT_WIDTH_WIDE, HudStyle.FIT_MAP_MIN])` (thu quanh pivot, nhân vào scale gốc của node; `fit_width_scale` khi chỉ cần hệ số), hàm fit riêng của lớp con port nguyên (bề ngang gốc = `vs.x / HudStyle.LEGACY_PX`, cùng ngưỡng, cùng chỗ dời). Grep **cả thư mục tính năng** (màn chính, lớp con như `*MapLayer`, popup, màn hướng dẫn, trang mở đầu), ghi bảng đối chiếu trong spec: mỗi chỗ một dòng "đã port ở `file:dòng`" hoặc "bỏ: <lý do>" (ví dụ `RelicHuntMapRewardLayer.checkFitScreen` không ai gọi); chưa đủ dòng thì chưa xong. Node bám mép (LeftEdge/RightEdge) dời theo phần chênh với khung 1278 ở **cả màn rộng lẫn màn hẹp** (`if not is_zero_approx(dt)`, không chỉ `dt > 0`). Lúc trace controller: `git grep -nE 'scaleBgrTo\|checkFitScreen\|winSize' <ref> -- <thư mục màn gốc>`, ghi từng chỗ vào spec. Kiểm: ảnh 1080/1280/1440 so ảnh Cocos cùng tỉ lệ (cỡ bản đồ, ô, nút) và test giá trị `scale` theo bề màn. Mẫu: `heist_event_main_gui.gd` (`_fit_screen`), `treasure_hunt_board.gd` (`fit_screen`). Thiếu bước này bản đồ Săn Tìm to hơn Cocos khoảng 12% ở 16:9 (user 2026-12-14); sót `RelicHuntMapLayer.checkFitScreen` làm bản đồ, cột rương Truy Lùng tràn hai mép ở 16:9, sót bám mép khi màn hẹp làm mất nút Quay lại ở 1080 (user 2026-12-15) | — |

## Ảnh (godot-ui-rules mục 2)

| Cocos | Áp dụng | Converter |
|---|---|---|
| `Utility.reloadImageTexture` (`C/src/base/Utility.js:68-84`): `loadTexture` rồi `setContentSize(getVirtualRendererSize())`, kể cả node 9-slice | Đổi cỡ node theo ảnh quanh điểm neo | — |
| `loadTexture` gọi thẳng | Giữ khung; code gốc thường `setContentSize` ngay sau | — |
| `Scale9Enable` + `CapInsets` (px gốc) | NinePatchRect px gốc, scale K | có |
| Scale9 bật bằng code: `setScale9Enabled(true)` + `setCapInsets(cc.rect(x, y, w, h))`, hoặc `cc.Scale9Sprite`/`ccui.Scale9Sprite` tạo bằng code | NinePatchRect px gốc, scale K; lề trái `x`, trên `y`, phải `ảnh_w − x − w`, dưới `ảnh_h − y − h` (`HudStyle.scale9`) | — |
| capInsets rỗng: `cc.rect(0, 0, 0, 0)`, không gọi `setCapInsets`, hay layout `Scale9Enable` mà bốn số Scale9 đều 0 | Scale9Sprite tự lấy lề 1/3 ảnh mỗi phía (`C/frameworks/cocos2d-x/cocos/ui/UIScale9Sprite.cpp:542-546`), không phải lề 0. Mẫu `TutorialAnimate.alert` | có (layout) |
| Scale9 mà khung nhỏ hơn tổng hai lề một chiều (ví dụ `content/club/club_common_bg_inside2.png` lề trên 59, dưới 59 trên khung cao 109) | Scale9Sprite co hai lề theo tỉ lệ khung / tổng lề, không còn phần giữa (`C/frameworks/cocos2d-x/cocos/ui/UIScale9Sprite.cpp:1295-1321`). Godot để nguyên lề thì ra đường kẻ ở chỗ nhảy UV (BIDA-890): vẽ tay qua `HudStyle.nine` (đã co), `NinePatchRect` thì co `patch_margin_*` chiều đó | có (`STRETCH CAPS`) |
| `setContentSize` trên node scale9 | Đổi `size` của NinePatchRect (px thiết kế, scale K), không scale node, không đổi sang TextureRect | — |
| ImageView trong layout không `Scale9Enable` mà `Size` khác cỡ ảnh (nền `channel_mode_bgr` 839x250 có Size 839x380, chữ ảnh `achievement_guiselect_title` 153x47 có Size 141x35) | Cocos kéo ảnh theo Size, X và Y riêng: parser `widgetAttributes` đặt `ignoreContentAdaptWithSize(false)` rồi `setContentSize` (`C/frameworks/cocos2d-html5/extensions/cocostudio/loader/parsers/timelineParser-2.x.js:240-249`), `ImageView::imageTextureScaleChangedWithSize` scale theo khung (`C/frameworks/cocos2d-x/cocos/ui/UIImageView.cpp:255-283`). Giữ Size của layout và ghi lý do cho dòng `STRETCH RECT`; đổi về cỡ ảnh là lệch bản gốc (BIDA-898: nền thấp hơn thẻ thành miếng nối giữa hai thẻ). Ảnh đổi lúc chạy theo `reloadImageTexture` thì theo dòng đầu bảng | có |

Đếm `reloadImageTexture` và `loadTexture` trong folder feature trước khi viết helper đổi ảnh.

## Chữ (godot-ui-rules mục 3)

| Cocos (Text trong layout) | Áp dụng | Converter |
|---|---|---|
| `FontResource` `font_default_bold.ttf` | Font mặc định của project (`gui/theme/custom_font`), không ép font từng nhãn; theme cho cỡ và type variation, con của `_Skew` tự gắn theme | root + con `_Skew` |
| `FontSize` | × K | có |
| `HorizontalAlignmentType` / `VerticalAlignmentType` (không có = trái / trên) | alignment; RichTextLabel căn dọc tắt `fit_content` | có |
| `IsCustomSize = true` (khung cố định, tự xuống dòng) | Label `autowrap_mode = 3`; chữ cao hơn khung tràn theo căn dọc như Cocos: `grow_vertical` giữa 2, dưới 0 | có |
| `IsCustomSize = false` (co theo chữ quanh neo, một dòng) | `grow_*` theo neo | có (Label) |
| Scene sinh trước khi converter ghi grow (trước 2026-10-28 với khung co theo chữ, trước BIDA-898 với khung cố định) | `python -I tools/feature/label_grow_probe.py --scenes=<folder> --fix` (neo lấy từ `pivot_offset` converter đã ghi) | — |
| Scene sinh trước 2026-11-25: `text_*` thành RichTextLabel `fit_content` không ghi căn dọc (dải ngày popup Săn Kho Báu, giờ đếm ngược popup offer dính mép trên khung) | `python -I tools/feature/label_align_audit.py --scenes=<folder>`, sửa từng dòng: bỏ `fit_content`, thêm `vertical_alignment` (và `horizontal_alignment` khi gốc `HT_Center`) | — |
| `OutlineEnabled`, `OutlineSize`, `OutlineColor` | `outline_size = OutlineSize × K × 2`, màu viền | có |
| `ShadowEnabled`, `ShadowColor`, `ShadowOffsetX/Y` | màu bóng, offset `(X, −Y) × K` | có |
| `Utility.setOutline`, `setTitleGUI`, `setTextBtn*` lúc chạy | `CocosText` hoặc type variation `Legacy*` | — |
| Node `text_*` (`CustomRichText`/`RichText.js`, `CustomLabel.js`) | RichTextLabel; `CustomRichText.to_bbcode` hoặc `Tr.bbcode` theo thẻ thật | RichTextLabel |
| Node `label_*` (`ccui.Text`) | Label; thẻ hiện nguyên văn như bản gốc | có |

## Kiểm

Theo `godot-ui-rules.md` mục 4, thêm: chụp trạng thái sau khi code gốc đổi ảnh/chữ và so với render layout (`tools/cocos_render/render.py`) hoặc công thức JS; số mong đợi trong test vị trí lấy từ JS kèm file:dòng.
