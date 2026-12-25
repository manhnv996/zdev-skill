---
name: zgodot-art-clarify
description: Gate hỏi user những điểm chưa rõ sau explore, trước khi suggest. Không được bỏ qua nếu có blocker. Thường được gọi bởi agent zgodot:art.
user-invocable: false
---

# zgodot-art-clarify

Mục tiêu: phát hiện blocker thực sự, tự giải quyết những gì có thể tự giải quyết, hỏi user theo vòng (≤ 5 câu/vòng) chỉ với những điểm không thể tự suy ra, ghi kết quả vào context.md để suggest đọc.

## Bước 1 — Load context

```
specs/{feature}/art/context.md          → output từ art-explore
specs/{feature}/art/suggest-input.json  → 4 yếu tố từ art-explore
```

## Bước 2 — Phân loại điểm chưa rõ

Scan context, tìm những mục còn "?" hoặc thiếu. Với **mỗi điểm**, quyết định:

### A — Tự giải quyết được (KHÔNG hỏi)

Nếu có đủ cơ sở để suy ra câu trả lời tối ưu từ: assets có sẵn, convention thông thường, Godot best practice, hoặc context xung quanh → **tự chọn, thông báo cho user**.

Ví dụ:
- Chỉ có 1 scene file → scene type rõ ràng
- Không có sprite sheet → dùng Tween rotate
- Asset button chỉ có normal/pressed → không có disabled state

### B — Blocker thực sự (PHẢI hỏi)

Chỉ hỏi khi: **không có cơ sở nào để suy ra**, và **sai sẽ làm structural sai hoàn toàn**.

Ví dụ:
- Thiết kế yêu cầu popup nhưng không rõ trigger từ đâu (scene khác? autoload?)
- NinePatchRect cần patch margins nhưng không có trong asset metadata
- States phụ thuộc game logic chưa document

### C — Non-blocker (dùng default, ghi chú)

- Animation feel → TRANS_SINE EASE_OUT
- Touch target → 60×60px min
- Cooldown tap → 0.3s
- Art vision / style intent → **luôn hỏi** (xem Bước 4b)

## Bước 3 — Thông báo những gì tự giải quyết

Trước khi hỏi, list những điểm tự suy ra để user biết và có thể override:

```
Tôi tự xử lý được các điểm sau (reply nếu muốn thay đổi):
- Scene type: fullscreen (chỉ có 1 scene file, không có parent container)
- Spinner: Tween rotate 360° (không có sprite sheet trong assets/)
- Button disabled state: skip (asset không có trạng thái disabled)
```

## Bước 4a — Hỏi art vision (LUÔN hỏi, 1 câu)

Câu này hỏi **trước** blockers, **luôn hỏi** kể cả khi không có blocker nào.

```
Bạn muốn feel/style như thế nào cho {Feature}?
→ a) Casual mobile (màu sặc sỡ, bo tròn, vui)
→ b) RPG / dark fantasy (tone tối, vàng/đỏ, dramatic)
→ c) Clean minimal (flat, ít texture, nhiều space)
→ d) Match game hiện tại (nhìn screenshot/assets đã có)
→ e) Tự mô tả: ___
```

Đây là type-C — user có thể skip (trả lời "d" hoặc không reply), khi đó dùng default:  
`art_vision: "match existing game style"`.

Sau khi user trả lời (hoặc skip), ghi vào section CLARIFY:
```
### Art vision
- art_vision: {câu trả lời user hoặc default}
```

## Bước 4b — Hỏi blockers theo vòng

Nếu không có blocker → skip, báo orchestrator đi thẳng suggest.

Nếu có blocker → hỏi theo vòng, mỗi vòng tối đa 5 câu, sort theo impact: structural → asset → behavior.

Format mỗi vòng — mỗi câu phải có đề xuất câu trả lời để user chọn nhanh:

```
Vòng 1/{tổng vòng ước tính}:

1. Panel này trigger từ scene nào?
   → a) MainMenu gọi trực tiếp  b) Autoload singleton  c) Khác

2. NinePatchRect panel_body.png — patch margins?
   → a) 12px đều 4 cạnh (common)  b) Tự nhập: top/right/bottom/left
```

Đề xuất phải dựa trên context đã biết — không đặt options ngẫu nhiên. Option cuối luôn để "Khác / Tự nhập" nếu options không cover hết.

Đợi user trả lời. Lặp đến hết blocker.

## Bước 5 — Ghi output vào context.md

Sau khi có đủ câu trả lời, ghi vào `specs/{feature}/art/context.md`:

```markdown
## CLARIFY — resolved

### Art vision
- art_vision: RPG dark fantasy — tone tối, vàng/đỏ, dramatic effects

### Tự suy ra
- scene_type: fullscreen
- spinner: tween_rotate
- button_disabled: skip

### User xác nhận
- trigger_scene: MainMenu
- patch_margins: 12/12/12/12

### Defaults applied
- animation_feel: TRANS_SINE EASE_OUT
- touch_target_min: 60x60px
- cooldown_tap: 0.3s
```

**Đây là file suggest đọc.** Suggest không đọc lại raw Q&A — chỉ đọc section `## CLARIFY — resolved` này.

## Bước 6 — Gate

Nếu vẫn còn blocker chưa trả lời → dừng, không chạy suggest.
Báo orchestrator: `"art-clarify blocked — cần user trả lời: [list]"`

Nếu đủ → báo orchestrator: `"zgodot-art-clarify done → sẵn sàng chạy zgodot-art-suggest"`
