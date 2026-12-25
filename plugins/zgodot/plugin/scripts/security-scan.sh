#!/usr/bin/env bash
# security-scan.sh — Scan commands or files for dangerous patterns.
#
# Usage:
#   security-scan.sh <command-string>           Check a bash command
#   security-scan.sh --strict <command-string>  Strict mode (more patterns blocked)
#   security-scan.sh --check-url <url>          Validate URL against allowlist
#   security-scan.sh --check-secrets <file>     Detect credentials in a file

set -euo pipefail

MODE="command"
INPUT=""

# Parse arguments
while [[ $# -gt 0 ]]; do
  case "$1" in
    --strict)       MODE="strict"; shift ;;
    --check-url)    MODE="url"; shift ;;
    --check-secrets) MODE="secrets"; shift ;;
    *) INPUT="$1"; shift ;;
  esac
done

BLOCKED=0

check_command() {
  local cmd="$1"
  local -a DANGEROUS_PATTERNS=(
    "rm -rf /"
    "rm -rf ~"
    ":(){ :|:& };:"   # fork bomb
    "curl.*|.*sh"     # curl pipe to shell
    "wget.*|.*sh"
    "dd if=/dev/zero"
    "> /dev/sda"
  )

  if [[ "$MODE" == "strict" ]]; then
    DANGEROUS_PATTERNS+=(
      "sudo "
      "chmod 777"
      "chown root"
      "passwd "
      "useradd "
    )
  fi

  for pattern in "${DANGEROUS_PATTERNS[@]}"; do
    if echo "$cmd" | grep -qE "$pattern" 2>/dev/null; then
      echo "[security-scan] BLOCKED: matches dangerous pattern: '$pattern'" >&2
      echo "[security-scan] Input: $cmd" >&2
      BLOCKED=1
    fi
  done
}

check_url() {
  local url="$1"
  # Example allowlist — customize for your environment
  local -a ALLOWED_DOMAINS=(
    "api.github.com"
    "registry.npmjs.org"
    "pypi.org"
    "internal.company.com"
  )

  local allowed=0
  for domain in "${ALLOWED_DOMAINS[@]}"; do
    if echo "$url" | grep -q "$domain"; then
      allowed=1
      break
    fi
  done

  if [[ $allowed -eq 0 ]]; then
    echo "[security-scan] WARNING: URL not in allowlist: $url" >&2
    # Non-blocking warning — set BLOCKED=1 to make it blocking
  fi
}

check_secrets() {
  local file="$1"
  if [[ ! -f "$file" ]]; then
    exit 0
  fi

  local -a SECRET_PATTERNS=(
    "password\s*=\s*['\"][^'\"]{4,}"
    "api[_-]?key\s*=\s*['\"][^'\"]{8,}"
    "secret\s*=\s*['\"][^'\"]{8,}"
    "token\s*=\s*['\"][^'\"]{8,}"
    "-----BEGIN.*PRIVATE KEY-----"
    "AKIA[0-9A-Z]{16}"   # AWS access key pattern
  )

  for pattern in "${SECRET_PATTERNS[@]}"; do
    if grep -qiE "$pattern" "$file" 2>/dev/null; then
      echo "[security-scan] WARNING: Possible secret detected in $file (pattern: $pattern)" >&2
    fi
  done
}

case "$MODE" in
  command|strict) check_command "$INPUT" ;;
  url)            check_url "$INPUT" ;;
  secrets)        check_secrets "$INPUT" ;;
esac

if [[ $BLOCKED -eq 1 ]]; then
  exit 2  # Non-zero exit blocks the tool call in PreToolUse hooks
fi

exit 0
