# Step 1 — Prechecks

## Mục đích
Verify GDD đầy đủ + cwd là porting project root trước khi spawn subagents.

## Args required
- `feature` (vd: `payment`)

Conventions:
- GDD source: `docs/gdd/{feature}/` (relative to cwd).
- Output root: cwd.

Thiếu `feature` → hỏi user, KHÔNG tiếp tục.

## Hard preconditions

### 1. GDD files tồn tại

Verify 8 files dưới `docs/gdd/{feature}/`:

```
README.md
protocol.yaml
entities.yaml
bridges.yaml
ui.yaml
flows.yaml
usecases.yaml
wiring.yaml
```

Lưu ý: `wiring.yaml` là file mới (first-class GDD output) — được tiêu thụ bởi step 06 (WIRE-MAP).

Thiếu file nào → **dừng**, báo:
> "GDD chưa hoàn chỉnh — thiếu `{file}`. Chạy `/zcocos:gdd` cho feature `{feature}` trước, hoặc supplement file thủ công."

### 2. README đã verify

Đọc `docs/gdd/{feature}/README.md` Stats section. Verify:
- "CMD wiring stats" cite-audit có `✓ CITE-OK` cho ≥ 1 CMD (không phải toàn `⚠ UNCERTAIN` / `✗`).
- "Use-case coverage" Missing rows ≤ 50% của Total (không phải full unknown).

Nếu README không pass → warning (không hard fail):
> "⚠ GDD README cho thấy verify chưa đầy đủ (X UNCERTAIN, Y cite-audit ✗). Spec gen vẫn proceed nhưng có thể chứa gap. Continue?"

Chờ user confirm.

### 3. Godot layered docs (project-wide)

Verify all 3 exist (read-only). Abort on the first missing.

- `specs/ENGINE.md` — abort: `"specs/ENGINE.md chưa có. Chạy: /zcocos:design mode: overview"`
- `specs/ARCHITECTURE.md` — abort: `"specs/ARCHITECTURE.md chưa có. Chạy: /zcocos:design mode: overview"`
- `specs/PROJECT.md` — abort: `"specs/PROJECT.md chưa có. Chạy: /zcocos:design mode: overview"`

**Subagent context injection.** Steps 2–6 dispatch subagents. Every subagent prompt MUST include the 3 layer docs as read-only context (passed verbatim, not summarized). The main agent reads these once during precheck (this step) and pastes the content into each subagent prompt at dispatch time. Subagents do not re-read these files.

### 4. Output folder

Check `specs/{feature}/design/` (flat layout — no `nodes/`, `flow/`, `scenarios/` subdirectories):
- Chưa có → tạo + proceed.
- Có rồi → overwrite (full regen).

## Load context

Đọc `docs/gdd/{feature}/README.md` để extract:
- **Range owned**: CMD range, Client root path
- **Stats**: số CMDs, entities, flows, UI surfaces, use cases
- **Porter punch-list**: 🔴 must-resolve + 🟡 decide-during-port items

Cache vào memory cho các step sau (KHÔNG re-read README ở mỗi step).

TBD / native plugin / drop decisions lấy từ README porter punch-list.

Cache vào memory.

## Pre-check output

Print summary cho user TRƯỚC khi proceed:

```
✓ GDD verified — {feature}
  Source: docs/gdd/{feature}/

Stats (from README):
  CMDs in range:        {N}
  Entities:             {M}
  Bridges:              {B}
  Flows:                {F}
  UI surfaces:          {U}
  Use cases:            {UC}
  Wiring connections:   {W}

Punch-list flags:
  🔴 must-resolve:      {count} (will be propagated as constraints)
  🟡 decide-during-port: {count} (will be in TBD section)
  ⚠ DROPPED (wiring: DEAD): {list of CMDs}

Output target (flat layout):
  specs/{feature}/design/

Proceed? (y/n)
```

Chờ user confirm trước khi spawn step 2.

## Exit condition

- Tất cả preconditions pass (GDD files, README verify, cwd structure, output folder).
- User confirmed.
- Context loaded (README + project ARCHITECTURE.md).
- Proceed to step 2.
