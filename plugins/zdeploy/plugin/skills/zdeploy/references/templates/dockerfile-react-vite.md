# Template: React + Vite

Detect signal: `package.json` contains `"vite"` in `dependencies` or `devDependencies`.

## Generated `Dockerfile`

```dockerfile
# ── Stage 1: build ──
FROM node:22-alpine AS builder
WORKDIR /app

COPY package*.json ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

COPY . .
RUN npm run build

# ── Stage 2: serve ──
FROM nginx:alpine

# {{OUTDIR}} = "dist" by default, replaced if vite.config has custom build.outDir
COPY --from=builder /app/{{OUTDIR}} /usr/share/nginx/html

# SPA fallback
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
```

## Generated `nginx.conf` (sibling to Dockerfile)

```nginx
server {
    listen 80;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;

    # Long-cache hashed assets
    location /assets/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # SPA fallback
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

## Generated `.dockerignore` (only if user doesn't have one)

```
.git
.gitignore
.dockerignore
node_modules
dist
build
.next
.vite
*.md
.DS_Store
.env
.env.*
.vscode
.idea
.claude
coverage
```

## OutDir detection

```bash
grep -E "outDir\s*:\s*['\"]" vite.config.* 2>/dev/null
```

If a custom `outDir` is found, substitute `{{OUTDIR}}` in the Dockerfile with that value.
Else default to `dist`.

## Package manager detection

| Lockfile | Install command |
|---|---|
| `package-lock.json` | `npm ci` |
| `pnpm-lock.yaml` | swap to `pnpm install --frozen-lockfile` (also use `pnpm run build`) |
| `yarn.lock` | swap to `yarn install --frozen-lockfile` (also use `yarn build`) |
| none | `npm install` |

If using pnpm/yarn, also add to Stage 1:

```dockerfile
RUN corepack enable
```

## Port

`80` (nginx). No override needed.

## Deploy command

```bash
zdeploy app deploy --local -a <appId> --build-type dockerfile -y
```

## Test fixture

```bash
npm create vite@latest /tmp/test-vite -- --template react-ts
cd /tmp/test-vite
npm install
# add react-router-dom, set up routes /a /b
# ...invoke skill...
# Expect: routes /a, /b return 200 after page refresh (SPA fallback OK)
```

## Risks

- Build OOM on Dokploy build container (default 2GB) for large dep trees → set
  `ENV NODE_OPTIONS=--max-old-space-size=1536` in Stage 1 if user reports OOM
- Vite plugins that need native binaries (e.g. `@swc/core`) — `node:22-alpine` may lack
  glibc; switch to `node:22-slim` (Debian) if build fails on missing libs
