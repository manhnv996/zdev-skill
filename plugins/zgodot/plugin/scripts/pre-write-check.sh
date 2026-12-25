#!/usr/bin/env bash
# pre-write-check.sh — Verify a write target is within allowed paths.
# Called as a PreToolUse hook on Write tool calls.
#
# Usage:
#   pre-write-check.sh <file_path>
#
# Exits 0 if allowed, 2 if blocked.

set -euo pipefail

FILE_PATH="${1:-}"

if [[ -z "$FILE_PATH" ]]; then
  exit 0
fi

# Denied path patterns (from settings.json policy)
DENIED_PATTERNS=(
  "\.env$"
  "\.pem$"
  "\.key$"
  "/secrets/"
  "id_rsa"
  "id_ed25519"
  "\.pfx$"
  "\.p12$"
)

for pattern in "${DENIED_PATTERNS[@]}"; do
  if echo "$FILE_PATH" | grep -qE "$pattern"; then
    echo "[pre-write-check] BLOCKED: write to sensitive path denied: $FILE_PATH" >&2
    exit 2
  fi
done

exit 0
