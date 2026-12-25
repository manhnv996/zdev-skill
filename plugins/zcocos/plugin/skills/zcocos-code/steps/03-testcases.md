# Step 3 — Testcases (test plan)

Mục tiêu: từ `usecases.yaml` lập **kế hoạch test TRƯỚC khi viết code**. Mỗi scenario → 1 dòng plan (tên test dự kiến + assert gì). Đây là red checklist dẫn dắt Step 4 (viết test) và Step 5 (impl). Chưa viết test code, chưa viết impl ở bước này.

## Bước 1 — Load context

```
specs/{feature}/design/usecases.yaml → UCs (main_flow=happy, alt_flows[].kind=edge/error) — nguồn case
specs/{feature}/design/wiring.yaml  → connections → plan integration smoke test (chỉ nếu file tồn tại)
specs/{feature}/code/spec.md        → classes, API, signals (để biết test sẽ gọi method/đọc state nào)
specs/{feature}/checklist.yml       → verify code.plan: done
```

Nếu `code.plan` chưa `done` → dừng, báo orchestrator quay lại Step 2 (steps/02-plan.md) trước.

## Bước 2 — Gen test plan

Đọc `usecases.yaml`. Sinh 1 dòng plan cho mỗi:
- `usecases[].main_flow` (UC không dropped) → 1 happy test, ID = UC's `gdd_ref` (vd `UC.FacebookLogin`).
- mỗi `alt_flows[]` → 1 edge/error test theo `kind`, ID = alt flow's `gdd_ref` (vd `UC.FacebookLogin.cancel`).
Mỗi dòng: gdd_ref → tên test function dự kiến → assert intent (1 câu) → status `planned`.

Ghi vào `specs/{feature}/code/testcases.md` theo template:
[templates/testcases.template.md](../templates/testcases.template.md)

Tên test + assert intent phải bám API trong `spec.md` (method, signal, state enum). Nếu spec.md chưa đủ để biết test sẽ assert gì → dừng, nêu rõ điểm thiếu, hỏi orchestrator. Không tự bịa API.

**Wiring integration smoke (nếu có `wiring.yaml`):** ngoài scenario test, plan thêm 1 dòng integration smoke test cho **mỗi `connections[]`** (trừ `deferred`): `test_wire_{signal}_runs_{handler}` → assert emit signal nguồn thì handler chạy. Đây là test bắt orphan (signal phát không ai nghe). Ghi vào testcases.md cùng bảng, cột scenario ID để `WIRE-{n}`.

**Network mandatory (nếu feature có network):** ngoài UC-derived tests, plan thêm các test bắt buộc với ID namespace `NET-*` — `NET-late` (late response sau khi panel đóng), `NET-dup` (duplicate response), `NET-err-{code}` (mỗi error_code trong protocol.yaml), `NET-err-unknown` (error_code lạ → fallback). Đây là quy ước code-phase, KHÔNG phải UC scenario → loại khỏi mẫu số coverage của usecase.

**Behavior-pin mandatory (chống false-green — test lỏng để stub/bịa sống sót):** test assert **state/no-crash** thôi thì stub trả default/empty/giá-trị-bịa vẫn xanh. Plan thêm (ID namespace riêng, loại khỏi mẫu số UC):
- **`PKT-{cmd}`** — mỗi c2s sender có `fields_c2s` non-empty: 1 byte round-trip test (`build()` → `PacketBuffer.from_bytes` → assert đúng field + wire-width + order + không thừa byte). Bắt `build()` rỗng/thiếu field.
- **`DATA-{accessor}`** — mỗi accessor trả data cho UI/logic (build dict/array, tính toán gate/giá trị): 1 content-assert test (assert giá trị **dẫn xuất từ nguồn thật** config/entity/input, KHÔNG chỉ not-null/no-crash). Bắt accessor trả hằng/empty/công-thức-bịa. **Showcase fixtures KHÔNG thay thế** test này — fixture là data giả, phải có ≥1 test đi qua data-path thật.

### Scenario dormant/dropped — không lên plan test

Một số UC/alt-flow được design đánh dấu **không port** — tồn tại trong `usecases.yaml` để giữ traceability, nhưng không có impl nên không có test. Nhận diện khi **bất kỳ** điều kiện sau đúng:
- UC/alt-flow nằm trong `usecases.yaml dropped[]`.
- CMD của scenario nằm trong `protocol.yaml` section `dropped:`.
- `porter_action` (protocol/native) của CMD/bridge liên quan = skip / do-not-port.

Với scenario này: ghi 1 dòng status `N/A — dormant per design` + lý do ngắn (vd "CMD 100 dropped"). Không lên plan test.

## Bước 3 — Verify plan đầy đủ

Mỗi UC main_flow + mỗi alt_flow trong `usecases.yaml` phải có đúng 1 dòng trong testcases.md — hoặc 1 test dự kiến (`planned`), hoặc `N/A — dormant per design`. Không UC nào bị bỏ trống.

Đây là checkpoint rẻ: soát đủ coverage trên giấy trước khi tốn công viết test/code. Thiếu thì sửa plan ngay.

## Bước 4 — Update checklist

```yaml
code.testcases: done
```

Báo về orchestrator: "Step 3 (testcases) done, plan X test (+ Z dormant N/A) → sẵn sàng sang Step 4 (steps/04-tdd.md) viết test"
