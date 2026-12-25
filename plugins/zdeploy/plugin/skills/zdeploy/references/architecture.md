# Architecture notes

Read this when the top-level workflow in SKILL.md doesn't quite fit the situation and you need to reason from first principles about what's going on.

## Two backend systems

`zdeploy` is a thin CLI on top of two services that look like one from the outside:

1. **Dokploy** (`https://zdeploy.zingplay.com`) — self-hosted PaaS, the thing that actually runs containers. The CLI talks to it via tRPC (`/api/trpc/<proc>`).
2. **Portal** (`https://deploy.zingplay.com`) — a ZPS-built layer on top of Dokploy. It handles things Dokploy doesn't: domain quota per user, access control modes (public/zps/private), ownership tracking, release versioning. The CLI talks to it via REST (`/api/sites/*`, `/api/projects/*`).

When a single command touches both (e.g. `zdeploy domain create` checks quota on the portal before calling Dokploy to create the domain), the CLI makes two API calls to two different hosts.

The tRPC layer is wrapped by a tiny helper in `src/api.js` — `api.q(proc, input)` for queries (GET with JSON in the query string) and `api.m(proc, input)` for mutations (POST with `{ json: input }` body). Both unwrap the tRPC envelope `result.data.json` on the way out. Knowing this is useful when you're reading the error in a failed deploy: `e.response?.data?.error?.json?.message` is the human-readable message, anything else is probably the envelope structure.

## App data model

Every deployable unit is an "application" with these key fields:

- `applicationId` — the primary ID the CLI uses everywhere (`-a` flag)
- `appName` — a slug used by the service-logs endpoint and as the container name on the host
- `sourceType` — `drop` (upload a zip), `github` (clone on server), `docker-image` (pull from registry)
- `buildType` — `nixpacks` | `dockerfile` | `heroku_buildpacks` | `paketo_buildpacks` | `static`
- `applicationStatus` — `idle` | `running` | `done` | `error`

An app always lives inside a `project` + `environment` pair (so a project can have dev/staging/prod environments with separate app instances).

## Port lives on the domain, not the app

This is the single most confusing thing about Dokploy. `application.update` has no `port` field. To change the port a user can reach on the app, you update the domain record:

```
domain.update { domainId, host, port, https, certificateType, ... }
```

Traefik sits in front of everything. When a request hits `my-app.zingplay.dev`, Traefik looks up the domain record, reads `port`, and forwards the request to `<container>:<port>`. That's it. The app itself doesn't know or care what its "public port" is — it just listens on whatever port its code decides, and the domain record has to match.

That's why `deploy --local` detects the port from the Dockerfile `EXPOSE` line and then updates the domain: the container internally listens on 8000, but the domain was pointing at 80, so Traefik was sending traffic to the wrong port.

## Two levels of permission

Dokploy has a two-layer permission model that's easy to confuse:

- `accessedProjects[]` — which projects a user can see in `project.all`. If a user's `accessedProjects` is empty and they're not an admin, `project.all` returns zero projects for them.
- `accessedServices[]` — which individual apps a user can read/update. Even if `accessedProjects` lets them see the project, `application.one` will return `UNAUTHORIZED` if the app isn't in `accessedServices`.

When a user reports "I can see the project but can't deploy", the likely cause is: they have `accessedProjects` but not `accessedServices` for this specific app. An admin needs to add them.

## Why `dropDeployment` sometimes "works" for users without permission

The `application.dropDeployment` endpoint on Dokploy doesn't check `accessedServices`. Only the read endpoints (`application.one`, `domain.byApplicationId`) do. This means a user who knows an `applicationId` can technically upload and trigger a build on an app they don't "have access to", even though the CLI will show warnings because the pre-flight `application.one` fails.

This is a Dokploy quirk, not a ZPS design choice. Don't rely on it — the warnings are real signals and the deploy can partially succeed in a confusing way. Fix the permissions instead.

## Service logs endpoint is admin-only

`/service-logs/<appName>` (which `zdeploy app rlogs` hits) is currently restricted to admin users on the Dokploy instance. A regular member will get `401 Unauthorized` even if they have `accessedServices` for the app. There's no workaround at the CLI level — escalate to admin.

## Configuration files

Two config files control everything:

- `~/.config/zdeploy/config.json` — global auth. `{ server, apiKey }`. Created by `zdeploy login`.
- `.zdeploy.yml` in the project working directory — app binding. `{ applicationId, projectId, environmentId }`. Created the first time the user sets up a project, either by running `zdeploy quickstart` (first-time wizard) or by passing `-y` to `deploy --local`. After it exists, every normal day-to-day command picks up the binding automatically — don't run `quickstart` again just to deploy or check logs.

The project file is optional — any command that takes `-a <id>` will work without a `.zdeploy.yml`. But for everyday use, having the file makes commands much shorter.

## Traefik and SSL

- Dokploy uses Traefik as its reverse proxy and TLS terminator.
- Adding a domain triggers a Traefik config reload a few seconds later (automatic, no explicit action).
- SSL certificates (Let's Encrypt) are issued automatically after the reload and DNS propagation — usually 30 seconds to 2 minutes for a newly added domain.
- If SSL isn't working after 5 minutes, check that the DNS A record actually points at the Dokploy server, and that port 80 is reachable for the HTTP-01 challenge.

## Nixpacks caching gotcha

Nixpacks is fast because it caches Docker layers aggressively. The trade-off is that it sometimes skips a `npm install` or `pip install` even after you've changed the lockfile, especially if the change is subtle (whitespace, order, a comment). If a new deploy doesn't seem to pick up code changes, run `zdeploy app redeploy -a <id>` — it sets `cleanCache: true` and rebuilds from scratch.

## Cloudflare integration

`zdeploy cf setup` stores CF credentials as env vars on a hidden Dokploy app (`_zdeploy-cf` in project `_zdeploy`). Only admin can set it up. Once set, any user can call `zdeploy domain auto` to create a CF DNS A record + Dokploy domain in one shot. The auto-generated subdomain format is `{project}-{app}.zingplay.dev` — functional but ugly, prefer `zdeploy domain create` with a chosen domain.
