#!/usr/bin/env python3
"""Render <cwd>/ZCOCOS.md — a static context map for the porting project.

The file is an INDEX (which file to read, when), not a render of doc content
and not a dynamic status board. The only substituted value is {project_name}.

Marker semantics:
  - File absent                → render.
  - File starts with marker    → overwrite (auto-managed).
  - File without marker        → user edited it; do NOT touch. status=skipped_user_edited.
  - Rendered content unchanged → status=unchanged, no write (keep git clean).

Usage:
    python render_zcocos.py [--cwd PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

MARKER = "<!-- zcocos:auto"
TEMPLATE = Path(__file__).parent.parent / "templates" / "zcocos.template.md"


def project_name(cwd: Path) -> str:
    marker = cwd / "zcocos.json"
    if marker.is_file():
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
            name = data.get("project_name")
            if name:
                return str(name)
        except (json.JSONDecodeError, OSError):
            pass
    return cwd.name


def render_text(cwd: Path) -> str:
    if not TEMPLATE.is_file():
        print(f"error: template not found at {TEMPLATE}", file=sys.stderr)
        sys.exit(2)
    tpl = TEMPLATE.read_text(encoding="utf-8")
    return tpl.replace("{project_name}", project_name(cwd))


def render(cwd: Path) -> dict:
    cwd = cwd.resolve()
    out_path = cwd / "ZCOCOS.md"
    new_text = render_text(cwd)

    if out_path.is_file():
        existing = out_path.read_text(encoding="utf-8")
        if not existing.lstrip().startswith(MARKER):
            return {"status": "skipped_user_edited", "path": "ZCOCOS.md"}
        if existing == new_text:
            return {"status": "unchanged", "path": "ZCOCOS.md"}

    out_path.write_text(new_text, encoding="utf-8")
    return {"status": "rendered", "path": "ZCOCOS.md"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cwd", default=os.getcwd())
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print(json.dumps(render(Path(args.cwd))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
