# Step 7 — Grader

Mục tiêu: chấm điểm theo thang điểm ở Bước 3 bên dưới. Pass khi **tất cả** blockers = 0 **và** score ≥ 95/100. Fail → báo orchestrator để lặp review-grader (tối đa 3 vòng).

## Bước 1 — Load context

```
specs/{feature}/code/review.md      → issues đã tìm thấy
specs/{feature}/code/testcases.md   → coverage summary
client/modules/{feature}/           → code thực tế để verify
specs/{feature}/design/bridges.yaml → bridge contracts để verify (khi bridges: non-empty)
specs/{feature}/design/wiring.yaml  → seam contract để verify orphan/connection (chỉ nếu file tồn tại)
specs/{feature}/design/usecases.yaml → UCs để đếm coverage
specs/{feature}/design/ui.yaml       → surfaces để verify mockup
specs/{feature}/checklist.yml       → verify code.review: done
```

Nếu `code.review` chưa `done` → dừng, báo orchestrator quay lại Step 6 (steps/06-review.md) trước.

## Bước 2 — Kiểm tra blockers (phải = 0 mới được tính điểm)

Blockers là các vấn đề không thể trừ điểm rồi bỏ qua — phải sửa hết.

Đọc lần lượt và verify trực tiếp từ file nguồn, **không tin review.md một chiều**:

| # | Blocker | Verify bằng cách |
|---|---------|-----------------|
| B1 | Có test fail | Đọc `testcases.md` — row nào status != pass → FAIL |
| B2 | Scenario missing | Đếm UC main_flow + alt_flows trong `usecases.yaml` (loại dropped) vs rows trong `testcases.md` theo gdd_ref — thiếu bất kỳ gdd_ref nào → FAIL. Row `N/A — dormant per design` được tính covered. |
| B3 | Protocol handler thiếu | So từng `server_to_client` entry trong `protocol.yaml` với handlers trong impl — thiếu → FAIL |
| B4 | Critical issue còn tồn tại | `review.md` section Critical có dòng nào không phải `(none)` → FAIL |
| B5 | Logic sai | Đọc `flows.yaml` transitions, verify impl tương ứng — sai → FAIL |
| B6 | File bị bỏ review | `review.md` bảng Files reviewed có row nào chưa tick ✓ → FAIL |
| B7 | Late response test thiếu (chỉ khi có network) | `testcases.md` không có row `NET-late` → FAIL |
| B8 | Duplicate response test thiếu (chỉ khi có network) | `testcases.md` không có row `NET-dup` → FAIL |
| B9 | Per-error-code test thiếu (chỉ khi có network) | Số error_codes trong `protocol.yaml` > số `NET-err-*` test → FAIL |
| B10 | Bridge thiếu impl (chỉ khi có native) | Mỗi entry `bridges:` trong `bridges.yaml` phải có file/flow tương ứng trong impl — thiếu → FAIL |
| B11 | Bridge thiếu test (chỉ khi có native) | Mỗi bridge phải có ≥ 1 test success + 1 test failure trong test file — thiếu → FAIL |
| B12 | Wiring connection chưa impl (chỉ khi có wiring) | Mỗi `connections[]` trong `wiring.yaml` (trừ `deferred`) phải có `connect(signal, handler)` thật trong code — thiếu → FAIL |
| B13 | Orphan public method (chỉ khi có wiring) | Public method trong impl không có caller nào (connection / network-subscribe / lifecycle / internal) & không trong `deferred` → FAIL (false-green) |
| B14 | Mockup scene thiếu (chỉ khi ui.yaml có surface) | Mỗi surface non-dropped trong `ui.yaml` phải có `.tscn` tại `scene_path` với node tương tác đúng tên `elements[]` + layout phỏng đoán (render được, không stack 0,0) — thiếu → FAIL. Layout KHÔNG cần 1:1 (art-phase convert Cocos JSON đè). |
| B16 | Behavior-pin test thiếu (false-green guard) | Mỗi c2s sender `fields_c2s` non-empty phải có **byte round-trip test** (`PKT-*`: build→from_bytes→assert field+wire-width); thiếu → FAIL (sender `build()` rỗng/sai vẫn xanh trên test state-only). Mỗi accessor trả data UI/logic phải có **content-assert test** (`DATA-*`: assert giá trị dẫn xuất nguồn thật, không chỉ no-crash); thiếu → FAIL (accessor hằng/empty/bịa lọt vì showcase dùng fixtures). |
| B15 | Reaction thiếu handler (chỉ khi ui.yaml surface có reactions) | Mỗi `reactions[]` của surface non-dropped phải có handler nối đúng điểm Godot; `emit` phải khai báo signal — thiếu → FAIL. `recv:CMD` phải hook điểm xử lý response (theo `case`) — thiếu → FAIL. **Handler/accessor (`local`/`recv`, kể cả accessor module mà handler gọi) bịa logic/giá trị giả-hợp-lý (bất kể dạng: data/số/công thức/nhánh/side-effect/no-op giả vờ làm việc) thay vì port hành vi thật tại `cite`, không có `# TODO` → FAIL (false-green: showcase/fixture xanh, live sai). Stub trung thực `pass`+`# TODO` = hợp lệ.** `animate` để `# TODO(effect)` được chấp nhận, không tính FAIL. `navigate` phải impl scene transition (headless-guarded) — thiếu → FAIL. `sfx` để `# TODO(effect)` được chấp nhận, không tính FAIL. |

> B3, B7, B8, B9 chỉ áp dụng nếu `protocol.yaml` có entry `server_to_client` / `client_to_server`. Feature không có network → bỏ qua, không tính FAIL.
>
> B10, B11 chỉ áp dụng nếu `bridges:` non-empty. Feature không có native → bỏ qua, không tính FAIL. Bridge đánh dấu STUB/placeholder vẫn cần file + test (test assert emit reason đúng), nhưng KHÔNG tính FAIL vì thiếu logic SDK thật.
>
> B12, B13 chỉ áp dụng nếu `wiring.yaml` tồn tại. Connection đánh `deferred` (target chưa ported) → impl bằng placeholder + `# TODO`, KHÔNG tính FAIL.
>
> **Dormant/dropped**: UC/alt-flow trong `usecases.yaml dropped[]`, hoặc CMD trong `protocol.yaml dropped:`, hoặc `porter_action: skip`. Các scenario này không có impl/test — row `N/A — dormant per design` trong `testcases.md` là hợp lệ, không tính thiếu coverage (B2) và loại khỏi mẫu số coverage (Bước 3).
>
> B14 chỉ áp dụng nếu `ui.yaml` có surface non-dropped.
>
> B15 chỉ áp dụng nếu `ui.yaml` surface non-dropped có `reactions[]` non-empty.
>
> B16 chỉ áp dụng nếu có c2s sender với `fields_c2s` non-empty, hoặc có accessor trả data cho UI/logic.

Nếu có bất kỳ blocker nào → ghi `Blockers: N` vào grader.md, **không tính điểm**, báo orchestrator sửa hết rồi chạy lại.

## Bước 3 — Chấm điểm (chỉ khi blockers = 0)

Mỗi dimension: bắt đầu từ điểm tối đa, trừ theo issues cụ thể. Ghi rõ lý do trừ.

### Correctness (30đ)
- Base: 30đ
- Mỗi Warning về logic trong review.md: -5
- Mỗi state transition implement không khớp flows.yaml nhưng không gây crash: -3
- (nếu có native) Bridge sai convention nhưng không crash (HTTP flow làm thành plugin, plugin có `class_name`, signal sai tên nhưng vẫn chạy): -3 mỗi chỗ

### Quality (25đ)
- Base: 25đ
- Thiếu type hint trên bất kỳ public func/var: -2 mỗi chỗ (tối đa -10)
- Naming sai convention: -2 mỗi chỗ (tối đa -5)
- Hardcode magic string/number: -2 mỗi chỗ (tối đa -5)
- Thiếu null check trước node access: -2 mỗi chỗ
- Mỗi Warning issue khác trong review.md: -2

### Test coverage (25đ)
- Base: 25đ
- Cách tính: đếm từ `testcases.md` (key gdd_ref), không tự estimate. Mẫu số mỗi nhóm đếm từ `usecases.yaml` (loại dropped), `NET-*` KHÔNG vào mẫu số:
  - Happy: (số UC main_flow có test pass / tổng UC main_flow) × 10đ
  - Edge: (số alt_flows kind=edge có test pass / tổng alt_flows kind=edge) × 8đ
  - Error: (số alt_flows kind=error có test pass / tổng alt_flows kind=error) × 7đ
  - Nhóm không có entry nào → cho điểm tối đa nhóm đó.
- Test assert "không crash" mà không assert behavior: -2 mỗi test

### Performance (20đ)
- Base: 20đ
- Loop nặng trong `_process()`: -10
- Resource load nhiều lần (warn từ review): -5
- `queue_free()` thiếu hoặc sai chỗ: -5

## Bước 4 — Ghi grader.md

Ghi vào `specs/{feature}/code/grader.md` theo template:
[templates/grader.template.md](../templates/grader.template.md)

## Bước 5 — Xử lý kết quả

- **Blockers > 0** → FAIL, báo orchestrator danh sách blockers cụ thể (B1-B9) cần fix
- **Blockers = 0 và score < 95** → FAIL, báo orchestrator dimension nào thấp và cần cải thiện gì cụ thể
- **Blockers = 0 và score ≥ 95** → PASS, update checklist, báo orchestrator tiếp tục

**Vòng lặp review → grader tối đa 3 vòng.** Sau vòng 3 vẫn FAIL:
- Nếu còn blocker → escalate lên user: mô tả blocker, lý do không tự resolve được, yêu cầu quyết định
- Nếu score 90–94 (gần đạt) → orchestrator có thể quyết định accept với ghi chú, không cần hỏi user
- Nếu score < 90 → escalate lên user

## Bước 6 — Update checklist

```yaml
code.grader: done
```

Báo về orchestrator: "Step 7 (grader) done, blockers: N, score: XX/100, status: PASS/FAIL"
