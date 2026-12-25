# Deep-dive Step 10 — Mechanical verify (gate)

Chạy SAU tất cả 7 yaml đã ghi (cuối pipeline). Đây là gate cơ học — KHÔNG mark gdd done nếu fail.

Đọc `client_path`/`server_path` từ `<cwd>/.zcocos.local.json`. Chạy:

    python <skill-root>/scripts/verify_gdd.py <output_dir>/<feature> \
      --source-root <client_path> --source-root <server_path>

- Exit 0 (`PASS`) → mark gdd done, sang Step cuối (tổng kết).
- Exit 1 (`FAIL`) → in danh sách issue theo lớp L1–L4. KHÔNG mark done. Sửa đúng doc/element bị nêu rồi chạy lại. KHÔNG sửa verifier để pass.

Giới hạn: verifier không đọc được NGHĨA cocos — `cite` đúng file:line không có nghĩa `owner`/`driver` đúng. Đó là điểm human review duy nhất: soi yaml ↔ cocos cho các element verifier không thể tự xác nhận.
