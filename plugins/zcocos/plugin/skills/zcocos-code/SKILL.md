---
name: zcocos-code
description: Orchestrate code phase cho 1 feature port Cocos → Godot. Đọc design specs (output của /zcocos:design) → implement + test + review code Godot (.gd) trong client/modules/{feature}/. Trigger khi user nói "code phase port {feature}", "implement port {feature}", "chạy /zcocos:code {feature}", "code stubs cho {feature}", "code phase sau design". Gọi 7 sub-skills theo thứ tự, verify checklist sau mỗi bước, dừng nếu có vấn đề. Dùng sau khi `/zcocos:design` đã hoàn thành.
user-invocable: false
---

# zcocos-code

Entry point cho code phase. Pipeline 7 step cố định (theo flow TDD: test plan + test trước, code sau), định nghĩa ở `steps/`:

```
Step 1 spec → Step 2 plan → Step 2b json-config → Step 3 testcases (test plan)
    → Step 4 tdd (viết test, watch RED) → Step 5 impl (code cho GREEN)
    → Step 6 review → Step 7 grader
```

Mỗi step có file hướng dẫn riêng — orchestrator này đọc và thực hiện từng step theo thứ tự, skip step nào checklist đã `done`.

## Bước 0 — Xác định feature

Lấy `{feature}` từ yêu cầu user.

Tạo 2 folder nếu chưa có (dùng tool tạo thư mục của OS hiện tại — PowerShell `New-Item -ItemType Directory -Force`, bash `mkdir -p`):
- `specs/{feature}/code`
- `specs/{feature}/handoff`

## Bước 1 — Load context & kiểm tra design phase

Đọc theo thứ tự:

```
specs/{feature}/handoff/design-to-code.yml  → paths đầy đủ
specs/{feature}/checklist.yml               → trạng thái hiện tại
```

**Kiểm tra design phase**: nếu bất kỳ key nào trong `design.*` còn `pending` → **dừng ngay**, báo user:

> "Design phase chưa hoàn thành. Vui lòng chạy `/zcocos:design` trước."

Không tiếp tục khi design chưa done.

## Bước 2 — Chạy pipeline theo thứ tự

Trước mỗi step: đọc `checklist.yml`. Step nào đã `done` → skip. Sau mỗi step: đọc lại `checklist.yml`, xác nhận step đó đã `done` rồi mới sang step tiếp theo.

### 2.1 — Step 1: Spec

Đọc và thực hiện `steps/01-spec.md` với context `{feature}`.

Verify: `code.spec: done` → tiếp tục.

### 2.2 — Step 2: Plan

Đọc và thực hiện `steps/02-plan.md` với context `{feature}`.

Step này sẽ **dừng và hỏi user approve** plan trước khi báo done — đây là điểm dừng duy nhất giữa pipeline để user có thể can thiệp trước khi code được viết.

Verify: `code.plan: done` (sau khi user approve) → tiếp tục.

### 2.2b — Step 2b: JSON config → .tres

Đọc và thực hiện `steps/02b-json-config.md` với context `{feature}`. Chạy converter cho mỗi entity `kind: resource` có `source_file: *.json` trong `specs/{feature}/design/entities.yaml`. Output: `.gd` skeleton + `.tres` pre-parsed trong Godot project. Không subagent, deterministic script.

Verify: `json_config: done` → tiếp tục.

### 2.3 — Step 3: Testcases (test plan)

Đọc và thực hiện `steps/03-testcases.md` với context `{feature}`. Bước này lập **kế hoạch test trước khi code** (mỗi scenario → 1 test dự kiến), không viết test/impl.

Verify: `code.testcases: done` → tiếp tục.

### 2.4 — Step 4: TDD (viết test, watch RED)

**Spawn subagent** — viết skeleton (tất cả class trong plan) + test file + chạy RED trong context sạch, tránh phình context orchestrator (feature split có nhiều file).

Prompt cho subagent — điền `{feature}` và `{project_root}` trước khi spawn:

```
Bạn là tdd agent (RED) cho feature "{feature}".

Thực hiện theo hướng dẫn tại
{project_root}/plugins/zcocos/skills/zcocos-code/steps/04-tdd.md.

Mục tiêu: (1) tạo skeleton TẤT CẢ class trong plan (method/signal body trả default, KHÔNG logic);
(2) viết test theo testcases.md; (3) chạy test → xác nhận ĐỎ (Failing > 0, fail ở assertion không phải load error).

Files cần đọc (tự đọc không cần hỏi):
  {project_root}/specs/{feature}/code/testcases.md
  {project_root}/specs/{feature}/code/spec.md
  {project_root}/specs/{feature}/design/usecases.yaml
  {project_root}/specs/{feature}/design/bridges.yaml   (xử lý native khi bridges: non-empty)
  {project_root}/.zcocos.local.json                   (godot_path để chạy test)
  {project_root}/specs/{feature}/checklist.yml

KHÔNG viết logic impl (đó là Step 5). KHÔNG sửa để test pass. Chạy test bằng `godot_path` trong .zcocos.local.json — không tự tìm CLI.

Kết quả trả về đúng format sau, không thêm gì khác:
STATUS: done | blocked
FILES: <skeleton + test files đã tạo>
TOTALS: <paste literal dòng "Totals ─ ... Passing: P Failing: F" từ stdout>
BLOCKER: <none | no-runner | test-pass-ngay (test giả) | mô tả khác>
```

Orchestrator đọc kết quả:
- `STATUS: done` + `TOTALS` có `Failing: > 0` (assertion fail) → verify `code.test: done` (RED confirmed) → tiếp tục.
- `BLOCKER: no-runner` → `godot_path` trong `.zcocos.local.json` thiếu/sai (bootstrap chưa xong) → yêu cầu user sửa `.zcocos.local.json` (hoặc chạy lại /zcocos:start), re-dispatch subagent.
- `BLOCKER: test-pass-ngay` → test giả (pass khi chưa có logic) → re-dispatch để sửa test; lặp lại vẫn vậy → báo user.
- `STATUS: blocked` (khác) → đọc `BLOCKER`, hỏi user.

Verify: `code.test: done` (RED confirmed) → tiếp tục.

### 2.5 — Step 5: Impl (code cho GREEN)

**Spawn subagent** để tránh context impl làm nhiễu orchestrator. Subagent tự đọc files cần thiết — orchestrator không truyền thêm gì ngoài các biến trong prompt.

**Granularity — chọn theo plan:**
- **Plan flat** (`plan.md` 1 file, ≤10 tasks) → **1 subagent** cho toàn bộ tasks.
- **Plan split** (có `plan/wave-{n}-{scope}.md`) → **1 subagent mỗi wave, chạy tuần tự** (KHÔNG song song — các wave thường phụ thuộc nhau, impl song song sẽ xung đột file). Mỗi wave xong: chạy full test suite, số test XANH tăng dần; orchestrator sang wave tiếp đến khi `Failing: 0`. Mỗi subagent chỉ nhận scope wave của nó (thêm dòng `Wave: {n} — chỉ implement tasks trong plan/wave-{n}-{scope}.md`).

**Model selection** (tiết kiệm cost, tăng tốc):
- Wave/task **cơ học** (bridge stub, boilerplate, file ≤2, spec rõ) → model rẻ.
- Wave/task **state machine / protocol / nhiều file phối hợp** → model mạnh.

Prompt cho subagent — điền `{feature}`, `{project_root}` (và `{wave}` nếu split) trước khi spawn:

```
Bạn là impl agent (GREEN) cho feature "{feature}".

Thực hiện theo hướng dẫn tại
{project_root}/plugins/zcocos/skills/zcocos-code/steps/05-impl.md.

Scope:
- FLAT (không có dòng "Wave" dưới đây): viết logic vào skeleton (đã có từ Step 4) cho tới khi TẤT CẢ tests XANH (Failing: 0).
- SPLIT (có dòng "Wave: {n}"): chỉ implement tasks trong plan/wave-{n}-{scope}.md. Làm XANH các test thuộc scenarios của wave này; test của wave CHƯA impl vẫn ĐỎ (bình thường). KHÔNG được làm ĐỎ test đã XANH từ wave trước (no regression). Sau wave cuối mới Failing: 0.
{wave}   ← orchestrator điền "Wave: {n} — plan/wave-{n}-{scope}.md" nếu split, bỏ trống nếu flat

Files cần đọc (theo thứ tự, tự đọc không cần hỏi):
  {project_root}/specs/{feature}/code/testcases.md
  {project_root}/specs/{feature}/code/plan.md
  {project_root}/specs/{feature}/code/spec.md
  {project_root}/client/tests/{feature}/        (tests ĐỎ cần làm cho XANH)
  {project_root}/client/modules/{feature}/      (skeleton từ Step 4 — điền logic vào)
  {project_root}/specs/{feature}/design/flows.yaml
  {project_root}/specs/{feature}/design/entities.yaml
  {project_root}/specs/{feature}/design/protocol.yaml
  {project_root}/specs/{feature}/design/bridges.yaml   (native bridges; xử lý khi bridges: non-empty)
  {project_root}/specs/{feature}/design/ui.yaml        (surfaces → build mockup .tscn)
  {project_root}/specs/{feature}/design/wiring.yaml   (seam contract: connect signal→handler + lifecycle)
  {project_root}/specs/{feature}/handoff/design-to-code.yml   (cross_feature_calls, cross_module_signals, tbd_blockers)
  {project_root}/.zcocos.local.json                   (godot_path để chạy test GREEN)
  {project_root}/specs/{feature}/checklist.yml

Implement tasks trong scope, chạy full test suite. KHÔNG sửa test cho pass (chỉ sửa nếu test sai logic, có giải thích).
Nếu gặp dependency ngoài spec → dừng ngay, ghi vào BLOCKER bên dưới.

Kết quả trả về đúng format sau, không thêm gì khác:
STATUS: done | blocked
FILES: <các file đã tạo/sửa, cách nhau dấu phẩy>
TOTALS: <paste literal dòng "Totals ─ ... Passing: P Failing: F" từ stdout>
BLOCKER: <mô tả ngắn nếu blocked, hoặc none>
```

Orchestrator đọc kết quả:
- **Flat**: `STATUS: done` + `TOTALS` có `Failing: 0` → verify `code.impl: done` → tiếp tục.
- **Split**: mỗi wave `STATUS: done` + `Failing` **giảm so wave trước** (không tăng = no regression) → còn wave thì spawn subagent wave tiếp; hết wave và `Failing: 0` → verify `code.impl: done` → tiếp tục.
- `STATUS: blocked` → đọc `BLOCKER`, hỏi user ngay, không tiếp tục pipeline.

Verify: `code.impl: done` (split: sau wave cuối, `Failing: 0`) → tiếp tục.

### 2.6 — Step 6: Review (2 tầng)

Đọc và thực hiện `steps/06-review.md` với context `{feature}`. Review chạy **2 tầng có thứ tự**: Tầng 1 spec-compliance (đúng/đủ/không-thừa) phải PASS trước, rồi Tầng 2 code-quality.

Nếu **NEEDS REVISION** → **không tự sửa**. Orchestrator chọn nhánh theo mức độ:
- Tầng 1 fail (sai/thừa spec) hoặc issue thuần logic (1 file) → quay lại Step 5 (`steps/05-impl.md`) fix → re-run tests về GREEN → chạy lại Step 6.
- Issue do **thiếu test / thiếu scenario** → quay lại Step 3/4 (bổ sung plan + test RED) rồi Step 5.
- Issue ảnh hưởng nhiều file hoặc cần redesign → **dừng, báo user** trước khi tiếp tục.

Verify: `code.review: done` → tiếp tục.

### 2.7 — Step 7: Grader (lặp tối đa 3 vòng)

Đọc và thực hiện `steps/07-grader.md` với context `{feature}`.

- **Blockers = 0 và score ≥ 95** → tiếp tục Bước 3.
- **Blockers > 0 hoặc score < 95** → đọc grader.md, tự sửa issues (qua Step 5 impl), chạy lại Step 6 rồi Step 7.
- Lặp tối đa **3 vòng**. Sau vòng 3 mà vẫn fail → **dừng, báo user** danh sách blockers + items cần fix.

Verify: `code.grader: done` và (blockers = 0 và score ≥ 95, hoặc đã lặp đủ 3 vòng) → tiếp tục.

## Bước 3 — Tạo handoff code-to-art

Sau khi toàn bộ pipeline pass (blockers = 0 và score ≥ 95, hoặc đã lặp đủ 3 vòng review-grader), tạo file `specs/{feature}/handoff/code-to-art.yml` từ template:

```
<plugin-dir>/skills/zcocos-code/templates/handoff-code-to-art.template.yml
```

Thay toàn bộ `{feature}` bằng tên feature thực tế.

Schema đầy đủ và chú thích từng key: [templates/handoff-code-to-art.template.yml](templates/handoff-code-to-art.template.yml)

## Bước 4 — Tổng kết cho user

```
✓ Code phase hoàn tất — {feature}

specs/{feature}/code/
  spec.md        → technical spec
  plan.md        → task list
  testcases.md   → test plan + coverage (pass/dormant)
  review.md      → code review (2 tầng)
  grader.md      → score: XX/100

client/modules/{feature}/
  [danh sách files đã tạo]
  [mockup .tscn (layout phỏng đoán) cho mỗi UI surface — art sẽ replace]

client/tests/{feature}/
  [danh sách test files]

Grader: PASS (XX/100)

Workflow: gdd → design → code → [art]

Bước tiếp: chạy `/zcocos:art` cho feature {feature}
  → "art cho feature {feature}" / "tạo art cho {feature}"
```

## Bảng quyết định — khi nào dừng và hỏi user

| Tình huống | Hành động |
|-----------|-----------|
| Design checklist chưa done | Dừng ngay, báo user trước khi bắt đầu |
| Step 2 (plan) xong | Dừng, tổng kết plan, chờ user approve rồi mới sang test plan |
| Step 4 (tdd) `BLOCKER: no-runner` | `godot_path` trong `.zcocos.local.json` thiếu/sai → yêu cầu user sửa (hoặc chạy lại /zcocos:start), re-dispatch |
| Step 4 (tdd) `BLOCKER: test-pass-ngay` (test giả) | Re-dispatch sửa test; lặp vẫn vậy → báo user |
| Dependency ngoài spec (cần module khác) | Hỏi user ngay trong Step 5 (impl) |
| `bridges.yaml` bridge placeholder / contract rỗng | Dừng trong Step 5 (impl), hỏi user — không tự bịa contract |
| Test không về GREEN sau 3 vòng fix (Step 5) | Dừng, báo user kèm error cụ thể |
| Step 6 review Tầng 1 (spec) fail | Quay lại Step 5 (impl) fix (sai/thừa spec) → re-run GREEN → Step 6 lại; thiếu test → Step 3/4 |
| Step 6 review Tầng 2 (quality) Critical | Quay lại Step 5 (impl) fix → re-run GREEN → Step 6 lại |
| Score < 95 sau 3 vòng review-grader | Dừng, báo user danh sách cần fix |
