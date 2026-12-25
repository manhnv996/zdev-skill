---
name: zgodot-polish-e2e
description: Implement toàn bộ polish items: tweens, audio, visual feedback, đi đầy đủ từ cmd vào. Viết e2e testcase cho từng bước. Thường được gọi bởi agent zgodot:polish.
user-invocable: false

---

# zgodot-polish-e2e

Mục tiêu: implement animations/audio/feedback + viết e2e testcases cover toàn bộ polish-spec.

## Bước 1 — Load context

```
Glob "docs/rubrics/polish-*.md"           → rubric tiêu chí (đọc TRƯỚC)
docs/rules/polish-conventions.md          → tween standards + safety rules R1-R4 (đọc TRƯỚC)
specs/{feature}/polish/spec.md            → polish items + testcases
client/modules/{feature}/{feature}.gd     → code để thêm tweens
client/modules/{feature}/{feature}.showcase.gd → main scene showcase (Loại 2) — thêm _test_polish_* vào đây
  (sub-scene polish được test qua _test_polish_full_flow, không cần file showcase riêng)
client/modules/{feature}/{feature}.tscn        → scene để thêm AudioStreamPlayer
```

## Bước 2 — Implement polish items

### Tween standards (bắt buộc theo polish-conventions.md)

```gdscript
# Constants — dễ tune, không hardcode
const ANIM_BUTTON_PRESS_SCALE := 0.95
const ANIM_BUTTON_PRESS_DURATION := 0.05
const ANIM_PANEL_OPEN_DURATION := 0.3
const ANIM_PANEL_CLOSE_DURATION := 0.2
const ANIM_FADE_DURATION := 0.2
const ANIM_SHAKE_DURATION := 0.3

# Button press
func _animate_button_press(btn: Control) -> void:
    var tween := create_tween()
    tween.tween_property(btn, "scale", Vector2(ANIM_BUTTON_PRESS_SCALE, ANIM_BUTTON_PRESS_SCALE),
        ANIM_BUTTON_PRESS_DURATION).set_trans(Tween.TRANS_SINE)
    tween.tween_property(btn, "scale", Vector2.ONE,
        ANIM_BUTTON_PRESS_DURATION).set_trans(Tween.TRANS_SINE)

# Panel open
func _animate_panel_open() -> void:
    modulate.a = 0.0
    scale = Vector2(0.9, 0.9)
    var tween := create_tween().set_parallel()
    tween.tween_property(self, "modulate:a", 1.0, ANIM_PANEL_OPEN_DURATION)
    tween.tween_property(self, "scale", Vector2.ONE,
        ANIM_PANEL_OPEN_DURATION).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

# Error shake
func _animate_error_shake(node: Control) -> void:
    var tween := create_tween()
    for i in 3:
        tween.tween_property(node, "position:x", node.position.x + 3, ANIM_SHAKE_DURATION / 6)
        tween.tween_property(node, "position:x", node.position.x - 3, ANIM_SHAKE_DURATION / 6)
    tween.tween_property(node, "position:x", node.position.x, ANIM_SHAKE_DURATION / 6)
```

### Audio setup

```gdscript
# Trong scene: thêm AudioStreamPlayer nodes
# SfxPlayer (AudioStreamPlayer) — bus: SFX

@onready var _sfx: AudioStreamPlayer = $SfxPlayer

const SFX_TAP := preload("res://assets/audio/sfx_tap.ogg")
const SFX_SUCCESS := preload("res://assets/audio/sfx_success.ogg")
const SFX_ERROR := preload("res://assets/audio/sfx_error.ogg")

func _play_sfx(stream: AudioStream) -> void:
    _sfx.stream = stream
    _sfx.play()
```

### Tween safety checklist (R1–R4 từ polish-conventions.md)

Sau mỗi animate function viết xong, verify:

| Rule | Check |
|------|-------|
| R1 | Có `var _tween: Tween` và `if _tween: _tween.kill()` trước `create_tween()`? |
| R2 | Node nằm trong Container? Nếu có → dùng `scale`/`pivot_offset`, không tween `position` |
| R3 | Có `queue_free` sau tween? → dùng `tween_callback(queue_free)`, không gọi trực tiếp |
| R4 | Node cần đứng trên top? → set `z_index` cố định trong `_ready()`, không move_child trong tween |

### Hook vào protocol events

```gdscript
# Wire animations với state changes và server events
func _set_state(new_state: State) -> void:
    _state = new_state
    match new_state:
        State.LOADING:
            _animate_spinner_appear()
        State.IDLE:
            _animate_content_fade_in()
        State.ERROR:
            _animate_error_shake(%ErrorLabel)
            _play_sfx(SFX_ERROR)
    _update_visibility()

func _on_server_success(data: Dictionary) -> void:
    _play_sfx(SFX_SUCCESS)
    _set_state(State.IDLE)
    _render_items(data)
```

## Bước 3 — Thêm _test_polish_* vào showcase file

Thêm vào `client/modules/{feature}/{feature}.showcase.gd` (file từ art phase, không tạo file mới):

```gdscript
# ============ POLISH TESTS ============

func _test_polish_panel_open() -> void:
    # Reset trước để thấy rõ animation
    modulate.a = 0.0
    scale = Vector2(0.9, 0.9)
    _animate_panel_open()
    # Verify: scale tween về 1.0, fade in — quan sát trực tiếp

func _test_polish_panel_close() -> void:
    modulate.a = 1.0
    _animate_close_and_free()
    # Verify: fade out rồi node biến mất (queue_free)

func _test_polish_btn_press() -> void:
    _animate_button_press(%BtnClose)
    # Verify: scale dip rồi về 1.0, không giật

func _test_polish_error_shake() -> void:
    _animate_error_shake(%ErrorLabel)
    _play_sfx(SFX_ERROR)
    # Verify: shake 3 cycles, reset về position gốc, audio play

func _test_polish_rapid_tap() -> void:
    # Test R1: tap liên tục không stack tween
    _animate_button_press(%BtnClose)
    _animate_button_press(%BtnClose)
    _animate_button_press(%BtnClose)
    # Verify: chỉ 1 animation chạy, không giật loạn

func _test_polish_full_flow() -> void:
    # Open → loading → success → close
    _animate_panel_open()
    await get_tree().create_timer(0.4).timeout
    _set_state(State.LOADING)
    await get_tree().create_timer(0.5).timeout
    _on_server_success({"items": [{"id": "1", "name": "Test"}]})
    await get_tree().create_timer(0.5).timeout
    _animate_close_and_free()
    # Verify: không overlap animation, không audio glitch, z-order không thay đổi
```

## Bước 4 — Chạy scene thực để verify

1. `mcp__godot-editor__scene_open` → mở production scene
2. `mcp__godot-editor__scene_play` → chạy scene (ShowcaseOverlay hiện các `_test_polish_*`)
3. Verify từng function:
   - Không có duplicate node xuất hiện
   - Position không bị lệch sau animation
   - Z-order giữ nguyên
   - Rapid tap test không gây glitch
4. Fix ngay nếu vi phạm R1–R4 trước khi tiếp tục

## Bước 5 — Viết e2e testcases

Ghi vào `specs/{feature}/polish/e2e.md`:

```markdown
# {Feature} — E2E Testcases

| ID | Testcase | Steps | Verify |
|----|---------|-------|--------|
| P-01 | Panel open animation | 1. Trigger show_panel() | modulate.a: 0→1, scale: 0.9→1, duration ~0.3s |
| P-02 | Panel close animation | 1. Trigger hide_panel() | modulate.a: 1→0, queue_free after tween |
| P-03 | Button press feedback | 1. Press BtnClose | scale 1→0.95→1, duration ~0.1s total |
| P-04 | Server success flow | 1. Mock _on_server_success({items:[...]}) | success sfx plays, content fade in |
| P-05 | Server fail flow | 1. Mock _on_server_failed("ERR_001") | error sfx + shake animation |
| P-06 | LOADING state | 1. _set_state(LOADING) | spinner fade in, body hidden |
| P-07 | IDLE state | 1. _set_state(IDLE) | content fade in, spinner hidden |
| P-08 | Full flow | 1. open 2. select item 3. close | animations không overlap, no audio glitch |
```

Báo về orchestrator: "`zgodot-polish-e2e` done → sẵn sàng chạy `zgodot-polish-review`"
