# Step 5 — Impl (GREEN: code cho tests pass)

Mục tiêu: viết logic thật vào skeleton (đã tạo ở Step 4) cho tới khi **tất cả tests XANH** (`Failing: 0`). Đây là pha GREEN của TDD — code tối thiểu để pass tests đã ĐỎ ở Step 4 — Failing: 0.

Không tương tác với user trong quá trình chạy — nếu gặp dependency ngoài spec thì dừng hỏi.

## Bước 1 — Load context (một lần, trước khi bắt đầu)

```
specs/{feature}/code/testcases.md    → test plan (đích cần pass)
client/tests/{feature}/              → test functions ĐỎ ở Step 4 (đích GREEN)
client/modules/{feature}/            → skeleton (class + method trả default) đã tạo ở Step 4 — điền logic vào đây
specs/{feature}/code/plan.md         → task list, thứ tự, files cần điền
specs/{feature}/code/spec.md         → classes, API, protocol mapping
specs/{feature}/design/flows.yaml    → state machine chi tiết
specs/{feature}/design/entities.yaml → types, constraints
specs/{feature}/design/protocol.yaml → server events và handlers
specs/{feature}/design/bridges.yaml  → native bridge contracts (khi bridges: non-empty)
specs/{feature}/design/ui.yaml       → UI surfaces: elements (mockup) + states + reactions
specs/{feature}/design/wiring.yaml   → seam contract: connections (signal→handler) + lifecycle + deferred
specs/{feature}/handoff/design-to-code.yml → cross_feature_calls, inbound_cross_feature, cross_module_signals, tbd_blockers
.zcocos.local.json                   → godot_path để chạy test GREEN (Bước 3)
specs/{feature}/checklist.yml        → verify code.test: done
```

Nếu `code.test` chưa `done` → dừng, báo orchestrator quay lại Step 4 (steps/04-tdd.md) trước. **Tests phải ở trạng thái ĐỎ trước khi impl** — đó là cái GREEN sẽ làm cho pass.

**Note framing**: trường `note` trên entity/surface/procedure/bridge ở design yaml mô tả **cocos source** (passthrough từ GDD). Dùng làm **intent reference** — đọc note để biết cocos làm gì + WHY, sau đó implement bằng Godot API (tra `ARCHITECTURE.md`/`ENGINE.md` cho tên cụ thể). KHÔNG copy API/class name/method cocos vào Godot code (vd note "cc.sys.localStorage.setItem" → Godot dùng `FileAccess`/`ConfigFile`, không phải `cc.sys`).

Đọc 4 field handoff để impl đúng (field rỗng `[]` → bỏ qua):
- `cross_module_signals` — signal mà feature khác lắng nghe. Emit **đúng tên + payload type** các signal này; không đổi tên, không bỏ.
- `cross_feature_calls` — call fan-out OUTBOUND (mỗi entry `{call, target, trigger, cite}`). **Wire có chủ đích, không coi là "dependency lạ" để dừng bừa**: `target` module đã tồn tại → gọi/emit thật; chưa tồn tại → emit signal/enqueue placeholder + ghi `# TODO: wire {call} → {target} khi module có`, tiếp tục, **không chặn pipeline**.
- `inbound_cross_feature` — call INBOUND: feature KHÁC gọi VÀO feature này (mỗi entry `{call, driver, trigger, cite}`). Caller sống ở feature khác nên specs của feature này KHÔNG nhắc tới — **đây là nguồn hay bị bỏ sót nhất**. Với mỗi entry:
  1. **Wire receiver phía consumer**: subscribe signal của driver / expose public handler để driver gọi tới, tại đúng `trigger`. **Không để API mồ côi** (define `send_*`/handler mà không ai kích hoạt).
  2. **Resolve TODO phía driver**: driver thường đã port TRƯỚC và để lại `# TODO(wire khi {feature} ported)`. Grep các module đã port cho TODO có nhắc tên feature này → nối thật (gọi/emit) ngay, xóa TODO. Đây là khúc khép vòng — nếu chỉ làm bước 1 mà bỏ bước 2, call vẫn không bao giờ chạy.
  3. Driver CHƯA port → chỉ làm bước 1 (điểm nhận sẵn sàng); bước 2 sẽ do lần code driver sau đảm nhiệm (lúc đó target đã tồn tại → `cross_feature_calls` của driver nối thẳng).
  Sau khi wire, đối chiếu: mọi public API mà inbound entry hàm ý phải có ≥1 caller/subscriber thật.
- `tbd_blockers` — nếu task hiện tại chạm 1 blocker chưa giải quyết (vd transport wire opaque) → **dừng, hỏi user** ngay trước khi code task đó, kèm nội dung blocker.

**Sau bước này không đọc lại toàn bộ design/spec.** Nếu cần tra cứu trong lúc impl, đọc đúng file cụ thể, không đọc lại hết.

## Bước 2 — Implement từng task (fill skeleton)

Skeleton (class + method signatures trả default) đã có từ Step 4. Việc ở đây là **điền logic thật** vào, không tạo lại từ đầu. Lặp qua từng task trong plan.md theo thứ tự. Với **mỗi task**:

### 2a — Viết code (điền logic vào skeleton)

Public API (method, signal, class) phải match đúng `spec.md` — không thêm ngoài spec. Điền logic vào skeleton (đã có từ Step 4), đủ để pass test tương ứng. Private helper bên trong implementation chỉ OK khi: logic đó được gọi ≥ 2 lần trong cùng file **và** không cần export ra ngoài module. Nếu không đủ cả hai điều kiện → inline, không tạo helper riêng.

Write tool ghi `.gd` trực tiếp (đường dẫn tuyệt đối).

**Task là native bridge (từ section Native bridges trong spec):** điền logic theo đúng loại đã phân trong spec, đọc contract từ `bridges.yaml`:

- **native-plugin** (`plugin_path` không null): file tại `plugin_path`, `extends Node`, **không** `class_name`, expose qua autoload. Implement đúng `invoke_api` và **emit đúng các signal trong locked contract** mà `callback_shape`/`notes` khai báo — không đổi tên, không thêm/bớt signal. Nếu `bridges.yaml` đánh dấu bridge là STUB / `available: ⚠ TBD` / placeholder → stub emit `"not_implemented"` (hoặc reason tương ứng) đúng contract, **không bịa** logic SDK thật. Provider có divergence (field thừa không có slot trong signal, không có cancel code) → xử lý đúng như `notes`, không tự "chuẩn hoá".
- **HTTP flow** (`plugin_path: null`): **không** tạo file plugin. Implement bằng `HTTPRequest` trong module, dùng GatewayService + ServerConfig constants như `notes`/`porter_action` chỉ định. Map response dict đúng `callback_shape`.

Nếu `bridges.yaml` để trống contract (placeholder, không có callback shape) → **dừng, hỏi user**, không tự suy ra.

**Task là wiring/composition (từ `wiring.yaml`):** đây là lớp nối các part lại — code-phase hay miss, để rời = feature chết dù test unit xanh. Impl đúng theo wiring.yaml:
- Mỗi `connections[]`: tạo `connect(signal, handler)` tại đúng `wired_by` (vd trong `{Target}._ready`, lấy handle module qua composition_root). Signal (UI/bridge) và handler (module) đã có sẵn — chỉ **nối**, không viết lại.
- Mỗi `lifecycle[]`: gọi method từ đúng Godot callback ở `trigger` (`_ready`/`_enter_tree`/...). **Cấm để method orphan** (define mà không caller).
- `deferred[]`: target chưa ported → emit signal/enqueue placeholder + `# TODO(wire khi {feature} ported)`, không chặn.
- Marker `[⚠ ...]` trong wiring.yaml (handler thiếu param, signal không handler, BLOCKED) → **dừng, hỏi user**, không tự bịa nối.

### 2b — UI controller: headless-safe + mockup .tscn + reactions

**Controller `.gd` extends**: dùng `extends <Base>` đúng theo `surface.extends` trong `ui.yaml`. KHÔNG default `Control`/`Node` khi field này set. Nếu `extends` reference 1 controller khác trong feature/cross-feature → file đó phải port trước (hoặc có `class_name`); reference chưa tồn tại → để `extends <Base>` + `# TODO(port <Base>)`. Bỏ field `extends` (gdd không có inheritance) → fallback theo `kind`: scene/popup/overlay → `Control`, component → `Node`.

**Mockup `.tscn`** từ `ui.yaml` — 1 file/surface non-dropped tại `surface.scene_path` (relative client/): root theo `kind`+`controller`, node con tên = `elements[].name`, type suy từ `role`: button/input/toggle → `Button`/`LineEdit`/`CheckBox`; list → `Container`; label/image → `Label`/`TextureRect`; progress → `ProgressBar`; container → `Control` + `# TODO(art)`.

**Layout = phỏng đoán, KHÔNG đọc Cocos JSON.** Suy từ `ui.yaml` (tên/role/`kind`/`states[].shows`): anchor preset + container (`VBoxContainer`/`HBoxContainer`) + vị trí tương đối sao cho scene **render + click được**, KHÔNG stack về (0,0). Toạ độ thật do art-phase (step 06) convert JSON rồi **ghi đè cả file**. Đầu mockup đặt comment (`.tscn` dùng `;` KHÔNG phải `#`): `; TODO(art): layout phỏng đoán — art sẽ đè`.

Controller `.gd` vẫn **headless-safe**, KHÔNG hard-depend mockup:
- Mọi truy cập node bọc `has_node(path)` guard — không có scene thì nhánh đó skip, không crash.
- Button/UI handler **gọi server / fan-out ra module khác** → chỉ **emit signal** (vd `login_requested.emit(SocialName.FACEBOOK)`); logic do module nghe signal xử lý.
- Việc cần scene/node thật (tween, animation, scene swap, bind cụ thể) → để `# TODO(art-phase): ...` cho art wire sau.
- Expose state qua method đọc (vd `get_ui_state()`) để test assert.

**Reactions — wire mọi trigger từ `ui.yaml reactions[]`:** `reactions[]` liệt kê mọi event client-side mà surface phản ứng, **gồm cả `recv:CMD.X` = server-driven (UI update khi nhận response của CMD.X)**. Đây là lớp pipeline-trace-theo-CMD bỏ sót → không wire thì surface thành **vỏ rỗng**. Với mỗi `reaction`, nối **1 handler** tại đúng điểm Godot theo `trigger`:

| trigger prefix | Nối vào |
|---|---|
| `tap:<E>` / `input:<E>` | `connect` signal của node E (`Button.pressed` / `LineEdit.text_changed` / ...) |
| `lifecycle:<show\|hide\|enter\|exit>` | `_ready` / `_enter_tree` / `_exit_tree` / `show()` / `hide()` |
| `timer:<name>` | `Timer` node / `get_tree().create_timer()` + callback |
| `clock:<cond>` | hỏi `TimeService` autoload rồi rẽ nhánh |
| `listen:<event>` | `connect` tới signal của autoload event-bus |
| `anim_done:<name>` | `Tween.finished` / `AnimationPlayer.animation_finished` |
| `async:<name>` | `await` / connect signal của bridge (KHÔNG phải response server) |
| **`recv:CMD.X`** (+ `case`) | **server-driven — đây là chỗ network→UI.** Hook điểm xử lý response CMD.X (NetworkService / response_handler ở flows): response_handler decode → xác định outcome → khi outcome == `case` thì chạy effect của reaction. Headless-safe: bọc guard, test bơm response giả. |

Thân handler theo **effect key** (≥1 key, có thể nhiều):
- **`emit: SIG`** → khai báo signal (nếu chưa có) + `SIG.emit(...)`. Signal này do module/wiring nhận — không cần biết consumer ở đây.
- **`to_state: ST`** → đổi state machine sang ST (gọi method state machine nội bộ của controller).
- **`local: "…"`** → đọc `cite` trong reaction để port mutation tại chỗ (đổi visible, set text, rebuild list, start/stop timer, đọc TimeService rẽ nhánh...). **Phải port hành vi thật tại `cite` từ nguồn thật (config/entity/state) — kể cả khi handler gọi 1 accessor ở module, accessor đó cũng phải đọc nguồn thật. CẤM bịa logic/giá trị giả** (bất kể dạng: data, số, công thức, quyết định nhánh, side-effect, no-op giả vờ làm việc) để "trông như chạy". Chưa port được → placeholder neutral **kèm `# TODO(<cite>)` rõ**, đừng nguỵ trang stub thành thật (false-green: showcase/fixture xanh nhưng live render/chạy sai). Stub trung thực = trả rỗng/neutral + `# TODO`; bịa = chế logic/giá trị giả-hợp-lý KHÔNG `# TODO`.
- **`animate: "…"`** → nối handler, phần hình để `# TODO(effect): <cite>`.
- **`navigate: "<op>:<scene>"`** (`push`/`replace`/`pop`) → gọi scene-transition owner của project (xem `ARCHITECTURE.md § UI / Scene`), fallback Godot built-in `get_tree().change_scene_to_file("res://{scene_path}")`. Bọc headless guard — owner chưa có thì skip nhánh.
- **`sfx: "…"`** → nối handler (wire điểm trigger), nhưng phần âm thanh thật để `# TODO(effect): <cite>` cho effect phase xử lý (giống `animate`). Không bịa SoundManager/AudioStreamPlayer — chỉ để comment placeholder.

Handler vẫn **headless-safe** (bọc `has_node` guard, không crash khi chưa có scene). **Coverage: mọi reaction có handler; mọi signal từ `emit` được khai báo** — song song luật no-orphan của wiring.

### 2c — Xong task

Code + UI cho task xong → đánh dấu `[x]` task trong plan.md, sang task tiếp theo.

---

**Self-check mỗi file trước khi sang task tiếp:**
- Type hints đầy đủ trên var, param, return?
- Null check trước khi access node/resource?
- Không hardcode string/number — dùng const?
- Signals thay vì direct method calls giữa nodes?
- (nếu là native-plugin) Đúng `extends Node` không `class_name`, emit đủ signal locked contract?
- (nếu là HTTP flow) Không tạo nhầm thành plugin — dùng HTTPRequest qua GatewayService?
- Có class/method nào trong file này không có trong spec.md? → Giải thích lý do hoặc xóa.

---

Nếu gặp dependency ngoài spec (class/module chưa tồn tại) → **dừng ngay, hỏi user** trước khi tiếp tục.

## Bước 3 — Chạy test, đưa về XANH (GREEN) + fixbug loop

Chạy test theo đúng runner ở Step 4 Bước 4 (Godot từ `.zcocos.local.json godot_path`). Parse dòng `Totals`.

**Đích theo scope:**
- **Flat** (cả feature 1 lần): `Failing: 0`.
- **Split per-wave**: chỉ làm XANH test thuộc scenarios của wave này; test wave chưa impl vẫn ĐỎ (bình thường). Yêu cầu: `Failing` **giảm** so wave trước **và** không test đã xanh nào bị đỏ lại (no regression). `Failing: 0` chỉ đạt sau wave cuối.

Nếu còn fail (test thuộc scope), mỗi vòng fixbug phải đủ 3 bước (tối đa 3 vòng):
1. **Hypothesis**: "Test fail vì [lý do cụ thể trong impl]"
2. **Change**: sửa đúng dòng gây lỗi trong `client/modules/{feature}/` — không refactor xung quanh, không "cải thiện" ngoài scope fix. **Không sửa test** trừ khi test sai logic (phải giải thích lý do nếu sửa test — test đã được duyệt ở Step 4).
3. **Verify**: chạy lại test, so kết quả với hypothesis.

Điều kiện dừng:
- Vòng 3 vẫn fail → dừng, báo orchestrator kèm error cụ thể.
- Dừng sớm: vòng 2 fail **cùng error** như vòng 1 → fix sai hướng, dừng ngay.

Không tự ý bỏ/skip test.

## Bước 4 — Fill status vào testcases.md

Cập nhật cột status trong `specs/{feature}/code/testcases.md` cho các test vừa XANH: `planned` → `pass`. Dòng `N/A — dormant per design` giữ nguyên. (Split: chỉ fill test thuộc wave này; test wave sau vẫn `planned`.) Cập nhật coverage summary khi đã đạt `Failing: 0`.

## Bước 5 — Update checklist (CHỈ khi có evidence GREEN)

**Split per-wave:** wave chưa phải cuối → **KHÔNG** set `code.impl: done`. Báo orchestrator `Totals` (Failing giảm) để spawn wave tiếp. Chỉ wave cuối (Failing: 0) mới qua tiền điều kiện dưới.

**Tiền điều kiện bắt buộc** (flat, hoặc split-wave-cuối; fail bất kỳ → KHÔNG set done):
- [ ] Có dòng `Totals  ─ Scripts: N   Tests: X   Passing: P   Failing: F` thật từ stdout với `Failing: 0`.
- [ ] testcases.md đã fill toàn bộ status pass.
- [ ] **Đã ĐỌC THÂN mỗi sender/handler/accessor vừa impl** (không chỉ tin Totals xanh — test lỏng cho stub qua): mỗi cái có port `cite`/đọc nguồn thật, KHÔNG trả default/empty/giá-trị-bịa. Sender có `fields_c2s` → `build()` serialize đủ field (không rỗng). Accessor trả data → đọc config/entity thật (không hằng/empty). Stub chưa port được phải có `# TODO(<cite>)`.

Đạt cả 2 → set:
```yaml
code.impl: done
```

Báo về orchestrator: paste literal dòng `Totals ...` (Failing: 0) + "Step 5 (impl) done, tests GREEN P/X → sẵn sàng sang Step 6 (steps/06-review.md)"

## Red flags — STOP, đừng mark done

- Set `code.impl: done` mà chưa chạy được test GREEN (Failing: 0 thật)
- **Tuyên "tests GREEN = done" mà CHƯA đọc thân hàm** — stub trả default/empty/bịa vẫn xanh trên test lỏng (assert state/no-crash, showcase fixtures). **GREEN ≠ done.**
- **Sender có fields nhưng `build()` rỗng; accessor trả data hằng/empty/công-thức-bịa** — qua test vì test không assert bytes/content (false-green). Phải port thật hoặc `# TODO`.
- Sửa test cho pass thay vì sửa impl (test đã duyệt ở Step 4 — chỉ sửa nếu test sai logic, có giải thích)
- Fabricate dòng Totals
- Bỏ/skip test để đạt Failing: 0
