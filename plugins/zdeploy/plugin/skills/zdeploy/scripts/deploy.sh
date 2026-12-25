#!/usr/bin/env bash
# Deploy the current working directory via the portal's /api/deploy/from-skill
# endpoint. Assumes auth.sh has already run (~/.config/zdeploy-easy.env exists).
#
# Writes one JSON event per line to stdout, stripped from the SSE "data: ..."
# framing so the caller can pipe directly into jq.

set -euo pipefail

CONFIG_FILE="$HOME/.config/zdeploy-easy.env"
if [ ! -f "$CONFIG_FILE" ]; then
  echo '{"type":"error","code":"NO_AUTH","stage":"upload","msg":"Run auth.sh first"}'
  exit 1
fi
# shellcheck disable=SC1090
. "$CONFIG_FILE"

if [ -z "${ZDEPLOY_API_KEY:-}" ] || [ -z "${ZDEPLOY_PORTAL:-}" ]; then
  echo '{"type":"error","code":"NO_AUTH","stage":"upload","msg":"Invalid creds file"}'
  exit 1
fi

# Hard guardrail: refuse if a Dockerfile is present. The /from-skill endpoint
# will reject it anyway, but failing fast saves a 50MB upload.
if [ -f "Dockerfile" ]; then
  echo '{"type":"error","code":"HAS_DOCKERFILE","stage":"detect","msg":"Project has Dockerfile — use zdeploy-tool skill instead"}'
  exit 1
fi

# Folder already bound to a CLI-mode app → redeploy that app, never fork a
# second project + autogen domain (khoand2 / thuyhh / khaitd duplicates).
if [ -f ".zdeploy.yml" ]; then
  echo '{"type":"error","code":"APP_EXISTS","stage":"detect","msg":"Folder đã gắn với app CLI (.zdeploy.yml) — redeploy app đó bằng CLI mode, không dùng HTTP mode"}'
  exit 1
fi

# Derive a Dokploy-compatible slug from the current folder name.
RAW_NAME="$(basename "$PWD")"
APP_NAME=$(echo "$RAW_NAME" \
  | tr '[:upper:]' '[:lower:]' \
  | tr -cs 'a-z0-9' '-' \
  | sed -E 's/^-+|-+$//g' \
  | cut -c 1-32)
if [ -z "$APP_NAME" ]; then
  APP_NAME="skill-app"
fi

ZIP=$(mktemp -t zdeploy-easy-zip-XXXX).zip
trap 'rm -f "$ZIP"' EXIT

# Default ignores mirror the portal's /api/deploy list plus a few Claude/IDE
# artifacts. The server re-applies its own detection rules; this is just to
# keep the upload small.
zip -rq "$ZIP" . \
  -x '.git/*' \
  -x 'node_modules/*' \
  -x 'dist/*' \
  -x 'build/*' \
  -x '.next/*' \
  -x '.nuxt/*' \
  -x '.venv/*' \
  -x '__pycache__/*' \
  -x '*.pyc' \
  -x '.env' '.env.*' \
  -x '*.db' '*.db-wal' '*.db-shm' \
  -x '.DS_Store' \
  -x '*.log' \
  -x '.vscode/*' \
  -x '.idea/*' \
  -x '.claude/*' \
  -x '.zdeploy.yml' \
  -x 'coverage/*' \
  -x 'target/*'

# Enforce the server-side 50MB cap client-side so we don't waste bandwidth on a
# guaranteed 413.
if command -v stat >/dev/null 2>&1; then
  SIZE=$(stat -f%z "$ZIP" 2>/dev/null || stat -c%s "$ZIP")
  if [ "$SIZE" -gt $((50 * 1024 * 1024)) ]; then
    MB=$((SIZE / 1024 / 1024))
    printf '{"type":"error","code":"ZIP_TOO_LARGE","stage":"upload","msg":"Zip is %dMB (max 50MB). Check .dockerignore — exclude node_modules, .git, dist, .next."}\n' "$MB"
    exit 1
  fi
fi

# Stream the SSE response, stripping "data: " prefix and skipping comment
# heartbeats (lines starting with ":"). Empty lines between events are dropped
# by the grep filter.
curl -sN \
  --fail-with-body \
  -X POST \
  -H "x-api-key: ${ZDEPLOY_API_KEY}" \
  -F "zip=@${ZIP}" \
  -F "appName=${APP_NAME}" \
  "${ZDEPLOY_PORTAL}/api/deploy/from-skill" \
  | while IFS= read -r line; do
      case "$line" in
        'data: '*)
          echo "${line#data: }"
          ;;
        ':'*|'')
          # heartbeat or framing whitespace — drop
          ;;
        *)
          # Unknown line shape; emit as a synthetic warn so the agent can show it.
          printf '{"type":"warn","stage":"stream","msg":%s}\n' "$(printf '%s' "$line" | jq -Rs .)"
          ;;
      esac
    done
