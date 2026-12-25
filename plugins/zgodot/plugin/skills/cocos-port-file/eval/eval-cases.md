# Eval Cases — cocos-port-file skill

> Test cases để kiểm tra skill hoạt động đúng.
> Mỗi case có: Input (Cocos JS snippet) + Expected Output (GDScript) + Pass criteria.

---

## EVAL-01: Y-flip position

**Input (Cocos JS):**
```javascript
// ctor
this.setPosition(100, 200);
// parent size = 640 height
```

**Expected GDScript:**
```gdscript
# COCOS-REF: L{n} setPosition(100, 200)
# REVIEW: Y-flip check — parent_h=640, node_h=?
position = Vector2(100, 640 - 200 - size.y)
# hoặc dùng helper:
position = CocosCompat.flip_y(Vector2(100, 200), get_parent().size, size)
```

**Pass criteria:**
- [ ] KHÔNG copy y=200 trực tiếp
- [ ] Có comment `# REVIEW: Y-flip check`
- [ ] Có formula hoặc helper call

**Fail example:**
```gdscript
position = Vector2(100, 200)  # ← SAI, không flip
```

---

## EVAL-02: Opacity conversion

**Input (Cocos JS):**
```javascript
node.setOpacity(128);
```

**Expected GDScript:**
```gdscript
modulate.a = 128.0 / 255.0  # COCOS-REF: L{n}
```

**Pass criteria:**
- [ ] Chia cho 255.0 (float)
- [ ] KHÔNG `modulate.a = 128`

---

## EVAL-03: create_tween (CRITICAL)

**Input (Cocos JS):**
```javascript
node.runAction(cc.moveTo(0.5, cc.v2(100, 300)));
```

**Expected GDScript:**
```gdscript
# COCOS-REF: L{n} cc.moveTo(0.5, cc.v2(100, 300))
var tw := create_tween()
tw.tween_property(self, "position", Vector2(100, flipped_y), AnimStyle.MOVE_DURATION)
# REVIEW: Y-flip check on target position
```

**Pass criteria:**
- [ ] `create_tween()` — KHÔNG `get_tree().create_tween()`
- [ ] Duration dùng `AnimStyle.*` — KHÔNG `0.5`
- [ ] Có REVIEW flag Y-flip

**Fail examples:**
```gdscript
var tw = get_tree().create_tween()  # ← F1 FAIL
tw.tween_property(self, "position", Vector2(100, 300), 0.5)  # ← F2 FAIL
```

---

## EVAL-04: cc.sequence → sequential tween

**Input (Cocos JS):**
```javascript
node.runAction(cc.sequence(
    cc.fadeTo(0.3, 0),
    cc.callFunc(function() { self._onHidden(); })
));
```

**Expected GDScript:**
```gdscript
# COCOS-REF: L{n} cc.sequence
var tw := create_tween()
tw.tween_property(self, "modulate:a", 0.0, AnimStyle.FADE_DURATION)
tw.tween_callback(_on_hidden)
```

**Pass criteria:**
- [ ] Sequential (default tween, không set_parallel)
- [ ] callback = method reference, không lambda
- [ ] `AnimStyle.*` cho duration

---

## EVAL-05: EventManager listener (Node semantic)

**Input (Cocos JS):**
```javascript
// arg3 = this (Node) → auto-cleanup
eventManager.addListener(EVENTS.CARD_PLAYED, this._onCardPlayed.bind(this), this);
```

**Expected GDScript:**
```gdscript
# COCOS-REF: L{n} eventManager.addListener(CARD_PLAYED, ..., this[Node])
EventBus.card_played.connect(_on_card_played)
tree_exiting.connect(
    func() -> void:
        if EventBus.card_played.is_connected(_on_card_played):
            EventBus.card_played.disconnect(_on_card_played),
    CONNECT_ONE_SHOT
)
```

**Pass criteria:**
- [ ] Auto-disconnect qua `tree_exiting`
- [ ] `CONNECT_ONE_SHOT` flag

---

## EVAL-06: EventManager listener (priority semantic)

**Input (Cocos JS):**
```javascript
// arg3 = number → system-level persist
eventManager.addListener(EVENTS.GAME_START, this._onGameStart.bind(this), 10);
```

**Expected GDScript:**
```gdscript
# COCOS-REF: L{n} eventManager.addListener(GAME_START, ..., priority=10)
# System-level — manual disconnect required
EventBus.game_start.connect(_on_game_start)
# REVIEW: system-level listener — cần disconnect thủ công ở _exit_tree
```

**Pass criteria:**
- [ ] KHÔNG auto-disconnect (system-level persist)
- [ ] Có REVIEW flag nhắc manual disconnect

---

## EVAL-07: Rotation conversion

**Input (Cocos JS):**
```javascript
node.setRotation(45);  // clockwise degrees
```

**Expected GDScript:**
```gdscript
rotation_degrees = -45.0  # COCOS-REF: L{n} setRotation(45) — Cocos CW → Godot CCW
```

**Pass criteria:**
- [ ] Âm sign (flip direction)
- [ ] KHÔNG `rotation_degrees = 45`
- [ ] Comment giải thích

---

## EVAL-08: camelCase → snake_case

**Input (Cocos JS):**
```javascript
onCardPlayedEvent: function(cardData, playerId) {
    var isMyCard = playerId === this._myPlayerId;
    this._updateCardDisplay(cardData, isMyCard);
}
```

**Expected GDScript:**
```gdscript
func _on_card_played_event(card_data: Variant, player_id: int) -> void:  # COCOS-REF: L{n}
    var is_my_card: bool = player_id == _my_player_id
    _update_card_display(card_data, is_my_card)
```

**Pass criteria:**
- [ ] Tất cả tên → snake_case
- [ ] Type annotation trên params
- [ ] Type annotation trên local var

---

## EVAL-09: Skeleton completeness

**Input:** File có 8 methods.

**Expected skeleton:** 8 methods, tất cả `pass  # TODO port body`, đúng thứ tự.

**Pass criteria:**
- [ ] Count methods = 8
- [ ] Thứ tự y hệt file gốc
- [ ] Mỗi method có `# COCOS-REF: L{n}`
- [ ] Mọi method có type annotation trên return type

---

## EVAL-10: P6 Lint — Detect F1

**Input (ported GDScript):**
```gdscript
func _start_anim() -> void:
    var tw = get_tree().create_tween()  # ← bug
    tw.tween_property(self, "scale", Vector2(1.2, 1.2), 0.3)
```

**Expected lint output:**
```
=== F1: get_tree().create_tween ===
L{n}:    var tw = get_tree().create_tween()

=== F2: Hardcoded tween duration ===
L{n}:    tw.tween_property(self, "scale", Vector2(1.2, 1.2), 0.3)

RESULT: FAIL — 2 F* violations
```

**Pass criteria:**
- [ ] F1 detected
- [ ] F2 detected
- [ ] Report = FAIL

---

## EVAL-11: No split — file với 2 classes

**Input:** File JS có `FooPanel` (ccui.Widget) và `FooHelper` (cc.Class).

**Expected:** 1 file `foo_panel.gd` với nested class `FooHelper`.

**Pass criteria:**
- [ ] 1 file output (không tách 2 file)
- [ ] `FooHelper` là nested class bên trong `foo_panel.gd`

**Fail example:**
```
foo_panel.gd   ← tách thành 2 file = SAI
foo_helper.gd
```

---

## EVAL-12: Global state → autoload

**Input (Cocos JS):**
```javascript
var winSize = cc.director.getVisibleSize();
gv.currentUserId;
eventManager.dispatchCustomEvent(EVENTS.FOO, data);
```

**Expected GDScript:**
```gdscript
var win_size: Vector2 = get_viewport_rect().size  # COCOS-REF: cc.director.getVisibleSize()
GlobalVar.current_user_id  # COCOS-REF: gv.currentUserId
EventBus.foo.emit(data)  # COCOS-REF: eventManager.dispatchCustomEvent(FOO, data)
```

**Pass criteria:**
- [ ] `cc.director` → `get_viewport_rect()`
- [ ] `gv.xxx` → autoload `GlobalVar.xxx`
- [ ] `dispatchCustomEvent` → `EventBus.signal.emit()`

---

## Scoring

| Result | Criteria |
|---|---|
| PASS | Tất cả Pass criteria đều ✅ |
| PARTIAL | >50% criteria ✅ nhưng có F* fail |
| FAIL | Bất kỳ F* fail hoặc <50% criteria |

**Target:** 12/12 PASS để skill được coi là production-ready.
