# Rule: Port Order — Dependency-First

## Nguyên tắc cứng

Port theo thứ tự: **data/constants → autoload → base classes → scenes → GUI**

Trong cùng module: **event → logic → UI**

**Không port UI trước khi base class của nó xong.**

---

## Thứ tự tổng quát

```
1. libs/           → replace với Godot built-in (không port code)
2. utils/          → static helpers, không deps
3. modules/event/  → signal definitions → _bus_core
4. modules/base/   → AttachmentModule → BaseModule → Network → Queue → Manager
5. framework/      → network, managers, asyncTask, services, webService, GlobalFunc, pool, utils
6. servers/        → Server, ServerImpl, ServerMgr autoload
7. resources/      → resource registry
8. modules/login/  → network handshake, NO UI yet
9. modules/loading/→ resource loader
-- per module sau: event file → data/const → logic → UI panels --
```

## Thứ tự trong 1 module

```
1. const/     ← LEAF: CardConst, TableConst (chỉ enum/const, 0 deps)
2. data/      ← data classes extend Resource/RefCounted
3. network/   ← packet routing, signal definitions
4. utils/     ← helper functions
5. core/      ← pure logic, no UI
6. ui/        ← LAST: requires all above be DONE
7. top-level  ← scene/module wiring, LAST của LAST
```

## Vi phạm hay gặp

| Vi phạm | Hậu quả |
|---|---|
| Port UI trước const | Script crash — CardConst undefined |
| Port scene trước BaseModule | extends invalid |
| Port module trước event/ | signal missing → crash |
| Port 2 file có circular dep cùng lúc | Stub chưa hoàn chỉnh → silent bug |

## Khi có circular dependency

Nếu A → B → A:
1. Port A trước với stub `# DEPENDS: B (chưa port)`
2. Port B
3. Quay lại A xóa stub, wire thật
4. Ghi rõ trong `# REVIEW: circular dep với B — cần re-check sau khi B done`
