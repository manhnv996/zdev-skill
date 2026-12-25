# Port feature từ client Cocos

Đọc khi feature có code gốc. `C/` là repo client gốc, `S/` là repo server gốc (mục "Nguồn code gốc" của SKILL.md). Mọi chỗ trích ghi `C/<file>:<dòng>` hoặc `S/<file>:<dòng>`.

## Đọc ở đâu

| Cần | Ở client gốc | Ở server gốc |
|---|---|---|
| Hành vi, luồng | `C/src/game/<feature>/<Prefix>Module.js` (`init`, `onGameMessage`, `cmdReceive*`), `ui/*.js` (`showGui`, `onTouchEndEvent`), `logic/<Prefix>Util.js` | handler xử lý cmd (`grep -rn <CMD_NAME> S/src/modules`) |
| cmd id | `C/src/gamemgr/CmdDefine.js` | `S/src/general/cmd/CmdDefine.java` |
| Field gói nhận | `cmd/<Prefix>ReceivePacket.js` → `readData()` | `Response<Tên>.java` → hàm ghi `put*` |
| Field gói gửi | `cmd/<Prefix>SendPacket.js` → `putData()` | class request → `unpackData()` / `read*` |
| Mã lỗi | `ErrorDefine.*` trong handler | `S/src/util/ErrorDefine.java` |
| Layout màn | `syncAllChild("content/<x>/<Gui>.json")` → `C/res/content/<x>/<Gui>.json` | — |
| Config | `logic/<Prefix>JSONConfig.js`, file `C/res/config/json/...` | config server cùng tên (nếu có) |
| Chữ | `fr.Localization.text("<key>")` → `C/res/localize/lang_vi.json` | — |
| Tracking | `PoolFunction.SYSTEM_LOG_CLIENT` trong feature | — |
| Gói của phần khác mà module nghe | `case EXCHANGE.CMD.<X>` không thuộc feature trong `onGameMessage` | — |

Feature ở nhánh khác: `git -C C show <nhánh>:src/game/<feature>/<File>.js`. Cần cả thư mục (layout, texture) thì:

```sh
git -C C archive <nhánh> res/content/<x> | tar -x -C .local/tmp/legacy/<nhánh>/
```

Không checkout.

## Folder: nhóm theo vai trò, không theo folder Cocos

Cocos đặt feature theo lịch sử (`src/game/event/<x>/`, `src/game/system/`, `src/game/supportmoney/`...), có tính năng rải ở nhiều
folder. Bản Godot gom một feature vào một folder `[<nhóm>/]<id>`, nhóm chọn theo vai trò (gate G0, `docs/tech/modules.md` mục
"Nhóm folder"):

- `src/game/event/<x>` là event có hạn giờ hay UI dùng chung của event thì vào `event/`; offer nằm trong `event/` của Cocos
  (`bonusfirstpay2026`, `piggybank`) vào `offer/`.
- Phần còn sống của `SystemModule` (`src/game/system/`) tách thành feature nhỏ thì vào `system/`.
- Tính năng Cocos rải nhiều folder (IAA ở `system/`, `supportmoney/`, `table/`...) gom về một feature, UI nhúng màn tính năng khác
  gắn qua điểm cắm của tính năng chủ. Design có bảng file Cocos sang file Godot để đối diff khi Cocos đổi (`docs/decisions.md` mục 62).

## UI port không ép 1-1

Trước task UI, dùng `dev-godot-art/references/port-ui.md` từ skill root: trace entry point/hook/config/registry → controller → layout tại cùng SHA; chốt port/reuse/skip/unresolved. Không convert cả folder, không coi thiếu literal grep là UI chết. File/class/root Godot chuẩn feature-first, có bảng tên Cocos → tên Godot và lý do bỏ/reuse; không giữ class GUI sai chuẩn chỉ vì là port. Converter dùng `--name` và `-o` theo mapping này. Giữ đủ hành vi đang dùng và protocol, không ép giữ cách chia file hay tên legacy.

## Kiểu field

Thứ tự và kiểu phải giống hệt. Server ghi "long" thành **double 8 byte** (`game/scripts/shared/net/packet_reader.gd`).

**Gói server → client:**

| Server ghi (`Response*.java`) | Client gốc đọc | Godot đọc (`PacketReader`) | Mock dựng (`PacketWriter`) |
|---|---|---|---|
| `putByte` | `getByte` | `get_byte()` | `put_byte()` |
| `putBoolean` | `getBool` | `get_bool()` | `put_bool()` |
| `putShort` | `getShort` | `get_short()` | `put_short()` |
| `putInt` | `getInt` | `get_int()` | `put_int()` |
| `putLong` | `getLong` hoặc `getDouble` | `get_long()` (ra `int`) | **`put_double(float(v))`**, không dùng `put_long` |
| `putDouble` | `getDouble` | `get_double()` | `put_double()` |
| `putStr` | `getString` | `get_string()` | `put_string()` |
| mảng | `getIntArray`… | `get_int_array()`, `get_long_array()`, `get_string_array()` | ghi `put_short(n)` rồi từng phần tử |

**Gói client → server:** `put_long()` ghi int64, đúng như server `readLong`. Các kiểu khác như trên.

Thời điểm (ms) server gửi dạng long: đọc bằng `get_long()`, so với `NetworkService.server_time()`.

## Đổi API Cocos sang base Godot

| Cocos gốc | Godot |
|---|---|
| `BaseModule.init`, `onGameMessage` switch | `BaseModule.on_init()` + `listen(cmd, cmd_receive_<tên>)` |
| `cmdReceiveXxx(cmd)` | `cmd_receive_xxx(p: BzPacket)`, parse bằng class gói `read(p.reader())` |
| `EXCHANGE.connector.sendPacket(cmd)` | `send(<Id>Cmd.X, PacketWriter.new()....bytes())` |
| `ModuleMgr` đăng ký, `project.json` | Không cần: `ModuleService` tự tìm `scripts/[<nhóm>/]<id>/<id>_module.gd` |
| `PoolFunction.regFunc/doFunc` trong feature | Hàm và signal của module |
| `PoolFunction` gọi sang feature khác | `ModuleService.get_module(&"<id>")` nếu feature đó đã port; chưa port thì ghi gap |
| `PoolFunction.SERVER_TIME` | `NetworkService.server_time()` (-1 khi chưa có) |
| `LOBBY_PLAYER_INFO` | `NetworkService.profile()` (`PlayerInfo`, chỉ có field code cũ đã đọc). Mock đặt `NetworkService.mock_profile` |
| `SHOW_DISABLE_SCREEN` / `HIDE_DISABLE_SCREEN` | `GuiService.show_waiting()` / `hide_waiting()` |
| `SHOW_MESSAGE_BOX`, `showOkGui` | `GuiService.show_ok(text, on_ok)`, `show_confirm(...)` |
| Top notify, toast | `GuiService.toast(text)` |
| `fr.Localization.text(key)` | `Localization.text(key, args)` |
| `Utility.numberToStr`, `millisToDateTime`, `milToRemainTimeFormat`… | `Utility.number_to_str`, `millis_to_date_time`, `mil_to_remain_time_format`… (README base mục 3) |
| `ErrorDefine.X` | `ErrorDefine.X` |
| `SYSTEM_LOG_CLIENT`, `gc.GROUP_NAME_LOG`, `gc.FEATURE_NAME` | `TrackingService.log_client`, `TrackingDefine` |
| `BaseScreen` + `syncAllChild` | `.tscn` root `BaseScreen`, node đặt tên theo layout, `%Ten` + `@onready` |
| `showDisable()` + `ActionGame.doZoomIn(root)` | `show_disable()` + `ActionGame.do_zoom_in(_frame)` trong `show_gui()` |
| `onTouchEndEvent` switch theo nút | `bind_button(nút, handler)` |
| `BaseScreen.extend` của slot, layer, icon lobby | `extends BaseView`: `bind_button`, `localize()` tự gọi (`BaseScreen` chỉ cho màn mở qua `GuiService`) |
| `onKeyboardPress` | `on_keyboard_press()` |
| `GameLoop.addFunction` đếm ngược | `_process` cập nhật khi đổi giây, hoặc `Timer` 1 giây, giờ lấy từ server |
| `cc.TableView` + Slot | `CellTableView` (`framework/ui/cell_table_view.gd`, `docs/framework/README.md` mục 4a): `create_cell` instantiate slot `.tscn`, `bind_cell` gọi `set_info`; chỉ dựng ô trong khung như gốc. Danh sách ngắn, cố định mới dùng `ScrollContainer` + `VBoxContainer`/`GridContainer` |
| `Utility.setTextBtn*` | `PopupButton` (`look`) hoặc theme `LegacyButton*` |
| `fr.Localization.resByLang` (ảnh chữ theo ngôn ngữ) | `LegacyArt.frame_by_lang("x.png")` (tên frame) / `LegacyArt.file_by_lang("content/.../x.png")` (ảnh rời), truyền tên bản Việt; chép đủ bản `_en/_th/_mm/...` vào list `tools/art/legacy/<id>.txt`. Ảnh khác cỡ thì đổi cỡ node quanh điểm neo |

## Toạ độ layout Cocos sang Godot

Layout Cocos Studio thiết kế 1136x640, gốc dưới trái, đơn vị px gốc. Godot 720 cao, gốc trên trái, `k = GameTuning.LEGACY_PX = 1.125`.

Node Cocos có `Position (x, y)` trong cha, `AnchorPoint (ax, ay)`, `Size (w, h)`, `Scale (sx, sy)`, cha cao `H` (px gốc). Control Godot:

```
left   = (x - ax * w * sx) * k
top    = (H - y - (1 - ay) * h * sy) * k
size   = (w * k, h * k)          scale = (sx, sy)
pivot_offset = (ax * w * k, (1 - ay) * h * k)
```

Node bám mép màn (`LayoutComponent` có `HorizontalEdge`/`VerticalEdge`, hoặc `PositionPercent*Enabled`) thì dùng anchor của Godot, không dùng toạ độ tuyệt đối. Cỡ chữ = cỡ gốc × k, làm tròn.

- **Xoay:** `RotationSkewX ≈ RotationSkewY` (lệch dưới 0,01°) là xoay thường, `rotation_degrees` = trung bình hai số (Cocos xoay theo chiều kim đồng hồ, Godot cũng vậy). Cocos Studio hay lưu xoay thành hai số lệch ở chữ số lẻ (`31.3039` / `31.3033`, nhãn "Vòng 1" của `ColorfulPathMapLayer.json`): so bằng tuyệt đối sẽ dựng nhầm thành skew làm chữ nghiêng méo. Hai giá trị khác nhau thật là xoay + skew theo ma trận Cocos (trục x quay theo `RotationSkewY`, trục y theo `RotationSkewX`): `Node2D` cha `rotation = Y`, `skew = X − Y` (vd `(0; 2,5)` là xoay 2,5° và skew −2,5°; đặt `skew = X` và bỏ Y là sai khi Y ≠ 0). Phần còn lại: Control không có skew, dùng `Sprite2D`/`Node2D` con có `skew`, hoặc ghi gap nếu gần đúng là đủ.
- **Chạm:** widget Cocos không bật `TouchEnable` thì chạm lọt xuống dưới. Control Godot mặc định chặn chạm (`MOUSE_FILTER_STOP`), nên node chỉ để hiển thị đặt `mouse_filter = MOUSE_FILTER_IGNORE`. Nút phủ cả màn để đóng (`btn_Hide`) thì giữ `STOP`.

Ảnh gốc tách bằng `tools/art/legacy_pull.py`, **chỉ những frame layout dùng** (`docs/art/legacy-pull.md`).

Ảnh dựng lại màn gốc để so:

```sh
uv run -q --with pillow --with numpy python3 -I tools/cocos_render/render.py <layout.json> <out.png> --res <thư mục res>
```

## Phụ thuộc chưa có trong base

Module gốc hay gọi các hệ chưa port, ví dụ thanh toán (`pm`, `PMSeaDefine`), mở khoá tính năng (`UNLOCK_FEATURE_*`), tutorial, first deal, offer.
- Ghi từng cái vào design mục "Phụ thuộc chưa có trong base", kèm `C/<file>:<dòng>`.
- **Feature thật sự cần hệ đó** (gọi hàm, đọc dữ liệu của nó) mà chưa có trong Godot: plan thêm **task port hệ đó trước** các task của feature, làm module riêng `game/scripts/[<nhóm>/]<hệ>/` theo đúng cách port một feature (gói, module, mock, test), chỉ phần feature cần. Kiểm `game/scripts/` trước: hệ đã port thì dùng lại qua `ModuleService.get_module(&"<hệ>")`.
- Chỉ đọc vài field có sẵn (ví dụ `NetworkService.profile().match_count`) thì đọc thẳng, ghi nguồn, không cần port cả hệ.
- Helper thuần (định dạng số, giờ, chuỗi) lấy ở `Utility` (đã port đủ hàm thuần của `Utility.js`, bảng ở `docs/framework/utility-port.md`). Không viết lại trong feature.
- Nối hệ hay feature vào lobby, HUD, bàn chơi của code cũ vẫn là gate G9.
