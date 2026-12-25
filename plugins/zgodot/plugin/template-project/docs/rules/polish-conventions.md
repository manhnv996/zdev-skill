# Polish Conventions

Quy tắc animation, transition, và audio feedback. Agent `zgodot:polish` đọc file này.

## Tween standards
- Button hover: scale 1.05, duration 0.1s, TRANS_SINE, EASE_OUT
- Button press: scale 0.95, duration 0.05s, TRANS_SINE, EASE_IN
- Panel open: duration 0.3s, TRANS_BACK, EASE_OUT
- Panel close: duration 0.2s, TRANS_SINE, EASE_IN
- Fade in/out: duration 0.2s, TRANS_LINEAR

Tween params là constants ở đầu file, dễ tuning. Dùng prefix `ANIM_`:
```gdscript
const ANIM_BUTTON_PRESS_SCALE := 0.95
const ANIM_BUTTON_PRESS_DURATION := 0.05
const ANIM_PANEL_OPEN_DURATION := 0.3
const ANIM_PANEL_CLOSE_DURATION := 0.2
const ANIM_FADE_DURATION := 0.2
const ANIM_SHAKE_DURATION := 0.3
const ANIM_ITEM_SELECT_SCALE := 1.05
const ANIM_ITEM_SELECT_DURATION := 0.1
```

## Audio
- SFX volume: db = 0.0 (master volume qua AudioBus)
- AudioStreamPlayer: autoplay = false, tạo 1 node per sound category
- Không hardcode volume trong code — dùng AudioBus

## State feedback (bắt buộc)
- Loading → spinner hoặc progress bar, button disabled
- Empty → icon + message, không để blank
- Error → shake tween + error label

## Tween safety rules (bắt buộc — vi phạm → bug production)

### R1 — Kill tween cũ trước khi tạo mới
Không bao giờ `create_tween()` khi tween cũ của cùng node đang chạy → node di chuyển loạn, duplicate visual.

```gdscript
# ĐÚNG
var _tween: Tween

func _animate_panel_open() -> void:
    if _tween:
        _tween.kill()
    _tween = create_tween()
    _tween.tween_property(self, "scale", Vector2.ONE, TWEEN_OPEN_DURATION)

# SAI — tween mới chạy song song, node bị kéo 2 hướng
func _animate_panel_open() -> void:
    var tween := create_tween()   # ← tween cũ vẫn còn chạy
    tween.tween_property(...)
```

### R2 — Không tween position trực tiếp trên node có layout parent
Node nằm trong Container (HBox, VBox, GridContainer...) → position bị Container override → tween position không có tác dụng hoặc tạo artifact.

```gdscript
# ĐÚNG — dùng pivot_offset + scale thay vì position
func _animate_item_select(node: Control) -> void:
    node.pivot_offset = node.size / 2
    if _tween: _tween.kill()
    _tween = node.create_tween()
    _tween.tween_property(node, "scale", Vector2(ANIM_ITEM_SELECT_SCALE, ANIM_ITEM_SELECT_SCALE), ANIM_ITEM_SELECT_DURATION)
    _tween.tween_property(node, "scale", Vector2.ONE, ANIM_ITEM_SELECT_DURATION)

# SAI — position bị VBoxContainer reset ngay lập tức
func _animate_item_select(node: Control) -> void:
    create_tween().tween_property(node, "position:y", node.position.y - 5, 0.1)
```

### R3 — Không instantiate/queue_free node khi tween đang chạy
Xóa node giữa tween → crash hoặc ghost node (node đã free nhưng tween vẫn reference).

```gdscript
# ĐÚNG — đợi tween xong rồi mới free
func _animate_close_and_free() -> void:
    if _tween: _tween.kill()
    _tween = create_tween()
    _tween.tween_property(self, "modulate:a", 0.0, TWEEN_CLOSE_DURATION)
    _tween.tween_callback(queue_free)   # ← free SAU KHI tween xong

# SAI — queue_free ngay, tween reference node đã bị xóa
func _animate_close_and_free() -> void:
    create_tween().tween_property(self, "modulate:a", 0.0, TWEEN_CLOSE_DURATION)
    queue_free()   # ← crash hoặc ghost
```

### R4 — Giữ z_index sau tween
Tween `position` hoặc `modulate` không ảnh hưởng z_index, nhưng nếu animate `scale` về 0 rồi set `visible = false` — thứ tự node trong tree quyết định z-order, không phải position.
- Không dùng `move_child()` trong lúc tween đang chạy
- Nếu cần popup/overlay: dùng `CanvasLayer` hoặc set `z_index` cố định, không để layout tự quyết

```gdscript
# ĐÚNG — z_index cố định cho overlay
func _ready() -> void:
    z_index = 10   # set 1 lần, không thay đổi trong tween
```

## Performance budget

- Animation callback (`tween_callback`, timer) không được trigger load resource nặng
- Tween duration tổng cộng cho 1 interaction ≤ 500ms (panel open/close)
- Không spawn particle system > 50 particles cho UI
- Profile trước khi ship nếu thấy FPS drop trong animation

## Accessibility — reduced motion

Nếu game hỗ trợ accessibility setting:

```gdscript
# Kiểm tra reduced motion preference
func _get_duration(default_duration: float) -> float:
    if ProjectSettings.get_setting("display/window/accessibility/reduced_motion", false):
        return 0.0
    return default_duration
```

Animations quan trọng (panel open) nên skip tween, không disable hoàn toàn khi reduced motion.

## Ghi chú thêm
<!-- Bổ sung quy tắc riêng của project tại đây -->
