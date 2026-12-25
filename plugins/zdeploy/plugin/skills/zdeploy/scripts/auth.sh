#!/usr/bin/env bash
# Browser-based auth flow for the zdeploy-easy skill.
#
# Idempotent: if ~/.config/zdeploy-easy.env already exists, exits 0 immediately.
# Otherwise: picks a free loopback port, opens https://deploy.zingplay.com/cli-setup
# with ?callback=http://localhost:<port>&state=<nonce>, listens via `nc`, receives
# the browser's GET /?state=&token=, exchanges the one-time token for real creds,
# and writes them to ~/.config/zdeploy-easy.env (chmod 600).

set -euo pipefail

CONFIG_DIR="$HOME/.config"
CONFIG_FILE="$CONFIG_DIR/zdeploy-easy.env"
PORTAL_URL="${ZDEPLOY_EASY_PORTAL:-https://deploy.zingplay.com}"

if [ -f "$CONFIG_FILE" ]; then
  exit 0
fi

mkdir -p "$CONFIG_DIR"

# Pick a free port in the reserved loopback range.
PORT=""
for p in 51100 51101 51102 51103 51104; do
  if ! nc -z 127.0.0.1 "$p" 2>/dev/null; then
    PORT="$p"
    break
  fi
done
if [ -z "$PORT" ]; then
  echo "All callback ports 51100-51104 are in use. Close other skill sessions and retry." >&2
  exit 1
fi

STATE=$(openssl rand -hex 16)
TOKEN_FILE=$(mktemp -t zdeploy-easy-auth-XXXX)
# BSD and GNU nc both accept `-l <port>`. Serve the shared success page so the
# browser tab shows a friendly branded message and closes cleanly. The page is
# fully self-contained (fox logo inlined as data-URI) — it works on a loopback
# listener with no network. Falls back to a one-liner if the file is missing.
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
SUCCESS_PAGE="$SCRIPT_DIR/login-success.html"
if [ -f "$SUCCESS_PAGE" ]; then
  RESPONSE_BODY=$(cat "$SUCCESS_PAGE")
else
  RESPONSE_BODY='<!doctype html><meta charset="utf-8"><title>OK</title><h1>Xong — bạn có thể đóng tab này</h1>'
fi
RESPONSE="HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: ${#RESPONSE_BODY}\r\nConnection: close\r\n\r\n${RESPONSE_BODY}"

# Start the listener in the background. `nc` prints the incoming HTTP request
# (including the "GET /?state=...&token=... HTTP/1.1" line) to stdout, which we
# redirect to TOKEN_FILE. The `printf` provides the response sent back to the
# browser. Connection closes after the response per the Connection: close header.
( printf '%b' "$RESPONSE" | nc -l "$PORT" >"$TOKEN_FILE" 2>/dev/null ) &
NC_PID=$!

# Best-effort browser open. On a server / SSH session without DISPLAY, fall back
# to printing the URL for manual paste.
URL="${PORTAL_URL}/cli-setup?callback=http://localhost:${PORT}&state=${STATE}"
if command -v open >/dev/null 2>&1; then
  open "$URL" 2>/dev/null || true
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" 2>/dev/null || true
else
  echo "Open this URL in your browser to continue:"
  echo "    $URL"
fi

# Wait for the browser callback (max 5 min). We look for "token=" in the nc
# output, which only appears when the browser actually hits our callback.
waited=0
while [ $waited -lt 300 ]; do
  if grep -q 'token=' "$TOKEN_FILE" 2>/dev/null; then
    break
  fi
  sleep 2
  waited=$((waited + 2))
done

# Clean up listener no matter what.
kill "$NC_PID" 2>/dev/null || true

if ! grep -q 'token=' "$TOKEN_FILE"; then
  rm -f "$TOKEN_FILE"
  echo "Auth timeout — browser didn't send callback within 5 minutes." >&2
  echo "Re-run the skill and complete the SSO flow in the opened tab." >&2
  exit 1
fi

ONETIME=$(grep -oE 'token=[^& ]+' "$TOKEN_FILE" | head -1 | cut -d= -f2)
RECV_STATE=$(grep -oE 'state=[^& ]+' "$TOKEN_FILE" | head -1 | cut -d= -f2)
rm -f "$TOKEN_FILE"

if [ -z "$ONETIME" ] || [ -z "$RECV_STATE" ]; then
  echo "Auth callback malformed — missing token or state." >&2
  exit 1
fi

if [ "$RECV_STATE" != "$STATE" ]; then
  echo "State mismatch — possible CSRF attempt. Aborting." >&2
  exit 1
fi

# Exchange one-time token for real credentials. Server invalidates the token
# on first use, so a replay won't leak anything.
CREDS=$(curl -sf "${PORTAL_URL}/api/cli/exchange?token=${ONETIME}") || {
  echo "Token exchange failed (server may be down or token expired)." >&2
  exit 1
}

API_KEY=$(echo "$CREDS" | jq -r '.apiKey // empty')
SERVER=$(echo "$CREDS" | jq -r '.server // empty')

if [ -z "$API_KEY" ] || [ -z "$SERVER" ]; then
  echo "Server returned invalid creds response: $CREDS" >&2
  exit 1
fi

umask 077
cat >"$CONFIG_FILE" <<EOF
# zdeploy-easy credentials — keep secret, do not commit
ZDEPLOY_API_KEY=$API_KEY
ZDEPLOY_DOKPLOY_SERVER=$SERVER
ZDEPLOY_PORTAL=$PORTAL_URL
EOF
chmod 600 "$CONFIG_FILE"

echo "Auth OK — credentials saved to $CONFIG_FILE"
