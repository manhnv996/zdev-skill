"""Scan a region of Cocos JS source for runtime-mutation calls.

Used by zcocos-effect step 03 (detect-effects). Pure-text heuristic scanner —
not a JS parser. Classifies each mutation into a porting tier and flags whether
the call is live (not commented out). The skill greps Cocos for exact values;
this helper finds and classifies the call sites.

Tiers (see spec 2026-05-22-zcocos-effect-runtime-mutation-design.md):
  PORT             — auto code-gen (tween / property swap / spawn)
  PORT_CONDITIONAL — spine playback; gen only if .spine-json already converted
  DEFER            — particle / custom GLSL shader; detect + log, do not port
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# kind -> tier. Order does not matter; lookup only.
_KIND_TIER = {
    # PORT — tween driver
    "runAction": "PORT",
    # PORT — property swaps
    "setTexture": "PORT",
    "loadTexture": "PORT",
    "setSpriteFrame": "PORT",
    "setColor": "PORT",
    "setFontName": "PORT",
    "setTTFConfig": "PORT",
    "setSystemFontName": "PORT",
    "setPercentage": "PORT",
    # PORT — dynamic spawn
    "addChild": "PORT",
    "removeFromParent": "PORT",
    "removeChild": "PORT",
    # PORT_CONDITIONAL — spine playback (asset must be pre-converted)
    "play": "PORT_CONDITIONAL",
    "setAnimation": "PORT_CONDITIONAL",
    # DEFER — shader / effect manager
    "setShaderProgram": "DEFER",
}

# Limitation: chained calls like getNode().runAction() are not matched; the
# target must be a plain dotted property path (this.a.b), not a call result.
# Match `<target>.<method>(` where target is a dotted/this expression.
# Capture target (without trailing dot) and method name.
_CALL_RE = re.compile(
    r"(?P<target>(?:this|[A-Za-z_$][\w$]*)(?:\.[A-Za-z_$][\w$]*)*)\."
    r"(?P<method>" + "|".join(re.escape(k) for k in _KIND_TIER) + r")\s*\("
)


@dataclass
class Hit:
    kind: str        # method name, e.g. "runAction"
    tier: str        # PORT | PORT_CONDITIONAL | DEFER
    target: str      # receiver expr, e.g. "this.imgBgRight"
    line: int        # 1-based line number in the scanned source
    live: bool       # True if not inside a // or /* */ comment
    raw: str         # the source line (stripped)


def _comment_mask(src: str) -> list[bool]:
    """Return per-char list: True if char is inside a comment.

    Handles // line comments and /* */ block comments. Not string-aware
    (good enough for Cocos action call detection; strings rarely contain
    `.runAction(` patterns and false-negatives only over-skip).
    Known false-negative: `//` inside a string (e.g. "http://...") masks the
    rest of that line even if live calls follow. Uncommon in practice.
    """
    mask = [False] * len(src)
    i, n = 0, len(src)
    in_block = False
    in_line = False
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if in_block:
            mask[i] = True
            if c == "*" and nxt == "/":
                mask[i + 1] = True
                i += 2
                in_block = False
                continue
        elif in_line:
            mask[i] = True
            if c == "\n":
                in_line = False
        else:
            if c == "/" and nxt == "/":
                in_line = True
                mask[i] = True
            elif c == "/" and nxt == "*":
                in_block = True
                mask[i] = True
        i += 1
    return mask


def scan(src: str, include_commented: bool = False) -> list[Hit]:
    """Find runtime-mutation call sites in `src`.

    By default returns only live (non-commented) hits. Pass
    include_commented=True to also return commented-out hits (for the
    'skipped-commented' report section).
    """
    mask = _comment_mask(src)
    # Precompute line starts for line-number lookup.
    line_starts = [0]
    for m in re.finditer(r"\n", src):
        line_starts.append(m.end())

    def line_of(pos: int) -> int:
        # binary-ish: line_starts is sorted; find last start <= pos
        lo, hi = 0, len(line_starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if line_starts[mid] <= pos:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    lines = src.splitlines()
    hits: list[Hit] = []
    for m in _CALL_RE.finditer(src):
        pos = m.start("method")
        live = not mask[pos]
        if not live and not include_commented:
            continue
        ln = line_of(pos)
        raw = lines[ln - 1].strip() if 1 <= ln <= len(lines) else ""
        kind = m.group("method")
        hits.append(
            Hit(
                kind=kind,
                tier=_KIND_TIER[kind],
                target=m.group("target"),
                line=ln,
                live=live,
                raw=raw,
            )
        )
    return hits
