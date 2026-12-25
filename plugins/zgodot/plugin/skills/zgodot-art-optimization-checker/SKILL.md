---
name: zgodot-art-optimization-checker
description: Subagent scan node tree draft, flag optimization issues với severity 🔴/🟡/🟢. Không fix — chỉ flag. Được spawn bởi zgodot-art-suggest.
user-invocable: false
---

# zgodot-art-optimization-checker

Scan node tree đề xuất, phát hiện vấn đề performance/reuse. Không fix — chỉ flag để user và plan quyết định.

## Đọc vào

```
specs/{feature}/art/context.md                    → UI_ELEMENTS_ANALYSIS, SCENE_HIERARCHY_CONTEXT
[node tree draft từ animation-designer + interaction-designer output]  → được truyền qua prompt
docs/rules/art-conventions.md                     → reuse rules, scene decomposition R1/R2
```

## Thực hiện

### Checklist scan

**🔴 HIGH — block implement nếu không fix:**
- Node instantiate nhiều lần nhưng chưa tách sub-scene (R1 violation)
- Node có script riêng nhưng chưa tách sub-scene (R2 violation)
- Texture load trong `_process()` hoặc signal handler thay vì preload
- List >50 items không dùng pool/virtual list
- Fullscreen ColorRect dùng texture thay vì color

**🟡 MEDIUM — nên fix, không block:**
- AnimatedSprite với texture atlas >2048px
- CanvasItem nhiều lớp không có `clip_children = true`
- NinePatch margins chưa đo từ file thực tế
- Tween tạo mới mỗi lần thay vì reuse
- Shared asset (`btn_close`, `spinner`...) không lấy từ `client/assets/shared/`

**🟢 LOW — gợi ý cải thiện:**
- Component có thể reuse từ `client/ui/common/`
- Naming chưa theo convention
- Z-index magic number thay vì constant

## Output

```markdown
## OPTIMIZATION_TIPS
| Severity | Node | Vấn đề | Gợi ý fix |
|---------|------|--------|----------|
| 🔴 HIGH | ItemCard | Instantiate nhiều lần trong grid, chưa tách sub-scene | Tách `item_card.tscn` (R1) |
| 🟡 MED | Spinner | AnimatedSprite — kiểm tra atlas size | Verify texture atlas < 2048px |
| 🟡 MED | BgDim | Fullscreen overlay dùng texture | Đổi thành ColorRect (#00000088) |
| 🟢 LOW | BtnClose | btn_close.png có thể dùng từ assets/shared/ | Check `client/assets/shared/` trước khi copy |
```

Nếu không có issue → ghi: `## OPTIMIZATION_TIPS\n(không có issue — node tree hợp lý)`
