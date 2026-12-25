#!/usr/bin/env python3
"""
cocos-bind-nodes: Convert @export var → @onready var $NodePath
Parse .tscn node names, then rewrite .gd file bindings.
"""

import re
import json
import argparse
from pathlib import Path


def parse_tscn_nodes(tscn_path: str) -> dict[str, str]:
    """
    Parse .tscn file, return dict: node_name → godot_path (e.g. "img_bg" → "img_bg")
    For nested nodes: "html_elo" → "node_elo/html_elo"
    Root node is excluded.
    """
    nodes = {}  # name → path_from_root
    # Track node hierarchy: parent_path → list of children
    # Format in .tscn: [node name="X" type="Y" parent="."] or parent="some/path"
    node_pattern = re.compile(r'\[node name="([^"]+)"[^\]]*parent="([^"]+)"\]')

    with open(tscn_path, "r", encoding="utf-8") as f:
        content = f.read()

    for match in node_pattern.finditer(content):
        name = match.group(1)
        parent = match.group(2)

        if parent == ".":
            # Direct child of root
            path = name
        else:
            # Nested: parent is already a path from root
            path = f"{parent}/{name}"

        nodes[name] = path

    return nodes


def parse_export_vars(gd_content: str) -> list[tuple[int, str, str, str]]:
    """
    Find all @export var lines.
    Returns list of (line_index, var_name, type_hint, full_line)
    """
    results = []
    lines = gd_content.split("\n")
    # Match: @export var name: Type (optional = default_value)
    pattern = re.compile(r'^(\s*)@export\s+var\s+(\w+)\s*:\s*(\w+)(.*)')

    for i, line in enumerate(lines):
        m = pattern.match(line)
        if m:
            indent = m.group(1)
            var_name = m.group(2)
            type_hint = m.group(3)
            rest = m.group(4)  # e.g. " = null" or ""
            results.append((i, var_name, type_hint, indent, rest))

    return results


def convert_gd_file(gd_path: str, tscn_path: str, dry_run: bool = False) -> dict:
    """
    Convert @export var → @onready var in gd_path using node names from tscn_path.
    Returns stats: {converted, warned, skipped}
    """
    nodes = parse_tscn_nodes(tscn_path)

    with open(gd_path, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.split("\n")
    export_pattern = re.compile(r'^(\s*)@export\s+var\s+(\w+)\s*:\s*(\w+)(.*)')

    stats = {"converted": 0, "warned": 0, "skipped": 0}
    new_lines = []

    for line in lines:
        m = export_pattern.match(line)
        if not m:
            new_lines.append(line)
            continue

        indent = m.group(1)
        var_name = m.group(2)
        type_hint = m.group(3)
        # rest might be " = null" or empty — we drop default value for @onready

        if var_name in nodes:
            node_path = nodes[var_name]
            new_line = f"{indent}@onready var {var_name}: {type_hint} = ${node_path}"
            new_lines.append(new_line)
            stats["converted"] += 1
            print(f"  ✅ {var_name}: {type_hint} → ${node_path}")
        else:
            # Node not found in tscn — keep @export but warn
            new_lines.append(line + "  # WARN: node not found in tscn")
            stats["warned"] += 1
            print(f"  ⚠️  {var_name} — not found in {Path(tscn_path).name}")

    new_content = "\n".join(new_lines)

    if not dry_run:
        with open(gd_path, "w", encoding="utf-8") as f:
            f.write(new_content)

    return stats


def run_single(gd_path: str, tscn_path: str, dry_run: bool) -> None:
    print(f"\n🔄 {Path(gd_path).name} ← {Path(tscn_path).name}")
    stats = convert_gd_file(gd_path, tscn_path, dry_run)
    print(f"   → converted: {stats['converted']}, warned: {stats['warned']}")
    if dry_run:
        print("   (dry-run — file not modified)")


def run_batch(mapping_path: str, dry_run: bool) -> None:
    with open(mapping_path, "r", encoding="utf-8") as f:
        mapping = json.load(f)

    total = {"converted": 0, "warned": 0}
    for entry in mapping:
        gd = entry["gd"]
        tscn = entry["tscn"]
        if not Path(gd).exists():
            print(f"  ❌ SKIP (gd not found): {gd}")
            continue
        if not Path(tscn).exists():
            print(f"  ❌ SKIP (tscn not found): {tscn}")
            continue
        print(f"\n🔄 {Path(gd).name} ← {Path(tscn).name}")
        stats = convert_gd_file(gd, tscn, dry_run)
        print(f"   → converted: {stats['converted']}, warned: {stats['warned']}")
        total["converted"] += stats["converted"]
        total["warned"] += stats["warned"]

    print(f"\n{'='*50}")
    print(f"TOTAL: {total['converted']} converted, {total['warned']} warned")
    if dry_run:
        print("(dry-run — no files modified)")


def main():
    parser = argparse.ArgumentParser(description="Convert @export var → @onready var using .tscn node names")
    parser.add_argument("--gd", help="Path to .gd file")
    parser.add_argument("--tscn", help="Path to .tscn file")
    parser.add_argument("--batch", help="Path to mapping.json for batch mode")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing")
    args = parser.parse_args()

    if args.batch:
        run_batch(args.batch, args.dry_run)
    elif args.gd and args.tscn:
        run_single(args.gd, args.tscn, args.dry_run)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
