# Deep-dive Step 6 — Generate ui.yaml

Dispatch **1 Explore subagent** (client-only; server has no UI):

- **Subagent — client ui-states** (`<client_path>`, feature scope = CMD range `<lo>–<hi>` để định danh feature + UI folders/modules của feature):
  - Input context: ENGINE.md + ARCHITECTURE.md + PROJECT.md + `protocol.yaml` + `entities.yaml` + `bridges.yaml` + `flows.yaml` (just written).
  - Discover named UI surfaces **belonging to the feature** (feature's UI folders + surfaces driven by its flows/modules):
    - Scenes / screens / popups / overlays declared in feature's UI folders.
    - GUI components / widgets / buttons / lists.
    - Loading / waiting / blocking states (e.g. `showGUIWaiting` patterns).
    - Toasts / dialogs / error popups raised by feature flows.
  - For each UI surface:
    - Name + cite path:line (declaration).
    - **note** (1-2 câu, BẮT BUỘC): surface dùng để làm gì, khi nào hiển thị, role trong flow (vd "login screen, hiện ở app boot khi chưa có session"). Code phase đọc `note` để hiểu intent trước khi build scene.
    - **extends** (optional) — nếu controller class kế thừa một class IN-PROJECT khác (vd cocos `var SceneX = SceneBase.extend({...})` hoặc `SceneX extends SceneBase`), set `extends: "<ParentClassName>"`. KHÔNG set khi parent chỉ là framework base (cc.Node/cc.Layer/cc.Scene). Mục đích: design phase port hierarchy đúng để controller .gd `extends <Base>` (giữ shared behavior từ base), không default `extends Control/Node` mất hết hành vi base.
    - **elements** — every widget / UI node the porter must rebuild. Each `{name, role, note?, cite}`. Role must be one of: `button`, `input`, `label`, `list`, `toggle`, `image`, `container`, `progress`. Use `note` for validation rules, i18n keys, prefill hints. Form fields (text inputs, toggles, labels) belong here. Every interactive element must appear so the porter can wire it.
    - **states** — the distinct display modes the surface can be in (e.g. visible/hidden, error, empty, pending, each variant kind). Each `{id, desc, shows[], cite}`. **No `owner` field** — states describe the surface's own visual configuration, not which module raises them. Convention: `id = SURFACE.STATE`. `shows[]` lists which elements are visible in this mode. "If you want it showcased in art → model it as a state."
    - **reactions** — every client-side event the surface reacts to. Each `{id, trigger, case?, <≥1 effect key>, cite}`. Raw server packet KHÔNG model ở đây (decode/logic ở `flows.yaml`+`protocol.yaml`).
      - **trigger** — required prefix (exactly one of): `tap:` / `input:` / `lifecycle:` / `timer:` / `clock:` / `listen:` / `anim_done:` / `async:` / `recv:` + event/cmd name.
        - **`recv:CMD.X`** = UI update do **nhận response của CMD.X** (server-driven). BẮT BUỘC kèm **`case`** = tên outcome, **khớp 1 branch** trong `response_handler` của CMD.X ở `flows.yaml`. **Mỗi outcome → 1 reaction.** Gom cả source dùng signal lẫn source gọi-thẳng-UI (port chuẩn hoá hết về signal). Verify: CMD.X phải `wiring` S2C/BOTH + `case` khớp branch flows.
        - `listen:`/`async:` = event client **KHÔNG** từ CMD (local / bridge callback).
        - `tap`/`input`/`lifecycle`/`timer`/`clock`/`anim_done` = người dùng / vòng đời / thời gian.
      - **Discover server-driven reactions = trace từ flows (KHÔNG đoán).** Với mỗi `response_handler` trong `flows.yaml`: lấy `cmd` + duyệt `branches[]`; branch nào có bước đổi UI → 1 reaction `recv:<cmd> case:<branch.case>`, effect lấy từ bước UI đó. Branch nhiều UI step → multiple effect keys. Đối chiếu 1:1: thiếu branch-có-UI = miss; `case` không có trong flows = bịa.
      - **effect keys** (at least one required per reaction):
        - `emit: SIGNAL_ID` — the surface emits a signal outward, leading to a CMD dispatch or fan-out; the wire is resolved by `wiring.yaml`.
        - `to_state: STATE_ID` — the surface switches its display mode; must reference a `states[].id` on this surface.
        - `local: "desc"` — a self-contained mutation (e.g. view-only toggle, clear input field) with no outgoing signal and no state flip.
        - `animate: "desc"` — an animation/tween/swap is triggered; ported in the effect phase.
        - `sfx: "desc"` — a sound effect or BGM cue is played (e.g. `"win fanfare"`, `"deal sound"`); ported in the effect phase (mirrors `animate`). BGM entry on a surface = a `lifecycle:enter` reaction with `sfx`. Do NOT add a separate prose line for sound hooks — `sfx` is the structured home for all sound.
        - `navigate: "verb:target"` — a scene transition: `push:<scene>` (stack push), `replace:<scene>` (replace top), or `pop` (back, no target); ported in the code phase. Use `navigate` when the tap switches the active **scene** (as opposed to `to_state` which switches state within one surface).
      - **Delineation rule (avoid double-counting):** tap that sends to server or fans out → `emit`; tap that only mutates locally → `local`; anything that flips display mode within the surface → `to_state`; tap that switches the active scene → `navigate`; reaction that plays a sound → add `sfx` alongside other effect keys; add `animate` when the reaction also triggers an animation. A single reaction may carry multiple effect keys if the source handler does multiple things.
  - Cross-feature surfaces (declared elsewhere but invoked here) → mark `⚠ cross-feature — owner: <feature>`, stop.

Main agent renders `templates/ui.template.yaml` → write `<output_dir>/<feature>/ui.yaml`.

No verify subagent. ui derives from upstream (already grounded) + direct source reads. Server-driven `recv:` reactions được verify cơ học bởi `verify_gdd.py` (CMD tồn tại + wiring S2C/BOTH + `case` khớp branch `response_handler`).

**Human review gate**: Print "Step 6 ui.yaml xong tại `<path>`. Reply `ok` để tiếp Step 7 (usecases.yaml)." Wait.

## IMPORTANT — Xác minh UI liveness (đừng liệt kê surface chết)

Chỉ thêm 1 surface vào `surfaces[]` nếu **đọc source xác minh được** nó thực sự được tạo/hiển thị lúc chạy (có nơi khởi tạo hoặc đẩy lên màn hình). File source + code listener tồn tại KHÔNG đồng nghĩa nó được dùng.

- Tìm được nơi tạo/hiển thị → live → liệt kê.
- Không nơi nào trong source tạo ra nó → chết → `dropped[]` (reason "never instantiated"), KHÔNG liệt kê là live.

Với reaction trông như gửi 1 network command: đối chiếu `protocol.yaml` — nếu `wiring` của command đó là `S2C` (client chỉ nhận) hoặc `DEAD` (0 kênh sống) thì client KHÔNG gửi → reaction không phải `emit` gửi thật. Đừng model như gửi; nếu chỉ là hiệu ứng nội bộ thì dùng `local`/`to_state`.

`cite` resolve chỉ chứng minh dòng code tồn tại, KHÔNG chứng minh surface được dùng. (Xem `references/lessons-learned.md` Case 8.)

## Output contract (YAML)

Emit `<feature>/ui.yaml` per `templates/ui.template.yaml` schema. Hard rules:
- Mỗi surface/state/reaction có `id` ổn định + `cite: "file:line"` (file relative to client_path/server_path); elements dùng `name` (KHÔNG có `id`).
- CHỈ các ô trong template — thêm ô lạ = verifier L1 fail.
- KHÔNG bỏ ô `required` (đặc biệt `trigger` ở reactions, `role` ở elements) — rớt = orphan.
- KHÔNG bịa id/field không có trong source → đánh `[⚠ UNCERTAIN]` trong `cite` nếu chưa chắc, không tự fill.
- KHÔNG markdown table cho doc này nữa.
