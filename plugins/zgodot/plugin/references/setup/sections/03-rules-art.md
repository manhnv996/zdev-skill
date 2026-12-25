# Section 03 — Art Conventions

## Detect hints

```
Glob client/assets/**/*   → folder structure, naming patterns
Glob res://**/*.png       → tìm trong .tscn files → infer naming prefix
Glob client/assets/**/*.atlas, *.atlasv2 → có dùng atlas không?
```

## Infer from code

- Folder structure → `assets/sprites/`, `assets/ui/`, `assets/shared/` — infer convention
- Naming prefix → `ic_`, `bg_`, `btn_`, `spr_` — infer từ existing files
- Atlas usage → tìm `.atlasv2` → infer sprite sheet convention

## Questions (chỉ hỏi những gì không infer được)

1. Prefix convention cho asset types? (icon: `ic_`, background: `bg_`, sprite: `spr_`...)
2. Mỗi feature có folder riêng hay tổ chức theo type? (`assets/lobby/` vs `assets/sprites/`)
3. Shared assets (dùng nhiều màn hình) để ở đâu?
4. Max texture size? (mobile: 2048, desktop: 4096?)

## Proposal template

Đề xuất ghi vào `docs/rules/art-conventions.md`:

```markdown
# Art Conventions

## Folder Structure

```
client/assets/
  shared/        ← assets dùng ở nhiều feature
  [feature]/     ← assets riêng của feature
    sprites/
    ui/
    audio/
```

## Naming

- Icon: `ic_{name}.png`
- Background: `bg_{name}.png`
- Button: `btn_{name}_{state}.png`  (state: normal/pressed/disabled)
- Sprite: `spr_{name}.png`
- Spritesheet: `sheet_{name}.png`

## Atlas

[dùng atlas / không dùng] — [lý do]

```
sheet_{feature}.png + sheet_{feature}.atlasv2
```

## Max texture size

[2048×2048 / 4096×4096]

## Ghi chú thêm
<!-- Art rules riêng, animation naming, v.v. -->
```

## Write target

`docs/rules/art-conventions.md` — tạo mới nếu chưa có
