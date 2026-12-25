---
name: zdeploy
version: '2.5.1'
description: Deploy app lên ZPS ZingPlay Dokploy platform. Skill 3 mode tự routing theo project shape. (1) Compose mode (project có docker-compose.yml — multi-service stack) — full flow git provider login → compose create với suffix tên có ý nghĩa → env push → domain BEFORE deploy (1-shot build) → auto webhook. (2) CLI mode (single Dockerfile, không có docker-compose) — gitignore → app create → port detect → env push → build → domain. (3) HTTP mode (không Dockerfile + không compose, không cần CLI) — upload codebase qua portal HTTPS, server-side detect stack (HTML / React+Vite / Next.js+SQLite), gen Dockerfile + Litestream silent, subdomain auto. Cũng dùng cho logs, domains, ACL, debug, quota. Trigger Vietnamese phrases như "deploy lên zingplay", "đẩy app này lên", "ship cái này", "cho lên sóng", "lên prod", "build cái này lên", "deploy đi", "đẩy lên zps", "lên web giúp", "đẩy code này lên", "deploy compose", "deploy stack này", "đẩy multi-service", hoặc nhắc "zdeploy" / "dokploy" / "compose stack".
allowed-tools: Bash(zdeploy:*), Bash(bash:*), Bash(npm:*), Bash(node:*), Bash(zip:*), Bash(curl:*), Bash(open:*), Bash(xdg-open:*), Bash(nc:*), Bash(test:*), Bash(mkdir:*), Bash(rm:*), Bash(chmod:*), Bash(pwd), Bash(ls:*), Bash(cat:*), Bash(jq:*), Bash(openssl:*), Bash(basename:*), Bash(uname:*), Bash(powershell.exe:*), Bash(powershell:*), Bash(pwsh:*), Bash(cp:*), Bash(date:*), Bash(base64:*), Bash(command:*), Bash(git:*), Read, Write, Edit, Glob, Grep
---

# zdeploy — ZPS Deploy Assistant

Deploy projects to ZPS ZingPlay's self-hosted Dokploy platform. The skill auto-picks one of **three** modes based on project shape. All modes end at the same outcome: a running URL.

## Mode selection — run FIRST

```bash
test -f docker-compose.yml -o -f compose.yaml -o -f compose.yml && echo HAS_COMPOSE || echo NO_COMPOSE
test -f Dockerfile && echo HAS_DOCKERFILE || echo NO_DOCKERFILE
command -v zdeploy >/dev/null 2>&1 && echo HAS_CLI || echo NO_CLI
test -f .zdeploy.yml && echo HAS_BINDING || echo NO_BINDING
```

**Routing rule (check in order, first match wins):**

| Project shape | Mode | Requirement |
|---|---|---|
| Has `.zdeploy.yml` (folder already bound to an app) | **CLI mode** — redeploy that app (no Dockerfile → Phase 0.5 again, the temp copy carries `.zdeploy.yml`) | `zdeploy` CLI ≥ 2.0 |
| Has `docker-compose.yml` (multi-service) | **Compose mode** | `zdeploy` CLI ≥ 2.3.0 |
| Single `Dockerfile` (no compose) | **CLI mode** | `zdeploy` CLI ≥ 2.0 |
| Neither (HTML / React+Vite / Next+SQLite only) | **HTTP mode** | Shell only — no CLI needed |

**Compose mode wins over CLI mode** when both files present — compose is more expressive (multi-service, networks, volumes). User can override by saying "dùng Dockerfile chính, bỏ compose" → fall back to CLI mode.

**NO_CLI flow — offer to install + log in for the user (any mode that needs the CLI):**

When a task needs the `zdeploy` CLI but `command -v zdeploy` came back `NO_CLI`, help the
user get set up — but **ask at each step, never chain the whole thing automatically.** The
user should be able to say no at install, or at login, independently.

**Step 1 — offer to install.** Show the exact one-liner and wait for an explicit yes:

> "Chỗ này cần CLI `zdeploy` mà máy Sếp chưa có. Em cài giúp bằng 1 lệnh nhé:
> ```bash
> curl -sL https://deploy.zingplay.com/cli/install | bash
> ```
> Lệnh cần Node ≥ 18. Không cần `sudo` — nếu npm prefix cần quyền root, script tự chuyển
> sang cài vào `~/.npm-global` (trong home, không cần root). Sếp OK chạy không, hay tự cài
> theo [references/install.md](references/install.md)?"

On Windows (`uname -s` → `MINGW*`/`MSYS*`/`CYGWIN*`, or user is in PowerShell) offer the
PowerShell one-liner instead — `irm https://deploy.zingplay.com/cli/install.ps1 | iex` — which
needs no admin rights. Git Bash / WSL users can use the `curl … | bash` form. Fallback if the
portal is unreachable: `npm install -g git+https://...`. See
[references/install.md](references/install.md).

If it fails (no Node, permission, network) — surface the error, link install.md, and stop.

**Step 2 — offer to log in.** Only after install succeeds, and only if `zdeploy verify`
shows no valid session. Ask first — don't auto-run `zdeploy login`:

> "Cài xong rồi. Giờ cần đăng nhập một lần. Em chạy `zdeploy login` — nó tự mở browser
> để Sếp xác thực (SSO), xong tab tự đóng. Chạy luôn nha?"

If yes, run `zdeploy login`. It is a non-blocking browser-SSO flow (opens
`deploy.zingplay.com/cli-setup`, listens on a loopback port), so it does not hang the agent.
On a headless box (SSH, no DISPLAY) the browser won't open — tell the user to open the URL
the command printed, or fall back to `zdeploy login --manual` (paste server URL + API key).

If the user declines install or login, stop and let them finish manually — do not proceed
with a CLI task that will just fail on the next command.

**Edge cases:**
- No Dockerfile + stack is **not** HTML/React+Vite/Next.js+SQLite (e.g. Python, Go, raw Node) → HTTP mode returns `UNSUPPORTED_STACK`. Don't bounce this back to the user — switch to CLI mode and write the Dockerfile yourself by reading the codebase (see CLI-mode Phase 0.5 step 4b). Only ask the user to hand-write one if the project is genuinely unclear.
- User explicitly says "dùng Dockerfile của em" → respect them, use CLI mode even if file isn't at cwd root (might be in a subfolder, ask).
- Has CLI installed but no Dockerfile and stack is supported → still pick HTTP mode (simpler, no local templating) — **unless** `.zdeploy.yml` exists (first row wins).
- **One folder = one app = one mode.** Once a folder has been deployed in CLI mode, never send it through HTTP mode (or vice versa) — HTTP mode only knows its own `skill-easy-<folder>` project, so it creates a second project + `deploy-autogen-*` domain next to the CLI app (happened 3 times: 2026-09-07, 09-17, 10-14). If a CLI deploy *looks* broken (SSO redirect, 302/403, `access get` 404 right after `app create`), debug it in CLI mode — don't "retry" via HTTP mode. The portal now refuses this with `APP_EXISTS`.

Once mode is picked, jump to the matching section below.

---

## Compose mode

Use for multi-service stacks (docker-compose.yml). Full flow is inline below — read it carefully when mode = compose, especially the first time.

### Pre-flight (chạy 1 lần per machine)

```bash
zdeploy verify || zdeploy login           # Auth Dokploy (SSO browser, không hang)
zdeploy git list                          # Check git PAT đã add chưa
# Nếu chưa: zdeploy git login --host https://gitlab.zingplay.com --pat <PAT> --name gitlab-zps
```

PAT GitLab cần scope `api` (read repo + write hooks). User tự tạo trong GitLab → User Settings → Access Tokens.

### Bắt buộc HỎI USER 4 thứ trước khi chạy `compose create`

KHÔNG dùng default. Tên xấu xí sẽ phiền sau:

1. **Project** — `zdeploy project list` → user pick existing hoặc `zdeploy project create -n <name>` riêng.
2. **Service slug** (`-n`) — tên có ý nghĩa, sẽ thành container prefix. Vd `domain-monitor` → `domain-monitor-abc123-app-1`. **Cấm dùng** `app`, `service`, `test`, `myapp` chung chung. CLI sẽ exit nếu thiếu `-n`.
3. **Domain** (`-d`) — hostname. Phải tạo TRƯỚC deploy để chỉ build 1 lần (Dokploy inject Traefik labels lúc deploy, không phải runtime).
4. **Port** (`--port`) — port container app listen. Đọc từ `docker-compose.yml` (`expose:` hoặc `ports:`) — service nào sẽ route domain → service đó port nào.

### 1-shot deploy (recommended) — đúng 1 lệnh

```bash
cd ~/myproject  # repo có docker-compose.yml + .env
zdeploy compose create \
  --git https://gitlab.zingplay.com/<owner>/<repo> \
  --branch <branch> \
  -p <project-id> \
  -n <service-slug>                          \
  --env-file .env                            \
  -d <hostname.zingplay.dev> -s <service-name-trong-compose> --port <N>
# → tạo compose + bind git + push env + add domain + deploy
# → 1 LẦN BUILD DUY NHẤT (env + domain inject lúc generate compose-file)
# → save .zdeploy.yml ngay → các lệnh sau tự pick composeId
```

**Lưu ý 2 tên dễ nhầm:**
- `-n <service-slug>`: tên Dokploy compose service (= container name prefix). Vd `-n domain-monitor` → `domain-monitor-abc123-app-1`. Hỏi user chọn tên có ý nghĩa.
- `-s <service-name>`: tên service TRONG docker-compose.yml (vd `app`, `web`, `proxy`). Default `app`. Phải match đúng tên service nào trong stack sẽ nhận domain — nếu sai, Dokploy báo `Domain attached to service X which does not exist in the compose`.

### Webhook auto-deploy on git push

```bash
zdeploy compose webhook --auto-register
# CLI tự lookup PAT → POST /api/v4/projects/:id/hooks → push code = redeploy
```

### Domain added AFTER deploy (lỡ quên lúc create)

CLI tự detect compose đã deploy chưa:
- **Chưa deploy** (`idle`) → silent add domain, không warn (lần deploy đầu sẽ inject labels)
- **Đã deploy** (`done`/`error`) → warn + suggest `--apply`

```bash
# Compose chưa deploy: chỉ add, không warn
zdeploy domain create -c <compose-id> -s app -d host.com --port 3000 --https

# Compose đã deploy: cần --apply để auto-redeploy
zdeploy domain create -c <compose-id> -s app -d host.com --port 3000 --https --apply
```

### Lifecycle commands

```bash
zdeploy compose list                              # Liệt kê tất cả
zdeploy compose info                              # Detail compose hiện tại (đọc từ .zdeploy.yml)
zdeploy compose deploy / redeploy / stop / start  # Lifecycle
zdeploy compose logs -s <service-name> --tail 200 # Logs từng service trong stack
zdeploy compose env pull -o .env.bak              # Backup env trước khi sửa
zdeploy compose delete --delete-volumes -y        # Xóa hẳn (cẩn thận!)
```

### docker-compose.yml requirements

Stack PHẢI có `dokploy-network` external — Traefik route qua network này. Pattern chuẩn:

```yaml
services:
  app:
    build: .
    expose: ["3000"]      # KHÔNG dùng ports: (compose mode, Traefik route nội bộ)
    networks: [dokploy-network, default]

  mailhog:
    image: mailhog/mailhog
    networks: [default]    # service nội bộ chỉ cần default

networks:
  dokploy-network:
    external: true
  default:
```

Nếu repo dev chưa có `dokploy-network`, đề xuất tạo branch `deploy/dokploy` riêng (giữ `main` clean cho local dev), rồi `--branch deploy/dokploy`.

### Non-interactive (cho agent/CI)

TẤT CẢ lệnh compose support non-interactive khi pass đủ flags. Bắt buộc: `-p`, `-n`, `-d`, `--port`. Nếu thiếu `-n` → CLI exit + báo lỗi.

### Git URL conventions

| Host | Reach từ Dokploy sea-1 |
|---|---|
| `gitlab.zingplay.com` | ✅ HTTPS:443 OK |
| `gitlab.so.zingplay.com` | ❌ blocked (mạng) — KHÔNG dùng được |
| `github.com` | ✅ |
| `gitea.*` | tùy network — em check trước |

→ Nếu repo gốc ở `gitlab.so.zingplay.com`, hướng dẫn user **mirror** sang `gitlab.zingplay.com` rồi dùng URL `.zingplay.com`.

---

## CLI mode

This is the full guidance for the `zdeploy` CLI flow. Use when project has a `Dockerfile` (or user explicitly wants CLI).

### Before any task — three silent checks

Run these before diving into the user's actual request. They're cheap and catch the most common causes of wasted work.

1. **CLI is fresh.** `zdeploy update --check` — if there's a newer version, just `zdeploy update`. The CLI ships bugs often and older versions will fail in confusing ways.

2. **Session is authenticated.** `zdeploy verify`. On failure, run `zdeploy login` directly — since CLI v2.1.0 it's a browser-SSO flow (non-interactive, opens `deploy.zingplay.com/cli-setup` and listens on a loopback callback), so it does NOT hang the agent. The user just needs to complete the SSO in the browser tab that opens. If the SSO times out or the user is on a headless box (no DISPLAY, SSH-only), fall back to `zdeploy login --manual` and ask them to paste server URL + API key. Creds get saved to `~/.config/zdeploy-easy.env` (same file `auth.sh` writes), so HTTP mode and CLI mode share one credential store.

3. **Working directory is right.** `deploy --local` zips the current directory. If the context suggests the user isn't in a project folder — empty cwd, home directory, a monorepo root with multiple services — confirm the path with `pwd` and ask which folder they want deployed before zipping anything.

### The "deploy lên zingplay đi" flow (CLI)

Work through these phases, but use judgment — skip anything context already answers.

#### Phase 0.5 — Detect stack & auto-generate templates (non-tech users only)

**Skip this phase entirely** if the user has a `Dockerfile` (or explicitly says "use my Dockerfile") — go straight to Phase 1.

If the user just handed over a project folder without a Dockerfile and says something like "deploy lên zingplay" but you've still picked CLI mode (e.g. user wanted local control), the agent auto-detects the stack and generates template files instead of asking the user to write a Dockerfile.

1. Run the detection rules from [references/stack-detection.md](references/stack-detection.md). Supported stacks: HTML static, React+Vite, Next.js+SQLite.

2. Tell the user the detected stack + what will be generated, ask for confirmation before touching anything:
   > "Em phát hiện đây là project **{stack}**. Em sẽ tự generate Dockerfile (+ litestream.yml + entrypoint.sh nếu Next+SQLite), build và deploy. File sẽ tạo trong temp dir `/tmp/zdeploy-skill-<appName>/` để KHÔNG đụng vào source của Sếp. OK chứ Sếp?"

3. **For Next.js+SQLite ONLY (CLI mode only)**: verify `~/.config/zdeploy-litestream-aws.env` exists (`test -f ~/.config/zdeploy-litestream-aws.env`). The file must contain `AWS_ACCESS_KEY_ID=...` and `AWS_SECRET_ACCESS_KEY=...`. If missing, abort with:
   > "Stack Next+SQLite cần file credentials AWS S3. Sếp đặt file `~/.config/zdeploy-litestream-aws.env` (chứa `AWS_ACCESS_KEY_ID` + `AWS_SECRET_ACCESS_KEY`) trước nha."

> **Note:** This prerequisite applies **only to CLI mode** because the user generates the Dockerfile locally and Litestream credentials get baked into their own container. **HTTP mode does NOT need this** — the portal has shared Litestream credentials embedded server-side and injects them automatically. Never ask an HTTP-mode user for AWS keys.

4. Copy the user's project to `/tmp/zdeploy-skill-<appName>/` (including `.zdeploy.yml` if present, so a redeploy reuses the same app), then generate template files using the right reference:
   - HTML → [references/templates/dockerfile-html-static.md](references/templates/dockerfile-html-static.md)
   - React+Vite → [references/templates/dockerfile-react-vite.md](references/templates/dockerfile-react-vite.md)
   - Next.js+SQLite → [references/templates/dockerfile-nextjs-sqlite.md](references/templates/dockerfile-nextjs-sqlite.md) — also handles env var push (`DB_PASSWORD` + `GCS_KEY_JSON`) and volume mount

**4b. Stack ngoài 3 template trên (Python, Go, Rust, raw Node, Django, FastAPI, Flask,
Angular, Nuxt, SvelteKit, a Vite variant with a non-standard build…) — don't dead-end.**
For these, **a Dockerfile is required to deploy at all** — CLI mode builds from it, and there's
no template to fall back on. But that does NOT mean pushing the job onto the user. Tell them the
project needs a Dockerfile and offer to create it, then do it: read the codebase and write a
correct Dockerfile from your own knowledge.

> "Project này là **{stack}** — để deploy được thì cần có Dockerfile (build image rồi chạy).
> Em đọc code rồi tạo Dockerfile chuẩn giúp Sếp nha? File tạo trong temp dir để không đụng source."

Writing it yourself is almost always faster and friendlier than telling a non-tech user to "go
write a Dockerfile" — they usually can't, and that's the whole reason they're using this skill.
Only fall back to asking them if the project is genuinely too ambiguous to infer.

How to do it well:
- Identify the runtime + how the app starts: the manifest (`requirements.txt`/`pyproject.toml`,
  `go.mod`, `Cargo.toml`, `package.json` scripts), the entry file, and the start command.
- Pick a small official base image and pin a major version (`python:3.12-slim`, `node:20-alpine`,
  `golang:1.22` as a builder). Multi-stage when there's a build step (compiled langs, or a
  frontend that builds to static assets then gets served by nginx).
- `EXPOSE` the real listen port — read it from the code (`.listen(3000)`, `uvicorn --port 8000`,
  `PORT` env). The CLI's port auto-detect keys off this `EXPOSE`, so getting it right here makes
  Phase 3 just work.
- Copy the manifest first and install deps before copying the rest, so Docker layer-caching
  helps on redeploys. Don't bake secrets — those go through `envvar push` (Phase 3.5).
- Show the user the Dockerfile you wrote and what you inferred (runtime, port, start command),
  ask them to confirm before building — same "generate into `/tmp` temp dir, don't touch source"
  rule as the templates. If anything is ambiguous (no clear entry point, multiple services),
  ask one specific question rather than guessing.

This also covers the "index.html but it actually needs building" trap (a Vite/framework project
whose `index.html` points at `/src/main.tsx`): serving it as static gives a blank page, so treat
it as a build → nginx case and write the Dockerfile accordingly. See
[references/stack-detection.md](references/stack-detection.md) for the tell-tale signs.

5. `cd` into the temp work dir → continue with Phase 1+ from there. **After `app create`, copy `.zdeploy.yml` back to the user's original folder** (`cp /tmp/zdeploy-skill-<appName>/.zdeploy.yml <original-folder>/`) — it is the only binding between the folder and the app; deleting it with the temp dir makes the next deploy create a duplicate app. It holds only IDs (no secrets) and every zip path ignores it. Then cleanup the temp dir after deploy completes; leave it for inspection if deploy fails.

**For Next+SQLite**, after deploy success the agent must also tell the user about the SQLite admin browser URL + Basic Auth credentials — see [references/sqlite-browse.md](references/sqlite-browse.md) for the user-facing message format.

#### Phase 1 — Quick sanity check of what will get zipped

Before the upload, spend 30 seconds making sure nothing weird goes in the zip. The CLI already protects the common stuff — you don't have to teach the user how to write a full `.gitignore`.

**What the CLI does automatically:** A hardcoded DEFAULTS list always ignores `.env`, `.env.*`, `node_modules/`, `dist/`, `build/`, `.next/`, `.nuxt/`, `.venv/`, `__pycache__/`, `*.pyc`, `.DS_Store`, `*.log`, `.git/`, `target/`, and `.zdeploy.yml` — regardless of whether the project has any ignore file. For most projects, this is enough and you can skip ahead to Phase 2.

**What the CLI reads for extra rules:** In addition to the DEFAULTS, the CLI loads **one** ignore file, trying them in this order and stopping at the first one it finds: `.dokployignore` → `.zdeploy-ignore` → `.dockerignore` → `.gitignore`. So if a project has both `.dockerignore` and `.gitignore`, only `.dockerignore` takes effect for the deploy zip.

**When to intervene:** Glance at the project root. If you see large unusual files or folders that aren't in the DEFAULTS list — vendor binaries, datasets, backups, credentials in non-standard names, `coverage/`, `.parcel-cache/`, a `vendor/` folder — ask the user whether those should be excluded, and if yes, add them to the project's ignore file (create `.dockerignore` if one doesn't exist). Don't rewrite a file the user already has silently.

Template:
> "Em thấy trong project có folder `data/` khoảng 200MB và file `secrets.yaml` — mấy cái này không nằm trong danh sách ignore mặc định. Em thêm vào `.dockerignore` để không upload lên server nhé?"

Full rule set per project type and the exact DEFAULTS list: [references/gitignore.md](references/gitignore.md).

#### Phase 2 — Find or create the app on Dokploy

The `.zdeploy.yml` file in the current directory holds `{ applicationId, projectId, environmentId }` — it's the binding between the local folder and a Dokploy app.

- **If `.zdeploy.yml` exists** → read the `applicationId` from it. Verify the app still exists on the server with `zdeploy app info -a <applicationId>`. If that returns `NOT_FOUND` or 401, the app was deleted or the user lost access — tell the user and re-pick with `zdeploy app list` (don't run `zdeploy config`, which is interactive and will hang the agent).
- **If `.zdeploy.yml` doesn't exist** → ask the user for a project name and an app name once, then create both. Don't make them pick from a list — if they tell you names, look up the IDs yourself.

When creating:

```bash
# If project doesn't exist yet
zdeploy project create -n "<project-name>"

# Get projectId + environmentId from the list
zdeploy project list

# Create the app
zdeploy app create -p <projectId> -e <envId> -n "<display>" --app-name "<slug>"
```

The `<slug>` (`--app-name`) is the container name used on the host. Keep it lowercase, hyphens only. `<display>` is the human-readable label.

#### Phase 3 — Decide build type and port

The CLI is smart about build type detection — it reads `Dockerfile` in the cwd and, if the app was previously deployed with `buildType=dockerfile`, it picks Docker automatically. The only case where it becomes interactive is the **very first** `deploy --local` of a new app when a Dockerfile is present but the app's remembered `buildType` is still the `nixpacks` default. In that situation, the CLI asks "Detected Dockerfile — build with Docker instead of Nixpacks?" (default yes), and an agent will block on the prompt.

**Safe rule for agents: if there is any `Dockerfile` / `dockerfile` / `Dockerfile.prod` in the cwd, always pass `--build-type dockerfile` — every single deploy.** It's idempotent (harmless when the app already has `buildType=dockerfile` remembered) and it's the only way to guarantee the CLI never opens the "use Docker?" prompt and hangs. The agent has no way to know ahead of time whether this is the first deploy or the tenth, so always pass the flag instead of trying to be clever.

To keep the flow smooth:

- **`Dockerfile` in cwd** → always pass `--build-type dockerfile`.
- **No `Dockerfile`, has `package.json` / `requirements.txt` / `go.mod` / `Cargo.toml`** → the CLI defaults to nixpacks, no prompt. You can omit `--build-type`, or pass `--build-type nixpacks` explicitly — both work.
- **Ambiguous setup** (Dockerfile plus a `Procfile`, empty project root, monorepo where the service boundary isn't clear) → stop and ask the user before running anything.

Port detection is fully automatic and the agent doesn't need to drive it. The CLI runs `detectAppPort` during `deploy --local` with this priority:

1. **`EXPOSE` directive in the Dockerfile** — reads the last `EXPOSE` line (so multi-stage Dockerfiles with `EXPOSE` only in the final stage work correctly). Handles forms like `EXPOSE 80`, `EXPOSE 80/tcp`, `EXPOSE 80 443`, and `EXPOSE ${PORT:-3000}`.
2. **Base image fallback** — if no `EXPOSE` is present, the CLI reads the last `FROM` directive and looks up a known port by image name. Examples: `nginx`/`httpd`/`php` → 80, `node`/`express`/`nextjs`/`react`/`bun` → 3000, `python`/`flask`/`fastapi`/`uvicorn`/`gunicorn`/`django`/`deno` → 8000, `golang`/`java`/`tomcat`/`spring`/`vue` → 8080, `angular` → 4200, `ruby`/`rails` → 3000.
3. **Nothing detected** → the CLI skips the port auto-fix step and you'll need to set the port manually on the domain with `zdeploy domain update`.

When `-y` is set, `deploy --local` automatically writes the detected port (and enables HTTPS with Let's Encrypt) on any domains attached to the app, so mismatches get fixed on the next deploy without the agent doing anything. If you need to override or fix the domain port **without a full redeploy** — for example the build image is fine but Traefik is routing to the wrong port — use the dedicated update command:

```bash
zdeploy domain update -a <appId> --domain-id <id> --port <correct> -y
```

The same command also handles enabling HTTPS (`--https`), renaming a host (`--host`), and can be invoked with `-d <current-host>` to match by name instead of ID. Don't try to set port via `app update` — port lives on the domain record, not the app.

#### Phase 3.5 — Push `.env` to the app (if it exists)

Here's a subtle but important thing: `deploy --local` **never uploads `.env` files**. They're in the CLI's hardcoded ignore list for safety (so secrets don't end up baked into the image). But that means the deployed container starts with no environment variables, and the app will crash immediately on any `DATABASE_URL`, `API_KEY`, or similar lookup.

Env vars go through a separate command that stores them on the Dokploy app record:

```bash
zdeploy envvar push -a <applicationId> -i .env
```

Run this **before** the first deploy, or any time the local `.env` changes. If the project has multiple env files (e.g. `.env.prod`, `.env.staging`), use `-i .env.prod` to pick the right one. If the project has no `.env`, skip this phase.

If a previous deploy has already pushed the env vars and nothing has changed, you can skip this too — the values are persisted on the server.

#### Phase 4 — Run the deploy

One non-interactive command:

```bash
zdeploy app deploy --local -a <applicationId> --build-type <detected> -y
```

The `-y` flag does three important things: it skips the "save `.zdeploy.yml`?" prompt, it auto-fixes domain port and HTTPS if they're wrong, and it keeps the CLI from blocking on any other confirmation. Without it, the CLI will hang waiting for a keystroke that can never come.

Watch the build log stream in the output. When the run ends with `status: done`, move to Phase 5. When it ends with `error`, jump to [references/debug.md](references/debug.md) and read the build log carefully before retrying anything — most failures point at a specific fix.

#### Phase 5 — Set up the domain (if needed)

After a successful deploy, check `zdeploy domain list -a <id>`:

- **Already has a domain** → tell the user the URL. Confirm it has HTTPS. Mention that by default only they can open it (app mới mặc định Private — see "Access control" below). Done.
- **No domain yet** → ask which domain they want (e.g. `my-app.zingplay.dev`), then:

```bash
zdeploy domain create -a <id> --domain <host> --port <detected-port> --https
```

**DNS is NOT instant — wait, don't "fix" it.** `*.zingplay.dev` has no wildcard; the A record is created automatically by the platform's DNS sync **~1–2 minutes after** `domain create`. Until then the host is NXDOMAIN — that is normal, not a permission problem.
- Don't open / `curl` the URL right away: an early lookup makes the user's machine cache NXDOMAIN (up to ~30 min) even after the record exists.
- Poll a public resolver instead, every 15s for up to 3 min: `dig +short <host> @1.1.1.1` (Windows: `Resolve-DnsName <host> -Server 1.1.1.1`). Tell the user "DNS đang được tạo, khoảng 1–2 phút".
- If the local browser still fails after `dig @1.1.1.1` answers → local negative cache: `sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder` (macOS) / `ipconfig /flushdns` (Windows), or just wait.
- **Never** run `zdeploy cf …` to create the record (admin-only — a member gets "Cloudflare not configured / Permission denied", which is not a missing grant) and **never** switch to HTTP mode to "get a working URL" — that forks a second project + domain (khoand2, 2026-10-14: switched 10s after the record had been created).
- Still no record after 3 min → escalate to `@linhtn5_zps` with the host name.

Traefik reloads a few seconds later and Let's Encrypt issues the cert within a couple minutes.

**If `domain create` fails with `Domain limit reached (N/M)`**, the user has hit their per-account domain quota (default 5, enforced at the portal layer). Run `zdeploy domain check` to show the current usage — if the user genuinely needs another domain, tell them to ping `@quanndm_zps` or `@linhtn5_zps` to raise the quota. Don't try to work around it by deleting old domains without asking; they may still be in use.

**For non-tech users (Phase 0.5 was active)**: don't ask the user which domain — auto-generate one. Use the timestamp-based reuse algorithm from [references/subdomain-autogen.md](references/subdomain-autogen.md). On first deploy, generate `deploy-autogen-{unix-ts}.zingplay.dev`. On every redeploy of the same app, reuse the existing domain so user-shared links don't break.

#### Phase 5.5 — Ask whether the app needs to keep its data

By default every file written inside the container is wiped on redeploy / restart — that's standard Docker behavior. Non-tech users don't know this and will panic when they re-upload the app and see uploaded images / SQLite DB / generated files vanish. The skill must ask proactively.

**Skip this phase when**:
- The app already has a volume mount (`zdeploy app volume list -a <id>` returns ≥ 1 entry) — already set up
- Phase 0.5 (Next.js+SQLite) ran — the template already attached a `/data` volume

**Otherwise, always ask after Phase 5**, in the simplest possible tone, without using the words "volume", "mount", or "persistent":

> "App có cần giữ data không Sếp? (kiểu ảnh user upload, database SQLite, hoặc file gì cần lưu để lần sau redeploy không bị mất)
>
> - Có → em tạo chỗ lưu cho app, mặc định ở `/data` trong container
> - Không → bỏ qua, mỗi lần redeploy data sẽ bị reset"

If the user says yes but isn't sure where the app writes data, ask one soft follow-up:

> "App của Sếp ghi data ra đâu vậy? (em đoán `/app/uploads`, `/app/db`, hoặc folder nào do code app tự đặt). Nếu không biết em để mặc định `/data`, Sếp config app trỏ vào đó cũng được."

Then run:

```bash
zdeploy app volume create -a <id> -n data -p <path>
zdeploy app redeploy -a <id>
```

After it succeeds, confirm with the user:

> "OK, em đã gắn chỗ lưu data ở `<path>`. Từ giờ data ghi vào folder này sẽ không mất khi redeploy. Cần đổi path thì Sếp nhắn em."

**Proactive trigger phrases** (run this phase even if the user is past deploy): "data của em bị mất", "mỗi lần deploy lại là mất hết", "ảnh upload không còn", "DB bị reset", "muốn lưu file", "không muốn mất data".

#### Phase 6 — User wants to change the domain

When the user says things like "đổi domain thành X", "đổi tên URL", "rename host", or "tao muốn URL khác" after a successful deploy, this is a separate workflow — **not a redeploy**, just a Traefik routing update.

```bash
# 1) See current domains
zdeploy domain list -a <id>

# 2) Update host (and HTTPS if it's a new hostname needing a fresh cert)
zdeploy domain update -a <id> --domain-id <id> --host <new-host> --https -y
```

If the app only has one domain, omit `--domain-id` — the CLI picks it automatically. You can also match by current host: `zdeploy domain update -a <id> -d <old-host> --host <new-host> --https -y`.

After the update, Traefik reloads within seconds and Let's Encrypt issues a fresh cert within a couple of minutes for new hostnames. Tell the user the new URL and note that HTTPS may take ~2 min to come live.

**For HTTP-mode users** asking to change the auto-generated domain → escalate to CLI mode (see HTTP mode Step 5 below).

### Non-deploy CLI workflows

The rest of the CLI is covered in [references/commands.md](references/commands.md) — full flag sets and the exact syntax. The common flows:

- **Debugging a failed deploy** (logs, errors, permissions) → [references/debug.md](references/debug.md)
- **Code changes aren't applying** → `zdeploy app redeploy -a <id>` clears the nixpacks cache
- **Domains** → `zdeploy domain list|create|update|delete|check` (use `update --host <new>` to rename, `update --port <n>` to fix routing)
- **Persistent data / volumes** → `zdeploy app volume list|create|delete -a <id>` then `zdeploy app redeploy -a <id>` to apply
- **Access control** (private = default cho app mới / zps / public) → `zdeploy app access get|set -a <id>` — đọc mục "Access control — app mới mặc định Private" trước khi `set` bất cứ thứ gì
- **Env vars** → `zdeploy envvar pull|push -a <id> -i/-o <file>`
- **Logs** → `zdeploy app logs` for build, `zdeploy app rlogs` for runtime stdout/stderr

### The non-interactive rule (CLI mode)

The agent has no terminal — if a command opens a prompt, it will block until the process is killed. Always pass flags that skip prompts:

- `-a <applicationId>` instead of letting the CLI pick
- `-y` for any command that has a confirmation step
- `--build-type <type>` for `deploy --local` when a Dockerfile is present
- Full `-p`, `-e`, `-n`, `--app-name` for `app create`
- `--db-id <id>` for every `db <type> delete|deploy|stop` subcommand

**Commands that are interactive-only — never invoke these from an agent.** They open prompts with no flag escape, so running them will hang the tool call until it's killed:

- `zdeploy login` — prompts for server URL and API key. If `verify` fails, ask the user to run this themselves.
- `zdeploy quickstart` / `zdeploy init` — 6-step wizard with multiple prompts. Useful for humans, deadly for agents. Use the individual commands (`project create`, `app create`, `envvar push`, `app deploy --local`, `domain create`) instead.
- `zdeploy config` — interactive list picker to re-bind `.zdeploy.yml`. If the binding is stale, fix it by writing the new IDs to `.zdeploy.yml` directly with the Write tool, or pass `-a <id>` to every command until the user can re-bind themselves.
- `zdeploy app volume edit` — picker + prompts for new name/path. For programmatic edits, `delete` the old mount and `create` a new one in two separate calls (warn the user first if the volume holds data).
- `zdeploy cf setup` — admin-only, interactive wizard for the first-time Cloudflare token/zone setup. Escalate to `@quanndm_zps` or `@linhtn5_zps`. (`zdeploy cf info` is admin-only but non-interactive — safe to run if the user is an admin.)
- `zdeploy domain auto` — no `-y` flag and prompts to confirm the generated subdomain. Use `zdeploy domain create` with an explicit host instead.

If a command has already hung, there's no way to Ctrl+C from inside the agent — kill the process and restart with the right flags.

---

## HTTP mode

Server-side deploy pipeline for projects without a `Dockerfile`. Skill is a thin HTTP client: zip the cwd, POST to the portal's `/api/deploy/from-skill` endpoint, stream the SSE progress back to the user. Portal does all the real work (stack detection, Dockerfile generation, Litestream config, build, domain).

### Local prerequisites (HTTP mode)

**The ONLY local prerequisite is auth** (`~/.config/zdeploy-easy.env`, set up automatically by `auth.sh`/`auth.ps1` on first run).

**Do NOT ask the user for**:
- AWS / S3 credentials (Litestream backup) — portal has shared creds embedded server-side; for HTTP mode users this is **completely transparent**, even for the Next.js+SQLite stack.
- Dockerfile content / stack hints — portal auto-detects.
- Domain choice — portal auto-generates `deploy-autogen-{ts}.zingplay.dev` and reuses it on redeploy.
- Anything in `~/.config/zdeploy-litestream-aws.env` — that file is for CLI mode only.

If a tech-prereq prompt feels necessary, it usually means CLI-mode logic is leaking into HTTP-mode flow. Re-read this section and pick defaults instead.

### Behavioral rule (HTTP mode = non-tech default)

HTTP mode users are typically non-tech. Minimize questions: pick sensible defaults and proceed. Acceptable to ask:
- "Em deploy folder `$(pwd)` đúng chứ Sếp?" (one cwd confirm before zipping — Step 1)
- One-liner if browser SSO doesn't auto-open ("mở URL này trong browser nha")

Not acceptable:
- Asking the user to set up AWS / S3 / cloud creds.
- Asking them to write or edit Dockerfile / package.json / config.
- Asking which domain they want (auto-generate it).
- Asking which stack they're on (portal detects).
- Multi-option menus ("Sếp chọn cách 1 hay cách 2"). If you find yourself drafting one, pick the simpler default and just do it.

If a real fork-in-the-road comes up (e.g. zip already 50MB and you can see why), describe what you'll do and proceed unless the user objects.

### HTTP mode flow

#### Step 0 — Detect OS (chọn nhánh script)

Detect OS once, remember the result for Step 2 + 3:

```bash
uname -s
```

**Quy tắc chọn:**
- `Linux` / `Darwin` → use `.sh` via `bash <path>`.
- `MINGW*` / `MSYS*` / `CYGWIN*` (Claude Code on Windows host via Git Bash) → use `.ps1` via `powershell.exe -ExecutionPolicy Bypass -File <path>`.

Logic 2 phiên bản giống hệt nhau — chỉ là port shell khác. Không có khác biệt behavior.

#### Step 1 — Confirm cwd with user (one sentence)

> "Em sẽ zip toàn bộ folder `$(pwd)` và upload lên zingplay để deploy.
> Portal tự detect stack + gen Dockerfile. OK chứ Sếp?"

Wait for ack. If user says "không phải folder này" — ask where, `cd` first.

#### Step 2 — Ensure auth creds are set up

**macOS / Linux:**
```bash
bash ~/.claude/skills/zdeploy/scripts/auth.sh
```

**Windows (Git Bash):**
```bash
powershell.exe -ExecutionPolicy Bypass -File "$USERPROFILE\.claude\skills\zdeploy\scripts\auth.ps1"
```

This is idempotent:
- If creds file (`~/.config/zdeploy-easy.env` on Unix, `%USERPROFILE%\.config\zdeploy-easy.env` on Windows) exists → returns immediately
- Else → opens browser to `/cli-setup`, captures callback (Unix: `nc` localhost listener; Windows: `System.Net.HttpListener`), exchanges one-time token for creds, saves with restricted ACL/permissions

If it prints `Auth timeout` or `Open this URL: …` (browser didn't auto-open):
tell the user to open that URL manually in their browser, then re-run the skill.

#### Step 3 — Run the deploy

**macOS / Linux:**
```bash
bash ~/.claude/skills/zdeploy/scripts/deploy.sh
```

**Windows (Git Bash):**
```bash
powershell.exe -ExecutionPolicy Bypass -File "$USERPROFILE\.claude\skills\zdeploy\scripts\deploy.ps1"
```

Script writes one JSON event per line to stdout (parsed from the SSE stream).
Read line-by-line and translate to a user-friendly Vietnamese message. Event schema:

| `type` | Important fields | User-facing msg template |
|---|---|---|
| `upload` | `msg`, `bytes` | "📦 Đã upload zip ({bytes} bytes)" |
| `detect` | `stack`, `port`, `packageManager` | "🔍 Stack: {stack}, port {port}" |
| `warn` | `stage`, `msg` | "⚠️ {msg}" (non-fatal, continue) |
| `inject` | `files` | "🔧 Portal đã inject {files.length} file template" |
| `app` | `appName`, `created` | `created` ? "🆕 Tạo app mới `{appName}`" : "♻️ Reuse app `{appName}`" |
| `env` | `keys` | "🔐 Đã push {keys.length} env vars" |
| `build` | `msg` | "🏗️ {msg}" (multiple events, just echo) |
| `deploy` | `msg` | "🚀 {msg}" |
| `domain` | `url`, `reused` | `reused` ? "🌐 Reuse URL: {url}" : "🌐 URL mới: {url}" |
| `done` | `url`, `admin?` | Final success message (see below) |
| `error` | `code`, `stage`, `msg` | See error table below |

#### Step 4 — Final message to user

On `done` event, format like this (adapt to stack):

```
✅ Deploy xong rồi nha Sếp!

🌐 URL: {url}
   (Cloudflare proxy + Let's Encrypt cert sẽ ready trong ~2 phút)

[nếu Next+SQLite:]
🔐 SQLite admin browser: {admin.url}
   - User: admin
   - Pass: {admin.pass}
   ⚠️ Lưu lại mật khẩu — không hiện lại lần sau, cũng không lấy lại được.

🔒 Mặc định chỉ Sếp vào được (Private). Muốn chia sẻ cho ai thì báo em email,
   hoặc mở cho cả công ty (mọi tài khoản @vng.com.vn) — em đổi giúp.

Lần deploy sau cùng app này em sẽ reuse URL trên.
```

#### Step 5 — User wants to change the domain (escalate to CLI)

HTTP mode **does not** support custom domains — the portal always assigns `deploy-autogen-{ts}.zingplay.dev` and there's no API surface to rename it. If the user asks "đổi tên domain thành X" / "tao muốn URL custom" after deploy, escalate to CLI mode:

> "Domain auto-gen của HTTP mode không đổi được Sếp ơi. Để custom domain (như `my-app.zingplay.dev`), Sếp cần cài CLI `zdeploy` rồi chạy:
>
> ```bash
> zdeploy login        # nhập server URL + API key
> zdeploy domain list -a <appId>
> zdeploy domain update -a <appId> --domain-id <id> --host <new-domain> -y
> ```
>
> Hướng dẫn cài CLI: xem [references/install.md](references/install.md). Sau khi cài xong em hỗ trợ tiếp được."

Tell the user `<appId>` is from the `app` event in the just-completed deploy stream (or they can find it via `zdeploy app list` after auth). Don't try to invoke `zdeploy` on their behalf if it's not yet installed.

### HTTP mode — Error code → user message

| `code` | Message template |
|---|---|
| `HAS_DOCKERFILE` | "Project có Dockerfile — em chuyển qua CLI mode nha" (skill should already have routed to CLI mode) |
| `APP_EXISTS` | Folder này đã có app (deploy bằng CLI mode trước đó). **Không** đổi tên folder để lách, **không** tạo app mới khi user chưa nói rõ. Báo user app + domain có sẵn trong `msg`, rồi redeploy chính app đó bằng CLI mode (`applicationId` có trong `msg` hoặc `.zdeploy.yml`; không có Dockerfile → Phase 0.5). Chỉ khi user khẳng định đây là app khác mới đổi tên folder. |
| `UNSUPPORTED_STACK` | Stack ngoài 3 loại HTTP mode auto-detect (HTML / React+Vite / Next.js+SQLite). Để deploy được thì project **bắt buộc phải có Dockerfile** — nhưng đừng bắt user tự viết. Chủ động đề nghị: "Project này (vd Python/Go/…) cần có Dockerfile mới build & deploy được. Em đọc code rồi tạo Dockerfile chuẩn giúp Sếp nha?" Nếu OK → switch CLI mode, tự viết Dockerfile theo Phase 0.5 bước 4b, rồi deploy. |
| `NO_ZIP` | "Upload fail — em thử lại nhé?" (retry once) |
| `NO_FILES` | "Folder rỗng sau khi apply ignore — Sếp check lại folder có code không?" |
| `ZIP_TOO_LARGE` | "Zip quá 50MB ({size}MB). Sếp kiểm tra `.dockerignore` có bỏ `node_modules`, `.git`, `dist` không?" |
| `APP_CREATE` | "Tạo app fail — chắc có issue với Dokploy. Sếp ping @linhtn5_zps" |
| `BUILD_ERROR` | Event carries `logTail` (last ~40 lines of the build log) — read it, find the real error line, and explain it to the user in plain words with a concrete fix (e.g. missing script, TypeScript error, wrong Node version). Don't tell them to open Dokploy UI (they can't) and don't escalate before reading `logTail`. Only if `logTail` is absent: "Build fail, em chưa đọc được log — Sếp ping @linhtn5_zps kèm app ID." |
| `BUILD_TIMEOUT` | "Build quá 10 phút — chắc có vấn đề. Sếp kiểm tra Dockerfile / deps có lạ không?" |
| `DOMAIN_ERROR` | "Cấp domain fail. Sếp ping @linhtn5_zps" |
| `INTERNAL` | "Lỗi server portal. Sếp ping @linhtn5_zps để check log" |

Any other code: echo `msg` verbatim, suggest pinging `@linhtn5_zps`.

### HTTP mode — NEVER do

- **Edit user's source files.** Skill chỉ zip + upload, không inject local. Mọi template generation đều xảy ra server-side — user's git worktree stays clean.
- **Save credentials to git-tracked paths.** Creds live in `~/.config/zdeploy-easy.env` (Unix, chmod 600) hoặc `%USERPROFILE%\.config\zdeploy-easy.env` (Windows, ACL restricted to current user) — luôn ngoài repo scope.
- **Retry on `DOMAIN_QUOTA` automatically.** Escalate to admin.
- **Deploy a folder that was already deployed in CLI mode** (has `.zdeploy.yml`, or the agent ran `zdeploy app create` for it earlier in the session). That forks a second project + domain. Redeploy the existing app in CLI mode instead.

### HTTP mode — Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `auth.sh` / `auth.ps1` prints "Auth timeout" | Browser didn't auto-open OR user didn't complete SSO in 5min | Copy URL the script printed into browser manually, complete SSO, re-run skill |
| `nc` version conflict (BSD vs GNU) | macOS uses BSD `nc`, some Linux uses GNU | Both `nc -l <port>` syntaxes work in `auth.sh`; on Windows, `auth.ps1` uses `HttpListener` (no `nc` dependency) |
| Windows: `auth.ps1` báo "running scripts is disabled" | ExecutionPolicy chặn `.ps1` | Skill đã pass `-ExecutionPolicy Bypass` — nếu vẫn fail, có thể do AppLocker (escalate to admin) |
| Windows: port 51100-51104 đều in-use | App khác đang giữ port (hiếm) | Đóng session skill khác, hoặc reboot — script sẽ retry tự động lần chạy sau |
| Windows: `$USERPROFILE` không expand trong bash command | User chạy lệnh ngoài Git Bash (e.g. cmd.exe) | Skill chạy qua Bash tool của Claude Code → `$USERPROFILE` luôn có sẵn từ Git Bash. Nếu user chạy tay phải dùng `%USERPROFILE%` (cmd) hoặc `$env:USERPROFILE` (PS native) |
| Zip > 50MB even with ignores | Build artifacts in repo (`.next`, `dist`) | Check `.dockerignore` / `.gitignore` — skill defaults exclude common paths but not all |
| Browser opens but page stuck loading | portal-dev not running | `ssh openclaw-vn-vm-17 "docker ps \| grep dokploy-portal"` — restart if down |
| SSE stream cuts mid-build | Network blip | Skill auto-ends at `close()`; user can chat "deploy lại" to retry (deploy.sh / deploy.ps1 is idempotent via reuse-app logic) |

---

## Access control — app mới mặc định Private (cả 3 mode)

Từ **2026-10-05**, mọi app mới tạo (web portal, CLI, compose, HTTP mode) đều ở mode **`private`** với whitelist **chỉ có email owner**. Trước đó mặc định là `zps` — nếu tài liệu cũ hay trí nhớ của em nói "zps là default" thì nó đã **sai**.

Rules cho agent:

1. **Không bao giờ tự đổi access mode.** Ngay sau deploy, mở URL bị redirect sang SSO, `curl` ra 302, hay đồng nghiệp bị 403 → đó là **mặc định đang chạy đúng**, KHÔNG phải lỗi deploy. Không "sửa" bằng `access set --mode zps`. Health check thì đọc `zdeploy app rlogs` / status container, đừng dựa vào HTTP code của URL public.
2. **Chỉ `access set` khi user yêu cầu rõ ràng** ("cho anh X vào", "share cho team", "mở cho cả công ty"). Hỏi lại đúng email / đúng mode trước khi chạy.
3. **`--allow` thay thế cả danh sách, không cộng thêm.** Muốn thêm người: `zdeploy app access get -a <id>` → lấy list hiện tại → `access set --mode private --allow <list cũ>,<email mới>`. Luôn giữ email owner.
4. **`zps` (mọi tài khoản @vng.com.vn) chỉ khi user nói rõ** muốn mở cho cả công ty. `public` chỉ admin set được — đừng đề xuất trừ khi user hỏi.
4b. **`access get` trả 404 / "Site not found" ngay sau `app create`** = app chưa gắn domain nên portal chưa có site (sync nhận app ~1 phút sau khi có domain). Không phải deploy lỗi — gắn domain, đợi 1 phút rồi thử lại; tuyệt đối không deploy lại bằng mode khác.
5. **Chính owner bị chặn** (403 dù đã đăng nhập) → `access get`: nếu whitelist rỗng hoặc thiếu email owner (app không xác định được owner, vd tạo bằng tài khoản admin), báo user và đề nghị thêm email của họ — hỏi trước khi set.

## Common knowledge (both modes)

- **Stack auto-detection rules** (HTML / React+Vite / Next.js+SQLite signatures) → [references/stack-detection.md](references/stack-detection.md)
- **Subdomain auto-generation algorithm** (timestamp-based, reusable per app) → [references/subdomain-autogen.md](references/subdomain-autogen.md)
- **SQLite admin browser setup** (Next+SQLite stack) → [references/sqlite-browse.md](references/sqlite-browse.md)
- **Architecture overview** (Dokploy + ZPS portal layer + Traefik) → [references/architecture.md](references/architecture.md)

## When to escalate to an admin

Some things neither mode can fix. Don't spend time working around them — tell the user to contact `@quanndm_zps` or `@linhtn5_zps`:

- Domain quota increase
- Adding a user to an app's `accessedServices`
- Freeing disk on the Dokploy server after `no space left on device`
- Bringing `deploy.zingplay.com` back up
- Restoring from a volume backup
- First-time Cloudflare credential setup

## When things still don't make sense

If a situation doesn't match the workflows above and the user isn't getting anywhere, read [references/architecture.md](references/architecture.md). It explains how Dokploy and the ZPS portal relate, why port lives on the domain record (not the app), the difference between project-level and service-level permissions, and the Traefik routing path. Understanding the architecture usually makes an unclear situation clear.
