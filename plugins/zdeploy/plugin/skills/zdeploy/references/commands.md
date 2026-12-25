# zdeploy commands reference

Every command has `--help` with the full flag list. This file is for lookup, not learning — it's ordered by task, not by UI.

All ID-taking flags accept `-a <applicationId>`, `-p <projectId>`, `-e <environmentId>`, `--domain-id <id>`, `--mount-id <id>`, `--db-id <id>`. All destructive commands accept `-y` to skip the confirmation prompt.

## Finding IDs from list output

You don't memorize IDs between sessions. Before using any `-a`, `-p`, `-e`, `--domain-id`, or `--mount-id` flag, run the matching list command and parse the ID from the output. The output is plain text (no `--json` flag), so parse with regex or token splits.

| Need | Command | Where in output |
|---|---|---|
| `projectId` | `zdeploy project list` | Last token on each line: `name (abc123...)` |
| `environmentId` | `zdeploy project info -p <id>` | Environment section |
| `applicationId` | `zdeploy app list` | Last token of the tree line |
| `domainId` | `zdeploy domain list -a <id>` | Last token (dim) |
| `mountId` | `zdeploy app volume list -a <id>` | Last token (dim) |

## Auth & version

```bash
zdeploy login                     # interactive — prompts for server + API key, saves to ~/.config/zdeploy/config.json
zdeploy verify                    # ping API to confirm your token works (safe for agents)
zdeploy update [--check]          # update CLI (pull + install); --check just reports
zdeploy --version                 # print current version
```

`login` prompts for anything not supplied via flags. If **both** `--server` and `--api-key` are passed, it skips the prompt and runs headless — but agents should still avoid driving it, because passing an API key through a tool call means the key ends up in the command string and, depending on how the harness logs commands, in the transcript. The safer pattern is always: if `verify` fails, ask the user to run `zdeploy login` themselves in their own terminal.

## Projects and environments

```bash
zdeploy project list
zdeploy project create -n <name> [-d <description>]
zdeploy project info -p <projectId>
zdeploy project delete -p <projectId> -y
zdeploy env list -p <projectId>
```

## Applications

```bash
zdeploy app list
zdeploy app info -a <applicationId>
zdeploy app create -p <projectId> -e <environmentId> -n "<display>" --app-name "<slug>" [-d <desc>]
zdeploy app stop -a <applicationId>
zdeploy app start -a <applicationId>
zdeploy app delete -a <applicationId> -y
```

## Deploying

```bash
# Local deploy — zip current directory, upload, build on server
zdeploy app deploy --local -a <applicationId> --build-type <type> [--no-cache] -y

# Valid build types: nixpacks | dockerfile | heroku_buildpacks | paketo_buildpacks | static

# Remote deploy — use the source already configured on the app (git/image)
zdeploy app deploy -a <applicationId>

# Clean rebuild — wipes nixpacks/Docker cache and starts fresh
zdeploy app redeploy -a <applicationId>
```

The `-y` flag on `deploy --local` is important for non-interactive use. It skips three confirmation prompts: "save binding to `.zdeploy.yml`?", "auto-fix domain port mismatch?", and "enable HTTPS on the domain?". Without `-y`, the CLI will block waiting for input the agent can't provide.

`--no-cache` exists on `deploy --local` but is rarely the right tool — `zdeploy app redeploy` is the idiomatic way to clear cache, and it also bumps `cleanCache: true` on the app record so Dokploy's build scheduler picks it up correctly. Use `--no-cache` only if you specifically need a one-shot cacheless build of a Docker image without touching the `cleanCache` flag.

When to use `redeploy` vs `deploy --local`:
- `deploy --local` is the default; it reuses cached layers and is fast
- `redeploy` is the fix when new code isn't applying — nixpacks caches layers too aggressively after changing dependencies or base images. Also use after changing volume mounts, Dockerfile base image, or buildpack versions. Note that `redeploy` does **not** re-upload source — it rebuilds from whatever was last uploaded. If the new code is on disk, run `deploy --local` instead.

### Build watching and timeouts

After upload, the CLI tails the deployment log via `deployment.all` polling and streams new lines. The watcher has a **hard 300-second cap**: if the build is still running at 5 minutes, the CLI prints `Timeout. Check dashboard.` and exits — but the build keeps running on the server. For slow builds (large `npm install`, first-time Docker layer populate, heavy CI), expect to fall through to the dashboard link printed at the top of the output, or run `zdeploy app logs -a <id>` afterward to check the final status. Don't retry the deploy on timeout — you'll just queue a second build behind the first.

## Logs

```bash
zdeploy app logs  -a <id> [-f]                             # build/deploy log
zdeploy app rlogs -a <id> [-t 100] [-s "pattern"] [-f]     # container stdout/stderr (alias: runtime-logs)
```

`-f` on `logs` follows the build log like `tail -f` while a deployment is still running. It self-exits when the deployment status leaves `running`/`queued`/`building`, so it's safe for agents to use on an active deploy.

`-f` on `rlogs` is **not safe for agents** — the runtime log has no terminal state, so the follow loop never exits on its own and the tool call will hang until killed. Always use the default one-shot mode (`-t 100` or similar) from an agent. Humans working in their own terminal can `-f` and Ctrl+C normally.

`rlogs` is the runtime container log — useful when the app built successfully but is crashing on startup. Note: the underlying `/service-logs/<appName>` endpoint is admin-only on the current Dokploy instance, so a regular member will get `401` even with `accessedServices` set. Escalate to admin if a user needs runtime logs they can't fetch themselves.

## Environment variables

```bash
zdeploy envvar pull -a <id> [-o .env]          # default output: .env
zdeploy envvar push -a <id> [-i .env]          # default input: .env
```

**Why this matters:** `deploy --local` never uploads `.env` files (they're in the CLI's hardcoded ignore list). So deployed apps have no environment variables unless you push them separately. Use `push` right after creating an app, or whenever the local `.env` changes. If an app crashes on startup with a `KeyError`/`undefined`/`ENOENT` on a variable name, this is usually why.

Both `pull` and `push` take any filename — for example, `-i .env.prod` to push a production-specific file, or `-o .env.remote` to pull without overwriting your local `.env`.

## Domains

```bash
zdeploy domain list -a <id>
zdeploy domain create -a <id> --domain <host> [--port <n>] [--https]
zdeploy domain update -a <id> --domain-id <id> [--port <n>] [--host <new>] [--https | --no-https] -y
zdeploy domain delete -a <id> [--domain-id <id>] -y
zdeploy domain check [--all]                 # quota; --all is admin-only
```

Domains carry the port. If the app listens on 8000 but the domain record says `port: 80`, traffic won't reach the container.

Two ways to fix a port mismatch:
- `zdeploy app deploy --local -a <id> -y` auto-fixes the domain port from the Dockerfile `EXPOSE` during the next deploy.
- `zdeploy domain update -a <id> --domain-id <id> --port <correct> -y` updates the routing immediately without rebuilding the image — use this when the image is already fine and only Traefik routing is wrong.

`domain update` only changes fields you explicitly pass. Any field you omit stays as-is. If the only domain on an app is unique, you can skip `--domain-id` and the CLI picks it automatically. You can also match by host: `zdeploy domain update -a <id> -d my-app.zingplay.dev --port 4000 -y`.

## Access control

Three modes, set on a per-app basis:

```bash
zdeploy app access get -a <id>
zdeploy app access set -a <id> --mode private --allow owner@vng.com.vn,b@vng.com.vn
zdeploy app access set -a <id> --mode zps
zdeploy app access set -a <id> --mode public                    # admin only
```

- `private` — **default for every new app (since 2026-10-05)**: only emails in the whitelist. The portal seeds the whitelist with the **owner's email only**. If the portal can't tell who owns the app, the whitelist starts **empty** = nobody can open it until someone adds an email (deliberately fail-closed).
- `zps` — any `@vng.com.vn` account authenticated via SSO. Was the default before 2026-10-05 — **no longer**.
- `public` — fully open, admin-only to set.

Changes take effect immediately — no redeploy needed, it's enforced at the portal layer.

**`--allow` REPLACES the whole whitelist** — it does not append. To add a colleague, run `access get` first and pass the current emails **plus** the new ones. Dropping the owner's email locks the owner out of their own app.

**Agents: never change the mode on your own.** A redirect to SSO, or a 403 for someone who isn't on the list, right after deploy is the default working as intended — not a deploy failure. Only run `access set` when the user explicitly asks to share the app, and confirm the exact emails / mode with them first. See "Access control — app mới mặc định Private" in SKILL.md.

## Volumes

```bash
zdeploy app volume list -a <id>
zdeploy app volume create -a <id> -n <volume-name> -p <container-path>
zdeploy app volume edit -a <id>              # interactive picker — avoid in agent context
zdeploy app volume delete -a <id> --mount-id <id> -y
```

`volume edit` opens an interactive picker for which mount to edit, then more prompts for the new name/path. An agent can't drive this — for programmatic changes, `delete` the old mount and `create` a new one instead.

After changing volumes, run `zdeploy app redeploy -a <id>` for the changes to take effect in the running container.

## Databases

```bash
zdeploy db list
zdeploy db <type> create -p <projectId> -e <envId> -n <name> \
    [--db-name <schema>] [--db-user <user>] [--db-password <pw>]
zdeploy db <type> delete --db-id <id> -y
zdeploy db <type> deploy --db-id <id>
zdeploy db <type> stop --db-id <id>
```

Types: `postgresql`, `mysql`, `mariadb`, `mongodb`, `redis`.

For all subcommands other than `list` and `create`, always pass `--db-id <id>` explicitly in agent context — otherwise the CLI opens an interactive picker. Get database IDs from `zdeploy db list` (last token on each line, dim). Different DB types use different ID field names internally (`postgresId`, `mysqlId`, etc.) but the CLI normalizes them under the `--db-id` flag.

## Config (bind local directory to app)

```bash
zdeploy config                   # interactive — DO NOT run from an agent
```

`.zdeploy.yml` in the project directory stores `{ applicationId, projectId, environmentId }`. It's created the first time, either automatically when you pass `-y` to `deploy --local`, or explicitly via `zdeploy quickstart`. After the file exists, routine commands (`deploy`, `logs`, `domain list`) pick up the binding without needing anything else.

Agents should **never** invoke `zdeploy config` or `zdeploy quickstart`/`zdeploy init` — all three open interactive pickers with no `-y` escape hatch. If the binding in `.zdeploy.yml` is stale (e.g. app was deleted on the server), the fix is to either (a) write the new `applicationId`/`projectId`/`environmentId` directly into `.zdeploy.yml` with the Write tool after looking them up via `project list` / `app list`, or (b) just pass `-a <id>` to every command until the user can re-bind themselves in their own terminal.

## Cloudflare (admin-only, interactive)

```bash
zdeploy cf setup                              # first-time DNS/token setup
zdeploy cf info
zdeploy cf delete -a <id>                     # delete DNS record + Dokploy domain
zdeploy domain auto -a <id> [--subdomain <name>] [--port <n>]
```

The subdomain auto-generator produces `{project}-{app}.zingplay.dev`, which tends to look ugly. Prefer setting a clean domain manually with `zdeploy domain create`.

## Skill (this skill itself)

```bash
zdeploy skill install            # install/update the Claude Code skill from the repo
zdeploy skill status             # show current skill version
```
