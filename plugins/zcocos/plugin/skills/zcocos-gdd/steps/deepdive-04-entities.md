# Deep-dive Step 4 — Generate entities.yaml

Dispatch **1 Explore subagent** (same shape as Step 2 trace phase, no verify).

**Trace direction**: grep feature folder (+ cross-feature folder nếu liên quan) để tìm hết entities. Không miss, không bịa.

- Sweep `<client_path>/<feature_folder>` cho mọi declaration. Project dùng **cocos2d-js** — class root là `cc.Class.extend({...})`; mọi class khác extend trực tiếp hoặc gián tiếp từ đây. Project có convention base classes riêng (module base, packet base, ...) — đọc ENGINE.md/ARCHITECTURE.md để biết tên cụ thể; mô tả dưới đây theo **shape/behavior**, không theo tên.

  Patterns (mỗi pattern: cách nhận diện qua **shape**, cách extract fields):

  - **Class declaration** — bất kỳ `<lhs> = <Base>.extend({...})` ở top-level. `<lhs>` có/không `var` (globals OK). `<Base>` chain ngược về `cc.Class`. Grep: `\.extend\s*\(`.
    - Nếu `<Base>` là 1 entity khác trong feature/cross-feature (vd `SmsGoldPack = PaymentGoldPack.extend({})`) → set `extends: ENT.PaymentGoldPack` ở entity con. Inheritance này porter phải giữ (Godot class kế thừa).
    - Bỏ qua `extends` khi `<Base>` là framework base (`cc.Class`, `cc.Layer`, `cc.Scene`, etc.) hoặc base class project-level chưa được model thành entity riêng.

  - **Module singleton (CMD-listener owner)** — class có ctor đăng ký CMD range listener. Nhận diện qua **behavior**: ctor gọi một method với 2 arg numeric range (mapping CMD lo→hi sang module này), hoặc đăng ký vào một module registry singleton. Tên method/base class do project tự đặt (xem ARCHITECTURE.md). `kind: autoload`. Fields = mọi `this.xxx = ...` trong ctor + setter methods. Untyped object init (`this.xxx = {}`) → shape lấy từ setter site, forward-trace enumerate key.

  - **Const/enum namespace** — `<X> = <X> || {}; <X>.FOO = ...` (idempotent init pattern) hoặc `var <X> = {A: 1, B: 2}` top-level. Nested object literal value làm sub-enum → 1 enum entity / nested obj.

  - **Field assignment trong class body**:
    - Ctor: `this.xxx = <literal>` → field với default value đó.
    - Setter/handler: `this.xxx = arg` / `this.xxx = parsedValue` → field runtime.
    - `setData(config)` / `init(config)`: `this.xxx = config["key"]` → implies external config shape có key.
    - **CHỈ extract `this.xxx = ...`**. KHÔNG đưa method call vào fields (bất kỳ setter/registration call như `_super(...)`, đăng ký listener, super init — đây là config wiring, không phải state).

  - **Composition** — `this._x = new <Type>()` → `<Type>` là entity khác CHỈ KHI nó thoả 1 pattern entities ở trên (class data thuần / module / enum). Nếu `<Type>` là UI surface / wire packet / bridge wrapper → KHÔNG include (thuộc layer khác); chỉ note cite tại site composition.

  - **External data load**:
    - JSON config: bất kỳ call load JSON file rồi parse (`cc.loader.loadJson` / `cc.loader.loadRes` / `require('*.json')` / file-utils + `JSON.parse`). Cite = loader-site.
    - Local persistent store: bất kỳ key-value/file persistence API (`cc.sys.localStorage` / `jsb.fileUtils.writeStringToFile`/`getStringFromFile` / SDK-specific store). Model store = 1 entity, fields = các KEY truy cập.

- **KHÔNG include (thuộc layer khác)**:
  - **Wire packet classes** (out-bound/in-bound — class set CMD id + có method serialize/parse) → thuộc `protocol.yaml` (step 2). Skip.
  - **Native bridge calls** (`jsb.reflection.callStaticMethod`, SDK wrapper objects, platform branch) → thuộc `bridges.yaml` (step 4b). Skip.
  - **UI surfaces** — class extend (trực tiếp/gián tiếp) từ scene/layer/widget/sprite base (vd `cc.Scene`, `cc.Layer`, `cc.Sprite`, `ccui.Widget`, hoặc project-specific UI base — xem ARCHITECTURE.md). Thuộc `ui.yaml` (step 6). Folder thường tên `graphics/`/`scenes/`/`ui/` — skip mặc định.
- Cross-feature: nếu feature chạm module khác (vd login chạm `userInfo` dùng chung) → sweep folder đó nữa. Cross-feature entity → mark `⚠ cross-feature — owner: <feature>`.
- Mỗi entity/field BẮT BUỘC có `cite: "file:line"` thật, mở được, đọc được. Không suy diễn shape từ tên.
- Shape inferred từ usage (JS untyped object) → enumerate field user-code thực sự đọc/ghi, cite tại access-site.
- Không chắc → đánh `[⚠ UNCERTAIN — <lý do>]` trong cite, KHÔNG tự fill.

- **Subagent — client data-models** (`<client_path>`, feature's CMD range `<lo>–<hi>`):
  - Input context: ENGINE.md + ARCHITECTURE.md + PROJECT.md + `protocol.yaml` (CMD range cho feature scope).
  - Discover theo patterns ở block trên (sweep folder, grep theo shape/behavior). Lưu ý đặc biệt:
    - **Runtime-state singletons quan trọng nhất** — module objects whose flags/counters drive flows. Flows `read`/`write` các field này; MISS = flows orphan. Fields = các member in-range logic thực sự chạm, không phải toàn bộ.
    - **Config tables** — small (≤ ~20 rows) → `fields[]` với value inline. Large/JSON file → pattern B (`source_file` only, no `fields[]`) như "JSON-derived data § 1" dưới.
  - Mỗi entity: id, kind, **note** (1-2 câu mô tả role: entity dùng để làm gì, ai read/write, drive flow nào), declared fields (name + type + optional field-level note nếu ý nghĩa không hiển nhiên từ tên), cite path:line.
  - Cross-feature entities → `⚠ cross-feature — owner: <feature>`, stop, không redocument.

Main agent renders `templates/entities.template.yaml` → writes `<output_dir>/<feature>/entities.yaml`.

No verify subagent — trust folder sweep + direct source reads. Uncertainty đánh `[⚠ UNCERTAIN]` trong cite.

**Human review gate**: Print "Step 4 entities.yaml xong tại `<path>`. Reply `ok` để tiếp Step 5 (flows.yaml)." Wait.

## Output contract (YAML)

Emit `<feature>/entities.yaml` per `templates/entities.template.yaml` schema. Hard rules:
- Mỗi element có `id` ổn định + `cite: "file:line"` (file relative to client_path).
- CHỈ các ô trong template — thêm ô lạ = verifier L1 fail.
- KHÔNG bỏ ô `required` (đặc biệt `owner`/`driver` ở ui/flows) — rớt = orphan.
- KHÔNG bịa id/field không có trong source → đánh `[⚠ UNCERTAIN]` trong `cite` nếu chưa chắc, không tự fill.
- KHÔNG markdown table cho doc này nữa.

## JSON-derived data — model it, đừng chỉ cite file JSON

Data mà logic phụ thuộc vào LUÔN là entity, kể cả khi không có class backing. KHÔNG được "chỉ trỏ tới file `.json`".

1. **Config JSON**: subagent emit `id` + `kind: resource` + `source_file` (relative tới `<client_path>`) + `cite` (loader-site trong cocos code). **CẤM** emit `fields:` / `shape:` / `consumed_paths:`. Cấu trúc JSON là chính file đó — code phase load để convert sang `.tres` và impl đọc JSON trực tiếp khi viết accessor.
2. **Object serialize/deserialize qua JSON** (vd object client build rồi `JSON.stringify` truyền vào wire field, hoặc `JSON.parse` chuỗi từ wire): model object đó thành entity `kind: runtime`, ghi provenance vào `type` (vd `"obj (JSON.stringify'd → CMD1 userData)"`). Wire field bản thân nó nằm ở `protocol.yaml`; ở đây chỉ document shape internal của object.
3. **Logic đọc JSON inline, không có class** (`blob.foo.bar` trên object đã parse): tách 2 phần — (a) **data** thành entity (`resource` nếu config, `runtime` nếu blob runtime), `cite` → nguồn JSON, enumerate đúng các key được đọc; (b) **nơi đọc** dùng `flows` step-level `reads: [ENT.X.key]` với `cite` = access-site. Combo entity + field-level reads xử lý trọn vẹn, không cần thêm field schema.
