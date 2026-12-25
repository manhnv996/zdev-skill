# Step 04 — Map (per scene)

Mục tiêu: với mỗi entry trong `ported[]`, dịch Cocos call → Godot code, resolve node, grep values cụ thể. Chạy **per scene**, sau Step 03.

---

## Bước 1 — Resolve Cocos var → Godot node name

Cocos `target` (vd `this.imgBgRight`) → node name trong controller `.gd`.

1. Lấy property name cuối (`imgBgRight`).
2. Convert camelCase → snake_case (`img_bg_right`).
3. Verify node tồn tại: đọc controller `.gd` + ported `.tscn`, tìm node name (qua `elements[]` trong `ui.yaml` hoặc `find_child`). Với entry có `animate:` key trong `reactions[]`, dùng `animate` value làm mô tả animation đã spec'd — đối chiếu với Cocos grep để confirm scope/duration/easing.

- **Không map được** → STOP, hỏi user: "Cocos var `{target}` không khớp node nào trong `{scene}.gd`/`.tscn`. Node name đúng là gì?"

> KHÔNG bịa node name.

---

## Bước 2 — Grep values cụ thể từ Cocos

Từ `line` của hit, đọc đoạn Cocos JS đầy đủ (call có thể nhiều dòng). Grep các value: duration, target position (`originPos`), scale, rotation, color, easing function, frame name, texture path, percentage.

- Resolve `originPos`/biến trung gian bằng cách grep nơi gán trong cùng file.

---

## Bước 3 — Map cc action → Godot

### Tween (kind = runAction)

| Cocos | Godot |
|---|---|
| `cc.moveTo(t, pos)` | `tween.tween_property(node, "position", pos, t)` — **Y-flip** pos.y |
| `cc.moveBy(t, d)` | `tween_property(node, "position", d, t).as_relative()` — Y-flip d.y |
| `cc.fadeIn(t)` | `tween_property(node, "modulate:a", 1.0, t)` |
| `cc.fadeOut(t)` | `tween_property(node, "modulate:a", 0.0, t)` |
| `cc.scaleTo(t, s)` | `tween_property(node, "scale", Vector2(s, s), t)` |
| `cc.rotateTo(t, deg)` | `tween_property(node, "rotation", deg_to_rad(deg), t)` |
| `cc.tintTo(t, r,g,b)` | `tween_property(node, "modulate", Color(r/255.0, g/255.0, b/255.0), t)` |
| `cc.sequence(a,b)` | tween bước nối tiếp (default sequential — gọi tween_property lần lượt) |
| `cc.spawn(a,b)` | `tween.set_parallel(true)` hoặc `.parallel()` |
| `cc.delayTime(t)` | `tween.tween_interval(t)` |
| `cc.repeat(n)` | `tween.set_loops(n)` |
| `cc.repeatForever(a)` | `tween.set_loops()` |

### Easing (`.easing(cc.ease*)` → `set_ease().set_trans()`)

| Cocos | Godot ease | Godot trans |
|---|---|---|
| `easeSineIn` | `Tween.EASE_IN` | `Tween.TRANS_SINE` |
| `easeSineOut` | `EASE_OUT` | `TRANS_SINE` |
| `easeSineInOut` | `EASE_IN_OUT` | `TRANS_SINE` |
| `easeBackOut` | `EASE_OUT` | `TRANS_BACK` |
| `easeBackIn` | `EASE_IN` | `TRANS_BACK` |
| `easeBounceOut` | `EASE_OUT` | `TRANS_BOUNCE` |
| `easeElasticOut` | `EASE_OUT` | `TRANS_ELASTIC` |
| `easeCubicActionOut` | `EASE_OUT` | `TRANS_CUBIC` |
| `easeExponentialOut` | `EASE_OUT` | `TRANS_EXPO` |
| (none) | `EASE_IN_OUT` | `TRANS_LINEAR` |

> Easing không có trong bảng → ghi `[⚠ easing chưa map: {name}]` trong report, dùng `TRANS_LINEAR` tạm, KHÔNG bịa trans khác.

### Property swap

| Cocos | Godot |
|---|---|
| `setTexture(path)` / `setSpriteFrame(frame)` | `node.texture = preload("res://{ported asset path}")` — resolve path qua asset art đã port |
| `setFontName(f)` / `setTTFConfig(...)` | `node.add_theme_font_override("font", preload("res://{ported font}"))` |
| `setColor(cc.color(r,g,b))` | `node.modulate = Color(r/255.0, g/255.0, b/255.0)` |
| `setPercentage(p)` | `progress_bar.value = p` (node là `TextureProgressBar`) |

### Dynamic spawn

| Cocos | Godot |
|---|---|
| `addChild(x)` trong loop | `for ...: var c = CELL_SCENE.instantiate(); container.add_child(c)` + layout (grep cell size/spacing từ Cocos như art) |
| `removeFromParent()` / `removeChild(x)` | `node.queue_free()` — **CHỈ khi thật sự xoá** |

> ⚠️ **Reparent trap.** `removeFromParent()` thường đi kèm `addChild(node)` vào layer/parent khác ngay sau đó (reparent, KHÔNG xoá). Scanner KHÔNG match được `addChild` nếu target là call-result (vd `this.getLayer(GAME).addChild(node)`). Trước khi map `removeFromParent` → `queue_free()`, đọc vài dòng quanh `cite`: nếu cùng `node` được `addChild` vào parent khác → đây là **reparent** → map sang `new_parent.add_child(node)` (reparent trong Godot: `node.reparent(new_parent)` hoặc `remove_child` + `add_child`), KHÔNG `queue_free`. Không chắc → STOP, hỏi user.

### Spine playback (PORT_CONDITIONAL — copy + convert + mount)

Mỗi hit spine từ step 03 có `target` = object gọi `.play()`/`.setAnimation()` (scanner trả về). Scanner CHỈ phát hiện call đó.

**Source-side reference:** đọc `docs/gdd/ARCHITECTURE.md` § Pattern 18 để biết wrapper class + ctor signature + canonical invocation order. Pattern 18 đã document đầy đủ 6 Why-port items (constructor / asset path rule / resource registry / playback / skin+localize / touch). Trace `<target>` để rút ra 2 thứ project-specific cho scene này:

1. **Skeleton source** — asset truyền vào ctor (resolve qua Pattern 18 asset path rule + resource registry) → file `skeleton.json` thật.
2. **Host node** — node mà spine được add vào.

Cũng note (đọc tiếp source quanh ctor call): có **setSkinLocalize** không? có **addTouchEventListener / setTouchEnabled** không? (semantic theo Pattern 18 Why-port #5, #6). Các info này drive bước 5 dưới.

**1. Chuẩn hoá:** `<skeleton_json>` = path skeleton resolve được (bước trên); `<key>` = stem thư mục skeleton. Map `<host>` → node snake_case trong ported `.tscn`. Host là node spawn lúc runtime (không có trong `.tscn`) → defer (xem step 03).

**2. Copy + convert asset** (chỉ khi spine runtime addon có; bỏ qua nếu file đích đã tồn tại — idempotent):
```bash
py {skill_root}/scripts/spine3x_to_spinegodot.py <skeleton_json> {client}/assets/spine/<key>
```
Script fix version 3.x→4.2.31, skins dict→list, bezier per-axis, atlas `pma:false`, đổi `.json`→`.spine-json` (chi tiết: `reference/spine-converter-reference.md`).

**3. Viết `{client}/assets/spine/<key>/skeleton_data.tres`** từ template `templates/skeleton_data.tres.tmpl` (thay `<key>`).

**4. Reimport** (2 lần — lần 1 detect, lần 2 import; spine importer chỉ chạy khi runtime đã load):
```bash
{godot} --headless --path client --import   # x2
```
Verify `.import` xuất hiện cho `skeleton.spine-json` + `skeleton.atlas`. Không có → STOP, báo runtime/asset lỗi (KHÔNG mark ported).

**5. Map Cocos surface → Godot:** đọc `specs/ARCHITECTURE.md` § Spine animation pattern. Mỗi bullet ở đó annotate `(Pattern 18 #N)` — mapping 1:1 với Pattern 18 Why-port items. Cho mỗi Cocos call site, map sang Godot mechanism theo bullet tương ứng:

| Cocos call (Pattern 18 reference) | Godot equivalent (read from § Spine animation pattern) |
|---|---|
| Constructor + buildSkeleton (Pattern 18 #1, #2) | bullet "Constructor + skeleton build" |
| Asset key → path (Pattern 18 #3) | bullet "Asset path + key derivation" — apply rule strict |
| `play` / `queueAnimation` (Pattern 18 #4) | bullet "Playback API" |
| `setSkinLocalize` + `updateSkinLocalize` (Pattern 18 #5) | bullet "Skin / localize API" — **MUST port if source uses it**, KHÔNG default-skin fallback |
| `addTouchEventListener` + `setTouchEnabled` (Pattern 18 #6) | bullet "Touch handling" |
| `skeleton.setPosition(x, y)` | Godot position assignment — **Y-flip** y |

> § Spine animation pattern absent (project chưa chạy `/zcocos:design mode: overview` lần này) → STOP, suggest user chạy design overview trước. KHÔNG cài tạm wrapper-less code rồi sửa sau — pattern doc là source of truth.

---

## Exit condition

- Mỗi `ported[]` entry có: Godot node resolved, Godot code snippet dựng sẵn (với values grep'd + Y-flip).

→ Tiếp Step 05 (apply).
