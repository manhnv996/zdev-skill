# Deep-dive Step 6b — Wiring (2-way seam)

Chạy SAU protocol(02) + bridges(04b) + flows(05) + ui(06) — cần id của chúng.

Dispatch 1 subagent (client only) trace **call-graph + signal connections** trong source, build `<feature>/wiring.yaml` per `templates/wiring.template.yaml`.

QUY TẮC (verifier sẽ ép — làm đúng từ đầu):
1. Chiều PHÁT: mỗi `ui reactions[].emit` signal → 1 connection `emitter→handler`, HOẶC `deferred` nếu consumer chưa port.
2. Chiều NHẬN: mỗi `ui reactions[]` có `trigger: listen:` hoặc `async:` → 1 connection `source→target` (target = reaction id), HOẶC `deferred`. (Seam-closure chỉ enforce cho ui reactions; flows-level wiring có thể ghi nhận nhưng không bị verifier ép.)
3. Mỗi connection có `cite: file:line` trỏ chỗ wire thật trong cocos (nơi addEventListener / callback / scene callback nối).
4. KHÔNG bịa: connection không trace được trong source → KHÔNG tạo. Seam tới feature chưa port → `deferred` + cite chỗ cocos gọi.
5. `emitter/handler/source/target` phải trỏ id có thật ở protocol/bridges/ui/flows hoặc dạng `MODULE.method` (MODULE = controller đã khai).

Human review gate: in "Step 6b wiring xong. wiring.yaml tại `<path>`. Reply `ok` để tiếp Step 7 (usecases.yaml)." Wait.
