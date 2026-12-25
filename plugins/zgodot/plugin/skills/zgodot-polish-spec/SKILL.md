---
name: zgodot-polish-spec
description: Nghiên cứu đầy đủ tính năng, xác định cmd/api protocol, list testcases và showcases cần hook test. Gen specs/{feature}/polish/spec.md. Hỏi user nếu cần. Thường được gọi bởi agent zgodot:polish.
user-invocable: false

---

# zgodot-polish-spec

Mục tiêu: xác định đầy đủ những gì cần polish (animations, audio, feedback, transitions) và list testcases đo được.

## Bước 1 — Load context

```
Glob "docs/rubrics/polish-*.md"              → rubric tiêu chí (đọc TRƯỚC — spec phải đủ để pass)
Glob "docs/rubrics/review/polish-*.md"       → review criteria prefix polish-* (đọc TRƯỚC, nếu tồn tại)
docs/rules/polish-conventions.md             → tween standards, audio standards, safety rules R1-R4
specs/{feature}/handoff/art-to-polish.yml    → paths từ art phase
specs/{feature}/art/plan.md                  → scene list (biết có sub-scenes nào)
specs/{feature}/art/plan-animations.md       → animations đã implement trong art → KHÔNG duplicate
specs/{feature}/design/flow.md               → states, transitions
specs/{feature}/design/protocol.yaml         → cmd/api giao tiếp server
specs/{feature}/design/scenarios.yaml        → user flows cần polish
client/modules/{feature}/{feature}.tscn      → scene hiện tại
```

## Bước 2 — Xác định cmd/api cần hook

Từ `protocol.yaml`, list các events cần visual/audio feedback:

```markdown
## Protocol hooks

| Event | Trigger | Polish cần |
|-------|---------|-----------|
| {feature}_request gửi | Client → Server | Button press animation + loading start |
| {feature}_success nhận | Server → Client | Success feedback (scale pop + audio) |
| {feature}_failed nhận | Server → Client | Error shake + error sound |
| State → LOADING | Internal | Spinner appear tween |
| State → IDLE | Internal | Content fade-in |
```

## Bước 2b — Xác định animations đã có trong art layer

Đọc `plan-animations.md` (nếu tồn tại) để biết animations nào đã implement trong art. Polish **không implement lại** — chỉ extend hoặc add trigger còn thiếu.

Ví dụ: art đã có `panel_open` (scale + fade) → polish chỉ cần thêm audio + đảm bảo không stack tween, không viết lại animation.

## Bước 3 — List polish items

```markdown
## Polish items

### Animations
- [ ] Button press: scale 0.95, 0.05s, TRANS_SINE — BtnClose, tất cả buttons
- [ ] Panel open: scale 0→1 + fade, 0.3s, TRANS_BACK EASE_OUT
- [ ] Panel close: fade out, 0.2s, TRANS_SINE EASE_IN
- [ ] State transition LOADING: spinner fade in 0.15s
- [ ] State transition IDLE: content fade in 0.2s
- [ ] Item select: scale 1.05 flash, 0.1s
- [ ] Error state: shake horizontal 3px, 0.3s

### Audio
- [ ] Button press: sfx_tap.ogg — AudioBus: SFX, volume 0dB
- [ ] Success: sfx_success.ogg
- [ ] Error: sfx_error.ogg
- [ ] Panel open: sfx_panel_open.ogg

### Visual feedback
- [ ] Loading: shimmer animation trên placeholder
- [ ] Empty state: icon + text fade in
- [ ] Error: error icon + retry button appear
```

## Bước 4 — List testcases

```markdown
## Testcases (cho polish-e2e)

| ID | Testcase | Verify |
|----|---------|--------|
| P-01 | Mở panel | open animation chạy đúng 0.3s |
| P-02 | Đóng panel | close animation + queue_free |
| P-03 | Tap button | scale feedback visible |
| P-04 | Server success | success animation + audio |
| P-05 | Server fail | shake + error audio |
| P-06 | LOADING state | spinner appear smooth |
| P-07 | IDLE state | content fade in |
| P-08 | Full flow: open→select→close | không glitch, không audio overlap |
```

## Bước 5 — Hỏi user nếu cần

Nếu có thắc mắc về:
- Audio files tên gì, ở đâu?
- Animation duration preference?
- Có special effect nào user muốn?

→ Hỏi trước khi ghi spec, không đoán.

## Bước 6 — Ghi spec.md

Ghi tất cả vào `specs/{feature}/polish/spec.md`.

Báo về orchestrator: "`zgodot-polish-spec` done → sẵn sàng chạy `zgodot-polish-e2e`"
