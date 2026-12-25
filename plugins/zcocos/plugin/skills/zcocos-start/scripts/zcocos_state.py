#!/usr/bin/env python3
"""zcocos-start state scanner.

Read-only. Single-shot. Outputs a JSON state dump so the skill can
make routing decisions without paying for N file-read tool calls.

Script scope (mechanical I/O only):
  - Detect bootstrap mode (cwd marker + emptiness)
  - Parse .zcocos.local.json + flag missing/invalid required fields
  - Check docs/gdd/PROJECT.md existence + extract raw "Suggested port
    order" section text
  - Dump every specs/<feature>/checklist.yml content as parsed dict
  - Locate game-client.zip bundle

Out of scope (LLM territory):
  - Picking which feature/step is "next"
  - Resolving which skill to suggest
  - Phrasing recommendations
  - Any prompting, mutation, or git command

Usage:
    python zcocos_state.py [--cwd PATH]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

ENV_REQUIRED = ["godot_path", "client_path", "server_path"]

# Tooling / OS artifacts that are not project content. A folder holding
# only these still counts as "empty" for bootstrap purposes.
DETECT_IGNORE = {".claude", ".git", ".DS_Store", "Thumbs.db"}


def detect_mode(cwd: Path) -> dict[str, Any]:
    marker = cwd / "zcocos.json"
    if marker.is_file():
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
            return {"mode": "resume", "project_name": data.get("project_name")}
        except Exception as e:
            return {"mode": "corrupt", "error": f"zcocos.json malformed: {e}"}

    entries = sorted(p.name for p in cwd.iterdir())
    significant = [e for e in entries if e not in DETECT_IGNORE]
    return {
        "mode": "empty" if not significant else "blocked",
        "entries": entries,
    }


def scan_env(cwd: Path) -> dict[str, Any]:
    local = cwd / ".zcocos.local.json"
    if not local.is_file():
        return {
            "exists": False,
            "data": {},
            "missing": list(ENV_REQUIRED),
            "invalid": [],
        }

    try:
        data = json.loads(local.read_text(encoding="utf-8"))
    except Exception as e:
        return {
            "exists": True,
            "malformed": str(e),
            "data": {},
            "missing": list(ENV_REQUIRED),
            "invalid": [],
        }

    missing = [k for k in ENV_REQUIRED if not data.get(k)]
    invalid = [k for k in ENV_REQUIRED if data.get(k) and not Path(data[k]).exists()]

    other = data.get("other_sources") or {}
    other_invalid = [k for k, v in other.items() if not Path(v).exists()]

    return {
        "exists": True,
        "data": data,
        "missing": missing,
        "invalid": invalid,
        "other_sources_invalid": other_invalid,
    }


def extract_port_order_section(text: str) -> str | None:
    """Return raw markdown of the 'Suggested port order' section.

    Heuristic: first heading whose text contains 'port order'
    (case-insensitive). Section ends at the next heading of equal or
    higher level. LLM parses the slice — script avoids guessing the
    exact format (table vs bullets vs prose).
    """
    lines = text.splitlines()
    start = None
    start_level = 0
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith("#") and "port order" in stripped.lower():
            start = i
            start_level = len(stripped) - len(stripped.lstrip("#"))
            break
    if start is None:
        return None

    end = len(lines)
    for j in range(start + 1, len(lines)):
        s = lines[j].lstrip()
        if s.startswith("#"):
            level = len(s) - len(s.lstrip("#"))
            if level <= start_level:
                end = j
                break
    return "\n".join(lines[start:end])


def scan_project_md(cwd: Path) -> dict[str, Any]:
    p = cwd / "docs" / "gdd" / "PROJECT.md"
    if not p.is_file():
        return {"exists": False}

    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return {"exists": True, "error": str(e)}

    return {
        "exists": True,
        "path": str(p.relative_to(cwd)),
        "port_order_section": extract_port_order_section(text),
    }


def parse_checklist_yaml(path: Path) -> dict[str, Any]:
    """Parser for the 2-level checklist.yml (phase -> step).

    checklist.yml is nested: a phase header at column 0 (e.g. `code:` with
    no value) followed by indented `step: value` lines. Step names repeat
    across phases (spec/plan/impl/review/grader appear in code/art/effect),
    so flattening on bare step name collides last-wins and loses the phase.

    Emit dotted `phase.step` keys (e.g. `design.review`, `code.spec`) — the
    same vocabulary the routing logic in SKILL.md iterates. Top-level scalars
    (e.g. `feature: "login"`) are kept as-is.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except Exception as e:
        return {"_malformed": str(e)}

    out: dict[str, Any] = {}
    section: str | None = None
    for raw in text.splitlines():
        nocomment = raw.split("#", 1)[0]
        stripped = nocomment.strip()
        if not stripped or ":" not in stripped:
            continue
        indent = len(nocomment) - len(nocomment.lstrip())
        key, _, value = stripped.partition(":")
        key = key.strip().strip('"').strip("'")
        value = value.strip().strip('"').strip("'")
        if not key:
            continue
        if indent == 0:
            if value == "":          # phase header: design:, code:, art:, effect:
                section = key
            else:                    # top-level scalar: feature: "login"
                out[key] = value
                section = None
        else:                        # step under current phase
            out[f"{section}.{key}" if section else key] = value
    return out


def scan_features(cwd: Path) -> list[dict[str, Any]]:
    """Per-feature state across both phases that produce artifacts.

    A feature can show up in:
      - docs/gdd/<feature>/   (after /zcocos:gdd deep-dive — README.md
        is the final artifact, good "done" marker)
      - specs/<feature>/      (after /zcocos:design starts — checklist.yml
        is the workflow tracker, written by design and updated by
        downstream phases)

    Returns union, so the LLM can distinguish:
      - gdd_deep_dive_done = False              → suggest /zcocos:gdd deep-dive
      - gdd_deep_dive_done = True, no checklist → suggest /zcocos:design
      - has checklist                           → walk steps for pending
    """
    gdd_root = cwd / "docs" / "gdd"
    specs_root = cwd / "specs"

    # _viewer/ is HTML mockup output from /zcocos:gdd visual companion,
    # not a feature.
    NON_FEATURE = {"_viewer"}

    names: set[str] = set()
    if gdd_root.is_dir():
        for p in gdd_root.iterdir():
            if p.is_dir() and p.name not in NON_FEATURE:
                names.add(p.name)
    if specs_root.is_dir():
        for p in specs_root.iterdir():
            if p.is_dir() and p.name not in NON_FEATURE:
                names.add(p.name)

    out: list[dict[str, Any]] = []
    for name in sorted(names):
        entry: dict[str, Any] = {"feature": name}

        gdd_dir = gdd_root / name
        entry["gdd_deep_dive_done"] = (gdd_dir / "README.md").is_file()

        cl = specs_root / name / "checklist.yml"
        if cl.is_file():
            entry["has_checklist"] = True
            entry["steps"] = parse_checklist_yaml(cl)
        else:
            entry["has_checklist"] = False
        out.append(entry)
    return out


def find_bundle(start: Path) -> str | None:
    """Walk up from this script to find <plugin-root>/game-client.zip."""
    here = start.resolve()
    for parent in [here, *here.parents]:
        cand = parent / "game-client.zip"
        if cand.is_file():
            return str(cand)
    return None


def scan_godot_client(cwd: Path) -> dict[str, Any]:
    """Presence check for the Godot port target at <cwd>/client/.

    Convention (see zcocos-start SKILL.md): the porting project layout puts the
    Godot client at `<cwd>/client/`. `client_path` in `.zcocos.local.json` is the
    Cocos source, NOT this. Several skills (design overview-01 engine scan,
    render_project_md module-presence) read `<cwd>/client/` directly — flag here
    if it's missing so the LLM can route to bootstrap.
    """
    client = cwd / "client"
    return {
        "exists": client.is_dir(),
        "has_project_godot": (client / "project.godot").is_file(),
        "has_addons_dir": (client / "addons").is_dir(),
    }


def scan_design_overview(cwd: Path) -> dict[str, bool]:
    """Existence check for the 3 Godot-side layered docs.

    Skill uses these flags to route to `mode: overview` before
    per-feature design work begins.
    """
    specs = cwd / "specs"
    return {
        "engine_exists": (specs / "ENGINE.md").is_file(),
        "architecture_exists": (specs / "ARCHITECTURE.md").is_file(),
        "project_exists": (specs / "PROJECT.md").is_file(),
    }


_WIRE_TODO_RE = re.compile(r"TODO\(\s*(wire[^)]*)\)\s*:?\s*(.*)", re.IGNORECASE)
_DEP_WHEN_RE = re.compile(r"when\s+(.+?)\s+ported", re.IGNORECASE)
_DEP_DURING_RE = re.compile(r"during\s+(.+?)\s+port", re.IGNORECASE)


def scan_pending_wiring(cwd: Path) -> dict[str, Any]:
    """Scan the Godot port target for deferred wiring TODOs left by the code phase.

    Root is `<cwd>/client/` (the fixed port-target convention, same as
    scan_godot_client) minus `addons/` (third-party). NOT narrowed to `modules/` —
    wiring TODOs also live in autoloads/framework outside that subdir.

    Markers like `# TODO(wire when {DEP} ported): ...` are dropped when a
    dependency wasn't ported yet. {DEP} may be another FEATURE (also caught by
    handoff inbound_cross_feature) OR an infra SERVICE (TIME / ANALYTICS /
    ResourcesMgr) that has no feature pipeline — surfacing here is the only net
    for the latter. Self-maintaining: resolving a wire deletes the TODO, so it
    drops off this list automatically. Grouped by DEP so the router can show
    "DEP X has N pending wirings" and the user resolves them once X lands.
    """
    client = cwd / "client"
    by_dep: dict[str, list[dict[str, str]]] = {}
    total = 0
    if client.is_dir():
        for path in sorted(client.rglob("*.gd")):
            if "addons" in path.relative_to(client).parts:
                continue  # third-party (GUT etc.) — not port code
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for i, line in enumerate(lines, 1):
                m = _WIRE_TODO_RE.search(line)
                if not m:
                    continue
                label, note = m.group(1), m.group(2).strip()
                dep_m = _DEP_WHEN_RE.search(label) or _DEP_DURING_RE.search(label)
                dep = dep_m.group(1).strip().upper() if dep_m else "UNSCOPED"
                by_dep.setdefault(dep, []).append(
                    {"cite": f"{path.relative_to(cwd).as_posix()}:{i}", "note": note}
                )
                total += 1
    return {"total": total, "by_dep": by_dep}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cwd", default=os.getcwd())
    args = ap.parse_args()

    # Force UTF-8 on stdout so Vietnamese / non-ASCII paths or section
    # text don't crash on Windows cp1252 consoles. ensure_ascii=True
    # below makes the JSON itself ASCII-safe regardless; this is belt
    # for any stray print() calls and for direct human inspection.
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    cwd = Path(args.cwd).resolve()
    if not cwd.is_dir():
        print(json.dumps({"error": f"cwd not a directory: {cwd}"}))
        return 2

    out = {
        "cwd": str(cwd),
        "detect": detect_mode(cwd),
        "env": scan_env(cwd),
        "godot_client": scan_godot_client(cwd),
        "project_md": scan_project_md(cwd),
        "design_overview": scan_design_overview(cwd),
        "features": scan_features(cwd),
        "pending_wiring": scan_pending_wiring(cwd),
        "bundle_path": find_bundle(Path(__file__).parent),
    }
    # ensure_ascii=True escapes Vietnamese to \uXXXX — survives any
    # console encoding. LLM parses the JSON and gets correct chars back.
    print(json.dumps(out, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
