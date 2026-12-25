# Step 02 — Scope

Mục tiêu: parse `ui.yaml`, xây dựng danh sách scene có thứ tự (leaves trước, composites sau). Chạy **1 lần** sau Step 01.

Không tương tác ngoài trường hợp STOP — khi pass → báo orchestrator danh sách scene đã sort, bắt đầu per-scene loop (Step 03).

---

## Bước 1 — Parse `specs/{feature}/design/ui.yaml`

Đọc file (đã verify tồn tại ở Step 01). Đây là YAML flat structure:

```
surfaces:           # list các surface specs
  - id:             # surface identifier
    gdd_ref:
    kind:           # scene|popup|component|overlay
    controller:
    scene_path:     # đường dẫn mockup .tscn trong godot project
    cite:           # src file:line trong Cocos source
    elements:       []  # [{name, role, note?, cite}]
    states:         []  # [{id, desc, shows[], cite}]
    reactions:      []  # [{id, trigger, <effect>, cite}]
dropped:            []  # list of {gdd_ref, reason, cite} — bỏ qua surface match gdd_ref
```

**Thu thập:**

- `surfaces[]` — toàn bộ entries.
- `dropped:` — top-level list (mặc định `[]` nếu không có key).

---

## Bước 2 — Filter dropped surfaces

`dropped:` là list of `{gdd_ref, reason, cite}`. Bỏ qua surface nếu `surface.gdd_ref` ∈ `[d.gdd_ref for d in dropped]` (so khớp bằng gdd_ref, KHÔNG phải id). Lưu ý: design thường đã không emit surface bị drop vào `surfaces[]` — đây là filter phòng vệ.

Với mỗi entry trong `surfaces[]`:

- Nếu `surface.gdd_ref` có trong `dropped[].gdd_ref` → **bỏ qua**, ghi vào summary "Dropped: {surface.id} (gdd_ref={surface.gdd_ref})".
- Ngược lại → đưa vào **working set**.

---

## Bước 3 — Build scene entries

Với mỗi surface trong working set, tạo một scene entry:

```yaml
scene_name:  <stem của scene_path, snake_case>  # vd "offer_popup" từ "modules/offer/scenes/offer_popup.tscn"
surface_id:  <surface.id>
cite:        <surface.cite>
scene_path:  <surface.scene_path>
kind:        <surface.kind>
deps:        []   # điền ở Bước 4
```

> `scene_name` = filename stem của `scene_path`, không có extension, không thay đổi case.

---

## Bước 4 — Deps detection

Với mỗi scene entry, phân tích `elements[]` và `states[].shows` của surface tương ứng để detect dependency vào surface khác.

> `shows` là array tên element. Scan `elements[].name` và `states[].shows` để phát hiện composite-verb patterns.

**Composite verb patterns** (scan trong `elements[].name` và `states[].shows`):

| Pattern | Nghĩa |
|---|---|
| element name chứa `list`, `grid`, `carousel` với note/role trỏ sang surface khác | dep trên surface/scene `X` (cell/item) |
| `"list of {X}"` trong element note | dep trên `X` |
| `"tabs from {X}"` trong element note | dep trên `X` |
| tên chứa `cell`, `item`, `row`, `card` với ref sang surface khác | dep trên surface đó |

**Cross-reference:**

- Nếu một surface được reference trong `scene_path` hoặc `elements[].note` của surface khác như sub-scene (nested component) → surface đó là dep của composite.

**Ghi vào `deps[]`:** danh sách `surface_id` mà scene này phụ thuộc. Nếu không phát hiện dep nào → `deps: []`.

> **Lưu ý:** Step 03 (detect-json) có thể phát hiện thêm `ProjectNode` `.json` deps khi scan Cocos JSON. Nếu dep mới xuất hiện tại Step 03, nó phải được thêm vào scope với pass porting riêng, xử lý trước scene composite phụ thuộc vào nó.

---

## Bước 5 — Topological sort (leaves first)

**Quy tắc thứ tự:**

1. **Leaves** (không có dep nào trong working set, hoặc dep đã được xếp trước) → xếp trước.
2. **Composites** (có dep) → xếp sau dep của chúng.
3. Trong cùng một tier → giữ nguyên thứ tự trong `surfaces[]` gốc.

**Thuật toán:** Kahn's algorithm (BFS topo sort):

1. Tính in-degree cho mỗi scene (số dep chưa được xếp).
2. Bắt đầu queue với tất cả scenes có in-degree = 0 (leaves).
3. Pop từ queue → thêm vào ordered list → giảm in-degree cho composites phụ thuộc vào scene vừa pop.
4. Nếu composite đạt in-degree = 0 → thêm vào queue.
5. Lặp đến hết.

**Nếu detect cycle** (in-degree > 0 sau khi queue rỗng) → STOP:
> "Phát hiện circular dependency giữa các scenes: {danh sách}. Kiểm tra lại `ui.yaml` và báo cáo user."

---

## Bước 6 — Single-scene mode

Nếu orchestrator truyền arg `scene: {name}`:

1. Tìm scene entry có `scene_name == {name}` trong working set. Nếu không tìm thấy → STOP:
   > "Scene `{name}` không có trong `ui.yaml` surfaces (hoặc bị dropped). Kiểm tra lại arg `scene:`."

2. Kiểm tra `deps[]` của scene đó — mỗi dep phải có `wire: done` trong tracker (`wire-progress.yml`). Nếu có dep chưa done → STOP:
   > "Scene `{name}` phụ thuộc vào: {dep_list}. Các scene này chưa `wire: done` — hãy chạy art phase cho chúng trước (không dùng arg `scene:`)."

3. Nếu tất cả deps đã done → **working set thu gọn** = chỉ scene `{name}` đó. Tiếp tục.

---

## Bước 7 — Output + exit condition

Tạo **ordered scene list** (kết quả topo sort, hoặc scene đơn lẻ nếu single-scene mode):

```
1. {scene_name}  [{surface_id}]  kind={kind}  deps=[]
2. {scene_name}  [{surface_id}]  kind={kind}  deps=[{dep1}]
…
```

Ghi summary:
- Số scene sẽ xử lý: N
- Dropped: {danh sách id nếu có}
- Thứ tự: leaves → composites

→ Báo orchestrator: "Step 02 (scope) done — {N} scenes theo thứ tự: [{scene_name_1}, …] → bắt đầu per-scene loop từ Step 03 (steps/03-detect-json.md)"
