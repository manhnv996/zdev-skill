---
name: zgodot-art-importer
description: Import raw metadata.jsonl + sprites/ → previews/{feature}/metadata.jsonl + renamed flat textures. Asks user for metadata_path and sprites_dir; uses {feature} from caller context (or asks if missing). Run before zgodot-art-preview. Orchestrated by zgodot-art in phase 1 (step 00-prereq).
phase: art
trigger: Tự động được gọi bởi zgodot-art khi previews/{feature}/metadata.jsonl chưa tồn tại (step 00-prereq)
user-invocable: false
---

# zgodot-art-importer

Mục tiêu: flatten + rename 1 bộ `metadata.jsonl` + `sprites/` (do user cung cấp) thành `previews/{feature}/` sẵn sàng cho `zgodot-art-preview`.

Pipeline:

```
metadata.jsonl + sprites/ (user-provided)
    → [Claude propose renames]
    → [user confirm]
    → flat previews/{feature}/metadata.jsonl + *.png
```

---

## Step 0 — Preflight

### 0a. Hỏi inputs

**`metadata_path`** — ALWAYS ask nếu chưa cung cấp:
> "Path đến file `metadata.jsonl` raw (absolute path):"

Validate:
- File tồn tại (`ls "$metadata_path"`)
- Kết thúc bằng `.jsonl` (case-insensitive)
- Non-empty
- Line đầu parse được thành JSON và có `"type":"document"`
- Nếu fail → báo lỗi cụ thể, ask lại

**`sprites_dir`** — ALWAYS ask nếu chưa cung cấp:
> "Path đến folder chứa sprites `.png` raw (absolute path):"

Validate:
- Folder tồn tại
- Có ≥ 1 file `.png`
- Với mỗi record trong `metadata.jsonl` có field `png` → file tương ứng trong `sprites_dir` phải tồn tại (nếu không → input inconsistent, báo rõ file nào thiếu rồi dừng)
- Nếu fail → báo lỗi cụ thể, ask lại

**`{feature}`** — lấy từ caller context (orchestrator / slash command arg). CHỈ hỏi nếu chưa có:
> "Feature id (kebab-case, ví dụ `login`):"

Validate: match regex `^[a-z0-9-]+$`. Nếu fail → ask lại.

### 0b. Kiểm tra clobber
Nếu `previews/{feature}/` đã tồn tại và có file:
> "`previews/{feature}/` đã có sẵn. (O) overwrite / (S) skip / (A) abort?"

- `A` → dừng.
- `S` → dừng, báo "Đã bỏ qua import, `previews/{feature}/` giữ nguyên."
- `O` → xoá sạch `previews/{feature}/*` trước khi bắt đầu (giữ lại folder).

---

## Step 1 — Propose renames

### 1a. Load context

Read:
- `metadata_path` → list records
- `sprites_dir` → list files
- `docs/rules/art-conventions.md` → naming rules (authoritative)

### 1b. Build rename proposal

Cho mỗi record trong JSONL (bỏ qua line đầu `type:document`), Claude tự quyết định:

- `new_filename` (nếu record có `png`):
  - Phải match `^[a-z0-9_]+\.png$`
  - Tuân theo pattern của `art-conventions.md`:
    - Background → `bg_{name}.png`
    - Button → `btn_{name}_{state}.png` (state ∈ `normal|hover|pressed|disabled`)
    - Icon → `icon_{name}.png`
    - Panel → `panel_{name}.png`
    - Sprite2D / TextureRect → `{name}.png`
  - Không dùng raw name trực tiếp nếu có space/uppercase/non-ASCII.
- `new_node_name` (luôn luôn):
  - Phải match `^[A-Za-z0-9]+$` (PascalCase)
  - Thường là PascalCase của `new_filename` trừ `.png`.

**Node types không có PNG** (bỏ qua cột filename): `Node2D`, `Control`, `Label`.

**Node types có PNG** (cần đề xuất filename): `Sprite2D`, `TextureRect`, `Button`, `ColorRect`.

### 1c. Show rename table

Trình bày cho user như bảng Markdown 1 lần duy nhất:

```markdown
| id | raw name | nodeType | → filename | → node name |
|----|---------|----------|-----------|-------------|
| 1  | Root Group | Control | *(no png)* | RootGroup |
| 12 | Background 1 | Sprite2D | bg_main.png | BgMain |
| 17 | Close Button hover | Button | btn_close_hover.png | BtnCloseHover |
| 19 | Coin Icon pinned | TextureRect | coin_icon.png | CoinIcon |
| 21 | Welcome Title | Label | *(no png)* | TitleLabel |
```

Kèm prompt:
> "Confirm (Y) / edit rows / reject (N to revise):"

### 1d. Handle response

- **Y / ok / confirm** → Step 2.
- **Edit** (user chỉ ra 1 vài row cần sửa) → apply các edit, show lại table, xác nhận.
- **N / reject** → Claude revise toàn bộ proposal (với feedback nếu user cho), show lại.
- Giới hạn: nếu user reject > 3 lần → dừng, báo "Không hội tụ — fix layer names ở source rồi re-run."

### 1e. Guardrails (mechanical, sau khi user confirm)

Apply tự động:
1. **Slugify**: với bất kỳ `new_filename` nào có khoảng trắng hoặc uppercase lọt qua → `.toLowerCase().replace(/\s+/g, "_").replace(/[^a-z0-9_.]/g, "")`.
2. **Collision check**: nếu 2 records → cùng `new_filename` → Claude revise 1 lần với hậu tố `_2`, `_inner`, v.v. Nếu vẫn collide → **dừng**, show rows lỗi.
3. **Empty fallback**: nếu `new_filename` rỗng → `layer_{id}.png`, ghi warning vào import-report.

---

## Step 2 — Apply và finalize

### 2a. Copy PNG files

Cho mỗi record có `png` và `new_filename`:
```bash
cp "$sprites_dir/$old_filename" "previews/{feature}/$new_filename"
```

Dùng `cp` (không `mv`) để giữ nguyên nguồn của user.

### 2b. Rewrite JSONL

Load records từ `metadata_path`, replace:
- `name` field → `new_node_name`
- `png` field → `new_filename` (không còn prefix `sprites/`)

Giữ nguyên tất cả các field khác (`nodeType`, `bounds`, `anchor`, `text`, `effects`, `groupMode`, v.v.) — đặc biệt `anchor` (dùng cho pinned nodes và Control roots) phải được preserve để `tscn-builder-v2` emit layout_mode + anchor properties đúng.

Ghi ra `previews/{feature}/metadata.jsonl`.

### 2c. Sanity check

- Mọi `png` field trong `previews/{feature}/metadata.jsonl` phải tương ứng với 1 file thật trong `previews/{feature}/`.
- Không còn file nào trong `previews/{feature}/` mà không được refer tới (trừ `metadata.jsonl` và `import-report.md`).

Nếu fail → rollback: xoá mọi file vừa ghi vào `previews/{feature}/`, giữ nguyên source của user, báo lỗi cụ thể.

---

## Step 3 — Report

Ghi `previews/{feature}/import-report.md`:

```markdown
# {Feature} — Art Import Report

- Source metadata: `<metadata_path>`
- Source sprites:  `<sprites_dir>`
- Feature: `{feature}`
- Imported: YYYY-MM-DD HH:MM (local time)
- Layers: N (số dòng JSONL, không tính document header)
- Sprites: M (số record có field `png`)
- Warnings: (none) hoặc liệt kê

## Rename table

| id | raw name | → filename | → node name |
|----|---------|-----------|-------------|
| ... | ... | ... | ... |
```

Báo về caller (1 dòng):
> "zgodot-art-importer done → previews/{feature}/ ready for zgodot-art-preview (N layers, M sprites)"

---

## Stop conditions

| Tình huống | Hành động |
|-----------|-----------|
| `metadata_path` không tồn tại / không đọc được | Dừng, báo path đã check |
| `metadata.jsonl` rỗng hoặc thiếu document header | Dừng, báo input invalid |
| `sprites_dir` không tồn tại / không có `.png` | Dừng, báo path đã check |
| Record có `png` nhưng file thiếu trong `sprites_dir` | Dừng, liệt kê file thiếu |
| `{feature}` không phải kebab-case | Dừng, ask lại |
| Rename collision sau 1 lần revise | Dừng, show rows lỗi |
| User reject > 3 lần | Dừng, gợi ý fix layer names ở source |
| Disk write fail giữa chừng | Rollback (xoá file đã ghi vào `previews/{feature}/`), báo lỗi |
| `previews/{feature}/` đã có file (với confirm = A) | Dừng |

---

## Ghi chú
- Skill này CHỈ tạo `previews/{feature}/`. Không copy sang `client/assets/{feature}/` — đó là việc của `zgodot-art-preview`.
- `art-conventions.md` là read-only. Thay đổi conventions → sửa file đó trước, không sửa skill này.
- Source của user (`metadata_path`, `sprites_dir`) được giữ nguyên (skill dùng `cp`, không `mv`).
