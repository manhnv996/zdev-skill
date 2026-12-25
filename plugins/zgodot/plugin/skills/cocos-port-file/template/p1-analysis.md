# Template: P1 Analysis Output

> Điền vào sau khi đọc toàn bộ file Cocos gốc.
> File này ở trong chat — KHÔNG ghi ra disk (trừ khi file phức tạp >500 LOC).

---

## FILE INFO

```
Source: client-cocos/src/{module}/{FileName}.js
LOC: {N}
Engine: Cocos2d-JSB v3.8 (NOT Creator)
```

## CLASSES

```
1. {ClassName} extends {CocosBase}  (L{start}–L{end})
   Role: {mô tả ngắn}

2. {HelperClass} extends {CocosBase}  (L{start}–L{end})
   Role: {mô tả}
```

## TOP-LEVEL (ngoài class)

```
- const {NAME} = {...}       L{n}  → sẽ trở thành: const {NAME} := {} trong .gd
- var {name} = ...           L{n}  → REVIEW: global state — cần inject
- module.exports = {Class}   L{n}  → không cần trong Godot
```

## CLASS {ClassName} METHODS (theo thứ tự file)

```
 #  | Method               | LOC   | Cocos pattern          | Notes
----|----------------------|-------|------------------------|---------------------------
  1 | ctor()               | L{n}  | lifecycle              |
  2 | onLoad()             | L{n}  | lifecycle              |
  3 | onEnter()            | L{n}  | lifecycle              |
  4 | onExit()             | L{n}  | lifecycle              |
  5 | _registerEvents()    | L{n}  | eventManager           | N events
  6 | _onFooEvent(data)    | L{n}  | event handler          | Y-flip? {yes/no}
  7 | _doAction(param)     | L{n}  | logic                  | async? {yes/no}
  8 | update(dt)           | L{n}  | _process               | REVIEW: signal replace
  ...
```

## DEPENDENCIES

```
require("../base/BaseModule")         → class_name BaseModule (auto-resolve)
require("../const/CardConst")         → class_name CardConst (auto-resolve)
require("../../framework/XYZ")        → preload("res://framework/xyz.gd")
```

## GLOBAL STATE USED

```
eventManager      → autoload EventBus / _bus_core
queueManager      → autoload QueueManager
promiseMgr        → replace với await signal
gv.{field}        → autoload GlobalVar.{field}
```

## ASYNC PATTERNS

```
L{n}: Promise chain      → await signal pattern
L{n}: setTimeout({ms})   → await create_timer({ms}/1000.0).timeout
L{n}: setInterval({ms})  → Timer node
L{n}: scheduleOnce(cb)   → await create_timer
```

## RESOURCE LOADS

```
L{n}: cc.loader.loadRes("{path}", cb)    → preload("res://{path}.{ext}")
L{n}: spriteFrameCache.getSpriteFrame()  → AtlasTexture (dùng skill cocos-spritesheet-convert)
```

## ACTION CALLS (tween candidates)

```
L{n}: cc.moveTo({dur}, pos)    → tween_property position
L{n}: cc.scaleTo({dur}, s)     → tween_property scale
L{n}: cc.sequence(...)         → sequential tween
L{n}: cc.spawn(...)            → parallel tween (set_parallel)
```

## I18N

```
L{n}: languageMgr.t("{KEY}")   → tr("{KEY}")
L{n}: languageMgr.t("{KEY}", param)  → tr("{KEY}").format({"param": val})
```

## RISK FLAGS

```
⚠ Y-flip: {N} positions cần flip
⚠ Circular dep: {ClassName} ↔ {OtherClass}
⚠ update(dt): cần refactor sang signal Wave 5
⚠ Global state: gv.xxx — cần confirm autoload path
⚠ Complex async: Promise chain L{n}–L{n}
```

## DECISION

```
Target file: client/src/{module}/{file_name}.gd
class_name: {ClassName}
extends: {GodotBase}
Autoload? {yes/no}
Nested classes: {list hoặc none}
Split file? NO (Wave 1-4 rule)
```
