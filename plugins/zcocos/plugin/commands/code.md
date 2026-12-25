---
description: Code phase Godot (.gd) theo TDD
---

# /zcocos:code

Kích hoạt skill `zcocos-code` để implement code phase (Godot .gd) cho 1 feature từ design specs.

## Cách dùng

```
/zcocos:code feature:<X>
```

## Hành động

Đọc skill tại `{plugin_dir}/skills/zcocos-code/SKILL.md` và thực hiện đúng pipeline 7 step (TDD: test plan + test trước, code sau), verify checklist sau mỗi bước.

Yêu cầu design phase đã done (`/zcocos:design` cho feature `<X>`). Output: `client/modules/<X>/` + handoff cho `/zcocos:art`.
