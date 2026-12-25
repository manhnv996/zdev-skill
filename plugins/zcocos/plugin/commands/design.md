---
description: Design phase Godot port, strict 1:1 từ GDD
---

# /zcocos:design

Kích hoạt skill `zcocos-design` để gen design phase output (Godot port) từ verified GDD, strict 1:1.

## Cách dùng

```
/zcocos:design mode: overview                 → gen specs/ENGINE.md + ARCHITECTURE.md + PROJECT.md (1 lần/project)
/zcocos:design feature:<X>                     → gen specs/<X>/design/ từ docs/gdd/<X>/
```

## Hành động

Đọc skill tại `{plugin_dir}/skills/zcocos-design/SKILL.md` và thực hiện đúng pipeline được mô tả.

Yêu cầu `docs/gdd/<X>/` đã có từ `/zcocos:gdd` (mode feature). Output là input cho `/zcocos:code` và `/zcocos:art`.
