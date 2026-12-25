# Deep-dive Step 1 — Pre-checks + load upstream

1. Đọc full `<output_dir>/PROJECT.md`. Không có → abort, hướng dẫn chạy overview.
2. Đọc full `<output_dir>/ENGINE.md` + `<output_dir>/ARCHITECTURE.md`.
3. Tìm `<feature>` trong feature catalog. Không có → list valid features, abort.
4. Lookup CMD range của feature trong PROJECT.md. Range `[⚠ UNCERTAIN]` → abort, yêu cầu user resolve range trong PROJECT.md trước.
5. Folder `<feature>/` tồn tại → cảnh báo overwrite + xác nhận user.

Toàn bộ content upstream (ENGINE + ARCHITECTURE + PROJECT) pass vào context tất cả subagent ở các step sau.
