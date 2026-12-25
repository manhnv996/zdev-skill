#!/bin/bash
# design-grader.sh — kiểm tra output của design-gen phase
# Usage: bash design-grader.sh <project-root> <feature>
# Exit 0 = PASS, Exit 1 = FAIL

PROJECT_DIR="${1:-$(pwd)}"
FEATURE="${2}"

if [ -z "$FEATURE" ]; then
  echo "Usage: design-grader.sh <project-root> <feature>"
  exit 1
fi

DESIGN_DIR="$PROJECT_DIR/specs/$FEATURE/design"
CHECKLIST="$PROJECT_DIR/specs/$FEATURE/checklist.yml"
HANDOFF="$PROJECT_DIR/specs/$FEATURE/handoff/design-to-code.yml"

pass=0
fail=0
issues=()

check() {
  local label="$1"
  local result="$2"   # "ok" hoặc "fail"
  local detail="$3"
  if [ "$result" = "ok" ]; then
    echo "  ✓ $label"
    pass=$((pass + 1))
  else
    echo "  ✗ $label — $detail"
    issues+=("$label: $detail")
    fail=$((fail + 1))
  fi
}

check_nonempty_section() {
  # "ok" nếu section tồn tại VÀ có ít nhất 1 dòng nội dung sau heading
  local file="$1"
  local section="$2"
  local content
  content=$(awk "/^## $section/{found=1; next} found && /^## /{exit} found{print}" "$file" 2>/dev/null \
            | grep -v '^\s*$' | head -1)
  [ -n "$content" ] && echo "ok" || echo "fail"
}

# Flat layout: 5 file riêng lẻ
# Split layout: có index.md + subfolders
is_split() {
  [ -f "$DESIGN_DIR/index.md" ]
}

echo ""
echo "════════════════════════════════════════"
echo "  Design Grader — feature: $FEATURE"
if is_split; then
  echo "  Layout: SPLIT"
else
  echo "  Layout: FLAT"
fi
echo "════════════════════════════════════════"

# ── 1. Files bắt buộc ─────────────────────
echo ""
echo "[ Files ]"

if is_split; then
  [ -f "$DESIGN_DIR/index.md" ] \
    && check "index.md exists" "ok" "" \
    || check "index.md exists" "fail" "file not found"
  [ -d "$DESIGN_DIR/nodes" ] \
    && check "nodes/ exists" "ok" "" \
    || check "nodes/ exists" "fail" "folder not found"
  [ -d "$DESIGN_DIR/flow" ] \
    && check "flow/ exists" "ok" "" \
    || check "flow/ exists" "fail" "folder not found"
  [ -d "$DESIGN_DIR/scenarios" ] \
    && check "scenarios/ exists" "ok" "" \
    || check "scenarios/ exists" "fail" "folder not found"
else
  [ -f "$DESIGN_DIR/nodes.md" ] \
    && check "nodes.md exists" "ok" "" \
    || check "nodes.md exists" "fail" "file not found"
  [ -f "$DESIGN_DIR/flow.md" ] \
    && check "flow.md exists" "ok" "" \
    || check "flow.md exists" "fail" "file not found"
  [ -f "$DESIGN_DIR/scenarios.yaml" ] \
    && check "scenarios.yaml exists" "ok" "" \
    || check "scenarios.yaml exists" "fail" "file not found"
fi

# data.yaml và protocol.yaml: flat trong cả 2 layout
[ -f "$DESIGN_DIR/data.yaml" ] \
  && check "data.yaml exists" "ok" "" \
  || check "data.yaml exists" "fail" "file not found"

[ -f "$DESIGN_DIR/protocol.yaml" ] \
  && check "protocol.yaml exists" "ok" "" \
  || check "protocol.yaml exists" "fail" "file not found (nếu no_network thì thêm no_network: true)"

[ -f "$DESIGN_DIR/review.md" ] \
  && check "review.md exists" "ok" "" \
  || check "review.md exists" "fail" "file not found"

[ -f "$CHECKLIST" ] \
  && check "checklist.yml exists" "ok" "" \
  || check "checklist.yml exists" "fail" "file not found"

# ── 2. nodes.md sections ──────────────────
echo ""
if is_split; then
  echo "[ nodes/ — required sections per file ]"
  for f in "$DESIGN_DIR"/nodes/*.md; do
    [ -f "$f" ] || continue
    fname=$(basename "$f")
    for section in "Scene tree" "Node roles"; do
      result=$(check_nonempty_section "$f" "$section")
      check "nodes/$fname: $section" "$result" "section missing or empty"
    done
  done
else
  echo "[ nodes.md — required sections ]"
  if [ -f "$DESIGN_DIR/nodes.md" ]; then
    for section in "Scene tree" "Node roles" "Exported vars"; do
      result=$(check_nonempty_section "$DESIGN_DIR/nodes.md" "$section")
      check "nodes: $section" "$result" "section missing or empty"
    done
  fi
fi

# ── 3. flow.md sections ───────────────────
echo ""
if is_split; then
  echo "[ flow/ — required sections per file ]"
  for f in "$DESIGN_DIR"/flow/*.md; do
    [ -f "$f" ] || continue
    fname=$(basename "$f")
    for section in "States" "Transitions"; do
      result=$(check_nonempty_section "$f" "$section")
      check "flow/$fname: $section" "$result" "section missing or empty"
    done
  done
else
  echo "[ flow.md — required sections ]"
  if [ -f "$DESIGN_DIR/flow.md" ]; then
    for section in "States" "Transitions" "Signals" "Flows chính"; do
      result=$(check_nonempty_section "$DESIGN_DIR/flow.md" "$section")
      check "flow: $section" "$result" "section missing or empty"
    done
  fi
fi

# ── 4. scenarios.yaml count ───────────────
echo ""
if is_split; then
  echo "[ scenarios/ — scenario count ]"
  total=0
  for f in "$DESIGN_DIR"/scenarios/*.yaml; do
    [ -f "$f" ] || continue
    count=$(grep -c "^  - id: S-" "$f" 2>/dev/null || echo 0)
    total=$((total + count))
  done
  if [ "$total" -ge 3 ]; then
    check "scenarios/: ≥3 scenarios total ($total found)" "ok" ""
  else
    check "scenarios/: ≥3 scenarios total ($total found)" "fail" "cần ít nhất 3 scenarios"
  fi
else
  echo "[ scenarios.yaml — scenario count ]"
  if [ -f "$DESIGN_DIR/scenarios.yaml" ]; then
    sc_count=$(grep -c "^  - id: S-" "$DESIGN_DIR/scenarios.yaml" 2>/dev/null || echo 0)
    if [ "$sc_count" -ge 3 ]; then
      check "scenarios: ≥3 scenarios ($sc_count found)" "ok" ""
    else
      check "scenarios: ≥3 scenarios ($sc_count found)" "fail" "cần ít nhất 3 scenarios"
    fi
    # Phải có cả 3 nhóm
    for group in "happy_path" "edge_cases" "error_cases"; do
      if grep -q "^$group:" "$DESIGN_DIR/scenarios.yaml" 2>/dev/null; then
        check "scenarios: $group exists" "ok" ""
      else
        check "scenarios: $group exists" "fail" "group missing"
      fi
    done
  fi
fi

# ── 5. review.md ──────────────────────────
echo ""
echo "[ review.md ]"
if [ -f "$DESIGN_DIR/review.md" ]; then
  if grep -qE "Status: (PASS|NEEDS REVISION)" "$DESIGN_DIR/review.md" 2>/dev/null; then
    check "review: Status declared" "ok" ""
  else
    check "review: Status declared" "fail" "cần có 'Status: PASS' hoặc 'Status: NEEDS REVISION'"
  fi

  # Nếu NEEDS REVISION thì phải có Issues
  if grep -q "NEEDS REVISION" "$DESIGN_DIR/review.md" 2>/dev/null; then
    issues_count=$(awk '/^## Issues/{found=1; next} found && /^## /{exit} found && /^-/{count++} END{print count+0}' "$DESIGN_DIR/review.md")
    if [ "$issues_count" -ge 1 ]; then
      check "review: Issues listed (NEEDS REVISION)" "ok" ""
    else
      check "review: Issues listed (NEEDS REVISION)" "fail" "NEEDS REVISION nhưng không có issue nào trong ## Issues"
    fi
  fi

  # Không được còn ✗ MISSING trong bảng map
  missing_count=$(grep -c "MISSING" "$DESIGN_DIR/review.md" 2>/dev/null || echo 0)
  missing_count=$(echo "$missing_count" | tr -d '[:space:]' | head -c 10)
  if [ "${missing_count:-0}" -eq 0 ] 2>/dev/null; then
    check "review: no MISSING items" "ok" ""
  else
    check "review: no MISSING items" "fail" "$missing_count item(s) còn ✗ MISSING trong bảng map"
  fi
fi

# ── 6. checklist.yml ──────────────────────
echo ""
echo "[ checklist.yml — design keys ]"
if [ -f "$CHECKLIST" ]; then
  for step in clarify gen review grader; do
    if grep -q "^  $step: done" "$CHECKLIST" 2>/dev/null; then
      check "checklist: design.$step = done" "ok" ""
    else
      check "checklist: design.$step = done" "fail" "vẫn còn pending"
    fi
  done
fi

# ── 7. handoff file ───────────────────────
echo ""
echo "[ handoff ]"
if [ -f "$HANDOFF" ]; then
  check "handoff/design-to-code.yml exists" "ok" ""
  for key in feature review; do
    if grep -q "^  $key:\|^$key:" "$HANDOFF" 2>/dev/null; then
      check "handoff: $key present" "ok" ""
    else
      check "handoff: $key present" "fail" "key missing"
    fi
  done
  # Flat: phải có nodes/flow/data/protocol/scenarios
  # Split: phải có index
  if is_split; then
    if grep -q "^  index:" "$HANDOFF" 2>/dev/null; then
      check "handoff: index present (split)" "ok" ""
    else
      check "handoff: index present (split)" "fail" "split layout phải có index: key"
    fi
  else
    for key in nodes flow data protocol scenarios; do
      if grep -q "^  $key:" "$HANDOFF" 2>/dev/null; then
        check "handoff: $key present" "ok" ""
      else
        check "handoff: $key present" "fail" "key missing"
      fi
    done
  fi
else
  check "handoff/design-to-code.yml exists" "fail" "file not found"
fi

# ── Summary ───────────────────────────────
echo ""
echo "════════════════════════════════════════"
echo "  PASS: $pass   FAIL: $fail"

if [ $fail -eq 0 ]; then
  echo "  Result: ✓ PASS — design phase complete"
  echo "════════════════════════════════════════"
  exit 0
else
  echo "  Result: ✗ FAIL — $fail issue(s) found"
  echo ""
  echo "  Issues to fix:"
  for issue in "${issues[@]}"; do
    echo "    • $issue"
  done
  echo "════════════════════════════════════════"
  exit 1
fi
