# Debugging failed deploys

When a deploy finishes with `status: error` or the app is crashing, don't retry blindly. Read the logs, understand what broke, then tell the user what to do next.

## Log sources

There are three distinct log streams, and they answer different questions.

### Build log — `zdeploy app logs -a <id> -f`

This is nixpacks/Docker build output. Read it when:
- `deploy --local` or `redeploy` finished with `status: error`
- You want to see why the image couldn't be built

The build log follows the shape `#N [step name]` for each Docker layer, with command output interleaved. Errors are usually in the last 20–50 lines before the `ERROR` marker.

### Runtime container log — `zdeploy app rlogs -a <id>`

This is stdout/stderr from the running container. Read it when:
- The build succeeded but the app is crashing on startup
- The app is running but responding incorrectly
- You need to see recent application logs (requests, errors, warnings)

Flags:
- `-t 100` — tail 100 lines (default 100)
- `-s "error"` — server-side filter, only return lines containing "error"
- `-f` / `--follow` — follow mode, polls every 2s. Don't use this from an agent — it never exits on its own and will hang the tool call. Default (one-shot tail) is what you want.

The service-logs endpoint (`/service-logs/<appName>`) is admin-only on the current Dokploy instance. A regular member with `accessedServices` on the app will still get `401 Unauthorized` — this is a Dokploy quirk, not a CLI bug. See [architecture.md](architecture.md#service-logs-endpoint-is-admin-only) for the details and workaround (escalate).

**If `rlogs` returns empty / "no logs found" / 404 when the app is clearly running**: do NOT guess at a container/service name. The portal-side service name is `<slug>-<random>` (e.g. `bookstore-pbppxr`) and is not always derivable from the app's display name — guessing leads to hallucinated names and wasted debugging. Tell the user:

> "Em không thấy container logs cho app này — service name có thể khác với tên hiển thị. Sếp ping `@quanndm_zps` hoặc `@linhtn5_zps` để check tên container service nhé."

Don't try `docker ps`, don't ssh, don't fabricate a service name from the display label. Just escalate.

### Deployment history — `zdeploy app info -a <id>`

Shows the app's current status and recent deployment metadata. Use this for a quick "did the last deploy succeed" check before diving into logs.

## Common failure patterns

| Symptom in log | Root cause | What to tell the user |
|---|---|---|
| `no space left on device` | Dokploy server disk is full | Not your fault. Escalate to admin (`@quanndm_zps`) to free disk. Don't retry. |
| `Cannot find module X`, `ModuleNotFoundError: No module named X`, `ImportError` | Missing dependency in `package.json` / `requirements.txt` / `go.sum` | Check the manifest file, add the missing package, commit, redeploy. |
| `EADDRINUSE`, `bind: address already in use` | Container tried to listen on a port that's already bound (usually from the app spawning multiple workers on the same port) | Fix in code — reduce workers, use a different port, check env vars for port config. |
| `undefined is not a function` at startup, `KEY_NOT_FOUND`, `KeyError: 'DATABASE_URL'` | Env var missing in the app, even though it exists in local `.env` | Push local env vars: `zdeploy envvar push -a <id> -i .env`. Check that the local `.env` has all the variables the app needs. |
| `OOMKilled`, `Killed` (bare), `MemoryError` | Container exceeded its memory limit and kernel killed it | Multi-stage Dockerfile to shrink the image, reduce worker count, or escalate to admin for a larger memory allocation. |
| `You don't have access to this service`, `UNAUTHORIZED` | The user lacks permission on this app (`accessedServices` doesn't include it) | Escalate to admin to add the user via Dokploy UI → Users → [email] → Accessed Services. |
| `Error updating application` during `deploy --local` | Often a stale `applicationId` in `.zdeploy.yml` or an expired API key | Run `zdeploy verify` to check the token, and `zdeploy app info -a <id>` to check the app still exists on the server. (`zdeploy config` is interactive — don't run it from an agent.) |
| `invalid_token`, 401 on all API calls | API key rotated or config file is out of sync | Tell the user to run `zdeploy login` in their terminal (it's interactive, agents can't drive it). |
| `Timeout. Check dashboard.` after ~5 minutes during `deploy --local` | `watchDeploy` has a hard 300-second wait cap on the CLI side — the build is **still running on the server**, the CLI just stopped tailing it | Don't retry the deploy. Open the dashboard link printed at the top of the output, or run `zdeploy app logs -a <id>` to see where the build is. Most slow builds are large `npm install` / `pip install` / Docker layer cache misses — they will finish. |

## Response pattern

When you've diagnosed the failure, respond to the user with:

1. **One-line root cause** — "app thiếu package `httpx` trong `requirements.txt`"
2. **Evidence** — one short quote from the log: `"ModuleNotFoundError: No module named 'httpx'"`
3. **Fix** — 1–2 concrete steps: "Thêm `httpx>=0.28` vào `requirements.txt`, rồi `zdeploy app deploy --local -a <id> -y`"

Don't dump the full log. The user will close the message. Quote the 2-3 lines that matter.

## When to use `redeploy` vs `deploy --local`

If a deploy succeeds but the new code isn't running — old behavior is still there — that's a cache problem, not a code problem. Nixpacks reuses Docker layers when it thinks nothing changed. Run `zdeploy app redeploy -a <id>` to clear the cache and rebuild from scratch.

Other times to use `redeploy`:
- After changing the Dockerfile base image
- After adding or removing a volume mount
- After changing Python/Node.js version in buildpack config

## Useful debug one-liners

```bash
# See the last error in runtime logs
zdeploy app rlogs -a <id> -s "error" -t 50

# Check all domains point to the right port
zdeploy domain list -a <id>

# Check env vars on the app match local .env
zdeploy envvar pull -a <id> -o /tmp/remote.env && diff .env /tmp/remote.env
```

## CORS errors on the browser side

When a frontend on one domain hits the API on another and the browser shows a CORS error, first verify the backend is actually sending the right headers — a lot of the time it isn't:

```bash
curl -sk -X OPTIONS https://<backend-domain>/api/<endpoint> \
  -H "Origin: https://<frontend-domain>" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: Content-Type" \
  -D - -o /dev/null | grep -i "access-control"
```

You want to see `access-control-allow-origin`, `access-control-allow-methods`, and `access-control-allow-headers` in the response. If any are missing → fix the backend and `zdeploy app redeploy`. If the backend returns the correct headers but the browser still errors, it's a cached preflight — tell the user to hard-refresh (`Cmd+Shift+R`) or tick "Disable cache" in DevTools Network.

## Are there multiple instances running?

If the app is behaving inconsistently — two requests hit the same endpoint and get different answers, env vars seem to flicker — there may be more than one container serving the domain. Quick way to check:

```bash
for i in 1 2 3 4 5; do curl -sk https://<backend>/api/ping; echo; done
```

If the 5 responses differ (different hostnames, commit hashes, timestamps), you have multiple containers attached to the same Traefik route. Usually this means a duplicate app was created in a different project/environment and both are claiming the domain — `zdeploy app list` to find the duplicates, then stop or delete the one that shouldn't be there.
