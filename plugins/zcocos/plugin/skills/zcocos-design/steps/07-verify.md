# Step 7 — Mechanical verify (gate)

Chạy SAU khi đủ 7 design yaml đã ghi (`specs/{feature}/design/`). Gate cơ học — KHÔNG mark design done nếu fail.

Đọc `client_path`/`server_path` từ `<cwd>/.zcocos.local.json`. Chạy:

    python <skill-root>/scripts/verify_design.py specs/{feature}/design \
      --gdd-dir docs/gdd/{feature} \
      --source-root <client_path> --source-root <server_path>

- Exit 0 (`PASS`) → sang step 08 (readme + handoff + checklist).
- Exit 1 (`FAIL`) → in issue theo lớp L1–L5:
  - L1 = schema (thiếu `gdd_ref`/`owner`/`driver`, ô lạ).
  - L2 = ref nội bộ treo. L3 = orphan signal/transition (thiếu wiring/deferred).
  - L4 = phá vỡ 1:1 với GDD: `coverage` (rớt element GDD không khai dropped), `fabricated` (gdd_ref không có nguồn — vd do_reconnect), fidelity (`owner`/`driver`/byte order/tên signal lệch GDD — vd SHOWING_ERROR).
  - L5 = cite passthrough trỏ file/line không có.
  Sửa đúng doc/element bị nêu rồi chạy lại. KHÔNG sửa verifier để pass.

Giới hạn: verifier không xác nhận được bản dịch Godot (`extends`/`path`/`gd_type`) đúng class taxonomy hay chưa — đó là phần human review trong README.
