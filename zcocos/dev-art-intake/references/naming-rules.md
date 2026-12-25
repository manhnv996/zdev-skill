# Quy ước đặt tên và folder cho `textures/`

Rút từ các feature đã làm: `bpcustom`, `heistevent`, `monthlygratitude`, `streakchampionshipevent`, `royalstickcollection`.
Feature đang làm đã có ảnh mang tiền tố riêng thì **kiểu tên đang có được ưu tiên** hơn bảng dưới. Folder thì không: ảnh mới luôn vào `textures/` (mục Sub folder).

## Khuôn tên

```
{tiền tố}_{nhóm}_{vai trò}[_{biến thể}][_{trạng thái}][_{ngôn ngữ}].png
```

- Chữ thường, chỉ `a-z 0-9 _`. Giữ định dạng file của art (`.png`, nền lớn có thể `.jpg`).
- Thành phần nào không có thì bỏ, không để từ giữ chỗ (`default`, `normal` cho ảnh chỉ có 1 trạng thái).

| Thành phần | Ví dụ trong repo |
|---|---|
| Chỉ vai trò | `rsc_bg.png`, `sc_icon_token.png`, `mg_btn_join.png` |
| Nhóm + vai trò | `mg_task_bg_active.png`, `sc_leaderboard_slot_bg.png`, `bp_lobby_highlight.png` |
| Biến thể | `bp_bg_epic.png`, `bp_popup_bg_end_rare.png`, `sc_btn_play_8ball.png` |
| Trạng thái | `rsc_slot_bg_locked.png` / `_claimable` / `_claimed`, `mg_progress_bg_active` / `_done` / `_expire` |
| Đánh số | `heistevent_challenge_slot_1.png`, `mg_guide_step_2.png` |
| Ngôn ngữ | `sc_text_event_name.png` + `_en` / `_th` / `_mm` |

## Tiền tố

Một tiền tố cho cả feature. Lấy theo thứ tự:

1. Ảnh đã có của feature mang tiền tố riêng: trong `textures/`, ảnh lẻ ở gốc folder, hoặc tên frame trong plist cũ (vd relichunt: `rh_popup_bg.png`, frame `rh_popup_main_stick_1.png` → `rh`).
2. Tiền tố đã ghi trong `dev-status.md`, spec, hoặc TODO trong Util (vd "đổi `atsevent_*` khi có art").
3. Chưa có → đề xuất ở Gate 1: viết tắt ngắn của tên feature (`mg`, `sc`, `rsc`, `bp`) hoặc tên rút gọn (`heistevent`). Kiểm tra không trùng feature khác: `rg --files res/content | rg "/{tiền tố}_[^/]*\.png$"`.

Tiền tố của gói art (`prefix` trong `manifest.json`) là tên nội bộ bên art, không dùng lại.

## Nhóm

Phần GUI mà ảnh thuộc về, lấy từ tên file UI:

| File UI | Nhóm |
|---|---|
| `{Prefix}MainGui`, ảnh dùng chung nhiều GUI | *(bỏ nhóm)* |
| `{Prefix}LobbyIcon` | `lobby` |
| `{Prefix}PopupGui`, `{Prefix}Popup{X}Gui` | `popup`, `popup_{x}` |
| `{Prefix}GuideGui` | `guide` |
| `{Prefix}ResultGui` | `result` |
| `{Prefix}Layer{X}`, `{Prefix}Node{X}Slot` | `{x}` — `task`, `reward`, `leaderboard`, `streak`… |

Vai trò dùng từ đã quen trong repo: `bg`, `btn`, `icon`, `text`, `title`, `bar`, `slot`, `border`, `line`, `tag`, `highlight`, `num`, `progress_bar`, `progress_bg`.

## Từ không được đứng cuối tên

```
vi  en  th  thai  mm  id  in  ru  es  cn  tr
```

Client coi đuôi này là bản theo ngôn ngữ: `LanguageMgr.getResByLanguage` thử `{tên}_en.png`, `{tên}_th.png`… và `dev-art` cũng gom nhóm ảnh chữ theo đúng các đuôi đó.
Biến thể hoặc trạng thái trùng một trong các từ trên → đổi từ:

| Art đặt | Vấn đề | Đổi thành |
|---|---|---|
| `qtl_panel_th.png` (th = treasure hunt) | trùng tiếng Thái | đưa `th` lên ngay sau tiền tố: `atsevent_th_bg.png` |
| `xxx_slot_in.png` (in / out) | trùng `_in` | `inside` / `outside`, hoặc từ code đang dùng |
| `xxx_card_id.png` | trùng `_id` | `idcard`, đổi thứ tự từ… |

Mã ngôn ngữ nằm **giữa** tên (`qtl_card_th_locked`) không gây lỗi nhưng vẫn đổi cùng lúc cho nhất quán.

## Biến thể (theme, tier, loại)

- **Token là mã ngắn, dễ đọc**: `epic` / `rare`, `8ball` / `card`, hoặc viết tắt theme của art (`th`, `rh`).
- **Không lấy key của code / server làm token để ghép chuỗi.** Code ánh xạ key → ảnh bằng `switch` / bảng tra tường minh (`MAIN_EVENT_NAME.TREASURE_HUNT` → bộ ảnh `th`). Ghép tên file trực tiếp từ key thì đổi key hoặc thêm event là gãy ngầm, và người bảo trì không nhìn ra quan hệ giữa key với tên ảnh.
- Vị trí mặc định: sau vai trò, trước trạng thái — `bp_popup_bg_end_epic.png`, `{tiền tố}_slot_bg_{biến thể}_{trạng thái}.png`.
- **Biến thể vị trí** — cùng một node nhưng ô ở vị trí đặc biệt dùng ảnh khác (hộp cuối vòng, ô đầu, ô đặc biệt): ảnh ô thường **không có hậu tố**, ảnh vị trí đặc biệt = tên ô thường + **hậu tố vị trí ở cuối cùng**, sau cả trạng thái. Không chèn từ vào giữa (`slot_big_bg`) — nhìn tên không ra đó là cùng một bộ.
  ```
  atsevent_slot_bg.png            atsevent_slot_bg_last.png
  atsevent_slot_bg_claimed.png    atsevent_slot_bg_claimed_last.png
  ```
  Từ chỉ vị trí lấy theo code nếu có (`isLastBox` → `last`).
- Token trùng mã ngôn ngữ (`th`…): đặt **ngay sau tiền tố** cho cả nhóm biến thể đó — `atsevent_th_bg.png`, `atsevent_rh_bg.png`, `atsevent_th_slot_bg_locked.png`. Trong repo mọi ảnh kết thúc `_th.png` đều là bản tiếng Thái đi kèm ảnh gốc; để `th` ở cuối thì sau này chỉ cần có thêm ảnh gốc cùng tên là thành đúng mẫu ảnh tiếng Thái.
- Ảnh dùng chung mọi biến thể: không có token biến thể.
- Art chỉ giao một phần biến thể (2 trên 6 theme): vẫn đặt tên theo biến thể, báo số biến thể thiếu ở Gate 2. Không nhân bản ảnh cho biến thể thiếu — cách fallback là quyết định của user và `dev-art`.

## Trạng thái

- Đuôi cuối cùng (trước đuôi ngôn ngữ nếu có).
- Một trạng thái là **một từ**, không có dấu gạch dưới bên trong — để các ảnh cùng nhóm chỉ khác đúng từ cuối.
- Giữ từ của art nếu nằm trong bộ từ quen dưới đây. Art dùng từ ghép hoặc phủ định (`not_reached`) → lấy tên trạng thái tương ứng trong code (`MILESTONE_STATUS.LOCKED` → `locked`). Chỉ đổi hẳn sang từ của code khi code ghép chuỗi trực tiếp từ giá trị đó:
  `active done expire` · `locked claimable claimed` · `normal selected` · `enable disable dis` · `win lose` · `open close` · `reached` · `ready`.
- Asset chỉ có 1 trạng thái (`states: ["default"]`), hoặc "trạng thái" chỉ lặp lại tên vai trò (`qtl_track_track`, `qtl_bar_fill_fill`) → không có đuôi trạng thái.
- Các ảnh của một nhóm trạng thái phải chung thân tên. Kích thước khác nhau giữa các trạng thái (viền sáng nở ra ngoài) → ghi vào bảng gắn ảnh, không sửa ảnh.

## Ảnh chữ và ngôn ngữ

**Nhận biết** — cần ít nhất một dấu hiệu, và luôn mở ảnh xác nhận:

- Tài liệu của art ghi chữ vẽ sẵn trong ảnh.
- Tên có `text`, `title`, `logo`, `label`, `name`.
- Chữ thấy trên mockup nhưng không có trong `texts[]` của `gui_manifest.json` (`texts[]` là chữ client render bằng font).
- Mở ảnh thấy chữ.

**Đặt tên**: `{tiền tố}_[nhóm_]text_{nội dung}.png` — `sc_text_event_name`, `heistevent_result_text_win`, `rsc_text_stats`, `sc_guide_text_title`.

**Ngôn ngữ**:

- Tiếng Việt là ảnh gốc, **không đuôi**.
- Bộ chuẩn hiện tại: `_en`, `_th`, `_mm`. Thêm `_es`, `_id`, `_in`, `_ru` khi art có giao.
- Ngôn ngữ không có file riêng thì client rơi về `_en`; không có `_en` thì dùng ảnh gốc.
- Art giao theo kiểu khác thì quy về kiểu trên: đuôi `_vi` / `_vn` → bỏ đuôi; folder `vi/ en/ th/` → đuôi tên; `_thai` → `_th`; `_my` → `_mm`.
- Thiếu bản ngôn ngữ: copy các bản đang có, đưa bản thiếu vào "cần báo art". Không copy bản khác thành bản thiếu.
- Chữ nằm chết trong ảnh nền (panel có tiêu đề vẽ sẵn): cần art tách lớp chữ, hoặc giao cả ảnh nền theo từng ngôn ngữ → báo art, user quyết.

## Sub folder

| Folder | Chứa |
|---|---|
| `textures/` (gốc) | Màn chính, thanh / icon lobby, ảnh dùng chung |
| `bg/` | Ảnh nền lớn: toàn màn, panel chính |
| `popup/`, `guide/`, `result/` | Theo loại GUI |
| `{layer}/` (`challenge/`, `roadmap/`) | Khi một layer có từ khoảng 6 ảnh riêng trở lên |

- Ảnh mới **luôn** nằm trong `{folder feature}/textures/`, chưa có thì tạo (`apply` tự tạo) — kể cả feature cũ đang dùng plist hoặc để ảnh lẻ ở gốc folder (vd relichunt: plist + `rh_*.png` ở gốc → ảnh mới vào `relichunt/textures/`).
- Không đụng bộ cũ: không pack lại / sửa `.plist`, không tách frame, không di chuyển hay sắp lại ảnh cũ. Frame / ảnh cũ hết node dùng sau khi gắn → chỉ liệt kê ở báo cáo (`leftover` chỉ dò `textures/`, frame trong plist thì tự ghi).
- `textures/` đã có sub folder thì theo cấu trúc đó.
- Ít ảnh (dưới khoảng 25) và chỉ một màn: để hết ở gốc, cùng lắm tách `bg/`.
- Tên file không trùng nhau giữa các folder, và không trùng tên frame trong plist cũ của feature.
- Không giữ folder `GUI_xx` của art: ảnh dùng chung nằm lặp ở nhiều folder đó.

## Sprite dùng lại (art không xuất file)

`reuse_path` là đường dẫn trong repo art, dạng `…/{TênPlist}/{frame}.png`:

| Trường hợp | Xử lý |
|---|---|
| Frame trong plist chung (`CommonContent`, `iconStickContent`) | Không copy. Xác nhận frame có trong client: `rg -l "{frame}.png" res --glob "*.plist"` |
| Node UI đang dùng frame khác tên art ghi (art: `common_green_btn`, UI: `common_new_btn_green.png`) | Giữ theo file UI, ghi chú chỗ khác trong bảng |
| Ảnh lẻ của feature khác (`bpcustom/textures/bp_icon_tick.png`) | Copy vào `textures/` của feature với tiền tố riêng, nguồn ghi `repo:res/content/…` — feature kia có thể bị gỡ khỏi gói sau này |
| Icon lấy từ dữ liệu lúc chạy (hộp quà theo `giftId`, avatar) | Không phải ảnh của feature, bỏ qua |

## Ví dụ: gói Quà Tích Lũy

Gói art dùng tiền tố `qtl`, theme `th` / `rh`; client dùng tiền tố `atsevent`, giữ mã theme `th` / `rh` nhưng đặt ngay sau tiền tố:

| Art | Client | Áp quy tắc |
|---|---|---|
| `qtl_panel_th.png` | `bg/atsevent_th_bg.png` | nền lớn → `bg/`; `th` không được đứng cuối |
| `qtl_card_th_claimable.png` | `atsevent_th_slot_bg_claimable.png` | nhóm theo node `NodeRewardSlot`; trạng thái ở cuối |
| `qtl_card_big_locked.png` (hộp cuối vòng) | `atsevent_slot_bg_last.png` | biến thể vị trí: tên ô thường + `_last` ở cuối |
| `qtl_card_big_claimed.png` | `atsevent_slot_bg_claimed_last.png` | hậu tố vị trí đứng sau cả trạng thái |
| `qtl_track_track.png` | `atsevent_progress_bg.png` | bỏ từ lặp; từ vai trò quen |
| `qtl_bar_fill_fill.png` | `atsevent_progress_bar.png` | 4 bản sao trong gói → 1 file |
| `qtl_node_not_reached.png` | `atsevent_milestone_bg_locked.png` | nhóm theo node `image_BgMilestone2` |
| `qtl_tick` (không xuất) | `atsevent_icon_tick.png` | ảnh lẻ của bpcustom → copy riêng |
