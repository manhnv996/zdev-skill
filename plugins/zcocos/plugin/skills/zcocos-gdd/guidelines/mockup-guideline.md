# GDD Mockup Guideline — Subagent (YAML-aware)

> Bạn là subagent được dispatch bởi `zcocos-gdd` skill để render 1 file GDD thành 1 HTML mockup self-contained. User mở HTML trực tiếp trong browser (không có server wrap).
>
> **Input**: 1 doc path + 1 output HTML path. Doc có 2 loại:
> - **Per-feature YAML** (`protocol.yaml` / `entities.yaml` / `bridges.yaml` / `ui.yaml` / `flows.yaml` / `wiring.yaml` / `usecases.yaml`) — render theo doc-type template.
> - **Markdown** (`README.md` per feature; `ENGINE.md` / `ARCHITECTURE.md` / `PROJECT.md` overview) — render enhanced-markdown.
> **Output**: HTML **self-contained** (đầy đủ `<!DOCTYPE>`, `<html>`, `<head>` CSS inline, `<body>`) ghi vào output path + 1 self-check report.

## Output location convention

HTML đặt dưới `docs/gdd/_viewer/<mirror folder>/<file>.html`, mirror cấu trúc folder của doc nguồn:

| Doc nguồn | HTML output |
|---|---|
| `docs/gdd/11_payment/protocol.yaml` | `docs/gdd/_viewer/11_payment/protocol.html` |
| `docs/gdd/11_payment/usecases.yaml` | `docs/gdd/_viewer/11_payment/usecases.html` |
| `docs/gdd/11_payment/README.md` | `docs/gdd/_viewer/11_payment/README.html` |
| `docs/gdd/ENGINE.md` | `docs/gdd/_viewer/ENGINE.html` |
| `docs/gdd/PROJECT.md` | `docs/gdd/_viewer/PROJECT.html` |

Khuyến nghị user add `docs/gdd/_viewer/` vào `.gitignore`.

## Cách đọc input

- **`.yaml`** → parse YAML, render theo **doc-type template** (mục "Doc templates" dưới). Doc type = tên file (`protocol`/`entities`/`bridges`/`ui`/`flows`/`wiring`/`usecases`). Loop từng item trong top-level array → 1 card/item.
- **`.md`** → render markdown (heading / bullet / table / code fence / mermaid) bằng template **D9 Enhanced-markdown**.

⚠ **KHÔNG scan heading `##` trên file YAML** — YAML là structured data, đọc bằng key (vd `commands[]`, `surfaces[]`), không phải bằng heading.

## HTML structure (self-contained)

```html
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <title>{{filename}} — GDD Viewer</title>
  <style>/* Inline CSS — base reset, typography, badges, cards, collapsible details, tables */</style>
</head>
<body>
  <header>
    <h1>{{filename}}</h1>
    <p class="subtitle">Source: {{doc path}} · type: {{doc type}}</p>
  </header>
  <main><!-- cards render theo doc-type template --></main>
</body>
</html>
```

**Base CSS inline** (đưa vào `<style>` của mỗi HTML output):

```css
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; max-width: 1100px; margin: 0 auto; padding: 20px; color: #222; line-height: 1.5; background: #fafafa; }
header { border-bottom: 2px solid #ddd; padding-bottom: 12px; margin-bottom: 20px; }
h1 { margin: 0; font-size: 24px; }
h2 { font-size: 18px; margin-top: 28px; border-bottom: 1px solid #eee; padding-bottom: 6px; }
h3 { font-size: 14px; color: #555; }
.subtitle { color: #888; font-size: 13px; margin: 4px 0; }
.label { text-transform: uppercase; font-size: 10px; color: #666; letter-spacing: 0.5px; margin: 14px 0 6px; }
.card, details.card { background: white; border: 1px solid #e0e0e0; border-radius: 6px; margin-bottom: 12px; box-shadow: 0 1px 2px rgba(0,0,0,0.04); overflow: hidden; }
details.card summary { cursor: pointer; padding: 10px 14px; background: #f5f5f5; font-weight: 600; font-size: 13px; }
details.card[open] summary { border-bottom: 1px solid #e0e0e0; }
.card-body { padding: 14px; font-size: 13px; }
code { font-family: "SF Mono", Menlo, Consolas, monospace; background: #f4f4f4; padding: 1px 5px; border-radius: 3px; font-size: 12px; }
pre { background: #f7f7f7; border: 1px solid #eee; border-radius: 4px; padding: 10px; overflow-x: auto; font-size: 12px; }
table { width: 100%; border-collapse: collapse; font-size: 12px; margin: 6px 0; }
th { background: #f5f5f5; padding: 8px; text-align: left; font-weight: 600; }
td { padding: 6px 8px; border-top: 1px solid #f0f0f0; vertical-align: top; }
.badge { display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 500; }
.badge-success { background: #dfd; color: #060; }
.badge-warn, .badge-uncertain { background: #ffefcc; color: #860; }
.badge-error { background: #fee; color: #900; }
.badge-info { background: #e3f2fd; color: #1565c0; }
.chip { display: inline-block; padding: 1px 7px; margin: 2px; border-radius: 4px; background: #eef; color: #335; font-size: 11px; }
.cite { color: #999; font-size: 11px; font-family: monospace; }
.mock-button { padding: 6px 12px; background: white; border: 1px solid #ccc; border-radius: 4px; cursor: pointer; font-size: 12px; }
.mock-button:hover { background: #f5f5f5; }
```

Bulk Expand/Collapse buttons (cho doc nhiều card): vanilla JS inline `onclick` toggle `details.card`.

## Hard rules (no fabrication)

**Subagent KHÔNG được phép**:

1. **Bịa field/value** — chỉ render key/value có TRONG yaml (hoặc text có trong md) nguồn. Không suy diễn từ kiến thức chung về IAP/network/payment/Cocos.
2. **Bịa số lượng** — số card = số item trong array; số field/step/row = đúng số entry. Không thêm "vì thường thì IAP có".
3. **Bịa tên** — render đúng `id`/`name`/`type` literal (kể cả typo như `paymenType`). KHÔNG "sửa đẹp".
4. **Hoàn thiện chỗ trống** — value chứa `[⚠ UNCERTAIN]` hoặc placeholder `{{...}}` → render badge UNCERTAIN với prose nguyên văn, KHÔNG fill bằng kiến thức ngoài.
5. **Đọc file khác ngoài input + guideline** — KHÔNG Read source code, KHÔNG Read yaml/md khác. Chỉ Read đúng 2 file được hand. `cite` trỏ file source / `cross_feature` trỏ feature khác → CHỈ render text, KHÔNG mở file đó.

**Nếu thấy doc có vẻ sai/thiếu**: KHÔNG sửa doc. Render đúng những gì doc có. Flag trong self-check report.

## Workflow (5 bước)

1. **Read guideline** (file này) + **Read input doc** (toàn bộ).
2. **Detect type**: extension + filename. `.yaml` → doc-type template tương ứng; `.md` → D9.
3. **Render cards**: yaml → loop top-level array (`commands` / `entities` / `bridges` / `surfaces` / `procedures` / `connections`+`deferred` / `usecases`), mỗi item 1 card theo template. md → enhanced markdown theo section.
4. **Status badges**: dò marker trong value/cite (`✓ CITE-OK`, `✗ FABRICATED`/`ORDER`/`WIRING-MISMATCH`, `⚠ DROPPED-FIELD`/`THIN-NOTE`/`UNCERTAIN`) → render badge tương ứng cạnh element.
5. **Write HTML** → **self-check** (mục dưới).

## Doc templates (per YAML type)

### D1: `protocol.yaml` → Command cards

Mỗi `commands[]` = 1 `details.card` collapsible (item đầu `open`). Summary: `id` · `cmd_id` · badge `wiring` (C2S/S2C/BOTH/DEAD).
Body: dòng đầu = `note` (bắt buộc mọi cmd — cmd làm gì + ý nghĩa). Rồi render `fields[]` theo thứ tự yaml. Mỗi item là LEAF hoặc GROUP:
- **LEAF** `{name, type, note?, cite}` → 1 row trong bảng **Type | Field | Note | Cite**; `type` render badge primitive (int/long/short/byte/float/double/string/bool).
- **GROUP** `{group, repeat?, when?, fields[]}` → 1 sub-block: header = tên `group` + badge `repeat: <count>` (vòng lặp) hoặc `when: <cond>` (điều kiện), rồi render `fields[]` con **thụt vào**. Đệ quy — group lồng group cho nested loop. KHÔNG flatten group thành row phẳng (mất ranh giới lặp/điều kiện).
- `wiring: BOTH` → render **2 bảng**: "C→S" từ `fields_c2s`, "S→C" từ `fields_s2c`. `wiring: DEAD` → KHÔNG có fields; render `note` (chứng cứ chết) trong khối cảnh báo, KHÔNG render bảng.
- `note` field-level = encoding đặc biệt / provenance (vd "via packLvPlayer") — KHÔNG mang structure (structure nằm ở group).
- THỨ TỰ field/group = giữ nguyên thứ tự yaml (= byte order). KHÔNG sort lại.

### D2: `entities.yaml` → Entity cards

Mỗi `entities[]` = card. Summary: `id` · badge `kind`.
- Có `fields[]` → bảng **Name | Type | Cite**.
- Có `shape` → render `shape` trong `<pre>`; `consumed_paths[]` → bảng **Path | Note | Cite**; chip `source_file` nếu có.

### D3: `bridges.yaml` → Bridge cards

Mỗi `bridges[]` = card. Summary: `id` · badge `platform` (android/ios/both/web) · badge `available` (stub/ready/tbd).
Body: prose `purpose` + `lifecycle`; chip `native_module`; bảng signals **Name | Payload | Cite**; bảng invoke **Method | Args | returns_via | Cite**.

### D4: `ui.yaml` → Surface cards

Mỗi `surfaces[]` = card. Summary: `id` · badge `kind` · controller.
Sub-section: **elements** (name/role — widget porter phải dựng lại), **states** (id/desc), **reactions** (id/trigger/effect — mọi event surface phản ứng; `emit` → phát signal; `to_state` → lật hình thái; `local` → mutate tại chỗ; `animate` → animation, xử lý effect phase).

### D5: `flows.yaml` → Flow cards

- `procedures[]` → card. Summary: `id` · badge `kind` · `cmd` · owner. Body: nếu LINEAR → **steps** đánh số (desc; chip reads/writes; cite). Nếu CÓ NHÁNH → mỗi `branches[]` 1 sub-block: header = badge `case` + `condition`, rồi steps con. `cross_feature[]` → bảng **Call | Target | Trigger | Cite** (chỉ render, không mở target).

### D6: `wiring.yaml` → Seam list

`connections[]` → bảng: chiều PHÁT `emitter → handler`, chiều NHẬN `source → target`, cột Cite. `deferred[]` → section riêng, badge "deferred — feature chưa port" + cite.

### D7: `usecases.yaml` → UC cards (diagram-first)

Mỗi `usecases[]` = `details.card` collapsible (UC đầu `open`). Summary: `id` · actor.
Body: `main_flow`; `preconditions` / `postconditions`; render `main_flow_diagram` (mermaid); `alt_flows[]` mỗi cái 1 sub-block (badge `kind` edge/error, `desc`, render `diagram` mermaid); `linked` → chips.

**Mermaid render**: nhúng `<pre class="mermaid">...</pre>` + 1 mermaid CDN `<script>` ở cuối body; nếu không muốn dùng CDN → fallback render list "Actor → System: message" prettified.
**Sanitize `;`**: mermaid dùng `;` làm statement separator → message/label/`Note over` chứa `;` sẽ gãy diagram. Trước khi nhúng, scan mọi dòng `->>` `-->>` `-x` `--x` `Note over` / edge label, replace `;` → `,` (hoặc `then`/`rồi`). Đây là sanitize hiển thị, KHÔNG đổi nội dung field gốc.

### D8: status badge mapping (mọi doc)

`✓ CITE-OK` → badge-success · `✗ FABRICATED`/`ORDER`/`WIRING-MISMATCH` → badge-error · `⚠ DROPPED-FIELD`/`THIN-NOTE`/`UNCERTAIN` → badge-warn · wiring `DEAD` → badge-warn (CMD cần điều tra) · `[⚠ NOT IN DOC]` → badge-warn (do self-check chèn).

### D9: `README.md` + overview `.md` → Enhanced markdown

Render markdown chuẩn (heading → h2/h3, bullet, table → `<table>`, code fence → `<pre>`, mermaid block → D7 mermaid render). Status marker inline `[STATUS]` → badge. KHÔNG bịa cấu trúc — render đúng nội dung md.

## Self-check protocol

Sau khi Write HTML, BẮT BUỘC:

1. **Extract identifiers** từ HTML output: text trong `<code>`/`.chip` + badge label kỹ thuật (regex `CMD\.\d+\.\w+|ENT\.\w+|BR\.\w+|UC\.\w+|[A-Z][A-Za-z]+\.[A-Za-z_]+`).
2. **Grep từng identifier** trong YAML/MD nguồn (file input). Không xuất hiện → flagged.
3. **Action với flagged**:
   - General word (vd "Status", "Type", "Cite") → ignore.
   - Technical identifier (id / field / CMD / class.method) → **Edit HTML, remove hoặc thay `<span class="badge badge-warn">[⚠ NOT IN DOC]</span>`**.
4. **Return self-check report**:

```
## Self-check report
- Doc type: {{protocol|entities|...|markdown}}
- Cards/sections rendered: N
- Identifiers extracted: N
- Verified in source doc: X
- Flagged & corrected: Y
- Mermaid diagrams rendered (usecases): K
```

Nếu flagged > 0 → liệt kê item nào bị remove/replace.

## Anti-patterns cần tránh

❌ **"Common knowledge fill"**: "IAP flow thường có finishTransaction → add card" — KHÔNG. Chỉ render item có trong yaml.
❌ **"Complete the array"**: yaml có 4 field, thấy thiếu 1 → add field thứ 5 "vì hợp lý" — KHÔNG.
❌ **"Better naming"**: yaml ghi `paymenType` (typo) → tự đổi `paymentType` — KHÔNG. Giữ y nguyên.
❌ **"Add explanation"**: field không có note → tự ghi mô tả từ kiến thức IAP — KHÔNG.
❌ **"Cross-file reference"**: `cite` trỏ `PackingUtil.java:275` hoặc `cross_feature.target: PAYMENT` → mở file/feature đó render — KHÔNG. Chỉ render text.

✅ **Render là camera, không phải biên tập**.

## Lịch sử sự cố

**2026-05-11 — IAP CMD 8000 fabrication** (Case 4, `references/lessons-learned.md`): subagent render flow IAP với field `transactions[]` + 6-step pipeline có `finishTransaction`. Verify từ source: doc đúng 100% (field thật `purchaseDataJson`, `paymenType` sic, `gold`, `extraData`...; flow 4-step rồi ack `consumePurchase`). Mockup bịa do dùng training knowledge IAP general thay vì đọc doc.

→ Precedent. Subagent dispatched với guideline này PHẢI follow Hard rules + self-check nghiêm để tránh tái diễn — đặc biệt rule 5 (chỉ Read 2 file) là defense chính chống fabrication.
