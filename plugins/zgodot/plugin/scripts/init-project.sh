#!/bin/bash
# init-project.sh
# Check và bổ sung folder/file còn thiếu trong project.
# Không bao giờ ghi đè file đã tồn tại.
# Chạy từ root của user's Godot project.

set -e

PLUGIN_DIR="$(cd "$(dirname "$0")/../../../.." && pwd)"
TEMPLATE_DIR="$PLUGIN_DIR/templates/project"
PROJECT_DIR="${1:-$(pwd)}"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

created=0
skipped=0
report_lines=()

log_created() { echo -e "${GREEN}[+]${NC} $1"; report_lines+=("CREATED: $1"); ((created++)); }
log_skipped() { echo -e "${YELLOW}[~]${NC} $1 (already exists, skipped)"; report_lines+=("SKIPPED: $1"); ((skipped++)); }
log_info()    { echo -e "${BLUE}[i]${NC} $1"; }

log_info "Project dir: $PROJECT_DIR"
log_info "Template dir: $TEMPLATE_DIR"
echo ""

# Walk tất cả files trong template, copy nếu chưa có ở project
while IFS= read -r -d '' template_file; do
  relative="${template_file#$TEMPLATE_DIR/}"
  target="$PROJECT_DIR/$relative"
  target_dir="$(dirname "$target")"

  # Tạo folder nếu chưa có
  if [ ! -d "$target_dir" ]; then
    mkdir -p "$target_dir"
  fi

  # Bỏ qua .gitkeep — chỉ dùng để giữ folder trong git
  if [ "$(basename "$template_file")" = ".gitkeep" ]; then
    # Vẫn tạo folder, nhưng không copy file
    continue
  fi

  if [ -f "$target" ]; then
    log_skipped "$relative"
  else
    cp "$template_file" "$target"
    log_created "$relative"
  fi
done < <(find "$TEMPLATE_DIR" -type f -print0 | sort -z)

# Tạo thêm các folder cần thiết mà template không có file mẫu
extra_dirs=(
  "client/assets/shared"
  "docs/design"
)

for dir in "${extra_dirs[@]}"; do
  target="$PROJECT_DIR/$dir"
  if [ ! -d "$target" ]; then
    mkdir -p "$target"
    log_created "$dir/"
  fi
done

echo ""
echo "────────────────────────────────"
echo -e "Done. ${GREEN}$created created${NC}, ${YELLOW}$skipped skipped${NC}."

if [ $created -eq 0 ]; then
  echo "Project is already up to date."
fi
