#!/usr/bin/env bash
# Chạy TRÊN LAPTOP: chép code và dữ liệu lên máy 4090. Không train gì. Chạy lại thì chỉ chép phần thay đổi.
#   bash ssh/push.sh user@host [thư mục trên máy 4090, mặc định lora_4090]
#   PORT=2222 bash ssh/push.sh user@host      (khi máy thuê dùng cổng riêng)
set -euo pipefail
HOST="${1:?cần địa chỉ, ví dụ: bash ssh/push.sh user@host}"
DIR="${2:-lora_4090}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SSH=(ssh ${PORT:+-p "$PORT"})

for name in context_A context_B; do
  [ -f "$HERE/../$name/contexts.jsonl" ] || { echo "không thấy $HERE/../$name/contexts.jsonl" >&2; exit 1; }
done
"${SSH[@]}" "$HOST" "command -v rsync >/dev/null || { echo 'máy 4090 chưa có rsync: sudo apt install rsync'; exit 1; }; mkdir -p '$DIR/data'"
rsync -az --info=progress2 -e "${SSH[*]}" --exclude=/.venv --exclude=/data --exclude=/outputs --exclude=__pycache__ \
  --exclude=.pytest_cache "$HERE/" "$HOST:$DIR/"
rsync -az --info=progress2 -e "${SSH[*]}" "$HERE/../context_A" "$HERE/../context_B" "$HOST:$DIR/data/"
echo "XONG. Tiếp theo: ${SSH[*]} $HOST, rồi: cd $DIR && bash ssh/setup.sh"
