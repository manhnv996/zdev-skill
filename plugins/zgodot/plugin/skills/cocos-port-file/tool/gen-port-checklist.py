#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen-port-checklist.py — Generate / update specs/port/per-file-status.md

Usage:
    python gen-port-checklist.py [--update] [--list-wave N] [--list-status STATUS]

Without flags:         print summary to stdout only (read-only check)
--update:              re-scan filesystem and update per-file-status.md + wave-N.md files
--list-wave N:         print full path of all files in Wave N (1-4)
--list-status STATUS:  filter by status (TODO, WIP, DONE, SKIP, DEFER, PLUGIN)
                       can combine: --list-wave 1 --list-status TODO

Logic:
  1. Walk client-cocos/src/**/*.js  → source list
  2. Walk client/src/**/*.gd        → ported list (mirror path snake_case)
  3. For each .js: check if matching .gd exists → auto-detect DONE candidate
  4. Preserve manually-set SKIP/DEFER/PLUGIN/WIP from existing per-file-status.md
  5. Print summary table + progress bar
"""

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent.parent.parent.parent  # project root
COCOS_SRC = ROOT / "client-cocos" / "src"
GODOT_SRC = ROOT / "client" / "src"
STATUS_FILE = ROOT / "specs" / "port" / "per-file-status.md"

UPDATE_MODE = "--update" in sys.argv

# Parse --list-wave N
LIST_WAVE = None
if "--list-wave" in sys.argv:
    idx = sys.argv.index("--list-wave")
    if idx + 1 < len(sys.argv):
        LIST_WAVE = sys.argv[idx + 1]

# Parse --list-status STATUS
LIST_STATUS = None
if "--list-status" in sys.argv:
    idx = sys.argv.index("--list-status")
    if idx + 1 < len(sys.argv):
        LIST_STATUS = sys.argv[idx + 1].upper()

# ── helpers ──────────────────────────────────────────────────────────────────

def camel_to_snake(name: str) -> str:
    """FooBar → foo_bar, fooBar → foo_bar"""
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    return s.lower()


def js_to_gd_path(js_path: Path) -> Path:
    """
    client-cocos/src/modules/foo/FooBar.js
    → client/src/modules/foo/foo_bar.gd
    """
    rel = js_path.relative_to(COCOS_SRC)
    parts = list(rel.parts)
    stem = camel_to_snake(js_path.stem)
    parts[-1] = stem + ".gd"
    return GODOT_SRC / Path(*parts)


def godot_file_exists(js_path: Path) -> bool:
    gd = js_to_gd_path(js_path)
    return gd.exists()


# ── parse existing status file ────────────────────────────────────────────────

def parse_existing_status() -> dict:
    """
    Returns dict: { 'relative/path/FooBar.js': 'TODO'|'WIP'|'DONE'|'SKIP'|'DEFER'|'PLUGIN' }
    Only parses table rows like: | FooBar.js | STATUS | ... |
    """
    result = {}
    if not STATUS_FILE.exists():
        return result

    text = STATUS_FILE.read_text(encoding="utf-8")
    # Match table rows: | filename.js | STATUS | ...
    pattern = re.compile(r"\|\s*([^\|]+\.js)\s*\|\s*(TODO|WIP|DONE|SKIP|DEFER|PLUGIN)\s*\|")
    for m in pattern.finditer(text):
        fname = m.group(1).strip()
        status = m.group(2).strip()
        result[fname] = status
    return result


# ── scan filesystem ───────────────────────────────────────────────────────────

def scan_js_files() -> list:
    """Returns sorted list of Path objects for all .js in client-cocos/src/"""
    if not COCOS_SRC.exists():
        print(f"ERROR: {COCOS_SRC} not found", file=sys.stderr)
        sys.exit(1)
    files = sorted(COCOS_SRC.rglob("*.js"))
    return files


def determine_status(js_path: Path, existing: dict) -> str:
    """
    Priority:
    1. If existing has explicit SKIP/DEFER/PLUGIN/WIP → keep it
    2. If .gd counterpart exists → DONE
    3. Otherwise → TODO
    """
    fname = js_path.name
    existing_status = existing.get(fname)

    if existing_status in ("SKIP", "DEFER", "PLUGIN", "WIP"):
        return existing_status
    if godot_file_exists(js_path):
        return "DONE"
    if existing_status == "DONE":
        # .gd was deleted? downgrade to TODO with warning
        return "TODO"
    return existing_status or "TODO"


# ── wave detection ────────────────────────────────────────────────────────────

WAVE_PATTERNS = [
    # (wave_label, list of path prefixes relative to COCOS_SRC)
    ("1 Foundation", ["libs", "utils", "framework", "servers", "resources",
                      "modules/event", "modules/base", "modules/login", "modules/loading"]),
    ("2 Slices",     ["modules/lobby", "modules/portal", "modules/choose_mode",
                      "modules/player", "modules/payment", "modules/tutorial",
                      "modules/common", "modules/feature"]),
    ("3 Table",      ["modules/table"]),
    ("4 Satellite",  ["modules"]),   # catch-all for remaining modules
    ("5 Cleanup",    []),            # virtual wave — no source files
]


def detect_wave(js_path: Path) -> str:
    rel = str(js_path.relative_to(COCOS_SRC)).replace("\\", "/")
    for wave_label, prefixes in WAVE_PATTERNS:
        for prefix in prefixes:
            if rel.startswith(prefix + "/") or rel == prefix:
                return wave_label
    return "4 Satellite"  # fallback


# ── summary ───────────────────────────────────────────────────────────────────

def print_summary(files: list, existing: dict):
    statuses = {}
    wave_stats: dict[str, dict] = {}

    for js in files:
        status = determine_status(js, existing)
        statuses[js] = status
        wave = detect_wave(js)
        if wave not in wave_stats:
            wave_stats[wave] = {"TODO": 0, "WIP": 0, "DONE": 0, "SKIP": 0, "DEFER": 0, "PLUGIN": 0, "TOTAL": 0}
        wave_stats[wave][status] = wave_stats[wave].get(status, 0) + 1
        wave_stats[wave]["TOTAL"] += 1

    total = len(files)
    done = sum(1 for s in statuses.values() if s == "DONE")
    skip = sum(1 for s in statuses.values() if s == "SKIP")
    wip = sum(1 for s in statuses.values() if s == "WIP")
    effective_total = total - skip
    pct = (done / effective_total * 100) if effective_total > 0 else 0

    print("\n=== PORT PROGRESS SUMMARY ===")
    print(f"Total .js files : {total}")
    print(f"SKIP            : {skip}")
    print(f"Effective total : {effective_total}")
    print(f"DONE            : {done}")
    print(f"WIP             : {wip}")
    print(f"TODO            : {sum(1 for s in statuses.values() if s == 'TODO')}")
    print(f"Progress        : {done}/{effective_total} = {pct:.1f}%")

    bar_filled = int(pct / 5)
    bar = "[" + "█" * bar_filled + "░" * (20 - bar_filled) + f"] {pct:.1f}%"
    print(f"\n{bar}\n")

    print(f"{'Wave':<20} {'Total':>6} {'TODO':>6} {'WIP':>5} {'DONE':>6} {'SKIP':>5} {'DEFER':>6} {'PLUGIN':>7}")
    print("-" * 65)
    for wave_label in ["1 Foundation", "2 Slices", "3 Table", "4 Satellite", "5 Cleanup"]:
        ws = wave_stats.get(wave_label, {})
        if not ws:
            continue
        print(f"Wave {wave_label:<15} {ws['TOTAL']:>6} {ws.get('TODO',0):>6} {ws.get('WIP',0):>5} "
              f"{ws.get('DONE',0):>6} {ws.get('SKIP',0):>5} {ws.get('DEFER',0):>6} {ws.get('PLUGIN',0):>7}")

    # Show WIP files for quick resume
    wip_files = [js for js, s in statuses.items() if s == "WIP"]
    if wip_files:
        print(f"\n--- WIP files (resume these first) ---")
        for js in wip_files:
            print(f"  {js.relative_to(COCOS_SRC)}")

    # Show recently DONE (last 10 by mtime)
    done_files = sorted(
        [js for js, s in statuses.items() if s == "DONE"],
        key=lambda p: godot_path_mtime(p),
        reverse=True
    )[:10]
    if done_files:
        print(f"\n--- Recently DONE (last {len(done_files)}) ---")
        for js in done_files:
            print(f"  {js.relative_to(COCOS_SRC)}")

    return statuses


def godot_path_mtime(js_path: Path) -> float:
    gd = js_to_gd_path(js_path)
    return gd.stat().st_mtime if gd.exists() else 0.0


# ── list files by wave / status ───────────────────────────────────────────────

def print_wave_list(files: list, existing: dict, wave_filter: str = None, status_filter: str = None):
    """Print full Cocos path + status for files matching filters."""
    wave_label_map = {
        "1": "1 Foundation",
        "2": "2 Slices",
        "3": "3 Table",
        "4": "4 Satellite",
    }
    target_wave = wave_label_map.get(wave_filter) if wave_filter else None

    results = []
    for js in files:
        status = determine_status(js, existing)
        wave = detect_wave(js)

        if target_wave and wave != target_wave:
            continue
        if status_filter and status != status_filter:
            continue

        rel = js.relative_to(COCOS_SRC)
        gd = js_to_gd_path(js)
        gd_rel = gd.relative_to(ROOT / "client") if (ROOT / "client").exists() else gd
        results.append((str(rel), status, str(gd_rel)))

    header = f"Wave {wave_filter}" if wave_filter else "All waves"
    if status_filter:
        header += f" / {status_filter}"
    print(f"\n=== {header} — {len(results)} files ===\n")
    print(f"{'#':<4} {'Status':<8} {'Cocos source':<60} {'Godot target'}")
    print("-" * 120)
    for i, (src, status, tgt) in enumerate(results, 1):
        print(f"{i:<4} {status:<8} {src:<60} {tgt}")
    print(f"\nTotal: {len(results)}")


# ── update status file ────────────────────────────────────────────────────────

def update_status_file(files: list, existing: dict):
    """
    Rewrites the summary table in per-file-status.md.
    Only updates: status values of existing rows based on filesystem scan.
    Does NOT rewrite the full file (preserves manual notes/wave sections).
    """
    if not STATUS_FILE.exists():
        print(f"ERROR: {STATUS_FILE} not found — create it manually first", file=sys.stderr)
        sys.exit(1)

    text = STATUS_FILE.read_text(encoding="utf-8")

    # Update each table row: | filename.js | OLD_STATUS | → | filename.js | NEW_STATUS |
    changed = 0
    for js in files:
        fname = js.name
        new_status = determine_status(js, existing)
        old_status = existing.get(fname)
        if old_status and old_status != new_status:
            # Replace status in table row
            pattern = re.compile(
                r"(\|\s*" + re.escape(fname) + r"\s*\|)\s*" + re.escape(old_status) + r"\s*(\|)"
            )
            new_text, n = pattern.subn(lambda m: f"{m.group(1)} {new_status} {m.group(2)}", text)
            if n > 0:
                text = new_text
                changed += 1
                print(f"  Updated: {fname}  {old_status} → {new_status}")

    # Update summary counts in the overview table
    wave_totals: dict[str, dict] = {}
    for js in files:
        status = determine_status(js, existing)
        wave = detect_wave(js)
        if wave not in wave_totals:
            wave_totals[wave] = {"TODO": 0, "WIP": 0, "DONE": 0, "SKIP": 0, "DEFER": 0, "PLUGIN": 0, "TOTAL": 0}
        wave_totals[wave][status] = wave_totals[wave].get(status, 0) + 1
        wave_totals[wave]["TOTAL"] += 1

    total = len(files)
    done_all = sum(ws.get("DONE", 0) for ws in wave_totals.values())
    skip_all = sum(ws.get("SKIP", 0) for ws in wave_totals.values())
    wip_all = sum(ws.get("WIP", 0) for ws in wave_totals.values())
    todo_all = sum(ws.get("TODO", 0) for ws in wave_totals.values())
    defer_all = sum(ws.get("DEFER", 0) for ws in wave_totals.values())
    plugin_all = sum(ws.get("PLUGIN", 0) for ws in wave_totals.values())

    effective = total - skip_all
    pct = (done_all / effective * 100) if effective > 0 else 0

    # Replace progress line
    text = re.sub(
        r"\*\*Progress:\*\*.*",
        f"**Progress:** {done_all}/{effective} = {pct:.1f}%",
        text
    )

    # Replace TOTAL row in overview table
    text = re.sub(
        r"\| \*\*TOTAL\*\* \|.*",
        f"| **TOTAL** | **{total}** | **{todo_all}** | **{wip_all}** | **{done_all}** | **{skip_all}** | **{defer_all}** | **{plugin_all}** |",
        text
    )

    STATUS_FILE.write_text(text, encoding="utf-8")
    print(f"\nUpdated {STATUS_FILE.relative_to(ROOT)} — {changed} status changes")
    print(f"Progress: {done_all}/{effective} = {pct:.1f}%")


# ── update wave-N.md files ────────────────────────────────────────────────────

WAVE_SPEC_FILES = {
    "1 Foundation": ROOT / "specs" / "port" / "wave-1-foundation.md",
    "2 Slices":     ROOT / "specs" / "port" / "wave-2-slices.md",
    "3 Table":      ROOT / "specs" / "port" / "wave-3-table.md",
    "4 Satellite":  ROOT / "specs" / "port" / "wave-4-satellite.md",
}

# Section headers in wave files that map to source subdirectories
WAVE_SECTION_PATTERNS = {
    "1 Foundation": [
        ("### 1.1 libs/",         ["libs"]),
        ("### 1.2 utils/",        ["utils"]),
        ("### 1.3 modules/utils/",["modules/utils"]),
        ("### 1.4 modules/common/",["modules/common", "modules/portal"]),
        ("### 1.5 modules/event/",["modules/event"]),
        ("### 1.6 modules/base/", ["modules/base"]),
        ("### 1.7 framework/",    ["framework"]),
        ("### 1.8 servers/",      ["servers", "resources"]),
    ],
}


def update_wave_files(files: list, existing: dict):
    """
    Update wave-N.md: replace status column values in existing table rows.
    Also append missing files as new rows under the correct section.
    """
    for wave_label, spec_path in WAVE_SPEC_FILES.items():
        if not spec_path.exists():
            print(f"  SKIP: {spec_path.name} not found")
            continue

        text = spec_path.read_text(encoding="utf-8")
        changed = 0

        # Update existing rows: | SomeName.js | TODO | → | SomeName.js | DONE |
        wave_files = [js for js in files if detect_wave(js) == wave_label]
        for js in wave_files:
            fname = js.name
            new_status = determine_status(js, existing)
            # Find and replace status in table rows for this filename
            pattern = re.compile(
                r"(\|\s*`?" + re.escape(fname) + r"`?\s*\|)\s*(TODO|WIP|DONE|SKIP|DEFER|PLUGIN)\s*(\|)"
            )
            new_text, n = pattern.subn(
                lambda m, s=new_status: f"{m.group(1)} {s} {m.group(3)}",
                text
            )
            if n > 0 and new_text != text:
                text = new_text
                changed += 1

        spec_path.write_text(text, encoding="utf-8")
        print(f"  Updated {spec_path.name}: {changed} status changes")


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    # Handle list-only mode (no full scan needed for listing)
    if LIST_WAVE or LIST_STATUS:
        print(f"Scanning {COCOS_SRC} ...")
        files = scan_js_files()
        print(f"Found {len(files)} .js files")
        existing = parse_existing_status()
        print(f"Loaded {len(existing)} entries from per-file-status.md")
        print_wave_list(files, existing, LIST_WAVE, LIST_STATUS)
        return

    print(f"Scanning {COCOS_SRC} ...")
    files = scan_js_files()
    print(f"Found {len(files)} .js files")

    existing = parse_existing_status()
    print(f"Loaded {len(existing)} entries from per-file-status.md")

    statuses = print_summary(files, existing)

    if UPDATE_MODE:
        print("\n--- Updating per-file-status.md ---")
        update_status_file(files, existing)
        print("\n--- Updating wave-N.md files ---")
        update_wave_files(files, existing)
    else:
        print("\nRun with --update to write changes to per-file-status.md")


if __name__ == "__main__":
    main()
