# Stack Detection

For non-tech users who hand the agent a project folder without a Dockerfile, detect which stack template to generate before deploying.

## Quick scan commands

Run these from the project root, in parallel:

```bash
ls -la                          # top-level files
cat package.json 2>/dev/null    # deps + scripts
ls *.db *.sqlite 2>/dev/null    # SQLite file signal
ls next.config.* 2>/dev/null    # Next.js signal
ls vite.config.* 2>/dev/null    # Vite signal
ls index.html 2>/dev/null       # plain HTML signal
```

## Decision tree (first match wins)

```
1. Next.js detected (next.config.{js,ts,mjs} OR "next" in package.json deps)
   ├─ + SQLite signal (better-sqlite3 in deps OR *.db file OR Prisma SQLite provider)
   │   → STACK = "nextjs-sqlite"  → use templates/dockerfile-nextjs-sqlite.md
   └─ no SQLite signal
       → STACK = "nextjs-plain"  → NOT SUPPORTED v1, ask user to confirm or
         hand-roll a Dockerfile

2. Vite detected ("vite" in package.json deps OR devDeps)
   → STACK = "react-vite"  → use templates/dockerfile-react-vite.md

3. index.html at root, NO package.json
   → STACK = "html-static"  → use templates/dockerfile-html-static.md

4. Else AMBIGUOUS
   → ask user: "Em không detect được stack. Sếp có thể nói rõ project là gì
     (HTML / React+Vite / Next.js / khác)?"
```

**Order matters — check the bundler (rule 2) BEFORE treating `index.html` as static (rule 3).**
A React/Vite/Vue/Svelte project has BOTH a `package.json` (with the bundler in deps) AND an
`index.html` at the root that points at `/src/main.tsx`. If you match it as `html-static` and
serve the raw `index.html`, the browser gets a page that references `/src/*.tsx` which was never
built → **blank white page**. Rule 3's `NO package.json` guard is what keeps them apart, so never
drop it. The tell-tale sign: `index.html` contains `<script type="module" src="/src/...">`.

## The "index.html but it needs building" trap → offer to generate a Dockerfile

The portal's HTTP-mode deploy classifies uploads server-side, and a bundler project whose
entry is a TypeScript file can still slip through to a static build → blank page. When you see
that shape locally (a `package.json` with `vite`/`react-scripts`/`@angular`/`svelte`/`vue` +
an `index.html` that loads `/src/*`), **don't push it through HTTP static.** Tell the user what's
happening and offer to generate a proper Dockerfile (build → serve `dist/` with nginx), then
deploy via CLI mode. Ask first:

> "Project này là **{framework}** — cần build trước rồi mới chạy được, chứ serve thẳng
> `index.html` sẽ ra trang trắng. Em tạo Dockerfile chuẩn (build xong nginx serve `dist/`)
> rồi deploy giúp Sếp nha? File tạo trong temp dir để không đụng source của Sếp."

On yes, generate from `templates/dockerfile-react-vite.md` (React/Vite/Vue) or hand-roll for
other frameworks using the same build → nginx pattern, then continue the CLI flow. This also
covers the plain no-Dockerfile case: any project the agent can identify, it can scaffold a
Dockerfile for instead of dead-ending on "add a Dockerfile yourself".

## Confirm with user before generating

After detection, always confirm before touching anything:

> "Em phát hiện đây là project **{stack}**. Em sẽ:
> - Tạo Dockerfile (+ litestream.yml + entrypoint.sh nếu Next+SQLite)
> - Build và deploy
> - Tự gen subdomain `deploy-autogen-{ts}.zingplay.dev`
>
> File template em sẽ tạo trong **temp work dir** (`/tmp/zdeploy-skill-<appName>/`)
> để KHÔNG đụng vào source của Sếp. OK chứ Sếp?"

## File conflict handling

| User already has | Action |
|---|---|
| `Dockerfile` | Ask: "Project có Dockerfile rồi, em ghi đè hay dùng cái cũ?" Default = dùng cũ |
| `litestream.yml` | Ask same as Dockerfile |
| `entrypoint.sh` | Ask same as Dockerfile |
| `app/api/admin/[...path]/route.ts` | Skip silently (assume user wired admin manually) |
| `lib/db.ts` with hardcoded path | Warn user; suggest `process.env.DB || "./app.db"`; do NOT auto-edit |

## Edge cases

- **Vite + Next.js monorepo** (workspace root has both) → Next priority wins per rule 1.
  Skill should warn and ask which folder is the deploy target.
- **Prisma SQLite**: detect via `grep -E 'provider\s*=\s*"sqlite"' prisma/schema.prisma`.
  Counts as SQLite signal but **template doesn't fully support Prisma** (WAL mode quirks
  with Litestream) — warn user and suggest `better-sqlite3` instead, or proceed at risk.
- **Vite output not `dist/`**: grep `vite.config.*` for `outDir` and substitute in Dockerfile.
  If grep fails, default to `dist/` and warn user to inspect.
- **PNPM/Yarn**: lockfile detection — `pnpm-lock.yaml` → use `pnpm install --frozen-lockfile`,
  `yarn.lock` → `yarn install --frozen-lockfile`. Else `npm ci` / `npm install`.

## Why a temp work dir?

`zdeploy app deploy --local` zips the **current** directory. To avoid polluting the user's
source repo with generated files (and dirty git status), copy the project into
`/tmp/zdeploy-skill-<appName>/`, generate templates there, `cd` in, then deploy.

Cleanup the temp dir after deploy completes. If deploy fails, leave it for inspection.
