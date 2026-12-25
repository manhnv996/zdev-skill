# Reference: Cocos2d-JSB Gotchas — Top Bugs Khi Port

> 12 lỗi hay gặp nhất, theo thứ tự nguy hiểm

---

## G1 — Y-flip (CRITICAL)

Cocos Y↑ (origin bottom-left), Godot Y↓ (origin top-left).

```
godot_y = parent_height - cocos_y - node_height
```

**Dấu hiệu cần flip:** `cc.v2(x, y)` làm position, `setPosition(x, y)`, `node.y = ...`

```gdscript
# SAI — copy thẳng
position = Vector2(cocos_x, cocos_y)

# ĐÚNG
position = Vector2(cocos_x, parent_size.y - cocos_y - size.y)

# Hoặc dùng helper tạm (Wave 1-4)
position = CocosCompat.flip_y(cocos_pos, get_parent().size, size)
```

**Khi port:** ghi `# REVIEW: Y-flip check` mỗi chỗ set position từ Cocos value.

---

## G2 — Rotation sign + radians

Cocos: clockwise degrees. Godot: CCW radians.

```gdscript
# SAI
rotation_degrees = cocos_rotation

# ĐÚNG
rotation = -deg_to_rad(cocos_rotation)
# hoặc nếu dùng rotation_degrees:
rotation_degrees = -cocos_rotation
```

---

## G3 — Opacity 0–255 vs 0.0–1.0

```gdscript
# SAI
modulate.a = cocos_opacity     # sẽ > 1, invisible hoặc crash

# ĐÚNG
modulate.a = cocos_opacity / 255.0
```

---

## G4 — Color channels 0–255 vs 0.0–1.0

```gdscript
# SAI
modulate = Color(255, 128, 0, 255)

# ĐÚNG
modulate = Color(255.0/255, 128.0/255, 0.0/255, 1.0)
# hoặc hex:
modulate = Color("#FF8000")
```

---

## G5 — anchorPoint → pivot_offset

Cocos anchor là relative (0–1), Godot pivot_offset là absolute pixel.

```gdscript
# Cocos: node.anchorX = 0.5, node.anchorY = 0.5 (center)
# Godot:
pivot_offset = size / 2.0          # center

# Cocos: anchorX=0, anchorY=0 (bottom-left)
pivot_offset = Vector2(0, size.y)  # bottom-left (Y-flip)

# Formula:
pivot_offset = Vector2(anchor_x * size.x, (1.0 - anchor_y) * size.y)
```

**pivot_offset phụ thuộc size** → phải set sau khi size đã tính xong, hoặc trong `_ready()` sau layout.

---

## G6 — contentSize vs scale

Cocos: `contentSize` = visual size, `scale` = multiplier.
Godot: `size` = actual layout size, `scale` = visual multiplier (KHÔNG ảnh hưởng layout!).

```gdscript
# Cocos: node.setContentSize(200, 100)
custom_minimum_size = Vector2(200, 100)  # layout size

# Cocos: node.setScale(1.5)
scale = Vector2(1.5, 1.5)  # visual only — layout không đổi
```

**Khi Cocos dùng `contentSize` để layout** → map sang `custom_minimum_size` hoặc `size` (nếu layout_mode=0).
**Khi Cocos dùng `scale` để visual** → map sang `scale`.

---

## G7 — EventManager arg3 dual semantic

```javascript
// Arg3 = Node → auto-cleanup khi node destroy
eventManager.addListener(event, handler, this_node)

// Arg3 = Number → system-level, persist forever
eventManager.addListener(event, handler, 10)  // priority=10
```

Port sang Godot:
```gdscript
# Node lifecycle (arg3 là Node):
signal_name.connect(handler)
tree_exiting.connect(func(): if signal_name.is_connected(handler): signal_name.disconnect(handler), CONNECT_ONE_SHOT)

# System-level (arg3 là Number):
signal_name.connect(handler)  # manual disconnect khi cần
```

---

## G8 — `cc.sequence` vs `cc.spawn`

```javascript
// Sequence = sequential
cc.sequence(cc.moveTo(0.5, pos), cc.fadeTo(0.3, 0))

// Spawn = parallel
cc.spawn(cc.moveTo(0.5, pos), cc.fadeTo(0.3, 0))
```

```gdscript
# Sequence (default):
var tw = create_tween()
tw.tween_property(self, "position", pos, 0.5)
tw.tween_property(self, "modulate:a", 0.0, 0.3)

# Parallel:
var tw = create_tween().set_parallel(true)
tw.tween_property(self, "position", pos, 0.5)
tw.tween_property(self, "modulate:a", 0.0, 0.3)
```

---

## G9 — `cc.director.schedule` recurring vs one-shot

```javascript
// One-shot sau delay:
cc.director.scheduleOnce(cb, 2.0)

// Recurring mỗi interval:
cc.director.schedule(cb, 0.5)
```

```gdscript
# One-shot:
await get_tree().create_timer(2.0).timeout
cb.call()

# Recurring:
var timer := Timer.new()
add_child(timer)
timer.wait_time = 0.5
timer.timeout.connect(cb)
timer.start()
```

---

## G10 — addChild order vs z_index

Cocos: `addChild(node, z, tag)` — z param ảnh hưởng vẽ order.
Godot: `add_child(node)` + `move_child(node, index)` hoặc `z_index`.

```gdscript
# Cocos: addChild(node, 5, "myTag")
add_child(node)
node.z_index = 5
node.set_meta("tag", "myTag")
```

---

## G11 — Mouse event bubble (NGƯỢC chiều)

Cocos: bubble từ parent → child (parent nhận trước).
Godot: bubble từ child → parent (child nhận trước).

```gdscript
# Nếu Cocos logic dựa vào parent xử lý trước:
# → Dùng mouse_filter = PASS trên child
# → Xử lý ở parent với _gui_input
```

---

## G13 — Global vars: 2 file khác nhau, KHÔNG nhầm

Cocos dùng true globals: `IS_IPAD`, `WIDTH_RATIO`, `GV.MODE`, `GV.BUILD_MODE`, `ORDER_POPUP`, `COLOR_GOLD`, v.v.

Godot tách thành **2 file riêng biệt**:

### GlobalVar (`client/modules/global_var.gd`) — port 1:1 GlobalVar.js
Static class, chứa constants không thay đổi runtime.

```gdscript
# Cocos: GV.BUILD_MODE.LIVE / ORDER_POPUP / COLOR_GOLD / BUFF_GOLD
GlobalVar.BuildMode.LIVE
GlobalVar.ORDER_POPUP
GlobalVar.COLOR_GOLD
GlobalVar.BUFF_GOLD
```

### AppConfig (`client/src/app_config.gd`) — Godot-specific, KHÔNG phải port 1:1
AutoLoad singleton, chứa **runtime screen vars** được tính từ viewport lúc boot.

```gdscript
# Cocos: IS_IPAD / WIDTH_RATIO / VISIBLE_SIZE (tính trong settingScreen())
AppConfig.is_ipad
AppConfig.width_ratio
AppConfig.visible_size
AppConfig.is_dev()        # GV.MODE !== GV.BUILD_MODE.LIVE
AppConfig.build_mode      # GlobalVar.BuildMode enum
```

**Rule khi port:**
- `GV.*` constants → `GlobalVar.*`
- `IS_IPAD` / `WIDTH_RATIO` / `VISIBLE_SIZE` → `AppConfig.*`
- KHÔNG gộp chung, KHÔNG duplicate giữa 2 file

---

## G14 — AutoLoad null-check sai

Cocos hay check `if (ServerMgr)` trước khi gọi. Trong Godot, AutoLoad luôn tồn tại — check `if ServerMgr:` bị parse error vì Godot hiểu là static class check.

```gdscript
# SAI — parse error
if ServerMgr:
    ServerMgr.on_pause()

# ĐÚNG — gọi thẳng
ServerMgr.on_pause()
```

**Khi port:** xóa mọi `if (Manager)` guard cho AutoLoad, gọi thẳng.

---

## G12 — `update(dt)` pattern

Nhiều file Cocos override `update(dt)` để poll state. Trong Godot:
- **Đừng dùng `_process(delta)` cho game state** (rule project)
- Thay bằng signal-driven update
- Nếu bắt buộc phải poll: dùng `_process` với clear state guard

```gdscript
# SAI — poll trong _process
func _process(_delta: float) -> void:
    if _card_state == PLAYING:
        _update_card_display()

# ĐÚNG — signal driven
func _on_card_state_changed(new_state: int) -> void:
    if new_state == PLAYING:
        _update_card_display()
```

Ghi `# REVIEW: update(dt) → refactor sang signal Wave 5` khi port.
