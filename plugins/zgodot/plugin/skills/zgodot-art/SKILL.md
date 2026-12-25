---
name: zgodot-art
description: Orchestrator cho art phase — điều phối 2-phase pipeline từ preview setup đến full art implementation, kết nối các art sub-skills theo đúng thứ tự
phase: art
trigger: Khi user gọi /zgodot-art {feature}, hoặc muốn ghép art / implement art phase cho một tính năng
user-invocable: false
---

# zgodot-art

Orchestrator cho art phase. Đọc từng file trong `steps/` theo thứ tự, làm xong mới sang bước tiếp.

## Cách dùng

```
/zgodot-art {feature}              → phase 1 (preview) + hỏi user trước khi phase 2
/zgodot-art {feature} --full       → chạy cả phase 1 và phase 2 liên tiếp
/zgodot-art {feature} --phase2     → bỏ qua phase 1, chạy thẳng phase 2
```

Nếu không có `{feature}`, hỏi: "Bạn muốn ghép art cho tính năng nào?"

---

## Routing theo flag

Xác định flag ngay khi bắt đầu, rồi **bắt đầu đọc từ step tương ứng**:

| Flag | Bắt đầu từ | Ghi chú |
|------|-----------|---------|
| _(không có)_ | `steps/00-prereq.md` | Dừng sau step 1, hỏi user trước phase 2 |
| `--full` | `steps/00-prereq.md` | Chạy thẳng hết tới step 11, **không dừng hỏi giữa phase 1 và phase 2** (vẫn hỏi ở các gate: clarify, confirm) |
| `--phase2` | `steps/00-prereq.md` | **Bỏ qua step 1** (phase1-preview), đọc thẳng step 2 sau khi xong step 0 |

---

## Thứ tự thực hiện

**Đọc và làm từng bước theo thứ tự. Không đọc trước bước tiếp khi bước hiện tại chưa xong.**

| Bước | File | Mô tả |
|------|------|--------|
| 0 | `steps/00-prereq.md` | Kiểm tra code phase + previews folder |
| 1 | `steps/01-preview.md` | Phase 1: copy assets, tạo preview scene |
| 2 | `steps/02-explore.md` | Phân tích preview + logic → suggest-input.json + context.md |
| 3 | `steps/03-clarify.md` | Gate: hỏi blockers, fill defaults |
| 4 | `steps/04-suggest.md` | Spawn 3 subagents song song → art-suggest.md |
| 5 | `steps/05-confirm.md` | Gate: tóm tắt trong conversation, user approve |
| 6 | `steps/06-plan.md` | Dịch suggestion → plan.md |
| 7 | `steps/07-impl.md` | Implement scene, textures, signal wiring |
| 8 | `steps/08-showcase.md` | Tạo showcase.gd, chạy test states |
| 9 | `steps/09-review.md` | Review quality |
| 10 | `steps/10-grader.md` | Chấm điểm, pass ≥ 85 |
| 11 | `steps/11-handoff.md` | Tạo art-to-polish.yml |

---

## Bảng điều kiện dừng

| Tình huống | Hành động |
|-----------|-----------|
| `code.*` còn `pending` trong checklist | Dừng, yêu cầu chạy `/zgodot:code` trước |
| `previews/{feature}/metadata.jsonl` không tồn tại | Tự gọi `zgodot-art-importer`; nếu fail → dừng |
| `metadata.jsonl` thiếu hoặc sai format | Dừng, show expected format |
| API key LLM không set | Dừng, hướng dẫn set `OPENAI_API_KEY` |
| `context.md` thiếu sections sau explore | Dừng, báo rõ section còn thiếu |
| `zgodot-art-clarify` còn blocker chưa trả lời | Dừng, đợi user |
| User chưa approve ở step 5 | Dừng, không chạy plan |
| `art-suggest.md` thiếu sections sau suggest (subagent fail) | Spawn lại subagent thiếu, nếu vẫn lỗi → báo user |
| `zgodot-art-impl` crash sau 3 vòng fix | Báo user kèm error cụ thể, dừng |
| `zgodot-art-showcase` state sai | **Orchestrator**: ghi issue vào `plan-{scene}.md#Fix notes`, uncheck task đó trong `plan.md` (`[x]`→`[ ]`) → gọi impl (chỉ đọc plan.md + plan-{scene}.md), re-showcase scene đó; sau 3 vòng vẫn sai → báo user |
| `zgodot-art-grader` score < 85 | **Orchestrator**: với mỗi item fail, xác định scene liên quan, ghi issue + uncheck task → gọi impl theo cơ chế trên, re-showcase, re-review, re-grade; sau 3 vòng → báo user |
| `zgodot-art-review` critical issue | **Orchestrator**: ghi issue + uncheck task scene bị lỗi → gọi impl, re-showcase scene đó, re-review |

---

## Sub-skills map

| Sub-skill | Mục đích |
|-----------|---------|
| `zgodot-art-preview` | Copy assets, tạo preview scene từ metadata.jsonl |
| `zgodot-art-explore` | Phân tích preview + logic, gen suggest-input.json + context.md |
| `zgodot-art-clarify` | Gate hỏi blockers trước suggest |
| `zgodot-art-suggest` | Spawn 3 subagents song song → assemble art-suggest.md |
| `zgodot-art-animation-designer` | Subagent: ANIMATION_TRACKS, ANIMATION_PROPERTIES_DETAILS, TWEEN_INTERPOLATION |
| `zgodot-art-interaction-designer` | Subagent: VISUAL_STATES_MATRIX, USER_INTERACTION_INPUT_HANDLING |
| `zgodot-art-optimization-checker` | Subagent: OPTIMIZATION_TIPS (🔴/🟡/🟢) |
| `zgodot-art-plan` | Dịch suggestion → plan.md |
| `zgodot-art-impl` | Implement scene, textures, signal wiring |
| `zgodot-art-showcase` | Tạo `.showcase.gd`, chạy từng `_test_*` |
| `zgodot-art-review` | Review quality theo tiêu chuẩn |
| `zgodot-art-grader` | Chấm điểm, pass ≥ 85 |
