#!/usr/bin/env bash
# 安装 old-reading-card 到 agent 的技能目录。
# 用法：bash install.sh [--target <技能根目录>]
set -euo pipefail

OWNER="dysoncool"
REPO="https://github.com/${OWNER}/old-reading-card.git"
TARGET=""
while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="$2"; shift 2 ;;
    *) echo "未知参数：$1"; exit 1 ;;
  esac
done

pick() {
  for d in "$TARGET" "${AGENT_SKILLS_DIR:-}" "$PWD/skills" "$HOME/.agents/skills" "$HOME/skills"; do
    [ -n "$d" ] || continue
    if [ -d "$d" ]; then echo "$d"; return 0; fi
  done
  mkdir -p "$HOME/.agents/skills" && echo "$HOME/.agents/skills"
}

DEST_ROOT="$(pick)"
DEST="$DEST_ROOT/content/old-reading-card"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

command -v git >/dev/null 2>&1 || { echo "需要 git"; exit 1; }
git clone --depth 1 "$REPO" "$TMP/src" >/dev/null 2>&1 || { echo "克隆失败：检查网络或仓库地址"; exit 1; }

mkdir -p "$(dirname "$DEST")"
rm -rf "$DEST"
cp -R "$TMP/src/skill" "$DEST"
rm -rf "$DEST/scripts/__pycache__"

echo "✓ 已安装到：$DEST"
echo "  下一步：python3 \"$DEST/scripts/where.py\" --json"
