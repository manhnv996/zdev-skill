#!/usr/bin/env python3
"""Convert Cocos localize JSON -> Godot CSV translation.

Project layout (Laviuda):
    Cocos:  LaviudaProClient/res/localize/{eng,mex,tha}/lang_{name}.json
    Godot:  laviuda-client/client/assets/translations/translations.csv

Cocos lang folder name != ISO code (eng/mex/tha != en/es/th).
Godot CSV columns use ISO codes: en, es, th.
"""

import json
import csv
import re
import argparse
from pathlib import Path

COCOS_LOCALIZE = Path("/Volumes/MinhTrung/proj/laviuda/LaviudaProClient/res/localize")
GODOT_OUT = Path("/Volumes/MinhTrung/proj/laviuda/laviuda-client/client/assets/translations/translations.csv")

# Cocos folder -> ISO locale code
LANG_MAP = {
    "eng": "en",
    "mex": "es",
    "tha": "th",
}

PERCENT_NAMED = re.compile(r'%([a-zA-Z][a-zA-Z0-9_]*)')
PERCENT_CLASSIC = re.compile(r'%(?:[-+ #0]*\d*(?:\.\d+)?)?([sdfgix])')


def normalize(text: str, percent_log: list, key: str) -> str:
    if not isinstance(text, str) or "%" not in text:
        return text
    # Escape %% first to avoid touching it
    placeholder = "\x00DOUBLE_PERCENT\x00"
    out = text.replace("%%", placeholder)

    # %name -> {name}
    out = PERCENT_NAMED.sub(lambda m: "{" + m.group(1) + "}", out)

    # %s/%d/%f -> {arg1}, {arg2}, ...
    counter = [0]
    def classic_repl(_m):
        counter[0] += 1
        return "{arg" + str(counter[0]) + "}"
    new_out = PERCENT_CLASSIC.sub(classic_repl, out)
    if counter[0] > 0:
        percent_log.append((key, text))

    out = new_out.replace(placeholder, "%")
    return out


def load_lang(folder: str) -> dict:
    path = COCOS_LOCALIZE / folder / f"lang_{folder}.json"
    if not path.exists():
        print(f"⚠️  Missing: {path}")
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("text", {})


def convert(dry_run: bool = False):
    raw = {folder: load_lang(folder) for folder in LANG_MAP}
    iso_codes = list(LANG_MAP.values())

    # Union of keys; keep eng order first, then extras
    eng_keys = list(raw["eng"].keys())
    all_keys = set()
    for d in raw.values():
        all_keys.update(d.keys())
    extras = sorted(all_keys - set(eng_keys))
    keys_sorted = eng_keys + extras

    percent_log = []
    rows = [["keys"] + iso_codes]
    for key in keys_sorted:
        row = [key]
        for folder, iso in LANG_MAP.items():
            val = raw[folder].get(key, "")
            row.append(normalize(val, percent_log, f"{iso}:{key}"))
        rows.append(row)

    print(f"Total keys (union): {len(keys_sorted)}")
    print(f"  eng: {len(raw['eng'])}, mex: {len(raw['mex'])}, tha: {len(raw['tha'])}")
    print(f"  langs (ISO): {iso_codes}")

    if dry_run:
        print(f"DRY RUN — would write to {GODOT_OUT}")
    else:
        GODOT_OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(GODOT_OUT, "w", encoding="utf-8", newline="") as f:
            csv.writer(f, quoting=csv.QUOTE_MINIMAL).writerows(rows)
        print(f"✅ Written: {GODOT_OUT}")

    if percent_log:
        print(f"\n⚠️  {len(percent_log)} entries có %s/%d/%f → positional {{argN}}, cần rename manual:")
        for k, v in percent_log[:15]:
            print(f"   [{k}]  {v[:90]!r}")
        if len(percent_log) > 15:
            print(f"   ... +{len(percent_log) - 15} more")


def check_key(key: str):
    for folder, iso in LANG_MAP.items():
        val = load_lang(folder).get(key, "❌ missing")
        print(f"  {iso} ({folder}): {val!r}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--check", default=None, metavar="KEY")
    args = p.parse_args()
    if args.check:
        check_key(args.check)
    else:
        convert(args.dry_run)
