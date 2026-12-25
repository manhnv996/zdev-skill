"""Classify what an export (language_tool/excel_to_json.ps1) changed in res/localize/lang_*.json.

Compares every lang_*.json of the working tree (or --new-dir) with git HEAD, entry by entry (duplicate keys kept):
  task      keys of this task (--task-keys): expected
  new       keys that were not in HEAD: fine (other features already added to Excel)
  changed   keys whose text changed outside this task: remind the user (old -> new, Vietnamese first)
  removed   keys that left the files: warn; usually a draft key added to lang_vi.json that is not in Excel yet
            (status-draft). "used in src" means code still reads it and would show the raw key.
Also stops on a whole-file rewrite (line endings, indent, BOM) so a format change is never committed by accident.

Usage, from the Client repo root:
  python .claude/skills/dev-languagetool/scripts/lang_diff.py --task-keys key_a,key_b [--new-dir <folder>]
"""
import argparse
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
LINE = re.compile(r'^    "((?:[^"\\]|\\.)*)": "((?:[^"\\]|\\.)*)",?$')
LOCALIZE = "res/localize"


def parse(text):
    """Entries in file order: list of (key, json-escaped value); None when the text is not one entry per line."""
    entries = []
    for line in text.split("\n"):
        m = LINE.match(line.rstrip("\r"))
        if m:
            entries.append((m.group(1), m.group(2)))
    return entries


def head_text(repo, rel):
    try:
        raw = subprocess.run(["git", "-C", repo, "show", "HEAD:" + rel], capture_output=True, check=True).stdout
    except subprocess.CalledProcessError:
        return None
    return raw.decode("utf-8")


def as_map(entries):
    result = {}
    for key, value in entries:
        result.setdefault(key, []).append(value)
    return result


def used_in_src(repo, key):
    out = subprocess.run(["git", "-C", repo, "grep", "-l", "-F", '"' + key + '"', "--", "src"],
                         capture_output=True).stdout.decode("utf-8", "replace").split()
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    parser.add_argument("--task-keys", default="")
    parser.add_argument("--new-dir", default="")
    args = parser.parse_args()
    repo = os.path.abspath(args.repo)
    task_keys = {k.strip() for k in args.task_keys.split(",") if k.strip()}
    new_dir = args.new_dir or os.path.join(repo, LOCALIZE)
    files = sorted(f for f in os.listdir(new_dir) if f.startswith("lang_") and f.endswith(".json"))

    changed_by_key = {}  # key -> {lang: (old list, new list)}
    status = {}  # key -> new / removed / changed
    stop = False
    for name in files:
        lang = name[5:-5]
        with open(os.path.join(new_dir, name), "rb") as f:
            new_raw = f.read()
        old_text = head_text(repo, LOCALIZE + "/" + name)
        new_text = new_raw.decode("utf-8")
        if old_text is None:
            print("NEW FILE", name)
            continue
        # git may store the files with LF (autocrlf); the export writes CRLF like ExcelToJson.exe.
        old_text = old_text.replace("\r\n", "\n")
        if old_text == new_text.replace("\r\n", "\n"):
            continue
        old_lines = old_text.split("\n")
        new_lines = new_text.replace("\r\n", "\n").split("\n")
        if new_raw.startswith(b"\xef\xbb\xbf") or "\r\n" not in new_text or len(new_lines) < 3:
            print("STOP", name, "format changed (BOM / line endings): do not commit, check the export")
            stop = True
            continue
        same = len(set(old_lines) & set(new_lines))
        if same < min(len(old_lines), len(new_lines)) // 2:
            print("STOP", name, "most lines differ (format rewrite?): do not commit, check the export")
            stop = True
            continue
        old_map = as_map(parse(old_text))
        new_map = as_map(parse(new_text))
        for key in set(old_map) | set(new_map):
            old_v, new_v = old_map.get(key), new_map.get(key)
            if old_v == new_v:
                continue
            changed_by_key.setdefault(key, {})[lang] = (old_v, new_v)
            if old_v is None:
                status.setdefault(key, "new")
            elif new_v is None:
                status[key] = "removed" if status.get(key) in (None, "removed") else "changed"
            else:
                status[key] = "changed"

    def vi_pair(key):
        langs = changed_by_key[key]
        lang = "vi" if "vi" in langs else sorted(langs)[0]
        old_v, new_v = langs[lang]
        return lang, (old_v or ["-"])[-1], (new_v or ["-"])[-1]

    groups = {"task": [], "new": [], "changed": [], "removed": []}
    for key in sorted(changed_by_key):
        groups["task" if key in task_keys else status[key]].append(key)

    print("== task keys (expected): %d" % len(groups["task"]))
    for key in groups["task"]:
        lang, old_v, new_v = vi_pair(key)
        print("  %s [%s] %s -> %s (%d languages)" % (key, lang, old_v, new_v, len(changed_by_key[key])))
    missing = sorted(task_keys - set(groups["task"]))
    if missing:
        print("  task keys with no change in the files: " + ", ".join(missing))
    print("== new keys from other work (OK): %d" % len(groups["new"]))
    for key in groups["new"]:
        lang, _, new_v = vi_pair(key)
        print("  %s [%s] %s" % (key, lang, new_v))
    print("== text changed outside this task (remind the user): %d" % len(groups["changed"]))
    for key in groups["changed"]:
        lang, old_v, new_v = vi_pair(key)
        print("  %s [%s] %s -> %s (%s)" % (key, lang, old_v, new_v, ",".join(sorted(changed_by_key[key]))))
    print("== removed keys (warn): %d" % len(groups["removed"]))
    for key in groups["removed"]:
        users = used_in_src(repo, json_key(key))
        print("  %s %s" % (key, ("USED in " + ", ".join(users[:3])) if users else "not used in src"))
    if stop:
        sys.exit(2)


def json_key(escaped):
    return escaped.replace('\\"', '"').replace("\\\\", "\\")


if __name__ == "__main__":
    main()
