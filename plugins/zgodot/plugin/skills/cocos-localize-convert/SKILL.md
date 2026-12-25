---
name: cocos-localize-convert
description: "Utility: Convert Cocos localize JSON files (lang_xx.txt) sang Godot CSV translation format. Chuẩn hoá tất cả param từ %s/%d sang {name} để match Godot tr().format() rule."
user-invocable: false
---

# cocos-localize-convert — Cocos i18n → Godot CSV

## Project Root Discovery (PHẢI check trước)

```
1. Glob "client-cocos/res/localize/**/*.txt" trong CWD
   - Tìm thấy → COCOS_ROOT = CWD, GODOT_ROOT = CWD/client
   - Không thấy → Hỏi user:
     "Không tìm thấy client-cocos/res/localize/ trong CWD.
      Path Cocos2d-JSB project (chứa client-cocos/)? 
      Path Godot project (chứa client/)?"

2. Gọi script với --cocos-root và --godot-root args (xem Python script bên dưới)
```

## Usage

```
/cocos-localize-convert                 # convert tất cả 7 lang
/cocos-localize-convert --check KEY     # check 1 key có trong source và output chưa
/cocos-localize-convert --dry-run       # preview không ghi file
```

## Source (Cocos)

```
client-cocos/res/localize/{lang}/lang_{lang}.txt    ← JSON format
```

**Structure** (JSON mặc dù ext `.txt`):
```json
{
  "text": {
    "lang_card_title_DEFAULT": "?",
    "lang_card_title_DEFUSE": "Escape",
    "ERROR_CODE_DES": "Failed - error code (%s)",
    "lang_item_expired_duration": "Expire after{days}{hours}{minutes}{seconds}",
    ...
  },
  "img":   { },
  "sound": { }
}
```

**Ngôn ngữ có sẵn:** `en`, `vi`, `th`, `br`, `id`, `mm`, `mx` (7 langs, mỗi lang ~699 keys).

**Param format Cocos:**
- C-style: `%s`, `%d`, `%f` — dùng với string format
- Brace-style: `{days}`, `{hours}`, `{name}` — dùng với object replace

## Target (Godot)

```
client/assets/translations/translations.csv
```

**Format Godot CSV translation:**
```csv
keys,en,vi,th,br,id,mm,mx
lang_card_title_DEFAULT,?,?,?,?,?,?,?
lang_card_title_DEFUSE,Escape,Thoát,หนี,Escapar,Keluar,လွတ်,Escapar
ERROR_CODE_DES,Failed - error code ({code}),Lỗi - mã ({code}),...
lang_item_expired_duration,Expire after {days} {hours} {minutes} {seconds},...
```

**Setup trong Godot `project.godot`:**
```
[internationalization]
locale/translations=PackedStringArray("res://assets/translations/translations.en.translation", ...)
```

Godot auto-import `.csv` → tạo `.translation` files per column (en.translation, vi.translation, ...).

## Param Normalization Rules

Godot `tr().format()` dùng **brace-style** (`{name}`), KHÔNG dùng `%` (xem CLAUDE.md i18n rules).

### Rule 1: `{brace}` → giữ nguyên

```
Cocos:  "Expire after{days}{hours}{minutes}{seconds}"
Godot:  "Expire after {days} {hours} {minutes} {seconds}"
```
Thêm space trước/sau brace để readable. Param name giữ nguyên.

### Rule 2: `%s`, `%d`, `%f` → `{name}` có nghĩa

Script convert tự động dùng **positional naming**: `%s` thứ 1 → `{arg1}`, `%s` thứ 2 → `{arg2}`, v.v.

```
Cocos:  "Failed - error code (%s)"
Godot:  "Failed - error code ({arg1})"
```

**Limitation:** positional name `{arg1}` không meaningful. Để có tên đẹp (`{code}`), cần manual rename sau convert — script sẽ log ra danh sách key có `%` cần review.

### Rule 3: `%%` → `%` (escape)

Hiếm khi dùng. Nếu có, script giữ nguyên.

## Godot Usage Standard (MANDATORY)

Sau khi convert xong, GDScript code phải dùng:

### Static text (không param)

```gdscript
label.text = tr("lang_card_title_DEFUSE")
```

Hoặc trong `.tscn` (set enable auto-translate):
```
[node name="Label" type="Label"]
text = "lang_card_title_DEFUSE"
auto_translate_mode = 1  # AUTO_TRANSLATE_MODE_ALWAYS
```

### Parameterized text

```gdscript
# Brace param
label.text = tr("lang_item_expired_duration").format({
    "days": days_left,
    "hours": hours_left,
    "minutes": mins_left,
    "seconds": secs_left,
})

# Positional param (từ %s convert)
label.text = tr("ERROR_CODE_DES").format({"arg1": error_code})
```

### ❌ CẤM

```gdscript
# CẤM dùng % operator với tr()
label.text = tr("ERROR_CODE_DES") % error_code  # WRONG

# CẤM hardcode translation
label.text = "Error code (%d)" % error_code  # WRONG — no i18n

# CẤM nối string
label.text = tr("prefix") + " " + tr("suffix")  # WRONG — word order khác theo lang
```

### RichTextLabel + image inline

Với text có image nhúng, KHÔNG embed `[img]` vào CSV. Thay vào đó compose runtime:

```gdscript
# CẤM trong CSV: "You got [img]res://icon.png[/img] reward"
# ✅ ĐÚNG: split text, add_image riêng

var rtl: RichTextLabel = $Label
rtl.clear()
rtl.append_text(tr("reward_prefix"))  # "You got "
rtl.add_image(preload("res://assets/icons/coin.png"))
rtl.append_text(" " + tr("reward_suffix"))  # " reward"
```

## Python Converter Script

Tạo tại `.claude/skills/cocos-localize-convert/convert_localize.py`:

```python
#!/usr/bin/env python3
"""
Convert Cocos localize JSON → Godot CSV.

Usage:
    python3 .claude/skills/cocos-localize-convert/convert_localize.py
    python3 .claude/skills/cocos-localize-convert/convert_localize.py --dry-run
    python3 .claude/skills/cocos-localize-convert/convert_localize.py --check KEY
"""

import json
import csv
import re
import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent  # fallback only
# Prefer --cocos-root / --godot-root args
COCOS_LOCALIZE = None  # set after arg parse
GODOT_OUT      = None  # set after arg parse

LANGS = ["en", "vi", "th", "br", "id", "mm", "mx"]

# Regex for %s, %d, %f (with optional width/precision like %2d, %.2f)
PERCENT_RE = re.compile(r'%(?:[-+ #0]*\d*(?:\.\d+)?)?[sdf]')

def normalize_percent_params(text: str) -> str:
    """
    Convert C-style %s/%d/%f to positional {argN}.
    %s → {arg1}, second %s → {arg2}, ...
    """
    counter = [0]
    def repl(_m):
        counter[0] += 1
        return f"{{arg{counter[0]}}}"
    return PERCENT_RE.sub(repl, text)

def normalize_brace_params(text: str) -> str:
    """
    Add spaces around braces for readability.
    "text{a}{b}" → "text {a} {b}"
    Only if no space already.
    """
    # Add space before { if missing
    text = re.sub(r'(?<! )\{(\w+)\}', r' {\1}', text)
    # Add space after } if missing and next char is alphanumeric
    text = re.sub(r'\}(?=\w)', '} ', text)
    return text.strip()

def load_lang(lang: str) -> dict:
    path = COCOS_LOCALIZE / lang / f"lang_{lang}.txt"
    if not path.exists():
        print(f"⚠️  Missing: {path}")
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("text", {})

def convert_all(dry_run: bool = False):
    # Load all langs
    data = {lang: load_lang(lang) for lang in LANGS}

    # Union of all keys (use en as base, add missing from others)
    all_keys = set()
    for lang_data in data.values():
        all_keys.update(lang_data.keys())
    # Sort: keep en order if possible, then extras
    en_order = list(data.get("en", {}).keys())
    extras = sorted(all_keys - set(en_order))
    keys_sorted = en_order + extras

    # Track keys with % params for manual review
    percent_keys = []

    rows = [["keys"] + LANGS]
    for key in keys_sorted:
        row = [key]
        has_percent = False
        for lang in LANGS:
            val = data[lang].get(key, "")
            if "%" in val and PERCENT_RE.search(val):
                has_percent = True
                val = normalize_percent_params(val)
            if "{" in val:
                val = normalize_brace_params(val)
            row.append(val)
        if has_percent:
            percent_keys.append(key)
        rows.append(row)

    if dry_run:
        print(f"Would write {len(rows)-1} keys × {len(LANGS)} langs → {GODOT_OUT}")
    else:
        GODOT_OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(GODOT_OUT, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
            w.writerows(rows)
        print(f"✅ Written: {GODOT_OUT}")
        print(f"   Keys: {len(rows)-1} | Langs: {len(LANGS)}")

    # Report keys with % params
    if percent_keys:
        print(f"\n⚠️  {len(percent_keys)} keys có %s/%d/%f — positional {{argN}}, cần rename manual:")
        for k in percent_keys[:20]:
            val = data.get("en", {}).get(k, "")
            print(f"   {k}  →  {val}")
        if len(percent_keys) > 20:
            print(f"   ... +{len(percent_keys)-20} more")

def check_key(key: str):
    for lang in LANGS:
        val = load_lang(lang).get(key, "❌ missing")
        print(f"  {lang}: {val}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check", default=None, metavar="KEY")
    parser.add_argument("--cocos-root", default=None,
                        help="Path to project containing client-cocos/ (default: auto-detect)")
    parser.add_argument("--godot-root", default=None,
                        help="Path to Godot project containing client/ (default: same as cocos-root)")
    args = parser.parse_args()

    cocos_root = Path(args.cocos_root) if args.cocos_root else PROJECT_ROOT
    godot_root = Path(args.godot_root) if args.godot_root else cocos_root
    COCOS_LOCALIZE = cocos_root / "client-cocos" / "res" / "localize"
    GODOT_OUT = godot_root / "client" / "assets" / "translations" / "translations.csv"

    if args.check:
        check_key(args.check)
    else:
        convert_all(args.dry_run)
```

## AI Steps

Khi user gọi `/cocos-localize-convert`:

1. **Check** script `.claude/skills/cocos-localize-convert/convert_localize.py` tồn tại — nếu chưa, tạo từ template trên
2. **Run** `python3 .claude/skills/cocos-localize-convert/convert_localize.py --dry-run` để preview count
3. **Confirm** với user số keys/langs
4. **Run** `python3 .claude/skills/cocos-localize-convert/convert_localize.py` để ghi CSV
5. **Report** danh sách keys có `%s/%d` → positional `{argN}` (cần user rename manual cho có nghĩa)
6. **Verify** bằng cách mở CSV trong Godot editor → check `translations.csv.import` tự tạo
7. **Update** `project.godot` thêm locale list (nếu chưa có)

## File Naming Standard

- **Source (Cocos):** `lang_en.txt`, `lang_vi.txt`, ... (giữ nguyên trong `client-cocos/`, không động)
- **Target (Godot):** `client/assets/translations/translations.csv`
  - 1 file CSV cho tất cả langs (columns = lang codes)
  - Godot auto-generate `translations.en.translation`, `translations.vi.translation`, ... từ CSV

## Manual Post-Processing Checklist

Sau khi chạy script:

- [ ] Review danh sách keys có `{arg1}` — rename thành `{code}`, `{name}`, `{count}`... cho có nghĩa
- [ ] Verify 7 langs có cùng số keys (mm có thể thiếu 1 so với en)
- [ ] Test load trong Godot: `print(tr("lang_card_title_DEFUSE"))` → phải ra "Escape"
- [ ] Test runtime switch locale: `TranslationServer.set_locale("vi")` → reload UI
- [ ] Check `.tscn` có set `auto_translate_mode = 1` cho static text
- [ ] Check GDScript không dùng `%` operator với `tr()` calls (grep `tr\(.*\) %`)
