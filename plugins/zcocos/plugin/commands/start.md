---
description: Bootstrap project port Cocos→Godot + router workflow
---

# /zcocos:start

Kích hoạt skill `zcocos-start` để bootstrap project port Cocos → Godot và route workflow (gdd → design → code → art → effect).

## Cách dùng

```
/zcocos:start
```

Chạy **lần đầu** trong thư mục rỗng để khởi tạo project (git init, copy template, hỏi env paths → `.zcocos.local.json`).
Chạy **lại bất cứ lúc nào** để resume: tự detect state qua `zcocos.json`, đọc `specs/<feature>/checklist.yml` và suggest step kế tiếp.

## Hành động

Đọc skill tại `{plugin_dir}/skills/zcocos-start/SKILL.md` và thực hiện đúng quy trình được mô tả (idempotent — re-run an toàn).
