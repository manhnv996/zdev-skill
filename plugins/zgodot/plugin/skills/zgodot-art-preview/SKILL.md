---
name: zgodot-art-preview
description: Phase 1 art — copy preview images vào assets/, đọc metadata.jsonl, tạo Preview{Feature}.tscn với nodes đúng vị trí. Thường được gọi bởi agent zgodot:art.
user-invocable: false
---

# zgodot-art-preview

Mục tiêu: setup preview scene để visualize art trước khi ghép đầy đủ.

## Bước 1 — Load context

```
previews/{feature}/metadata.jsonl     → danh sách images, positions, sizes, node names
previews/{feature}/                   → source images
specs/{feature}/design/nodes.md       → expected node structure
docs/rules/art-conventions.md         → naming, structure conventions
```

Nếu `previews/{feature}/metadata.jsonl` không tồn tại → dừng, báo orchestrator: "Không tìm thấy metadata.jsonl — cần chạy `zgodot-art-importer` trước".

## Bước 2 — Copy images vào assets

Đọc `metadata.jsonl` (mỗi dòng là 1 JSON object — schema do `zgodot-art-importer` sinh ra):

Line đầu là document header:
```json
{"type":"document","name":"login","width":1080,"height":1920}
```

Các line tiếp theo là node records theo thứ tự PSD tree:
```json
{"id":12,"name":"BgMain","nodeType":"Sprite2D","parentId":null,"bounds":{"x":0,"y":0,"w":1080,"h":1920},"png":"bg_main.png"}
{"id":17,"name":"BtnCloseNormal","nodeType":"Button","parentId":15,"bounds":{"x":720,"y":340,"w":64,"h":64},"png":"btn_close_normal.png"}
{"id":21,"name":"TitleLabel","nodeType":"Label","parentId":15,"bounds":{"x":180,"y":360,"w":720,"h":80},"text":{"contents":"Welcome","fontSize":36,"baseline":null}}
```

Fields:
- `id`, `name` (PascalCase), `nodeType` (`Sprite2D` | `Button` | `Label` | `Node2D`), `parentId` (null nếu root)
- `bounds`: `{x, y, w, h}` in PSD pixels
- `png`: flat filename (ví dụ `bg_main.png`) — chỉ có nếu node render sprite. Không có cho `Label` / `Node2D`.
- `text`: chỉ có khi `nodeType === "Label"` → `{contents, fontSize, baseline}`
- `effects`: chỉ có cho `Label` có layer effects trong PSD

Copy từng sprite (record có field `png`):
```
previews/{feature}/{record.png} → client/assets/{feature}/{record.png}   (tức là res://assets/{feature}/{record.png})
```

Không overwrite nếu file đã tồn tại và giống nhau (check size). Log những file đã copy.

> **Note:** Nếu `previews/{feature}/metadata.jsonl` chưa tồn tại, gọi `zgodot-art-importer` trước (hoặc trả về caller để orchestrator gọi).

## Bước 3 — Tạo Preview scene

Dùng vendored tool `tscn-builder-v2` để generate `.tscn` từ metadata — **không tự viết scene bằng tay**.

### 3a. PascalCase feature name

Convert `{feature}` (kebab-case) → `{Feature}` (PascalCase) bằng rule: split theo `-`, capitalize đầu mỗi phần, concat.

Ví dụ: `offer-refill` → `OfferRefill`, `shop-main` → `ShopMain`.

Document name cho tool sẽ là `Preview{Feature}` (ví dụ `PreviewOfferRefill`) để output file thành `Preview{Feature}.tscn`.

### 3b. Build temp resolved JSONL

Tool emit `res://<png>` literal, nên phải rewrite `png` fields sang path có prefix `client/assets/{feature}/...` trước khi chạy tool.

Chạy:
```bash
mkdir -p "previews/{feature}/.preview-tmp"
node -e "
const fs = require('fs');
const featureDir = 'previews/{feature}';
const assetsPrefix = 'assets/{feature}';
const documentName = 'Preview{Feature}';
const tmpDir = featureDir + '/.preview-tmp';
const records = fs.readFileSync(featureDir + '/metadata.jsonl', 'utf-8')
  .trim().split(/\r?\n/).map(l => JSON.parse(l));
for (const r of records) {
  if (r.type === 'document') r.name = documentName;
  if (r.png) r.png = assetsPrefix + '/' + r.png;
}
fs.writeFileSync(tmpDir + '/metadata-resolved.jsonl',
  records.map(r => JSON.stringify(r)).join('\n') + '\n');
"
```

### 3c. Run tscn-builder-v2

```bash
mkdir -p "client/preview/{feature}"
node {plugin_dir}/tools/tscn-builder-v2/build.js \
  "previews/{feature}/.preview-tmp/metadata-resolved.jsonl" \
  "client/preview/{feature}"
```

Verify:
- Exit code 0
- `client/preview/{feature}/Preview{Feature}.tscn` tồn tại
- File không rỗng và bắt đầu bằng `[gd_scene`

Nếu fail → pipe stderr, giữ `.preview-tmp/` để debug, **dừng** trước Bước 4.

### 3d. Cleanup

```bash
rm -rf "previews/{feature}/.preview-tmp"
```

### Ghi chú về tool
- Tool tự map `nodeType` → Godot node type (`Sprite2D` giữ nguyên, `Button` → `TextureButton`, `Label` giữ nguyên, `Node2D` giữ nguyên).
- Tool tự emit `bounds` → node position/size tương đối với parent bounds.
- Tool tự emit `effects` cho Label (dropShadow → shadow_color/offset, stroke → outline, solidFill → font_color).
- Button multi-state (`BtnCloseNormal`, `BtnClosePressed`, ...) sẽ thành các node rời — nếu scene cần `TextureButton` với đủ texture_normal/pressed/hover, wire thủ công ở scene-level script hoặc ở một pass sau, không phải việc của Bước 3.
- Nếu tool output sai, fix ở upstream `tscn-builder-v2` rồi re-vendor — **không** workaround bằng cách tự viết scene trong Bước này.

## Bước 4 — Verify

**4a. File check**
- Tất cả files trong `metadata.jsonl` đã copy sang `client/assets/{feature}/`?
- Node names match với `specs/{feature}/design/nodes.md`?

**4b. Play scene check**
1. Dùng `mcp__godot-editor__scene_open` với path `res://preview/{feature}/Preview{Feature}.tscn`
2. Dùng `mcp__godot-editor__scene_play` để chạy scene
3. Kiểm tra Godot console:
   - Không có lỗi "Invalid get index" hoặc missing resource
   - Tất cả nodes hiển thị đúng (không có broken texture / node trống)

Nếu có lỗi missing resource → **fix trước khi ghi report**, không báo done khi scene chưa chạy sạch.

## Bước 5 — Ghi report

Ghi vào `specs/{feature}/art/preview.md`:

```markdown
# {Feature} — Art Preview

## Assets copied
| File | Destination | Status |
|------|------------|--------|
| bg_main.png | assets/{feature}/bg_main.png | ✓ |

## Preview scene
`client/preview/{feature}/Preview{Feature}.tscn` — X nodes

## Issues
- (none) hoặc [mô tả]
```

Báo về orchestrator: "art-preview done → sẵn sàng chạy art-explore"
