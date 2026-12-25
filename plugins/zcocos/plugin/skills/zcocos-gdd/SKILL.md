---
name: zcocos-gdd
description: Use whenever the user wants to generate, update, or audit a Game Design Document (GDD) reverse-engineered from a ZP-stack game codebase (Cocos2d-x JS client + BitZero Java server) before porting to a new engine/language. Two modes — Overview (3 sequential steps gated by human review: ENGINE.md → ARCHITECTURE.md → PROJECT.md) and Deep-dive (per-feature CMD trace + cite-audit verification → 8-file folder: README.md + protocol.yaml + entities.yaml + bridges.yaml + ui.yaml + flows.yaml + wiring.yaml + usecases.yaml). Trigger phrases include "tạo GDD", "viết GDD từ source code", "design doc từ code", "deep-dive feature X", "overview project", "generate GDD", "reverse-engineer design doc", "doc this game before porting", "extract spec from codebase", "audit GDD".
user-invocable: false
---

# zcocos-gdd — Reverse-engineer GDD from ZP stack

## Mục đích

Phân tích codebase Client + Server, sinh GDD đủ chi tiết để team đọc hiểu sản phẩm + AI port sang engine/ngôn ngữ khác.

Workflow chia 2 phase:
1. **Overview** (`mode: overview`) — sinh 3 file cao tầng (ENGINE / ARCHITECTURE / PROJECT), gated bởi human review giữa từng step.
2. **Deep-dive** (`mode: deep-dive feature: <X>`) — per feature: emits 8 files — `README.md` (narrative) + 7 schema-validated YAML: `protocol.yaml`, `entities.yaml`, `bridges.yaml`, `ui.yaml`, `flows.yaml`, `wiring.yaml` (2-way seam), `usecases.yaml`. A mechanical gate (`verify_gdd.py`, 4 layers L1–L4) must PASS before done.

## 3-Layer mental model

```
Layer 3 — PROJECT       Concrete features của game cụ thể
Layer 2 — ARCHITECTURE  Structural patterns / rules / conventions
Layer 1 — ENGINE        External framework / runtime code
```

Chi tiết từng layer (scope, output, rules) define ở Overview mode bên dưới.

## Args

```
mode: overview | deep-dive
feature: <name>       # required cho deep-dive
language: vi | en     # default vi
```

**Paths đọc từ `<cwd>/.zcocos.local.json`** (đã được `/zcocos:start` verify):

| Path | Nguồn |
|------|-------|
| `client_path` | `.zcocos.local.json` field `client_path` |
| `server_path` | `.zcocos.local.json` field `server_path` |
| `output_dir` | hardcoded `<cwd>/docs/gdd/` |

### Precondition

`<cwd>/.zcocos.local.json` không tồn tại (hoặc thiếu `client_path`/`server_path`) → ABORT:
```
Chưa có .zcocos.local.json hoặc thiếu env paths. Chạy: /zcocos:start
```

Thiếu arg `feature` (deep-dive) → hỏi user. `mode: deep-dive` mà chưa có `PROJECT.md` → abort: "chạy `mode: overview` trước".

## Ràng buộc TUYỆT ĐỐI

1. **Không bao giờ suy đoán** — không chắc thì đánh dấu `[⚠ UNCERTAIN]` kèm lý do cụ thể.
2. **Server là source of truth** cho rules/logic/economy. Client authoritative cho UI/animation/presentation.
3. **Tên file/folder bằng tiếng Anh**. Nội dung mặc định tiếng Việt (override `language: en`). Identifier kỹ thuật giữ nguyên.

## Pipeline

Đọc step files tuần tự. Steps trong cùng mode chạy theo thứ tự, gated bởi human review giữa các step (chi tiết trong từng file).

### Overview mode — 3 steps gated by human review

| Step | File | Output |
|------|------|--------|
| 1 | `steps/overview-01-engine.md` | `<output_dir>/ENGINE.md` |
| 2 | `steps/overview-02-architecture.md` | `<output_dir>/ARCHITECTURE.md` |
| 3 | `steps/overview-03-project.md` | `<output_dir>/PROJECT.md` |

### Deep-dive mode — 12 steps per feature

| Step | File | Output |
|------|------|--------|
| 1 | `steps/deepdive-01-prechecks.md` | (load upstream context) |
| 2 | `steps/deepdive-02-protocol.md` | `<feature>/protocol.yaml` |
| 3 | `steps/deepdive-03-protocol-verify.md` | annotates `protocol.yaml` in-place |
| 4 | `steps/deepdive-04-entities.md` | `<feature>/entities.yaml` |
| 4b | `steps/deepdive-04b-bridges.md` | `<feature>/bridges.yaml` |
| 5 | `steps/deepdive-05-flows.md` | `<feature>/flows.yaml` |
| 6 | `steps/deepdive-06-ui.md` | `<feature>/ui.yaml` |
| 6b | `steps/deepdive-06b-wiring.md` | `<feature>/wiring.yaml` |
| 7 | `steps/deepdive-07-usecases.md` | `<feature>/usecases.yaml` |
| 8 | `steps/deepdive-08-readme.md` | `<feature>/README.md` |
| 9 | `steps/deepdive-09-update-project.md` | updates `PROJECT.md` status |
| 10 | `steps/deepdive-10-verify-yaml.md` | mechanical verify gate (must PASS) |

## Source of Truth Matrix

| Loại thông tin | Source of Truth | Fallback |
|---|---|---|
| Game/business rules (validation, scoring) | Server | Client → mark UNCERTAIN |
| Economy/pricing config | Server | Client |
| Matchmaking/routing | Server | Client |
| Network protocol (CMD + payload) | Cross-check 2 phía | - |
| State machine (player perspective) | Client | - |
| UI flows, dialogs, screens | Client | - |
| Assets inventory | Client | - |
| Bot AI | Server | Client |
| Animation/VFX | Client | - |

## Subagent dispatch rules

- Luôn dispatch song song khi quét 2 side (count cụ thể inline ở từng step file).
- Main agent KHÔNG đọc code chi tiết — subagent làm. Main chỉ merge summary → render template → write file → annotate cite-audit status in-place.
- **Verify (Deep-dive Step 3) = cite-audit**: 1 subagent đọc `protocol.yaml` + source, mở cite từng CMD để bắt bịa field / sót call trong method / wiring sai đầu / note mỏng (xem `steps/deepdive-03-protocol-verify.md`).

## Step cuối: Tổng kết

Sau mỗi mode kết thúc, in:
- Files mới + paths.
- CMD stats (deep-dive only): total in range, breakdown `wiring` (`C2S`/`S2C`/`BOTH`/`DEAD`), cite-audit (`✓ CITE-OK` / `✗ FABRICATED|ORDER|WIRING-MISMATCH` / `⚠ DROPPED-FIELD|THIN-NOTE`), `⚠ Missing use case`.
- Items cần human review, ưu tiên `✗ FABRICATED|WIRING-MISMATCH` > `⚠ DEAD` (cần điều tra) > `⚠ Missing use case`.
- Nhắc user review trước khi port.
- **Gợi ý visual review companion** nếu user muốn xem HTML mockup.

## Visual review companion

Reference `guidelines/mockup-guideline.md`. Dispatch isolated subagent gen HTML từ mỗi doc theo doc-type template. Input nhận **cả per-feature `.yaml`** (protocol/entities/bridges/ui/flows/wiring/usecases) **lẫn `.md`** (README per feature; ENGINE/ARCHITECTURE/PROJECT overview). **Không cần server** — HTML self-contained, mở browser trực tiếp.

```
Main skill (Bước cuối)
  └─ Hỏi user có muốn gen viewer HTML
       └─ Yes
            └─ Loop per file user muốn xem (.yaml hoặc .md):
                 └─ Dispatch subagent general-purpose, prompt EXACTLY 2 path:
                      • guideline:    <skill-root>/guidelines/mockup-guideline.md
                      • input doc:    <output_dir>/{folder}/{file}.yaml | {file}.md
                    → Output: <output_dir>/_viewer/{folder}/{file}.html
                    + ràng buộc: "ĐỌC ĐÚNG 2 file + Write 1 file. Không Read file khác."
                 → User mở HTML browser.
```

**Hard rules** (đầy đủ trong `mockup-guideline.md`):
- Mockup BIND 1-1 với doc — không bịa field/step
- Identifier không có trong doc → render `[⚠ NOT IN DOC]` hoặc remove
- Doc có `[⚠ UNCERTAIN]` → render UNCERTAIN badge, KHÔNG fill bằng training
- Subagent CHỈ Read 2 file + Write 1 file. KHÔNG Read source code, KHÔNG Read doc khác
- Self-check mandatory: extract identifiers `<code>` tag, grep ngược trong doc nguồn, remove/flag missing

**Precedent** (Case 4 lessons-learned): mockup từng fabricate field không có trong doc nguồn (LLM fill từ training thay vì doc). Subagent isolation + self-check là defense.

## Error handling

- Deep-dive trước overview → abort, hướng dẫn chạy overview.
- Feature không trong PROJECT.md catalog → list valid features, abort.
- Feature có CMD range `[⚠ UNCERTAIN]` trong PROJECT.md → abort, yêu cầu user resolve range trước.
- Folder feature `<feature>/` đã tồn tại → cảnh báo overwrite + xác nhận user.

## Re-run behavior

- **Re-run overview cùng project**: hỏi user step nào re-gen (engine / architecture / project, hoặc all). Mặc định all + ask confirm.
- **Re-run deep-dive cùng feature**: cảnh báo overwrite folder + xác nhận. Verify status sẽ refresh hoàn toàn.
- **Re-run feature mới**: PROJECT.md + ENGINE.md + ARCHITECTURE.md reuse, sinh thêm folder feature mới.

## Next step in workflow

Sau khi GDD phase done (overview xong HOẶC deep-dive feature xong), gợi ý user:

```
GDD phase done. Workflow tiếp:
  gdd → [design] → code → art

Bước tiếp: chạy `/zcocos:design` cho feature <X>
  → "design feature <X>" / "tạo design doc cho <X>"
```

Nếu user đang ở overview mode → nhắc chọn feature từ PROJECT.md catalog rồi deep-dive trước khi sang design.
