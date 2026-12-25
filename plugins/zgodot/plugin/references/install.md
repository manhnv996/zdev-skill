# Plugin Installation Guide

## Cài đặt

### Bước 1 — Thêm vào marketplace (tùy chọn)

```bash
claude plugin marketplace add https://gitlab.zingplay.com/gd/claude-plugin.git#main
```

### Bước 2 — Install plugin

```bash
# Install với scope mặc định (project)
claude plugin install https://gitlab.zingplay.com/gd/claude-plugin.git#main

# Hoặc chọn scope cụ thể
claude plugin install https://gitlab.zingplay.com/gd/claude-plugin.git#main --scope user
claude plugin install https://gitlab.zingplay.com/gd/claude-plugin.git#main --scope project
claude plugin install https://gitlab.zingplay.com/gd/claude-plugin.git#main --scope local
```

| Scope | Áp dụng cho |
|-------|------------|
| `user` | Tất cả projects của user này |
| `project` | Project hiện tại (ghi vào `.claude/settings.json`) |
| `local` | Chỉ máy hiện tại, không commit |

---

## Nâng cấp

```bash
claude plugin update https://gitlab.zingplay.com/gd/claude-plugin.git#main
```

Nếu không nhớ tên plugin đã cài:

```bash
claude plugin list
```

---

## Gỡ bỏ

```bash
claude plugin remove zgodot
```

---

## Lần đầu mở Claude (tạo config)

Chạy Claude một lần để tự tạo thư mục config:

```bash
npx claude
# hoặc nếu đã có trong PATH:
claude
```

Claude sẽ tạo `%USERPROFILE%/.claude/` (Windows) hoặc `~/.claude/` (Mac/Linux).

---

## Cấu hình settings.json

Vào `~/.claude/` (hoặc `%USERPROFILE%/.claude/` trên Windows), tạo file `settings.json`:

```json
{
  "env": {
    "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "40",
    "ANTHROPIC_BASE_URL": "https://talk.zingplay.com/api",
    "ANTHROPIC_AUTH_TOKEN": "lên talk.zingplay lấy key",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "local-model",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "local-model",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "local-model"
  }
}
```

Chạy lại `claude`, chat thử một câu để xác nhận đang dùng local mode.

---

## Chuyển sang provider khác

Thay `ANTHROPIC_BASE_URL` và `ANTHROPIC_AUTH_TOKEN` tương ứng:

### Ollama (local)

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://localhost:11434/v1",
    "ANTHROPIC_AUTH_TOKEN": "ollama",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "qwen2.5-coder:7b",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "qwen2.5-coder:14b",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "qwen2.5-coder:32b"
  }
}
```

Đảm bảo Ollama đang chạy (`ollama serve`) và model đã pull (`ollama pull <model>`).

### Zingplay internal (talk.zingplay.com)

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://talk.zingplay.com/api",
    "ANTHROPIC_AUTH_TOKEN": "<key từ talk.zingplay>",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "local-model",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "local-model",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "local-model"
  }
}
```

### Kimi (Moonshot AI)

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://api.moonshot.cn/v1",
    "ANTHROPIC_AUTH_TOKEN": "<moonshot api key>",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "moonshot-v1-8k",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "moonshot-v1-32k",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "moonshot-v1-128k"
  }
}
```

### Anthropic (official)

```json
{
  "env": {
    "ANTHROPIC_AUTH_TOKEN": "<anthropic api key>"
  }
}
```

Bỏ `ANTHROPIC_BASE_URL` (dùng endpoint mặc định của Anthropic) và bỏ `ANTHROPIC_DEFAULT_*_MODEL` (dùng model mặc định của plugin).

---

## Kiểm tra sau khi đổi provider

```bash
claude
```

Chat thử: "hello" — nếu trả lời được là cấu hình đúng.

Nếu lỗi auth: kiểm tra lại `ANTHROPIC_AUTH_TOKEN`.  
Nếu lỗi model: kiểm tra lại tên model trong `ANTHROPIC_DEFAULT_*_MODEL`.
