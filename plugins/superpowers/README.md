# superpowers

Plugin của bên ngoài (Jesse Vincent, giấy phép MIT): bộ skill quy trình làm việc (brainstorming, viết plan, TDD, debug có hệ
thống, review code, subagent…).

- `plugin/` là **bản dự phòng**: bản đang cài trên máy dev (5.1.0), chép nguyên văn 25/12/2026, bỏ `.git`.
- Code gốc: https://github.com/obra/superpowers (bản cài từ commit `f2cbfbefebbfef77321e4c9abc9e949826bea9d7`).

## Cài (nguồn chính)

```
claude plugin install superpowers@claude-plugins-official
```

Chợ `claude-plugins-official` (chợ chính thức của Anthropic) thường có sẵn; thiếu thì thêm trước:
`claude plugin marketplace add anthropics/claude-plugins-official`. Trong phiên Claude Code: `/plugin install superpowers@claude-plugins-official`.

## Cập nhật bản dự phòng

`claude plugin update superpowers@claude-plugins-official`, rồi chép lại `plugin/` từ
`~/.claude/plugins/cache/claude-plugins-official/superpowers/<bản mới>` (bỏ `.git`).

## Khi nguồn chính không còn

Thêm vào `plugins/.claude-plugin/marketplace.json` một mục `{ "name": "superpowers", "source": "./superpowers/plugin" }`,
rồi cài `superpowers@zdev-plugins` theo cách ở `../README.md`.

`claude plugin validate` báo lỗi khóa `description` thừa trong `plugin.json` ở cả bản gốc; plugin vẫn cài và chạy bình thường.
