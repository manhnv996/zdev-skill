# Ví dụ: specs/inventory/art/context.md

> File này là ví dụ thực tế của `context.md` sau khi `zgodot-art-explore` hoàn thành
> và `zgodot-art-clarify` đã điền đầy đủ câu trả lời.
> Feature mẫu: `inventory` (màn hình quản lý vật phẩm dạng popup).

---

## COORDINATE_SYSTEM_ANCHORS

- Screen target: 1080×1920 (portrait, mobile)
- Layout type: popup overlay — chiếm 80% màn hình, có dim background
- Safe area: offset top 88px (notch trên iPhone 14), bottom 34px (home bar)

| Node | Anchor preset | Pivot | Custom size | Ghi chú |
|------|-------------|-------|------------|---------|
| Inventory | full rect | — | — | Root Control, script inventory.gd |
| BgDim | full rect | — | — | ColorRect #00000088, z_index=0 |
| PanelBody | center | 0.5, 0.5 | 860×1400 | NinePatchRect, z_index=1 |
| PanelHeader | top | 0.5, 0 | 860×100 | sub-scene panel_header.tscn |
| TitleLabel | top-left | 0, 0 | 600×60 | relative to PanelHeader |
| BtnClose | top-right | 1, 0 | 64×64 | relative to PanelHeader, touch target 64×64 |
| Body | top | 0.5, 0 | 780×1180 | VBoxContainer, bên dưới PanelHeader |
| ItemGrid | top | 0.5, 0 | 780×1100 | GridContainer 2 cột, scrollable |
| ItemCard | — | 0.5, 0.5 | 370×370 | sub-scene item_card.tscn × N |
| Spinner | center | 0.5, 0.5 | 80×80 | AnimatedSprite2D, z_index=2 |
| EmptyState | center | 0.5, 0.5 | 400×300 | VBoxContainer |
| ErrorLabel | center | 0.5, 0.5 | 700×60 | Label, z_index=2 |

---

## SCENE_HIERARCHY_CONTEXT

- Scene này là: **popup overlay**
- Opened by: `HUD.gd` gọi `GameService.open_inventory()` → instance và add_child vào HUD layer
- Opens child scenes: không mở thêm scene con (ItemCard instance inline trong ItemGrid)
- z-index so với game: above HUD overlay (z=100), below system alert dialogs (z=200)
- Input blocking: BgDim chắn input xuống game world khi panel mở
- Multi-scene: **yes**
  - Sub-scenes cần tạo riêng:
    - `client/modules/inventory/item_card.tscn` — R1: instantiate nhiều lần trong ItemGrid (mỗi item là 1 instance)
    - `client/modules/inventory/panel_header.tscn` — R2: có `panel_header.gd` riêng, handle BtnClose logic

---

## UI_ELEMENTS_ANALYSIS

| Element | Godot Node type | Vị trí tương đối | States | Asset dự kiến |
|---------|----------------|-----------------|--------|--------------|
| Background dim | ColorRect | fullscreen z=0 | — | không cần texture, color #00000088 |
| Panel body | NinePatchRect | center 860×1400 z=1 | — | panel_inventory_body.png (margins: T20 R20 B20 L20) |
| Close button | TextureButton | top-right PanelHeader, 64×64 | normal / hover / pressed | btn_close_normal.png, btn_close_hover.png, btn_close_pressed.png |
| Title label | Label | top-left PanelHeader | — | text "Túi Đồ", fontSize=28, color=#FFFFFF |
| Item grid | GridContainer | body, 2 columns | — | không có texture riêng |
| Item card bg | NinePatchRect | trong ItemCard sub-scene | normal / selected | item_card_bg.png (margins: T12 R12 B12 L12) |
| Item thumbnail | TextureRect | 120×120, top-center card | — | (dynamic, load theo item_id) |
| Item name | Label | dưới thumbnail | — | fontSize=16 |
| Item quantity | Label | bottom-right card | — | fontSize=14, color=#FFD700 |
| Select border | NinePatchRect | overlay toàn card | visible khi selected | item_select_border.png (margins: T4 R4 B4 L4) |
| Spinner | AnimatedSprite2D | center panel z=2 | visible khi LOADING | spinner.png (8 frames 80×80) |
| Empty icon | TextureRect | center EmptyState, 120×120 | — | icon_inventory_empty.png |
| Empty label | Label | dưới EmptyState icon | — | text "Chưa có vật phẩm", fontSize=20 |
| Error label | Label | center panel z=2 | visible khi ERROR, shake anim | fontSize=18, color=#FF4444 |

---

## CLARIFY

**Câu hỏi gửi user (2026-04-20):**

1. Scene `inventory` là popup overlay hay fullscreen? (Ảnh hưởng đến anchor của root node và BgDim)
2. `panel_body.png` dùng NinePatchRect — patch margins là bao nhiêu px (top/right/bottom/left)?
3. Item card có sub-scene riêng (`item_card.tscn`) hay flat inline trong main scene?
4. Có sub-scene `panel_header.tscn` riêng không, hay gộp header vào main scene?
5. Spinner: có spritesheet riêng không, hay dùng Tween rotate đơn giản?

**User trả lời:**

1. Popup overlay, chiếm khoảng 80% màn hình, có BgDim mờ phía sau
2. Patch margins: top=20, right=20, bottom=20, left=20 — đã đo từ file PSD
3. Sub-scene riêng `item_card.tscn` — ItemCard sẽ được dùng ở màn hình shop sau này
4. Sub-scene riêng `panel_header.tscn` — header có thể reuse ở shop và quest screen
5. Có spritesheet spinner 8 frames, file `spinner.png` đã có trong previews/inventory/

---

## CLARIFY defaults applied

- Animation feel tổng quát: TRANS_SINE EASE_OUT (user không specify thêm)
- Min touch target: 64×64px (BtnClose đã đủ), 80×80px (ItemCard — đảm bảo usability)
- Cooldown tap item: 0.3s (tránh spam select)
- Panel open duration: 0.25s (mobile standard)
- Panel close duration: 0.2s (nhanh hơn open, cảm giác responsive)
- Error shake: ±8px, 0.3s (đủ noticeable, không quá mạnh)
- Spinner rotation: 0.8s per revolution (loop, dùng AnimatedSprite2D vì có spritesheet)
