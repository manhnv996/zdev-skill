---
description: Hướng dẫn dùng plugin zcocos (commands + workflow)
---

# /zcocos:help

**NHIỆM VỤ DUY NHẤT khi command này được gọi:** in **nguyên văn** khối Markdown bên dưới (từ sau dòng `<<<HELP` tới trước `HELP>>>`) ra cho user.

KHÔNG tóm tắt. KHÔNG diễn giải. KHÔNG thêm/bớt. KHÔNG hỏi "bạn muốn làm gì". KHÔNG chạy skill hay command nào khác. Chỉ in ra rồi dừng.

<<<HELP

## zcocos — Hướng dẫn

Plugin port game **Cocos2d-x → Godot**, pipeline: **GDD → Design → Code → Art → Effect**.
Mỗi phase reverse-engineer / port **strict 1:1** từ source Cocos, output vào project Godot tại `<cwd>/client/`.

### Commands

| Bước | Command | Tác dụng |
|------|---------|----------|
| 0 | `/zcocos:start` | Bootstrap project (git init, template, env paths) **và** router: đọc state → suggest step kế tiếp. Re-run an toàn. |
| 1 | `/zcocos:gdd` | Reverse-engineer GDD. `mode: overview` (ENGINE/ARCHITECTURE/PROJECT) hoặc `mode: deep-dive feature:<X>` (8 files/feature). |
| 2 | `/zcocos:design` | Design phase Godot port. `mode: overview` hoặc `feature:<X>` → `specs/<X>/design/`. |
| 3 | `/zcocos:code` | Code phase (Godot `.gd`) theo TDD → `client/modules/<X>/`. |
| 4 | `/zcocos:art` | Art phase: detect Cocos JSON → port resources → convert `.tscn` → wire/rebind mockup. |
| 5 | `/zcocos:effect feature:<X>` | Effect phase: port runtime mutation (tween animation, texture/font/sprite swap, ProgressTimer, dynamic spawn, spine playback) từ Cocos. Chạy sau art. Asset convert (spine/particle/shader) = defer. |
| — | `/zcocos:help` | In hướng dẫn này. |

### Bắt đầu nhanh

```
1. cd <thư-mục-rỗng> && /zcocos:start      # bootstrap + cấu hình paths
2. /zcocos:gdd mode: overview              # catalog feature + port order
3. /zcocos:design mode: overview           # conventions Godot-side
4. Mỗi feature:  /zcocos:gdd mode: deep-dive feature:<X>
                 /zcocos:design feature:<X>
                 /zcocos:code feature:<X>
                 /zcocos:art feature:<X>
                 /zcocos:effect feature:<X>
```

Không chắc step kế tiếp? Chạy `/zcocos:start` — nó tự đọc `specs/<feature>/checklist.yml` và suggest.

HELP>>>
