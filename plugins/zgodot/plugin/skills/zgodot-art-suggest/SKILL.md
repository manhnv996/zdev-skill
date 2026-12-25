---
name: zgodot-art-suggest
description: Phân tích context → tách scenes → gen art-suggest.md (index) + art-suggest-{scene}.md (per scene). Mỗi scene ghi rõ từng node: art gì, effect gì, nối vào code có sẵn ở đâu. Thường được gọi bởi agent zgodot:art.
user-invocable: false
---

# zgodot-art-suggest

Mục tiêu: với mỗi scene cần tạo, ghi rõ từng node — art asset, effect/animation, kết nối vào code logic có sẵn. Không viết lại logic — chỉ mô tả art layer ghép lên trên.

## Output files

```
specs/{feature}/art/
  art-suggest.md              ← index: scene list, build order, global notes
  art-suggest-{scene}.md      ← per scene: node table đầy đủ + animations + wiring
  art-suggest-assets.md       ← asset checklist tổng hợp từ tất cả scenes
```

## Bước 1 — Verify input

```
specs/{feature}/art/context.md     → phải có: GODOT_CODE_STRUCTURE, UI_ELEMENTS_ANALYSIS,
                                              COORDINATE_SYSTEM_ANCHORS, SCENE_HIERARCHY_CONTEXT,
                                              VISUAL_REFERENCE_SCREENSHOTS,
                                              CLARIFY — resolved (kể cả art_vision)
specs/{feature}/art/suggest-input.json
specs/{feature}/art/screenshots/   → ít nhất preview_static.png
docs/rubrics/art-*.md              → đọc TRƯỚC
docs/rules/art-conventions.md      → naming, R1/R2
```

Nếu `context.md` thiếu section CLARIFY hoặc còn blocker chưa giải quyết → dừng, báo orchestrator.  
Nếu thiếu `VISUAL_REFERENCE_SCREENSHOTS` → warn nhưng không dừng (explore có thể skip nếu Godot offline).

## Bước 2 — Scene decomposition (làm trước hết)

Áp R1/R2 từ `docs/rules/art-conventions.md` vào node list trong `UI_ELEMENTS_ANALYSIS`:

- **R1**: Node instantiate >1 lần → scene riêng
- **R2**: Node có script riêng đã tồn tại → scene riêng
- Còn lại → flat trong main scene

Kiểm tra `client/ui/common/` — component đã có thì dùng lại, không tạo mới.

Kết quả: danh sách scenes theo thứ tự build (leaf trước, main scene sau).

Ví dụ:
```
1. item_card.tscn     ← R1: instantiate nhiều lần trong grid
2. panel_header.tscn  ← R2: có panel_header.gd đã tồn tại
3. inventory.tscn     ← main scene, instantiate 1 + 2
```

## Bước 3 — Spawn subagents theo scene

Với mỗi scene, spawn 1 subagent với scope hẹp:

```
Đọc skills/zgodot-art-scene-designer/SKILL.md

Scene: {scene_name}.tscn
Lý do tồn tại: {R1/R2/main scene}
Script đã có: {path hoặc "không có"}

Context đính kèm:
- Nodes thuộc scene này (từ UI_ELEMENTS_ANALYSIS):
  [list nodes]
- COORDINATE_SYSTEM_ANCHORS (từ context.md)
- GODOT_CODE_STRUCTURE (từ context.md) — để biết signals/methods có sẵn
- docs/rules/art-conventions.md
- Art vision: {art_vision từ CLARIFY — resolved}

Visual reference (đọc ảnh để thấy layout thực tế trước khi suggest):
  [list paths từ VISUAL_REFERENCE_SCREENSHOTS — mỗi path trên 1 dòng]
  Ví dụ:
    specs/{feature}/art/screenshots/preview_static.png     ← layout tổng thể
    specs/{feature}/art/screenshots/preview_state_loading.png
    specs/{feature}/art/screenshots/preview_state_idle.png

Yêu cầu: gen art-suggest-{scene}.md theo format trong SKILL.md
```

Scenes không phụ thuộc nhau → spawn song song. Main scene spawn sau khi leaf scenes xong (vì cần biết sub-scene interface).

## Bước 4 — Assemble art-suggest.md (index)

```markdown
# {Feature} — Art Suggest Index

## Scene list (build order: leaf → root)

| # | File | Lý do | Script có sẵn |
|---|------|-------|--------------|
| 1 | item_card.tscn | R1 — instantiate trong grid | item_card.gd |
| 2 | panel_header.tscn | R2 — script riêng | panel_header.gd |
| 3 | inventory.tscn | main scene | inventory.gd |

## OPTIMIZATION_TIPS tổng hợp

(từ các subagent — chỉ giữ 🔴 HIGH và 🟡 MED)

| Flag | Scene | Node | Vấn đề | Gợi ý fix |
|------|-------|------|--------|----------|
| 🔴 HIGH | inventory.tscn | ItemGrid | >50 items không pool | VirtualList hoặc pool |

## VISUAL_STATES_MATRIX (cross-scene)

| State | inventory.tscn | item_card.tscn | panel_header.tscn |
|-------|---------------|---------------|------------------|
| IDLE | Spinner❌ ItemGrid✅ | CardBg normal | BtnClose✅ |
| LOADING | Spinner✅ ItemGrid❌ | — | BtnClose✅ |
| EMPTY | EmptyState✅ | — | BtnClose✅ |
| ERROR | ErrorLabel✅ | — | BtnClose✅ |
```

## Bước 5 — Assemble art-suggest-assets.md

Gộp toàn bộ assets từ mọi scene, dedup, sort theo scene:

```markdown
# {Feature} — Asset Checklist

| Scene | Node | File | Convention name | States | NinePatch margins | Status |
|-------|------|------|----------------|--------|------------------|--------|
| inventory.tscn | BgDim | — | — (ColorRect) | — | — | — |
| inventory.tscn | PanelBody | panel_body.png | panel_inventory_body.png | — | T20 R20 B20 L20 | [ ] |
| item_card.tscn | CardBg | item_card_bg.png | item_card_bg.png | normal/selected | T12 R12 B12 L12 | [ ] |
| panel_header.tscn | BtnClose | btn_close_*.png | btn_close_*.png | normal/hover/pressed | — | [ ] |
```

## Format art-suggest-{scene}.md (do subagent gen)

Mỗi file scene theo format:

```markdown
# {Scene} — Art Suggest

Scene file: client/modules/{feature}/{scene}.tscn
Script: client/modules/{feature}/{scene}.gd  (đã có / chưa có)
Lý do: {R1/R2/main — giải thích ngắn}

## Node table

| Node | Type | Parent | Anchor | Size | Art asset | NinePatch margins | Visible khi |
|------|------|--------|--------|------|-----------|------------------|-------------|
| Root | Control | — | full rect | — | — | — | always |
| CardBg | NinePatchRect | Root | full rect | 370×370 | item_card_bg.png | T12 R12 B12 L12 | always |
| Thumbnail | TextureRect | Root | center | 120×120 | dynamic (item.icon_path) | — | always |
| SelectBorder | NinePatchRect | Root | full rect | 370×370 | item_select_border.png | T4 R4 B4 L4 | item.selected == true |

## Effects & Animations

| Node | Trigger | Effect | Keyframes | Easing |
|------|---------|--------|-----------|--------|
| SelectBorder | item tap | scale flash | scale 1.0→1.05→1.0 / 0.15s | TRANS_QUAD EASE_OUT |
| CardBg | item tap | color tint | modulate #FFFFFF→#DDDDFF→#FFFFFF / 0.15s | TRANS_SINE EASE_OUT |

## Wiring vào code có sẵn

| Signal / Method | Tồn tại ở | Art response |
|----------------|-----------|-------------|
| item_selected(id) | item_card.gd emit | SelectBorder visible = true, play select flash |
| set_item(data: ItemData) | item_card.gd public method | Thumbnail.texture = data.icon, NameLabel.text = data.name |
| _on_item_pressed() | item_card.gd handler | call set_selected(true) → art update |

## OPTIMIZATION_TIPS (scope scene này)

| Flag | Node | Vấn đề | Gợi ý |
|------|------|--------|-------|
| 🟡 MED | Thumbnail | Load texture runtime mỗi item | Preload hoặc dùng cache |
```

## Bước 6 — Verify

- Mọi node trong `UI_ELEMENTS_ANALYSIS` đã được assign vào đúng scene chưa?
- Mọi signal trong `GODOT_CODE_STRUCTURE` đã có art response chưa?
- Mọi state trong `VISUAL_STATES_MATRIX` đã có node cover chưa?
- Asset nào chưa rõ convention name → đánh dấu `⚠️`

Cập nhật checklist: `art.spec: done`

Báo về orchestrator: `"art-suggest done → sẵn sàng chạy art-confirm"`
