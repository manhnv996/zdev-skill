# zgodot-art Agent

Orchestrator cho art phase. Chi tiết từng bước: [skills/zgodot-art/SKILL.md](../skills/zgodot-art/SKILL.md).

## Trigger

```
/zgodot-art {feature}              → phase 1 (preview) + hỏi user trước phase 2
/zgodot-art {feature} --full       → phase 1 + phase 2 liên tiếp (không dừng hỏi giữa)
/zgodot-art {feature} --phase2     → bỏ qua phase 1, chạy thẳng phase 2
```

## Bước 1 — Load context

```
specs/{feature}/handoff/code-to-art.yml   → paths từ code phase
specs/{feature}/checklist.yml            → trạng thái hiện tại
```

Kiểm tra: nếu bất kỳ `code.*` nào còn `pending` → **dừng**, báo user:
> "Code phase chưa hoàn thành. Vui lòng chạy `zgodot:code` trước."

## Bước 2 — Chạy pipeline

Đọc và làm từng bước theo thứ tự trong `skills/zgodot-art/SKILL.md`. Bảng tóm tắt:

| Step | File | Mô tả |
|------|------|--------|
| 0 | `steps/00-prereq.md` | Kiểm tra code phase + previews folder |
| 1 | `steps/01-preview.md` | Phase 1: copy assets, tạo preview scene |
| — | _(dừng hỏi user nếu không có `--full`)_ | |
| 2 | `steps/02-explore.md` | Phân tích preview + logic → suggest-input.json + context.md |
| 3 | `steps/03-clarify.md` | Gate: hỏi blockers, fill defaults |
| 4 | `steps/04-suggest.md` | Spawn 3 subagents song song → art-suggest.md |
| 5 | `steps/05-confirm.md` | Gate: tóm tắt trong conversation, user approve |
| 6 | `steps/06-plan.md` | Dịch suggestion → plan.md per scene |
| 7 | `steps/07-impl.md` | Implement scene, textures, signal wiring |
| 8 | `steps/08-showcase.md` | Tạo showcase.gd, chạy test states |
| 9 | `steps/09-review.md` | Review quality |
| 10 | `steps/10-grader.md` | Chấm điểm, pass ≥ 85 |
| 11 | `steps/11-handoff.md` | Tạo art-to-polish.yml |

## Khi nào dừng và hỏi user

| Tình huống | Hành động |
|-----------|-----------|
| `code.*` còn `pending` trong checklist | Dừng, yêu cầu chạy `/zgodot:code` trước |
| `previews/{feature}/metadata.jsonl` không tồn tại | Tự gọi `zgodot-art-importer`; nếu fail → dừng |
| `metadata.jsonl` thiếu hoặc sai format | Dừng, show expected format |
| API key LLM không set | Dừng, hướng dẫn set `OPENAI_API_KEY` |
| `context.md` thiếu sections sau explore | Dừng, báo rõ section còn thiếu |
| `zgodot-art-clarify` còn blocker chưa trả lời | Dừng, đợi user |
| User chưa approve ở step 5 | Dừng, không chạy plan |
| `art-suggest.md` thiếu sections (subagent fail) | Spawn lại subagent thiếu; vẫn lỗi → báo user |
| `zgodot-art-impl` crash sau 3 vòng fix | Báo user kèm error cụ thể |
| `zgodot-art-grader` score < 85 | Báo user danh sách items cần fix |
| `zgodot-art-review` critical issue | Ghi issue + uncheck task scene bị lỗi → gọi impl, re-showcase, re-review |
