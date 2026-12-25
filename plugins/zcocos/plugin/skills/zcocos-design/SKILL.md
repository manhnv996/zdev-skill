---
name: zcocos-design
description: "2 modes — `overview` (1 lần per project: gen 3 layer docs Godot-side ENGINE/ARCHITECTURE/PROJECT tại specs/, gated human review giữa từng step) và `feature` (per feature: gen Godot port design phase specs/{feature}/design/ từ GDD docs/gdd/{feature}/, strict byte-exact 1:1). Mode feature default. Trigger: 'overview port project / setup design conventions Godot' (mode overview), 'port design từ GDD <feature>' (mode feature). Output overview: specs/ENGINE.md + ARCHITECTURE.md + PROJECT.md. Output feature: specs/{feature}/design/{README.md, protocol.yaml, entities.yaml, bridges.yaml, ui.yaml, flows.yaml, usecases.yaml, wiring.yaml}."
user-invocable: false
---

# zcocos-design — GDD-driven Godot port design phase

## Mục đích

Đọc verified GDD (output của `/zcocos:gdd`) → gen **design phase output** trong Godot project tại `specs/{feature}/design/`, **strict 1:1 với GDD** (không interpret/rename theo Godot idiom).

Pipeline downstream: `/zcocos:code` và `/zcocos:art` consume output của skill này.

## Khi nào dùng

- **DÙNG** khi: port feature từ cocos sang Godot, đã có `docs/gdd/{feature}/` từ `/zcocos:gdd` (đủ 8 files: README + protocol.yaml + entities.yaml + bridges.yaml + ui.yaml + flows.yaml + usecases.yaml + wiring.yaml).
- **KHÔNG dùng** khi: feature mới hoàn toàn, không có GDD — skill này strict yêu cầu GDD làm source of truth.

## Args

```
mode:       overview | feature    # default feature
feature:    <name>                # required khi mode=feature, vd: payment
language:   vi | en               # default vi
```

Conventions (không cần truyền):
- **GDD source** (feature mode): `docs/gdd/{feature}/` (relative to cwd).
- **Layer docs** (both modes): `specs/ENGINE.md`, `specs/ARCHITECTURE.md`, `specs/PROJECT.md`.
- **Output root**: cwd (Godot project root).

Thiếu `feature` khi `mode=feature` → hỏi user.
`mode=feature` mà `specs/ENGINE.md` chưa tồn tại → abort: "Chạy `mode: overview` trước."

## Ràng buộc TUYỆT ĐỐI (hard fail nếu vi phạm)

1. **CMD payload byte-exact**: source là `protocol.yaml` từ GDD — verifier L4 fidelity so field order/type với GDD.
   - **Byte order**: KHÔNG đổi (preserved 1:1).
   - **Types**: KHÔNG đổi (`int`/`long`/`short`/`byte`/`string`/`bool` giữ nguyên).
   - **Số lượng fields**: KHÔNG drop/add.
   - **Semantic**: GDD nói `paymentItem (int = pack code)` → spec phải `payment_item: int`. KHÔNG rename thành `pack_id: String`.
   - **Naming**: tuân theo `specs/ARCHITECTURE.md § Naming conventions` của project (file naming rules per-game).

2. **Entity fields 1:1**: mọi entity trong GDD `entities.yaml` → có trong design `entities.yaml`. Field type + semantic preserved. Server-only → `dropped[]` với reason (L4 coverage).

3. **Flow logic 1:1**: mọi flow trong GDD `flows.yaml` → procedure tương ứng trong design `flows.yaml`. `cmd` + `trigger` + `steps[]`/`branches[]` (mỗi `case`) + entities + cross_feature đều phải có mặt.

4. **UI surfaces 1:1**: mọi surface trong GDD `ui.yaml` → node spec trong design `ui.yaml`. Elements + states + reactions passthrough 1:1; `gdd_ref` set cho surface/state/reaction; reaction trigger + effect keys verbatim. L4 fidelity ép trigger/effect khớp gdd.

5. **Use cases 1:1**: mỗi UC trong GDD `usecases.yaml` → có trong design `usecases.yaml`. Main flow + alt flows đều phải có mặt.

6. **DROPPED explicit**: nếu GDD đánh dấu protocol `wiring: DEAD` / `[⚠ UNCERTAIN]` / doc khác `dropped[]` → mỗi doc có `dropped[]` với reason; L4 coverage ép. KHÔNG drop ngầm.

7. **Không bịa**: subagent KHÔNG invent field, CMD, flow, surface, entity không có trong GDD. L4 no-fabrication ép: mọi `gdd_ref` phải resolve về id GDD thật.

8. **Không đọc code source**: subagent chỉ đọc GDD files được assign. Đọc cocos JS hoặc Godot GD code = leak scope, tạo competing source-of-truth → hard fail.

9. **Convention lookup (no hard-code)**: mọi path/class/naming/type convention phải lookup từ `specs/ENGINE.md` + `specs/ARCHITECTURE.md`. KHÔNG hard-code inline trong step prompt hoặc subagent prompt. Type mapping → ENGINE.md § Type mapping. Class taxonomy + extends → ARCHITECTURE.md § Class taxonomy. Module folder paths → ARCHITECTURE.md § Module pattern. Existing autoloads/services → PROJECT.md (or ARCHITECTURE.md if cross-cutting).

10. **Wiring seam 1:1**: design `wiring.yaml` consume GDD `wiring.yaml`; L3 ép seam closure. Mọi outgoing signal trong `ui.yaml` + callback signal trong `bridges.yaml` phải có 1 connection (signal → handler) hoặc đánh `deferred`. Mọi `entities.yaml api:` handler phải có nguồn gọi (connection / network-subscribe / lifecycle) — orphan handler phải flag. Đây là phần code phase hay miss → để rời = feature chết dù test xanh.

Mọi ràng buộc 1:1 trên do `verify_design.py` ép cơ học (step 07-verify); README chỉ giữ human-review cho phần máy không tả được (extends/path/gd_type).

## Outputs

```
specs/{feature}/design/
├── README.md       ← navigation + scope + dropped justifications + human-review (gộp index+review)
├── protocol.yaml   ← CMDs 1:1 (byte-exact, gdd_ref + cite)
├── entities.yaml   ← internal Godot classes 1:1
├── bridges.yaml    ← native plugin bridges
├── ui.yaml         ← UI surfaces 1:1
├── flows.yaml      ← procedures 1:1 (cmd + steps/branches)
├── usecases.yaml   ← use cases + alt flows
└── wiring.yaml     ← seam contract (translates gdd wiring.yaml)
```

Cũng gen `specs/{feature}/handoff/design-to-code.yml` — gồm cả `inbound_cross_feature[]` (reverse-index: quét flows.yaml của các feature khác để biết ai gọi INTO feature này, tránh wiring mồ côi khi driver port trước consumer).
Tạo `specs/{feature}/checklist.yml` nếu chưa có (set `design.*: done` sau khi gen xong).

## Pipeline

### Overview mode — 3 steps gated by human review

| Step | File | Output |
|------|------|--------|
| 1 | `steps/overview-01-engine.md` | `specs/ENGINE.md` |
| 2 | `steps/overview-02-architecture.md` | `specs/ARCHITECTURE.md` |
| 3 | `steps/overview-03-project.md` | `specs/PROJECT.md` |

Step 1 dispatches subagent ENGINE-RESEARCH (uses context7 for Godot docs lookup).
Step 2 dispatches subagent ARCHITECTURE-DESIGN.
Step 3 runs `scripts/render_project_md.py` — no subagent.

### Feature mode — 10 steps (steps 3/3b và 5/5b chạy parallel)

Đọc tuần tự `steps/01-prechecks.md` → `steps/08-readme.md`. Steps 2/3/3b/4/5/5b chạy parallel subagents; step 6 (wiring) chạy SAU batch (cần output của 2–5); step 7 là mechanical gate (verify_design.py phải PASS); step 8 là cuối.

| Step | File | Mô tả |
|------|------|-------|
| 1 | `steps/01-prechecks.md` | Verify 8 GDD yaml + 3 layer docs |
| 2 | `steps/02-protocol.md` | protocol.yaml |
| 3 | `steps/03-entities.md` | entities.yaml |
| 3b | `steps/03b-bridges.md` | bridges.yaml |
| 4 | `steps/04-flows.md` | flows.yaml |
| 5 | `steps/05-ui.md` | ui.yaml |
| 5b | `steps/05b-usecases.md` | usecases.yaml |
| 6 | `steps/06-wiring.md` | wiring.yaml (consume gdd wiring.yaml) |
| 7 | `steps/07-verify.md` | run verify_design.py (gate, must PASS) |
| 8 | `steps/08-readme.md` | README + handoff + checklist + render PROJECT.md |

Subagents 2–6 nhận `specs/ENGINE.md` + `specs/ARCHITECTURE.md` + `specs/PROJECT.md` làm read-only context (toàn bộ).

## Inputs (read-only)

### Feature mode

| File | Mục đích | Reader |
|------|---------|--------|
| `docs/gdd/{feature}/README.md` | Stats + porter punch-list + scope | All steps |
| `docs/gdd/{feature}/protocol.yaml` | Network wire | Step 2 |
| `docs/gdd/{feature}/entities.yaml` | Internal entities | Step 3 |
| `docs/gdd/{feature}/bridges.yaml` | Native plugin / SDK bridge contracts | Step 3b |
| `docs/gdd/{feature}/flows.yaml` | Flows + native invoke branch tree | Step 4 + Step 3b |
| `docs/gdd/{feature}/ui.yaml` | UI surfaces | Step 5 |
| `docs/gdd/{feature}/usecases.yaml` | UCs + alt flows | Step 5b |
| `docs/gdd/{feature}/wiring.yaml` | Seam contract source | Step 6 |
| `specs/ENGINE.md` | Godot type primitives, node taxonomy, signal syntax, addons | Steps 2–6 (all subagents) |
| `specs/ARCHITECTURE.md` | Module pattern, class taxonomy, naming, network/UI/service patterns | Steps 2–6 (all subagents) |
| `specs/PROJECT.md` | Existing autoloads, decisions log from prior features | Steps 2–6 (all subagents) |
| `specs/*/design/flows.yaml` (other features) | Inbound cross-feature reverse-index (`cross_feature[]` có target == feature này) | Step 8 |

### Overview mode

| File | Mục đích | Reader |
|------|---------|--------|
| `<cwd>/client/project.godot` | Godot version + autoloads + features | Step 1 (ENGINE-RESEARCH) |
| `<cwd>/client/addons/*` | Addon catalogue | Step 1 |
| `<cwd>/client/` tree | Folder layout, modules, scripts (for ARCHITECTURE derivation) | Step 2 (ARCHITECTURE-DESIGN) |
| `docs/gdd/*/README.md` | Feature catalog source | Step 3 (render_project_md.py) |
| `specs/*/checklist.yml` | Per-feature phase status | Step 3 |

## Sau khi xong

Tóm tắt cho user:
```
✓ design done — {feature}  [verify_design.py PASS]

Files gen:
  specs/{feature}/design/
    ├── README.md         (navigation + scope + dropped justifications)
    ├── protocol.yaml     (N CMDs, M dropped)
    ├── entities.yaml     (N entities, M dropped)
    ├── bridges.yaml      (N native bridges)
    ├── ui.yaml           (N surfaces, M dropped)
    ├── flows.yaml        (N flows)
    ├── usecases.yaml     (N use cases)
    └── wiring.yaml       (N connections, M deferred)

  specs/{feature}/handoff/design-to-code.yml
  specs/{feature}/checklist.yml (design.* = done)

Coverage:
  CMDs:     X/Y (Z dropped)
  Entities: X/Y (Z dropped — server-only)
  Flows:    X/Y
  UIs:      X/Y (Z dropped)
  UCs:      X/Y

Workflow: gdd → design → [code] → art

Bước tiếp: chạy `/zcocos:code` cho feature {feature}
  → "code feature {feature}" / "implement {feature}"
```
