---
description: Art phase: port resources + convert .tscn + wire mockup
---

# /zcocos:art

Kích hoạt skill `zcocos-art` để thực hiện art phase cho 1 feature: detect Cocos JSON → port resources → convert JSON→.tscn → wire/rebind mockup + showcase.

## Cách dùng

```
/zcocos:art feature:<X>                 → batch mọi scene spec'd trong ui.yaml
/zcocos:art feature:<X> scene:<S>       → chỉ 1 scene cụ thể
```

## Hành động

Đọc skill tại `{plugin_dir}/skills/zcocos-art/SKILL.md` và thực hiện đúng pipeline được mô tả.

Yêu cầu `/zcocos:design` đã có `specs/<X>/design/ui.yaml` VÀ `/zcocos:code` đã gen mockup `.tscn` + controller `.gd` + `specs/<X>/handoff/code-to-art.yml`.
