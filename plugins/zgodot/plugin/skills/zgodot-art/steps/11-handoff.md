# step 11 — tạo handoff

## mục tiêu

Tạo file `art-to-polish.yml` để bàn giao kết quả art phase cho polish phase. File này là nguồn sự thật duy nhất mà `zgodot:polish` sẽ đọc để biết phải làm gì tiếp theo.

## đọc vào

```
{plugin_dir}/references/art/templates/handoff-art-to-polish.yml   → template gốc
specs/{feature}/art/grader.md                                     → verify score ≥ 85 trước khi tạo
specs/{feature}/art/art-suggest.md                                → đường dẫn suggest để ghi vào handoff
```

## thực hiện

Main agent (orchestrator) thực hiện bước này — **không gọi sub-skill**.

### bước 1 — verify grader pass

Đọc `specs/{feature}/art/grader.md`. Nếu score < 85 hoặc `Pass/Fail: FAIL` → **dừng**, không tạo handoff.

### bước 2 — tạo thư mục nếu chưa có

```
specs/{feature}/handoff/
```

### bước 3 — tạo handoff file

Đọc template từ `{plugin_dir}/references/art/templates/handoff-art-to-polish.yml`, thay `{feature}` và `{FeatureName}` bằng giá trị thực tế.

## output mẫu

`specs/inventory/handoff/art-to-polish.yml`:

```yaml
# handoff/art-to-polish.yml
# Được tạo bởi `zgodot:art` — bàn giao art phase cho polish phase
# Đọc bởi: zgodot:polish (spec, e2e, review, grader)

feature: inventory

art:
  scene:     client/modules/inventory/inventory.tscn
  showcase:  client/modules/inventory/inventory.showcase.gd
  assets:    client/assets/inventory/
  plan:      specs/inventory/art/plan.md
  suggest:   specs/inventory/art/art-suggest.md   # index — polish đọc để biết scene list

rules:
  polish:    docs/rules/polish-conventions.md

rubrics:
  polish:    docs/rubrics/polish-rubric.md

output:
  spec:      specs/inventory/polish/spec.md
  e2e:       specs/inventory/polish/e2e.md
  review:    specs/inventory/polish/review.md
  grader:    specs/inventory/polish/grader.md
```

## verify

- [ ] `specs/{feature}/handoff/art-to-polish.yml` tồn tại
- [ ] File có đúng `feature:` value (không còn placeholder `{feature}`)
- [ ] Đường dẫn `art.scene` trỏ đúng đến main scene file đã implement
- [ ] Đường dẫn `art.showcase` trỏ đúng đến showcase file đã tạo
- [ ] Thư mục `art.assets` thực sự tồn tại

## dừng nếu

- `grader.md` chưa đạt score ≥ 85 hoặc chưa có status PASS — không được tạo handoff khi art chưa pass

---

**Art phase hoàn thành.**

Báo user:
> "Art phase cho `{feature}` hoàn thành. Score: XX/100. Handoff file đã tạo tại `specs/{feature}/handoff/art-to-polish.yml`. Chạy `/zgodot:polish {feature}` để tiếp tục."
