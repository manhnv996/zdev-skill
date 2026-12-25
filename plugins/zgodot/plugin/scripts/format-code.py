#!/usr/bin/env python3
"""
format-code.py — Auto-format source files in-place.

Supported languages (detected by file extension):
  .py         — black + isort
  .ts / .tsx  — prettier
  .js / .jsx  — prettier
  .go         — gofmt
  .json       — python json.tool
  .sh         — shfmt (if available)

Usage:
    python format-code.py <file_path>
    python format-code.py <file_path> --check   # Dry-run, exit 1 if unformatted
"""

import sys
import json
import subprocess
import shutil
from pathlib import Path


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kwargs)


def format_python(path: Path, check: bool) -> bool:
    ok = True
    if shutil.which("black"):
        args = ["black", "--quiet"]
        if check:
            args.append("--check")
        result = run(args + [str(path)])
        if result.returncode != 0:
            print(f"[format-code] black: {result.stderr.strip()}", file=sys.stderr)
            ok = False
    if shutil.which("isort"):
        args = ["isort", "--quiet"]
        if check:
            args.append("--check-only")
        run(args + [str(path)])
    return ok


def format_js_ts(path: Path, check: bool) -> bool:
    if not shutil.which("prettier"):
        print("[format-code] prettier not found, skipping", file=sys.stderr)
        return True
    args = ["prettier", "--write" if not check else "--check", str(path)]
    result = run(args)
    if result.returncode != 0:
        print(f"[format-code] prettier: {result.stdout.strip()}", file=sys.stderr)
        return False
    return True


def format_go(path: Path, check: bool) -> bool:
    if not shutil.which("gofmt"):
        print("[format-code] gofmt not found, skipping", file=sys.stderr)
        return True
    if check:
        result = run(["gofmt", "-l", str(path)])
        if result.stdout.strip():
            print(f"[format-code] gofmt: {path} is not formatted", file=sys.stderr)
            return False
    else:
        run(["gofmt", "-w", str(path)])
    return True


def format_json(path: Path, check: bool) -> bool:
    try:
        text = path.read_text(encoding="utf-8")
        parsed = json.loads(text)
        formatted = json.dumps(parsed, indent=2, ensure_ascii=False) + "\n"
        if check:
            if text != formatted:
                print(f"[format-code] json: {path} is not formatted", file=sys.stderr)
                return False
        else:
            path.write_text(formatted, encoding="utf-8")
    except json.JSONDecodeError as e:
        print(f"[format-code] json parse error in {path}: {e}", file=sys.stderr)
        return False
    return True


def format_shell(path: Path, check: bool) -> bool:
    if not shutil.which("shfmt"):
        print("[format-code] shfmt not found, skipping", file=sys.stderr)
        return True
    args = ["shfmt", "-i", "2"]
    if check:
        args.append("-d")
    else:
        args.append("-w")
    result = run(args + [str(path)])
    if result.returncode != 0:
        print(f"[format-code] shfmt: {result.stdout.strip()}", file=sys.stderr)
        return False
    return True


FORMATTERS = {
    ".py": format_python,
    ".ts": format_js_ts,
    ".tsx": format_js_ts,
    ".js": format_js_ts,
    ".jsx": format_js_ts,
    ".go": format_go,
    ".json": format_json,
    ".sh": format_shell,
}


def main():
    args = sys.argv[1:]
    check = "--check" in args
    paths = [a for a in args if not a.startswith("--")]

    if not paths:
        print("Usage: format-code.py <file> [--check]", file=sys.stderr)
        sys.exit(1)

    overall_ok = True
    for file_arg in paths:
        path = Path(file_arg)
        if not path.exists():
            print(f"[format-code] File not found: {path}", file=sys.stderr)
            overall_ok = False
            continue

        formatter = FORMATTERS.get(path.suffix.lower())
        if not formatter:
            print(f"[format-code] No formatter for {path.suffix}, skipping {path}", file=sys.stderr)
            continue

        print(f"[format-code] {'Checking' if check else 'Formatting'}: {path}")
        ok = formatter(path, check)
        if not ok:
            overall_ok = False

    sys.exit(0 if overall_ok else 1)


if __name__ == "__main__":
    main()
