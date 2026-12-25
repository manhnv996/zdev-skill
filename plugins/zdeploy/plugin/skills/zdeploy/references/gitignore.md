# What gets zipped for `deploy --local`

## The two layers

When `zdeploy app deploy --local` runs, it builds the ignore list from two layers (see `src/zip.js`):

**Layer 1 — Hardcoded DEFAULTS** (always applied, regardless of any ignore file):

```
.git/           node_modules/   dist/           build/
.next/          .nuxt/          .venv/          __pycache__/
*.pyc           target/         .DS_Store       *.log
.env            .env.*          .zdeploy.yml
```

These are the most common sources of secret leaks (`.env`) and zip bloat (`node_modules/`, `.venv/`, `dist/`). They're baked into the CLI — the user does not need a `.gitignore` for these to be excluded.

**Layer 2 — One project-level ignore file.** The CLI looks for these in order and uses the **first** one it finds, ignoring the rest:

1. `.dokployignore`
2. `.zdeploy-ignore`
3. `.dockerignore`
4. `.gitignore`

So a project with both `.dockerignore` and `.gitignore` will deploy using `.dockerignore` rules (plus the DEFAULTS); `.gitignore` is not consulted. This is worth knowing — sometimes a project has a tight `.gitignore` but an old, stale `.dockerignore`, and the deploy picks up files the developer thought were excluded.

## When to add or change ignore rules

Because the DEFAULTS already cover the common cases, you should only touch ignore files when the project has something unusual. Ask the user before changing anything; they may have a reason.

**Common "extra" entries you might suggest adding** (not in DEFAULTS):

- `coverage/` — test coverage reports, can be large
- `.parcel-cache/`, `.cache/`, `.turbo/` — framework caches
- `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/` — Python tool caches
- `*.egg-info/` — Python build artifacts
- `vendor/` — Go vendored deps (if the project uses modules and doesn't need them shipped)
- `.gradle/`, `*.class` — Java
- `data/`, `datasets/` — ML project data folders
- `*.sqlite`, `*.db` — local databases that might have PII
- Credentials in non-standard names: `credentials.json`, `secrets.yaml`, `*.pem`, `*.key`

**Critical:** if you see anything that looks like a secret file with a non-standard name (not matching `.env*`), always flag it. The DEFAULTS only protect the conventional name.

## How to add entries

If the project already has `.dockerignore`, append there. If it already has `.gitignore` but no `.dockerignore`, append to `.gitignore` (it will be used since `.dockerignore` doesn't exist). If neither exists and you need extra rules, create `.dockerignore` — it's the cleanest name for this purpose and it doesn't surprise developers who expect `.gitignore` to stay a git-only concern.

Always **append**, never overwrite.

## Project-type rules (reference only)

Most of these overlap with the DEFAULTS and you rarely need to add them. Listed here so you can spot-check an existing ignore file.

### Node.js — signal: `package.json`
Already in DEFAULTS: `node_modules/`, `dist/`, `build/`, `.next/`, `.nuxt/`
Extra candidates: `coverage/`, `.cache/`, `.parcel-cache/`, `.turbo/`

### Python — signal: `requirements.txt`, `pyproject.toml`, `setup.py`
Already in DEFAULTS: `__pycache__/`, `*.pyc`, `.venv/`
Extra candidates: `venv/`, `env/`, `*.egg-info/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`

### Go — signal: `go.mod`
Extra candidates: `vendor/` (only if using `go mod vendor`), compiled binaries

### Rust — signal: `Cargo.toml`
Already in DEFAULTS: `target/`

### Java — signal: `pom.xml`, `build.gradle`
Already in DEFAULTS: `target/`, `build/`
Extra candidates: `*.class`, `.gradle/`

### Always worth checking
`.DS_Store`, `*.log`, `.idea/`, `.vscode/` — OS and editor clutter. `.DS_Store` and `*.log` are in DEFAULTS; `.idea/`/`.vscode/` are not but usually harmless.

## Worked example

Project structure:

```
my-fastapi-app/
  ├── .env                      # has DB password
  ├── .gitignore
  ├── requirements.txt
  ├── main.py
  ├── __pycache__/              # Python bytecode cache
  ├── .venv/                    # 300 MB virtualenv
  ├── data/                     # 1.2 GB of training data
  └── credentials.json          # GCP service account key
```

The DEFAULTS will already exclude `.env`, `__pycache__/`, `.venv/` — safe. The things the CLI does **not** know about:

- `data/` — 1.2 GB. Must be excluded or the upload will time out.
- `credentials.json` — not named `.env`, so DEFAULTS won't catch it. Secret file.

In this case, ask the user:

> "Em thấy folder `data/` khoảng 1.2GB và file `credentials.json` — 2 cái này không nằm trong danh sách ignore mặc định. `data/` nếu upload sẽ làm zip rất nặng, còn `credentials.json` chắc là secret. Em thêm vào `.dockerignore` nhé?"

Append to `.dockerignore` (or create it):

```
data/
credentials.json
```
