# Template: Next.js + SQLite + Litestream (AWS S3)

Detect signal: Next.js (`next.config.{js,ts,mjs}` or `"next"` dep) **AND** SQLite signal
(`better-sqlite3` dep, `*.db`/`*.sqlite` file at root, or Prisma `provider = "sqlite"`).

This template silently injects 4 generated files + patches `next.config.*` so the user
never has to learn Litestream / sqlite-web. SQLite data is continuously backed up to a
shared AWS S3 bucket so redeploys don't lose data.

---

## Files generated (in temp work dir, not user's source)

| File | Purpose |
|---|---|
| `Dockerfile` | Multi-stage build with Litestream + sqlite-web bundled |
| `litestream.yml` | Continuous WAL replication to S3 |
| `entrypoint.sh` | Restore on cold start, supervise app process |
| `app/api/admin/[...path]/route.ts` | Basic Auth proxy to sqlite-web on localhost:8081 |

Plus **patch** `next.config.*` to ensure `output: "standalone"`.
Plus **verify** `lib/db.ts` (or wherever `new Database(...)` is called) uses env-aware path.

---

## S3 configuration

| Setting | Value |
|---|---|
| Bucket | `zps-zdeploy-backup-apse-1` |
| Region | `ap-southeast-1` (Singapore) |
| Path prefix | `litestream/apps/{appName}/app.db` |

Credentials live on **the user's machine** at `~/.config/zdeploy-litestream-aws.env`,
format:

```
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
```

The skill **must check `~/.config/zdeploy-litestream-aws.env` exists** before deploying
this stack. If missing, tell the user:

> "Stack Next+SQLite cần file credentials AWS S3. Sếp đặt file
> `~/.config/zdeploy-litestream-aws.env` (chứa `AWS_ACCESS_KEY_ID` +
> `AWS_SECRET_ACCESS_KEY`) trước nha."

Then abort the deploy. Do NOT push deploy with empty AWS env vars — Litestream will
silently fail and data won't replicate.

---

## Generated `Dockerfile`

```dockerfile
# ── Stage 1: build ──
FROM node:22-slim AS builder

# Build tools for better-sqlite3 native addon
RUN apt-get update && apt-get install -y python3 make g++ && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY package*.json ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi
COPY . .
RUN npm run build

# ── Stage 2: runtime ──
FROM node:22-slim

# Install Litestream v0.3.13 (pinned — verified production-stable, native S3 support)
ADD https://github.com/benbjohnson/litestream/releases/download/v0.3.13/litestream-v0.3.13-linux-amd64.tar.gz /tmp/litestream.tar.gz
RUN tar -C /usr/local/bin -xzf /tmp/litestream.tar.gz && rm /tmp/litestream.tar.gz

# Install Python + sqlite-web for the admin browser
RUN apt-get update && apt-get install -y python3 python3-pip && rm -rf /var/lib/apt/lists/*
RUN pip3 install sqlite-web --break-system-packages

WORKDIR /app
RUN mkdir -p /data

# Next.js standalone output
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public

# Litestream config + entrypoint
COPY litestream.yml /etc/litestream.yml
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENV PORT=8080
ENV HOSTNAME=0.0.0.0
ENV DB=/data/app.db
EXPOSE 8080

ENTRYPOINT ["/entrypoint.sh"]
CMD ["node", "server.js"]
```

---

## Generated `litestream.yml`

```yaml
dbs:
  - path: /data/app.db
    replicas:
      - type: s3
        bucket: zps-zdeploy-backup-apse-1
        path: litestream/apps/{{APP_NAME}}/app.db
        region: ap-southeast-1
```

`{{APP_NAME}}` is substituted by the skill at generation time (slug from `.zdeploy.yml`
or `app create` result).

Litestream auto-reads `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` from the process
env — no inline credentials in YAML.

---

## Generated `entrypoint.sh`

```bash
#!/bin/bash
set -e

DB_PATH="/data/app.db"

# Litestream uses AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY from env vars
# (skill pushed them via `zdeploy envvar push` before deploy)
if [ -z "$AWS_ACCESS_KEY_ID" ] || [ -z "$AWS_SECRET_ACCESS_KEY" ]; then
  echo "[entrypoint] WARN: AWS credentials not set — Litestream will fail to authenticate"
fi

# Restore on cold start (empty bucket on first deploy → safe to ignore failure)
if litestream restore -config /etc/litestream.yml -if-db-not-exists -o "$DB_PATH" "$DB_PATH" 2>/dev/null; then
  echo "[entrypoint] Database restored from S3"
else
  echo "[entrypoint] No backup found in S3 (first deploy), starting fresh"
fi

# sqlite-web on localhost:8081 — only reachable via Next.js /api/admin/* proxy
sqlite_web "$DB_PATH" -H 127.0.0.1 -p 8081 --url-prefix /api/admin/browse --no-browser &

# Replicate continuously, exec the app under Litestream supervision
# IMPORTANT: "$*" (single string) — Litestream -exec expects one command, not args
exec litestream replicate -config /etc/litestream.yml -exec "$*"
```

---

## Generated `app/api/admin/[...path]/route.ts`

Copy from `web-8` reference (verified production):
[`/Users/lap15224/data/zps/dokploy-portal/web-8/app/api/admin/[...path]/route.ts`](../../../../data/zps/dokploy-portal/web-8/app/api/admin/%5B...path%5D/route.ts)

Key behaviour:
- Basic Auth gate (`DB_USERNAME`, `DB_PASSWORD` env vars)
- Catch-all proxy `/api/admin/*` → `http://127.0.0.1:8081/api/admin/*`
- Rewrites `Location` headers so redirects use the public URL, not internal `127.0.0.1`

---

## next.config patch

Skill must ensure `output: "standalone"`:

| State | Action |
|---|---|
| `output: "standalone"` already present | Skip |
| `output` set to a different value (e.g. `"export"`) | Warn user, ask permission to override |
| `output` missing | Patch — add the line via Edit tool |
| `next.config.*` doesn't exist | Generate minimal `next.config.ts`: `export default { output: "standalone" };` |

---

## lib/db.ts verification

Skill must grep for `new Database(`:

```bash
grep -rn "new Database(" --include="*.ts" --include="*.js"
```

For each match, check the path argument:
- ✅ `new Database(process.env.DB || "./app.db")` — env-aware, OK
- ⚠️ `new Database("./app.db")` or hardcoded — warn user:
  > "File `lib/db.ts` đang hardcode đường dẫn DB. Em cần Sếp đổi thành
  > `new Database(process.env.DB || "./app.db")` để container dùng được volume `/data`.
  > Sếp đổi giúp em hoặc cho em quyền edit file?"

Do NOT auto-edit user code — always ask.

---

## Env vars push (skill runs before deploy)

```bash
# Generate password (shown to user once, never persisted)
DB_PASS=$(openssl rand -hex 16)

# Source AWS credentials from local file
. ~/.config/zdeploy-litestream-aws.env

# Write env file
cat > /tmp/zdeploy-env-$$.txt <<EOF
DB=/data/app.db
PORT=8080
HOSTNAME=0.0.0.0
NODE_ENV=production
DB_USERNAME=admin
DB_PASSWORD=$DB_PASS
AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY=$AWS_SECRET_ACCESS_KEY
AWS_REGION=ap-southeast-1
EOF

zdeploy envvar push -a <appId> -i /tmp/zdeploy-env-$$.txt
rm /tmp/zdeploy-env-$$.txt

# Tell user the password ONCE
echo "🔐 SQLite admin login: admin / $DB_PASS"
echo "   (Lưu lại — không hiện lại lần sau, env vars trên server đã đặt rồi)"
```

---

## Volume mount (CRITICAL for data persistence)

`/data` must be a Dokploy volume — otherwise the SQLite file lives in the ephemeral
container layer and is lost on every redeploy (Litestream restore covers this, but the
restore round-trip adds startup latency and burns S3 reads).

After `app create`, skill should run:

```bash
zdeploy app volume create -a <appId> --name app-data --mount-path /data
```

If volume already exists (redeploy of existing app), `zdeploy app volume list -a <id>`
should show it. Skip if so.

---

## Deploy command

```bash
zdeploy app deploy --local -a <appId> --build-type dockerfile -y
```

Build is slow first time (~3-5 min — Python pip install + Litestream download). Subsequent
builds use Docker layer cache.

---

## Health check timing

Litestream cold-start restore from S3 can take 10-30s for larger DBs. Tell Dokploy to
wait:

```bash
zdeploy app update -a <appId> --healthcheck-start-period 60s
```

(If this flag doesn't exist on current CLI version, ask user to set it via Dokploy UI.)

---

## IAM policy (recommended scope)

The AWS user behind the Access Key should have **only** these permissions, scoped to
the bucket — least privilege for blast-radius containment:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::zps-zdeploy-backup-apse-1",
        "arn:aws:s3:::zps-zdeploy-backup-apse-1/litestream/*"
      ]
    }
  ]
}
```

Bucket is shared (other ZPS workloads may use other prefixes). Scope this user's IAM to
`litestream/*` prefix only — other workloads keep their own prefixes intact.

Do NOT use a root account access key. Do NOT grant `s3:*` or other-bucket access.

---

## Test fixture

```bash
# Fork web-8 and strip generated files
cp -r /Users/lap15224/data/zps/dokploy-portal/web-8 /tmp/test-nextjs-sqlite
cd /tmp/test-nextjs-sqlite
rm Dockerfile litestream.yml entrypoint.sh
rm -rf app/api/admin
# now run skill — expect 4 files re-generated, deploy success, /api/admin/browse/ login OK
```

Verify after deploy:
1. `curl https://<URL>/` → 200
2. `curl -u admin:<pass> https://<URL>/api/admin/browse/` → sqlite-web HTML
3. After 30s: `aws s3 ls s3://zps-zdeploy-backup-apse-1/litestream/apps/<appName>/` → `app.db` exists
4. Stop container 5min, start again → todo data persists (restore from S3 works)

---

## Risks

| Risk | Mitigation |
|---|---|
| Build OOM (better-sqlite3 native compile) | `node:22-slim` + `g++ make python3` adequate; if OOM, increase Dokploy build memory |
| AWS credentials missing on user machine | Skill aborts early with clear message |
| User uses Prisma SQLite | Warn — Prisma WAL handling diverges from Litestream expectation, may cause replication gaps. Suggest `better-sqlite3` |
| `lib/db.ts` at non-standard path | Skill grep recursively, ask user if multiple matches |
| `next.config` is `next.config.mjs` with ESM exports | Patch logic must handle `.js` / `.ts` / `.mjs` syntax variants |
| Build time 3-5min frustrates user | Tell user upfront: "Build lần đầu mất ~5 phút, lần sau nhanh hơn nhờ Docker cache." |
| AWS credentials in env vars = secret in Dokploy DB plain | Acceptable: Dokploy encrypts env at rest. Defer per-app IAM isolation to v2 |
| Bucket region mismatch — `region` in litestream.yml must match real bucket region | Verified `ap-southeast-1` matches `zps-zdeploy-backup-apse-1` |
| S3 egress cost on container restart (Litestream restore) | Acceptable for small DBs (~few MB). For >100MB, consider Cloudflare R2 (0 egress) in v2 |
