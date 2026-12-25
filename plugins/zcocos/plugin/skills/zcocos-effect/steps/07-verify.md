# Step 07 — Verify

Mục tiêu: tổng hợp report, checklist cuối. Chạy **1 lần** sau khi mọi scene xử lý xong.

---

## Bước 1 — Render report

Từ tracker `effect-progress.yml`, render `specs/{feature}/effect/effect-report.md` theo template `plugins/zcocos/skills/zcocos-effect/templates/effect-report.template.md`.

Mỗi scene: liệt kê `ported` / `deferred` / `skipped_commented` với cite.

---

## Bước 2 — Checklist tự kiểm

- [ ] Mọi scene non-dropped có entry trong tracker.
- [ ] Mọi `ported[]` entry có marker `# [effect] cite:` trong `.gd`.
- [ ] Không có effect nào port từ dòng commented (`skipped_commented` không bao giờ vào `.gd`).
- [ ] Mọi animation toạ độ đã Y-flip (gồm spine `setPosition`).
- [ ] Không sửa `.tscn` ported.
- [ ] Spine ported: asset convert (`assets/spine/<key>/skeleton.spine-json`+`.atlas`+`.tres`) tồn tại + `.import` sinh ra + `skeleton_data.tres` load OK (chạy headless load check); mount qua wrapper class documented trong `specs/ARCHITECTURE.md` § Spine animation pattern (KHÔNG native runtime API trực tiếp); skin-localize port đầy đủ nếu source có (Pattern 18 #5 — KHÔNG default-skin fallback); touch overlay theo bullet "Touch handling"; có test `test_{feature}_spine_fx.gd` với headless guard theo bullet "Headless / runtime-absent short-circuit". Runtime/asset thiếu → phải nằm `deferred`, KHÔNG `ported`.
- [ ] Suite GUT xanh (gồm spine-fx test).
- [ ] `deferred` (spine runtime/host thiếu, particle, shader, cross-feature) ghi rõ trong report.

Fail bất kỳ → quay lại step tương ứng sửa.

---

## Bước 3 — Human verify (user)

Báo user mở showcase từng scene trong Godot editor:
- Click qua `_test_*` effect playback.
- So khớp với Cocos (timing, easing, hướng di chuyển).
- Set `verify: done` per scene trong `effect-progress.yml` (agent KHÔNG tự set verify).

---

## Bước 4 — Update checklist + re-render PROJECT.md

Nhắc user cập nhật `specs/{feature}/checklist.yml` thủ công: set `effect.detect`/`effect.apply`/`effect.showcase` = `done` khi step tương ứng pass; `effect.verify` = `done` chỉ sau khi user verify trong editor (Bước 3). Agent KHÔNG tự set `effect.verify`.

Sau khi `checklist.yml` updated (`effect.*: done`):

```bash
python plugins/zcocos/skills/zcocos-design/scripts/render_project_md.py --cwd <cwd>
```

---

## Next step in workflow

```
Workflow: gdd → design → code → art → effect ✓

Feature {feature} đã hoàn tất port (trừ asset deferred).
Deferred (xử lý ngoài v1): spine asset convert / particle / custom shader — xem effect-report.md.
  - Deep-dive feature khác:  /zcocos:gdd mode deep-dive feature: <Y>
  - Tích hợp main scene:     manual wire vào game flow
```
