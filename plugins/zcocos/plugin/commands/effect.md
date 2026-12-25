---
description: Port runtime mutation (animation/swap/spawn) cho game đã port — effect phase
---

# /zcocos:effect

Kích hoạt skill `zcocos-effect` để port runtime mutation từ Cocos sang Godot cho 1 feature đã qua art phase: tween animation, texture/font/sprite swap, ProgressTimer, dynamic node spawn, spine playback wiring.

## Cách dùng

```
/zcocos:effect feature:<X>
/zcocos:effect feature:<X> scene:<Y>     # chỉ 1 scene
```

## Hành động

Đọc skill tại `{plugin_dir}/skills/zcocos-effect/SKILL.md` và chạy pipeline (prechecks → scope → per-scene detect/map/apply/showcase → verify).

Tiền đề: `/zcocos:art {feature}` đã xong (mọi scene `wire`+`showcase` done). Nếu chưa → skill STOP và báo chạy art trước.

v1 chỉ code-gen (tween/swap/spawn). Asset (spine convert / particle / custom shader) được detect + defer + log vào `effect-report.md` để xử lý riêng.
