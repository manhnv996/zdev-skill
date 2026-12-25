# Step 6 — Review (2 tầng: spec-compliance → code-quality)

Mục tiêu: review code trong `client/modules/{feature}/` và `client/tests/{feature}/` theo **2 tầng có thứ tự**:
- **Tầng 1 — Spec compliance:** code có làm **đúng & đủ** yêu cầu spec/design không, và **không thừa** (over-build)?
- **Tầng 2 — Code quality:** code có **viết tốt** không (type hint, naming, anti-pattern test, performance)?

**Tầng 1 phải PASS trước khi xét Tầng 2.** Lý do: vô nghĩa khi đi chăm chút code sạch đẹp mà nó đang build sai/thiếu/thừa so spec. Sai ở Tầng 1 → trả về impl ngay, không phí công review quality.

## Bước 0 — Spawn subagent

Context của orchestrator sau impl + tdd đầy fix attempts, test failures, intermediate states → review trong context đó sẽ bị nhiễu.

**Spawn subagent với context sạch**, làm 2 tầng tuần tự, gate giữa 2 tầng:

```
Agent(
  prompt: "Review code phase cho feature {feature} theo 2 tầng.

  Đọc và review theo thứ tự:
  1. specs/{feature}/code/spec.md
  2. specs/{feature}/design/protocol.yaml
  3. specs/{feature}/design/bridges.yaml (khi bridges: non-empty — bridge contracts)
  4. specs/{feature}/design/wiring.yaml (seam contract — orphan gate)
  5. specs/{feature}/handoff/design-to-code.yml (cross_module_signals, cross_feature_calls)
  6. specs/{feature}/design/usecases.yaml (UCs main_flow/alt_flows.kind)
  7. specs/{feature}/code/testcases.md
  8. client/modules/{feature}/ (tất cả files)
  9. client/tests/{feature}/ (tất cả files)
  10. specs/{feature}/design/ui.yaml (surfaces → mockup gate)

  TẦNG 1 — Spec compliance (Bước 3 trong steps/06-review.md): đúng/đủ/không-thừa so spec+design.
    Nếu Tầng 1 NEEDS REVISION → STOP, KHÔNG làm Tầng 2, trả về ngay danh sách spec issues.
  TẦNG 2 — Code quality (Bước 4): chỉ chạy nếu Tầng 1 PASS.

  Ghi kết quả vào specs/{feature}/code/review.md theo template {project_root}/plugins/zcocos/skills/zcocos-code/templates/review.template.md.
  Trả về: stage1 PASS/NEEDS REVISION, stage2 PASS/NEEDS REVISION/skipped + danh sách Critical issues (file, line, lý do, hướng fix, thuộc tầng nào)."
)
```

Nhận kết quả từ subagent → orchestrator quyết định tiếp tục hay quay lại impl.

> **Tuỳ chọn (split feature):** orchestrator có thể spawn 2 subagent riêng (1 spec-compliance, 1 code-quality) thay vì 1 subagent 2 tầng — kết quả tương đương, dùng khi muốn context mỗi tầng thật sạch. Vẫn giữ gate: code-quality chỉ chạy sau spec-compliance PASS.

## Bước 1 — Load context

```
client/modules/{feature}/            → code cần review
client/tests/{feature}/              → test code
specs/{feature}/code/spec.md         → so sánh impl với spec
specs/{feature}/design/protocol.yaml → verify handlers đủ
specs/{feature}/design/bridges.yaml  → verify bridges đủ (khi bridges: non-empty)
specs/{feature}/design/wiring.yaml   → orphan gate: verify mọi connection được wire
specs/{feature}/handoff/design-to-code.yml → cross_module_signals, cross_feature_calls
specs/{feature}/design/usecases.yaml → UCs để verify coverage
specs/{feature}/design/ui.yaml       → surfaces để verify mockup .tscn
specs/{feature}/code/testcases.md    → verify coverage đủ (status pass)
specs/{feature}/checklist.yml        → verify code.impl: done
```

## Bước 2 — List tất cả files cần review

Trước khi review, liệt kê toàn bộ files từ `client/modules/{feature}/` và `client/tests/{feature}/`.
Ghi danh sách này vào `review.md` — mỗi file phải được tick ✓ sau khi review xong.

**Không được bỏ qua file nào.** Nếu file quá ngắn (< 20 lines) vẫn phải đọc và ghi `✓ trivial — no issues`.

## Bước 3 — Tầng 1: Spec compliance (gate — chặn pipeline)

"Code có làm **đúng + đủ + không thừa** so spec/design không?" Soát từng file. Còn bất kỳ ✗ → **Tầng 1 NEEDS REVISION → dừng, KHÔNG sang Tầng 2.**

### Đúng & đủ
- [ ] Logic đúng với `flows.yaml` (state transitions đủ, đúng thứ tự)?
- [ ] Tất cả protocol events trong `protocol.yaml` có handler — không bỏ sót cmd nào?
- [ ] Mỗi error_code trong `protocol.yaml` được xử lý riêng (không gộp chung)?
- [ ] Signals emit đúng payload type theo spec?
- [ ] (nếu `bridges:` non-empty) Mỗi bridge có impl, đúng loại (native-plugin `extends Node` không `class_name` qua autoload / HTTP flow KHÔNG thành plugin), emit đủ locked signal, stub emit đúng reason?
- [ ] (nếu handoff có `cross_module_signals`) Mỗi signal feature khác consume được emit đúng tên + payload?
- [ ] (nếu handoff có `cross_feature_calls`) Mỗi fan-out call được wire hoặc có `# TODO` rõ ràng — không bị bỏ im lặng?

### Wiring / orphan gate (nếu có `wiring.yaml`)
- [ ] Mỗi `connections[]` trong `wiring.yaml` có `connect(signal, handler)` thật trong code (đúng nơi `wired_by`) — không connection nào bị bỏ?
- [ ] Mỗi `lifecycle[]` method được gọi từ Godot callback đúng `trigger` — không orphan (define mà không caller)?
- [ ] **Không public method nào trong impl bị orphan**: mọi method phải có caller (connection / network-subscribe / lifecycle / internal call) HOẶC nằm trong `deferred` của wiring. Method định nghĩa + test nhưng không ai gọi runtime & không trong wiring → **Critical** (false-green: test xanh nhưng runtime chết).
- [ ] **Không private function nào (`func _xxx`) bị orphan trong-file**: với mỗi `func _<name>(`, grep callsite trong CÙNG file (`_<name>(`, `self._<name>`, `Callable(self, "_<name>")`, `connect(..., _<name>)`). 0 callsite → **Critical**. Pattern phổ biến: caller bị drop vì DEAD CMD / scope cut nhưng helper paired vẫn còn — fix = xoá helper. Nếu cố ý giữ để tương lai wire → MUST đưa vào `deferred[]` của wiring.yaml + có `# TODO(<cite>)` chỉ rõ điều kiện hồi sinh; không có deferred entry = xoá.
- [ ] `deferred[]` được impl bằng emit/enqueue placeholder + `# TODO` rõ — không bỏ im lặng?

### Không thừa (over-build detection)
- [ ] Không có class / method / file / signal / CMD nào **ngoài** spec.md + design? Có → flag (impl phải giải thích lý do hoặc xóa). Build dư cũng là NEEDS REVISION như build thiếu.

### Required coverage tồn tại
- [ ] Mỗi UC main_flow + alt_flow trong `usecases.yaml` có 1 test (key gdd_ref) (hoặc `N/A — dormant`)?
- [ ] (network) Có test NET-late/NET-dup/NET-err-* late response, duplicate, per-error-code, unknown error fallback?
- [ ] (network) Mỗi c2s sender có `fields_c2s` non-empty có **byte round-trip test** (`build`→`from_bytes`→assert field+wire-width+order)? — bắt `build()` rỗng/false-green. Sender với `fields_c2s: []` (empty) thì không cần.
- [ ] (data) Mỗi accessor trả data cho UI/logic có **content-assert test** (assert giá trị dẫn xuất từ nguồn thật, KHÔNG chỉ not-null/no-crash; showcase fixtures KHÔNG thay thế data-path thật)? — bắt accessor trả hằng/empty/bịa.
- [ ] (native) Mỗi bridge có test success + failure (+ cancel nếu provider có cancel code)?
- [ ] (nếu `ui.yaml` có surface non-dropped) Mỗi surface có mockup `.tscn` tại `scene_path` với node **tương tác** đúng tên `elements[].name`, và có **layout phỏng đoán** (không stack 0,0, mở lên render được)? (Layout KHÔNG cần 1:1 — art-phase convert Cocos JSON sẽ đè.)
- [ ] (nếu `ui.yaml` surface có `extends:` set) Controller `.gd` dùng `extends <Base>` ĐÚNG theo field — KHÔNG default `extends Control/Node` khi spec yêu cầu base class khác? Sai = mất shared behavior của base (signal/method); **Critical**.
- [ ] (nếu surface có `reactions[]`) Mỗi reaction có handler nối đúng điểm Godot; mỗi `emit` có signal khai báo+wire; `recv:CMD` hook response dispatch theo `case`; mỗi `to_state` đổi state; `local`/`recv`/accessor nó gọi (kể cả ở module) **port hành vi thật tại `cite`, KHÔNG bịa logic/giá trị giả** (data/số/công thức/nhánh/side-effect/no-op giả vờ làm việc) — bịa mà không có `# TODO` = **Critical (false-green)**; `animate` để `# TODO(effect)`; `navigate` impl scene transition (headless-guarded); `sfx` để `# TODO(effect)`?

**Tầng 1 PASS** khi tất cả ✓ + tất cả files trong danh sách Bước 2 đã tick ✓. Bất kỳ ✗ → NEEDS REVISION, trả về orchestrator, dừng tại đây.

## Bước 4 — Tầng 2: Code quality (CHỈ khi Tầng 1 PASS)

"Code có **viết tốt** không?" Chỉ chạy sau khi Tầng 1 đã PASS.

### Code quality
- [ ] Type hints đầy đủ trên mọi var, param, return?
- [ ] Naming đúng convention (snake_case var/func, PascalCase class, SCREAMING const)?
- [ ] Không hardcode magic string/number — dùng const hoặc enum?
- [ ] UI controller headless-safe: node access bọc `has_node()` guard, **KHÔNG** `@onready` hard-bind vào mockup (mockup là throwaway, art replace + rebind sau)?
- [ ] Null check trước khi access node hoặc optional reference?
- [ ] Signals thay vì direct method calls giữa nodes?

### Test quality (anti-pattern guard)
- [ ] Test gọi đúng handler entry point (`_on_*_recv(pkt)` / `_handle_*(buf)`)?
- [ ] Test assert behavior (state, signal, output) — không chỉ assert "không crash"?
- [ ] Test assert **hành vi module**, không assert chính mock/double vừa dựng?
- [ ] Mock (packet/buffer/response dict) đủ field như wire/contract thật, không partial?
- [ ] Không mock logic nội bộ module (chỉ mock boundary network/native)?

### Performance
- [ ] Không có loop nặng trong `_process()`?
- [ ] Resource được load một lần, không load lại nhiều lần?
- [ ] `queue_free()` được gọi đúng chỗ?

## Bước 5 — Pass condition

Review đạt **PASS** khi:
- **Tầng 1 PASS** (đúng + đủ + không thừa + required coverage tồn tại + mọi file tick ✓), **và**
- **Tầng 2** không còn Critical issue.

Review là **NEEDS REVISION** nếu:
- Tầng 1 còn bất kỳ ✗ (sai/thiếu/thừa spec, scenario chưa test, file chưa review) — ưu tiên fix trước.
- Hoặc Tầng 2 còn Critical issue.

**Warning và Suggestion (Tầng 2) không chặn PASS** — ghi lại để cải thiện sau.

## Bước 6 — Ghi review.md

Ghi vào `specs/{feature}/code/review.md` theo template:
[templates/review.template.md](../templates/review.template.md)

Nếu có **Critical** → **không tự sửa** → báo orchestrator kèm danh sách đầy đủ:
- File và line number của từng issue
- Lý do tại sao là Critical (không phải Warning)
- Hướng fix gợi ý (để impl agent làm nhanh hơn)

Orchestrator sẽ quyết định:
- Issue thuần logic (1 file, rõ ràng) → quay lại Step 5 (steps/05-impl.md) fix → re-run tests về GREEN → review lại
- Issue do thiếu test/scenario → quay lại Step 3 (steps/03-testcases.md) + Step 4 (steps/04-tdd.md) bổ sung → Step 5 → review lại
- Issue ảnh hưởng nhiều file hoặc cần redesign → báo user trước khi tiếp tục

**Lý do không tự sửa:** fix code mới phải có test verify — review step không chạy được GUT test, bypass impl+tdd pipeline sẽ để lại fix không có coverage.

## Re-render specs/PROJECT.md

After review artifacts are written and `checklist.yml` updated (`code.*: done`), re-render the rolled-up status:

```bash
python <skill-root>/../zcocos-design/scripts/render_project_md.py --cwd <cwd>
```

(Path is relative from `zcocos-code/` to `zcocos-design/scripts/` — same plugin folder.)

If the code review surfaced any decisions worth promoting to `specs/PROJECT.md`, the human reviewer can append them manually inside the `<!-- BEGIN DECISIONS -->` / `<!-- END DECISIONS -->` markers (the renderer preserves the block on subsequent runs).

If the render script exits non-zero, relay stderr and continue — review.md is already written.

## Bước 7 — Update checklist

```yaml
code.review: done
```

Báo về orchestrator: "Step 6 (review) done, stage1: PASS, stage2: PASS/NEEDS REVISION → sẵn sàng sang Step 7 (steps/07-grader.md)"
