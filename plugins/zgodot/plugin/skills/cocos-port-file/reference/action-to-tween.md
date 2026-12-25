# Reference: Cocos Actions → Godot Tween

> 488 classic action calls trong codebase. Tất cả phải dùng `create_tween()`.
> **TUYỆT ĐỐI KHÔNG** `get_tree().create_tween()` — crash khi node rời tree.
> **TUYỆT ĐỐI KHÔNG** hardcode float duration — dùng `AnimStyle.*`.

---

## Tween basics

```gdscript
# ĐÚNG
var tw := create_tween()

# SAI — crash khi node rời scene tree
var tw := get_tree().create_tween()
```

---

## Move

```javascript
// Cocos
node.runAction(cc.moveTo(0.5, cc.v2(100, 200)))
node.runAction(cc.moveBy(0.3, cc.v2(50, 0)))
```

```gdscript
# Godot (Y-flip nếu position từ Cocos)
var tw := create_tween()
tw.tween_property(self, "position", Vector2(100, flipped_y), AnimStyle.MOVE_DURATION)

var tw2 := create_tween()
tw2.tween_property(self, "position", position + Vector2(50, 0), AnimStyle.MOVE_DURATION)
```

---

## Scale

```javascript
node.runAction(cc.scaleTo(0.3, 1.2, 1.2))
node.runAction(cc.scaleBy(0.2, 0.8, 0.8))
```

```gdscript
var tw := create_tween()
tw.tween_property(self, "scale", Vector2(1.2, 1.2), AnimStyle.SCALE_DURATION)

var tw2 := create_tween()
tw2.tween_property(self, "scale", scale * Vector2(0.8, 0.8), AnimStyle.SCALE_DURATION)
```

---

## Fade

```javascript
node.runAction(cc.fadeTo(0.3, 128))     // 0–255
node.runAction(cc.fadeIn(0.3))
node.runAction(cc.fadeOut(0.3))
```

```gdscript
var tw := create_tween()
tw.tween_property(self, "modulate:a", 128.0/255.0, AnimStyle.FADE_DURATION)

var tw2 := create_tween()
tw2.tween_property(self, "modulate:a", 1.0, AnimStyle.FADE_DURATION)

var tw3 := create_tween()
tw3.tween_property(self, "modulate:a", 0.0, AnimStyle.FADE_DURATION)
```

---

## Rotate

```javascript
node.runAction(cc.rotateTo(0.5, 90))    // degrees clockwise
node.runAction(cc.rotateBy(0.3, -45))
```

```gdscript
var tw := create_tween()
tw.tween_property(self, "rotation_degrees", -90.0, AnimStyle.ROTATE_DURATION)
# Cocos clockwise = Godot negative degrees

var tw2 := create_tween()
tw2.tween_property(self, "rotation_degrees", rotation_degrees + 45.0, AnimStyle.ROTATE_DURATION)
```

---

## Sequence (sequential)

```javascript
node.runAction(cc.sequence(
    cc.moveTo(0.5, cc.v2(100, 100)),
    cc.scaleTo(0.3, 1.5, 1.5),
    cc.callFunc(function() { onDone() })
))
```

```gdscript
var tw := create_tween()  # default = sequential
tw.tween_property(self, "position", Vector2(100, flipped_y), AnimStyle.MOVE_DURATION)
tw.tween_property(self, "scale", Vector2(1.5, 1.5), AnimStyle.SCALE_DURATION)
tw.tween_callback(_on_done)
```

---

## Spawn (parallel)

```javascript
node.runAction(cc.spawn(
    cc.moveTo(0.5, cc.v2(100, 100)),
    cc.fadeTo(0.5, 0)
))
```

```gdscript
var tw := create_tween().set_parallel(true)
tw.tween_property(self, "position", Vector2(100, flipped_y), AnimStyle.MOVE_DURATION)
tw.tween_property(self, "modulate:a", 0.0, AnimStyle.FADE_DURATION)
```

---

## DelayTime + CallFunc

```javascript
cc.sequence(
    cc.delayTime(1.0),
    cc.callFunc(function() { doThing() })
)
```

```gdscript
var tw := create_tween()
tw.tween_interval(1.0)
tw.tween_callback(_do_thing)
```

---

## Repeat + RepeatForever

```javascript
node.runAction(cc.repeat(action, 3))
node.runAction(cc.repeatForever(action))
```

```gdscript
# repeat N times — dùng loop thủ công hoặc:
var tw := create_tween().set_loops(3)
tw.tween_property(self, "scale", Vector2(1.2, 1.2), 0.2)

# repeat forever:
var tw2 := create_tween().set_loops()  # 0 = infinite
tw2.tween_property(self, "rotation_degrees", rotation_degrees + 360.0, 1.0)
```

---

## Easing

```javascript
cc.easeSineIn(cc.moveTo(0.5, pos))
cc.easeSineOut(cc.moveTo(0.5, pos))
cc.easeIn(cc.moveTo(0.5, pos), 2.0)
cc.easeBackOut(cc.moveTo(0.5, pos))
```

```gdscript
var tw := create_tween()
tw.set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_SINE)
tw.tween_property(self, "position", pos, AnimStyle.MOVE_DURATION)

# Ease out
tw.set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_SINE)

# Overshoot (back out):
tw.set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BACK)
```

---

## Stop all actions

```javascript
node.stopAllActions()
node.stopAction(action)
```

```gdscript
# Store reference khi tạo:
var _tween: Tween

func _start_anim() -> void:
    if _tween:
        _tween.kill()
    _tween = create_tween()
    _tween.tween_property(...)
```

---

## AnimStyle constants (PHẢI dùng)

```gdscript
# Không được hardcode. Nếu chưa có constant → thêm vào specs/SHARED_ANIMATION_STYLE.md

AnimStyle.CARD_DEAL_DURATION     # card deal animation
AnimStyle.CARD_PLAY_DURATION     # card play
AnimStyle.CARD_MOVE_DURATION     # card move
AnimStyle.FADE_DURATION          # general fade
AnimStyle.SCALE_DURATION         # general scale
AnimStyle.MOVE_DURATION          # general move
AnimStyle.CARD_STAGGER_DELAY     # stagger per card
```

---

## Complex: Blink (không có trong Godot built-in)

```javascript
node.runAction(cc.blink(1.0, 3))  // blink 3 lần trong 1 giây
```

```gdscript
# Manual via tween loop:
var tw := create_tween().set_loops(3)
tw.tween_property(self, "modulate:a", 0.0, 0.1)
tw.tween_property(self, "modulate:a", 1.0, 0.1)
# REVIEW: duration per blink = 1.0/3/2 = 0.167 — xác nhận với AnimStyle
```
