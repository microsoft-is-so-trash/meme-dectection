#!/usr/bin/env bash
# Tự động commit + push mỗi file Claude vừa sửa (PostToolUse Write|Edit).
set -euo pipefail
root="${CLAUDE_PROJECT_DIR:-$(pwd)}"
f=$(jq -r '.tool_response.filePath // .tool_input.file_path // empty')
[ -n "$f" ] || exit 0
case "$f" in "$root"/*) ;; *) exit 0 ;; esac
cd "$root"
rel="${f#"$root"/}"
git add -- "$rel"
git diff --cached --quiet && exit 0
git commit -q -m "Auto-commit: cập nhật $rel" \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01DQMr4pvZfEShFxHrYKEq6F"
branch=$(git rev-parse --abbrev-ref HEAD)
for d in 0 2 4 8 16; do
  sleep "$d"
  git push -q -u origin "$branch" && exit 0
done
echo "auto-commit: push thất bại cho $rel" >&2
exit 1
