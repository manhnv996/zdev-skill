#!/usr/bin/env python3
"""Re-render specs/PROJECT.md from truth sources.

Truth sources:
  - <cwd>/.zcocos.local.json          → existence check only (validates this is
                                        a zcocos project; we don't read paths
                                        from it here)
  - <cwd>/docs/gdd/<feature>/README.md → feature exists in Cocos GDD
  - <cwd>/client/modules/<feature>/    → Godot module folder present.
                                        `<cwd>/client/` is the Godot port target
                                        by convention (see zcocos-start SKILL.md).
                                        `client_path` in .zcocos.local.json points
                                        at the Cocos source, NOT here.
  - <cwd>/specs/<feature>/checklist.yml → per-feature phase status

Preserves the Decisions log block between marker comments — re-render is
idempotent over the catalog, append-only over decisions.

Usage:
    python render_project_md.py [--cwd PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

BEGIN_MARK = "<!-- BEGIN DECISIONS -->"
END_MARK = "<!-- END DECISIONS -->"

PHASES = ["design", "code", "art", "effect"]


def load_local_json(cwd: Path) -> dict[str, Any]:
    p = cwd / ".zcocos.local.json"
    if not p.is_file():
        print(f"error: {p} not found — run /zcocos:start first", file=sys.stderr)
        sys.exit(2)
    return json.loads(p.read_text(encoding="utf-8"))


def list_gdd_features(cwd: Path) -> list[str]:
    root = cwd / "docs" / "gdd"
    if not root.is_dir():
        return []
    return sorted(
        p.name for p in root.iterdir()
        if p.is_dir() and p.name != "_viewer" and (p / "README.md").is_file()
    )


def parse_checklist(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def phase_status(steps: dict[str, str], phase: str) -> str:
    """Return ✓ if any phase.* step is done, ⋯ if any pending, — if none."""
    relevant = {k: v for k, v in steps.items() if k.startswith(phase + ".")}
    if not relevant:
        return "—"
    values = set(relevant.values())
    if values <= {"done", "skipped"}:
        return "✓"
    return "⋯"


def status_summary(steps: dict[str, str]) -> str:
    return " ".join(f"{ph} {phase_status(steps, ph)}" for ph in PHASES)


def godot_module_path(cwd: Path, feature: str) -> str:
    if (cwd / "client" / "modules" / feature).is_dir():
        return f"client/modules/{feature}/"
    return "(not started)"


def build_catalog_rows(cwd: Path) -> list[str]:
    gdd_features = list_gdd_features(cwd)
    rows: list[str] = []
    for feat in gdd_features:
        cl = cwd / "specs" / feat / "checklist.yml"
        if cl.is_file():
            steps = parse_checklist(cl)
            status = status_summary(steps)
            specs_link = f"specs/{feat}/"
        else:
            status = "—"
            specs_link = "—"
        rows.append(
            f"| {feat} | ✓ deep-dive | {godot_module_path(cwd, feat)} | {status} | {specs_link} |"
        )
    return rows


def read_existing_decisions(cwd: Path) -> str:
    p = cwd / "specs" / "PROJECT.md"
    if not p.is_file():
        return ""
    text = p.read_text(encoding="utf-8")
    if BEGIN_MARK not in text or END_MARK not in text:
        return ""
    begin = text.index(BEGIN_MARK) + len(BEGIN_MARK)
    end = text.index(END_MARK)
    return text[begin:end].strip("\n")


def render(cwd: Path) -> None:
    cwd = cwd.resolve()
    load_local_json(cwd)  # presence check — fails fast if not a zcocos project

    rows = build_catalog_rows(cwd)
    decisions_body = read_existing_decisions(cwd)

    header = "# PROJECT.md — Godot port status\n\n"
    header += "## Engine ref\n"
    header += "See [ENGINE.md](ENGINE.md), [ARCHITECTURE.md](ARCHITECTURE.md).\n\n"
    header += "## Feature catalog\n\n"
    header += "| Feature | Cocos GDD | Godot module | Status | Specs |\n"
    header += "|---------|-----------|--------------|--------|-------|\n"
    if rows:
        header += "\n".join(rows) + "\n"
    else:
        header += "| _no features yet_ | | | | |\n"

    decisions_section = "\n## Decisions log (append-only)\n\n"
    decisions_section += f"{BEGIN_MARK}\n"
    if decisions_body:
        decisions_section += f"{decisions_body}\n"
    decisions_section += f"{END_MARK}\n"

    out_path = cwd / "specs" / "PROJECT.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(header + decisions_section, encoding="utf-8")

    print(json.dumps({
        "wrote": str(out_path.relative_to(cwd)),
        "features": len(rows),
        "decisions_preserved": bool(decisions_body),
    }))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cwd", default=os.getcwd())
    args = ap.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    render(Path(args.cwd))
    return 0


if __name__ == "__main__":
    sys.exit(main())
