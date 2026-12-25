---
description: Reverse-engineer GDD từ source Cocos (overview / deep-dive)
---

# /zcocos:gdd

Kích hoạt skill `zcocos-gdd` để reverse-engineer Game Design Document từ source ZP stack (Cocos2d-x JS client + BitZero Java server) trước khi port.

## Cách dùng

```
/zcocos:gdd mode: overview                    → gen ENGINE.md → ARCHITECTURE.md → PROJECT.md (gated review từng step)
/zcocos:gdd mode: deep-dive feature:<X>       → deep-dive 1 feature → docs/gdd/<X>/ (8 files)
```

## Hành động

Đọc skill tại `{plugin_dir}/skills/zcocos-gdd/SKILL.md` và thực hiện đúng pipeline được mô tả.

Cần `.zcocos.local.json` đã cấu hình (chạy `/zcocos:start` trước nếu chưa có).
