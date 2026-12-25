# Step 03 — Detect effects (per scene)

Mục tiêu: tìm mọi runtime mutation trong Cocos JS của scene, phân tier, lọc commented. Chạy **per scene**.

---

## Bước 1 — Locate Cocos JS

Từ tracker scene entry: `cocos_src` = dirname từ `surface.cite`. File JS chính = basename của `surface.cite` (vd `SceneLogin.js`).

Resolve absolute: `{cocos_root}/{cocos_src}/{ClassName}.js`. Đọc file.

- **Không tồn tại** → STOP, hỏi user: "Không tìm thấy Cocos JS cho scene `{scene}` tại `{path}`. Cung cấp đường dẫn đúng?"

---

## Bước 2 — Scan bằng helper

Chạy `detect_effects.py` trên nội dung file (toàn file — runtime mutation có thể nằm ngoài `onEnter`):

```bash
py -3 -c "import sys; sys.path.insert(0,'plugins/zcocos/skills/zcocos-effect/scripts'); import detect_effects as de; src=open(r'{abs_js_path}',encoding='utf-8').read(); allh=de.scan(src, include_commented=True); [print(h.line, h.tier, h.live, h.kind, h.target) for h in allh]"
```

Kết quả: mỗi mutation có `line`, `tier` (PORT/PORT_CONDITIONAL/DEFER), `live`, `kind`, `target`.

---

## Bước 3 — Phân loại vào tracker

Với mỗi hit:

- `live == false` → `skipped_commented[]` (KHÔNG port). Đây là rule sống còn — vd SceneLogin.js đa số action commented.
- `live == true`:
  - `tier == PORT` → `ported[]` (sẽ code-gen ở step 04-05).
  - `tier == PORT_CONDITIONAL` (spine `play`/`setAnimation`) → spine sẽ được **copy+convert** ở step 04. Trace ngược chỗ tạo object spine bằng cách **đọc `docs/gdd/ARCHITECTURE.md` § Pattern 18** (Spine animation):
    - Pattern 18 documents wrapper class name + ctor signature + asset key derivation rule + canonical invocation order. Dùng những info đó để tìm chỗ object spine được dựng trong scene JS.
    - Pattern 18 absent / marked N/A → fall back: đọc source trực tiếp tìm chỗ `new <SomeClass>(res.*)` mà kết quả được `play`/`setAnimation`. KHÔNG hardcode/đoán class name.
    - Resolve skeleton arg (`res.<key>` / path) → file `skeleton.json` thật (theo Pattern 18 asset path rule nếu có; verify file tồn tại).
    - Lưu `spine_key` + path resolve. Ghi vào `ported[]` với `spine_key`. `play`/`setAnimation` trên object KHÔNG dựng từ skeleton (trùng tên method) → bỏ qua. Điều kiện THỰC SỰ ported (set ở step 05): spine-godot runtime có + asset convert + import OK + node cha tồn tại trong ported `.tscn`.
    - Spine runtime addon (`specs/ARCHITECTURE.md` § Spine animation pattern bullet "Runtime addon") vắng → vẫn convert asset ở step 04 nhưng `deferred[]` reason "spine runtime addon not installed".
    - Node cha là node spawn runtime (không có trong `.tscn`, vd `hand`) → `deferred[]` reason "spine host node spawned at runtime (not in .tscn)".
  - `tier == DEFER` → `deferred[]` reason "particle/custom GLSL shader".

Cập nhật `effects_found` counts trong tracker.

---

## Bước 4 — 0 live PORT/PORT_CONDITIONAL

Nếu scene không có mutation nào để port (chỉ commented hoặc defer hoặc rỗng):
- Ghi `apply: done` + `showcase: done` với note "no live effects to port".
- Vẫn ghi `deferred`/`skipped_commented` vào report.
- Skip step 04-06 cho scene này.

---

## Exit condition

- Mọi hit phân vào `ported`/`deferred`/`skipped_commented`.
- `effects_found` counts updated.

→ Nếu có `ported[]` non-empty: tiếp Step 04. Nếu không: scene done, sang scene kế.
