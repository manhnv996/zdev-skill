"""Convert a Cocos JSON config to a Godot .tres holding the whole parsed JSON in a single
`data: Dictionary` field on a script-backed Resource. Pre-parses so runtime load is instant
(no JSON.parse cost at boot). Game-agnostic.

Usage:
    python json_to_tres.py \\
        --entity-id ENT.ChannelConfig \\
        --class-name ChannelConfig \\
        --source-json <client_path>/res/jsons/Channel.json \\
        --gd-out <godot_path>/modules/lobby/data/channel_config.gd \\
        --tres-out <godot_path>/assets/config/channel_config.tres \\
        --gd-res-path res://modules/lobby/data/channel_config.gd

Produces:
  - <gd-out>: Resource subclass skeleton with a single `@export var data: Dictionary` (created
    only if it doesn't exist; never overwrites — preserves any accessor methods impl added).
  - <tres-out>: .tres binding the script + the parsed JSON as `data`. Always overwritten so
    re-runs pick up source JSON edits.

Runtime use:
    var cfg := load("res://assets/config/channel_config.tres") as ChannelConfig
    var struct := cfg.data["CashGameStructure"]["CG_1"]["goldBet"]
"""
from __future__ import annotations
import os, argparse, json


_GD_SKELETON = """class_name {class_name}
extends Resource

## Whole parsed JSON from {source_rel}. Loaded once via .tres; runtime reads are dict lookups.
@export var data: Dictionary = {{}}
"""


def _emit_value(v) -> str:
    """Emit one Python value in Godot .tres literal syntax. Godot accepts JSON-ish dicts/arrays
    with double-quoted string keys; ints, floats, true/false, null map verbatim."""
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "null"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        return "[" + ", ".join(_emit_value(x) for x in v) + "]"
    if isinstance(v, dict):
        parts = [f"{json.dumps(str(k), ensure_ascii=False)}: {_emit_value(val)}" for k, val in v.items()]
        return "{" + ", ".join(parts) + "}"
    raise TypeError(f"unsupported value type: {type(v).__name__}")


def _emit_tres(class_name: str, gd_res_path: str, data) -> str:
    return (
        f'[gd_resource type="Resource" script_class="{class_name}" format=3]\n'
        f'\n'
        f'[ext_resource type="Script" path="{gd_res_path}" id="1_cfg"]\n'
        f'\n'
        f'[resource]\n'
        f'script = ExtResource("1_cfg")\n'
        f'data = {_emit_value(data)}\n'
    )


def convert(source_json: str, gd_out: str, tres_out: str, class_name: str,
            gd_res_path: str, source_rel: str) -> None:
    with open(source_json, "r", encoding="utf-8") as f:
        data = json.load(f)
    os.makedirs(os.path.dirname(gd_out), exist_ok=True)
    if not os.path.isfile(gd_out):
        with open(gd_out, "w", encoding="utf-8", newline="\n") as f:
            f.write(_GD_SKELETON.format(class_name=class_name, source_rel=source_rel))
    os.makedirs(os.path.dirname(tres_out), exist_ok=True)
    with open(tres_out, "w", encoding="utf-8", newline="\n") as f:
        f.write(_emit_tres(class_name, gd_res_path, data))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Convert Cocos JSON config to a Godot .tres.")
    ap.add_argument("--source-json", required=True, help="absolute path to the source JSON file")
    ap.add_argument("--gd-out", required=True, help="absolute path to write the .gd Resource skeleton")
    ap.add_argument("--tres-out", required=True, help="absolute path to write the .tres data file")
    ap.add_argument("--class-name", required=True, help="Godot class_name for the Resource (PascalCase)")
    ap.add_argument("--gd-res-path", required=True,
                    help="res:// path to the .gd script as it appears in the Godot project")
    ap.add_argument("--source-rel", default="",
                    help="relative path of source JSON (for skeleton docstring); default empty")
    args = ap.parse_args(argv)
    convert(args.source_json, args.gd_out, args.tres_out, args.class_name,
            args.gd_res_path, args.source_rel or os.path.basename(args.source_json))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
