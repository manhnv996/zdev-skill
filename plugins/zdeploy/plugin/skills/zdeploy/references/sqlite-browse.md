# SQLite Browser (sqlite-web)

For Next.js + SQLite apps deployed via the auto-template, every site ships with a
built-in admin browser at `/api/admin/browse/`. Backed by `sqlite-web` (Python Flask app)
running on `localhost:8081` inside the container, proxied through a Next.js Basic Auth
catch-all route.

## Architecture

```
Browser → https://<app>.zingplay.dev/api/admin/browse/
       → Next.js /api/admin/[...path]/route.ts
       │   ├─ check Basic Auth (DB_USERNAME / DB_PASSWORD env vars)
       │   └─ proxy → http://127.0.0.1:8081/api/admin/browse/...
       → sqlite-web reads /data/app.db directly
```

Port 8081 is **NOT exposed** outside the container — sqlite-web binds to `127.0.0.1`
only. Public access is gated by Next.js Basic Auth, which gates by env vars set per app.

## Telling the user (after deploy success)

```
✅ Deploy xong! URL: https://<host>

📊 SQLite admin browser: https://<host>/api/admin/browse/
   - User: admin
   - Pass: <random 32-char>  ⚠️ Lưu lại, không hiện lại lần sau

   Tại đây Sếp xem được:
   - Tables, columns, indexes
   - Run SQL query (SELECT / UPDATE / DELETE)
   - Export CSV / JSON
   - Insert/edit row qua form
```

## Rotating the password

Password lives in env var `DB_PASSWORD`. To rotate:

```bash
NEW_PASS=$(openssl rand -hex 16)

# Pull current env
zdeploy envvar pull -a <appId> -o /tmp/env.txt

# Edit DB_PASSWORD line in /tmp/env.txt → new value
sed -i '' "s|^DB_PASSWORD=.*|DB_PASSWORD=$NEW_PASS|" /tmp/env.txt

# Push back + redeploy (env changes only apply on next dropDeployment)
zdeploy envvar push -a <appId> -i /tmp/env.txt
zdeploy app redeploy -a <appId>
rm /tmp/env.txt

echo "🔐 New password: $NEW_PASS"
```

## Why not libsql / Drizzle Studio?

Considered for v1 but deferred. Reasons:
- `sqlite-web` works out of the box — pip install one Python package
- Already verified in production (`web-8` running on Cloud Run since 2026-04)
- Drizzle Studio requires a separate `drizzle.config` setup + opens an external Studio
  app (not embedded in the deployed site)
- libsql HTTP server (HRANA) needs a custom JS UI — significant build effort

If the user later needs vector search, embedded replicas, or programmatic access from
outside the container, migrate to libsql in v2.

## Limitations

- **No row-level access control** — anyone with the Basic Auth password can drop tables.
  Don't share the password broadly.
- **No audit log** — sqlite-web doesn't log SQL queries by default.
- **Read-heavy workloads OK, write-heavy may conflict** — sqlite-web opens its own
  connection. SQLite WAL mode handles this fine for occasional admin writes; for batch
  edits, the user should `litestream restore` to local and edit there.
- **Schema changes outside the app** — if user runs `ALTER TABLE` via sqlite-web, the
  app code may break on next request. Always coordinate schema changes with code deploys.
