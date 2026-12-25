# Subdomain Auto-Generation

For non-tech users, skip the "what domain do you want?" question and auto-generate
a subdomain on `zingplay.dev`. Reuse the same domain on every redeploy of the same app
so links never break.

## Algorithm

```
1. After deploy success: zdeploy domain list -a <appId>
2. If output has ≥1 domain → REUSE the first one → tell user the URL → DONE
3. Else (no domain yet):
   TIMESTAMP=$(date +%s)
   SUBDOMAIN="deploy-autogen-${TIMESTAMP}"
   zdeploy domain auto -a <appId> --subdomain "$SUBDOMAIN" --port <detected-port>
4. If "domain already exists" error (rare collision):
   SUFFIX=$(openssl rand -hex 2)
   SUBDOMAIN="deploy-autogen-${TIMESTAMP}-${SUFFIX}"
   retry once with new SUBDOMAIN
5. If "domain quota reached" error:
   tell user → ping @linhtn5_zps to raise quota
6. Other errors → bubble up verbatim, escalate
```

## Why timestamp instead of `{project}-{app}` default?

The CLI's default subdomain pattern is `{project}-{app}`. Problems:
- Non-tech users name apps with spaces, accents, "Test 1" → ugly slug
- High collision risk on generic names ("test", "demo")
- No reuse contract — if app is recreated, default may collide differently

Timestamp wins:
- Unique to the second (≥99% safe; collision retry covers the rest)
- Stable across redeploys (the existence check at Step 2 reuses the existing domain)
- Decodable for debugging (`date -r 1729430123` → human-readable deploy time)

## Idempotency

```
First deploy of "todo-app":
  no domain → gen "deploy-autogen-1729430123.zingplay.dev"
Second deploy of same "todo-app":
  domain list returns existing → REUSE → URL unchanged → team links don't break
```

## CLI gotcha — `zdeploy domain auto` may prompt

`zdeploy domain auto` has **no `-y` flag** in current CLI versions. To guarantee
non-interactive behavior, always pass:

- `-a <appId>` (skip app picker)
- `--subdomain <name>` (skip "use default or custom?" prompt)
- `--port <number>` (skip port prompt)

If a future CLI version still prompts despite these flags, fall back to the lower-level
non-interactive command:

```bash
zdeploy domain create -a <appId> \
  --domain "deploy-autogen-${TIMESTAMP}.zingplay.dev" \
  --port <detected-port> \
  --https
```

`domain create` requires the Cloudflare DNS record to already exist OR for `cf` admin
credentials to be set on the server (they should be — this is the default ZPS setup).

## Error → user message table

| CLI error | User-facing message |
|---|---|
| `domain quota reached (5/5)` | "Sếp đã dùng hết quota domain (5/5). Liên hệ @linhtn5_zps để xin nâng." |
| `domain already exists` | (silent retry with random suffix) |
| `Cloudflare API error` | "Cloudflare đang lỗi. Em sẽ retry sau 30s. Nếu vẫn fail, liên hệ admin." |
| `app not found` | "App ID không hợp lệ — `.zdeploy.yml` có thể bị stale. Em check lại." |
| `port required` | "Em chưa detect được port của app. Sếp cho em biết app chạy ở port nào?" |

## Final user message after success

```
✅ Deploy xong rồi nha Sếp!

🌐 URL: https://deploy-autogen-1729430123.zingplay.dev
   (Cloudflare proxy + Let's Encrypt cert sẽ ready trong ~2 phút)

📊 Dokploy panel: https://zdeploy.zingplay.com/dashboard/project/{projectId}

Lần deploy sau cùng app này, em sẽ reuse subdomain trên — Sếp share link cho team yên tâm.
```

For Next+SQLite, also include the admin browser URL + credentials (see
`sqlite-browse.md`).
